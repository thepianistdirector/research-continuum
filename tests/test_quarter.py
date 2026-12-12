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

    def test_inquiry_path_is_explicit_and_separate_from_live_claims(self):
        direction = json.loads((ROOT / "plan/tasks.json").read_text())["strategicDirection"]
        arc = direction["investigation"]
        self.assertEqual([stage["year"] for stage in arc["horizon"]], [2029, 2031, 2036])
        self.assertEqual(len(arc["demos"]), 6)
        quarter = direction["quarterPlan"]
        live = {q["id"] for w in quarter["waves"] for q in w["quests"]}
        for demo in arc["demos"]:
            self.assertTrue(set(demo["related"]) <= live)
            for key in ("user", "agent", "check", "exclude", "first", "command"):
                self.assertTrue(demo[key].strip())
        self.assertEqual(len({d["title"] for d in arc["demos"]}), 6)
        self.assertIn("RC-Q45", arc["demos"][4]["related"])
        self.assertEqual(direction["publicRoadmap"], json.loads((ROOT / "tanduna/roadmap.json").read_text()))

    def test_demo_command_points_to_its_own_revision(self):
        for filename in ("README.md", "docs/investigation.md"):
            text = (ROOT / filename).read_text()
            self.assertIn("python3 -m inquiry.demo --out runs/walk --allow 4608", text)
            self.assertRegex(text, r"/research-continuum/blob/[a-f0-9]{40}/docs/rehearsal.md")
