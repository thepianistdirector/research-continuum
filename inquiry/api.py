"""Read-only inquiry API, JSON CLI and local MCP server on standard input/output."""
import argparse
import json
from pathlib import Path
import sys

from continuum.evidence import _read_json
from . import check_plan, compare_hypotheses, digest, experiment_plan, inspect, question_map, read_json
from .design import SingleReturn, recommend
from .replication import review

DESCRIPTIONS = {
    "question.map": "Show the selected question and the roles of its approved citations.",
    "hypothesis.compare": "Read competing predictions, the tie rule and falsifier.",
    "experiment.plan": "Preview the frozen metric, seed lists and evaluation ceiling.",
    "run.inspect": "Verify the selected study and return its bounded numerical summary.",
    "next.propose": "Rank follow-ups with the local model, taking account of supplied disputes.",
}
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_LINE = 65536


class Operations:
    """The host selects input directories. Clients can only name a read operation."""

    def __init__(self, *, fixture=None, study=None, returned=None):
        if fixture is not None and study is not None:
            raise ValueError("choose a fixture or a study")
        if returned is not None and study is None:
            raise ValueError("a returned receipt requires its source")
        if study == "" or returned == "":
            raise ValueError("an explicitly selected directory cannot be empty")
        self.study = Path(study).resolve(strict=True) if study is not None else None
        self.returned = Path(returned).resolve(strict=True) if returned is not None else None
        self.fixture = fixture if fixture is not None else "rosenbrock"
        if self.study is not None:
            plan = check_plan(self.study)
            record = read_json(self.study / "result.json")
            if not isinstance(record, dict) or not isinstance(record.get("source_digest"), str):
                raise ValueError("invalid study selection")
            self.plan_pin = digest(plan)
            if record.get("plan_digest") != self.plan_pin:
                raise ValueError("selected plan differs from the study result")
            self.fixture = plan["fixture"]
            self.pin = record["source_digest"]
            if self.returned is not None:
                receipt = review(self.study, self.returned, self.pin)
                self.return_pin = receipt["comparison"]["fresh_evidence_digest"]

    def tools(self):
        return [{"name": name, "description": text,
                 "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
                 "annotations": {"readOnlyHint": True, "openWorldHint": False, "destructiveHint": False}}
                for name, text in DESCRIPTIONS.items()
                if self.study or name not in ("run.inspect", "next.propose")]

    def call(self, name):
        if self.study is not None:
            result = (recommend(self.study, self.returned) if name == "next.propose"
                      else inspect(self.study))
            if name != "next.propose" and result["plan_digest"] != self.plan_pin:
                raise ValueError("selected plan changed during session")
            if result["source_digest"] != self.pin:
                raise ValueError("selected study changed during session")
            if self.returned is not None:
                # For next.propose check the exact evidence used to rank the
                # actions. An objection can change without replacing the run.
                selected = (result["returned_digest"] if name == "next.propose" else
                            review(self.study, self.returned, self.pin)["comparison"]["fresh_evidence_digest"])
                if selected != self.return_pin:
                    raise ValueError("selected return changed during session")
            if name in ("run.inspect", "next.propose"):
                return result
        if name == "question.map":
            return question_map(self.fixture)
        if name == "hypothesis.compare":
            return compare_hypotheses()
        if name == "experiment.plan":
            return experiment_plan(self.fixture)
        raise ValueError("unknown or unavailable operation")


def error(identifier, code, message):
    return {"jsonrpc": "2.0", "id": identifier, "error": {"code": code, "message": message}}


class Session:
    def __init__(self, operations):
        self.operations = operations
        self.phase = "new"

    def request(self, request):
        if (not isinstance(request, dict) or request.get("jsonrpc") != "2.0"
                or not isinstance(request.get("method"), str)):
            return error(None, -32600, "Invalid request")
        method, params = request["method"], request.get("params", {})
        if "id" not in request:
            if method == "notifications/initialized" and self.phase == "negotiated":
                self.phase = "ready"
            return None
        key = request["id"]
        if type(key) not in (str, int) or (isinstance(key, str) and len(key) > 512):
            return error(None, -32600, "Invalid request ID")
        if not isinstance(params, dict):
            return error(key, -32602, "Expected named parameters")
        if method == "initialize" and self.phase == "new":
            version = params.get("protocolVersion")
            if not isinstance(version, str):
                return error(key, -32602, "Expected a protocol version")
            result = {"protocolVersion": version if version in VERSIONS else VERSIONS[0],
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "research-continuum-inquiry", "version": "0.1.0"}}
            self.phase = "negotiated"
        elif method == "initialize":
            return error(key, -32600, "Session already initialized")
        elif method == "ping":
            result = {}
        elif self.phase != "ready":
            return error(key, -32002, "Initialization required")
        elif method == "tools/list":
            result = {"tools": self.operations.tools()}
        elif method == "tools/call":
            name = params.get("name")
            if (name not in [t["name"] for t in self.operations.tools()]
                    or params.get("arguments", {}) != {} or set(params) - {"name", "arguments", "_meta"}):
                return error(key, -32602, "Unknown operation or unexpected arguments")
            try:
                data = self.operations.call(name)
                result = {"content": [{"type": "text", "text": json.dumps(data, allow_nan=False)}],
                          "structuredContent": data, "isError": False}
            except Exception:  # Keep a tool failure local to its request.
                result = {"content": [{"type": "text", "text": "Local verification failed. Check the original inputs."}],
                          "isError": True}
        else:
            return error(key, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": key, "result": result}


def serve(operations, stream, output):
    session = Session(operations)
    while line := stream.readline(MAX_LINE + 2):
        if len(line.removesuffix(b"\n").removesuffix(b"\r")) > MAX_LINE:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_LINE + 1)
            response = error(None, -32600, "Request exceeds line limit")
        else:
            try:
                message = _read_json(line)
            except ValueError:
                response = error(None, -32700, "Invalid JSON")
            else:
                response = session.request(message)
        if response is not None:
            print(json.dumps(response, allow_nan=False), file=output, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for name in ("mcp", "call"):
        cmd = commands.add_parser(name)
        if name == "call":
            cmd.add_argument("operation", choices=DESCRIPTIONS)
        scope = cmd.add_mutually_exclusive_group()
        scope.add_argument("--fixture", choices=["sphere", "rosenbrock"])
        scope.add_argument("--study")
        cmd.add_argument("--returned", action=SingleReturn)
    args = parser.parse_args()
    try:
        api = Operations(fixture=args.fixture, study=args.study, returned=args.returned)
        if args.mode == "mcp":
            serve(api, sys.stdin.buffer, sys.stdout)
        else:
            print(json.dumps(api.call(args.operation), allow_nan=False, indent=2))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
