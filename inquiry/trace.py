"""Reconstruct a bounded correction graph from explicitly selected, verified studies."""
import argparse
import json
from pathlib import Path
import sys

from . import analyze, check_plan, digest, read_json, verify_bundle
from .exchange import selection
from .followup import verify
from .replication import _source, review

LIMIT = 16


def _parent(raw, parents):
    key = raw.get("source_digest") if isinstance(raw, dict) else None
    if not isinstance(key, str) or key not in parents:
        raise ValueError("missing source for a selected record")
    return key


def trace(sources, children=(), returned=()):
    """Verify every edge first. Never infer a dependency from labels or filenames."""
    if not sources or len(sources) + len(children) + len(returned) > LIMIT:
        raise ValueError("select at least one source and at most 16 total records")
    parents, nodes, edges = {}, {}, []
    runs = set()

    def register(snapshot, kind, state, verdict):
        key = digest(snapshot)
        if key in nodes or snapshot["campaign_id"] in runs:
            raise ValueError("duplicate execution in graph")
        runs.add(snapshot["campaign_id"])
        nodes[key] = {"kind": kind, "state": state, "original_verdict": verdict,
                      "charged": sum(a["charged_evaluations"] for a in snapshot["attempts"]),
                      "controls": sum(c["objectiveCalls"] for c in snapshot["controls"])}
        return key

    for directory, pin in sources:
        plan, snapshot = _source(Path(directory), pin)
        result = analyze(plan, snapshot)
        state = "AUDIT" if result["verdict"] == "INCONCLUSIVE" or result["failures"] else "OBSERVED"
        key = register(snapshot, "question", state, result["verdict"])
        parents[key] = directory
        head, choice = selection(directory)
        nodes[key].update(fixture=plan["fixture"], decision_head=head, selection_digest=digest(choice))

    for directory in returned:
        root = Path(directory)
        raw = read_json(root / "receipt.json")
        comparison = raw.get("comparison") if isinstance(raw, dict) else None
        pin = _parent({"source_digest": comparison.get("source_evidence_digest")}
                      if isinstance(comparison, dict) else {}, parents)
        receipt = review(parents[pin], root, pin)
        proof = receipt["comparison"]
        repeated = verify_bundle(root / "bundle")
        if digest(repeated) != proof["fresh_evidence_digest"]:
            raise ValueError("returned study changed during graph verification")
        status = proof["status"]
        observation = analyze(check_plan(root), repeated)
        key = register(repeated, "repeat", status, observation["verdict"])
        disputed = "objection" in receipt
        edges.append({"from": pin, "to": key, "type": "repeated", "receipt": digest(receipt),
                      "objection_reported": disputed, "independent_replication": False})
        if disputed:
            nodes[pin]["state"] = "ADJUDICATE"
        elif receipt["next"]["action"] == "audit" and nodes[pin]["state"] != "ADJUDICATE":
            nodes[pin]["state"] = "AUDIT"

    for directory, expected in children:
        root = Path(directory)
        proposal = read_json(root / "proposal.json")
        pin = _parent(proposal, parents)
        if digest({k: v for k, v in proposal.items() if k != "proposal_digest"}) != expected:
            raise ValueError("follow-up proposal digest differs")
        result = verify(parents[pin], root, expected)
        snapshot = verify_bundle(root / "bundle")
        if digest(snapshot) != result["child"]["source_digest"]:
            raise ValueError("follow-up study changed during graph verification")
        parent = nodes[pin]
        reasons = []
        if parent["state"] != "OBSERVED":
            reasons.append(parent["state"])
        if proposal["selection_digest"] != parent["selection_digest"]:
            reasons.append("DECISION_CHANGED")
        if proposal["receipt_digest"] and not any(
                edge.get("receipt") == proposal["receipt_digest"] and edge["from"] == pin for edge in edges):
            reasons.append("RETURN_MISSING_OR_CHANGED")
        if result["ordering_changed"] is None:
            reasons.append("INELIGIBLE_COMPARISON")
        key = register(snapshot, "follow-up", "REVISIT" if reasons else "OBSERVED",
                       result["child"]["verdict"])
        nodes[key].update(reasons=reasons, next_question=(
            "Reconcile the disputed or changed evidence before extending this study."
            if reasons else result["next_question"]))
        edges.append({"from": pin, "to": key, "type": "motivated", "action": result["action"],
                      "proposal": expected})

    graph = {"version": 1, "nodes": nodes, "edges": sorted(edges, key=lambda e: (e["from"], e["to"])),
             "charged": sum(node["charged"] for node in nodes.values()),
             "controls": sum(node["controls"] for node in nodes.values()),
             "scope": "Selected records only. A repeat is not evidence of laboratory independence."}
    return {**graph, "digest": digest(graph)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", nargs=2, action="append", required=True, metavar=("DIR", "DIGEST"))
    parser.add_argument("--child", nargs=2, action="append", default=[], metavar=("DIR", "PROPOSAL"))
    parser.add_argument("--returned", action="append", default=[])
    args = parser.parse_args()
    try:
        print(json.dumps(trace(args.source, args.child, args.returned), sort_keys=True, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
