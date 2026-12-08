"""Validation tests for the Tanduna contributor quest catalog."""
from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
QUESTS_PATH = ROOT / "tanduna" / "quests.json"
REQUIRED_FIELDS = (
    "id",
    "title",
    "milestone",
    "quarter",
    "ladders_to",
    "objective",
    "acceptance_criteria",
    "scope_paths",
    "test_command",
    "expected_deliverable",
    "difficulty",
    "status",
    "labels",
    "issue_url",
)
VALID_DIFFICULTIES = {"good first issue", "medium", "hard"}
VALID_QUARTERS = {"Q1", "Q2", "Q3", "Q4"}
VALID_STATUSES = {"open", "completed"}


class QuestCatalogTests(unittest.TestCase):
    def test_quest_catalog_schema_and_scope_paths(self) -> None:
        self.assertTrue(QUESTS_PATH.is_file(), "tanduna/quests.json must exist")
        data = json.loads(QUESTS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema_version"), 1)
        self.assertEqual(data.get("project"), "research-continuum")
        self.assertEqual(data.get("license"), "AGPL-3.0-only")
        self.assertIsInstance(data.get("vision_summary"), str)
        self.assertTrue(data["vision_summary"].strip())

        quests = data.get("quests")
        self.assertIsInstance(quests, list)
        self.assertGreaterEqual(len(quests), 1)

        seen_ids: set[str] = set()
        seen_titles: set[str] = set()
        seen_issue_urls: set[str] = set()
        for quest in quests:
            for field in REQUIRED_FIELDS:
                self.assertIn(field, quest, f"Missing {field} in {quest.get('id')}")
            qid = quest["id"]
            self.assertNotIn(qid, seen_ids, f"Duplicate quest id: {qid}")
            seen_ids.add(qid)
            title = quest["title"].strip()
            self.assertTrue(title)
            self.assertNotIn(title.casefold(), seen_titles, f"Duplicate quest title: {title}")
            seen_titles.add(title.casefold())

            self.assertIn(quest["difficulty"], VALID_DIFFICULTIES)
            self.assertIn(quest["status"], VALID_STATUSES)
            self.assertIn(quest["quarter"], VALID_QUARTERS)
            self.assertIsInstance(quest["ladders_to"], str)
            self.assertTrue(quest["ladders_to"].strip())
            self.assertIsInstance(quest["acceptance_criteria"], list)
            self.assertGreaterEqual(len(quest["acceptance_criteria"]), 2)
            for item in quest["acceptance_criteria"]:
                self.assertIsInstance(item, str)
                self.assertTrue(item.strip())

            self.assertIsInstance(quest["scope_paths"], list)
            self.assertGreaterEqual(len(quest["scope_paths"]), 1)
            for rel in quest["scope_paths"]:
                self.assertIsInstance(rel, str)
                self.assertFalse(rel.startswith("/"), f"Scope path must be relative: {rel}")
                self.assertNotIn("..", Path(rel).parts, f"Unsafe scope path: {rel}")

            self.assertIn("unittest", quest["test_command"])
            self.assertIn("quest", quest["labels"])
            if quest["difficulty"] == "good first issue":
                self.assertIn("good first issue", quest["labels"])
            self.assertTrue(
                quest["issue_url"].startswith("https://github.com/thepianistdirector/research-continuum/issues/"),
                f"Invalid issue_url for {qid}: {quest['issue_url']}",
            )
            self.assertNotIn(quest["issue_url"], seen_issue_urls, f"Duplicate issue_url: {quest['issue_url']}")
            seen_issue_urls.add(quest["issue_url"])


if __name__ == "__main__":
    unittest.main()
