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
            self.assertEqual(record["stale_return"], "refused")
            ranked = json.loads((root / "ranking.json").read_text())
            self.assertEqual(len(ranked["model"]["options"]), 3)
            child = json.loads((root / "child/proposal.json").read_text())
            self.assertEqual(child["basis"], "local model")
            rejected = json.loads((root / "first/decisions/000001.json").read_text())
            self.assertEqual(rejected["operation"], "reject")
            self.assertTrue(rejected["input"]["reason"])
            summary = json.loads((root / "first/bundle/summary.json").read_text())
            self.assertEqual(len(summary["uncertainty"]["differences"]), 3)
            guide = (Path(__file__).resolve().parents[1] / "docs/rehearsal.md").read_text()
            self.assertIn("uncertainty.differences", guide)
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

    def test_retry_match_still_requires_audit(self):
        from unittest.mock import patch
        from continuum import store
        from inquiry import demo
        original = store.make_policy
        repeat = demo.repeat

        def with_timeout(*args, **kwargs):
            pending = True

            def fail_once(*values):
                nonlocal pending
                if pending:
                    pending = False
                    raise TimeoutError
                return original(*values)

            with patch.object(store, "make_policy", fail_once):
                return repeat(*args, **kwargs)

        with tempfile.TemporaryDirectory() as tmp, patch.object(demo, "repeat", with_timeout):
            root = Path(tmp) / "demo"
            record = demo.rehearse(root, 4608)
            self.assertEqual(record["repeat_status"], "MATCH")
            receipt = json.loads((root / "repeat/receipt.json").read_text())
            self.assertEqual(receipt["next"]["action"], "audit")
            self.assertEqual(receipt["failed_across_runs"], 1)
            self.assertIn("Failed attempts across the pair: 1", (root / "index.html").read_text())
            self.assertEqual(record["before_objection"], "audit")
            self.assertIn("audit", (root / "index.html").read_text())

    def test_regression_traversal_stops_before_directory_or_search(self):
        from inquiry import start, inspect
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = start(root / "first", allow=1536)
            bundle = root / "first/bundle"
            for path in ("x/../walk", "first/bundle/new/../../../second"):
                with self.subTest(path=path):
                    before = set(root.rglob("*"))
                    result = subprocess.run([sys.executable, "-m", "inquiry.demo", "--out",
                                             root / path, "--allow", "4608"],
                                            capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("parent", result.stderr)
                    self.assertEqual(set(root.rglob("*")), before)
                    self.assertFalse((bundle / "new").exists())
                    self.assertEqual(inspect(root / "first"), original)
