"""A correction redirects dependent work without editing prior evidence."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from inquiry import start
from inquiry.design import recommend
from inquiry.followup import execute
from inquiry.replication import repeat, contest


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        cls.a, cls.b, cls.child, cls.returned = (root / key for key in ("a", "b", "child", "returned"))
        cls.first = start(cls.a, allow=1536)["source_digest"]
        cls.second = start(cls.b, allow=1536, fixture="sphere")["source_digest"]
        cls.proposal = recommend(cls.a)["proposal_digest"]
        cls.follow = execute(cls.a, cls.child, cls.proposal, 1536)["child"]["source_digest"]
        repeat(cls.a, cls.returned, expect=cls.first, allow=1536)

    def test_late_objection_propagates_only_along_verified_edge(self):
        from inquiry.trace import trace
        sources = [(self.a, self.first), (self.b, self.second)]
        children = [(self.child, self.proposal)]
        before = (self.child / "comparison.json").read_bytes()
        original = trace(sources, children, [self.returned])
        self.assertEqual(original["nodes"][self.follow]["state"], "OBSERVED")
        with tempfile.TemporaryDirectory() as tmp:
            returned = shutil.copytree(self.returned, Path(tmp) / "objection")
            contest(self.a, returned, self.first, "The choice of trial panel is disputed.")
            result = trace(sources, children, [returned])
        self.assertEqual(result["nodes"][self.first]["state"], "ADJUDICATE")
        self.assertEqual(result["nodes"][self.follow]["state"], "REVISIT")
        self.assertEqual(result["nodes"][self.second], original["nodes"][self.second])
        self.assertEqual(result["nodes"][self.follow]["original_verdict"], "BASELINE_LOWER")
        self.assertEqual(result["charged"], 4 * 768)
        self.assertEqual((self.child / "comparison.json").read_bytes(), before)
        self.assertNotEqual(original["digest"], result["digest"])

    def test_dangling_and_duplicate_evidence_fails_closed(self):
        from inquiry.trace import trace
        a, b = (self.a, self.first), (self.b, self.second)
        with self.assertRaisesRegex(ValueError, "source"):
            trace([b], [(self.child, self.proposal)])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            trace([a], returned=[self.returned, self.returned])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            trace([a, a])
        with self.assertRaisesRegex(ValueError, "reference"):
            trace([(self.a, self.second)])

    def test_no_path_injection_or_trust_in_objection_text(self):
        from inquiry.trace import trace
        with tempfile.TemporaryDirectory() as tmp:
            path = shutil.copytree(self.returned, Path(tmp) / "copy")
            contest(self.a, path, self.first, "Untrusted private notes.")
            packet = trace([(self.a, self.first)], returned=[path])
            self.assertNotIn("private notes", json.dumps(packet))
            self.assertNotIn(str(path), json.dumps(packet))

    def test_rejection_preserves_selection_and_repeat_verdict(self):
        from inquiry.exchange import export, preview, decide
        from inquiry.trace import trace
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = shutil.copytree(self.a, root / "source")
            export(src, root / "share")
            path = root / "share/proposal.json"
            path.write_text(json.dumps(dict(json.loads(path.read_text()), action="transfer", reason="Other")))
            decide(src, path, preview(src, path)["token"], "reject")
            graph = trace([(src, self.first)], [(self.child, self.proposal)], [self.returned])
            node = next(n for n in graph["nodes"].values() if n["kind"] == "repeat")
            with self.subTest("comparison"):
                self.assertEqual(node["original_verdict"], "BASELINE_LOWER")
                self.assertEqual(node["state"], "MATCH")
            self.assertEqual(graph["nodes"][self.follow]["reasons"], [])
            export(src, root / "next")
            path = root / "next/proposal.json"
            path.write_text(json.dumps(dict(json.loads(path.read_text()), action="transfer", reason="Other")))
            decide(src, path, preview(src, path)["token"], "accept")
            graph = trace([(src, self.first)], [(self.child, self.proposal)])
            self.assertEqual(graph["nodes"][self.follow]["reasons"], ["DECISION_CHANGED"])

    def test_guard_repeat_cannot_be_an_uncontested_root(self):
        from inquiry import inspect
        from inquiry.trace import trace
        pin = inspect(self.returned)["source_digest"]
        with self.assertRaisesRegex(ValueError, "repeat"):
            trace([(self.returned, pin)])
