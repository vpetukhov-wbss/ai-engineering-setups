"""Opt-in sync of project-local .NET skills, rules and agents. No settings, Git or network operations."""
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
GUIDE_REF = re.compile(r"(?:\]\(|`)((?:\.\./templates/)?[A-Za-z0-9_-]+\.md)(?:#[\w-]+)?[)`]")
COMMAND = re.compile(r"`/([a-z0-9-]+)(?=[ `])")
VALIDATOR = "scripts/validate-setup.py"


def fingerprint(data):
    # Git on Windows may materialize LF sources as CRLF. Backups stay byte exact.
    return sha(data.replace(b"\r\n", b"\n"))


AGENTS = ".claude/agents/"
RULES = ".claude/rules/"
MAUI = "overlays/maui-cross-platform"
DOTNET = "setups/dotnet"


def dependencies(entry, data):
    # Templates can ask authors to cite a project-local source index.
    # Those citations are not managed inputs to the installed workflow.
    if entry.startswith("templates/"):
        return set()
    text = data.decode("utf-8-sig")
    refs = {entry.rsplit("/", 1)[0] + "/" + ref if ref.startswith("references/") else ref
            for ref in REF.findall(text)}
    if entry == ENTRY + "production-readiness/SKILL.md":
        refs.add(ENTRY + "production-readiness/check_candidate.py")
    if entry.endswith("/SKILL.md"):
        for command in COMMAND.findall(text):
            # The base MAUI dispatcher explicitly offers an optional overlay.
            if entry == ENTRY + "maui-mobile/SKILL.md" and command.startswith("maui-"):
                continue
            refs.add(ENTRY + command + "/SKILL.md")
    if entry.startswith("knowledge/"):
        for ref in GUIDE_REF.findall(text):
            refs.add(ref[3:] if ref.startswith("../templates/") else "knowledge/" + ref)
    if entry.startswith((AGENTS, RULES)):
        refs.update(re.findall(r"`(\.claude/(?:skills/[a-z0-9-]+/SKILL|rules/[a-z0-9-]+)\.md)`", text))
        if entry.startswith(AGENTS):
            primary = re.search(r"^skills:\s*\n  - ([a-z0-9-]+)\s*$", text, re.M)
            if not primary:
                raise ValueError(f"No primary skill: {entry}")
            refs.add(ENTRY + primary[1] + "/SKILL.md")
    return refs


def source_files(base):
    """Map each managed project path to its trusted preset or MAUI overlay path."""
    root = base.parents[1]
    paths = {VALIDATOR: DOTNET + "/" + VALIDATOR}
    for prefix in (DOTNET, MAUI):
        layer = root / prefix
        for pattern in (ENTRY + "*/SKILL.md", AGENTS + "*.md", RULES + "*.md"):
            for path in sorted(layer.glob(pattern)):
                name = path.relative_to(layer).as_posix()
                paths[name] = prefix + "/" + name
                for ref in dependencies(name, get(layer, name)):
                    if ref.startswith(RULES) or ref.endswith("/SKILL.md"):
                        continue
                    owner = prefix if (layer / ref).is_file() else DOTNET
                    paths[ref] = owner + "/" + ref
    return paths


def pack(base):
    sources = source_files(base)
    assets = {name: get(base.parents[1], rel) for name, rel in sources.items()}
    mobile = {name for name, rel in sources.items() if rel.startswith(MAUI + "/")}
    for name, data in assets.items():
        if not data:
            raise ValueError(f"Missing .NET asset: {name}")
        if name.endswith(".md"):
            available = assets.keys() if name in mobile else assets.keys() - mobile
            if dependencies(name, data) - available:
                raise ValueError(f"Unresolved .NET pack dependency: {name}")
    return assets, mobile


