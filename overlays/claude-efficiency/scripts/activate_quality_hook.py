#!/usr/bin/env python3
"""Preview-first, non-destructive opt-in for the deterministic Claude Stop hook.

Run from the target application root after installing the efficiency overlay:
python3 scripts/activate_quality_hook.py
python3 scripts/activate_quality_hook.py --apply

Preserves existing settings, hooks and permissions. Never enables test execution
until the project owner reviews and enables quality-gates.json.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

def checked(root: Path, relative: str) -> Path:
    path = root
    for part in Path(relative).parts:
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Refusing a linked path: {relative}")
        if path != root / relative and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected directory: {relative}")
        if path == root / relative and (not stat.S_ISREG(info.st_mode) or info.st_nlink > 1):
            raise ValueError(f"Expected an unlinked file: {relative}")
    return path


def parse(data: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def atomic_write(path: Path, data: bytes, old: bytes | None):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if old is not None else 0o600
    fd, filename = tempfile.mkstemp(prefix=".quality-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(filename, mode)
        if old is None:
            # Exclusive create avoids replacing a file another process created.
            with path.open("xb") as stream:
                stream.write(data)
            os.chmod(path, mode)
        else:
            if path.read_bytes() != old:
                raise ValueError("Settings changed during activation; retry preview.")
            os.replace(filename, path)
    finally:
        Path(filename).unlink(missing_ok=True)

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    root = Path.cwd()
    try:
        settings = checked(root, ".claude/settings.json")
        hook = checked(root, ".claude/hooks/quality_guard.py")
        example = checked(root, ".claude/quality-gates.example.json")
        config = checked(root, ".claude/quality-gates.json")
        if not hook.is_file() or not example.is_file():
            raise ValueError("Missing efficiency overlay: run installer with --efficiency-only first.")
        old = settings.read_bytes() if settings.exists() else None
        existing = parse(old) if old is not None else {}
        new_config = example.read_bytes() if not config.exists() else None
        if new_config is not None and parse(new_config).get("enabled") is not False:
            raise ValueError("The example quality gate must be explicitly disabled.")
    except (ValueError, OSError):
        # Do not expose private JSON values or write to a linked destination.
        print("Invalid or unsafe project settings/quality files; no changes.", file=sys.stderr)
        return 2
    import copy
    updated = copy.deepcopy(existing)
    hooks = updated.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        print("Settings 'hooks' must be an object.", file=sys.stderr)
        return 2
    stop = hooks.setdefault("Stop", [])
    if not isinstance(stop, list):
        print("Settings hooks.Stop must be an array.", file=sys.stderr)
        return 2
    cmd = "py -3 .claude/hooks/quality_guard.py stop" if os.name == "nt" \
        else "python3 .claude/hooks/quality_guard.py stop"
    supported = {"py -3 .claude/hooks/quality_guard.py stop",
                 "python3 .claude/hooks/quality_guard.py stop"}
    commands = {h["command"] for item in stop
                if isinstance(item, dict) and isinstance(item.get("hooks"), list)
                for h in item["hooks"] if isinstance(h, dict) and h.get("type") == "command"
                and isinstance(h.get("command"), str) and h["command"] in supported}
    already = cmd in commands
    if commands - {cmd}:
        print("Existing quality hook uses another platform's Python launcher. Review the hook for this host before activation.", file=sys.stderr)
        return 2
    if not already:
        stop.append({"hooks": [{"type": "command", "command": cmd, "timeout": 10}]})
    print("Hook:", "already configured" if already else cmd)
    print("Project:", root)
    print("Settings file:", settings)
    print("Quality checks:", "configured" if config.exists() else "example only (disabled)")
    print("Preview:", "NO CHANGES" if not args.apply else "APPLY")
    if not args.apply:
        print("To enable after review: python3 scripts/activate_quality_hook.py --apply")
        return 0
    try:
        if old is not None and updated != existing:
            import hashlib
            profile = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser().resolve()
            if any((parent / ".git").exists() for parent in (profile, *profile.parents)):
                raise ValueError("Choose a personal config directory outside Git checkouts.")
            suffix = hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:16]
            backup = checked(profile, f"settings-backups/{suffix}-pre-efficiency.json")
            backup.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(old)
            print("Backup (outside repo):", backup)
        if new_config is not None:
            atomic_write(checked(root, ".claude/quality-gates.json"), new_config, None)
            print("Created disabled quality-gates.json; choose exact approved commands and set enabled=true.")
        if updated != existing or old is None:
            atomic_write(checked(root, ".claude/settings.json"),
                         (json.dumps(updated, indent=2, ensure_ascii=False) + "\n").encode(), old)
    except (OSError, ValueError):
        print("Activation stopped. Review the project and any backup before retrying.", file=sys.stderr)
        return 2
    print("Next: inspect .claude/quality-gates.json, then run 'python3 .claude/hooks/quality_guard.py verify'.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
