"""Authorize exactly one reviewed follow-up with a separate search allowance."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from . import (admit, analyze, canonical_bytes, check_admission, check_plan, digest,
               export_bundle, inside, inspect,
               read_json, store, verify_bundle, write_new_json)
from .design import SingleReturn, intervention, recommend
from .replication import decision_lock, review


def _approved(source, proposal):
    study = intervention(check_plan(source)["study"], proposal)
    if canonical_bytes(study.to_dict()) != canonical_bytes(proposal.get("child_study")):
        raise ValueError("child protocol differs from the approved study")
    return study


def _report(first, second, proposal):
    eligible = all(r["verdict"] != "INCONCLUSIVE" and not r["failures"] for r in (first, second))
    changed = first["verdict"] != second["verdict"] if eligible else None
    if not eligible:
        next_question = "Which failed or incomplete attempt needs investigation?"
    elif proposal["action"] == "repeat" and changed:
        next_question = "Which features of the two public panels explain the reversal?"
    elif changed:
        next_question = "Does the ordering change again on a new public seed panel?"
    else:
        next_question = {
            "check_step": "Does the ordering survive a change of surface with the original policy?",
            "transfer": "Does removing step halving affect the ordering on the original surface?",
            "repeat": "Does the ordering survive a change of surface on the original panel?",
        }[proposal["action"]]
    return {"version": 1, "action": proposal["action"], "proposal_digest": proposal["proposal_digest"],
            "source_digest": first["source_digest"], "original_verdict": first["verdict"],
            "child": second, "ordering_changed": changed, "next_question": next_question,
            "combined_charged": first["charged"] + second["charged"],
            "combined_reserve": first["reserved"] + second["reserved"],
            "combined_controls": first["controls"] + second["controls"],
            "scope": "Parent and child only. Compare ordering, never pool scales or infer causation.",
            "independent_replication": False}


def _reconstruct(source, output, expected):
    first = inspect(source)
    proposal = read_json(output / "proposal.json")
    if not isinstance(proposal, dict):
        raise ValueError("invalid proposal")
    unsigned = {k: v for k, v in proposal.items() if k != "proposal_digest"}
    if (digest(unsigned) != expected or proposal.get("proposal_digest") != expected
            or proposal.get("source_digest") != first["source_digest"]):
        raise ValueError("proposal or source differs from approved digest")
    study = _approved(source, proposal)
    second = analyze({"study": study.to_dict(), "proposal_digest": expected},
                     verify_bundle(output / "bundle"))
    del second["next"]  # A single-study suggestion can repeat the completed intervention.
    return _report(first, second, proposal)


def verify(source, output, expected):
    """Verify historical observations even if a later correction changed today's recommendation."""
    root = Path(output)
    report = _reconstruct(Path(source), root, expected)
    if canonical_bytes(read_json(root / "comparison.json")) != canonical_bytes(report):
        raise ValueError("comparison differs from the verified experiments")
    return report


def execute(source, output, expected, allow, *, returned=None, recover=False):
    source, root = Path(source), Path(output)
    if root.is_symlink() or any(inside(root, p) for p in (source, returned) if p is not None):
        raise ValueError("use a new directory outside the evidence")
    # Never create a lock file inside an invalid source, such as a bundle.
    first = inspect(source)
    if returned is not None:
        review(source, returned, first["source_digest"])
    with decision_lock(source, returned):
        proposal = recommend(source, returned)
        if proposal["proposal_digest"] != expected:
            raise ValueError("stale proposal, review the current recommendation")
        study = _approved(source, proposal)
        if type(allow) is not int or allow < study.total_reserved_evaluations:
            raise ValueError("insufficient follow-up allowance")
        db = root / "run.sqlite"
        if returned is not None:
            receipt = review(source, returned, proposal["source_digest"])
            if digest(receipt) != proposal["receipt_digest"]:
                raise ValueError("returned receipt changed before admission")
        if not recover:
            root.mkdir(parents=True)
            write_new_json(root / "proposal.json", proposal)
            admit(root, study, allow)
        if os.path.lexists(root / "comparison.json"):
            raise ValueError("comparison exists, use verify")
        admitted = check_admission(root, study)
        if digest(read_json(root / "proposal.json")) != digest(proposal):
            raise ValueError("saved study differs from the reviewed proposal")
        fresh = store.run(db, expected_campaign_id=admitted["campaign_id"])
        bundle = root / "bundle"
        if not bundle.exists():
            export_bundle(fresh, bundle)
        if digest(verify_bundle(bundle)) != digest(fresh):
            raise ValueError("export differs from ledger")
        report = _reconstruct(source, root, expected)
        write_new_json(root / "comparison.json", report)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("execute", "verify"):
        cmd = commands.add_parser(name)
        cmd.add_argument("source")
        cmd.add_argument("output")
        cmd.add_argument("--expected", required=True, help="Reviewed proposal digest")
        if name == "execute":
            cmd.add_argument("--allow", type=int, required=True)
            cmd.add_argument("--returned", action=SingleReturn, help="Same repeat directory used for the recommendation")
            cmd.add_argument("--recover", action="store_true")
    args = vars(parser.parse_args())
    try:
        command = execute if args.pop("action") == "execute" else verify
        print(json.dumps(command(**args), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
