#!/usr/bin/env python3
"""Install or update a small user-level Claude efficiency profile, optionally
adding the project efficiency overlay to existing repositories. Use --readiness-only
for a separate .NET release review installation. Preview by default."""
from __future__ import annotations

import argparse
import copy
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # Preview must not create even a script cache.
from profile_io import get, json_bytes, linklike, read_object, safe_path, sha, write

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "global" / "claude"
OVERLAY = ROOT / "overlays" / "claude-efficiency" / ".claude"
SHARED_SKILLS = ("efficient-task", "failure-root-cause", "evidence-review")
DOTNET = ROOT / "setups" / "dotnet"
READINESS = "skills/production-readiness"
READINESS_ASSETS = {
    f"{READINESS}/SKILL.md": DOTNET / ".claude" / READINESS / "SKILL.md",
    f"{READINESS}/check_candidate.py": DOTNET / ".claude" / READINESS / "check_candidate.py",
    f"{READINESS}/knowledge/PRODUCTION_READINESS.md": DOTNET / "knowledge/PRODUCTION_READINESS.md",
    f"{READINESS}/templates/RELEASE_CHECKLIST.md": DOTNET / "templates/RELEASE_CHECKLIST.md",
    "agents/devops-sre.md": DOTNET / ".claude/agents/devops-sre.md",
}
STATE = "ai-engineering-setups/manifest.json"
MODEL_IDS = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2")
RULES = ("rules/dotnet-async-concurrency.md", "rules/dotnet-code-shape.md")
GLOBS = ("**/*.cs", "**/*.razor", "**/*.cshtml", "**/*.xaml", "**/*.csproj", "**/*.sln", "**/*.slnx")
SENSITIVE = ("~/.ssh/**", "~/.claude.json", "~/.claude/.credentials.json",
             "~/.aws/credentials", "~/.git-credentials")


def abs_pattern(path: Path) -> str:
    posix = path.as_posix()
    if os.name == "nt" and re.match(r"^[A-Za-z]:/", posix):
        posix = posix[0].lower() + posix[2:]
    return "//" + posix.lstrip("/")


def update_settings(original: dict, args, home: Path, config: Path) -> dict:
    updated = copy.deepcopy(original)
    if not args.keep_models:
        updated.update(model="sonnet", effortLevel="high", ultracode=False)
        models = updated.setdefault("modelSettings", {})
        if not isinstance(models, dict):
            raise ValueError("settings.modelSettings must be an object.")
        # Canonical IDs from the current documented model lineup and saved models.
        ids = set(MODEL_IDS)
        ids.update(k for k in models if re.fullmatch(r"claude-(sonnet|opus|fable)-[a-zA-Z0-9][a-zA-Z0-9.-]*", k))
        for key in sorted(ids):
            entry = models.setdefault(key, {})
            if not isinstance(entry, dict):
                raise ValueError("A modelSettings entry must be an object.")
            entry["effortLevel"] = "high"
        env = updated.setdefault("env", {})
        if not isinstance(env, dict):
            raise ValueError("settings.env must be an object.")
        env["CLAUDE_CODE_SUBAGENT_MODEL"] = "sonnet"
        for key in ("ANTHROPIC_MODEL", "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE",
                    "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
                    "ANTHROPIC_BASE_URL"):
            if key in env or key in os.environ:
                print(f"NOTICE: {key} may affect effective model settings; inspect /status. Value not printed.")
    if args.mcp_timeout_ms is not None:
        env = updated.setdefault("env", {})
        if not isinstance(env, dict):
            raise ValueError("settings.env must be an object.")
        env["MCP_TIMEOUT"] = str(args.mcp_timeout_ms)
    if args.harden:
        permissions = updated.setdefault("permissions", {})
        if not isinstance(permissions, dict):
            raise ValueError("settings.permissions must be an object.")
        allow = permissions.get("allow", [])
        deny = permissions.setdefault("deny", [])
        if not isinstance(allow, list) or not isinstance(deny, list) or not all(isinstance(x, str) for x in allow + deny):
            raise ValueError("permissions.allow and permissions.deny must be string arrays.")
        broad = {f"Read({abs_pattern(home)}/**)", "Read(~/**)"}
        cmp = str.casefold if os.name == "nt" else lambda x: x
        broad = {cmp(x) for x in broad}
        if "allow" in permissions:
            permissions["allow"] = [x for x in allow if cmp(x.replace("\\", "/")) not in broad]
        paths = list(SENSITIVE)
        if config != home / ".claude":
            paths.append(abs_pattern(config / ".credentials.json"))
        for path in args.deny_path:
            candidate = Path(path).expanduser()
            resolved = candidate.resolve()
            if not candidate.is_absolute() or any(ch in str(resolved) for ch in "*?()[]\n\r"):
                raise ValueError("--deny-path must be a literal absolute credential file path.")
            paths.append(abs_pattern(resolved))
        for path in paths:
            for tool in ("Read", "Edit"):
                rule = f"{tool}({path})"
                if rule not in deny:
                    deny.append(rule)
    return updated


