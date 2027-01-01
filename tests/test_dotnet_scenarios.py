"""Check the evaluation corpus, without invoking a model or grading answers."""
from pathlib import Path
import unittest


HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent / "setups/dotnet/.claude/skills"
# These first components are stable IDs, independent of directory sort order.
GROUPS = (
    "code-review", "efcore-data", "dotnet-feature", "security-review",
    "api-contracts", "test-strategy", "production-readiness", "debug-incident",
    "delivery-infrastructure", "performance-review", "blazor-ui", "maui-mobile",
    "architecture-decision", "requirements-to-solution", "simplify-design",
    "distributed-lock-review", "async-concurrency-review",
)


class DotnetScenarios(unittest.TestCase):
    def table(self, section, columns):
        rows = [line for line in section.splitlines() if line.startswith("|")]
        self.assertEqual(len(rows), 2 + 51)
        self.assertTrue(rows[0].startswith("| ID |"))
        records = {}
        for row in rows[2:]:
            self.assertTrue(row.endswith("|"), row)
            cells = [part.strip() for part in row[1:-1].split("|")]
            self.assertEqual(len(cells), columns, row)
            self.assertTrue(all(cells), row)
            case_id, *values = cells
            self.assertNotIn(case_id, records, row)
            records[case_id] = values
        return records

    def test_three_paired_cases_per_core_skill(self):
        self.assertEqual(len(set(GROUPS)), 17)
        self.assertEqual({p.parent.name for p in SKILLS.glob("*/SKILL.md")}, set(GROUPS))
        expected = {
            f"{group:02d}.{case}": skill
            for group, skill in enumerate(GROUPS, 1)
            for case in range(1, 4)
        }
        text = (HERE / "dotnet-scenarios.md").read_text(encoding="utf-8")
        _, corpus = text.split("\n## Prompts\n")
        questions, key = corpus.split("\n## Scoring key\n")
        prompts = self.table(questions, 3)
        answers = self.table(key, 2)
        self.assertEqual({k: row[0] for k, row in prompts.items()}, expected)
        self.assertEqual(set(answers), set(prompts))


if __name__ == "__main__":
    unittest.main()
