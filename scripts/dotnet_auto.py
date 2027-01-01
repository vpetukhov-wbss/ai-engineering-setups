"""Opt-in SessionStart refresh. Only the local, user-installed Python code runs."""
from __future__ import annotations

import contextlib
import errno
import io
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    # The installed hook runs in isolated mode, often from an unrelated checkout.
    sys.path.insert(0, str(HERE))

from dotnet_sync import DOTNET, MAUI, fingerprint, pack, source_files, synchronize
from profile_io import get, json_bytes, linklike, read_object, safe_path, sha, write

FOLDER = "ai-engineering-setups/dotnet-auto"
CODE = ("dotnet_auto.py", "dotnet_sync.py", "profile_io.py", "dotnet-baselines.json")
VALIDATOR = DOTNET + "/scripts/validate-setup.py"
CHECKER = DOTNET + "/.claude/skills/production-readiness/check_candidate.py"
PINNED = {VALIDATOR: "validate-setup.py", CHECKER: "check_candidate.py"}
MANAGED = {f"{FOLDER}/{name}" for name in (*CODE, *PINNED.values(), "policy.json")}
ARCHIVE = "https://codeload.github.com/vpetukhov-wbss/ai-engineering-setups/zip/refs/heads/main"
PREFIX = "ai-engineering-setups-main/"
LIMIT = 16 * 1024 * 1024
DAY = 86400
ENTRY_POINT = re.compile(
    rf"(?:{re.escape(DOTNET)}|{re.escape(MAUI)})/\.claude/"
    r"(?:skills/[^/]+/SKILL\.md|(?:agents|rules)/[^/]+\.md)"
)


def hook_for(config):
    args = [sys.executable, "-I", "-B", "-S", str(config / FOLDER / "dotnet_auto.py")]
    hook = {"type": "command", "async": True, "timeout": 180}
    if os.name == "nt":
        hook["shell"] = "powershell"
        hook["command"] = "& " + " ".join("'" + s.replace("'", "''") + "'" for s in args)
    else:
        hook["command"] = shlex.join(args)
    return {"matcher": "startup|resume", "hooks": [hook]}


def discover(roots, exclude):
    """Stop at a checkout boundary. Never recurse into links, build trees or submodules."""
    skip = {".git", ".claude", "bin", "obj", ".vs", ".venv", "node_modules", "dist", "vendor"}
    targets = set()
    for folder in roots:
        if linklike(folder) or not folder.is_dir() or folder.resolve() != folder:
            raise ValueError(f"Unavailable or redirected project root: {folder}")
        for current, dirs, _ in os.walk(folder):
            here = Path(current)
            if here in exclude:
                dirs.clear()
                continue
            if (here / ".git").exists():
                dirs.clear()
                if (here / ".claude").is_dir():
                    targets.add(here)
                continue
            dirs[:] = [n for n in dirs if n not in skip and not linklike(here / n)]
    return sorted(targets)


def configure(config, setup, roots, enable):
    """Construct a reversible change set for the existing installer backup mechanism."""
    settings_data = get(config, "settings.json")
    settings = read_object(settings_data, "settings.json")
    policy_name = FOLDER + "/policy.json"
    old = read_object(get(config, policy_name), "automatic update policy")
    changes = {}

    def add(name, value):
        current = get(config, name)
        if current != value:
            changes[name] = (current, value)

    hooks = settings.get("hooks", {})
    if not isinstance(hooks, dict) or not isinstance(hooks.get("SessionStart", []), list):
        raise ValueError("Invalid SessionStart configuration.")
    entries = hooks.get("SessionStart", [])
    previous = old.get("hook")
    if previous and previous in entries:
        entries.remove(previous)
    elif old.get("enabled"):
        raise ValueError("Managed SessionStart hook changed. Reconcile the custom hook first.")
    if enable:
        if settings.get("disableAllHooks"):
            raise ValueError("Hooks are disabled in user settings. No changes made.")
        hook = hook_for(config)
        if hook not in entries:
            entries.append(hook)
        files = {f"{FOLDER}/{name}": get(setup, "scripts/" + name) for name in CODE}
        files.update({f"{FOLDER}/{dest}": get(setup, src) for src, dest in PINNED.items()})
        # A checkout created after enrollment can still contain the enrolled version.
        registry = FOLDER + "/dotnet-baselines.json"
        versions = read_object(files[registry], "known releases")
        for path, data in pack(setup / DOTNET)[0].items():
            digest = fingerprint(data)
            if digest not in versions.setdefault(path, []):
                versions[path].append(digest)
        files[registry] = json_bytes(dict(sorted(versions.items())))
        for name, new in files.items():
            current = get(config, name)
            if current is not None and current != new and sha(current) != old.get("files", {}).get(name):
                raise ValueError(f"Preserved customized updater: {name}")
            add(name, new)
        sources = source_files(setup / DOTNET)
        policy = dict(enabled=True, roots=[str(r) for r in roots], setup=str(setup),
                      hook=hook, paths=sorted(sources.values()),
                      files={k: sha(v) for k, v in files.items()})
        add(policy_name, json_bytes(policy))
    elif not old.get("enabled"):
        return {}
    else:
        add(policy_name, json_bytes({**old, "enabled": False}))
    if entries:
        hooks["SessionStart"] = entries
    else:
        hooks.pop("SessionStart", None)
    if hooks:
        settings["hooks"] = hooks
    else:
        settings.pop("hooks", None)
    if settings != read_object(settings_data, "settings.json"):
        add("settings.json", json_bytes(settings))
    return changes


