"""Offline tests. All Git operations are confined to disposable repositories."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "setups/dual/.agents/skills/handoff-review/scripts/review.py"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "test@example.invalid")
        self.tracked = self.root / "tracked"
        self.tracked.write_bytes(b"old")
        (self.root / ".gitignore").write_bytes(b"ignored\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD").decode().strip()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env)

    def review(self, *extra, task="TASK-42", code=0, repo=None):
        command = [sys.executable, "-B", str(SCRIPT), "--repo", str(repo or self.root), "--task", task, *extra]
        result = subprocess.run(command, cwd=self.root, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertEqual(result.stdout, b"")
            return result.stderr
        self.assertNotIn(b"secret contents", result.stdout)
        return json.loads(result.stdout)

    def test_clean_stable_no_writes(self):
        def inventory():
            return {p: p.stat().st_mtime_ns for p in self.root.rglob("*")}
        before = inventory()
        report = self.review()
        self.assertEqual(report["changes"], [])
        self.assertEqual(report["head"], report["base"])
        self.assertEqual(report["branch"], "refs/heads/main")
        self.assertEqual(report, self.review("--base", self.base, "--expect", report["digest"]))
        self.assertEqual(before, inventory())
        self.review("--expect", report["digest"], task="TASK-43", code=1)

    def test_index_and_worktree_independent(self):
        self.tracked.write_bytes(b"staged")
        self.git("add", "tracked")
        self.tracked.write_bytes(b"secret contents")
        first = self.review()
        change, = first["changes"]
        self.assertEqual((change["staged"], change["worktree"]), ("M", "M"))
        self.tracked.write_bytes(b"new index only")
        self.git("add", "tracked")
        self.tracked.write_bytes(b"secret contents")
        self.review("--expect", first["digest"], code=1)
        second = self.review()
        self.tracked.unlink()
        self.review("--expect", second["digest"], code=1)
        self.assertEqual(self.review()["changes"][0]["worktree"], "D")

    def test_untracked_binary_and_ignored(self):
        name = "тест -new file"
        binary = self.root / name
        binary.write_bytes(b"\x00\xffsecret contents")
        initial = self.review()
        change, = initial["changes"]
        self.assertEqual((change["path"], change["worktree"]), (name, "?"))
        (self.root / "ignored").write_bytes(b"ignored")
        self.review("--expect", initial["digest"])
        binary.write_bytes(b"\x00\x00secret contents")
        self.review("--expect", initial["digest"], code=1)

    def test_pending_intent_is_distinct_from_a_staged_empty_file(self):
        (self.root / "empty").touch()
        self.git("add", "-N", "empty")
        self.assertIn(b"intent-to-add", self.review(code=2))
        self.git("add", "empty")
        self.assertEqual(self.review()["changes"][0]["staged"], "A")

    def test_commit_and_branch(self):
        initial = self.review()["digest"]
        self.git("checkout", "-q", "--detach")
        self.assertEqual(self.review()["branch"], "DETACHED")
        self.review("--expect", initial, code=1)
        self.git("rm", "-q", "tracked")
        self.git("commit", "-qm", "remove file")
        report = self.review("--base", self.base)
        self.assertEqual(report["changes"][0]["committed"], "D")
        self.review("--expect", report["digest"], code=1)
        self.assertEqual(self.review()["changes"], [])

    def test_invalid_input_and_repo(self):
        self.review("--base=--help", code=2)
        self.review("--base", self.base[:8], code=2)
        self.review("--expect", "123", code=2)
        self.review(task="space ; touch x", code=2)
        self.review(repo=self.root / "missing", code=2)
        sub = self.root / "sub"
        sub.mkdir()
        self.review(repo=sub, code=2)
        self.git("init", "-q", str(sub))
        self.review(repo=sub, code=2)
        self.review(code=2)  # untracked embedded repo

    def test_hidden_and_submodule_entries(self):
        self.git("update-index", "--assume-unchanged", "tracked")
        self.review(code=2)
        self.git("update-index", "--no-assume-unchanged", "tracked")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.base},module")
        self.review(code=2)

    @unittest.skipIf(os.name == "nt", "Symlink privileges vary on Windows.")
    def test_symlink_and_executable_bit(self):
        clean = self.review()["digest"]
        self.tracked.chmod(0o755)
        self.review("--expect", clean, code=1)
        (self.root / "link").symlink_to(self.tracked)
        self.review(code=2)


if __name__ == "__main__":
    unittest.main()
