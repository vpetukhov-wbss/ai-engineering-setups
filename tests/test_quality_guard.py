#!/usr/bin/env python3
"""Offline regression tests for efficiency quality guard and activation script."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlays" / "claude-efficiency"
GUARD = OVERLAY / ".claude" / "hooks" / "quality_guard.py"
ACTIVATE = OVERLAY / "scripts" / "activate_quality_hook.py"


class QualityGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "app"
        self.root.mkdir()
        (self.root / ".claude" / "hooks").mkdir(parents=True)
        (self.root / "scripts").mkdir()
        shutil.copy2(GUARD, self.root / ".claude/hooks/quality_guard.py")
        shutil.copy2(ACTIVATE, self.root / "scripts/activate_quality_hook.py")
        shutil.copy2(OVERLAY / ".claude/quality-gates.example.json",
                     self.root / ".claude/quality-gates.example.json")
        self.env = os.environ.copy()
        self.env["CLAUDE_QUALITY_STATE_DIR"] = str(Path(self.temp.name) / "receipts")
        self.env["HOME"] = str(Path(self.temp.name) / "home")
        self.env["USERPROFILE"] = self.env["HOME"]
        self.env.pop("CLAUDE_CONFIG_DIR", None)
        self.run_cmd(["git", "init"], check=True)
        self.run_cmd(["git", "config", "user.email", "test@example.com"], check=True)
        self.run_cmd(["git", "config", "user.name", "Quality Test"], check=True)
        (self.root / "src.ts").write_text("export const n = 1;\n")
        self.run_cmd(["git", "add", "src.ts"], check=True)
        self.run_cmd(["git", "commit", "-m", "baseline"], check=True)

    def run_cmd(self, args, data=None, check=False):
        result = subprocess.run(args, cwd=self.root, input=data, text=True,
                                capture_output=True, env=self.env, check=False, timeout=60)
        if check:
            self.assertEqual(result.returncode, 0, f"{args}: {result.stderr}\n{result.stdout}")
        return result

    def guard(self, mode, payload=None):
        return self.run_cmd([sys.executable, ".claude/hooks/quality_guard.py", mode],
                            json.dumps(payload or {}) if mode == "stop" else None)

    def activate(self, apply=False):
        return self.run_cmd([sys.executable, "scripts/activate_quality_hook.py"] +
                            (["--apply"] if apply else []))

    def configure(self, success=True):
        cfg = {
            "version": 1, "enabled": True,
            "checks": [{"id": "test-command",
                        "argv": [sys.executable, "-c", "print('OK')" if success else "raise SystemExit(4)"],
                        "timeout_seconds": 30}]
        }
        (self.root / ".claude/quality-gates.json").write_text(json.dumps(cfg))

    def slow_check(self, timeout_seconds):
        """A check whose child process leaves a second file behind unless it is ended too."""
        started = Path(self.temp.name) / "started"
        survived = Path(self.temp.name) / "survived"
        child = ("import sys,time;from pathlib import Path;Path(sys.argv[1]).touch();"
                 "time.sleep(8);Path(sys.argv[2]).touch()")
        parent = ("import subprocess,sys,time;"
                  f"subprocess.Popen([sys.executable,'-c',{child!r},{str(started)!r},{str(survived)!r}]);"
                  "time.sleep(60)")
        (self.root / ".claude/quality-gates.json").write_text(json.dumps({
            "version": 1, "enabled": True,
            "checks": [{"id": "slow", "argv": [sys.executable, "-c", parent],
                        "timeout_seconds": timeout_seconds}]}))
        return started, survived

    def stop_hooks(self):
        settings = json.loads((self.root / ".claude/settings.json").read_text())
        return [hook for item in settings["hooks"]["Stop"] for hook in item["hooks"]]

    def test_timeout_ends_the_processes_a_check_started(self):
        started, survived = self.slow_check(timeout_seconds=5)
        result = self.guard("verify")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("TimeoutExpired", result.stdout)
        time.sleep(6)
        self.assertTrue(started.exists())
        self.assertFalse(survived.exists())

    @unittest.skipIf(os.name == "nt", "Windows has no catchable termination signal")
    def test_terminating_verify_ends_the_running_check(self):
        started, survived = self.slow_check(timeout_seconds=60)
        process = subprocess.Popen([sys.executable, ".claude/hooks/quality_guard.py", "verify"], cwd=self.root,
                                   env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        deadline = time.monotonic() + 30
        while not started.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        self.assertTrue(started.exists())
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=30), 128 + signal.SIGTERM)
        time.sleep(10)
        self.assertFalse(survived.exists())

    def test_installed_and_example_hooks_run_from_a_subfolder(self):
        self.assertEqual(self.activate(apply=True).returncode, 0)
        example = json.loads((OVERLAY / ".claude/settings.efficiency.example.json").read_text())
        self.configure()
        (self.root / "src.ts").write_text("export const n = 2;\n")
        folder = self.root / "src" / "deep"
        folder.mkdir(parents=True)
        examples = example["hooks"]["Stop"][0]["hooks"]
        hooks = self.stop_hooks()
        if os.name != "nt":
            hooks += examples  # It names python3. On Windows the activator writes py -3 instead.
        for hook in (*hooks, *examples):
            self.assertIn("args", hook, "Exec form: the path placeholder needs no shell or quoting.")
        for hook in hooks:
            args = [a.replace("${CLAUDE_PROJECT_DIR}", str(self.root)) for a in hook["args"]]
            result = subprocess.run([hook["command"], *args], cwd=folder, input="{}", text=True,
                                    capture_output=True, env=self.env, check=False, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            answer = json.loads(result.stdout)
            self.assertEqual(answer["decision"], "block")
            # The command Claude is told to run has to work from the subfolder too.
            self.assertIn((self.root / ".claude/hooks/quality_guard.py").resolve().as_posix(), answer["reason"])

    def shells(self):
        """The shells Claude Code runs commands in on this platform, each reading the command from stdin."""
        if os.name != "nt":
            return [["bash"]]
        git_bash = Path(shutil.which("git")).parents[1] / "bin" / "bash.exe"  # Not the WSL bash in System32.
        return [[str(git_bash)], ["powershell", "-NoProfile", "-NonInteractive", "-Command", "-"]]

    def test_suggested_command_survives_shell_characters_in_the_path(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 2;\n")
        for name in ("app $HOME `touch injected` $(touch injected)", "First O'Neil"):
            odd = Path(self.temp.name) / name
            self.root.rename(odd)
            self.root = odd
            folder = self.root / "src"
            folder.mkdir(exist_ok=True)
            command = next(line for line in json.loads(self.guard("stop").stdout)["reason"].splitlines()
                           if line.startswith(("python3 ", "py -3 ")))
            for shell in self.shells():
                with self.subTest(name=name, shell=shell[0]):
                    result = subprocess.run(shell, input=command + "\n", cwd=folder, capture_output=True,
                                            text=True, env=self.env, check=False, timeout=90)
                    self.assertIn("QUALITY PASS", result.stdout, command + "\n" + result.stderr)
        self.assertEqual(list(Path(self.temp.name).rglob("injected")), [])

    def test_activator_updates_the_older_relative_hook(self):
        launcher = "py -3" if os.name == "nt" else "python3"
        settings = self.root / ".claude/settings.json"
        keep = {"type": "command", "command": "echo OK"}
        settings.write_text(json.dumps({"hooks": {"Stop": [
            {"hooks": [keep]},
            {"hooks": [{"type": "command", "command": f"{launcher} .claude/hooks/quality_guard.py stop",
                        "timeout": 10}]}]}}))
        # A backup of an earlier activation is already there and must not stop the update.
        digest = hashlib.sha256(str(self.root.resolve()).encode()).hexdigest()[:16]
        backups = Path(self.env["HOME"]) / ".claude" / "settings-backups"
        backups.mkdir(parents=True)
        (backups / f"{digest}-pre-efficiency.json").write_text("{}")
        result = self.activate(apply=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        hooks = self.stop_hooks()
        self.assertEqual(len(hooks), 2)
        self.assertEqual(hooks[0], keep)
        self.assertIn("${CLAUDE_PROJECT_DIR}/.claude/hooks/quality_guard.py", hooks[1]["args"])
        self.assertEqual(len(list(backups.glob("*pre-efficiency.json"))), 2)
        self.assertEqual(self.activate(apply=True).returncode, 0)
        self.assertEqual(self.stop_hooks(), hooks)

    def test_disabled_default_does_not_block(self):
        (self.root / "src.ts").write_text("export const n = 2;\n")
        self.assertEqual(self.guard("stop").stdout, "")

    def test_blocks_until_successful_verification_then_invalidates_on_edit(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 2;\n")
        blocked = self.guard("stop")
        self.assertEqual(blocked.returncode, 0)
        self.assertEqual(json.loads(blocked.stdout)["decision"], "block")
        verification = self.guard("verify")
        self.assertEqual(verification.returncode, 0, verification.stdout + verification.stderr)
        self.assertIn("QUALITY PASS", verification.stdout)
        self.assertEqual(self.guard("stop").stdout, "")
        self.assertTrue(json.loads(self.guard("status").stdout)["receipt_valid"])
        (self.root / "src.ts").write_text("export const n = 3;\n")
        self.assertEqual(json.loads(self.guard("stop").stdout)["decision"], "block")

    def test_failed_checks_do_not_issue_receipt(self):
        self.configure(success=False)
        (self.root / "new.cs").write_text("class A {}")
        self.assertEqual(self.guard("verify").returncode, 1)
        self.assertEqual(json.loads(self.guard("stop").stdout)["decision"], "block")

    def test_stop_active_allows_honest_blocked_response(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 4;\n")
        self.assertIn("QUALITY NOT VERIFIED",
                      json.loads(self.guard("stop", {"stop_hook_active": True}).stdout)["systemMessage"])

    def test_activator_preserves_other_hooks_and_existing_permissions(self):
        settings = self.root / ".claude/settings.json"
        original = {"permissions": {"deny": ["Bash(rm -rf *)"]},
                    "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo OK"}]}]}}
        settings.write_text(json.dumps(original))
        self.assertEqual(self.activate().returncode, 0)
        self.assertEqual(json.loads(settings.read_text()), original)
        result = self.activate(apply=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = json.loads(settings.read_text())
        self.assertEqual(updated["permissions"], original["permissions"])
        self.assertEqual(len(updated["hooks"]["Stop"]), 2)
        self.assertTrue((self.root / ".claude/quality-gates.json").exists())
        self.assertFalse(json.loads((self.root / ".claude/quality-gates.json").read_text())["enabled"])
        self.assertEqual(self.activate(apply=True).returncode, 0)
        self.assertEqual(len(json.loads(settings.read_text())["hooks"]["Stop"]), 2)
        self.assertEqual(len(list((Path(self.env["HOME"]) / ".claude" / "settings-backups").glob("*pre-efficiency.json"))), 1)

    def test_activator_rejects_duplicate_settings_or_enabled_example(self):
        settings = self.root / ".claude/settings.json"
        original = b'{"permissions": {}, "permissions": {"deny": []}}'
        settings.write_bytes(original)
        self.assertNotEqual(self.activate(apply=True).returncode, 0)
        self.assertEqual(settings.read_bytes(), original)
        settings.unlink()
        (self.root / ".claude/quality-gates.example.json").write_bytes(b'{"enabled":true}')
        self.assertNotEqual(self.activate(apply=True).returncode, 0)
        self.assertFalse(settings.exists())
        self.assertFalse((self.root / ".claude/quality-gates.json").exists())

    def test_activator_rejects_linked_config_before_writing(self):
        outside = Path(self.temp.name) / "outside.json"
        outside.write_bytes(b'{"enabled":true}')
        config = self.root / ".claude/quality-gates.json"
        try:
            config.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation unavailable")
        self.assertNotEqual(self.activate(apply=True).returncode, 0)
        self.assertFalse((self.root / ".claude/settings.json").exists())
        self.assertEqual(outside.read_bytes(), b'{"enabled":true}')

    def test_receipt_invalidated_when_base_commit_changes(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 2;\n")
        self.assertEqual(self.guard("verify").returncode, 0)
        (self.root / "README.md").write_text("A new base commit.")
        self.run_cmd(["git", "add", "README.md"], check=True)
        self.run_cmd(["git", "commit", "-m", "other change"], check=True)
        self.assertFalse(json.loads(self.guard("status").stdout)["receipt_valid"])
        self.assertEqual(json.loads(self.guard("stop").stdout)["decision"], "block")

    def test_clean_tree_receipts_are_bound_to_head(self):
        # Track the fixture's installer script. Claude settings are outside the
        # source snapshot so no untracked source change remains.
        self.run_cmd(["git", "add", "scripts/activate_quality_hook.py"], check=True)
        self.run_cmd(["git", "commit", "-m", "track helper"], check=True)
        self.configure()
        self.assertEqual(self.guard("verify").returncode, 0)
        data = json.loads(self.guard("status").stdout)
        self.assertFalse(data["changed_code"])
        self.assertTrue(data["receipt_valid"])
        self.run_cmd(["git", "commit", "--allow-empty", "-m", "new base"], check=True)
        self.assertFalse(json.loads(self.guard("status").stdout)["receipt_valid"])
        self.assertEqual(self.guard("stop").stdout, "")

    def test_index_only_change_invalidates_and_partial_staging_cannot_pass(self):
        self.configure()
        source = self.root / "src.ts"
        original = source.read_bytes()
        source.write_bytes(b"export const n = 2;\n")
        self.assertEqual(self.guard("verify").returncode, 0)
        self.run_cmd(["git", "add", "src.ts"], check=True)
        source.write_bytes(original)
        data = json.loads(self.guard("status").stdout)
        self.assertTrue(data["changed_code"])
        self.assertFalse(data["receipt_valid"])
        result = self.guard("verify")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("staged and working", result.stdout)

    def test_native_and_razor_source_changes_are_detected(self):
        self.configure()
        for filename in ("Native.swift", "Platform.kt", "View.cshtml", "AndroidManifest.xml", "Strings.resx",
                         "Dockerfile", "Dockerfile.api", "worker.Dockerfile"):
            with self.subTest(filename=filename):
                self.assertEqual(self.guard("verify").returncode, 0)
                path = self.root / filename
                path.write_bytes(b"changed")
                self.assertFalse(json.loads(self.guard("status").stdout)["receipt_valid"])
                self.assertEqual(json.loads(self.guard("stop").stdout)["decision"], "block")

    def test_config_modified_during_check_cannot_issue_receipt(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 3;\n")
        config = self.root / ".claude/quality-gates.json"
        data = json.loads(config.read_text())
        data["checks"][0]["argv"] = [sys.executable, "-c",
            "import json;from pathlib import Path;p=Path('.claude/quality-gates.json');c=json.loads(p.read_text());c['extra']='changed';p.write_text(json.dumps(c))"]
        config.write_text(json.dumps(data))
        self.assertNotEqual(self.guard("verify").returncode, 0)
        self.assertFalse(json.loads(self.guard("status").stdout)["receipt_valid"])

    def test_invalid_config_cannot_be_passed(self):
        self.configure()
        (self.root / "src.ts").write_text("export const n = 6;\n")
        self.assertEqual(self.guard("verify").returncode, 0)
        (self.root / ".claude/quality-gates.json").write_text("{ broken json")
        self.assertNotEqual(self.guard("verify").returncode, 0)
        self.assertEqual(json.loads(self.guard("stop").stdout)["decision"], "block")


if __name__ == "__main__":
    unittest.main()
