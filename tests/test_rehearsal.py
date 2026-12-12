"""Run the documented offline path and verify the visible evidence chain."""
import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.targets.append(dict(attrs)["href"])


class RehearsalTests(unittest.TestCase):
    def test_end_to_end_negative_path_and_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            cmd = [sys.executable, "-m", "inquiry.demo", "--out", root, "--allow"]
            small = subprocess.run([*cmd, "4607"], capture_output=True, text=True, timeout=15)
            self.assertEqual(small.returncode, 2)
            self.assertIn("4608", small.stderr)
            self.assertFalse(root.exists())
            result = subprocess.run([*cmd, "4608"], capture_output=True, text=True, timeout=100)
            self.assertEqual(result.returncode, 0, result.stderr)
            record = json.loads(result.stdout)
            self.assertEqual(record["charged"], 2304)
            self.assertEqual(record["next"], "adjudicate")
            self.assertFalse(record["independent_replication"])
            self.assertIn("approval", record["simulated"])
            self.assertEqual(record["challenge"], "bundle checksum/size mismatch: evidence.json")
            before, after = [json.loads((root / name).read_text()) for name in ("before.json", "after.json")]
            self.assertNotEqual(before["digest"], after["digest"])
            self.assertEqual(after["controls"], 6)
            self.assertEqual({n["state"] for n in after["nodes"].values()}, {"ADJUDICATE", "REVISIT", "MATCH"})
            html = (root / "index.html").read_text()
            for word in ("contradicted", "REVISIT", "CHECKSUM", "2,304", "4,608", "simulated", "UNVERIFIED"):
                self.assertIn(word, html)
            links = Links()
            links.feed(html)
            self.assertGreaterEqual(len(links.targets), 10)
            for target in links.targets:
                self.assertTrue((root / target).is_file(), target)
            self.assertNotIn("<script", html)
            again = subprocess.run([*cmd, "4608"], capture_output=True, text=True, timeout=15)
            self.assertEqual(again.returncode, 2)
            self.assertEqual((root / "index.html").read_text(), html)
