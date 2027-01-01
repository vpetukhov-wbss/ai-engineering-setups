"""Opt-in sync of project-local .NET skills. No settings, Git or network operations."""
from __future__ import annotations

import os
from pathlib import Path
import re
import tempfile

from profile_io import get, json_bytes, linklike, read_object, safe_path, sha, write

BASELINES = Path(__file__).with_name("dotnet-baselines.json")
STATE = "manifest.json"  # Reserved backup entry for the private per-checkout receipt.
ENTRY = ".claude/skills/"
REF = re.compile(r"[`(]((?:knowledge|templates|references)/[A-Za-z0-9_-]+\.md)[`)]")


def fingerprint(data):
    # Git on Windows may materialize LF sources as CRLF. Backups stay byte exact.
    return sha(data.replace(b"\r\n", b"\n"))


def dependencies(entry, data):
    refs = {entry.rsplit("/", 1)[0] + "/" + ref if ref.startswith("references/") else ref
            for ref in REF.findall(data.decode("utf-8"))}
    if entry == ENTRY + "production-readiness/SKILL.md":
        refs.add(ENTRY + "production-readiness/check_candidate.py")
    return refs


def pack(base: Path):
    paths = {"scripts/validate-setup.py"}
    for skill in sorted((base / ENTRY).glob("*/SKILL.md")):
        entry = skill.relative_to(base).as_posix()
        paths.add(entry)
        paths.update(dependencies(entry, get(base, entry)))
    payload = {}
    for rel in sorted(paths, key=lambda p: (p.endswith("/SKILL.md"), p)):
        payload[rel] = get(base, rel)
        if not payload[rel]:
            raise ValueError(f"Missing .NET asset: {rel}")
    return payload


def plan(target, assets, previous, baselines):
    managed = previous.get("assets", {})
    if not isinstance(managed, dict):
        raise ValueError("Invalid project manifest.")
    changes, conflicts, tracked = {}, set(), dict(managed)
    entries = [name for name in assets if name.endswith("/SKILL.md")]
    snapshot = {name: get(target, name) for name in entries}

    def known(name, data):
        if data is None:
            return False
        expected = [managed[name]] if name in managed else baselines.get(name, [])
        return fingerprint(data) in expected or fingerprint(data) == fingerprint(assets[name])

    # Avoid probing unrelated paths in other stacks, including linked directories.
    if sum(known(name, data) for name, data in snapshot.items()) < 2 or not get(target, "knowledge/DOTNET_CSHARP.md"):
        print("SKIP: no recognized .NET preset. Use a preset for a new project.")
        return None
    # Process resources first so a conflict can defer just the dependent skills.
    for name, new in assets.items():
        old = snapshot[name] if name in snapshot else get(target, name)
        if ((old is not None and not known(name, old)) or (old is None and name in managed)):
            conflicts.add(name)
            continue
        if name in snapshot and dependencies(name, new) & conflicts:
            print(f"DEFER (dependency conflict): {name}")
            continue
        if old is None or fingerprint(old) != fingerprint(new):
            if old and b"\r\n" in old and b"\n" not in old.replace(b"\r\n", b""):
                new = new.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            changes[name] = (old, new)
        tracked[name] = fingerprint(new)
    for name in sorted(conflicts):
        print(f"CONFLICT preserved (custom or removed): {name}")
    for name, (old, _) in changes.items():
        print(f"{'NEW' if old is None else 'UPDATE'} {name}")
    return changes, tracked, bool(conflicts)


def location(config, target, key, name):
    return (config, key) if name == STATE else (target, name)


def save_backup(config, target, key, changes):
    folder = config / "backups"
    if linklike(folder):
        raise ValueError("Refusing linked backups directory.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="dotnet-skills-", dir=folder))
    records = []
    for name, (old, new) in changes.items():
        if get(*location(config, target, key, name)) != old:
            raise ValueError(f"Concurrent edit: {name}. Preview again.")
        if old is not None:
            write(backup, name, old)
        records.append(dict(path=name, before=sha(old), after=sha(new)))
    write(backup, "rollback.json", json_bytes(dict(version=1, project=str(target), files=records)))
    print(f"Backup: {backup}", flush=True)


def restore_plan(config, target, key, assets, backup):
    backup = backup.expanduser().absolute()
    if (linklike(config / "backups") or linklike(backup)
            or backup.resolve().parent != config / "backups" or not backup.name.startswith("dotnet-skills-")):
        raise ValueError("Use the printed .NET backup under the selected config directory.")
    manifest = read_object(get(backup, "rollback.json"), "rollback manifest")
    entries = manifest.get("files")
    if (manifest.get("version") != 1 or manifest.get("project") != str(target)
            or not isinstance(entries, list) or not entries):
        raise ValueError("Invalid backup or wrong project.")
    changes, seen = {}, set()
    for entry in entries:
        name = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(name, str) or name in seen or (name not in assets and name != STATE):
            raise ValueError("Unknown or duplicate rollback entry.")
        seen.add(name)
        original = get(backup, name)
        current = get(*location(config, target, key, name))
        if sha(original) != entry["before"] or not re.fullmatch("[0-9a-f]{64}", str(entry["after"])):
            raise ValueError(f"Invalid backup: {name}")
        if current == original:
            continue
        if sha(current) != entry["after"]:
            raise ValueError(f"CONFLICT changed after sync: {name}. Restore cancelled.")
        print(f"RESTORE {name}")
        changes[name] = (current, original)
    return changes


def synchronize(base, config, targets, apply, rollback):
    print("APPLY .NET" if apply else "PREVIEW .NET (no writes)")
    assets = pack(base)
    baselines = read_object(BASELINES.read_bytes(), "known .NET releases")
    status = 0
    for target in targets:
        try:
            status = max(status, update_project(assets, baselines, config, target, apply, rollback))
        except (ValueError, KeyError, OSError) as exc:
            print(f"ERROR: {target}: {exc}")
            status = 2
    return status


def update_project(assets, baselines, config, target, apply, rollback):
    status = 0
    print(f"Project: {target}")
    if config.is_relative_to(target) or target.is_relative_to(config):
        raise ValueError("Keep the config directory separate from project checkouts.")
    identifier = sha(os.fsencode(os.path.normcase(str(target))))
    key = f"ai-engineering-setups/dotnet/{identifier}.json"
    if rollback:
        changes = restore_plan(config, target, key, assets, rollback)
    else:
        old = get(config, key)
        previous = read_object(old, "project manifest")
        if old is not None and (previous.get("version") != 1 or previous.get("project") != str(target)):
            raise ValueError("Invalid manifest or wrong project.")
        result = plan(target, assets, previous, baselines)
        if result is None:
            return 0
        changes, tracked, conflict = result
        if conflict:
            status = 1
        receipt = dict(version=1, project=str(target), assets=tracked)
        if receipt != previous:
            changes[STATE] = (old, json_bytes(receipt))
            print("RECORD private project manifest")
        if apply and changes:
            save_backup(config, target, key, changes)
    if not changes:
        print("No changes needed.")
    if apply:
        for name, (old, new) in changes.items():
            root, rel = location(config, target, key, name)
            if get(root, rel) != old:
                raise ValueError(f"Concurrent edit: {name}. See backup.")
            if new is None:
                safe_path(root, rel).unlink()
            else:
                write(root, rel, new, private=(name == STATE))
    return status
