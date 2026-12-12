"""The first loop must retain failures, honor its cap and reject changed inputs."""
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from continuum import store


class InquiryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "inquiry"

    def cli(self, action, *args, code=0):
        result = subprocess.run([sys.executable, "-m", "inquiry", action, str(self.out), *args],
                                capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stderr if code else json.loads(result.stdout)

    def test_insufficient_budget_refused_before_creation(self):
        self.assertIn("1536", self.cli("start", "--allow", "1535", code=2))
        self.assertFalse(self.out.exists())

    def test_cited_question_to_next_question(self):
        paused = self.cli("start", "--allow", "1536", "--pause")
        self.assertEqual(paused["state"], "PAUSED")
        original = store.inspect(self.out / "run.sqlite")["attempts"]
        self.assertEqual(len(original), 2)
        result = self.cli("resume")
        self.assertEqual(store.inspect(self.out / "run.sqlite")["attempts"][:2], original)
        self.assertEqual(self.cli("inspect"), result)
        self.assertEqual(result["charged"], 768)
        self.assertEqual(result["reserved"], 1536)
        self.assertEqual(result["pairs"], 3)
        self.assertEqual(result["relation"], "contradicted")
        self.assertEqual(result["next"]["action"], "check_step")
        self.assertIn("10.1093", (self.out / "notebook.md").read_text())
        self.assertTrue((self.out / "bundle/manifest.json").is_file())
        self.assertIn("exists", self.cli("start", "--allow", "1536", code=2).lower())
        self.assertIn("complete", self.cli("resume", code=2))

    def test_tampered_reference_stops_before_more_work(self):
        self.cli("start", "--allow", "1536", "--pause")
        original = self.out
        self.out = shutil.copytree(original, original.with_name("mutated"))
        path = self.out / "plan.json"
        plan = json.loads(path.read_text())
        plan["literature"][0]["locator"] += "x"
        path.write_text(json.dumps(plan))
        self.assertIn("plan", self.cli("resume", code=2))
        self.assertEqual(len(store.inspect(self.out / "run.sqlite")["attempts"]), 2)

        self.out = original
        result = self.cli("resume")
        self.assertEqual(result["charged"], 768)
        self.assertEqual(self.cli("inspect"), result)

    def test_decisions_do_not_overstate_failures(self):
        from inquiry import propose
        self.assertEqual(propose("INCONCLUSIVE")["action"], "audit")
        self.assertEqual(propose("TIE")["action"], "repeat")
        self.assertEqual(propose("CANDIDATE_LOWER")["action"], "transfer")

    def test_swap_identical_protocol_refused_before_another_charge(self):
        from inquiry import start, resume
        other = self.out.with_name("other")
        for root in (self.out, other):
            start(root, allow=1600, pause=True)
        a, b = self.out / "run.sqlite", other / "run.sqlite"
        spare = self.out / "temp.sqlite"
        a.rename(spare)
        b.rename(a)
        spare.rename(b)
        for root in (self.out, other):
            with self.assertRaisesRegex(ValueError, "execution"):
                resume(root)
            self.assertEqual(len(store.inspect(root / "run.sqlite")["attempts"]), 2)
            self.assertEqual(json.loads((root / "admission.json").read_text())["allow"], 1600)

    def test_ledger_swapped_after_preflight_is_never_charged(self):
        from unittest.mock import patch
        from inquiry import start, resume
        other = self.out.with_name("other")
        for root in (self.out, other):
            start(root, allow=1536, pause=True)
        run = store.run

        def swap(db, **kwargs):
            spare = self.out / "temp.sqlite"
            db.rename(spare)
            (other / "run.sqlite").rename(db)
            spare.rename(other / "run.sqlite")
            return run(db, **kwargs)

        with patch("inquiry.store.run", side_effect=swap):
            with self.assertRaisesRegex(store.CampaignError, "execution"):
                resume(self.out)
        for root in (self.out, other):
            self.assertEqual(len(store.inspect(root / "run.sqlite")["attempts"]), 2)

    def test_regression_parent_components_leave_verified_inventory_unchanged(self):
        from inquiry import start, inspect
        before = start(self.out, allow=1536)
        bundle = self.out / "bundle"
        entries = set(bundle.iterdir())
        with self.assertRaisesRegex(ValueError, "parent"):
            start(bundle / "new/../../../second", allow=1536)
        self.assertEqual(set(bundle.iterdir()), entries)
        self.assertFalse(self.out.with_name("second").exists())
        self.assertEqual(inspect(self.out), before)

    def test_regression_retried_reproduction_preserves_verdict_but_needs_audit(self):
        from unittest.mock import patch
        from inquiry import start, inspect
        original = store.make_policy
        calls = 0

        def fail_first_reproduction(*args):
            nonlocal calls
            calls += 1
            if calls == 13:  # Twelve original trials precede the reserved replays.
                raise TimeoutError
            return original(*args)

        with patch.object(store, "make_policy", fail_first_reproduction):
            result = start(self.out, allow=1536)
        self.assertEqual(result, inspect(self.out))
        self.assertEqual((result["failures"], result["charged"]), (1, 800))
        self.assertEqual(result["verdict"], "BASELINE_LOWER")
        self.assertEqual(result["next"]["action"], "audit")
        self.assertIn(result["next"]["question"], (self.out / "notebook.md").read_text())
