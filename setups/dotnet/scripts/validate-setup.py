#!/usr/bin/env python3
"""Validate a .NET pack as data. Never load or execute code from the target."""
from pathlib import Path
import argparse
import json
import re
import sys

CORE = frozenset("""
api-contracts architecture-decision async-concurrency-review blazor-ui code-review
debug-incident delivery-infrastructure distributed-lock-review dotnet-feature efcore-data
maui-mobile performance-review production-readiness requirements-to-solution
security-review simplify-design test-strategy
""".split())
SECTIONS = ("Workflow", "Decisions", "Example", "Verification", "Output")
REFERENCE = re.compile(r"[`(]((?:knowledge|templates|references)/[^`\s)]+)[`)]")


AGENTS = {
    "blazor-ui-engineer": "blazor-ui",
    "code-reviewer": "code-review",
    "devops-sre": "production-readiness",
    "dotnet-implementer": "dotnet-feature",
    "maui-engineer": "maui-mobile",
    "performance-investigator": "performance-review",
    "product-analyst": "requirements-to-solution",
    "qa-automation": "test-strategy",
    "security-auditor": "security-review",
    "solution-architect": "architecture-decision",
}
MAUI_AGENTS = {
    "maui-desktop-engineer": "maui-desktop-release",
    "maui-mobile-architect": "maui-app-architecture",
    "maui-platform-android": "maui-android-release",
    "maui-platform-apple": "maui-ios-release",
    "maui-release-engineer": "production-readiness",
    "maui-ui-qa": "maui-ui-quality",
}
EDITORS = {"blazor-ui-engineer", "dotnet-implementer", "maui-engineer", "qa-automation",
           "maui-desktop-engineer", "maui-platform-android", "maui-platform-apple"}
RULES = ("dotnet-async-concurrency", "dotnet-csharp", "dotnet-distributed-locking",
         "infrastructure", "maui", "razor-blazor", "tests")
MAUI_RULES = ("maui-android-platform", "maui-apple-platform", "maui-desktop-platform",
              "maui-hybrid-ui", "maui-tests-and-distribution", "maui-xaml-mvvm")
MAUI_SKILLS = frozenset("""
maui-android-release maui-app-architecture maui-blazor-hybrid maui-desktop-release
maui-device-test maui-feature maui-ios-release maui-offline-sync maui-toolchain-check maui-ui-quality
""".split())


def has_maui(root):
    # The base maui-engineer and maui-mobile are present even without the overlay.
    for folder, names in (("agents", MAUI_AGENTS), ("rules", MAUI_RULES)):
        if any((root / ".claude" / folder / f"{name}.md").exists() for name in names):
            return True
    return any((root / ".claude/skills" / name).is_dir() for name in MAUI_SKILLS)


def local_file(root, path):
    return path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve())


def reference_exists(root, ref):
    return (re.fullmatch(r"(?:knowledge|templates|references)/[A-Za-z0-9_-]+\.md", ref)
            and local_file(root, root / ref) and (root / ref).read_text(encoding="utf-8-sig").strip())


def check_sections(name, body, titles):
    blocks = re.split(r"^##[ \t]+(.+?)[ \t]*$", body, flags=re.M)
    headings = blocks[1::2]
    return [f"{name}: missing, empty or duplicate section {title}" for title in titles
            if headings.count(title) != 1 or not blocks[2 * headings.index(title) + 2].strip()]


def quoted_text(value):
    # The shipped YAML subset uses JSON-compatible double-quoted strings.
    if not value.startswith('"'):
        return False
    try:
        text = json.loads(value).strip()
        return bool(text) and not text.startswith("#")
    except json.JSONDecodeError:
        return False


