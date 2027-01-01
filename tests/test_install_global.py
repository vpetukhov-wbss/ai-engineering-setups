"""Offline tests for the one-time global profile and existing-project sync."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "scripts/install-global.py"
INSTALL = ROOT / "scripts/install.py"
RULE = "rules/ai-engineering-efficiency.md"
SKILL = "skills/context-maintenance/SKILL.md"
MANIFEST = "ai-engineering-setups/manifest.json"
READINESS = "skills/production-readiness"
DOTNET = ROOT / "setups/dotnet"
PRESETS = ("dotnet", "dotnet-maui", "angular", "dotnet-angular", "ionic-angular",
           "dotnet-ionic-angular", "aws-agentic-ai", "dual", "wbss")


class GlobalProfileTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home with spaces"
        self.config = self.home / ".claude"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        self.env.pop("CLAUDE_CONFIG_DIR", None)

    def cli(self, script, *args, ok=True, env=None):
        p = subprocess.run([sys.executable, str(script), *map(str, args)], cwd=self.base,
                           env=env or self.env, capture_output=True, text=True, timeout=60, encoding="utf-8")
        if ok:
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        else:
            self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def global_cmd(self, *args, **kwargs):
        return self.cli(GLOBAL, "--config-dir", self.config, *args, **kwargs)

    def put(self, rel, content):
        path = self.config / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode())
        return path

    def settings(self):
        return json.loads((self.config / "settings.json").read_text(encoding="utf-8"))

    def backups(self):
        return sorted((self.config / "backups").glob("ai-engineering-setups-*"))

    def app(self, name, configured=True, worktree=False):
        root = self.base / name
        root.mkdir(parents=True)
        if worktree:
            (root / ".git").write_text("gitdir: elsewhere")
        else:
            (root / ".git").mkdir()
        if configured:
            (root / ".claude").mkdir()
            (root / "CLAUDE.md").write_text("Important product rule.")
        return root

    def test_preview_has_no_filesystem_effect(self):
        result = self.global_cmd("--harden")
        self.assertIn("PREVIEW", result.stdout)
        self.assertFalse(self.config.exists())

    def test_readiness_only_is_self_contained_repeatable_and_reversible(self):
        self.global_cmd("--readiness-only")
        self.assertFalse(self.config.exists())
        settings = self.put("settings.json", b'{"model":"custom","permissions":{"deny":["Read(./private)"]}}')
        rule = self.put("rules/dotnet-code-shape.md", b"Keep my rule")
        original = settings.read_bytes()
        self.global_cmd("--readiness-only", "--apply")
        self.assertEqual(settings.read_bytes(), original)
        self.assertEqual(rule.read_bytes(), b"Keep my rule")
        self.assertFalse((self.config / RULE).exists())
        bundle = self.config / READINESS
        for name in ("SKILL.md", "check_candidate.py"):
            self.assertEqual((bundle / name).read_bytes(), (DOTNET / ".claude" / READINESS / name).read_bytes())
        for name in ("knowledge/PRODUCTION_READINESS.md", "templates/RELEASE_CHECKLIST.md"):
            self.assertEqual((bundle / name).read_bytes(), (DOTNET / name).read_bytes())
        reviewer = self.config / "agents/devops-sre.md"
        self.assertIn("tools: Read, Grep, Glob", reviewer.read_text(encoding="utf-8").splitlines())
        self.global_cmd("--readiness-only", "--apply")
        self.assertEqual(len(self.backups()), 1)
        self.global_cmd("--rollback", self.backups()[0], "--apply")
        self.assertFalse(reviewer.exists())
        self.assertFalse(any(p.is_file() for p in bundle.rglob("*")))
        self.assertFalse((self.config / MANIFEST).exists())
        self.assertEqual(settings.read_bytes(), original)

    def test_readiness_only_keeps_existing_profile_and_local_overrides(self):
        self.global_cmd("--apply")
        manifest = self.config / MANIFEST
        managed = json.loads(manifest.read_bytes())["assets"]
        custom = self.put(f"{READINESS}/SKILL.md", b"Custom review")
        result = self.global_cmd("--readiness-only", "--apply")
        self.assertIn("CONFLICT preserved", result.stdout)
        self.assertEqual(custom.read_bytes(), b"Custom review")
        after = json.loads(manifest.read_bytes())["assets"]
        self.assertTrue(managed.items() <= after.items())
        self.assertNotIn(f"{READINESS}/SKILL.md", after)
        self.assertIn(f"{READINESS}/check_candidate.py", after)
        self.global_cmd("--readiness-only", "--apply", "--harden", ok=False)
        self.global_cmd("--readiness-only", "--apply", "--project", self.app("example"), ok=False)

    def test_apply_and_rerun_preserve_unknown_settings_and_agents(self):
        original = {
            "model": "opus", "effortLevel": "xhigh", "ultracode": True,
            "modelSettings": {"claude-opus-5-5": {"effortLevel": "xhigh", "autoCompactWindow": 150000},
                              "claude-haiku-5-5": {"effortLevel": "low"},
                              "custom-gateway": {"effortLevel": "max"}},
            "env": {"SECRET_SENTINEL": "DO_NOT_PRINT_ME"},
            "permissions": {"defaultMode": "auto", "deny": ["Read(./secret)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo harmless"}]}]},
            "enabledPlugins": {"example@example": True}, "skillOverrides": {"a": "off"},
        }
        original_path = self.put("settings.json", original)
        original_bytes = original_path.read_bytes()
        agent = self.put("agents/custom.md", b"---\nname: custom\nmodel: opus\n---\nAgent")
        memory = self.put("projects/some/memory/MEMORY.md", b"Historical decisions")
        mcp = self.put("mcp.json", b'{"sentinel":"private"}')
        out = self.global_cmd("--apply")
        self.assertNotIn("DO_NOT_PRINT_ME", out.stdout + out.stderr)
        actual = self.settings()
        self.assertEqual(actual["model"], "sonnet")
        self.assertEqual(actual["effortLevel"], "high")
        self.assertFalse(actual["ultracode"])
        self.assertEqual(actual["env"]["CLAUDE_CODE_SUBAGENT_MODEL"], "sonnet")
        self.assertEqual(actual["env"]["SECRET_SENTINEL"], original["env"]["SECRET_SENTINEL"])
        self.assertNotIn("CLAUDE_CODE_SUBAGENT_MODEL_FORCE", actual["env"])
        self.assertEqual(actual["modelSettings"]["claude-sonnet-5-5"]["effortLevel"], "high")
        self.assertEqual(actual["modelSettings"]["claude-opus-5-5"]["autoCompactWindow"], 150000)
        self.assertEqual(actual["modelSettings"]["claude-haiku-5-5"], original["modelSettings"]["claude-haiku-5-5"])
        self.assertEqual(actual["modelSettings"]["custom-gateway"], original["modelSettings"]["custom-gateway"])
        for key in ("permissions", "hooks", "skillOverrides", "enabledPlugins"):
            self.assertEqual(actual[key], original[key])
        self.assertEqual(agent.read_bytes(), b"---\nname: custom\nmodel: opus\n---\nAgent")
        self.assertEqual(memory.read_bytes(), b"Historical decisions")
        self.assertEqual(mcp.read_bytes(), b'{"sentinel":"private"}')
        self.assertTrue((self.config / RULE).is_file())
        self.assertTrue((self.config / SKILL).is_file())
        for skill in ("efficient-task", "failure-root-cause", "evidence-review"):
            self.assertTrue((self.config / f"skills/{skill}/SKILL.md").is_file())
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual((self.backups()[0] / "settings.json").read_bytes(), original_bytes)
        before = original_path.read_bytes()
        self.global_cmd("--apply")
        self.assertEqual(original_path.read_bytes(), before)
        self.assertEqual(len(self.backups()), 1)

    def test_scope_body_preserved_bom_and_crlf(self):
        old = b"\xef\xbb\xbf# Rule\r\nAll details stay.\r\n"
        rule = self.put("rules/dotnet-code-shape.md", old)
        other = self.put("rules/dotnet-async-concurrency.md", b'---\npaths:\n  - "**/*.cs"\n---\nkeep')
        self.global_cmd("--apply")
        after = rule.read_bytes()
        self.assertTrue(after.startswith(b"\xef\xbb\xbf---\r\npaths:\r\n"))
        self.assertTrue(after.endswith(old[3:]))
        self.assertEqual(other.read_bytes(), b'---\npaths:\n  - "**/*.cs"\n---\nkeep')
        self.global_cmd("--apply")
        self.assertEqual(rule.read_bytes(), after)

    def test_harden_is_explicit_and_preserves_other_permissions(self):
        old = {"permissions": {"allow": ["Read(~/**)", "Bash(dotnet test *)"], "deny": ["Edit(./locked)"],
                                "ask": ["Bash(git push *)"]}}
        self.put("settings.json", old)
        self.global_cmd("--apply", "--harden", "--deny-path", self.home / "service.secret")
        actual = self.settings()["permissions"]
        self.assertEqual(actual["allow"], ["Bash(dotnet test *)"])
        self.assertIn("Edit(./locked)", actual["deny"])
        self.assertIn("Read(~/.ssh/**)", actual["deny"])
        self.assertIn("Edit(~/.claude.json)", actual["deny"])
        self.assertTrue(any("service.secret" in x for x in actual["deny"]))
        self.assertEqual(actual["ask"], old["permissions"]["ask"])

    def test_keep_models_and_opt_in_timeout(self):
        self.put("settings.json", {"model": "custom", "effortLevel": "low", "ultracode": True, "env": {"OTHER": "x"}})
        self.global_cmd("--apply", "--keep-models", "--mcp-timeout-ms", 60000)
        actual = self.settings()
        self.assertEqual(actual["model"], "custom")
        self.assertEqual(actual["effortLevel"], "low")
        self.assertTrue(actual["ultracode"])
        self.assertEqual(actual["env"], {"OTHER": "x", "MCP_TIMEOUT": "60000"})

    def test_custom_rule_preserved_but_managed_asset_can_update(self):
        custom = self.put(RULE, b"my custom rule")
        managed = self.put(SKILL, b"previous upstream")
        self.put(MANIFEST, {"version": 1, "assets": {SKILL: hashlib.sha256(managed.read_bytes()).hexdigest()}})
        result = self.global_cmd("--apply")
        self.assertIn("CONFLICT preserved", result.stdout)
        self.assertEqual(custom.read_bytes(), b"my custom rule")
        self.assertEqual(managed.read_bytes(), (ROOT / "global/claude" / SKILL).read_bytes())

    def test_rollback_restores_exact_original_and_skips_later_edits(self):
        settings = self.put("settings.json", b'{"effortLevel":"xhigh"}\n')
        original = settings.read_bytes()
        self.global_cmd("--apply")
        backup = self.backups()[0]
        self.global_cmd("--rollback", backup)
        self.assertNotEqual(settings.read_bytes(), original)
        (self.config / RULE).write_text("Edited after install")
        result = self.global_cmd("--rollback", backup, "--apply")
        self.assertIn("changed after installation", result.stdout)
        self.assertEqual(settings.read_bytes(), original)
        self.assertFalse((self.config / SKILL).exists())
        self.assertEqual((self.config / RULE).read_text(), "Edited after install")

    def test_bad_settings_not_overwritten(self):
        settings = self.put("settings.json", b'{"a":1,"a":2}')
        self.global_cmd("--apply", ok=False)
        self.assertEqual(settings.read_bytes(), b'{"a":1,"a":2}')
        self.assertFalse((self.config / RULE).exists())

    def test_linked_target_refused(self):
        self.config.mkdir(parents=True)
        outside = self.base / "outside"
        outside.mkdir()
        try:
            (self.config / "rules").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks unavailable")
        self.global_cmd("--apply", ok=False)
        self.assertFalse((outside / Path(RULE).name).exists())
        self.assertFalse((self.config / "settings.json").exists())

    def test_scope_from_env_when_config_not_explicit(self):
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(self.config))
        self.cli(GLOBAL, "--apply", env=env)
        self.assertTrue((self.config / RULE).is_file())

    def test_bulk_existing_worktree_config_and_conflicts(self):
        one = self.app("ordinary")
        two = self.app("worktree", worktree=True)
        unmanaged = self.app("unconfigured", configured=False)
        arbitrary = self.base / "regular-folder"
        arbitrary.mkdir()
        (one / ".claude/settings.json").write_text('{"keep":true}')
        (one / ".claude/skills/efficient-task").mkdir(parents=True)
        custom = one / ".claude/skills/efficient-task/SKILL.md"
        custom.write_text("custom")
        self.global_cmd("--projects-root", self.base)
        self.assertFalse((two / ".claude/hooks/quality_guard.py").exists())
        self.global_cmd("--apply", "--projects-root", self.base)
        for repo in one, two:
            self.assertTrue((repo / ".claude/hooks/quality_guard.py").is_file())
            self.assertFalse((repo / ".claude/quality-gates.json").exists())
            self.assertEqual((repo / "CLAUDE.md").read_text(), "Important product rule.")
        self.assertEqual(custom.read_text(), "custom")
        self.assertEqual((one / ".claude/settings.json").read_text(), '{"keep":true}')
        self.assertFalse((unmanaged / ".claude").exists())
        self.assertFalse((arbitrary / ".claude").exists())

    def test_all_presets_default_efficiency_and_optout(self):
        for preset in PRESETS:
            with self.subTest(preset=preset):
                repo = self.app(preset, configured=False)
                self.cli(INSTALL, "--preset", preset, "--target", repo, "--apply")
                self.assertTrue((repo / ".claude/hooks/quality_guard.py").is_file())
                self.assertTrue((repo / ".claude/skills/efficient-task/SKILL.md").is_file())
                self.assertFalse((repo / ".claude/quality-gates.json").exists())
                for rel in (f".claude/{READINESS}/SKILL.md", f".claude/{READINESS}/check_candidate.py",
                            "knowledge/PRODUCTION_READINESS.md", "templates/RELEASE_CHECKLIST.md",
                            ".claude/agents/devops-sre.md"):
                    self.assertEqual((repo / rel).is_file(), preset.startswith("dotnet"), rel)
        optout = self.app("optout", configured=False)
        self.cli(INSTALL, "--preset", "angular", "--target", optout, "--no-efficiency", "--apply")
        self.assertFalse((optout / ".claude/hooks/quality_guard.py").exists())

    def test_project_symlink_parent_is_refused(self):
        repo = self.app("linked", configured=False)
        outside = self.base / "outside"
        outside.mkdir()
        try:
            (repo / ".claude").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks unavailable")
        self.cli(INSTALL, "--efficiency-only", "--target", repo, "--apply", ok=False)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
