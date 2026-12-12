"""Repeat a pinned inquiry and verify a returned receipt without transferring a database."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys

from . import (Study, admit, analyze, canonical_bytes, check_admission, check_binding, check_plan,
               digest, inside, propose, read_json, require_primary, resume, store, verify_bundle,
               write_new_json)


def _source(root, expect):
    plan = check_plan(root)
    snapshot = verify_bundle(root / "bundle")
    check_binding(plan, snapshot)
    require_primary(snapshot)
    if digest(snapshot) != expect:
        raise ValueError("reference digest differs from the requested study")
    return plan, snapshot


def _decision(source, fresh, plan):
    from continuum.evidence import compare_reproduction
    proof = compare_reproduction(source, fresh)
    first, second = (analyze(plan, run) for run in (source, fresh))
    eligible = (proof["status"] == "MATCH" and first["verdict"] == second["verdict"]
                and not first["failures"] and not second["failures"])
    return {"version": 1, "comparison": proof, "source_environment": source["environment"],
            "independence_established": False, "plan_digest": digest(plan),
            "charged_across_runs": first["charged"] + second["charged"],
            "failed_across_runs": first["failures"] + second["failures"],
            "next": propose(first["verdict"] if eligible else "INCONCLUSIVE")}


def _bound(plan, source, fresh):
    check_binding(plan, fresh)
    key = "source-reproduction-" + source["campaign_id"]
    if [r["locator"] for r in fresh["source_records"] if r["id"] == key] != ["sha256:" + digest(source)]:
        raise ValueError("run was not bound to this source evidence")


def repeat(source_dir, output, *, expect, allow, recover=False):
    """Use a fresh identity and ledger even when the producer and verifier share a host."""
    source_dir, out = Path(source_dir), Path(output)
    plan, source = _source(source_dir, expect)
    if type(allow) is not int or allow < plan["reserved"]:
        raise ValueError("insufficient allowance for the repeat")
    if inside(out, source_dir) or out.is_symlink():
        raise ValueError("repeat must be outside the source directory")
    db = out / "run.sqlite"
    if not recover:
        out.mkdir(parents=True)
        write_new_json(out / "plan.json", plan)
        admit(out, Study.from_dict(plan["study"]), allow, expected_evaluator=source["evaluator_digest"],
              reproduction_source={"campaign_id": source["campaign_id"], "evidence_digest": expect})
    if os.path.lexists(out / "receipt.json"):
        raise ValueError("receipt exists, use review")
    if check_plan(out) != plan:
        raise ValueError("repeat plan differs")
    _bound(plan, source, check_admission(out, Study.from_dict(plan["study"])))
    if not (out / "notebook.md").exists():
        resume(out)
    fresh = verify_bundle(out / "bundle")
    if digest(fresh) != digest(store.inspect(db)):
        raise ValueError("returned study differs from the local run")
    receipt = _decision(source, fresh, plan)
    write_new_json(out / "receipt.json", receipt)
    # A recovered directory can already contain an objection to this receipt.
    return review(source_dir, out, expect)


def _objection(receipt, reason):
    if type(reason) is not str or not reason.strip() or len(reason) > 1000 or not reason.isprintable():
        raise ValueError("provide one plain-text line explaining the dispute")
    return {"receipt_digest": digest(receipt), "reason": reason, "status": "REPORTED"}


def review(source_dir, returned, expect):
    """Recompute the decision. Keep an unsigned objection separate from measured results."""
    plan, source = _source(Path(source_dir), expect)
    root = Path(returned)
    if check_plan(root) != plan:
        raise ValueError("repeat plan differs")
    fresh = verify_bundle(root / "bundle")
    _bound(plan, source, fresh)
    receipt = _decision(source, fresh, plan)
    if canonical_bytes(read_json(root / "receipt.json")) != canonical_bytes(receipt):
        raise ValueError("receipt disagrees with the verified comparison")
    if os.path.lexists(root / "objection.json"):
        obj = read_json(root / "objection.json", limit=16384)
        if not isinstance(obj, dict) or obj != _objection(receipt, obj.get("reason")):
            raise ValueError("objection does not refer to this receipt")
        return {**receipt, "objection": obj, "next": {
            "action": "adjudicate", "question": "Which assumption would distinguish the competing accounts?",
            "why": "A reported objection needs independent assessment before extending this study."}}
    return receipt


@contextmanager
def decision_lock(source, returned=None):
    """Serialize a decision with objections, including those made using a copied source."""
    with store._writer_lock(Path(source) / "decisions"):
        if returned is None:
            yield
            return
        # The return directory is shared even when reviewers use different
        # copies of the original. Lock its inode without adding a file.
        fd = os.open(returned, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise store.CampaignBusy("Another decision is using this return") from exc
            yield
        finally:
            os.close(fd)


def contest(source_dir, returned, expect, reason):
    # Validate both directories before creating a persistent source lock.
    review(source_dir, returned, expect)
    with decision_lock(source_dir, returned):
        record = review(source_dir, returned, expect)
        objection = _objection(record, reason)
        write_new_json(Path(returned) / "objection.json", objection)
        return objection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_subparsers(dest="action", required=True)
    for name in ("repeat", "review", "contest"):
        cmd = action.add_parser(name)
        cmd.add_argument("source")
        cmd.add_argument("returned")
        cmd.add_argument("--expect", required=True, help="Source evidence digest received separately")
        if name == "repeat":
            cmd.add_argument("--allow", required=True, type=int)
            cmd.add_argument("--recover", action="store_true")
        if name == "contest":
            cmd.add_argument("--reason", required=True)
    args = parser.parse_args()
    try:
        if args.action == "repeat":
            result = repeat(args.source, args.returned, expect=args.expect, allow=args.allow, recover=args.recover)
        elif args.action == "review":
            result = review(args.source, args.returned, args.expect)
        else:
            result = contest(args.source, args.returned, args.expect, args.reason)
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        return int("comparison" in result and result["comparison"]["status"] != "MATCH")
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
