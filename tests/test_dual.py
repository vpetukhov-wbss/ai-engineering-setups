"""Exercise installs in temporary application directories only."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/install.py"
REVIEW = ".agents/skills/handoff-review/scripts/review.py"
OVERLAY = ROOT / "overlays/claude-efficiency"
EFFICIENCY = {p.relative_to(OVERLAY) for p in OVERLAY.rglob("*")
              if p.is_file() and p.relative_to(OVERLAY).as_posix() != "README.md"
              and "__pycache__" not in p.parts and p.suffix not in {".pyc", ".pyo"}}


class DualInstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.target = self.root / "example project"
        self.target.mkdir()

    def install(self, *args, preset="wbss", success=True):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPT, "--preset", preset, "--target", self.target, *args],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, success, result)
        return result.stdout + result.stderr

    def snapshot(self):
        return {p.relative_to(self.target): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.target.rglob("*") if p.is_file()}

    def test_preview_install_repeat(self):
        self.install()
        self.assertEqual(list(self.target.iterdir()), [])
        self.install("--apply")
        original = self.snapshot()
        self.assertEqual(len([p for p in original if p not in EFFICIENCY]), 29)
        self.assertTrue(EFFICIENCY.issubset(original))
        self.assertEqual(len(list(self.target.glob(".claude/agents/wbss-*.md"))), 10)
        self.assertTrue((self.target / ".claude/agents/lean-code-reviewer.md").is_file())
        self.assertEqual(len(list(self.target.glob(".codex/agents/*.toml"))), 10)
        self.assertFalse((self.target / ".codex/config.toml").exists())
        self.assertFalse((self.target / ".claude/settings.json").exists())
        self.assertIn("Up to date", self.install("--apply"))
        self.assertEqual(self.snapshot(), original)

    def test_generic_then_wbss(self):
        self.install("--apply", preset="dual")
        initial = self.snapshot()
        self.assertEqual(len([p for p in initial if p not in EFFICIENCY]), 6)
        self.assertTrue(EFFICIENCY.issubset(initial))
        self.assertFalse((self.target / ".codex").exists())
        self.install("--apply")
        after = self.snapshot()
        self.assertEqual(len([p for p in after if p not in EFFICIENCY]), 29)
        self.assertTrue(EFFICIENCY.issubset(after))
        for key in initial:
            self.assertEqual(initial[key], after[key])

    def test_legacy_preset_still_installs_and_is_preserved(self):
        self.install("--apply", preset="angular")
        original = self.snapshot()
        self.assertNotIn(Path("AGENTS.md"), original)
        self.install("--apply", success=False)
        self.assertEqual(self.snapshot(), original)
        self.install("--apply", "--merge-instructions")
        after = self.snapshot()
        for key in original:
            if key == Path("CLAUDE.md"):
                self.assertTrue(after[key][0].startswith(original[key][0]))
                self.assertEqual(after[key][0].count(b"@AGENTS.md"), 1)
            else:
                self.assertEqual(after[key], original[key])

    def test_efficiency_optout_and_conflict_is_atomic(self):
        custom = self.target / ".claude/skills/efficient-task/SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(b"custom workflow")
        original = self.snapshot()
        self.install("--apply", success=False)
        self.assertEqual(self.snapshot(), original)
        self.install("--apply", "--no-efficiency")
        self.assertEqual(custom.read_bytes(), b"custom workflow")
        self.assertTrue((self.target / "AGENTS.md").exists())
        self.assertFalse((self.target / ".claude/hooks/quality_guard.py").exists())

    def test_explicit_merge_keeps_crlf_and_existing_import(self):
        agents = self.target / "AGENTS.md"
        agents.write_bytes(b"Existing\r\nKeep me")
        claude = self.target / "CLAUDE.md"
        claude.write_bytes(b"@./AGENTS.md\r\nProject rules\r\n")
        prior = self.snapshot()
        self.install("--apply", success=False)
        self.install("--apply", "--overwrite", success=False)
        self.assertEqual(self.snapshot(), prior)
        self.install("--apply", "--merge-instructions")
        self.assertTrue(agents.read_bytes().startswith(b"Existing\r\nKeep me\r\n"))
        self.assertNotIn(b"\n", agents.read_bytes().replace(b"\r\n", b""))
        self.assertEqual(self.snapshot()[Path("CLAUDE.md")], prior[Path("CLAUDE.md")])
        self.install("--apply")
        self.assertEqual(agents.read_bytes().count(b"<!-- dual-review:start -->"), 1)

    def test_crlf_source_can_be_installed_twice(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from dual import merge
        content = (ROOT / "setups/dual/AGENTS.md").read_text().replace("\n", "\r\n").encode()
        merged = merge("AGENTS.md", b"Keep\r\n", content)
        self.assertNotIn(b"\r\r", merged)
        self.assertEqual(merge("AGENTS.md", merged, content), merged)

    def test_inactive_import_or_unclosed_markup_does_not_count(self):
        for value in (b"```md\n@AGENTS.md\n```", b"<!--\n@AGENTS.md\n-->",
                      b"~~~example\n@AGENTS.md\n~~~", b"\n```text\n", b"<!--"):
            (self.target / "CLAUDE.md").write_bytes(value)
            original = self.snapshot()
            self.install("--apply", "--merge-instructions", success=False)
            self.assertEqual(original, self.snapshot())

    def test_preview_does_not_log_existing_text(self):
        (self.target / "CLAUDE.md").write_bytes(b"private project name")
        preview = self.install()
        self.assertNotIn("private project", preview)
        self.assertIn("@AGENTS.md", preview)

    def test_conflict_stops_every_write(self):
        cfg = self.target / ".codex/agents/wbss-ux.toml"
        cfg.parent.mkdir(parents=True)
        cfg.write_bytes(b"keep")
        original = self.snapshot()
        self.install("--apply", "--merge-instructions", success=False)
        self.assertEqual(original, self.snapshot())
        self.assertFalse((self.target / ".claude").exists())

    def test_override_ambiguous_import_and_edited_block(self):
        for name, value in [("AGENTS.override.md", b"local"), ("AGENTS.md", b"@CLAUDE.md"),
                            ("CLAUDE.md", b"@AGENTS.md\n@AGENTS.md\n"),
                            ("AGENTS.md", b"<!-- dual-review:start -->\nmodified")]:
            with self.subTest(name=name):
                path = self.target / name
                path.write_bytes(value)
                original = self.snapshot()
                self.install("--apply", "--merge-instructions", success=False)
                self.assertEqual(original, self.snapshot())
                path.unlink()

    @unittest.skipIf(os.name == "nt", "Symlink privileges vary on Windows.")
    def test_symlink_cannot_escape(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.target / ".agents").symlink_to(outside, target_is_directory=True)
        self.install("--apply", success=False)
        self.assertFalse(list(outside.iterdir()))
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_installed_handoff_is_bound_to_the_actual_change(self):
        self.install("--apply")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.target, env=env)

        git("init", "-q", "-b", "main")
        git("config", "core.autocrlf", "false")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "base")
        base = git("rev-parse", "HEAD").decode().strip()
        new = self.target / "new.py"
        new.write_bytes(b"answer = 42\n")
        command = [sys.executable, "-I", "-B", REVIEW, "--repo", ".", "--task",
                   "TASK-42", "--base", base]
        report = json.loads(subprocess.check_output(command, cwd=self.target, env=env))
        self.assertEqual([x["path"] for x in report["changes"]], ["new.py"])
        verify = command + ["--expect", report["digest"]]
        for _ in range(2):
            self.assertEqual(json.loads(subprocess.check_output(verify, cwd=self.target, env=env)), report)
        new.write_bytes(b"answer = 43\n")
        stale = subprocess.run(verify, cwd=self.target, env=env, capture_output=True)
        self.assertEqual(stale.returncode, 1)
        self.assertIn(b"mismatch", stale.stderr)
