"""Offline behavior of the optional .NET evidence comparison."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DOTNET = Path(__file__).resolve().parents[1] / "setups/dotnet"
CHECK = DOTNET / ".claude/skills/production-readiness/check_candidate.py"
REVISION = "a" * 40
DIGEST = "sha256:" + "b" * 64


class ReleaseCandidateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sanitized evidence.json"
        identity = {"revision": REVISION, "digest": DIGEST}
        self.data = {
            "ci": {**identity, "run": "build-482", "result": "passed"},
            "staging": {**identity, "run": "smoke-97", "smoke": "passed"},
        }

    def check(self, target, expected, *, revision=REVISION, digest=DIGEST, raw=None):
        content = raw if raw is not None else json.dumps(self.data).encode()
        self.path.write_bytes(content)
        command = [sys.executable, "-B", str(CHECK), target, "--revision", revision,
                   "--digest", digest, "--evidence", str(self.path)]
        p = subprocess.run(command, cwd=self.path.parent, capture_output=True, timeout=15, text=True)
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        self.assertEqual(self.path.read_bytes(), content)
        self.assertNotIn("DO_NOT_PRINT", p.stdout + p.stderr)
        return p.stdout

    def test_pre_staging_needs_ci_but_no_future_smoke_result(self):
        del self.data["staging"]
        self.assertIn("MATCH", self.check("staging", 0))
        self.assertIn("HOLD", self.check("production", 2))
        del self.data["ci"]
        self.assertIn("ci record", self.check("staging", 2))

    def test_documented_example_matches_without_claiming_approval(self):
        guide = (DOTNET / "knowledge/PRODUCTION_READINESS.md").read_text(encoding="utf-8")
        example = guide.split("```json\n", 1)[1].split("\n```", 1)[0]
        self.assertEqual(json.loads(example), self.data)
        report = self.check("production", 0)
        self.assertIn("MATCH", report)
        self.assertNotIn("GO", report)

    def test_same_commit_rebuilt_or_different_commit_is_blocking(self):
        self.data["staging"]["digest"] = "sha256:" + "c" * 64
        self.check("staging", 0)
        self.assertIn("staging digest mismatch", self.check("production", 1))
        self.data["ci"]["revision"] = "f" * 40
        self.assertIn("ci revision mismatch", self.check("staging", 1))

    def test_confirmed_failure_takes_precedence_over_missing_proof(self):
        self.data["staging"]["smoke"] = "failed"
        self.data["ci"].pop("run")
        report = self.check("production", 1)
        self.assertTrue(report.startswith("NO-GO"))
        self.assertNotIn("HOLD", report)
        self.assertIn("staging smoke failed", report)
        self.assertIn("ci run reference", report)
        self.data["ci"]["result"] = "failed"
        self.assertIn("ci result failed", self.check("staging", 1))

    def test_incomplete_or_unrecognized_evidence_is_never_success(self):
        for key, value in (("smoke", "skipped"), ("smoke", True), ("run", " "),
                           ("digest", "latest"), ("revision", ["DO_NOT_PRINT"])):
            with self.subTest(key=key, value=value):
                original = self.data["staging"][key]
                self.data["staging"][key] = value
                self.assertIn("HOLD", self.check("production", 2))
                self.data["staging"][key] = original
        self.check("staging", 2, revision="main")
        self.check("production", 2, digest="latest")

    def test_malformed_and_duplicate_records_do_not_leak_input(self):
        valid = json.dumps(self.data).encode()
        duplicate = valid.replace(b'"run":', b'"run":"DO_NOT_PRINT","run":')
        nonfinite = valid.replace(b'"ci":', b'"unexpected": NaN, "ci":')
        for raw in (b"[]", b"DO_NOT_PRINT", duplicate, nonfinite):
            with self.subTest(raw=raw):
                self.assertIn("HOLD", self.check("staging", 2, raw=raw))
