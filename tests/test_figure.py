"""Run the public figure recipe across two independent CLI invocations."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from continuum import store
from continuum.study import Study, DEFAULT_STUDY


class FigureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "run"

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-m", "examples.rosenbrock", "--out",
                               self.out, *args], text=True, capture_output=True, timeout=90)

    def test_interrupted_rerun_regenerates_the_published_figure(self):
        pause = self.invoke("--pause")
        self.assertEqual(pause.returncode, 0, pause.stderr)
        db = self.out / "run.sqlite"
        before = store.inspect(db)["attempts"]
        self.assertEqual(len(before), 2)
        self.assertFalse((self.out / "figure.svg").exists())
        result = self.invoke("--resume")
        self.assertIn(result.returncode, (0, 1), result.stderr)
        self.assertEqual(store.inspect(db)["attempts"][:2], before)
        receipt = json.loads((self.out / "receipt.json").read_text())
        proof = receipt["reproduction"]
        self.assertEqual(result.returncode, int(proof["status"] != "MATCH"))
        self.assertEqual(proof["status"], "INCONCLUSIVE" if proof["deviations"] else "MATCH")
        self.assertEqual([c["status"] for c in proof["comparisons"]], ["MATCH"] * 24)
        self.assertIn("checksum/size mismatch: evidence.json", receipt["challenge"])
        self.assertEqual(receipt["summary"]["hypothesis_relation"], "contradicted")
        self.assertEqual(receipt["summary"]["charged_evaluations"], 3072)
        svg = (self.out / "figure.svg").read_bytes()
        self.assertEqual(hashlib.sha256(svg).hexdigest(), receipt["figure_sha256"])
        self.assertEqual(svg, (Path(__file__).resolve().parents[1] / "docs/rosenbrock.svg").read_bytes())
        self.assertIn("4.396305", " ".join(ET.fromstring(svg).itertext()))
        self.assertEqual(self.invoke("--resume").returncode, 2)
        self.assertEqual((self.out / "figure.svg").read_bytes(), svg)

    def test_never_adopt_an_unrelated_run(self):
        self.out.mkdir()
        db = self.out / "run.sqlite"
        store.create(Study.from_dict(DEFAULT_STUDY), db)
        result = self.invoke("--resume")
        self.assertEqual(result.returncode, 2)
        self.assertIn("source", result.stderr)
        self.assertFalse(store.inspect(db)["attempts"])

    def test_protected_alias_keeps_inventory(self):
        from unittest.mock import patch
        from examples import rosenbrock
        import shutil
        source = self.out.parent / "evidence"
        copy = shutil.copytree(rosenbrock.SOURCE, source / "workbench/default-campaign/studies/rosenbrock")
        alias = source.with_name(source.name.upper())
        resolve = Path.resolve
        if not alias.exists():
            # Emulate a spelling preserved by resolve on case-sensitive hosts.
            alias.symlink_to(source, target_is_directory=True)
            def resolve(path, **kwargs):
                return path.absolute()
        self.assertTrue(alias.samefile(source))
        target = alias / "workbench/default-campaign/studies/rosenbrock" / "nested" / "output"
        before = set(source.rglob("*"))
        with patch.object(rosenbrock, "SOURCE", copy), patch.object(Path, "resolve", resolve):
            with self.assertRaisesRegex(ValueError, "outside"):
                rosenbrock.run(target, pause=True)
        self.assertEqual(set(source.rglob("*")), before)

    def test_parent_traversal_cannot_create_intermediate_evidence_entries(self):
        from unittest.mock import patch
        from examples import rosenbrock
        import shutil
        evidence = self.out.parent / "evidence"
        copy = shutil.copytree(rosenbrock.SOURCE, evidence / "workbench/default-campaign/studies/rosenbrock")
        before = set(evidence.rglob("*"))
        with patch.object(rosenbrock, "SOURCE", copy):
            with self.assertRaisesRegex(ValueError, "parent"):
                rosenbrock.run(evidence / "new/../../figure", pause=True)
        self.assertEqual(set(evidence.rglob("*")), before)
        self.assertFalse((evidence.parent / "figure").exists())

    def test_regression_ledger_swap_cannot_charge_another_bound_run(self):
        from unittest.mock import patch
        from examples import rosenbrock
        run = store.run
        for resume in (False, True):
            with self.subTest(resume=resume), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                first, other = root / "first", root / "other"
                rosenbrock.run(other, pause=True)
                if resume:
                    rosenbrock.run(first, pause=True)
                saved = root / "saved.sqlite"
                observed = {}

                def swap(db, **kwargs):
                    for path in (db, other / "run.sqlite"):
                        snap = store.inspect(path)
                        observed[snap["campaign_id"]] = snap["attempts"]
                    db.rename(saved)
                    (other / "run.sqlite").rename(db)
                    return run(db, **kwargs)

                with patch.object(store, "run", swap):
                    with self.assertRaisesRegex(store.CampaignError, "execution"):
                        rosenbrock.run(first, pause=not resume, resume=resume)
                self.assertEqual(len(observed), 2)
                for path in (saved, first / "run.sqlite"):
                    snap = store.inspect(path)
                    self.assertEqual(snap["attempts"], observed[snap["campaign_id"]])
