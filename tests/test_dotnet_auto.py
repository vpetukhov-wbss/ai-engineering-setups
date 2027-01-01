"""Offline SessionStart lifecycle and simulated public archive, with no live config."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/install-global.py"
AUTO = "ai-engineering-setups/dotnet-auto"
AGENT = ".claude/agents/code-reviewer.md"
RULE = ".claude/rules/dotnet-csharp.md"
SKILL = ".claude/skills/dotnet-feature/SKILL.md"
BASE = "setups/dotnet/"
PREFIX = "ai-engineering-setups-main/"


class AutoRefresh(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.apps = self.root / "my repos"
        self.app = self.apps / "team" / "orders"
        self.config = self.root / "user's profile" / ".claude"
        self.runner = self.config / AUTO
        self.settings = self.config / "settings.json"
        self.config.mkdir(parents=True)
        self.existing = {"model": "custom", "permissions": {"deny": ["Read(./private)"]},
                         "hooks": {"SessionStart": [{"matcher": "clear", "hooks": []}],
                                   "Stop": [{"hooks": []}]}}
        self.settings.write_text(json.dumps(self.existing), encoding="utf-8")
        self.install(self.app)
        self.flags = ("--enable-dotnet-auto", "--projects-root", self.apps)

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, "-B", CLI, "--config-dir", self.config, *args],
                              capture_output=True, timeout=60, encoding="utf-8",
                              env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                                       PYTHONIOENCODING="utf-8"))
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc.stdout

    def install(self, dest, preset="dotnet"):
        dest.mkdir(parents=True)
        (dest / ".git").mkdir()
        subprocess.run([sys.executable, "-B", ROOT / "scripts/install.py", "--preset", preset,
                        "--target", dest, "--apply"], capture_output=True, check=True, timeout=60)

    def archive(self, changes=None):
        data = io.BytesIO()
        policy = json.loads((self.runner / "policy.json").read_bytes())
        with zipfile.ZipFile(data, "w") as z:
            for path in policy["paths"]:
                original = (ROOT / path).read_bytes()
                if path.endswith(".py"):
                    original = b'raise Exception("downloaded code executed")'
                amended = (changes or {}).get(path, original)
                if amended is not None:
                    z.writestr(PREFIX + path, amended)
            for path, extra in (changes or {}).items():
                if path not in policy["paths"]:
                    z.writestr(PREFIX + path, extra)
            z.writestr(PREFIX + BASE + ".claude/settings.json", b"do not deploy")
            z.writestr(PREFIX + "../escape.txt", b"outside")
        return data.getvalue()

    def refresh(self, data, expected=0):
        # Exercise only installed modules from a foreign cwd and a local zip.
        archive = self.root / "fake.zip"
        archive.write_bytes(data)
        code = """import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import dotnet_auto
def fetch():
    Path('fetched').touch()
    return Path(sys.argv[3]).read_bytes()
