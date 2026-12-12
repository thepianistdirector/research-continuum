"""Exercise the real stdio boundary with no network or model service."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from inquiry import experiment_plan, start


class TransportTests(unittest.TestCase):
    def session(self, requests, *args):
        script = "".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in requests)
        result = subprocess.run([sys.executable, "-m", "inquiry.api", "mcp", *args],
                                input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def handshake(self):
        return [{"jsonrpc": "2.0", "id": 0, "method": "initialize",
                 "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "offline-test", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"}]

    def call(self, name, **values):
        return {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": values}}

    def test_parity_and_no_execution_or_client_paths(self):
        from inquiry.api import Operations
        requests = self.handshake() + [
            {"jsonrpc": "2.0", "method": "tools/list", "id": 2},
            self.call("experiment.plan"), self.call("run.inspect"),
            self.call("experiment.plan", directory="../elsewhere"), self.call("run.start")]
        init, listed, plan, *refusals = self.session(requests)
        self.assertEqual(init["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(len(listed["result"]["tools"]), 3)
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in listed["result"]["tools"]))
        expected = experiment_plan()
        self.assertEqual(plan["result"]["structuredContent"], expected)
        self.assertEqual(Operations().call("experiment.plan"), expected)
        cli = subprocess.check_output([sys.executable, "-m", "inquiry.api", "call", "experiment.plan"])
        self.assertEqual(json.loads(cli), expected)
        self.assertTrue(all("error" in row for row in refusals))

    def test_scoped_reader_sees_verified_results_and_no_private_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            original = start(root, allow=1536)
            (root / "private.txt").write_text("hidden-content")
            messages = self.handshake() + [self.call("run.inspect"), self.call("next.propose")]
            output = self.session(messages, "--study", root)
            self.assertNotIn("hidden-content", json.dumps(output))
            self.assertEqual(output[1]["result"]["structuredContent"], original)
            self.assertEqual(output[2]["result"]["structuredContent"]["basis"], "local model")
            (root / "bundle/summary.json").write_text("{}")
            failure = self.session(messages, "--study", root)
            self.assertTrue(failure[1]["result"]["isError"])
            self.assertNotIn(tmp, json.dumps(failure))
            self.assertTrue(failure[2]["result"]["isError"])

    def test_bad_messages_do_not_contaminate_next_request(self):
        rows = self.session([self.call("question.map"), "broken", "x"*70000,
                             '{"id":1,"id":2}', *self.handshake(), self.call("question.map")])
        self.assertEqual(len(rows), 6)
        self.assertTrue(all("error" in r for r in rows[:4]))
        self.assertIn("literature", rows[-1]["result"]["structuredContent"])

    def test_empty_paths_and_replaced_study(self):
        from inquiry.api import Operations
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            start(root, allow=1536)
            for kwargs in ({"study": ""}, {"study": root, "returned": ""}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    Operations(**kwargs)
            api = Operations(study=root)
            root.rename(root.with_name("first"))
            start(root, fixture="sphere", allow=1536)
            for tool in api.tools():
                with self.subTest(tool=tool["name"]), self.assertRaisesRegex(ValueError, "changed"):
                    api.call(tool["name"])

    def test_exact_line_limit_repeat_initialize_and_local_error(self):
        from inquiry.api import MAX_LINE, Operations, Session
        from unittest.mock import patch
        ping = json.dumps({"jsonrpc": "2.0", "method": "ping", "id": 9})
        rows = self.session([ping.ljust(MAX_LINE), ping.ljust(MAX_LINE+1),
                             *self.handshake(), self.handshake()[0], ping])
        self.assertIn("result", rows[0])
        self.assertIn("error", rows[1])
        self.assertIn("already", rows[3]["error"]["message"].lower())
        self.assertIn("result", rows[4])
        session = Session(Operations())
        for row in self.handshake():
            session.request(row)
        with patch.object(session.operations, "call", side_effect=KeyError("private")):
            failure = session.request(self.call("question.map"))
            self.assertTrue(failure["result"]["isError"])
            self.assertNotIn("private", json.dumps(failure))
        self.assertFalse(session.request(self.call("question.map"))["result"]["isError"])

    def test_guard_session_pins_return_but_allows_new_objection(self):
        from inquiry.api import Operations
        from inquiry.replication import contest, repeat
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, returned = root / "source", root / "returned"
            pin = start(source, allow=1536)["source_digest"]
            repeat(source, returned, expect=pin, allow=1536)
            api = Operations(study=source, returned=returned)
            contest(source, returned, pin, "Review the evidence")
            self.assertEqual(api.call("next.propose")["action"], "adjudicate")
            returned.rename(root / "original")
            repeat(source, returned, expect=pin, allow=1536)
            for tool in api.tools():
                with self.subTest(tool=tool["name"]), self.assertRaisesRegex(ValueError, "changed"):
                    api.call(tool["name"])

    def test_guard_duplicate_returns_on_both_transports(self):
        for mode in (["call", "next.propose"], ["mcp"]):
            result = subprocess.run([sys.executable, "-m", "inquiry.api", *mode, "--study", "source",
                                     "--returned=a", "--returned", "b"],
                                    input="", text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertIn("only one", result.stderr)

    def test_regression_mixed_plan_and_result_cannot_select_another_fixture(self):
        from inquiry.api import Operations
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            start(root, allow=1536)
            plan = root / "plan.json"
            original = plan.read_bytes()
            plan.write_text(json.dumps(experiment_plan("sphere")))
            with self.assertRaisesRegex(ValueError, "plan"):
                Operations(study=root)
            plan.write_bytes(original)
            api = Operations(study=root)
            self.assertEqual(api.call("question.map")["fixture"], "rosenbrock")
            self.assertEqual(api.call("experiment.plan"), experiment_plan("rosenbrock"))
