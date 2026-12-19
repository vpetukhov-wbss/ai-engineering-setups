"""Preview and install the project-local dual and wbss presets."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat
import tempfile

from wbss_roles import generate

START = "<!-- dual-review:start -->"
END = "<!-- dual-review:end -->"


@dataclass(frozen=True)
class Edit:
    path: Path
    old: bytes | None
    new: bytes


def checked(root: Path, name: str) -> Path:
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe path {name}")
    path = root
    for part in relative.parts:
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Linked path {path}")
        if path == root / relative:
            if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                raise ValueError(f"Expected a regular unlinked file at {path}")
        elif not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected a directory at {path}")
    return path


def payload(root: Path, team: bool) -> dict[str, bytes]:
    dual = root / "setups/dual"
    files = [
        ".agents/skills/handoff-review/SKILL.md",
        ".agents/skills/handoff-review/agents/openai.yaml",
        ".agents/skills/handoff-review/scripts/review.py",
        ".claude/skills/handoff-check/SKILL.md",
        "AGENTS.md",
    ]
    data = {rel: checked(dual, rel).read_bytes() for rel in files}
    data["CLAUDE.md"] = b"@AGENTS.md\n"
    if team:
        wbss = root / "setups/wbss"
        data.update(generate(wbss / ".claude/agents"))
        for rel in [".claude/skills/wbss/SKILL.md", ".agents/skills/wbss/SKILL.md",
                    ".agents/skills/wbss/agents/openai.yaml",
                    *(f".claude/agents/{p.stem}.md" for p in (wbss / ".claude/agents").glob("wbss-*.md"))]:
            data[rel] = checked(wbss, rel).read_bytes()
    if not all(blob.strip() for blob in data.values()):
        raise ValueError("Incomplete dual setup")
    return data


def active_lines(text: str) -> list[str]:
    """Ignore Markdown examples and comments. Never append into an open fence."""
    lines = []
    fence = None
    comment = False
    for line in text.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            continue
        if not comment and (match := re.match(r"^ {0,3}(`{3,}|~{3,})", line)):
            fence = match[1]
            continue
        if comment or "<!--" in line:
            for token in re.findall(r"<!--|-->", line):
                comment = token == "<!--"
            continue
        lines.append(line)
    if fence or comment:
        raise ValueError("Close Markdown fences and comments before merging instructions.")
    return lines


def merge(name: str, old: bytes, addition: bytes) -> bytes:
    text = old.decode("utf-8-sig").replace("\r\n", "\n")
    block = addition.decode("utf-8-sig").replace("\r\n", "\n").strip()
    lines = active_lines(text)
    if name == "AGENTS.md":
        if re.search(r"(?m)^\s*@(?:\./)?CLAUDE\.md\b", text):
            raise ValueError("Resolve the reverse import in AGENTS.md first.")
        if START in text or END in text:
            if (text.count(START) == text.count(END) == 1 and block in text
                    and block.splitlines()[1] in lines):
                return old
            raise ValueError("Existing shared instructions differ. Merge the marked block manually.")
    else:
        matches = [line for line in lines if re.fullmatch(r"@(?:\./)?AGENTS\.md[ \t]*", line)]
        occurrences = re.findall(r"@(?:\./)?AGENTS\.md\b", text)
        if len(matches) == len(occurrences) == 1:
            return old
        if occurrences:
            raise ValueError("Use one top-level @AGENTS.md line in CLAUDE.md.")
    ending = b"\r\n" if b"\r\n" in old else b"\n"
    sep = b"" if not old else (ending if old.endswith(b"\n") else ending * 2)
    return old + sep + block.encode().replace(b"\n", ending) + ending


def plan(target: Path, data: dict[str, bytes]) -> list[Edit]:
    if checked(target, "AGENTS.override.md").exists():
        raise ValueError("AGENTS.override.md may shadow AGENTS.md. Reconcile it before installation.")
    edits = []
    for name, content in sorted(data.items()):
        path = checked(target, name)
        old = path.read_bytes() if path.exists() else None
        if old is not None and name in ("CLAUDE.md", "AGENTS.md"):
            content = merge(name, old, content)
        elif old is not None and old != content:
            raise ValueError(f"Conflict at {path}. No files written.")
        if old != content:
            edits.append(Edit(path, old, content))
    return edits


def write(target: Path, edits: list[Edit]) -> None:
    completed = []
    try:
        for edit in edits:
            dest = checked(target, str(edit.path.relative_to(target)))
            dest.parent.mkdir(parents=True, exist_ok=True)
            if edit.old is None:
                with dest.open("xb") as stream:
                    try:
                        stream.write(edit.new)
                        stream.flush()
                    except OSError:
                        stream.close()
                        dest.unlink()
                        raise
            else:
                with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
                    tmp = Path(out.name)
                try:
                    tmp.write_bytes(edit.new)
                    tmp.chmod(stat.S_IMODE(dest.stat().st_mode))
                    if dest.read_bytes() != edit.old:
                        raise ValueError(f"File changed during install: {dest}")
                    os.replace(tmp, dest)
                finally:
                    tmp.unlink(missing_ok=True)
            completed.append(edit)
    except (OSError, ValueError):
        for edit in reversed(completed):
            if (not edit.path.is_symlink() and edit.path.is_file()
                    and edit.path.read_bytes() == edit.new):
                if edit.old is None:
                    edit.path.unlink()
                else:
                    edit.path.write_bytes(edit.old)
        raise


def install(root: Path, target: Path, args, extra: dict[str, bytes] | None = None) -> int:
    if args.overwrite:
        raise ValueError("dual and wbss never accept --overwrite.")
    if args.target.expanduser().is_symlink():
        raise ValueError("Choose the real project directory.")
    data = payload(root, args.preset == "wbss")
    if extra:
        if data.keys() & extra.keys():
            raise ValueError("Overlapping dual and efficiency payloads.")
        data.update(extra)
    edits = plan(target, data)
    print(f"{'APPLY' if args.apply else 'PREVIEW'} {args.preset} in {target}")
    for edit in edits:
        name = edit.path.relative_to(target).as_posix()
        if edit.old is None:
            print("NEW", name)
        else:
            print("APPEND", name)
            print(edit.new[len(edit.old):].decode())
    if not edits:
        print("Up to date.")
        return 0
    if any(edit.old is not None for edit in edits) and not args.merge_instructions:
        note = "Existing instructions require --merge-instructions. No files written."
        if args.apply:
            raise ValueError(note)
        print(note)
    if args.apply:
        write(target, edits)
        print(f"Installed {len(edits)} file changes.")
    else:
        print("Preview only. Review planned changes before --apply.")
    return 0
