#!/usr/bin/env python3
"""Opt-in, token-free Claude Code Stop hook and deterministic quality-gate runner.

Usage:
    python3 .claude/hooks/quality_guard.py verify
    python3 .claude/hooks/quality_guard.py status
    python3 .claude/hooks/quality_guard.py stop   # called by Claude Stop hook (JSON on stdin)

The project owner must provide .claude/quality-gates.json with enabled=true and
explicit checks. Never interprets model output as shell commands, never uses
shell=True, never writes to the application checkout.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile
import time

SUFFIXES = {
    ".cs", ".csproj", ".cshtml", ".razor", ".xaml", ".resx", ".sln", ".slnx", ".props", ".targets",
    ".ts", ".tsx", ".js", ".jsx", ".html", ".css", ".scss", ".vue",
    ".json", ".yaml", ".yml", ".sql", ".py", ".sh", ".ps1", ".gradle",
    ".java", ".kt", ".kts", ".swift", ".m", ".mm", ".h", ".plist", ".xml",
    ".mjs", ".cjs", ".mts", ".cts", ".toml", ".sass", ".less", ".dockerfile",
}
CONFIG_NAME = "quality-gates.json"


def git(root: Path, *args: str) -> bytes | None:
    try:
        proc = subprocess.run(["git", *args], cwd=root, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, check=False, timeout=15)
        return proc.stdout if proc.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def project_root(hint: Path) -> Path:
    raw = git(hint, "rev-parse", "--show-toplevel")
    return Path(os.fsdecode(raw).strip()).resolve() if raw else hint.resolve()


def file_snapshot(root: Path) -> tuple[str, bool, bool] | None:
    """Bind the receipt to HEAD, relevant index entries and working source bytes."""
    head = git(root, "rev-parse", "--verify", "HEAD")
    if head is None and (git(root, "rev-parse", "--is-inside-work-tree") or b"").strip() != b"true":
        return None
    staged = git(root, "diff", "--cached", "--name-only", "-z")
    unstaged = git(root, "diff", "--name-only", "-z")
    others = git(root, "ls-files", "--others", "--exclude-standard", "-z")
    index = git(root, "ls-files", "--stage", "-z")
    if any(v is None for v in (staged, unstaged, others, index)):
        return None

    def relevant(name: str) -> bool:
        path = Path(name)
        file = path.name.lower()
        source = path.suffix.lower() in SUFFIXES or file == "dockerfile" or file.startswith("dockerfile.")
        return source and not name.startswith((".claude/", ".git/"))

    def names(raw: bytes) -> set[str]:
        return {os.fsdecode(p) for p in raw.split(b"\0") if p and relevant(os.fsdecode(p))}

    staged_names, unstaged_names = names(staged), names(unstaged)
    changed = sorted(staged_names | unstaged_names | names(others))
    h = hashlib.sha256()
    h.update(b"HEAD\0" + (head.strip() if head else b"UNBORN") + b"\0")
    for entry in index.split(b"\0"):
        if entry and relevant(os.fsdecode(entry.split(b"\t", 1)[1])):
            h.update(b"INDEX\0" + entry + b"\0")
    for name in changed:
        h.update(b"FILE\0" + name.encode("utf-8", "surrogateescape") + b"\0")
        p = root / name
        if p.is_symlink() or not p.resolve().is_relative_to(root):
            return None
        if not p.is_file():
            h.update(b"DELETED\0")
            continue
        file_hash = hashlib.sha256()
        try:
            with p.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    file_hash.update(chunk)
        except OSError:
            return None
        h.update(file_hash.digest())
    return h.hexdigest(), bool(changed), bool(staged_names & unstaged_names)


def read_config(root: Path) -> tuple[dict | None, str]:
    p = root / ".claude" / CONFIG_NAME
    if not p.is_file():
        return None, "No project quality-gates.json; hook not enforcing."
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            raise ValueError("config must be a JSON object")
        return cfg, hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    except (OSError, ValueError, UnicodeError) as exc:
        return {"enabled": True, "checks": []}, f"Invalid quality config: {exc}"


def receipt_path(root: Path) -> Path:
    base = Path(os.environ.get("CLAUDE_QUALITY_STATE_DIR", str(Path.home() / ".claude" / "quality-receipts")))
    return base / (hashlib.sha256(str(root).encode()).hexdigest() + ".json")


def receipt_valid(root: Path, signature: str, cfg_hash: str) -> bool:
    try:
        value = json.loads(receipt_path(root).read_text(encoding="utf-8"))
        return isinstance(value, dict) and value.get("signature") == signature and value.get("config_sha256") == cfg_hash \
            and value.get("status") == "passed"
    except (OSError, ValueError, TypeError):
        return False


def clear_receipt(root: Path) -> None:
    try:
        receipt_path(root).unlink(missing_ok=True)
    except OSError:
        pass


def stop_tree(process: subprocess.Popen) -> None:
    """End a check together with the build and test processes it started."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                           capture_output=True, check=False, timeout=15)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    process.kill()


