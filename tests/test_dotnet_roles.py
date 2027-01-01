"""Negative tests for the shipped .NET/MAUI agent and rule contracts."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "setups/dotnet"
MAUI = ROOT / "overlays/maui-cross-platform"
CHECK = BASE / "scripts/validate-setup.py"


class DotnetRoles(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.project = self.root / "example checkout"
        shutil.copytree(BASE, self.project)
        self.reviewer = self.project / ".claude/agents/code-reviewer.md"
        self.rule = self.project / ".claude/rules/tests.md"

    def check(self, *args, error=None):
        result = subprocess.run([sys.executable, "-I", "-B", str(CHECK),
                                 "--target", str(self.project), *map(str, args)],
                                cwd=self.root, capture_output=True, timeout=30, encoding="utf-8")
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1 if error else 0, output)
        if error:
            self.assertIn(error, output)
        return output

    def test_check_preset_without_importing_target_code_or_requiring_private_settings(self):
        (self.project / ".claude/settings.json").unlink()
        (self.project / "CLAUDE.md").unlink()
        (self.project / "scripts/validate-setup.py").write_text("raise RuntimeError('wrong validator')")
        self.check("--pack-only")
        self.check("--pack-only", "--maui-overlay", MAUI)
        self.check(error="missing CLAUDE.md")

    def test_empty_reviewer_and_rule_do_not_pass(self):
        self.reviewer.write_text('---\nname: code-reviewer\ndescription: "Read-only"\n'
                                 'tools: Read, Edit, Write, Bash\nmodel: inherit\n---\n')
        self.rule.write_text('---\npaths:\n  - "**/*.never_in_project"\n---\n')
        output = self.check("--pack-only", error="code-reviewer: invalid tools")
        self.assertIn("tests: empty rule body", output)
        self.assertIn("code-reviewer: missing, empty or duplicate section Workflow", output)
        self.check("--skills-only")  # Compatibility with the narrower legacy mode.

    def test_invalid_agent_metadata_or_escalation_is_rejected(self):
        original = self.reviewer.read_text(encoding="utf-8")
        for field, replacement, issue in (
            ("name: code-reviewer", "name: duplicate", "invalid agent"),
            ("model: sonnet", "model: inherit", "invalid agent"),
            ("tools: Read, Grep, Glob", "tools: Read, Grep, Glob, Bash", "invalid tools"),
            ("tools: Read, Grep, Glob", "tools: Read, Grep, Glob, Write", "invalid tools"),
            ("model: sonnet", "model: sonnet\ntools: Read, Edit", "invalid tools"),
            ("  - code-review", "  - dotnet-feature", "expected one primary skill"),
            ("  - code-review", "  - code-review\n  - test-strategy", "invalid agent"),
            ("## Handoff", "## Other", "section Handoff"),
        ):
            with self.subTest(replacement=replacement):
                self.assertIn(field, original)
                self.reviewer.write_text(original.replace(field, replacement), encoding="utf-8")
                self.check(error=issue)
        self.reviewer.unlink()
        self.check(error="missing agents/code-reviewer.md")

    def test_invalid_rule_paths_and_skill_targets_are_rejected(self):
        self.rule.write_text('---\npaths:\n  - "../outside"\n---\nUse `.claude/skills/not-present/SKILL.md`.\n')
        output = self.check(error="tests: invalid paths")
        self.assertIn("tests: unresolved skill route", output)
        self.rule.unlink()
        self.check(error="missing rules/tests.md")

    def test_separate_overlay_and_installed_overlay_require_their_own_resources(self):
        overlay = self.root / "maui"
        shutil.copytree(MAUI, overlay)
        skill = overlay / ".claude/skills/maui-android-release/SKILL.md"
        skill.unlink()
        self.check("--maui-overlay", overlay, error="maui-android-release: missing SKILL.md")
        shutil.copytree(MAUI, self.project, dirs_exist_ok=True)
        self.check("--pack-only")
        (self.project / ".claude/agents/maui-release-engineer.md").unlink()
        (self.project / ".claude/rules/maui-android-platform.md").unlink()
        (self.project / "knowledge/MAUI_RELEASE_PLAYBOOK.md").unlink()
        report = self.check("--pack-only", error="missing agents/maui-release-engineer.md")
        self.assertIn("missing rules/maui-android-platform.md", report)
        self.assertIn("missing reference knowledge/MAUI_RELEASE_PLAYBOOK.md", report)

    def test_disabled_skill_cannot_be_preloaded(self):
        path = self.project / ".claude/skills/code-review/SKILL.md"
        original = path.read_text(encoding="utf-8")
        path.write_text(original.replace("---\n", "---\ndisable-model-invocation: true\n", 1),
                        encoding="utf-8")
        self.check(error="code-review: disabled for agent use")


if __name__ == "__main__":
    unittest.main()
