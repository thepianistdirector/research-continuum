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

    def test_orphaned_stage_and_metadata_are_not_decisions(self):
        from inquiry.exchange import current, decide, export, preview, restore
        export(self.run, self.drop)
        path = self.edit(action="transfer", reason="Another surface")
        token = preview(self.run, path)["token"]
        folder = self.run / "decisions"
        folder.mkdir()
        stage = folder / (".000001.json." + "a"*32 + ".staging")
        stage.write_bytes(b"{")
        self.assertEqual(current(self.run)["revision"], 0)
        approved = decide(self.run, path, token, "accept")
        (folder / ".DS_Store").touch()
        self.assertEqual(current(self.run), approved)
        self.assertEqual(restore(self.run, 0, approved["head"])["revision"], 2)
        (folder / ".000003.json.unexpected").touch()
        with self.assertRaisesRegex(ValueError, "inventory"):
            current(self.run)


    def test_protected_alias_keeps_inventory(self):
        from unittest.mock import patch
        from inquiry.exchange import export
        source = self.run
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
                export(source, target)
        self.assertEqual(set(source.rglob("*")), before)

    def test_guard_parent_traversal(self):
        from inquiry.exchange import export
        before = set(self.run.rglob("*"))
        with self.assertRaisesRegex(ValueError, "parent"):
            export(self.run, self.run / "bundle/new/../../../selected")
        self.assertEqual(set(self.run.rglob("*")), before)

    def test_guard_invalid_source_preserves_inventory(self):
        from inquiry.exchange import decide, restore
        bundle = self.run / "bundle"
        before = set(bundle.iterdir())
        for call in (lambda: restore(bundle, 0, "bad"),
                     lambda: decide(bundle, self.drop, "bad", "accept")):
            with self.subTest(call=call):
                with self.assertRaises((OSError, ValueError)):
                    call()
                self.assertEqual(set(bundle.iterdir()), before)

    def test_guard_appledouble_requires_clean_copy(self):
        from inquiry.exchange import current
        history = self.run / "decisions"
        history.mkdir()
        sidecar = history / "._000001.json"
        sidecar.write_text("untrusted metadata")
        with self.assertRaisesRegex(ValueError, "AppleDouble.*copy"):
            current(self.run)
        self.assertTrue(sidecar.exists())