def scope_rule(data: bytes, rel: str) -> bytes:
    # Preserve the exact existing body, including BOM and CRLF. Existing
    # frontmatter is left alone unless empty; custom YAML merits manual review.
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    body = data[len(bom):]
    body.decode("utf-8")
    nl = b"\r\n" if b"\r\n" in body else b"\n"
    if body.startswith(b"---" + nl):
        match = re.match(rb"---\r?\n(.*?)\r?\n---\r?\n", body, re.DOTALL)
        if match and re.search(rb"(?m)^[ \t]*paths\s*:", match.group(1)):
            return data
        if not match or match.group(1).strip():
            print(f"REVIEW existing custom frontmatter (preserved): {rel}")
            return data
        body = body[match.end():]
    header = nl.join([b"---", b"paths:", *[f'  - "{p}"'.encode() for p in GLOBS], b"---", b""])
    return bom + header + body


def profile_assets() -> dict[str, Path]:
    files = {p.relative_to(ASSETS).as_posix(): p for p in ASSETS.rglob("*.md")}
    for name in SHARED_SKILLS:
        relative = f"skills/{name}/SKILL.md"
        files[relative] = OVERLAY / relative
    return files


def plan(root: Path, args):
    changes: dict[str, tuple[bytes | None, bytes]] = {}
    def propose(rel, old, new):
        if old != new:
            changes[rel] = (old, new)
    if not args.readiness_only:
        current = get(root, "settings.json")
        original = read_object(current, "settings.json")
        updated = update_settings(original, args, Path.home().resolve(), root)
        if updated != original:
            propose("settings.json", current, json_bytes(updated))
        else:
            print("UNCHANGED settings.json")
        for rel in RULES:
            old = get(root, rel)
            if old is not None:
                propose(rel, old, scope_rule(old, rel))
    state_data = get(root, STATE)
    state = read_object(state_data, "managed manifest")
    managed = state.get("assets", {})
    if not isinstance(managed, dict):
        raise ValueError("Invalid managed manifest assets.")
    next_managed = dict(managed)
    assets = READINESS_ASSETS if args.readiness_only else profile_assets()
    for rel, asset in sorted(assets.items()):
        if linklike(asset):
            raise ValueError("Unsafe profile asset.")
        old = get(root, rel)
        new = asset.read_bytes()
        if old is not None and old != new and sha(old) != managed.get(rel):
            print(f"CONFLICT preserved (locally customized): {rel}")
            continue
        propose(rel, old, new)
        next_managed[rel] = sha(new)
    new_state = {"version": 1, "assets": next_managed}
    if state != new_state:
        propose(STATE, state_data, json_bytes(new_state))
    return changes


def backup_and_apply(root: Path, changes):
    if not changes:
        print("No global changes needed.")
        return
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    backups = root / "backups"
    if linklike(backups):
        raise ValueError("Refusing symlinked backups directory.")
    backups.mkdir(exist_ok=True, mode=0o700)
    backup = Path(tempfile.mkdtemp(prefix="ai-engineering-setups-", dir=backups))
    entries = []
    for rel, (old, new) in changes.items():
        if get(root, rel) != old:
            raise ValueError(f"Concurrent config edit: {rel}. Re-run preview.")
        if old is not None:
            write(backup, rel, old)
        entries.append({"path": rel, "before": sha(old), "after": sha(new)})
    write(backup, "rollback.json", json_bytes({"version": 1, "config_dir": str(root), "files": entries}))
    print(f"Backup: {backup}", flush=True)
    for rel, (old, new) in changes.items():
        if get(root, rel) != old:
            raise ValueError(f"Concurrent config edit: {rel}. See backup.")
        write(root, rel, new)
    print(f"Applied {len(changes)} global files.")


