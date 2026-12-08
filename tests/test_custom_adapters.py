"""Falsifiers for source-bound custom objective and policy adapters (schema_version 3)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from continuum import adapters, store
from continuum.evidence import export_bundle, verify_bundle
from continuum.numerical import EvaluatorMismatch
from continuum.study import Study, StudyError, builtin_study, custom_study

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / ".cache" / "tests"
SCRATCH.mkdir(parents=True, exist_ok=True)

ADAPTER_SOURCE = '''\
"""Example researcher adapter: a shifted quadratic bowl and a deterministic compass search."""


def shifted_bowl(point):
    return (point.x - 0.5) ** 2 + 2.0 * (point.y + 0.25) ** 2


class Compass:
    def __init__(self, domain, limit, seed, start, initial_step):
        self.domain = domain
        self.center = (float(start[0]), float(start[1]))
        self.step = float(initial_step)
        self.best = None
        self.count = 0

    def propose(self):
        if self.count == 0:
            return Point(*self.center)
        dx, dy = ((1, 0), (-1, 0), (0, 1), (0, -1))[(self.count - 1) % 4]
        (xlo, xhi), (ylo, yhi) = self.domain
        x = min(max(self.center[0] + dx * self.step, xlo), xhi)
        y = min(max(self.center[1] + dy * self.step, ylo), yhi)
        return Point(x, y)

    def observe(self, point, value):
        if value is not None and (self.best is None or value < self.best):
            self.best = value
            self.center = (point.x, point.y)
        self.count += 1
        if self.count > 1 and (self.count - 1) % 4 == 0:
            self.step *= 0.5


def make_compass(domain, limit, seed, start, initial_step):
    return Compass(domain, limit, seed, start, initial_step)


OBJECTIVES = {
    "custom:shifted-bowl": {
        "fn": shifted_bowl,
        "formula": "(x - 0.5)^2 + 2 (y + 0.25)^2",
        "minimum": [0.5, -0.25],
        "control": [1.5, -0.25],
        "control_value": 1.0,
    },
}
POLICIES = {"custom:compass": {"factory": make_compass, "stochastic": False}}
'''


def small_custom_study(evaluator="custom:shifted-bowl", baseline="uniform_random", candidate="custom:compass") -> Study:
    data = custom_study(evaluator, baseline=baseline, candidate=candidate).to_dict()
    data.update(evaluations_per_policy=8, development_seeds=[11], confirmation_seeds=[101])
    return Study.from_dict(data)


def child_env() -> dict[str, str]:
    return {"PATH": os.defpath, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": str(SCRATCH), "LANG": "C.UTF-8"}


class CustomAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.adapter_path = self.root / "my_adapter.py"
        self.adapter_path.write_text(ADAPTER_SOURCE, encoding="utf-8")
        self.digest = hashlib.sha256(ADAPTER_SOURCE.encode("utf-8")).hexdigest()

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "continuum", *map(str, args)], cwd=self.root,
                              env=child_env(), capture_output=True, text=True, timeout=120)

    def write_adapter(self, source: str, name: str = "other_adapter.py") -> Path:
        path = self.root / name
        path.write_text(source, encoding="utf-8")
        return path

    def test_cli_end_to_end_init_run_export_verify_reproduce(self):
        study_path = self.root / "study.json"
        study_path.write_text(json.dumps(small_custom_study().to_dict()), encoding="utf-8")
        db, bundle = self.root / "campaign.sqlite", self.root / "bundle"

        for args in (("init", "--study", study_path, "--db", db),
                     ("run", "--db", db),
                     ("export", "--db", db, "--out", bundle),
                     ("verify", "--bundle", bundle)):
            result = self.cli(*args, "--adapter", self.adapter_path)
            self.assertEqual(result.returncode, 0, (args, result.stderr))

        evidence = json.loads((bundle / "evidence.json").read_text(encoding="utf-8"))
        bindings = [s for s in evidence["source_records"] if s["id"] == "source-custom-adapter"]
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0]["locator"], "sha256:" + self.digest)
        policies = {spec["policy"] for spec in evidence["trial_specs"]}
        self.assertEqual(policies, {"uniform_random", "custom:compass"})
        self.assertTrue(all(row["passed"] for row in evidence["controls"]))
        summary = json.loads((bundle / "summary.json").read_text(encoding="utf-8"))
        self.assertTrue(summary["campaign_complete"])
        self.assertTrue(any("trusted local process" in item for item in summary["limitations"]))

        record = self.root / "reproduction.json"
        result = self.cli("reproduce", "--bundle", bundle, "--db", self.root / "fresh.sqlite",
                          "--record", record, "--adapter", self.adapter_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(record.read_text(encoding="utf-8"))["status"], "MATCH")

        # A schema-3 bundle never runs adapter code implicitly: verification needs an explicit --adapter.
        missing = self.cli("verify", "--bundle", bundle)
        self.assertEqual(missing.returncode, 2)
        self.assertIn("custom adapter", missing.stderr)

    def test_mutating_adapter_after_freeze_fails_closed(self):
        adapter = adapters.load_adapter(self.adapter_path)
        self.assertEqual(adapter.sha256, self.digest)
        db = self.root / "campaign.sqlite"
        store.create(small_custom_study(), db, adapter=adapter)
        store.run(db, max_trials=1, adapter=adapter)

        mutated = ADAPTER_SOURCE.replace("2.0 * (point.y", "2.5 * (point.y")
        self.adapter_path.write_text(mutated, encoding="utf-8")
        # The already-loaded adapter refuses to execute once its file no longer matches.
        with self.assertRaises(EvaluatorMismatch):
            store.run(db, adapter=adapter)
        # Loading the edited file yields a different evaluator identity than the frozen campaign.
        with self.assertRaisesRegex(ValueError, "evaluator digest mismatch"):
            store.run(db, adapter=adapters.load_adapter(self.adapter_path))
        with self.assertRaises(EvaluatorMismatch):
            adapters.load_adapter(self.adapter_path, expected_sha256=self.digest)

        # The ledger kept only the trial completed before the edit.
        self.adapter_path.write_text(ADAPTER_SOURCE, encoding="utf-8")
        restored = adapters.load_adapter(self.adapter_path)
        snapshot = store.inspect(db, adapter=restored)
        self.assertEqual(len(snapshot["attempts"]), 1)

        # A finished bundle no longer verifies against an edited adapter.
        finished = store.run(db, adapter=restored)
        bundle = export_bundle(finished, self.root / "bundle", adapter=restored)
        verify_bundle(bundle, adapter=restored)
        self.adapter_path.write_text(mutated, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "evaluator digest mismatch"):
            verify_bundle(bundle, adapter=adapters.load_adapter(self.adapter_path))

    def test_builtin_schemas_stay_unchanged_and_refuse_adapters(self):
        adapter = adapters.load_adapter(self.adapter_path)
        with self.assertRaises(store.CampaignError):
            store.create(builtin_study("sphere-2d-v1"), self.root / "builtin.sqlite", adapter=adapter)
        with self.assertRaises(store.CampaignError):
            store.create(small_custom_study(), self.root / "no-adapter.sqlite")
        self.assertFalse((self.root / "builtin.sqlite").exists())
        self.assertFalse((self.root / "no-adapter.sqlite").exists())
        # Schema 3 must reference at least one custom id; schema 1/2 never accept custom ids.
        with self.assertRaises(StudyError):
            custom_study("sphere-2d-v1", baseline="uniform_random", candidate="grid_search")
        data = builtin_study("sphere-2d-v1").to_dict()
        data["candidate"] = "custom:compass"
        with self.assertRaises(StudyError):
            Study.from_dict(data)
        # A built-in campaign keeps the release evaluator identity and no adapter source record.
        db = self.root / "builtin-ok.sqlite"
        snapshot = store.create(builtin_study("sphere-2d-v1"), db)
        self.assertNotIn("source-custom-adapter", {s["id"] for s in snapshot["source_records"]})

    def test_adapter_loading_rejects_malformed_files(self):
        link = self.root / "link_adapter.py"
        link.symlink_to(self.adapter_path)
        cases = {
            "symlink": link,
            "empty": self.write_adapter("", "empty.py"),
            "oversize": self.write_adapter("#" * (adapters.MAX_ADAPTER_BYTES + 1), "big.py"),
            "no entries": self.write_adapter("X = 1\n", "none.py"),
            "bad id": self.write_adapter(ADAPTER_SOURCE.replace('"custom:shifted-bowl"', '"shifted-bowl"'), "badid.py"),
            "class factory": self.write_adapter(ADAPTER_SOURCE.replace('"factory": make_compass', '"factory": Compass'), "cls.py"),
            "missing control": self.write_adapter(ADAPTER_SOURCE.replace('"control_value": 1.0,', ''), "noctl.py"),
            "syntax error": self.write_adapter("def broken(:\n", "syntax.py"),
        }
        for label, path in cases.items():
            with self.subTest(label), self.assertRaises((ValueError, OSError)):
                adapters.load_adapter(path)

    def test_custom_code_errors_are_retained_invalid_attempts(self):
        raising_objective = ADAPTER_SOURCE.replace(
            "def shifted_bowl(point):\n",
            "def shifted_bowl(point):\n    if (point.x, point.y) not in ((0.5, -0.25), (1.5, -0.25)):\n"
            "        raise ZeroDivisionError('researcher bug')\n")
        bad_policy = ADAPTER_SOURCE.replace("return Point(*self.center)", "return tuple(self.center)")
        for label, source, candidate in (("objective raises", raising_objective, "coordinate_refinement"),
                                         ("policy breaks protocol", bad_policy, "custom:compass")):
            with self.subTest(label):
                adapter = adapters.load_adapter(self.write_adapter(source, label.replace(" ", "_") + ".py"))
                study = small_custom_study(candidate=candidate, baseline="custom:compass" if candidate != "custom:compass" else "uniform_random")
                db = self.root / (label.replace(" ", "-") + ".sqlite")
                store.create(study, db, adapter=adapter)
                with self.assertRaises(store.CampaignError):
                    store.run(db, adapter=adapter)
                snapshot = store.inspect(db, adapter=adapter)
                terminals = [a["terminal"]["status"] for a in snapshot["attempts"] if a["terminal"]]
                self.assertIn("INVALID", terminals)


if __name__ == "__main__":
    unittest.main()
