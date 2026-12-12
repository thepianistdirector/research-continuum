"""Cross-check the local assistant's entropy calculation and decision boundaries."""
import itertools
import math
from pathlib import Path
import tempfile
import unittest

from inquiry import start


class DesignTests(unittest.TestCase):
    def test_expected_information_matches_exhaustive_binary_outcomes(self):
        from inquiry.design import information
        prior, chances = [0.2, 0.8], [0.25, 0.75]
        expected = 0
        for values in itertools.product((0, 1), repeat=3):
            likelihoods = [math.prod(p if bit else 1-p for bit in values) for p in chances]
            marginal = sum(a*b for a, b in zip(prior, likelihoods))
            expected += sum(a*b*math.log2(b/marginal) for a, b in zip(prior, likelihoods))
        self.assertAlmostEqual(information(prior, chances), expected)
        self.assertAlmostEqual(information(prior, [0.4, 0.4]), 0)

    def test_recommendation_responds_to_observations_and_ineligible_trials(self):
        from inquiry.design import rank
        loss, win = rank([1, 2, 3]), rank([-1, -2, -3])
        self.assertNotEqual(win["posterior"], loss["posterior"])
        self.assertAlmostEqual(sum(loss["posterior"].values()), 1)
        self.assertNotEqual(loss["options"][0]["action"], win["options"][0]["action"])
        self.assertRaises(ValueError, rank, [1, float("nan"), 2])
        self.assertRaises(ValueError, rank, [1])

    def test_wrong_return_changes_plan_without_changing_result(self):
        from inquiry.design import recommend
        from inquiry.replication import repeat, contest
        from inquiry.exchange import current, export, preview, decide
        import json

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, replay = root / "a", root / "b"
            result = start(source, allow=1536)
            first = recommend(source)
            self.assertEqual(first["basis"], "local model")
            self.assertEqual(len(first["model"]["options"]), 3)
            self.assertEqual(first["reserved"], 1536)
            export(source, root / "share")
            path = root / "share/proposal.json"
            data = json.loads(path.read_text())
            data.update(action="repeat", reason="First check sensitivity to the public panel.")
            path.write_text(json.dumps(data))
            decide(source, path, preview(source, path)["token"], "accept")
            updated = recommend(source)
            self.assertEqual(updated["action"], "repeat")
            self.assertEqual(updated["basis"], "operator decision")
            self.assertNotEqual(first["proposal_digest"], updated["proposal_digest"])
            repeat(source, replay, expect=result["source_digest"], allow=1536)
            self.assertEqual(recommend(source, replay)["action"], "repeat")
            contest(source, replay, result["source_digest"], "Panel selection might matter.")
            blocked = recommend(source, replay)
            self.assertEqual(blocked["action"], "adjudicate")
            self.assertEqual(blocked["reserved"], 0)
            self.assertEqual(current(source)["decision"]["action"], "repeat")

    def test_rejection_keeps_the_effective_selection(self):
        import json
        from inquiry.design import recommend
        from inquiry.exchange import decide, export, preview, restore
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            study = root / "study"
            start(study, allow=1536)
            initial = recommend(study)
            for i, operation in enumerate(("reject", "accept", "reject")):
                folder = root / str(i)
                export(study, folder)
                path = folder / "proposal.json"
                data = json.loads(path.read_text())
                data.update(action="repeat" if i == 1 else "transfer", reason="Test another case")
                path.write_text(json.dumps(data))
                row = decide(study, path, preview(study, path)["token"], operation)
                result = recommend(study)
                if not i:
                    self.assertEqual(result["basis"], "local model")
                    self.assertEqual(result["action"], initial["action"])
                    self.assertNotEqual(result["proposal_digest"], initial["proposal_digest"])
                else:
                    self.assertEqual(result["basis"], "operator decision")
                    self.assertEqual(result["action"], "repeat")
                with self.assertRaisesRegex(ValueError, "stale"):
                    preview(study, path)
            restore(study, 0, row["head"])
            self.assertEqual(recommend(study)["basis"], "local model")

    def test_guard_model_change_binds_protocol_even_when_action_matches(self):
        from unittest.mock import patch
        from inquiry.design import recommend
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "run"
            start(source, allow=1536)
            first = recommend(source)
            revised = dict(first["model"], assumptions="Changed assumptions")
            with patch("inquiry.design.rank", return_value=revised):
                second = recommend(source)
            self.assertEqual(first["action"], second["action"])
            self.assertNotEqual(first["proposal_digest"], second["proposal_digest"])
            self.assertNotEqual(first["child_study"]["revision"], second["child_study"]["revision"])

    def test_guard_disputed_repeat_requires_original(self):
        from inquiry.design import recommend
        from inquiry.replication import repeat, contest
        with tempfile.TemporaryDirectory() as tmp:
            source, returned = Path(tmp) / "source", Path(tmp) / "repeat"
            pin = start(source, allow=1536)["source_digest"]
            repeat(source, returned, expect=pin, allow=1536)
            contest(source, returned, pin, "Check the interpretation")
            self.assertEqual(recommend(source, returned)["action"], "adjudicate")
            with self.assertRaisesRegex(ValueError, "repeat"):
                recommend(returned)

    def test_guard_duplicate_return_arguments(self):
        import subprocess
        import sys
        for flags in (["--returned", "one", "--returned=two"], ["--ret=two", "--returned", "one"]):
            result = subprocess.run([sys.executable, "-m", "inquiry.design", "source", *flags],
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertIn("only one", result.stderr)

    def test_regression_conditional_probabilities_bind_even_with_equal_scores(self):
        from unittest.mock import patch
        from inquiry.design import MODELS, recommend
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "study"
            start(root, allow=1536)
            first = recommend(root)
            a, b = "step schedule hurts", "stable disadvantage"
            changed = {a: (MODELS[a][0], MODELS[b][1], *MODELS[a][2:]),
                       b: (MODELS[b][0], MODELS[a][1], *MODELS[b][2:])}
            with patch.dict(MODELS, changed):
                second = recommend(root)
            self.assertEqual(first["model"]["posterior"], second["model"]["posterior"])
            self.assertEqual(first["model"]["options"], second["model"]["options"])
            self.assertNotEqual(first["proposal_digest"], second["proposal_digest"])
            self.assertNotEqual(first["child_study"]["revision"], second["child_study"]["revision"])
            self.assertEqual(second["model"]["probabilities"][a]["check_step"], changed[a][1])
            self.assertEqual(first["model"]["probabilities"][a]["check_step"], MODELS[a][1])

    def test_regression_retried_primary_suggests_audit_across_interfaces(self):
        from unittest.mock import patch
        from continuum import store
        from inquiry.design import recommend
        from inquiry.exchange import current
        original = store.make_policy
        calls = 0

        def fail_first_replay(*args):
            nonlocal calls
            calls += 1
            if calls == 13:
                raise TimeoutError
            return original(*args)

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "primary"
            with patch.object(store, "make_policy", fail_first_replay):
                result = start(source, allow=1536)
            self.assertEqual(result["verdict"], "BASELINE_LOWER")
            self.assertEqual(result["failures"], 1)
            self.assertEqual(current(source)["decision"]["action"], "audit")
            plan = recommend(source)
            self.assertEqual((plan["action"], plan["reserved"]), ("audit", 0))