def rollback(root: Path, backup: Path, apply: bool):
    backup = backup.expanduser().resolve()
    if not backup.is_relative_to(root / "backups") or backup == root / "backups":
        raise ValueError("Use an installer backup directory under the selected config directory.")
    manifest = read_object(get(backup, "rollback.json"), "rollback manifest")
    if manifest.get("version") != 1 or manifest.get("config_dir") != str(root):
        raise ValueError("Backup belongs to a different configuration.")
    allowed = {"settings.json", STATE, *RULES}
    allowed.update(profile_assets())
    allowed.update(READINESS_ASSETS)
    from dotnet_auto import MANAGED
    allowed.update(MANAGED)
    records = manifest.get("files")
    if not isinstance(records, list) or not records:
        raise ValueError("Invalid rollback manifest.")
    coupled = any(isinstance(item, dict) and isinstance(item.get("path"), str)
                  and item["path"] in MANAGED for item in records)
    restore = []
    seen = set()
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError("Invalid rollback entry.")
        rel = record["path"]
        if rel not in allowed or rel in seen:
            raise ValueError("Unexpected or duplicate rollback destination.")
        seen.add(rel)
        present = get(root, rel)
        before = get(backup, rel)
        if sha(before) != record["before"]:
            raise ValueError(f"Backup verification failed: {rel}")
        if sha(present) == record["before"]:
            print(f"ALREADY RESTORED: {rel}")
        elif sha(present) != record["after"]:
            if coupled:
                raise ValueError(f"{rel} changed after installation. Restore cancelled. "
                                 "Use --disable-dotnet-auto to remove the managed hook.")
            print(f"CONFLICT preserved (changed after installation): {rel}")
        else:
            print(f"RESTORE: {rel}")
            restore.append((rel, present, before))
    if apply:
        for rel, present, before in restore:
            if get(root, rel) != present:
                raise ValueError(f"Concurrent config edit: {rel}. Re-run preview.")
            if before is None:
                safe_path(root, rel).unlink()
            else:
                write(root, rel, before)