def check_skill(root, name, base_pack=None):
    skill = root / ".claude/skills" / name
    path = skill / "SKILL.md"
    if not local_file(root, path):
        return [f"{name}: missing SKILL.md"]
    errors = []
    data = path.read_text(encoding="utf-8-sig")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", data, re.S)
    if not match:
        return [f"{name}: malformed frontmatter"]
    header, body = match.groups()
    # The shipped preset uses one-line scalar fields. Fail closed on duplicates.
    for field in ("name", "description", "argument-hint"):
        values = re.findall(rf"^{field}[ \t]*:(.*)$", header, re.M)
        if field == "argument-hint" and not values:
            continue
        value = values[0].strip() if len(values) == 1 and values[0].startswith(" ") else ""
        valid = value == name if field == "name" else quoted_text(value)
        if not valid:
            errors.append(f"{name}: invalid {field}")
    if not body.strip():
        return errors + [f"{name}: empty body"]
    if re.search(r"^disable-model-invocation:\s*true\b", header, re.I | re.M):
        errors.append(f"{name}: disabled for agent use")
    errors.extend(check_sections(name, body, SECTIONS if name in CORE else ("Procedure", "Output")))
    refs = set(REFERENCE.findall(body))
    if not refs:
        errors.append(f"{name}: missing on-demand reference")
    for ref in refs:
        base = skill if ref.startswith("references/") else root
        if base_pack and ref == "templates/ADR.md":
            base = base_pack  # MAUI architecture uses the .NET base template.
        if not reference_exists(base, ref):
            errors.append(f"{name}: invalid or missing reference {ref}")
    for extra in skill.rglob("*.md"):
        if extra != path and (extra.parent != skill / "references" or
                              extra.relative_to(skill).as_posix() not in refs):
            errors.append(f"{name}: unexpected or unreferenced Markdown {extra.name}")
    return errors


def check_agent(name, header, body, primary):
    # This preset ships a narrow YAML subset. Reject extra keys such as hooks,
    # duplicate tools fields, and unexpected preloads instead of ignoring them.
    errors = check_sections(name, body, ("Workflow", "Handoff"))
    lines = header.splitlines()
    if (len(lines) != 6 or f"name: {name}" not in lines or "model: sonnet" not in lines
            or not any(re.fullmatch(r'description: "[^"\s][^"]*"', line) for line in lines)):
        errors.append(f"{name}: invalid agent name, description, model or extra fields")
    if f"\nskills:\n  - {primary}\n" not in f"\n{header}\n":
        errors.append(f"{name}: expected one primary skill {primary}")
    allowed = {"Read", "Grep", "Glob"}
    if name in EDITORS:
        allowed.update(("Edit", "Write", "Bash"))
    tools = [line[7:].split(", ") for line in lines if line.startswith("tools: ")]
    if len(tools) != 1 or len(tools[0]) != len(allowed) or set(tools[0]) != allowed:
        errors.append(f"{name}: invalid tools, expected {', '.join(sorted(allowed))}")
    return errors


def check_rule(name, header, body):
    errors = []
    lines = header.splitlines()
    patterns = re.findall(r'^  - "([A-Za-z0-9_./*-]+)"$', header, re.M)
    if (not patterns or lines[0] != "paths:" or len(set(patterns)) != len(lines) - 1
            or any(p.startswith("/") or ".." in p.split("/") or p in ("*", "**", "**/*")
                   for p in patterns)):
        errors.append(f"{name}: invalid paths")
    if not any(line.strip() and not line.startswith("#") for line in body.splitlines()):
        errors.append(f"{name}: empty rule body")
    return errors


def check_roles(root, agents, rules, available):
    errors = []
    for folder, names in (("agents", agents), ("rules", rules)):
        for name in names:
            path = root / ".claude" / folder / f"{name}.md"
            if not local_file(root, path):
                errors.append(f"{name}: missing {folder}/{name}.md")
                continue
            data = path.read_text(encoding="utf-8-sig")
            match = re.match(r"^---\n(.*?)\n---\n(.*)$", data, re.S)
            if not match:
                errors.append(f"{name}: malformed frontmatter")
                continue
            header, body = match.groups()
            refs = re.findall(r"`(\.claude/skills/[^`\n]+)`", body)
            if folder == "agents":
                errors.extend(check_agent(name, header, body, agents[name]))
            else:
                errors.extend(check_rule(name, header, body))
                if not refs:
                    errors.append(f"{name}: missing skill route")
            for ref in refs:
                if ref not in available:
                    errors.append(f"{name}: unresolved skill route {ref}")
            for ref in REFERENCE.findall(body):
                if not reference_exists(root, ref):
                    errors.append(f"{name}: invalid or missing reference {ref}")
    return errors


