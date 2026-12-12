"""Regenerate the published Rosenbrock comparison and challenge a disposable copy."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

from continuum import store
from continuum.__main__ import write_new_json, write_new_text
from continuum.evidence import (canonical_bytes, compare_reproduction, export_bundle,
                                summarize, verify_bundle)
from continuum.study import Study

SOURCE = Path(__file__).resolve().parents[1] / "evidence/workbench/default-campaign/studies/rosenbrock"
PIN = "8a91ec62a248d4b80b2e26a28babc047594f2cee3d5d65d034ba1f59f5d28aa7"


def challenge():
    with tempfile.TemporaryDirectory() as temp:
        copy = shutil.copytree(SOURCE, Path(temp) / "copy", symlinks=True)
        path = copy / "evidence.json"
        data = path.read_bytes()
        original = b'"initial_step": 0.5'
        if data.count(original) != 1 or path.is_symlink():
            raise ValueError("cannot isolate the initial step in the copied protocol")
        path.write_bytes(data.replace(original, b'"initial_step": 0.6'))
        try:
            verify_bundle(copy)
        except ValueError as error:
            if str(error) == "bundle checksum/size mismatch: evidence.json":
                return str(error)
            raise
        raise ValueError("verification accepted a changed initial step")


def figure(summary):
    """Plot the three paired differences on a shared zero-based scale."""
    uncertainty = summary["uncertainty"]
    median = uncertainty["median_difference"]
    low, high = uncertainty["interval"]
    rows = [row for row in summary["trials"] if row["phase"] == "confirmation"]
    values = {(r["seed"], r["policy"]): r["best"] for r in rows}
    marks = []
    for index, seed in enumerate(sorted({row["seed"] for row in rows})):
        delta = values[seed, "coordinate_refinement"] - values[seed, "uniform_random"]
        x, y = 142 + 112 * delta, 148 + 52 * index
        marks.append(f'<text x="32" y="{y + 6}">Seed {seed}</text>'
                     f'<path d="M142 {y} H{x:.3f}" stroke="#85c5bd" stroke-width="5"/>'
                     f'<circle cx="{x:.3f}" cy="{y}" r="7" fill="#00675f"/>'
                     f'<text x="728" y="{y + 6}">{delta:+.6f}</text>')
    ticks = ''.join(f'<path d="M{142 + i*112} 122 V276" stroke="#d8e1e7"/>'
                    f'<text text-anchor="middle" x="{142 + i*112}" y="299">{i}</text>'
                    for i in range(6))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 420" role="img" aria-labelledby="title desc">
<title id="title">Rosenbrock · paired best objective differences</title>
<desc id="desc">Coordinate refinement minus uniform random search. Positive values favor random search.
Median {median:+.6f}. Descriptive interval {low:+.6f} to {high:+.6f} for three public seeds.</desc>
<rect width="880" height="420" fill="#f7fafb"/>
<g fill="#183149" font-family="DejaVu Sans, sans-serif" font-size="17">
<text x="32" y="38" fill="#00675f" font-size="15" font-weight="bold">FIGURE 1   /   ROSENBROCK   •   128 EVALUATIONS PER METHOD AND SEED</text>
<text x="32" y="76" font-size="27" font-weight="bold">Best objective by confirmation pair</text>
<text x="32" y="105">Coordinate refinement minus uniform random search. Positive favors random search.</text>
{ticks}
{''.join(marks)}
<path d="M32 320 H848" stroke="#bdcbd3"/>
<text x="32" y="354" font-size="20" font-weight="bold">Median {median:+.6f}</text>
<text x="300" y="354">Descriptive 95% bootstrap interval [{low:+.6f}, {high:+.6f}]</text>
<text x="32" y="391">Three public pairs only. Check receipt.json for drift, failures and reproduction status.</text>
</g>
</svg>
"""


def run(out, pause=False, resume=False):
    if ".." in out.parts:
        raise ValueError("choose an output without parent traversal")
    evidence = SOURCE.parents[3]
    destination = out.resolve()
    if destination.is_relative_to(evidence) or any(
            p.exists() and p.samefile(evidence) for p in (destination, *destination.parents)):
        raise ValueError("keep outputs outside historical evidence")
    source = verify_bundle(SOURCE)
    if hashlib.sha256(canonical_bytes(source)).hexdigest() != PIN:
        raise ValueError("source differs from the published 0.5.0 evidence")
    db = out / "run.sqlite"
    if not resume:
        out.mkdir(parents=True)
        current = store.create(
            Study.from_dict(source["study"]), db, expected_evaluator=source["evaluator_digest"],
            reproduction_source={"campaign_id": source["campaign_id"], "evidence_digest": PIN})
    if out.is_symlink() or any(os.path.lexists(out / name) for name in ("receipt.json", "figure.svg", "bundle")):
        raise ValueError("use an unfinished run or a new output directory")
    if resume:
        current = store.inspect(db)
    bindings = [r["locator"] for r in current["source_records"]
                if r["id"] == "source-reproduction-" + source["campaign_id"]]
    if (bindings != ["sha256:" + PIN] or current["study_digest"] != source["study_digest"]
            or current["evaluator_digest"] != source["evaluator_digest"]):
        raise ValueError("run does not match the published source")
    execution = current["campaign_id"]
    if not resume:
        store.run(db, max_trials=2, expected_campaign_id=execution)
    if pause:
        print("Paused after two trials. Repeat with --resume in place of --pause.")
        return 0
    fresh = store.run(db, expected_campaign_id=execution)
    proof = compare_reproduction(source, fresh)
    summary = summarize(fresh)
    rejected = challenge()
    receipt = {"reproduction": proof, "source_environment": source["environment"],
               "summary": summary, "challenge": rejected, "figure_sha256": None}
    print("Reproduction:", proof["status"], *proof["deviations"])
    print("Changed initial_step (0.5 to 0.6) rejected:", rejected)
    print("Charged / reserved:", summary["charged_evaluations"], "/", summary["reserved_evaluations"],
          "Failures:", summary["failed_attempts"])
    svg = None
    if (all(row["status"] == "MATCH" for row in proof["comparisons"])
            and summary["verdict"] != "INCONCLUSIVE" and not summary["failed_attempts"]):
        svg = figure(summary)
        receipt["figure_sha256"] = hashlib.sha256(svg.encode()).hexdigest()
        print("Paired median:", summary["uncertainty"]["median_difference"],
              "Interval:", summary["uncertainty"]["interval"])
    else:
        print("Figure withheld. Inspect the receipt for failed or differing trials.")
    export_bundle(fresh, out / "bundle")
    write_new_json(out / "receipt.json", receipt)
    if svg:
        write_new_text(out / "figure.svg", svg)
    return 0 if svg and proof["status"] == "MATCH" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pause", action="store_true", help="Stop after two logical trials")
    mode.add_argument("--resume", action="store_true", help="Continue the same source-bound run")
    try:
        return run(**vars(parser.parse_args()))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        print("ERROR:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