def run_check(argv: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    """Like subprocess.run, but a timeout or an interrupt ends the whole process tree."""
    # A session of its own gives the check a process group that can be ended as one.
    with subprocess.Popen(argv, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          shell=False, start_new_session=os.name != "nt") as process:
        try:
            out, err = process.communicate(timeout=timeout)
        except BaseException:
            stop_tree(process)
            raise
    return subprocess.CompletedProcess(argv, process.returncode, out, err)


def interrupted(signum: int, _frame) -> None:
    # The check no longer shares our process group, so leave through run_check to end it.
    raise SystemExit(128 + signum)


def verify(root: Path) -> int:
    cfg, cfg_hash = read_config(root)
    if cfg is None or cfg.get("enabled") is not True:
        print("NOT CONFIGURED: set .claude/quality-gates.json enabled=true and add project checks.")
        return 2
    checks = cfg.get("checks")
    if not isinstance(checks, list) or not checks:
        print("NOT CONFIGURED: no approved checks in .claude/quality-gates.json.")
        return 2
    before = file_snapshot(root)
    if before is None:
        print("NOT VERIFIED: git working tree could not be inspected.")
        return 2
    clear_receipt(root)
    if before[2]:
        print("NOT VERIFIED: staged and working versions of source files differ. Checks would test only the working files.")
        return 2
    for check in checks:
        if not isinstance(check, dict) or not isinstance(check.get("argv"), list) \
           or not check["argv"] or not all(isinstance(a, str) and a for a in check["argv"]):
            print("BAD GATE: every check needs a nonempty string-array argv.")
            return 2
        name = check.get("id", "unnamed")
        rel = check.get("cwd", ".")
        timeout = check.get("timeout_seconds", 240)
        if not isinstance(rel, str) or not isinstance(timeout, int) or not 1 <= timeout <= 3600:
            print(f"BAD GATE {name}: invalid cwd or timeout.")
            return 2
        working = (root / rel).resolve()
        if not working.is_dir() or not working.is_relative_to(root):
            print(f"BAD GATE {name}: cwd must be inside repository.")
            return 2
        print(f"CHECK {name}: {check['argv'][0]} ({rel})", flush=True)
        try:
            completed = run_check(check["argv"], working, timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL {name}: {type(exc).__name__} (command unavailable or timed out).")
            return 1
        if completed.returncode != 0:
            print(f"FAIL {name}: exit code {completed.returncode}.")
            print((completed.stdout + "\n" + completed.stderr)[-1800:])
            return 1
        print(f"PASS {name}")
    after = file_snapshot(root)
    _, after_cfg_hash = read_config(root)
    if after is None or before != after or cfg_hash != after_cfg_hash:
        print("NOT VERIFIED: changed files or quality config during checks; re-run verification.")
        return 1
    target = receipt_path(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"status": "passed", "signature": after[0], "config_sha256": cfg_hash, "timestamp": int(time.time())}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                     prefix="quality-", suffix=".tmp", delete=False) as handle:
        json.dump(payload, handle)
        tmp = Path(handle.name)
    tmp.replace(target)
    print("QUALITY PASS: verification evidence stored outside the working tree.")
    return 0


def shell_quoted(path: str) -> str:
    """Quote a path for the suggested command, so that no part of a folder name is expanded or executed."""
    # On Windows, double quotes suit Git Bash, PowerShell and cmd alike, unless the name has $ or a backtick.
    if os.name == "nt" and "$" not in path and "`" not in path:
        return f'"{path}"'
    return shlex.quote(path)


def stop(root: Path) -> int:
    try:
        hook_input = json.load(sys.stdin)
        if not isinstance(hook_input, dict):
            hook_input = {}
    except (ValueError, UnicodeError):
        hook_input = {}
    cfg, cfg_hash = read_config(root)
    if cfg is None or cfg.get("enabled") is not True:
        return 0  # Opt-in only: never obstruct unrelated projects.
    signature = file_snapshot(root)
    if signature is None:
        print(json.dumps({"systemMessage": "Quality guard: git unavailable, unable to enforce."}))
        return 0
    if not signature[1] or receipt_valid(root, signature[0], cfg_hash):
        return 0
    if hook_input.get("stop_hook_active"):
        # Prevent endless Claude continuation / rate-limit burn. Real CI is final guard.
        print(json.dumps({"systemMessage": "QUALITY NOT VERIFIED. This turn may stop, but do not claim Done or merge before checks pass."}))
        return 0
    launcher = "py -3" if os.name == "nt" else "python3"
    command = f"{launcher} {shell_quoted(Path(__file__).resolve().as_posix())} verify"
    message = ("Modified code lacks a matching quality receipt. Run the command on the next line, which uses the "
               f"reviewed project-specific .claude/quality-gates.json:\n{command}\n"
               "Fix failures, then re-run; if tools are unavailable report BLOCKED/NOT TESTED, not Done.")
    print(json.dumps({"decision": "block", "reason": message}))
    return 0


def status(root: Path) -> int:
    cfg, ch = read_config(root)
    signature = file_snapshot(root)
    enabled = cfg is not None and cfg.get("enabled") is True
    print(json.dumps({"enabled": enabled, "git_snapshot_available": signature is not None,
                      "changed_code": signature is not None and signature[1], "receipt_valid":
                      enabled and signature is not None and not signature[2] and receipt_valid(root, signature[0], ch)}, indent=2))
    return 0


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ("verify", "stop", "status"):
        print("Usage: quality_guard.py verify|stop|status", file=sys.stderr)
        return 2
    if sys.argv[1] == "verify":
        for name in ("SIGTERM", "SIGHUP"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), interrupted)
    root = project_root(Path.cwd())
    return {"verify": verify, "stop": stop, "status": status}[sys.argv[1]](root)


if __name__ == "__main__":
    raise SystemExit(main())
