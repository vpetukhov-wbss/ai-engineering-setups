"""Exercise the CLI against disposable .NET and MAUI worktrees without a Claude session."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
DOTNET = ROOT / "setups/dotnet"
MAUI = ROOT / "overlays/maui-cross-platform"
AGENT = ".claude/agents/qa-automation.md"
RULE = ".claude/rules/tests.md"
SKILL = ".claude/skills/test-strategy/SKILL.md"
GUIDE = "knowledge/TESTING_QA.md"
MOBILE_AGENT = ".claude/agents/maui-ui-qa.md"
MOBILE_RULE = ".claude/rules/maui-xaml-mvvm.md"


def crlf(text):
    return text.replace("\n", "\r\n").encode("utf-8")


# Published entries from bdf2890, independent of Git history or network access.
OLD_AGENT = crlf('''---
name: qa-automation
description: "Use for evaluating test strategy, implementing high-value tests and verifying regressions."
tools: Read, Grep, Glob, Edit, Write, Bash
model: sonnet
---

Build risk-based matrix; test business invariants, authz/tenancy, concurrency, duplicate processing, EF real-provider behavior, API contracts, UI workflows. Keep tests independent and realistic. Report exactly what ran and failed, never claim unrun checks passed; never use production resources.
''')
OLD_RULE = crlf('''---
paths:
  - "tests/**"
  - "**/*Tests.cs"
  - "**/*Test.cs"
---
# Testing rules
- Test business behavior and invariants, including edge, failure, concurrency, cancellation, tenancy and authorization.
- Real external dependencies with disposable containers when valuable; never point test suites at production resources.
- Unit tests quick and deterministic; integration tests isolate mutable state and data; avoid global mutable environment variables when parallelizing.
- No brittle sleeps; use synchronization/Eventually patterns with bounded timeouts for async processing.
- Test fixtures are explicit and readable; don't mock EF LINQ queries where actual relational translation is the risk.
''')
OLD_MOBILE_AGENT = crlf('''---
name: maui-ui-qa
description: "Use for MAUI XAML/Blazor Hybrid screen quality, MVVM behaviors, accessibility and cross-device UI testing."
tools: Read, Grep, Glob, Edit, Write, Bash
model: sonnet
---

# maui-ui-qa

Inspect user journeys, dynamic text, VoiceOver/TalkBack/Narrator, automation IDs, empty/error/loading states, gestures, desktop focus/shortcuts and network/lifecycle disruptions. Prefer measurable real-device outcomes and stable Appium selectors. Report defects by severity, identify actually tested platforms, and distinguish simulator-only from physical-device results.
''')


def snapshot(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


class DotnetPackSync(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.apps = self.root / "source trees"
        self.config = self.root / "profile"

    def cli(self, script, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / script), *map(str, args)],
            cwd=self.root, capture_output=True, timeout=60, encoding="utf-8",
            env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                     CLAUDE_CONFIG_DIR=str(self.config), PYTHONIOENCODING="utf-8"),
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def project(self, name, preset):
        target = self.apps / name
        target.mkdir(parents=True)
        (target / ".git").write_text("gitdir: fixture")
        self.cli("install.py", "--preset", preset, "--no-efficiency", "--target", target, "--apply")
        return target

    def sync(self, *args, expected=0):
        return self.cli("install-global.py", "--sync-dotnet", "--projects-root", self.apps,
                        *args, expected=expected)

    def test_preview_upgrade_repeat_and_rollback_preserve_nonpack_files(self):
        repo = self.project("backend", "dotnet")
        (repo / AGENT).write_bytes(OLD_AGENT)
        (repo / RULE).write_bytes(OLD_RULE)
        (repo / ".claude/settings.json").unlink()
        (repo / ".claude/settings.local.json").write_bytes(b'{"custom":true}')
        (repo / "CLAUDE.md").write_bytes(b"Local project policy")
        before = snapshot(repo)
        preview = self.sync()
        for rel in (AGENT, RULE):
            self.assertIn(rel, preview)
        self.assertEqual(before, snapshot(repo))
        self.assertFalse(self.config.exists())

        self.sync("--apply")
        expected = dict(before)
        for rel in (AGENT, RULE):
            expected[rel] = crlf((DOTNET / rel).read_text(encoding="utf-8"))
            self.assertNotEqual(before[rel], expected[rel])
        self.assertEqual(snapshot(repo), expected)
        self.assertFalse((self.config / "settings.json").exists())
        self.assertFalse((self.config / "hooks").exists())
        self.assertFalse((repo / MOBILE_AGENT).exists())
        self.assertFalse((repo / MOBILE_RULE).exists())
        self.sync("--apply")
        self.assertEqual(snapshot(repo), expected)
        backup, = (self.config / "backups").iterdir()
        self.cli("install-global.py", "--sync-dotnet", "--project", repo,
                 "--rollback", backup, "--apply")
        self.assertEqual(snapshot(repo), before)

    def test_new_mobile_project_under_same_root_gets_overlay_only_when_recognized(self):
        web = self.project("web", "dotnet-angular")
        angular = self.project("unrelated", "angular")
        (web / AGENT).write_bytes(OLD_AGENT)
        unaffected = snapshot(angular)
        self.sync("--apply")
        web_snapshot = snapshot(web)
        self.assertFalse(any(path in web_snapshot for path in (MOBILE_RULE, MOBILE_AGENT)))

        mobile = self.project("new mobile", "dotnet-maui")
        (mobile / MOBILE_AGENT).write_bytes(OLD_MOBILE_AGENT)
        (mobile / MOBILE_RULE).unlink()
        (mobile / ".claude/settings.json").write_bytes(b'{"model":"local"}')
        expected = snapshot(mobile)
        expected[MOBILE_AGENT] = crlf((MAUI / MOBILE_AGENT).read_text(encoding="utf-8"))
        expected[MOBILE_RULE] = (MAUI / MOBILE_RULE).read_bytes()
        self.sync("--apply")
        self.assertEqual(snapshot(mobile), expected)
        self.assertEqual(snapshot(web), web_snapshot)
        self.assertEqual(snapshot(angular), unaffected)

    def test_local_agent_edit_and_deleted_managed_rule_survive_other_updates(self):
        repo = self.project("custom", "dotnet")
        (repo / AGENT).write_bytes(b"LOCAL_AGENT_MARKER")
        (repo / RULE).write_bytes(OLD_RULE)
        out = self.sync("--apply", expected=1)
        self.assertIn(AGENT, out)
        self.assertNotIn("LOCAL_AGENT_MARKER", out)
        self.assertEqual((repo / AGENT).read_bytes(), b"LOCAL_AGENT_MARKER")
        self.assertEqual((repo / RULE).read_bytes(), crlf((DOTNET / RULE).read_text(encoding="utf-8")))
        (repo / RULE).unlink()
        self.sync("--apply", expected=1)
        self.assertFalse((repo / RULE).exists())
        self.assertEqual((repo / AGENT).read_bytes(), b"LOCAL_AGENT_MARKER")
        # A first-adoption conflict is remembered without trusting its bytes.
        (repo / AGENT).unlink()
        self.assertIn("CONFLICT preserved (custom or removed): " + AGENT, self.sync("--apply", expected=1))
        self.assertFalse((repo / AGENT).exists())

    def test_guide_and_entry_conflicts_defer_transitive_dependents(self):
        repo = self.project("review", "dotnet")
        (repo / "knowledge/DATA_OPERATIONS.md").write_bytes(b"custom")
        for name in ("async-concurrency-review", "production-readiness", "architecture-decision"):
            (repo / f".claude/skills/{name}/SKILL.md").write_bytes(b"custom")
        pending = ["knowledge/DISTRIBUTED_LOCKING.md", "scripts/validate-setup.py",
                   ".claude/agents/code-reviewer.md"]
        pending.extend(f".claude/skills/{name}/SKILL.md" for name in
                       ("code-review", "delivery-infrastructure", "requirements-to-solution"))
        for path in pending:
            (repo / path).unlink()
        output = self.sync("--apply", expected=1)
        for path in pending:
            self.assertIn("DEFER (dependency conflict): " + path, output)
            self.assertFalse((repo / path).exists())

    def test_previous_release_identifies_branch_without_overwriting_older_pack(self):
        repo = self.project("switched", "dotnet")
        # Simulate a later release and its receipt, then check out an older tree.
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
            from dotnet_sync import pack, fingerprint, plan
        assets, mobile = pack(DOTNET)
        baselines, managed = {}, {}
        for path, data in assets.items():
            if path.endswith("/SKILL.md") and path not in mobile:
                baselines[path] = [fingerprint(data)]
                assets[path] += b"\nNew release.\n"
                managed[path] = fingerprint(assets[path])
        with patch("builtins.print"):
            changes, tracked, conflicts = plan(repo, assets, {"assets": managed}, baselines, mobile)
        self.assertTrue(conflicts)
        self.assertFalse(changes)
        self.assertEqual(tracked[SKILL], managed[SKILL])

    def test_restore_with_alias_for_parent_but_not_backup_itself(self):
        repo = self.project("restore", "dotnet")
        (repo / RULE).write_bytes(OLD_RULE)
        self.sync("--apply")
        backup, = (self.config / "backups").iterdir()
        alias = self.root / "profile-alias"
        try:
            alias.symlink_to(self.config, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Links unavailable")
        direct = backup.with_name("dotnet-skills-alias")
        direct.symlink_to(backup, target_is_directory=True)
        args = ("install-global.py", "--sync-dotnet", "--project", repo, "--apply", "--rollback")
        self.cli(*args, direct, expected=2)
        self.cli(*args, alias / "backups" / backup.name)
        self.assertEqual((repo / RULE).read_bytes(), OLD_RULE)

    @unittest.skipIf(os.name == "nt", "POSIX mode comparison")
    def test_project_directory_follows_umask(self):
        repo = self.project("shared", "dotnet")
        standard = repo / "standard"
        standard.mkdir()
        folder = (repo / SKILL).parent
        (repo / SKILL).unlink()
        folder.rmdir()
        self.sync("--apply")
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode), stat.S_IMODE(standard.stat().st_mode))
        receipt, = (self.config / "ai-engineering-setups/dotnet").glob("*.json")
        self.assertEqual(stat.S_IMODE(receipt.parent.stat().st_mode) & 0o077, 0)

    def test_dependency_conflict_defers_both_rule_and_agent_until_resolved(self):
        for index, dependency in enumerate((SKILL, GUIDE)):
            with self.subTest(dependency=dependency):
                repo = self.project("app-" + str(index), "dotnet")
                (repo / AGENT).write_bytes(OLD_AGENT)
                (repo / RULE).write_bytes(OLD_RULE)
                (repo / dependency).write_bytes(b"LOCAL_DEPENDENCY_MARKER")
                blocked = snapshot(repo)
                out = self.sync("--apply", expected=1)
                self.assertNotIn("LOCAL_DEPENDENCY_MARKER", out)
                for rel in (AGENT, RULE, SKILL, dependency):
                    self.assertIn(rel, out)
                self.assertEqual(snapshot(repo), blocked)
                (repo / dependency).write_bytes((DOTNET / dependency).read_bytes())
                self.sync("--apply")
                for rel in (AGENT, RULE):
                    self.assertEqual((repo / rel).read_bytes(), crlf((DOTNET / rel).read_text(encoding="utf-8")))
