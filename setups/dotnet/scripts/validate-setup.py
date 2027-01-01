#!/usr/bin/env python3
"""Check the .NET preset and its installed references without executing any skill."""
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


def check_skill(root, name):
    skill = root / ".claude/skills" / name
    path = skill / "SKILL.md"
    if not path.is_file():
        return [f"{name}: missing SKILL.md"]
    errors = []
    data = path.read_text(encoding="utf-8-sig")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", data, re.S)
    if not match:
        return [f"{name}: malformed frontmatter"]
    header, body = match.groups()
    # The shipped preset uses one-line scalar fields. Fail closed on duplicates.
    for field in ("name", "description"):
        values = re.findall(rf"^{field}:[ \t]*(.*)$", header, re.M)
        value = values[0].strip().strip("\"'").strip() if len(values) == 1 else ""
        if not value or value.startswith("#") or (field == "name" and value != name):
            errors.append(f"{name}: invalid {field}")
    if not body.strip():
        return errors + [f"{name}: empty body"]
    blocks = re.split(r"^##[ \t]+(.+?)[ \t]*$", body, flags=re.M)
    headings = blocks[1::2]
    for title in SECTIONS:
        if headings.count(title) != 1 or not blocks[2 * headings.index(title) + 2].strip():
            errors.append(f"{name}: missing, empty or duplicate section {title}")
    refs = set(REFERENCE.findall(body))
    if not refs:
        errors.append(f"{name}: missing on-demand reference")
    for ref in refs:
        base = skill if ref.startswith("references/") else root
        resource = base / ref
        if (not re.fullmatch(r"(?:knowledge|templates|references)/[A-Za-z0-9_-]+\.md", ref)
                or resource.is_symlink() or not resource.resolve().is_relative_to(base.resolve())
                or not resource.is_file() or not resource.read_text(encoding="utf-8-sig").strip()):
            errors.append(f"{name}: invalid or missing reference {ref}")
    for extra in skill.rglob("*.md"):
        if extra != path and (extra.parent != skill / "references" or
                              extra.relative_to(skill).as_posix() not in refs):
            errors.append(f"{name}: unexpected or unreferenced Markdown {extra.name}")
    return errors


def validate(root, skills_only=False):
    problems = []
    helper = ".claude/skills/production-readiness/check_candidate.py"
    if not (root / helper).is_file():
        problems.append(f"missing {helper}")
    for name in sorted(CORE):
        problems.extend(check_skill(root, name))
    if skills_only:
        return problems
    for rel in ("CLAUDE.md", "knowledge/SOURCES.md"):
        if not (root / rel).is_file():
            problems.append(f"missing {rel}")
    try:
        settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8-sig"))
        if not isinstance(settings["permissions"]["deny"], list):
            problems.append("expected permissions.deny array")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        problems.append(f"settings: {exc}")
    for directory in ("agents", "rules", "skills"):
        for path in (root / ".claude" / directory).rglob("*.md"):
            if directory == "skills" and (path.name != "SKILL.md" or path.parent.name in CORE):
                continue  # Overlay skills can have their own resources and formats.
            header, sep, body = path.read_text(encoding="utf-8-sig").partition("\n---\n")
            if not header.startswith("---\n") or not sep:
                problems.append(f"{path}: malformed frontmatter")
            if directory != "rules" and ("description:" not in header or "name:" not in header):
                problems.append(f"{path}: missing name/description")
            if directory == "skills" and not body.strip():
                problems.append(f"{path}: empty body")
    return problems


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--skills-only", action="store_true", help="Check just the .NET skill pack in a mixed checkout.")
    problems = validate(root, cli.parse_args().skills_only)
    for problem in problems:
        print("ERROR:", problem)
    if problems:
        sys.exit(1)
    print(f"PASS: {len(CORE)} core .NET skills, sections and installed references. No model evaluation.")