def validate(root, skills_only=False, pack_only=False, maui_overlay=None):
    problems = []
    helper = ".claude/skills/production-readiness/check_candidate.py"
    if not local_file(root, root / helper):
        problems.append(f"missing {helper}")
    for name in sorted(CORE):
        problems.extend(check_skill(root, name))
    if skills_only:
        return problems
    available = {f".claude/skills/{name}/SKILL.md" for name in CORE}
    problems.extend(check_roles(root, AGENTS, RULES, available))
    if maui_overlay or has_maui(root):
        overlay = maui_overlay or root
        for name in sorted(MAUI_SKILLS):
            problems.extend(check_skill(overlay, name, base_pack=root))
        available.update(f".claude/skills/{name}/SKILL.md" for name in MAUI_SKILLS)
        problems.extend(check_roles(overlay, MAUI_AGENTS, MAUI_RULES, available))
    if pack_only:
        return problems
    for rel in ("CLAUDE.md", "knowledge/SOURCES.md"):
        if not local_file(root, root / rel):
            problems.append(f"missing {rel}")
    try:
        path = root / ".claude/settings.json"
        if not local_file(root, path):
            raise ValueError("missing or linked settings.json")
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(settings, dict):
            raise ValueError("expected settings object")
        permissions = settings.get("permissions", {})
        if not isinstance(permissions, dict):
            raise ValueError("expected permissions object")
        if not isinstance(permissions.get("deny", []), list):
            problems.append("expected permissions.deny array")
    except (OSError, ValueError) as exc:
        problems.append(f"settings: {exc}")
    for directory in ("agents", "rules", "skills"):
        for path in (root / ".claude" / directory).rglob("*.md"):
            if directory == "skills" and (path.name != "SKILL.md" or path.parent.name in CORE):
                continue  # Overlay skills can have their own resources and formats.
            if not local_file(root, path):
                problems.append(f"invalid or linked file: {path}")
                continue
            header, sep, body = path.read_text(encoding="utf-8-sig").partition("\n---\n")
            if not header.startswith("---\n") or not sep:
                problems.append(f"{path}: malformed frontmatter")
            if directory != "rules" and ("description:" not in header or "name:" not in header):
                problems.append(f"{path}: missing name/description")
            if directory == "skills" and not body.strip():
                problems.append(f"{path}: empty body")
    return problems


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--skills-only", action="store_true", help="Check just the 17 core skills.")
    mode.add_argument("--pack-only", action="store_true", help="Check skills, agents and rules without project settings.")
    cli.add_argument("--target", type=Path, default=Path(__file__).resolve().parents[1],
                     help="Read the pack from this checkout without executing its scripts.")
    cli.add_argument("--maui-overlay", type=Path, help="Require a MAUI overlay from a separate source directory.")
    args = cli.parse_args()
    if args.skills_only and args.maui_overlay:
        cli.error("--maui-overlay requires the full or pack-only check.")
    problems = validate(args.target, args.skills_only, args.pack_only, args.maui_overlay)
    for problem in problems:
        print("ERROR:", problem)
    if problems:
        sys.exit(1)
    scope = f"{len(CORE)} core .NET skills, sections and installed references"
    if not args.skills_only:
        scope += ", agent permissions and rule routing"
        if args.maui_overlay or has_maui(args.target):
            scope += " including MAUI"
    print(f"PASS: {scope}. No model evaluation.")
