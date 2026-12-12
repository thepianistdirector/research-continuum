"""Portable proposals cannot authorize a run or replace manual edits."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from inquiry import start


class ExchangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.base.cleanup)
        start(Path(cls.base.name) / "run", allow=1536)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run = shutil.copytree(Path(self.base.name) / "run", self.root / "run")
        self.drop = self.root / "selected"

    def edit(self, **changes):
        path = self.drop / "proposal.json"
        data = json.loads(path.read_text())
        data.update(changes)
        path.write_text(json.dumps(data))
        return path

    def test_wrong_suggestion_and_recovery(self):
        from inquiry.exchange import export, preview, decide, restore, current
        export(self.run, self.drop)
        self.assertEqual({p.name for p in self.drop.iterdir()}, {"context.json", "README.md", "proposal.json"})
        self.assertNotIn("evidence", json.loads((self.drop / "context.json").read_text()))
        proposal = self.edit(action="transfer", reason="Claim general superiority now.")
        before = current(self.run)
        diff = preview(self.run, proposal)
        self.assertIn("transfer", diff["diff"])
        self.assertEqual(before, current(self.run))
        reject = decide(self.run, proposal, diff["token"], "reject")
        self.assertEqual(reject["decision"], before["decision"])
        self.assertEqual(reject["revision"], 1)
        with self.assertRaisesRegex(ValueError, "stale"):
            preview(self.run, proposal)
        self.drop = self.root / "manual"
        export(self.run, self.drop, evidence=True)
        self.assertIn("medians", json.loads((self.drop / "context.json").read_text())["evidence"])
        fixed = self.edit(action="repeat", reason="Check on another panel first.")
        token = preview(self.run, fixed)["token"]
        edited = decide(self.run, fixed, token, "accept")
        self.assertEqual(edited["decision"]["action"], "repeat")
        with self.assertRaisesRegex(ValueError, "stale"):
            decide(self.run, fixed, token, "accept")
        recovered = restore(self.run, 0, edited["head"])
        self.assertEqual(recovered["revision"], 3)
        self.assertEqual(recovered["decision"], before["decision"])
        self.assertTrue((self.run / "decisions/000002.json").exists())

    def test_preview_bound_to_return_and_disallows_budget_or_code(self):
        from inquiry.exchange import export, preview, decide, current
        export(self.run, self.drop)
        proposal = self.edit(reason="Test this.")
        token = preview(self.run, proposal)["token"]
        self.edit(reason="Different return")
        with self.assertRaisesRegex(ValueError, "preview"):
            decide(self.run, proposal, token, "accept")
        self.edit(allow=999, code="never run")
        with self.assertRaises(ValueError):
            preview(self.run, proposal)
        self.assertEqual(current(self.run)["revision"], 0)

    def test_reject_untrusted_files_and_altered_history(self):
        from inquiry.exchange import export, preview, decide, current
        export(self.run, self.drop)
        proposal = self.edit(reason="Check the schedule.")
        link = self.root / "link"
        link.symlink_to(proposal)
        with self.assertRaises((OSError, ValueError)):
            preview(self.run, link)
        decide(self.run, proposal, preview(self.run, proposal)["token"], "accept")
        path = self.run / "decisions/000001.json"
        path.write_text(path.read_text().replace("schedule", "answer"))
        with self.assertRaises(ValueError):
            current(self.run)
