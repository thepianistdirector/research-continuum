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

    def test_main_entry_and_rehearsal_are_separate(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("python3 -m continuum verify --bundle", readme)
        self.assertIn("docs/investigation.md", readme)
        self.assertNotIn("python3 -m inquiry", readme)
        guide = (ROOT / "docs/investigation.md").read_text()
        demos = json.loads((ROOT / "plan/tasks.json").read_text())["strategicDirection"]["investigation"]["demos"]
        self.assertEqual(demos[5]["command"], "python3 -m inquiry.demo --out runs/walk --allow 4608")
        self.assertIn(demos[5]["command"], guide)
        self.assertIn("rehearsal.md", guide)
        self.assertIn("stale_return", demos[5]["check"])
        roadmap = (ROOT / "ROADMAP.md").read_text()
        for demo in demos:
            self.assertIn(demo["command"], roadmap)
            self.assertIn(demo["checkout"], roadmap)

    def test_reference_demo_exercises_rejection_and_recovery(self):
        arc = json.loads((ROOT / "plan/tasks.json").read_text())["strategicDirection"]["investigation"]
        command = arc["demos"][0]["command"]
        self.assertIn("test_inquiry.py -k tampered_reference", command)
        self.assertIn(command, (ROOT / "docs/investigation.md").read_text())

    def test_reviewers_are_independent_of_the_author(self):
        guide = (ROOT / "CONTRIBUTING.md").read_text()
        self.assertIn("For OpenAI-authored changes", guide)
        self.assertIn("two independent", guide)
        self.assertIn("current head SHA", guide)

    def test_regression_pause_exercise_shows_attempts_before_and_after_resume(self):
        demos = json.loads((ROOT / "plan/tasks.json").read_text())["strategicDirection"]["investigation"]["demos"]
        command = demos[3]["command"]
        before, after = command.split("python3 -m inquiry resume runs/test")
        inspect = "python3 -m continuum inspect --db runs/test/run.sqlite --json"
        self.assertIn(inspect, before.split("--pause")[1])
        self.assertIn(inspect, after)
        self.assertIn(command, (ROOT / "ROADMAP.md").read_text())