def plan(target, assets, previous, baselines, mobile):
    managed = previous.get("assets", {})
    if not isinstance(managed, dict):
        raise ValueError("Invalid project manifest.")
    changes, conflicts, tracked = {}, set(), dict(managed)

    def known(name, data, *, identify=False):
        if data is None:
            return False
        digest = fingerprint(data)
        if digest == managed.get(name) or digest == fingerprint(assets[name]):
            return True
        # A branch switch can restore a published release. Recognize it as a
        # preset without authorizing overwrites against a different receipt.
        return (identify or name not in managed) and digest in baselines.get(name, [])

    core = assets.keys() - mobile
    snapshot = {name: get(target, name) for name in core if name.endswith("/SKILL.md")}
    if (sum(known(name, data, identify=True) for name, data in snapshot.items()) < 2
            or not get(target, "knowledge/DOTNET_CSHARP.md")):
        print("SKIP: no recognized .NET preset. Use a preset for a new project.")
        return None
    # The base pack includes maui-mobile. Only the overlay adds the platform skills.
    has_maui = (
        get(target, "knowledge/MAUI_CROSS_PLATFORM.md") is not None
        and any(known(name, get(target, name), identify=True)
                for name in mobile if name.endswith("/SKILL.md")))
    names = assets.keys() if has_maui else core
    print("Profile: " + ("dotnet-maui" if has_maui else "dotnet"))
    for name in sorted(names):
        if name not in snapshot:
            snapshot[name] = get(target, name)
        old = snapshot[name]
        if (old is not None and not known(name, old)) or (old is None and name in managed):
            conflicts.add(name)
            # Remember presence, never adopt the user's custom bytes as owned.
            tracked.setdefault(name, None)
        elif old is not None:
            # Remember existing published files even when their update waits.
            tracked.setdefault(name, fingerprint(old))
    for name in sorted(conflicts):
        print(f"CONFLICT preserved (custom or removed): {name}")

    # A missing guide can block a skill, then its agent and rule, independent of file order.
    requirements = {n: dependencies(n, assets[n]) for n in names if n.endswith(".md")}
    requirements[VALIDATOR] = {n for n in names if n.startswith((AGENTS, RULES, ENTRY))}
    while True:
        deferred = {n for n, deps in requirements.items() if n not in conflicts and deps & conflicts}
        if not deferred:
            break
        for name in sorted(deferred):
            print(f"DEFER (dependency conflict): {name}")
        conflicts.update(deferred)

    def order(name):
        if name == VALIDATOR:
            return (3, name)
        return (2 if name.startswith((AGENTS, RULES)) else 1 if name.endswith("/SKILL.md") else 0, name)

    for name in sorted(names - conflicts, key=order):
        old, new = snapshot[name], assets[name]
        if old is None or fingerprint(old) != fingerprint(new):
            if old and b"\r\n" in old and b"\n" not in old.replace(b"\r\n", b""):
                new = new.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            changes[name] = (old, new)
            print(f"{'NEW' if old is None else 'UPDATE'} {name}")
        tracked[name] = fingerprint(new)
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
    resolved = backup.resolve()
    if (linklike(config / "backups") or linklike(backup)
            or resolved.parent != config / "backups" or not resolved.name.startswith("dotnet-skills-")):
        raise ValueError("Use the printed .NET backup under the selected config directory.")
    backup = resolved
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


def synchronize(base, config, targets, apply, rollback, history=None):
    print("APPLY .NET" if apply else "PREVIEW .NET (no writes)")
    assets, mobile = pack(base)
    baselines = read_object(BASELINES.read_bytes(), "known .NET releases")
    for name, digests in (history or {}).items():
        baselines.setdefault(name, []).extend(digests)
    status = 0
    for target in targets:
        try:
            status = max(status, update_project(assets, baselines, config, target, apply, rollback, mobile))
        except (ValueError, KeyError, OSError) as exc:
            print(f"ERROR: {target}: {exc}")
            status = 2
    return status


def update_project(assets, baselines, config, target, apply, rollback, mobile):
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
        result = plan(target, assets, previous, baselines, mobile)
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
