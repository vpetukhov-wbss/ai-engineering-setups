#!/usr/bin/env python3
"""Compare supplied CI and staging records offline. Never authorize a release."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

REVISION = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def reject_nonfinite(value: str) -> None:
    raise ValueError("Invalid JSON number")


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate evidence field")
        result[key] = value
    return result


def compare(target: str, revision: str, digest: str, evidence: dict) -> int:
    failures, gaps = [], []
    required = ("ci", "staging") if target == "production" else ("ci",)
    for name in required:
        record = evidence.get(name)
        if not isinstance(record, dict):
            gaps.append(f"{name} record missing or invalid")
            continue
        run = record.get("run")
        if not isinstance(run, str) or not run.strip():
            gaps.append(f"{name} run reference missing")
        for field, expected, pattern in (("revision", revision, REVISION), ("digest", digest, DIGEST)):
            value = record.get(field)
            if not isinstance(value, str) or not pattern.fullmatch(value):
                gaps.append(f"{name} {field} missing or invalid")
            elif value != expected:
                failures.append(f"{name} {field} mismatch")
        field = "smoke" if name == "staging" else "result"
        if record.get(field) == "failed":
            failures.append(f"{name} {field} failed")
        elif record.get(field) != "passed":
            gaps.append(f"{name} {field} unverified")

    if failures or gaps:
        decision = "NO-GO" if failures else "HOLD"
        print(f"{decision} | {target} | " + " | ".join(failures + gaps))
        return 1 if failures else 2
    print(f"MATCH | {target} | supplied records agree. Verify provenance and remaining gates separately.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("staging", "production"))
    parser.add_argument("--revision", required=True, help="Full lowercase Git commit ID")
    parser.add_argument("--digest", required=True, help="Immutable sha256: digest of the proposed artifact")
    parser.add_argument("--evidence", required=True, type=Path, help="Sanitized local JSON record")
    args = parser.parse_args()
    if not REVISION.fullmatch(args.revision) or not DIGEST.fullmatch(args.digest):
        print("HOLD | invalid candidate revision or digest")
        return 2
    try:
        evidence = json.loads(args.evidence.read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_object, parse_constant=reject_nonfinite)
    except (OSError, ValueError, RecursionError):
        print("HOLD | cannot read unique-key JSON evidence")
        return 2
    if not isinstance(evidence, dict):
        print("HOLD | expected an evidence object")
        return 2
    return compare(args.target, args.revision, args.digest, evidence)


if __name__ == "__main__":
    raise SystemExit(main())
