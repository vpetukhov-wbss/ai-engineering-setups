"""Shared path checks, state parsing and atomic file writes for the profile CLI."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile


def sha(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key; resolve the configuration before updating.")
        value[key] = item
    return value


def read_object(data: bytes | None, label: str) -> dict:
    try:
        value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_object) if data is not None else {}
    except (ValueError, UnicodeError) as exc:
        # Never echo credential-bearing config or a JSON parse snippet.
        raise ValueError(f"{label} is not valid unique-key JSON.") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object.")
    return value


def linklike(path: Path) -> bool:
    # Windows directory junctions/ReparsePoints also matter.
    try:
        return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) &
                                         getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except FileNotFoundError:
        return False


def safe_path(root: Path, relative: str) -> Path:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.drive:
        raise ValueError("Invalid relative destination.")
    current = root
    for i, part in enumerate(rel.parts):
        current = current / part
        if linklike(current):
            raise ValueError(f"Refusing link or junction: {relative}")
        if current.exists() and i < len(rel.parts) - 1 and not current.is_dir():
            raise ValueError(f"Parent is not a directory: {relative}")
    if not current.resolve().is_relative_to(root):
        raise ValueError(f"Destination escapes config directory: {relative}")
    if current.exists() and not current.is_file():
        raise ValueError(f"Destination is not a file: {relative}")
    return current


def get(root: Path, rel: str) -> bytes | None:
    path = safe_path(root, rel)
    return path.read_bytes() if path.exists() else None


def write(root: Path, rel: str, data: bytes, *, private: bool = True):
    dest = safe_path(root, rel)
    dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700 if private else 0o777)
    mode = stat.S_IMODE(dest.stat().st_mode) if dest.exists() else (0o600 if private else 0o644)
    fd, filename = tempfile.mkstemp(prefix=".ai-setup-", dir=dest.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(filename, mode)
        os.replace(filename, dest)
    finally:
        Path(filename).unlink(missing_ok=True)
