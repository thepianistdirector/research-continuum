"""A local, finite question-to-question workflow on trusted public fixtures."""
from pathlib import Path

from continuum import store
from continuum.__main__ import write_new_json, write_new_text
from continuum.campaign import digest, read_json
from continuum.evidence import canonical_bytes, export_bundle, summarize, verify_bundle
from continuum.study import Study, builtin_study


def inside(destination, protected):
    """Account for existing ancestor aliases on case-insensitive filesystems."""
    resolved = output_path(destination).resolve()
    root = Path(protected).resolve(strict=True)
    return (resolved.is_relative_to(root)
            or any(parent.exists() and parent.samefile(root)
                   for parent in (resolved, *resolved.parents)))


def question_map(fixture="rosenbrock"):
    """Return the local reading list and question. Nothing in a citation is executed."""
    if fixture not in ("rosenbrock", "sphere"):
        raise ValueError("unknown fixture")
    study = builtin_study(fixture + "-2d-v1")
    literature = [
        {"title": "Random Search for Hyper-Parameter Optimization (Bergstra & Bengio, 2012)",
         "locator": "https://jmlr.org/papers/v13/bergstra12a.html",
         "role": "Motivates a random baseline. It does not predict this fixture."},
    ]
    if fixture == "rosenbrock":
        literature.insert(0, {"title": "An automatic method for finding the greatest or least value of a function (Rosenbrock, 1960)",
                              "locator": "https://doi.org/10.1093/comjnl/3.3.175",
                              "role": "Historical context for the curved valley, not a replication of the paper."})
    return {"fixture": fixture, "question": study.question, "literature": literature}


def compare_hypotheses():
    return {"candidate": "Coordinate refinement obtains a lower confirmation median.",
            "rival": "Uniform random search obtains a lower confirmation median.",
            "tie": "Equal medians support neither strict prediction.",
            "falsifier": "A tie or a higher median refutes the strict candidate prediction. "
                         "Missing trials, unequal original charges or a failed reserved replay are inconclusive."}


def experiment_plan(fixture="rosenbrock"):
    context = {"version": 1, **question_map(fixture), "hypotheses": compare_hypotheses(),
               "metric": "Median best objective across three public confirmation seeds. Lower is better."}
    draft = builtin_study(fixture + "-2d-v1").to_dict()
    draft.update(evaluations_per_policy=32, revision=digest(context),
                 hypothesis=context["hypotheses"]["candidate"], falsifier=context["hypotheses"]["falsifier"])
    study = Study.from_dict(draft)
    return {**context, "study": study.to_dict(), "clean": study.total_clean_evaluations,
            "reserved": study.total_reserved_evaluations, "controls": 2}


def propose(verdict):
    """A transparent local policy. A suggestion never starts another study."""
    action, question, why = {
        "BASELINE_LOWER": ("check_step", "Does removing step halving change the loss?",
                           "An ablation separates the step schedule from the choice of axes."),
        "CANDIDATE_LOWER": ("transfer", "Does the advantage survive a change of surface?",
                            "A second surface tests whether the effect depends on geometry."),
        "TIE": ("repeat", "Does the tie persist with a fresh seed panel?",
                "A tie cannot distinguish the two strict predictions."),
        "INCONCLUSIVE": ("audit", "Which missing trial, charge or replay prevented a verdict?",
                         "Repair or explain missing evidence before comparing methods."),
    }[verdict]
    return {"action": action, "question": question, "why": why}


def check_plan(root):
    plan = read_json(root / "plan.json")
    if (not isinstance(plan, dict)
            or canonical_bytes(plan) != canonical_bytes(experiment_plan(plan.get("fixture")))):
        raise ValueError("plan differs from the reviewed question, citations or budget")
    return plan


def check_binding(plan, snapshot):
    if snapshot["study_digest"] != Study.from_dict(plan["study"]).digest:
        raise ValueError("study does not belong to this plan")


def is_repeat(snapshot):
    return any(r["id"].startswith("source-reproduction-") for r in snapshot["source_records"])


def require_primary(snapshot):
    if is_repeat(snapshot):
        raise ValueError("a repeat requires its original study and comparison receipt")


def analyze(plan, snapshot):
    check_binding(plan, snapshot)
    s = summarize(snapshot)
    if not s["campaign_complete"]:
        raise ValueError("unfinished study")
    follow = propose("INCONCLUSIVE" if s["failed_attempts"] else s["verdict"])
    medians = {g["policy"]: g["median_best"] for g in s["groups"] if g["phase"] == "confirmation"}
    u = s["uncertainty"]
    if is_repeat(snapshot):
        follow = {"action": "review", "question": "What does the comparison receipt show?",
                  "why": "Check the original study, repeat and any objection together."}
    return {"state": "COMPLETE", "plan_digest": digest(plan), "source_digest": digest(snapshot),
            "medians": medians, "pairs": u["n_pairs"], "interval": u["interval"],
            "median_difference": u["median_difference"], "verdict": s["verdict"],
            "relation": s["hypothesis_relation"], "reasons": s["inconclusive_reasons"],
            "charged": s["charged_evaluations"], "reserved": s["reserved_evaluations"],
            "failures": s["failed_attempts"], "controls": s["control_objective_calls"],
            "next": follow, "review": "UNREVIEWED"}


