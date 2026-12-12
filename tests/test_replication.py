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
