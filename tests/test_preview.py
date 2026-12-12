"""Budget previews must validate without creating even a lock file."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from continuum import campaign


class PreviewTests(unittest.TestCase):
    def test_preview_matches_frozen_inventory_and_never_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = campaign.default_plan()
            path = root / "draft.json"
            path.write_text(json.dumps(plan))
            destination = root / "missing" / "run"
            args = [sys.executable, "-m", "continuum", "campaign-init", "--plan", path]

            def invoke(*extra):
                return subprocess.run([*args, *extra], capture_output=True, text=True, timeout=30)

            result = invoke("--dry-run")
            self.assertEqual(result.returncode, 0, result.stderr)
            preview = json.loads(result.stdout)
            self.assertEqual(preview["study_count"], 9)
            self.assertEqual(preview["trial_count"], 216)
            self.assertEqual(preview["clean_evaluations"], 27648)
            self.assertEqual(preview["reserved_evaluations"], 55296)
            self.assertEqual(preview["control_objective_calls"], 18)
            self.assertEqual(preview["studies"][0]["confirmation_seeds"], [101, 202, 303])
            self.assertEqual(json.loads(invoke("--dry-run", "--dir", destination).stdout), preview)
            self.assertEqual([path], list(root.iterdir()))
            self.assertEqual(invoke().returncode, 2)
            real = json.loads(invoke("--dir", destination).stdout)
            for key in ("study_count", "plan_digest", "reserved_evaluations"):
                self.assertEqual(real[key], preview[key])
            self.assertEqual(sum(len(row["summary"]["trials"]) for row in real["studies"]),
                             preview["trial_count"])

            for row in preview["studies"]:
                saved = campaign.store.inspect(destination / "studies" / (row["id"] + ".sqlite"))
                self.assertEqual(row["clean_evaluations"],
                                 len(saved["trial_specs"]) * saved["study"]["evaluations_per_policy"])
                self.assertEqual(row["control_objective_calls"],
                                 sum(c["objectiveCalls"] for c in saved["controls"]))

    def test_overlap_fails_before_creating_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = campaign.default_plan()
            plan["studies"][0]["study"]["development_seeds"] = [101, 22, 33]
            path = root / "draft.json"
            path.write_text(json.dumps(plan))
            result = subprocess.run([sys.executable, "-m", "continuum", "campaign-init",
                                     "--plan", path, "--dir", root / "missing" / "run", "--dry-run"],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            self.assertIn("disjoint", result.stderr)
            self.assertEqual([path], list(root.iterdir()))

    def test_failed_control_cannot_preview_as_valid(self):
        from unittest.mock import patch
        with patch.object(campaign.store, "controls", return_value=[{"passed": False}]):
            with self.assertRaisesRegex(ValueError, "controls"):
                campaign.preview(campaign.default_plan())