def notebook(plan, result, *, repeated=False):
    sources = "\n".join(f'- [{r["title"]}]({r["locator"]}) — {r["role"]}' for r in plan["literature"])
    hypotheses = plan["hypotheses"]
    follow = result["next"]
    guidance = ("This is a repeat. The [comparison receipt](receipt.json) and any subsequent "
                "objection control the next decision. Wait for a verified receipt before proceeding."
                if repeated else f"{follow['question']} {follow['why']} New execution requires a new allowance.")
    return f"""# {plan['question']}

## Approved reading

{sources}

## Test frozen before the first trial

- {hypotheses['candidate']}
- {hypotheses['rival']}
- {hypotheses['falsifier']}

{plan['metric']} Each method receives 32 calls per seed. Development and confirmation seeds are disjoint.

## Observation · unreviewed

**{result['verdict']}** · candidate hypothesis {result['relation']}

Confirmation medians: {result['medians']}. Median paired difference: {result['median_difference']}.
Descriptive bootstrap interval: {result['interval']} ({result['pairs']} pairs). No population inference.
Reasons for withholding a verdict: {result['reasons'] or 'none'}.

Charged {result['charged']} of {result['reserved']} reserved evaluations. Failed attempts: {result['failures']}.
Controls: {result['controls']} separate calls. Verification overhead excluded. Equal evaluations do not imply equal time.

## Suggested next question

{guidance}

[Plan](plan.json) · [Evidence](bundle/evidence.json) · [Report](bundle/report.html) · [Decision](result.json)

Source SHA-256 `{result['source_digest']}`. A same-coordinator replay cannot establish independence.
"""


def inspect(directory):
    root = Path(directory)
    plan = check_plan(root)
    result = analyze(plan, verify_bundle(root / "bundle"))
    if canonical_bytes(read_json(root / "result.json")) != canonical_bytes(result):
        raise ValueError("result differs from verified evidence")
    return result


def admit(root, study, allow, **source):
    """Pin local recovery to this execution before running the first trial."""
    snapshot = store.create(study, root / "run.sqlite", **source)
    write_new_json(root / "admission.json", {
        "campaign_id": snapshot["campaign_id"], "study_digest": study.digest,
        "allow": allow, "reserved": study.total_reserved_evaluations,
    })
    return snapshot["campaign_id"]


def check_admission(root, study):
    snapshot = store.inspect(root / "run.sqlite")
    record = read_json(root / "admission.json")
    allowance = record.get("allow") if isinstance(record, dict) else None
    if (type(allowance) is not int or allowance < study.total_reserved_evaluations
            or snapshot["study_digest"] != study.digest
            or record != {"campaign_id": snapshot["campaign_id"], "study_digest": study.digest,
                          "allow": allowance, "reserved": study.total_reserved_evaluations}):
        raise ValueError("ledger differs from the admitted execution")
    return snapshot


def output_path(directory):
    """Validate the original spelling before any recursive directory creation."""
    path = Path(directory)
    if ".." in path.parts:
        raise ValueError("choose an output without parent traversal")
    return path


def start(directory, *, allow, fixture="rosenbrock", pause=False):
    plan = experiment_plan(fixture)
    if type(allow) is not int or allow < plan["reserved"]:
        raise ValueError(f"requires {plan['reserved']} search evaluations (two separate controls excluded)")
    root = output_path(directory)
    root.mkdir(parents=True)
    write_new_json(root / "plan.json", plan)
    db = root / "run.sqlite"
    execution = admit(root, Study.from_dict(plan["study"]), allow)
    if pause:
        partial = summarize(store.run(db, max_trials=2, expected_campaign_id=execution))
        return {"state": "PAUSED", "charged": partial["charged_evaluations"], "reserved": plan["reserved"]}
    return resume(root)


def resume(directory):
    root = Path(directory)
    plan = check_plan(root)
    db = root / "run.sqlite"
    admitted = check_admission(root, Study.from_dict(plan["study"]))
    report = root / "notebook.md"
    if report.exists():
        raise ValueError("output already complete or occupied")
    snapshot = store.run(db, expected_campaign_id=admitted["campaign_id"])
    bundle = root / "bundle"
    if not bundle.exists():
        export_bundle(snapshot, bundle)
    if digest(verify_bundle(bundle)) != digest(snapshot):
        raise ValueError("bundle differs from the local ledger")
    result = analyze(plan, snapshot)
    if not (root / "result.json").exists():
        write_new_json(root / "result.json", result)
    elif inspect(root) != result:
        raise ValueError("stored decision differs")
    write_new_text(report, notebook(plan, result, repeated=is_repeat(snapshot)))
    return result
