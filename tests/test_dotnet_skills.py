"""Offline regression checks for .NET skill packaging, validation and managed refresh."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "setups/dotnet"
CLI = ROOT / "scripts/install-global.py"
CHECK = "scripts/validate-setup.py"
EF = ".claude/skills/efcore-data/SKILL.md"
DOC = "knowledge/DATA_OPERATIONS.md"
PRESETS = ("dotnet", "dotnet-maui", "dotnet-angular", "dotnet-ionic-angular")

# One published, pre-rewrite entry from 9fb5c77. Windows checkout line endings.
OLD = """---
name: efcore-data
description: "Design and review EF Core persistence, indexing, concurrency, data ownership, migrations, and SQL performance."
---

# EF Core data review
- Read provider/version, DbContext lifetime, mappings, SQL constraints and migration history; do not assume DBMS.
- Validate tenant ownership, unique constraints, FKs, optimistic concurrency and required transaction boundaries.
- For reads: projection, index use, N+1 risk, AsNoTracking as suited, paging order, query translation, split-vs-single query.
- For writes: concurrency token/row version, idempotency, single SaveChanges vs transaction, rollback/side effects.
- For migrations: expand/contract, data backfill, downtime estimate, large table lock, backup/restore and deployment compatibility.
- For data faults: reproduce with real provider and Testcontainers; do not depend only on InMemory EF tests.
- Recommend performance claims only with representative query plans/timings; describe measurement steps when unavailable.
- Reference `knowledge/EFCORE_DATABASES.md`.
""".replace("\n", "\r\n").encode()


def files(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class DotnetSkills(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = self.root / "private config"
        self.apps = self.root / "apps"
        self.target = self.apps / "one"
        shutil.copytree(BASE, self.target)
        (self.target / ".git").write_text("gitdir: worktree")

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.root, timeout=60,
                              encoding="utf-8", capture_output=True, env=self.env())
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def env(self):
        import os
        return dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root), PYTHONIOENCODING="utf-8")

    def sync(self, *args, expected=0):
        return self.cli(CLI, "--sync-dotnet", "--config-dir", self.config, *args, expected=expected)

    def test_installed_resource_closure_in_all_four_presets(self):
        for preset in PRESETS:
            with self.subTest(preset=preset):
                repo = self.apps / preset
                repo.mkdir()
                self.cli(ROOT / "scripts/install.py", "--target", repo, "--preset", preset, "--apply")
                self.cli(repo / CHECK)
                for entry in (BASE / ".claude/skills").glob("*/SKILL.md"):
                    self.assertEqual((repo / entry.relative_to(BASE)).read_bytes(), entry.read_bytes())

    def test_validator_rejects_empty_body_bad_name_missing_section_and_invalid_paths(self):
        path = self.target / EF
        text = path.read_text(encoding="utf-8")
        for changed, expected in (
            (text.split("\n---\n", 1)[0] + "\n---\n", "empty body"),
            (text.replace("name: efcore-data", "name: different"), "invalid name"),
            (text.replace("## Verification", "## Elsewhere"), "section Verification"),
            (text.replace(DOC, "knowledge/missing.md"), "missing reference"),
            (text.replace(DOC, "knowledge/../CLAUDE.md"), "missing reference"),
        ):
            with self.subTest(expected=expected):
                path.write_text(changed, encoding="utf-8")
                self.assertIn(expected, self.cli(self.target / CHECK, expected=1))
        path.unlink()
        self.assertIn("efcore-data: missing SKILL.md", self.cli(self.target / CHECK, expected=1))

    def test_validator_requires_bare_name_and_quoted_routing_text(self):
        path = self.target / EF
        text = path.read_text(encoding="utf-8")
        description = next(line for line in text.splitlines() if line.startswith("description:"))
        for value in ("null", "true", "[unfinished", '"unterminated', '"   "', '"ok" junk',
                      '"first"\ndescription: "duplicate"'):
            with self.subTest(value=value):
                path.write_text(text.replace(description, "description: " + value), encoding="utf-8")
                self.assertIn("invalid description", self.cli(self.target / CHECK, expected=1))
        path.write_text(text.replace("name: efcore-data", 'name: "efcore-data"'), encoding="utf-8")
        self.assertIn("invalid name", self.cli(self.target / CHECK, expected=1))
        path.write_text(text.replace(description, description + "\nargument-hint: null"), encoding="utf-8")
        self.assertIn("invalid argument-hint", self.cli(self.target / CHECK, expected=1))

    def test_settings_optional_permissions_and_deny_are_type_checked(self):
        path = self.target / ".claude/settings.json"
        for settings in ({"model": "sonnet"}, {"permissions": {}}, {"permissions": {"deny": []}}):
            with self.subTest(settings=settings):
                path.write_text(json.dumps(settings), encoding="utf-8")
                self.cli(self.target / CHECK)
        for settings, reason in (([], "settings object"), ({"permissions": None}, "permissions object"),
                                 ({"permissions": {"deny": "all"}}, "permissions.deny array")):
            with self.subTest(settings=settings):
                path.write_text(json.dumps(settings), encoding="utf-8")
                self.assertIn(reason, self.cli(self.target / CHECK, expected=1))

    def test_linked_markdown_belongs_to_the_skill_without_frontmatter(self):
        path = self.target / EF
        ref = path.parent / "references/query.md"
        ref.parent.mkdir()
        ref.write_text("# A scoped example")
        self.cli(self.target / CHECK, expected=1)
        with path.open("a", encoding="utf-8") as f:
            f.write("\nSee `references/query.md` for the query.\n")
        self.cli(self.target / CHECK)
        ref.unlink()
        self.cli(self.target / CHECK, expected=1)

    def test_recognized_bulk_upgrade_crlf_preview_rerun_and_restore(self):
        (self.target / EF).write_bytes(OLD)
        (self.target / DOC).unlink()
        (self.target / ".claude/settings.json").unlink()  # Often ignored across worktrees.
        original = files(self.target)
        other = self.apps / "plain"
        (other / ".git").mkdir(parents=True)
        (other / "CLAUDE.md").write_bytes(b"untouched")
        unknown = files(other)
        args = ("--projects-root", self.apps)
        self.assertIn("UPDATE " + EF, self.sync(*args))
        self.assertEqual(original, files(self.target))
        self.assertFalse(self.config.exists())
        self.assertIn("SKIP", self.sync(*args, "--apply"))
        self.assertEqual(unknown, files(other))
        self.assertEqual((self.target / EF).read_bytes(),
                         (BASE / EF).read_text(encoding="utf-8").replace("\n", "\r\n").encode())
        self.cli(self.target / CHECK, "--skills-only")
        self.assertEqual(set(files(self.target)), set(original) | {Path(DOC)})
        self.assertFalse((self.config / "settings.json").exists())
        self.assertIn("No changes needed", self.sync(*args, "--apply"))
        backup, = (self.config / "backups").iterdir()
        undo = ("--project", self.target, "--rollback", backup)
        self.sync(*undo)
        self.assertTrue((self.target / DOC).is_file())
        self.sync(*undo, "--apply")
        self.assertEqual(original, files(self.target))
        self.sync(*undo, "--apply")
        self.assertEqual(original, files(self.target))

    def test_custom_content_and_deleted_managed_files_survive(self):
        (self.target / EF).write_bytes(b"CUSTOM CONTENT")
        args = ("--project", self.target, "--apply")
        out = self.sync(*args, expected=1)
        self.assertIn("CONFLICT", out)
        self.assertNotIn("CUSTOM CONTENT", out)
        (self.target / DOC).unlink()
        self.assertIn("DEFER", self.sync(*args, expected=1))
        self.assertFalse((self.target / DOC).exists())
        self.assertEqual((self.target / EF).read_bytes(), b"CUSTOM CONTENT")

    def test_resource_conflict_defers_old_entry(self):
        (self.target / EF).write_bytes(OLD)
        (self.target / DOC).write_bytes(b"")
        self.assertIn("DEFER", self.sync("--project", self.target, "--apply", expected=1))
        self.assertEqual((self.target / EF).read_bytes(), OLD)
        self.assertEqual((self.target / DOC).read_bytes(), b"")

    def test_future_update_uses_last_installed_fingerprint(self):
        import hashlib
        args = ("--project", self.target, "--apply")
        self.sync(*args)
        receipt, = (self.config / "ai-engineering-setups/dotnet").glob("*.json")
        state = json.loads(receipt.read_bytes())
        state["assets"][EF] = hashlib.sha256(b"intermediate release").hexdigest()
        receipt.write_text(json.dumps(state), encoding="utf-8")
        (self.target / EF).write_bytes(b"intermediate release")
        self.sync(*args)
        self.assertEqual((self.target / EF).read_bytes(), (BASE / EF).read_bytes())

    def test_rollback_preflights_edits_project_and_tampered_backup(self):
        (self.target / EF).write_bytes(OLD)
        (self.target / DOC).unlink()
        self.sync("--project", self.target, "--apply")
        backup, = (self.config / "backups").iterdir()
        other = self.apps / "other"
        (other / ".git").mkdir(parents=True)
        self.sync("--project", other, "--rollback", backup, "--apply", expected=2)
        undo = ("--project", self.target, "--rollback", backup, "--apply")
        (self.target / EF).write_bytes(b"post-upgrade customization")
        post = files(self.target)
        self.assertIn("changed after sync", self.sync(*undo, expected=2))
        self.assertEqual(post, files(self.target))
        (backup / EF).write_bytes(b"unexpected")
        self.assertIn("Invalid backup", self.sync(*undo, expected=2))
        self.assertEqual(post, files(self.target))

    def test_no_mixed_profile_changes(self):
        for flags in (("--readiness-only",), ("--harden",), ("--mcp-timeout-ms", "60000")):
            self.sync("--project", self.target, "--apply", *flags, expected=2)
        self.sync("--apply", expected=2)
        self.assertFalse(self.config.exists())

    def test_links_do_not_redirect_writes_or_prevent_other_updates(self):
        other = self.apps / "two"
        shutil.copytree(self.target, other)
        (other / EF).write_bytes(OLD)
        outside = self.root / "unrelated"
        outside.mkdir()
        shutil.rmtree(self.target / "knowledge")
        try:
            (self.target / "knowledge").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Links unavailable")
        self.sync("--projects-root", self.apps, "--apply", expected=2)
        self.assertEqual(files(outside), {})
        self.assertNotEqual((other / EF).read_bytes(), OLD)
