"""Test WBSS role conversion without a running model."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python 3.10, before the standard library TOML reader
    tomllib = None

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from wbss_roles import generate

SOURCE = ROOT / "setups/wbss/.claude/agents"


def parse_toml(data):
    text = data.decode("utf-8")
    if tomllib is not None:
        return tomllib.loads(text)
    # This producer writes just one quoted string per line.
    return {k: json.loads(v) for k, v in
            (line.split(" = ", 1) for line in text.splitlines())}


class RoleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.roles = shutil.copytree(SOURCE, Path(temp.name) / "agents")
        self.qa = self.roles / "wbss-qa.md"

    def test_ten_profiles_have_only_the_required_fields(self):
        before = {p.stem: p.read_bytes() for p in self.roles.iterdir()}
        outputs = generate(self.roles)
        self.assertEqual(len(outputs), 10)
        self.assertEqual(set(outputs), {f".codex/agents/{n}.toml" for n in before})
        for path, data in outputs.items():
            with self.subTest(path=path):
                role = parse_toml(data)
                self.assertEqual(set(role), {"name", "description", "developer_instructions"})
                self.assertEqual(role["name"], Path(path).stem)
                self.assertIn("Само четене.", role["description"])
                self.assertIn("Работи само с четене", role["developer_instructions"])
                self.assertNotIn("Редактирай само", role["developer_instructions"])
        self.assertEqual(outputs, generate(self.roles))
        self.assertEqual(before, {p.stem: p.read_bytes() for p in self.roles.iterdir()})

    def test_engineers_are_reviewers(self):
        outputs = generate(self.roles)
        topics = {"fullstack-a": "авторизация", "fullstack-b": "сериализация",
                  "frontend": "достъпността"}
        for name, topic in topics.items():
            role = parse_toml(outputs[f".codex/agents/wbss-{name}.toml"])
            self.assertIn(topic, role["developer_instructions"])
            self.assertNotIn("режим build", role["developer_instructions"])

    def test_card_text_cannot_add_toml_fields(self):
        suffix = '\n\n"QA" \\ test\nmodel = "example"\n[features]'
        with self.qa.open("a", encoding="utf-8") as file:
            file.write(suffix)
        profile = parse_toml(generate(self.roles)[".codex/agents/wbss-qa.toml"])
        self.assertIn(suffix, profile["developer_instructions"])
        self.assertNotIn("model", profile)
        self.assertNotIn("features", profile)

    def test_unknown_or_missing_role_is_rejected(self):
        fake = self.roles / "wbss-other.md"
        shutil.copyfile(self.qa, fake)
        with self.assertRaises(ValueError):
            generate(self.roles)
        fake.unlink()
        self.qa.unlink()
        with self.assertRaises(ValueError):
            generate(self.roles)

    def test_invalid_identity_permissions_or_body_are_rejected(self):
        original = self.qa.read_text(encoding="utf-8")
        for data in (original.replace("wbss-qa", "wbss-other"),
                     original.replace("Glob", "Glob, Write"),
                     original.split("\n---\n")[0] + "\n---\n  "):
            self.qa.write_text(data, encoding="utf-8")
            with self.assertRaises(ValueError):
                generate(self.roles)

    def test_linked_source_is_rejected(self):
        self.qa.unlink()
        try:
            self.qa.symlink_to(SOURCE / self.qa.name)
        except OSError as exc:
            self.skipTest(f"Cannot create symlinks on this host: {exc}")
        with self.assertRaises(ValueError):
            generate(self.roles)


if __name__ == "__main__":
    unittest.main()