raise SystemExit(dotnet_auto.refresh(Path(sys.argv[2]),fetch))
"""
        marker = self.root / "fetched"
        marker.unlink(missing_ok=True)
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code,
                                 self.runner, self.config, archive], cwd=self.root, timeout=60,
                                capture_output=True)
        record = self.runner / "last-run.json"
        self.assertEqual(result.returncode, expected,
                         (result.stderr, record.read_bytes() if record.exists() else None))
        self.assertEqual(result.stdout, b"")
        return marker.exists()

    def test_preview_enable_repeat_disable_preserves_user_settings(self):
        original = self.settings.read_bytes()
        self.cli(*self.flags)
        self.assertEqual(self.settings.read_bytes(), original)
        self.assertFalse(self.runner.exists())
        self.cli(*self.flags, "--apply")
        self.cli(*self.flags, "--apply")
        after = json.loads(self.settings.read_bytes())
        hook = after["hooks"]["SessionStart"].pop()
        self.assertEqual(after, self.existing)
        self.assertTrue(hook["hooks"][0]["async"])
        self.assertEqual(hook["matcher"], "startup|resume")
        self.assertIn("dotnet_auto.py", hook["hooks"][0]["command"])
        if os.name == "nt":
            self.assertEqual(hook["hooks"][0]["shell"], "powershell")
            self.assertIn("user''s profile", hook["hooks"][0]["command"])
        self.assertEqual(len(list((self.config / "backups").glob("ai-engineering-setups-*"))), 1)
        self.cli("--disable-dotnet-auto", "--apply")
        self.cli("--disable-dotnet-auto", "--apply")
        self.assertEqual(json.loads(self.settings.read_bytes()), self.existing)
        self.assertFalse(self.refresh(b"disabled"))

    def test_automatic_tree_update_later_projects_and_daily_limit(self):
        self.cli(*self.flags, "--apply")
        later = self.apps / "team" / "mobile"
        other = self.apps / "web"
        self.install(later, "dotnet-maui")
        self.install(other, "angular")
        updates = {BASE + p: (ROOT / BASE / p).read_bytes() + b"\nReviewed change.\n"
                   for p in (AGENT, RULE, SKILL)}
        maui = ".claude/agents/maui-desktop-engineer.md"
        source = "overlays/maui-cross-platform/" + maui
        updates[source] = (ROOT / source).read_bytes() + b"\nMobile update.\n"
        self.assertTrue(self.refresh(self.archive(updates)))
        for repo in (self.app, later):
            for name in (AGENT, RULE, SKILL):
                self.assertIn("Reviewed change.", (repo / name).read_text(encoding="utf-8"))
            for name in (".claude/settings.json", "scripts/validate-setup.py",
                         ".claude/skills/production-readiness/check_candidate.py"):
                self.assertEqual((repo / name).read_bytes(), (ROOT / BASE / name).read_bytes())
        self.assertIn("Mobile update.", (later / maui).read_text(encoding="utf-8"))
        self.assertFalse((self.app / maui).exists())
        self.assertFalse((other / AGENT).exists())
        self.assertFalse(self.refresh(b"second fetch must not occur"))
        self.assertEqual(json.loads((self.runner / "last-run.json").read_bytes())["result"], "success")

    def test_reenrollment_preserves_later_updates_and_handles_offline_root(self):
        second = self.root / "external"
        second.mkdir()
        self.cli(*self.flags, "--projects-root", second, "--apply")
        second.rmdir()
        changed = (ROOT / BASE / RULE).read_bytes() + b"\nNewer upstream document.\n"
        self.refresh(self.archive({BASE + RULE: changed}), expected=2)
        self.cli(*self.flags, "--apply")
        self.assertIn("Newer upstream", (self.app / RULE).read_text(encoding="utf-8"))
        self.assertIn("SKIP unavailable root", (self.runner / "last-run.log").read_text(encoding="utf-8"))

    def test_concurrent_refresh_skips_and_crashed_owner_releases_lock(self):
        self.cli(*self.flags, "--apply")
        code = """import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import dotnet_auto
with (Path(sys.argv[1]) / "refresh.lock").open("a+b") as lock:
    assert dotnet_auto.acquire_lock(lock)
    print("locked", flush=True)
    sys.stdin.read(1)
