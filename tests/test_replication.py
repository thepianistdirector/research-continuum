"""A returned decision must be reconstructible from two distinct study bundles."""
import json
from pathlib import Path
import tempfile
import unittest

from inquiry import start


class ReplicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "source"
        self.target = Path(temp.name) / "repeat"
        self.pin = start(self.source, allow=1536)["source_digest"]

    def test_rejects_wrong_reference_and_underfunded_request_before_admission(self):
        from inquiry.replication import repeat
        with self.assertRaisesRegex(ValueError, "reference"):
            repeat(self.source, self.target, expect="0"*64, allow=1536)
        with self.assertRaisesRegex(ValueError, "allowance"):
            repeat(self.source, self.target, expect=self.pin, allow=1535)
        self.assertFalse(self.target.exists())

    def test_recheck_without_original_databases_and_reject_rewritten_status(self):
        from inquiry.replication import repeat, review
        result = repeat(self.source, self.target, expect=self.pin, allow=1536)
        self.assertEqual(result["comparison"]["status"], "MATCH")
        self.assertFalse(result["independence_established"])
        self.assertEqual(result["next"]["action"], "check_step")
        for root in [self.source, self.target]:
            (root / "run.sqlite").rename(root / "private.sqlite")
        self.assertEqual(review(self.source, self.target, self.pin), result)
        result["comparison"]["status"] = "MISMATCH"
        (self.target / "receipt.json").write_text(json.dumps(result))
        with self.assertRaisesRegex(ValueError, "receipt"):
            review(self.source, self.target, self.pin)

    def test_unrelated_valid_run_cannot_be_adopted(self):
        from inquiry.replication import review
        start(self.target, allow=1536)
        with self.assertRaisesRegex(ValueError, "source evidence"):
            review(self.source, self.target, self.pin)

    def test_reported_dispute_changes_recommendation_but_not_trace_status(self):
        from inquiry.replication import repeat, review, contest
        result = repeat(self.source, self.target, expect=self.pin, allow=1536)
        before = (self.target / "receipt.json").read_bytes()
        contest(self.source, self.target, self.pin, "These three seeds do not establish a general result.")
        disputed = review(self.source, self.target, self.pin)
        self.assertEqual(disputed["comparison"], result["comparison"])
        self.assertEqual(disputed["next"]["action"], "adjudicate")
        self.assertEqual(before, (self.target / "receipt.json").read_bytes())
        self.assertFalse(disputed["independence_established"])

    def test_runtime_drift_supersedes_notebook_advice(self):
        from unittest.mock import patch
        from inquiry.replication import repeat
        with patch("platform.machine", return_value="other-machine"):
            receipt = repeat(self.source, self.target, expect=self.pin, allow=1536)
        self.assertEqual(receipt["comparison"]["status"], "INCONCLUSIVE")
        self.assertEqual(receipt["next"]["action"], "audit")
        note = (self.target / "notebook.md").read_text()
        self.assertIn("receipt.json", note)
        self.assertNotIn("Does removing step", note)

    def test_contest_respects_admission_lock(self):
        from inquiry.replication import repeat, contest
        from continuum import store
        repeat(self.source, self.target, expect=self.pin, allow=1536)
        with store._writer_lock(self.source / "decisions"):
            with self.assertRaises(store.CampaignBusy):
                contest(self.source, self.target, self.pin, "Pending interpretation")
        self.assertFalse((self.target / "objection.json").exists())
        contest(self.source, self.target, self.pin, "Pending interpretation")
        self.assertTrue((self.target / "objection.json").exists())


    def test_protected_alias_keeps_inventory(self):
        from unittest.mock import patch
        from inquiry.replication import repeat
        source = self.source
        alias = source.with_name(source.name.upper())
        resolve = Path.resolve
        if not alias.exists():
            # Emulate a spelling preserved by resolve on case-sensitive hosts.
            alias.symlink_to(source, target_is_directory=True)
            def resolve(path, **kwargs):
                return path.absolute()
        self.assertTrue(alias.samefile(source))
        target = alias / "bundle" / "nested" / "output"
        before = set(source.rglob("*"))
        with patch.object(Path, "resolve", resolve):
            with self.assertRaisesRegex(ValueError, "outside"):
                repeat(source, target, expect=self.pin, allow=1536)
        self.assertEqual(set(source.rglob("*")), before)

    def test_guard_parent_traversal(self):
        from inquiry.replication import repeat
        before = set(self.source.rglob("*"))
        with self.assertRaisesRegex(ValueError, "parent"):
            repeat(self.source, self.source / "bundle/new/../../../repeat", expect=self.pin, allow=1536)
        self.assertEqual(set(self.source.rglob("*")), before)

    def test_guard_invalid_source_is_unchanged(self):
        from inquiry.replication import contest
        bundle = self.source / "bundle"
        before = set(bundle.iterdir())
        with self.assertRaises((OSError, ValueError)):
            contest(bundle, self.target, self.pin, "Question the interpretation")
        self.assertEqual(set(bundle.iterdir()), before)

    def test_guard_repeat_cannot_become_a_source(self):
        from inquiry.replication import repeat
        from inquiry import inspect
        repeat(self.source, self.target, expect=self.pin, allow=1536)
        replay = inspect(self.target)
        third = self.target.with_name("third")
        with self.assertRaisesRegex(ValueError, "repeat"):
            repeat(self.target, third, expect=replay["source_digest"], allow=1536)
        self.assertFalse(third.exists())
        self.assertEqual(replay["next"]["action"], "review")

    def test_regression_recover_receipt_with_objection(self):
        from inquiry.replication import repeat, review, contest
        import shutil
        original = repeat(self.source, self.target, expect=self.pin, allow=1536)
        contest(self.source, self.target, self.pin, "Check the selection of seeds")
        copy = shutil.copytree(self.target, self.target.with_name("recover"),
                               ignore=shutil.ignore_patterns("receipt.json"))
        objection = (copy / "objection.json").read_bytes()
        recovered = repeat(self.source, copy, expect=self.pin, allow=1536, recover=True)
        self.assertEqual(recovered["next"]["action"], "adjudicate")
        self.assertEqual(recovered, review(self.source, copy, self.pin))
        self.assertEqual(json.loads((copy / "receipt.json").read_text()), original)
        self.assertEqual((copy / "objection.json").read_bytes(), objection)
