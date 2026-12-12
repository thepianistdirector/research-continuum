"""Authorize exactly one reviewed follow-up with a separate search allowance."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from . import (Study, analyze, canonical_bytes, check_plan, digest, export_bundle, inspect,
               read_json, store, verify_bundle, write_new_json)
from .design import recommend


def intervention(parent, proposal):
    """Derive the child protocol without importing code or untrusted settings."""
    study = dict(parent)
    action = proposal["action"]
    if action == "check_step":
        study["candidate"] = "coordinate_fixed_step"
    elif action == "transfer":
        # Preserve the domain, initial step and start point across surfaces.
        study["evaluator"] = {"sphere-2d-v1": "rosenbrock-2d-v1",
                              "rosenbrock-2d-v1": "sphere-2d-v1"}[parent["evaluator"]]
    elif action == "repeat":
        study.update(development_seeds=[44, 55, 66], confirmation_seeds=[404, 505, 606])
    else:
        raise ValueError("audit or adjudicate first, no execution authorized")
    policy = study["candidate"]
    study.update(study_id="follow-" + action, revision=digest(proposal),
                 question=proposal["question"],
                 hypothesis=f"{policy} obtains a lower confirmation median than uniform random search.",
                 falsifier="Equal or higher median refutes the strict prediction. Unequal original charges, "
                           "missing trials or an unsuccessful reserved replay are inconclusive.")
    return Study.from_dict(study)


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
    study = intervention(check_plan(source)["study"], proposal)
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
    if root.is_symlink() or any(root.resolve().is_relative_to(Path(p).resolve())
                                for p in (source, returned) if p is not None):
        raise ValueError("use a new directory outside the evidence")
    with store._writer_lock(source / "decisions"):
        proposal = recommend(source, returned)
        if proposal["proposal_digest"] != expected:
            raise ValueError("stale proposal, review the current recommendation")
        study = intervention(check_plan(source)["study"], proposal)
        if type(allow) is not int or allow < study.total_reserved_evaluations:
            raise ValueError("insufficient follow-up allowance")
        db = root / "run.sqlite"
        if not recover:
            root.mkdir(parents=True)
            write_new_json(root / "proposal.json", proposal)
            store.create(study, db)
        if os.path.lexists(root / "comparison.json"):
            raise ValueError("comparison exists, use verify")
        if (digest(read_json(root / "proposal.json")) != digest(proposal)
                or store.inspect(db)["study_digest"] != study.digest):
            raise ValueError("saved study differs from the reviewed proposal")
        fresh = store.run(db)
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
            cmd.add_argument("--returned", help="Same repeat directory used for the recommendation")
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
