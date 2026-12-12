"""A small local Bayesian design assistant. Probabilities are hypotheses, not measured rates."""
import argparse
import json
import math
from pathlib import Path
import sys

from continuum.evidence import summarize
from . import Study, check_plan, digest, inspect, require_primary, verify_bundle
from .exchange import selection
from .replication import review

# Probability that the coordinate policy beats random search for one seed.
# Columns: original condition, fixed step, different surface, fresh panel.
MODELS = {
    "step schedule hurts": (0.15, 0.85, 0.15, 0.15),
    "surface favors refinement": (0.85, 0.85, 0.15, 0.85),
    "surface hinders refinement": (0.15, 0.15, 0.70, 0.15),
    "stable advantage": (0.85, 0.85, 0.85, 0.85),
    "stable disadvantage": (0.15, 0.15, 0.15, 0.15),
    "little separation": (0.50, 0.50, 0.50, 0.50),
}
QUESTIONS = {
    "check_step": "Does the ordering change if step halving is removed?",
    "transfer": "Does the ordering change on the other public surface?",
    "repeat": "Does the ordering persist on a fresh public seed panel?",
    "audit": "Which failure, charge or runtime difference prevented a comparison?",
    "adjudicate": "Which assumption would distinguish the disputed explanations?",
}


def information(weights, chances):
    """Expected KL divergence in bits after observing a three-seed win count."""
    gain = 0.0
    for wins in range(4):
        probabilities = [math.comb(3, wins) * p**wins * (1 - p)**(3 - wins) for p in chances]
        marginal = sum(w * p for w, p in zip(weights, probabilities))
        gain += sum(w * p * math.log2(p / marginal) for w, p in zip(weights, probabilities) if w * p)
    return max(0.0, gain)


def rank(differences):
    """Exploratory design under equal priors, conditional on a frozen public panel."""
    if len(differences) != 3 or any(type(x) not in (float, int) or not math.isfinite(x)
                                     for x in differences):
        raise ValueError("expected three finite candidate-minus-random differences")
    wins = sum(x < 0 for x in differences)
    columns = ("original", "check_step", "transfer", "repeat")
    probabilities = {name: dict(zip(columns, row, strict=True)) for name, row in MODELS.items()}
    likelihood = [row["original"]**wins * (1 - row["original"])**(3 - wins)
                  for row in probabilities.values()]
    weights = [v / sum(likelihood) for v in likelihood]
    options = []
    for action in columns[1:]:
        gain = information(weights, [row[action] for row in probabilities.values()])
        options.append({"action": action, "expected_bits": round(gain, 9),
                        "bits_per_reserved_call": round(gain / 1536, 12)})
    options.sort(key=lambda row: (-row["expected_bits"], row["action"]))
    return {"model": "three-pair-design-v1", "wins": wins, "probabilities": probabilities,
            "posterior": dict(zip(probabilities, weights, strict=True)),
            "options": options, "assumptions": "Equal priors. Illustrative conditional win probabilities. "
            "Ties count as non-wins. Three independent binary outcomes are a planning approximation."}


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
    # Bind the full decision, including ranking assumptions. The child and
    # outer digest are derived afterwards and cannot be inputs to themselves.
    decision = {k: v for k, v in proposal.items() if k not in ("child_study", "proposal_digest")}
    study.update(study_id="follow-" + action, revision=digest(decision),
                 question=proposal["question"],
                 hypothesis=f"{policy} obtains a lower confirmation median than uniform random search.",
                 falsifier="Equal or higher median refutes the strict prediction. Unequal original charges, "
                           "missing trials or an unsuccessful reserved replay are inconclusive.")
    return Study.from_dict(study)


def recommend(directory, returned=None):
    """A verified dispute or an ineligible study always precedes any automated ranking."""
    root = Path(directory)
    result = inspect(root)
    snapshot = verify_bundle(root / "bundle")
    if digest(snapshot) != result["source_digest"]:
        raise ValueError("source changed during planning")
    require_primary(snapshot)
    summary = summarize(snapshot)
    head, choice = selection(root)
    receipt = review(root, returned, result["source_digest"]) if returned is not None else None
    model = None
    if receipt and receipt["next"]["action"] in ("audit", "adjudicate"):
        action, basis = receipt["next"]["action"], "returned evidence"
    elif result["verdict"] == "INCONCLUSIVE" or result["failures"]:
        action, basis = "audit", "ineligible or failed run"
    else:
        model = rank(summary["uncertainty"]["differences"])
        if choice is not None:
            action, basis = choice["action"], "operator decision"
        else:
            action, basis = model["options"][0]["action"], "local model"
    plan = check_plan(root)
    recommendation = {
        "version": 1, "source_digest": result["source_digest"], "decision_head": head,
        "selection_digest": digest(choice),
        "receipt_digest": digest(receipt) if receipt else None, "model": model,
        "returned_digest": receipt["comparison"]["fresh_evidence_digest"] if receipt else None,
        "action": action, "question": QUESTIONS[action], "basis": basis,
        "reserved": 0 if action in ("audit", "adjudicate") else plan["reserved"],
        "controls": 0 if action in ("audit", "adjudicate") else plan["controls"],
        "independent_replication": "UNVERIFIED",
    }
    if recommendation["reserved"]:
        recommendation["child_study"] = intervention(plan["study"], recommendation).to_dict()
    return {**recommendation, "proposal_digest": digest(recommendation)}


class SingleReturn(argparse.Action):
    """Do not silently drop an earlier receipt, which may contain a dispute."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None or not values:
            parser.error("supply only one nonempty --returned directory")
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    parser.add_argument("--returned", action=SingleReturn, help="Check a second study and any reported objection")
    args = parser.parse_args()
    try:
        print(json.dumps(recommend(args.directory, args.returned), sort_keys=True, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
