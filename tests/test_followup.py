"""A second budget authorizes only the reviewed intervention and source."""
import json
from pathlib import Path
import tempfile
import unittest

from inquiry import start
from inquiry.design import recommend


class FollowUpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.source = cls.root / "first"
        start(cls.source, allow=1536)
        cls.suggestion = recommend(cls.source)
        cls.token = cls.suggestion["proposal_digest"]

    def test_run_check_and_tampered_recommendation(self):
        from inquiry.followup import execute, verify
        dest = self.root / "ablation"
        result = execute(self.source, dest, self.token, 1536)
        self.assertEqual(result, verify(self.source, dest, self.token))
        self.assertEqual(result["action"], "check_step")
        self.assertEqual(result["combined_charged"], 1536)
        self.assertEqual(result["child"]["failures"], 0)
        self.assertNotIn("next", result["child"])
        self.assertFalse(result["independent_replication"])
        path = dest / "proposal.json"
        plan = json.loads(path.read_text())
        plan["action"] = "transfer"
        path.write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "proposal"):
            verify(self.source, dest, self.token)

    def test_stale_and_underfunded_fail_before_execution(self):
        from inquiry.followup import execute
        out = self.root / "invalid"
        with self.assertRaisesRegex(ValueError, "stale"):
            execute(self.source, out, "0"*64, 1536)
        with self.assertRaisesRegex(ValueError, "allowance"):
            execute(self.source, out, self.token, 1535)
        self.assertFalse(out.exists())

    def test_only_reviewed_variations_and_no_execute_for_audit(self):
        from inquiry.followup import intervention
        from inquiry import experiment_plan
        parent = experiment_plan()["study"]
        step = intervention(parent, self.suggestion)
        self.assertEqual(step.candidate, "coordinate_fixed_step")
        self.assertEqual(step.confirmation_seeds, tuple(parent["confirmation_seeds"]))
        other = intervention(parent, dict(self.suggestion, action="transfer"))
        self.assertEqual(other.evaluator, "sphere-2d-v1")
        self.assertEqual(other.baseline, parent["baseline"])
        fresh = intervention(parent, dict(self.suggestion, action="repeat"))
        self.assertFalse(set(fresh.confirmation_seeds) & set(parent["confirmation_seeds"]))
        with self.assertRaisesRegex(ValueError, "audit"):
            intervention(parent, dict(self.suggestion, action="audit"))
