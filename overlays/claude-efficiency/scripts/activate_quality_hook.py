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
import shutil
import sys

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    root = Path.cwd()
    settings = root / ".claude" / "settings.json"
    hook = root / ".claude" / "hooks" / "quality_guard.py"
    example = root / ".claude" / "quality-gates.example.json"
    config = root / ".claude" / "quality-gates.json"
    if not hook.is_file() or not example.is_file():
        print("Missing efficiency overlay: run installer with --overlay efficiency first.", file=sys.stderr)
        return 2
    if settings.exists() and settings.is_symlink():
        print("Refusing to edit a symlinked settings.json", file=sys.stderr)
        return 2
    try:
        existing = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    except (ValueError, OSError) as exc:
        print(f"Invalid existing settings; no changes: {exc}", file=sys.stderr)
        return 2
    if not isinstance(existing, dict):
        print("Settings root must be object; no changes.", file=sys.stderr)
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
    already = any("quality_guard.py stop" in str(item) for item in stop)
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
    settings.parent.mkdir(parents=True, exist_ok=True)
    if settings.exists() and updated != existing:
        import hashlib
        backup_dir = Path.home() / ".claude" / "settings-backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        suffix = hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:16]
        backup = backup_dir / f"{suffix}-pre-efficiency.json"
        if backup.exists():
            print("Backup already exists; refusing to overwrite. Save it elsewhere first.", file=sys.stderr)
            return 2
        shutil.copy2(settings, backup)
        print("Backup (outside repo):", backup)
    if updated != existing or not settings.exists():
        settings.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not config.exists():
        if config.is_symlink():
            print("Refusing symlink to config.", file=sys.stderr)
            return 2
        shutil.copy2(example, config)
        print("Created disabled quality-gates.json; choose exact approved commands and set enabled=true.")
    print("Next: inspect .claude/quality-gates.json, then run 'python3 .claude/hooks/quality_guard.py verify'.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

