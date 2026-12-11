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
