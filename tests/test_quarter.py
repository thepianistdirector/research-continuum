"""Keep the public contributor queue separate from historical programme rows."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class QuarterTests(unittest.TestCase):
    def test_published_inventory_and_review_contracts(self):
        plan = json.loads((ROOT / "plan/tasks.json").read_text())["strategicDirection"]
        quarter = plan["quarterPlan"]
        self.assertEqual(len(quarter["waves"]), 7)
        quests = [q for wave in quarter["waves"] for q in wave["quests"]]
        self.assertEqual(len(quests), 45)
        self.assertEqual(len({q["tandunaTaskId"] for q in quests}), len(quests))
        seen = set()
        for quest in quests:
            self.assertNotIn(quest["id"], seen)
            self.assertTrue(set(quest["dependsOn"]) <= seen, quest["id"])
            seen.add(quest["id"])
            for field in ("firstStep", "exclude", "allowedPaths", "protectedPaths",
                          "acceptanceCriteria", "requiredCommands", "revisionHash"):
                self.assertTrue(quest[field], (quest["id"], field))
        self.assertEqual(sum(not q["dependsOn"] for q in quests), 12)
        self.assertIn("RC-Q68", seen)
        self.assertNotIn("RC-Q16", seen)
        self.assertEqual(quarter, json.loads((ROOT / "tanduna/quarter-plan.json").read_text()))