"""
        with subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", code, self.runner],
                              cwd=self.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True) as owner:
            try:
                self.assertEqual(owner.stdout.readline().strip(), "locked")
                self.assertFalse(self.refresh(b"must not fetch"))
                self.assertFalse((self.runner / "last-run.json").exists())
            finally:
                owner.kill()
                owner.wait(timeout=10)
        self.assertTrue(self.refresh(self.archive()))

    def test_unenrolled_entry_points_block_refresh_only_in_managed_layers(self):
        self.cli(*self.flags, "--apply")
        original = (self.app / RULE).read_bytes()
        updated = original + b"\nReviewed change.\n"
        for path in (BASE + ".claude/skills/new/SKILL.md", BASE + ".claude/agents/new.md",
                     "overlays/maui-cross-platform/.claude/rules/new.md"):
            with self.subTest(path=path):
                (self.runner / "last-run.json").unlink(missing_ok=True)
                self.assertTrue(self.refresh(self.archive({path: b"new", BASE + RULE: updated}), expected=2))
                self.assertEqual((self.app / RULE).read_bytes(), original)
        (self.runner / "last-run.json").unlink()
        self.assertTrue(self.refresh(self.archive({"setups/angular/" + AGENT: b"other", BASE + RULE: updated})))
        self.assertIn(b"Reviewed change.", (self.app / RULE).read_bytes())

    def test_rollback_cannot_leave_a_dangling_hook(self):
        self.cli(*self.flags, "--apply")
        backup, = (self.config / "backups").glob("ai-engineering-setups-*")
        settings = json.loads(self.settings.read_bytes())
        settings["model"] = "later"
        self.settings.write_text(json.dumps(settings))
        self.cli("--rollback", backup, "--apply", expected=2)
        self.assertTrue((self.runner / "dotnet_auto.py").is_file())
        self.cli("--disable-dotnet-auto", "--apply")
        self.assertEqual(json.loads(self.settings.read_bytes()), {**self.existing, "model": "later"})

    def test_refuse_empty_or_overprivileged_pack_before_writes(self):
        self.cli(*self.flags, "--apply")
        agent = (self.app / AGENT).read_bytes()
        skill = (self.app / SKILL).read_bytes()
        for bad in (b"not an archive", self.archive({BASE + SKILL: None}),
                    self.archive({BASE + SKILL: skill + b"\n!`example`\n"}),
                    self.archive({BASE + SKILL: skill.replace(b"name:", b"hooks: {}\nname:")}),
                    self.archive({BASE + RULE: b"", BASE + SKILL: skill + b"\nChanged\n"}),
                    self.archive({BASE + AGENT: agent.replace(b"Read, Grep", b"Read, Edit, Grep")})):
            (self.runner / "last-run.json").unlink(missing_ok=True)
            self.assertTrue(self.refresh(bad, expected=2))
            self.assertEqual((self.app / AGENT).read_bytes(), agent)
            self.assertEqual((self.app / SKILL).read_bytes(), skill)

    def test_preserve_local_content_and_skip_dependent_role(self):
        self.cli(*self.flags, "--apply")
        local = self.app / ".claude/skills/code-review/SKILL.md"
        local.write_bytes(b"custom review")
        original = (self.app / AGENT).read_bytes()
        self.refresh(self.archive({BASE + AGENT: original + b"\nChanged\n"}), expected=1)
        self.assertEqual((self.app / AGENT).read_bytes(), original)
        self.assertEqual(local.read_bytes(), b"custom review")
        self.assertNotIn("custom review", (self.runner / "last-run.log").read_text(encoding="utf-8"))

    def test_private_rollback_and_invalid_options(self):
        for args in [("--enable-dotnet-auto",), (*self.flags, "--harden"),
                     (*self.flags, "--sync-dotnet"), ("--disable-dotnet-auto", "--projects-root", self.apps)]:
            self.cli(*args, "--apply", expected=2)
        original = self.settings.read_bytes()
        self.cli(*self.flags, "--apply")
        backup, = (self.config / "backups").glob("ai-engineering-setups-*")
        self.cli("--rollback", backup, "--apply")
        self.assertEqual(self.settings.read_bytes(), original)
        self.assertFalse((self.runner / "dotnet_auto.py").exists())

    def test_activation_refuses_modified_runner_or_hook(self):
        self.cli(*self.flags, "--apply")
        script = self.runner / "dotnet_auto.py"
        script.write_bytes(b"local edit")
        self.cli(*self.flags, "--apply", expected=2)
        self.assertEqual(script.read_bytes(), b"local edit")
        settings = json.loads(self.settings.read_bytes())
        settings["hooks"]["SessionStart"][-1]["matcher"] = "resume"
        self.settings.write_text(json.dumps(settings))
        self.cli("--disable-dotnet-auto", "--apply", expected=2)
        self.assertEqual(json.loads(self.settings.read_bytes()), settings)
