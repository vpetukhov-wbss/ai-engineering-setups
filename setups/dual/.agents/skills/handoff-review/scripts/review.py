#!/usr/bin/env python3
"""Fingerprint one local Git worktree for an independent read-only review."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


def git(root: Path, *args: str) -> bytes:
    # Never inherit a different index, object directory, Git path or injected config.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1",
               GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(
        ["git", "--no-pager", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", *args],
        cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True,
    )
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed. Check the worktree and local commit objects.")
    return result.stdout


def entries(root: Path, *args: str):
    """Read NUL-delimited tree or index entries without diff drivers or clean filters."""
    for row in git(root, *args).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        if args[0] == "ls-files":
            flag, mode, oid, stage = meta.decode("ascii").split()
            if flag != "H" or stage != "0":
                raise ValueError("Resolve conflicts, sparse or hidden index entries before review.")
        else:
            mode, _, oid = meta.decode("ascii").split()
        if mode not in ("100644", "100755"):
            raise ValueError("Symlinks and submodules are unsupported.")
        yield os.fsdecode(name), (mode, oid)


def work_entry(root: Path, name: str, algorithm: str):
    parts = name.split("/")
    if any(p in ("", ".", "..") or p.lower() == ".git" or
           (os.name == "nt" and ("\\" in p or ":" in p)) for p in parts):
        raise ValueError("Unsafe path or nested repository.")
    path = root
    for i, part in enumerate(parts):
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Refusing a symlink or reparse point at {name!r}.")
        if i < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            return None  # tracked directory replaced by a file
    if stat.S_ISDIR(info.st_mode):
        return None  # tracked file replaced by a directory
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Refusing a special file at {name!r}.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("File replaced during review. Freeze edits and retry.")
        blob = hashlib.new(algorithm, f"blob {info.st_size}\0".encode("ascii"))
        raw = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            blob.update(chunk)
            raw.update(chunk)
        end = os.fstat(stream.fileno())
        if (info.st_size, info.st_mtime_ns, info.st_mode) != (end.st_size, end.st_mtime_ns, end.st_mode):
            raise ValueError("File changed during review. Freeze edits and retry.")
    mode = "100755" if info.st_mode & stat.S_IXUSR else "100644"
    return mode, blob.hexdigest(), raw.hexdigest()


def delta(before, after):
    if before == after:
        return "="
    return "A" if before is None else "D" if after is None else "M"


def snapshot(root: Path, task: str, base: str | None):
    root = root.resolve(strict=True)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", task):
        raise ValueError("Supply one task identifier, for example TASK-42.")
    top = os.fsdecode(git(root, "rev-parse", "--show-toplevel").removesuffix(b"\n"))
    if not top or not root.samefile(top):
        raise ValueError("Point --repo at the worktree root.")
    head = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    branch = os.fsdecode(git(root, "rev-parse", "--symbolic-full-name", "HEAD").strip())
    base = head if base is None else base.lower()
    if not re.fullmatch(r"[a-f0-9]+", base) or len(base) != len(head) or git(root, "cat-file", "-t", base) != b"commit\n":
        raise ValueError("--base must be a full local commit SHA.")

    original = dict(entries(root, "ls-tree", "-r", "-z", base))
    current = original if head == base else dict(entries(root, "ls-tree", "-r", "-z", head))
    index = dict(entries(root, "ls-files", "-v", "--stage", "-z"))
    # The index represents both an intent-to-add and a staged empty file with
    # the empty blob ID. Reject a pending intent instead of conflating them.
    diff = ("diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-renames", "--raw", "-z")
    if git(root, *diff, "--ita-invisible-in-index", "HEAD", "--") != git(
            root, *diff, "--ita-visible-in-index", "HEAD", "--"):
        raise ValueError("Resolve intent-to-add entries before review.")
    others = {os.fsdecode(p) for p in git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0") if p}
    live = index.keys() | others
    algorithm = "sha256" if len(head) == 64 else "sha1"
    changes = []
    for name in sorted(original.keys() | current.keys() | live):
        old, now, staged = original.get(name), current.get(name), index.get(name)
        work = work_entry(root, name, algorithm) if name in live else None
        if name in others and work is None:
            raise ValueError("Untracked path changed during review. Freeze edits and retry.")
        if work and os.name == "nt" and staged:
            work = (staged[0], *work[1:])  # Windows does not expose a POSIX executable bit.
        pair = work[:2] if work else None
        if old == now == staged == pair:
            continue
        changes.append(dict(path=name, committed=delta(old, now), staged=delta(now, staged),
                            worktree="?" if name in others else delta(staged, pair),
                            index=staged, file=pair, sha256=work[2] if work else None))
    report = dict(schema="dual.review.v1", root=str(root), task=task, base=base, head=head,
                  branch="DETACHED" if branch == "HEAD" else branch, changes=changes)
    payload = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("ascii")
    report["digest"] = hashlib.sha256(payload).hexdigest()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", type=Path, required=True, help="Local worktree root with an existing HEAD")
    parser.add_argument("--task", required=True, help="Task identifier, e.g. TASK-42")
    parser.add_argument("--base", help="Full local commit SHA (defaults to HEAD)")
    parser.add_argument("--expect", help="Fail with exit code 1 if this SHA-256 digest differs")
    args = parser.parse_args()
    if args.expect is not None and not re.fullmatch(r"[0-9a-fA-F]{64}", args.expect):
        parser.error("--expect must be a 64-digit hexadecimal digest")
    try:
        report = snapshot(args.repo, args.task, args.base)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    if args.expect and not hmac.compare_digest(report["digest"], args.expect.lower()):
        print("Review fingerprint mismatch. Stop the review and request a new handoff.", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
