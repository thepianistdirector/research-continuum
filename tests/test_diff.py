"""Tests for deterministic comparison of verified portable campaign bundles."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from continuum import campaign, diff, store
from continuum.study import builtin_study


ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / ".cache" / "tests"
SCRATCH.mkdir(parents=True, exist_ok=True)


def _mini_study(objective: str, baseline: str = "uniform_random", candidate: str = "coordinate_refinement",
                initial_step: float = 0.5) -> dict:
    data = builtin_study(objective, baseline=baseline, candidate=candidate).to_dict()
    data.update(evaluations_per_policy=8, development_seeds=[11], confirmation_seeds=[101], initial_step=initial_step)
    return data


def _build_bundle(root: Path, name: str, entries: list[dict], *, mutate_plan_question: str | None = None) -> Path:
    plan = campaign.validate_plan({
        "schema_version": 1,
        "campaign_id": name,
        "question": mutate_plan_question or f"Compare numerical policies in {name}.",
        "studies": entries,
    })
    run_dir = root / f"run-{name}"
    campaign.create(plan, run_dir)
    finished = campaign.run(run_dir)
    return campaign.export(finished, root / f"bundle-{name}")


class CampaignDiffTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def cli(self, *arguments: object) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": str(ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": str(SCRATCH),
            "LANG": "C.UTF-8",
        }
        return subprocess.run(
            [sys.executable, "-m", "continuum", *map(str, arguments)],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_identical_and_reproduced_bundles_report_zero_deltas(self) -> None:
        entries = [{"id": "sphere", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None}]
        bundle_a = _build_bundle(self.root, "alpha", entries)
        # Fresh execution of the exact same plan (same plan_digest, new execution_id)
        repro_dir = self.root / "run-alpha-fresh"
        campaign.create(campaign.verify(bundle_a)["frozen"]["plan"], repro_dir)
        bundle_repro = campaign.export(campaign.run(repro_dir), self.root / "bundle-alpha-fresh")
        # Distinct campaign question/id with identical study protocols
        bundle_revised = _build_bundle(self.root, "beta", entries, mutate_plan_question="Revised campaign question.")

        same = diff.diff_campaigns(bundle_a, bundle_repro)
        self.assertEqual(same["type"], "CampaignDiff")
        self.assertTrue(same["same_plan"])
        self.assertFalse(same["has_changes"])
        self.assertFalse(same["environment_changed"])
        self.assertNotEqual(same["base"]["execution_id"], same["target"]["execution_id"])
        self.assertEqual(same["inventory"], {"shared": ["sphere"], "added": [], "removed": []})
        row = same["studies"][0]
        self.assertEqual(row["status"], "unchanged")
        self.assertFalse(row["objective_changed"])
        self.assertEqual(row["candidate_confirmation_median"]["delta"], 0.0)
        self.assertEqual(row["charged_evaluations"]["delta"], 0)
        self.assertEqual(row["failed_attempts"]["delta"], 0)
        self.assertEqual(row["environment_differences"], {})

        # A runtime-only difference is reported but is not an outcome change.
        real_env = store.environment()
        other_env = dict(real_env, machine=real_env["machine"] + "-other")
        env_dir = self.root / "run-alpha-other-env"
        with mock.patch.object(store, "environment", return_value=other_env):
            campaign.create(campaign.verify(bundle_a)["frozen"]["plan"], env_dir)
            bundle_env = campaign.export(campaign.run(env_dir), self.root / "bundle-alpha-other-env")
        env_only = diff.diff_campaigns(bundle_a, bundle_env)
        self.assertTrue(env_only["same_plan"])
        self.assertTrue(env_only["environment_changed"])
        self.assertTrue(env_only["studies"][0]["environment_changed"])
        self.assertIn("machine", env_only["studies"][0]["environment_differences"])
        self.assertEqual(env_only["studies"][0]["status"], "unchanged")
        self.assertFalse(env_only["has_changes"])

        # Revising the frozen campaign plan/question sets same_plan=False and has_changes=True.
        revised = diff.diff_campaigns(bundle_a, bundle_revised)
        self.assertFalse(revised["same_plan"])
        self.assertTrue(revised["has_changes"])
        self.assertEqual(revised["studies"][0]["status"], "unchanged")

    def test_protocol_and_outcome_changes_and_inventory_deltas_are_reported(self) -> None:
        base_entries = [
            {"id": "sphere", "study": _mini_study("sphere-2d-v1", candidate="coordinate_refinement"), "ablation_of": None, "factor": None},
            {"id": "shared-scale", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None},
            {"id": "rosenbrock", "study": _mini_study("rosenbrock-2d-v1"), "ablation_of": None, "factor": None},
        ]
        target_entries = [
            {"id": "sphere", "study": _mini_study("sphere-2d-v1", candidate="coordinate_fixed_step", initial_step=1.5), "ablation_of": None, "factor": None},
            {"id": "shared-scale", "study": _mini_study("rosenbrock-2d-v1"), "ablation_of": None, "factor": None},
            {"id": "ellipsoid", "study": _mini_study("ellipsoid-2d-v1"), "ablation_of": None, "factor": None},
        ]
        bundle_a = _build_bundle(self.root, "base-cmp", base_entries)
        bundle_b = _build_bundle(self.root, "target-cmp", target_entries)

        result = diff.diff_campaigns(bundle_a, bundle_b)
        self.assertTrue(result["has_changes"])
        self.assertFalse(result["same_plan"])
        self.assertEqual(
            result["inventory"],
            {"shared": ["sphere", "shared-scale"], "added": ["ellipsoid"], "removed": ["rosenbrock"]},
        )

        by_id = {item["id"]: item for item in result["studies"]}
        self.assertEqual(by_id["sphere"]["status"], "changed")
        self.assertFalse(by_id["sphere"]["objective_changed"])
        self.assertTrue(by_id["sphere"]["protocol_changed"])
        self.assertEqual(by_id["sphere"]["candidate"]["base"], "coordinate_refinement")
        self.assertEqual(by_id["sphere"]["candidate"]["target"], "coordinate_fixed_step")
        self.assertIsNotNone(by_id["sphere"]["candidate_confirmation_median"]["delta"])

        # Never subtract medians across different objective scales on a shared study id.
        self.assertEqual(by_id["shared-scale"]["status"], "changed")
        self.assertTrue(by_id["shared-scale"]["objective_changed"])
        self.assertIsNone(by_id["shared-scale"]["baseline_confirmation_median"]["delta"])
        self.assertIsNone(by_id["shared-scale"]["candidate_confirmation_median"]["delta"])
        self.assertIsNotNone(by_id["shared-scale"]["baseline_confirmation_median"]["base"])
        self.assertIsNotNone(by_id["shared-scale"]["baseline_confirmation_median"]["target"])
        markdown = diff.render_markdown(result)
        self.assertIn("| `shared-scale` | changed | `sphere-2d-v1` -> `rosenbrock-2d-v1` |", markdown)
        self.assertIn("| n/a | n/a |", markdown)
        # Zero deltas render as a bare "0" cell, never "+0" or "-0" (non-zero values like "+0.05" are fine).
        self.assertNotRegex(markdown, r"\| [+-]0 \|")

        self.assertEqual(by_id["ellipsoid"]["status"], "added")
        self.assertEqual(by_id["ellipsoid"]["target"]["objective"], "ellipsoid-2d-v1")
        self.assertEqual(by_id["rosenbrock"]["status"], "removed")
        self.assertEqual(by_id["rosenbrock"]["base"]["objective"], "rosenbrock-2d-v1")

    def test_tampered_bundle_fails_closed_before_writing_output(self) -> None:
        entries = [{"id": "sphere", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None}]
        bundle_a = _build_bundle(self.root, "clean", entries)
        bundle_b = _build_bundle(self.root, "tampered", entries)

        summary_path = bundle_b / "summary.json"
        tampered = json.loads(summary_path.read_text(encoding="utf-8"))
        tampered["failed_attempts"] = 99
        summary_path.write_text(json.dumps(tampered, indent=2) + "\n", encoding="utf-8")

        out_path = self.root / "diff.json"
        res = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--out", out_path)
        self.assertEqual(res.returncode, 2)
        self.assertFalse(out_path.exists())

    def test_cli_json_markdown_and_output_guards(self) -> None:
        entries = [{"id": "sphere", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None}]
        bundle_a = _build_bundle(self.root, "cli-a", entries)
        bundle_b = _build_bundle(self.root, "cli-b", entries)

        out_md = self.root / "diff.md"
        res = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--format", "markdown", "--out", out_md)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("# Campaign Diff", res.stdout)
        self.assertIn("`sphere`", res.stdout)
        self.assertEqual(out_md.read_text(encoding="utf-8"), res.stdout)

        # Overwrite refusal
        again = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--format", "markdown", "--out", out_md)
        self.assertEqual(again.returncode, 2)
        self.assertIn("already exists", again.stderr)

        # Refuse writing inside an input bundle (including nested non-existent subdirectories)
        inside = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--out", bundle_a / "nested" / "diff.json")
        self.assertEqual(inside.returncode, 2)
        self.assertIn("outside the accepted input bundles", inside.stderr)
        self.assertFalse((bundle_a / "nested").exists())

        # Traversal path resolving outside must never create intermediate dirs inside base
        traversal = bundle_a / "new" / ".." / ".." / "outside-diff.json"
        tr_res = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--out", traversal)
        self.assertEqual(tr_res.returncode, 0, tr_res.stderr)
        self.assertFalse((bundle_a / "new").exists())
        self.assertTrue((self.root / "outside-diff.json").is_file())
        campaign.verify(bundle_a)

        # JSON output parses cleanly
        res_json = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b)
        self.assertEqual(res_json.returncode, 0, res_json.stderr)
        parsed = json.loads(res_json.stdout)
        self.assertEqual(parsed["type"], "CampaignDiff")
        self.assertTrue(parsed["has_changes"])

    def test_cli_refuses_dangling_symlink_output_without_creating_target(self) -> None:
        entries = [{"id": "sphere", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None}]
        bundle_a = _build_bundle(self.root, "link-a", entries)
        bundle_b = _build_bundle(self.root, "link-b", entries)
        target = self.root / "elsewhere" / "created-by-diff.json"
        target.parent.mkdir()
        link = self.root / "diff-link.json"
        link.symlink_to(target)
        res = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--out", link)
        self.assertEqual(res.returncode, 2)
        self.assertIn("already exists", res.stderr)
        self.assertFalse(target.exists())
        self.assertTrue(link.is_symlink())

    def test_cli_refuses_differently_cased_bundle_path_on_case_insensitive_fs(self) -> None:
        entries = [{"id": "sphere", "study": _mini_study("sphere-2d-v1"), "ablation_of": None, "factor": None}]
        bundle_a = _build_bundle(self.root, "case-a", entries)
        bundle_b = _build_bundle(self.root, "case-b", entries)
        recased = bundle_a.parent / bundle_a.name.upper()
        if not recased.exists():
            self.skipTest("filesystem is case-sensitive")
        before = sorted(p.name for p in bundle_a.iterdir())
        res = self.cli("campaign-diff", "--base", bundle_a, "--target", bundle_b, "--out", recased / "diff.json")
        self.assertEqual(res.returncode, 2)
        self.assertIn("outside the accepted input bundles", res.stderr)
        self.assertEqual(sorted(p.name for p in bundle_a.iterdir()), before)
        campaign.verify(bundle_a)


if __name__ == "__main__":
    unittest.main()
