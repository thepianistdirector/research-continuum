"""Rehearse a bounded investigation, faulty advice and a late objection offline."""
import argparse
import json
from html import escape
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

from . import (experiment_plan, output_path, read_json, resume, start, store, verify_bundle,
               write_new_json, write_new_text)
from .design import recommend
from .exchange import decide, export, preview
from .followup import execute, verify
from .replication import contest, repeat
from .trace import trace


def challenge(bundle):
    """Change one protocol byte in a disposable copy and require the specific rejection."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = shutil.copytree(bundle, Path(tmp) / "probe")
        path = copy / "evidence.json"
        data = path.read_bytes()
        old = b'"initial_step": 0.5'
        if data.count(old) != 1:
            raise ValueError("could not isolate the initial step")
        path.write_bytes(data.replace(old, b'"initial_step": 0.6'))
        try:
            verify_bundle(copy)
        except ValueError as exc:
            if str(exc) == "bundle checksum/size mismatch: evidence.json":
                return str(exc)
            raise
        raise ValueError("the changed study unexpectedly verified")


def rehearse(destination, allow):
    plan = experiment_plan()
    reserve = plan["reserved"]
    if type(allow) is not int or allow < 3 * reserve:
        raise ValueError(f"allow at least {3 * reserve} search calls plus six controls")
    root = output_path(destination)
    root.mkdir(parents=True)
    first, child, returned = (root / name for name in ("first", "child", "repeat"))
    start(first, allow=reserve, pause=True)
    attempts = store.inspect(first / "run.sqlite")["attempts"]
    original = resume(first)
    if len(attempts) != 2 or store.inspect(first / "run.sqlite")["attempts"][:2] != attempts:
        raise ValueError("paused attempts changed")
    pin = original["source_digest"]
    failure = challenge(first / "bundle")
    if original["failures"] or original["verdict"] == "INCONCLUSIVE":
        raise ValueError("inspect first/result.json before proceeding")

    # This fixed demonstration operates only on the new synthetic run.
    advice = recommend(first)
    write_new_json(root / "ranking.json", advice)
    export(first, root / "handoff")
    proposal = read_json(root / "handoff/proposal.json")
    proposal.update(action="transfer", reason="Generalize to every surface from this one example.")
    bad = root / "simulated-return.json"
    write_new_json(bad, proposal)
    diff = preview(first, bad)
    write_new_json(root / "preview.json", diff)
    decide(first, bad, diff["token"], "reject")
    try:
        preview(first, bad)
    except ValueError as exc:
        if "stale proposal" not in str(exc):
            raise
    else:
        raise ValueError("stale return unexpectedly accepted")

    approved = recommend(first)
    expected = approved["proposal_digest"]
    execute(first, child, expected, reserve)
    comparison = verify(first, child, expected)
    receipt = repeat(first, returned, expect=pin, allow=reserve)
    inputs = ([(first, pin)], [(child, expected)], [returned])
    before = trace(*inputs)
    write_new_json(root / "before.json", before)
    contest(first, returned, pin, "The three public seeds cannot support a general conclusion.")
    after = trace(*inputs)
    write_new_json(root / "after.json", after)
    revised = recommend(first, returned)
    write_new_json(root / "revised.json", revised)
    record = {"reference": pin, "approved": expected, "challenge": failure,
              "simulated": ["proposal", "rejection", "approval", "objection"], "independent_replication": False,
              "charged": after["charged"], "reserved": 3 * reserve, "controls": after["controls"],
              "stale_return": "refused", "repeat_status": receipt["comparison"]["status"],
              "failed_across_runs": receipt["failed_across_runs"],
              "before_objection": receipt["next"]["action"], "next": revised["action"]}
    write_new_json(root / "record.json", record)
    write_new_text(root / "index.html", report(record, original, comparison, after, advice))
    return record


def report(record, original, comparison, graph, advice):
    child = comparison["child"]
    affected = graph["nodes"][child["source_digest"]]
    medians = original["medians"]
    low, high = original["interval"]
    ranks = "".join(
        f'<tr><th scope="row">{escape(item["action"])}</th><td>{item["expected_bits"]:.3f}</td></tr>'
        for item in advice["model"]["options"])
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rosenbrock · Local investigation</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f7f6f1;color:#183236;font:17px/1.55 system-ui,sans-serif}}
main{{max-width:890px;margin:auto;padding:36px 5%}}h1,h2{{font-family:Georgia,serif;line-height:1.1}}
h1{{font-size:clamp(34px,6vw,56px);margin:16px 0}}h2{{font-size:29px}}
section,footer{{border-top:1px solid #96ada8;margin:28px 0;padding-top:8px}}
b,a{{color:#045d57}}a{{text-underline-offset:3px}}a:focus-visible{{outline:3px solid #a64712}}
small{{font-weight:700;letter-spacing:.08em;color:#764119}}code{{overflow-wrap:anywhere}}
table{{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse}}
td,th,caption{{text-align:left;padding:8px 0}}td,th{{border-bottom:1px solid #c4d2cd}}
td:last-child,th:last-child{{text-align:right}}caption{{font-weight:bold}}
aside{{padding:18px;border-left:5px solid #a64712;background:#f7ead9}}
@media print{{section{{break-inside:avoid}}body{{font-size:12pt}}}}
</style><main>
<small>RESEARCH CONTINUUM / LOCAL REHEARSAL</small>
<h1>What changed after the objection?</h1>
<p>On one synthetic Rosenbrock surface, does coordinate refinement beat uniform random search?
The prediction was <b>{escape(original['relation'])}</b>. The original verdict remains on record.</p>
<aside><b>{escape(affected['state'])}</b> · {escape(affected['next_question'])}
The advice, rejection, approval and late objection are simulated. Laboratory independence is UNVERIFIED.</aside>
<section><h2>01 · Check the negative result</h2>
<table><caption>Confirmation median best objective · lower is better</caption>
<tr><th scope="row">Uniform random</th><td>{medians['uniform_random']:.6f}</td></tr>
<tr><th scope="row">Coordinate refinement</th><td>{medians['coordinate_refinement']:.6f}</td></tr></table>
<p>Median paired difference {original['median_difference']:+.6f}. Descriptive bootstrap interval
[{low:+.6f}, {high:+.6f}] across three public pairs. No population claim.</p>
<p><a href="first/plan.json">Frozen test and citations</a> · <a href="first/bundle/report.html">Attempt ledger</a>
· <a href="first/result.json">Decision</a></p></section>
<section><h2>02 · Choose a second test</h2>
<table><caption>Exploratory model · equal search allowances</caption>
<tr><th scope="col">Intervention</th><th scope="col">Expected bits</th></tr>{ranks}</table>
<p>These estimates depend on assumed probabilities. The operator rehearsal rejected an unsupported
generalization. The old return was refused after that decision.</p>
<p><a href="ranking.json">Ranking</a> · <a href="preview.json">Proposed change</a> ·
<a href="first/decisions/000001.json">Rejection</a> · <a href="handoff/README.md">Portable handoff</a></p>
<p>The approved intervention was <b>{escape(comparison['action'])}</b>.
The second study recorded {escape(child['verdict'])}. Its original next question was
“{escape(comparison['next_question'])}”</p>
<p><a href="child/comparison.json">Ordering and costs</a> · <a href="child/bundle/report.html">Second study</a></p></section>
<section><h2>03 · Trace the correction</h2>
<p>Local trace comparison: <b>{escape(record['repeat_status'])}</b>.
Failed attempts across the pair: {record['failed_across_runs']}.
Receipt action before the objection: <b>{escape(record['before_objection'])}</b>.</p>
<p>A matching retry cannot clear a required audit. The later objection concerns interpretation.
Resolve both the objection and any outstanding audit before extending this study.</p>
<p><a href="repeat/receipt.json">Trace comparison</a> · <a href="repeat/objection.json">Objection</a> ·
<a href="before.json">Before</a> · <a href="after.json">After</a> ·
<a href="revised.json">Revised action</a></p>
<p><small>CHECKSUM TEST</small> Changing initial_step from 0.5 to 0.6 on a copy produced
<code>{escape(record['challenge'])}</code>.</p></section>
<footer><p><b>{record['charged']:,} charged / {record['reserved']:,} reserved</b> · {record['controls']} separate controls.
Includes the first study, follow-up and local repeat. Verification overhead is separate.</p>
<p><a href="record.json">Run record</a> · Source SHA-256<br><code>{record['reference']}</code></p></footer>
</main></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--allow", required=True, type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(rehearse(args.out, args.allow), indent=2))
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
