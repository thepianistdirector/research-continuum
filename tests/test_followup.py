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

    def test_changed_panel_refused_before_admission(self):
        from unittest.mock import patch
        from inquiry.exchange import export, decide, preview
        from inquiry.followup import execute, intervention
        from inquiry import Study
        import shutil
        src = shutil.copytree(self.source, self.root / "panel-parent")
        export(src, self.root / "panel-exchange")
        path = self.root / "panel-exchange/proposal.json"
        path.write_text(json.dumps(dict(json.loads(path.read_text()), action="repeat", reason="Fresh panel")))
        decide(src, path, preview(src, path)["token"], "accept")
        proposal = recommend(src)
        dest = self.root / "panel-child"

        def changed(parent, decision):
            plan = intervention(parent, decision).to_dict()
            plan["confirmation_seeds"] = [707, 808, 909]
            return Study.from_dict(plan)

        with patch("inquiry.followup.intervention", changed):
            with self.assertRaisesRegex(ValueError, "protocol"):
                execute(src, dest, proposal["proposal_digest"], 1536)
        self.assertFalse(dest.exists())
        self.assertEqual(proposal["child_study"]["confirmation_seeds"], [404, 505, 606])

    def test_objection_order_and_final_receipt_check(self):
        from unittest.mock import patch
        from inquiry.followup import execute
        from inquiry.replication import repeat, contest
        from continuum import store
        src, returned = self.source, self.root / "returned"
        pin = self.suggestion["source_digest"]
        repeat(src, returned, expect=pin, allow=1536)
        proposal = recommend(src, returned)
        args = (src, self.root / "ordered", proposal["proposal_digest"], 1536)

        def interleave(*params):
            plan = recommend(*params)
            with self.assertRaises(store.CampaignBusy):
                contest(src, returned, pin, "Concurrent objection")
            return plan

        with patch("inquiry.followup.recommend", interleave):
            execute(*args, returned=returned)
        contest(src, returned, pin, "Later objection")
        with self.assertRaisesRegex(ValueError, "stale"):
            execute(src, self.root / "vetoed", args[2], 1536, returned=returned)
        self.assertFalse((self.root / "vetoed").exists())
        with patch("inquiry.followup.recommend", return_value=proposal):
            with self.assertRaisesRegex(ValueError, "receipt"):
                execute(src, self.root / "changed", args[2], 1536, returned=returned)
        self.assertFalse((self.root / "changed").exists())


    def test_protected_alias_keeps_inventory(self):
        from unittest.mock import patch
        from inquiry.followup import execute
        import shutil
        source = shutil.copytree(self.source, self.root / "alias-parent")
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
                execute(source, target, self.token, 1536)
        self.assertEqual(set(source.rglob("*")), before)

    def test_guard_output_and_invalid_source(self):
        from inquiry.followup import execute
        import shutil
        src = shutil.copytree(self.source, self.root / "protected")
        before = set(src.rglob("*"))
        with self.subTest("source"):
            with self.assertRaises((OSError, ValueError)):
                execute(src / "bundle", self.root / "unused", self.token, 1536)
            self.assertEqual(set(src.rglob("*")), before)
        with self.subTest("output"):
            other = shutil.copytree(self.source, self.root / "traversal")
            before = set(other.rglob("*"))
            with self.assertRaisesRegex(ValueError, "parent"):
                execute(other, other / "bundle/new/../../../unsafe", self.token, 1536)
            self.assertEqual(set(other.rglob("*")), before)

    def test_guard_shared_return_during_admission(self):
        from unittest.mock import patch
        from inquiry.followup import execute, admit
        from inquiry.replication import repeat, contest
        from continuum import store
        import shutil
        copy = shutil.copytree(self.source, self.root / "other-reader")
        returned, child = self.root / "shared-return", self.root / "shared-child"
        pin = self.suggestion["source_digest"]
        repeat(self.source, returned, expect=pin, allow=1536)
        token = recommend(self.source, returned)["proposal_digest"]

        def concurrent(*args):
            with self.assertRaises(store.CampaignBusy):
                contest(copy, returned, pin, "Check this result")
            return admit(*args)

        with patch("inquiry.followup.admit", concurrent):
            execute(self.source, child, token, 1536, returned=returned)
        self.assertFalse((returned / "objection.json").exists())
        contest(copy, returned, pin, "Check this result")
        with self.assertRaisesRegex(ValueError, "stale"):
            execute(self.source, self.root / "refused", token, 1536, returned=returned)
        self.assertFalse((self.root / "refused").exists())

    def test_guard_child_ledger_swap_before_charge(self):
        from unittest.mock import patch
        from inquiry.followup import execute
        from continuum import store
        from inquiry import Study
        db = self.root / "replacement.sqlite"
        store.create(Study.from_dict(self.suggestion["child_study"]), db)
        run = store.run

        def swap(path, **kwargs):
            path.rename(self.root / "original.sqlite")
            db.rename(path)
            return run(path, **kwargs)

        with patch("inquiry.followup.store.run", swap):
            with self.assertRaisesRegex(store.CampaignError, "execution"):
                execute(self.source, self.root / "swap", self.token, 1536)
        self.assertFalse(store.inspect(self.root / "swap/run.sqlite")["attempts"])

    def test_guard_duplicate_returns_before_admission(self):
        import subprocess
        import sys
        result = subprocess.run([sys.executable, "-m", "inquiry.followup", "execute", self.source,
                                 self.root / "dup", "--allow", "1536", "--expected", self.token,
                                 "--returned", "a", "--returned=b"], text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 2)
        self.assertIn("only one", result.stderr)
        self.assertFalse((self.root / "dup").exists())

    def test_guard_rebinding_an_existing_child_to_new_assumptions(self):
        from inquiry import digest
        from inquiry.followup import _approved
        proposal = dict(self.suggestion, model=dict(self.suggestion["model"], assumptions="Altered"))
        proposal["proposal_digest"] = digest({k: v for k, v in proposal.items() if k != "proposal_digest"})
        with self.assertRaisesRegex(ValueError, "protocol"):
            _approved(self.source, proposal)

    def test_regression_unchanged_ranking_cannot_reuse_approval_for_another_model(self):
        from unittest.mock import patch
        from inquiry.design import MODELS
        from inquiry.followup import execute
        a, b = "step schedule hurts", "stable disadvantage"
        swapped = {a: (MODELS[a][0], MODELS[b][1], *MODELS[a][2:]),
                   b: (MODELS[b][0], MODELS[a][1], *MODELS[b][2:])}
        out = self.root / "changed-model"
        with patch.dict(MODELS, swapped):
            with self.assertRaisesRegex(ValueError, "stale"):
                execute(self.source, out, self.token, 1536)
        self.assertFalse(out.exists())