def project_paths(args):
    targets = set()
    for path in args.project:
        expanded = path.expanduser()
        if linklike(expanded) or not expanded.is_dir():
            raise ValueError("An explicit project must be an existing real directory.")
        targets.add(expanded.resolve())
    for path in args.projects_root:
        folder = path.expanduser().resolve()
        if not folder.is_dir():
            raise ValueError("--projects-root must be an existing directory.")
        for candidate in folder.iterdir():
            if linklike(candidate) or not candidate.is_dir():
                continue
            if (candidate / ".git").exists() and ((candidate / "CLAUDE.md").is_file() or (candidate / ".claude").is_dir()):
                targets.add(candidate.resolve())
    for target in sorted(targets):
        if target == ROOT or ROOT in target.parents or target in ROOT.parents:
            raise ValueError("Do not target the setup repo or its parent.")
        if not (target / ".git").exists():
            raise ValueError("Explicit project target must be a Git checkout or worktree.")
    return sorted(targets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"))
    parser.add_argument("--apply", action="store_true", help="Apply after preview; no network calls.")
    parser.add_argument("--keep-models", action="store_true", help="Preserve model, effort and subagent defaults (custom providers).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sync-dotnet", action="store_true",
                      help="Sync .NET skills, rules and agents in selected projects. Preview by default.")
    mode.add_argument("--enable-dotnet-auto", action="store_true",
                      help="Sync now and install a daily async Claude SessionStart refresh from the public main branch.")
    mode.add_argument("--disable-dotnet-auto", action="store_true",
                      help="Remove only the managed SessionStart refresh and mark the runner disabled.")
    parser.add_argument("--readiness-only", action="store_true",
                        help="Install only the .NET release review, its references, offline check and read-only reviewer.")
    parser.add_argument("--harden", action="store_true", help="Narrow exact whole-home Read allow and add targeted credential denies.")
    parser.add_argument("--deny-path", action="append", default=[], help="Additional literal credential file paths (requires --harden).")
    parser.add_argument("--mcp-timeout-ms", type=int, help="Optional user-level startup timeout; normally leave unchanged.")
    parser.add_argument("--project", action="append", default=[], type=Path, help="Add efficiency overlay to an explicit existing Git checkout.")
    parser.add_argument("--projects-root", action="append", default=[], type=Path, help="Add overlay to configured direct child Git checkouts; repeat for multiple roots.")
    parser.add_argument("--rollback", type=Path, help="Preview/restore unchanged files from an installer backup.")
    args = parser.parse_args()
    if args.readiness_only and (args.rollback or args.project or args.projects_root or args.harden
                                or args.deny_path or args.mcp_timeout_ms is not None):
        parser.error("--readiness-only is separate from profile, project and rollback options.")
    if args.deny_path and not args.harden:
        parser.error("--deny-path requires --harden")
    if args.mcp_timeout_ms is not None and not 1000 <= args.mcp_timeout_ms <= 300000:
        parser.error("--mcp-timeout-ms must be 1000..300000")
    root = args.config_dir.expanduser().resolve()
    if (root == ROOT or root.is_relative_to(ROOT) or ROOT.is_relative_to(root)
            or any((parent / ".git").exists() for parent in (root, *root.parents))):
        parser.error("Use a personal Claude config directory outside Git checkouts (backups may contain credentials).")
    if args.enable_dotnet_auto or args.disable_dotnet_auto:
        if (args.harden or args.keep_models or args.mcp_timeout_ms is not None or args.readiness_only
                or args.project or args.rollback or args.enable_dotnet_auto != bool(args.projects_root)):
            parser.error("Use --enable-dotnet-auto with --projects-root, or --disable-dotnet-auto alone.")
        from dotnet_auto import FOLDER, configure, discover
        from dotnet_sync import synchronize
        roots = []
        for path in args.projects_root:
            raw = path.expanduser()
            folder = raw.resolve()
            if linklike(raw) or not folder.is_dir() or folder.parent == folder or folder.is_relative_to(root):
                parser.error("Use an existing, unlinked workspace folder outside the config directory.")
            if folder not in roots:
                roots.append(folder)
        targets = discover(roots, {ROOT, root})
        changes = configure(root, ROOT, roots, args.enable_dotnet_auto)
        print("APPLY" if args.apply else "PREVIEW (no writes)")
        print("Enable daily SessionStart refresh from public main" if args.enable_dotnet_auto
              else "Disable managed SessionStart refresh")
        for rel in changes:
            print(f"UPDATE global {rel}")
        status = 0
        if args.enable_dotnet_auto and get(root, FOLDER + "/releases.json") is not None:
            print("Already enrolled. Keep newer managed files until the next validated refresh.")
        elif args.enable_dotnet_auto:
            status = synchronize(DOTNET, root, targets, args.apply, None)
            if status == 2:
                print("Resolve project errors before enabling the hook.", file=sys.stderr)
                return status
        if args.apply:
            backup_and_apply(root, changes)
        return status
    if args.sync_dotnet:
        if (args.harden or args.keep_models or args.mcp_timeout_ms is not None
                or args.readiness_only or not (args.project or args.projects_root)):
            parser.error("--sync-dotnet requires --project or --projects-root and no profile changes.")
        if args.rollback and (len(args.project) != 1 or args.projects_root):
            parser.error("Restore one --project per --sync-dotnet --rollback.")
        from dotnet_sync import synchronize
        return synchronize(DOTNET, root, project_paths(args), args.apply, args.rollback)
    if args.rollback:
        if args.project or args.projects_root or args.harden or args.deny_path or args.mcp_timeout_ms:
            parser.error("--rollback is a separate operation.")
        rollback(root, args.rollback, args.apply)
        return 0
    targets = project_paths(args)
    changes = plan(root, args)
    print("APPLY" if args.apply else "PREVIEW (no writes)")
    for rel, (old, new) in changes.items():
        print(f"{'UPDATE' if old is not None else 'NEW'} global {rel}")
    if args.apply:
        backup_and_apply(root, changes)
    status = 0
    for target in targets:
        cmd = [sys.executable, str(ROOT / "scripts/install.py"), "--efficiency-only", "--target", str(target)]
        if args.apply:
            cmd.append("--apply")
        result = subprocess.run(cmd, check=False)
        if result.returncode:
            status = result.returncode
    if args.readiness_only:
        if args.apply:
            print("In a new Claude session, check for conflicts and try /production-readiness staging suggest.")
    else:
        print("Restart Claude sessions; use /status, /effort and /context to verify effective settings.")
    return status


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
