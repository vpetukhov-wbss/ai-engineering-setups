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

SCRIPT = ".claude/hooks/quality_guard.py"
# Claude Code fills the placeholder in, so the hook is found from any subfolder.
ANCHORED = "${CLAUDE_PROJECT_DIR}/" + SCRIPT
LAUNCHERS = (["python3"], ["py", "-3"])


def quality_hook(hook) -> tuple[str, bool] | None:
    """For a hook this script wrote: its launcher, and whether it is anchored to the project."""
    if not isinstance(hook, dict) or hook.get("type") != "command":
        return None
    for launcher in LAUNCHERS:
        if hook.get("command") == launcher[0] and hook.get("args") == [*launcher[1:], ANCHORED, "stop"]:
            return launcher[0], True
        if "args" not in hook and hook.get("command") == " ".join([*launcher, SCRIPT, "stop"]):
            return launcher[0], False
    return None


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
    launcher = LAUNCHERS[1] if os.name == "nt" else LAUNCHERS[0]
    wanted = {"command": launcher[0], "args": [*launcher[1:], ANCHORED, "stop"]}
    found = [(h, kind) for item in stop
             if isinstance(item, dict) and isinstance(item.get("hooks"), list)
             for h in item["hooks"] if (kind := quality_hook(h))]
    if any(name != launcher[0] for _, (name, _) in found):
        print("Existing quality hook uses another platform's Python launcher. Review the hook for this host before activation.", file=sys.stderr)
        return 2
    relative = [h for h, (_, anchored) in found if not anchored]
    for hook_entry in relative:
        hook_entry.update(wanted)
    if not found:
        stop.append({"hooks": [{"type": "command", **wanted, "timeout": 10}]})
    shown = " ".join([wanted["command"], *wanted["args"]])
    if relative:
        print("Hook: replaces the relative path with", shown)
    else:
        print("Hook:", "already configured" if found else shown)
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
            if backup.exists() and backup.read_bytes() != old:
                # An earlier activation left its own backup. Keep that one and add this one.
                digest = hashlib.sha256(old).hexdigest()[:8]
                backup = checked(profile, f"settings-backups/{suffix}-{digest}-pre-efficiency.json")
            if not backup.exists():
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