def download():
    # Fixed public HTTPS source, never forward project paths or Claude hook input.
    with urllib.request.urlopen(ARCHIVE, timeout=20) as response:
        if response.geturl() != ARCHIVE:
            raise ValueError("Unexpected update origin.")
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Oversized source archive.")
    return data


def prepare(folder, policy, archive, staging):
    """Read only allowlisted text entries. No extractall, downloaded scripts or target imports."""
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        names = set(source.namelist())
        if len(names) != len(source.infolist()):
            raise ValueError("Duplicate archive entry.")
        # Staging only enrolled files would hide new, unreferenced entry points.
        enrolled = {path for path in policy["paths"] if ENTRY_POINT.fullmatch(path)}
        upstream = {name[len(PREFIX):] for name in names
                    if name.startswith(PREFIX) and ENTRY_POINT.fullmatch(name, len(PREFIX))}
        if upstream != enrolled:
            raise ValueError("Pack entry points changed. Review the installer before upgrading.")
        for path in policy["paths"]:
            if path in PINNED:
                data = get(folder, PINNED[path])
            else:
                if not path.endswith(".md") or not path.startswith((DOTNET + "/", MAUI + "/")):
                    raise ValueError("Unexpected pack path.")
                entry = source.getinfo(PREFIX + path)
                if entry.file_size > 256 * 1024 or stat.S_ISLNK(entry.external_attr >> 16):
                    raise ValueError("Invalid archive entry.")
                data = source.read(entry)
                text = data.decode("utf-8-sig").replace("\r\n", "\n")
                if path.endswith("/SKILL.md"):
                    if re.search(r"![ \t]*`|^\s*```!", text, re.M):
                        raise ValueError("Dynamic shell preprocessing requires a reviewed installer.")
                    # Reject any new tool, hook or execution directives in the frontmatter.
                    header = text.split("\n---\n", 1)[0].splitlines()[1:]
                    if any(not line.startswith(("name: ", "description: ", "argument-hint: ")) for line in header):
                        raise ValueError("Skill metadata change requires a reviewed installer.")
            write(staging, path, data)
    check = subprocess.run([sys.executable, "-I", "-B", "-S", str(folder / PINNED[VALIDATOR]),
                            "--pack-only", "--target", str(staging / DOTNET),
                            "--maui-overlay", str(staging / MAUI)],
                           cwd=folder, capture_output=True, timeout=30)
    if check.returncode:
        raise ValueError("Package validation failed.")
    if sorted(source_files(staging / DOTNET).values()) != policy["paths"]:
        raise ValueError("Pack layout changed. Review the installer before upgrading.")


def acquire_lock(stream):
    """Keep the same lock file across launches. Closing the handle releases the OS lock."""
    try:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            return False
        raise
    return True


def refresh(config, fetch=download):
    """Run at most one network check per day across simultaneous sessions."""
    folder = config / FOLDER
    policy = read_object(get(config, FOLDER + "/policy.json"), "update policy")
    if not policy.get("enabled"):
        return 0
    with safe_path(folder, "refresh.lock").open("a+b") as lock:
        if not acquire_lock(lock):
            return 0
        last = read_object(get(folder, "last-run.json"), "last run")
        now = int(time.time())
        if 0 <= now - last.get("attempt", 0) < DAY:
            return 0
        record = {"attempt": now, "result": "started"}
        write(folder, "last-run.json", json_bytes(record))
        log = io.StringIO()
        try:
            if any(sha(get(config, name)) != digest for name, digest in policy["files"].items()):
                raise ValueError("Installed updater changed.")
            targets = set()
            skipped = 0
            for root in policy["roots"]:
                try:
                    targets.update(discover([Path(root)], {Path(policy["setup"]), config}))
                except (ValueError, OSError):
                    skipped += 1
                    print(f"SKIP unavailable root: {root}", file=log)
            if skipped == len(policy["roots"]):
                raise ValueError("All enrolled roots unavailable.")
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                staging = Path(temp)
                archive = fetch()
                prepare(folder, policy, archive, staging)
                if read_object(get(folder, "policy.json"), "update policy") != policy:
                    raise ValueError("Configuration changed during refresh.")
                # Retain hashes of validated snapshots for later-discovered projects.
                history = read_object(get(folder, "releases.json"), "release history")
                for name, data in pack(staging / DOTNET)[0].items():
                    digest = fingerprint(data)
                    digests = history.setdefault(name, [])
                    if digest not in digests:
                        digests.append(digest)
                write(folder, "releases.json", json_bytes(history))
                with contextlib.redirect_stdout(log):
                    status = synchronize(staging / DOTNET, config, sorted(targets), True, None, history)
                    if skipped:
                        status = 2
                record.update(result=("success", "conflicts", "errors")[status],
                              archive=sha(archive), projects=len(targets))
        except Exception as exc:
            # Do not forward archive contents, local file data or hook input to Claude.
            record.update(result="failed", error=type(exc).__name__)
            status = 2
        write(folder, "last-run.log", log.getvalue().encode())
        write(folder, "last-run.json", json_bytes(record))
        return status


if __name__ == "__main__":
    # Async hooks are advisory. Persist diagnostics privately and never inject text.
    if HERE.name == "dotnet-auto" and HERE.parent.name == "ai-engineering-setups":
        refresh(HERE.parents[1])
