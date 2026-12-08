"""Deterministic comparison of two verified portable campaign bundles.

Both input bundles are verified from raw evidence before any delta is computed.
Different objective scales are never pooled into an aggregate winner.
"""
from __future__ import annotations

from pathlib import Path

from . import campaign


LIMITATIONS = [
    "Objectives have different scales; study deltas are never pooled into a single aggregate winner.",
    "Diffing verified bundles compares retained descriptive outputs; it does not establish statistical significance or independent review.",
    "Runtime environment differences are reported explicitly alongside numerical deltas.",
]


def _confirmation_median(summary: dict, policy: str) -> float | None:
    for group in summary["groups"]:
        if group["phase"] == "confirmation" and group["policy"] == policy:
            return group["median_best"]
    return None


def _numeric_delta(base_value: int | float | None, target_value: int | float | None) -> int | float | None:
    if base_value is None or target_value is None:
        return None
    return target_value - base_value


def _env_differences(base_env: dict, target_env: dict) -> dict[str, dict[str, object]]:
    diffs: dict[str, dict[str, object]] = {}
    for key in sorted(set(base_env) | set(target_env)):
        left, right = base_env.get(key), target_env.get(key)
        if left != right:
            diffs[key] = {"base": left, "target": right}
    return diffs


def _bundle_header(data: dict, summary: dict) -> dict:
    return {
        "execution_id": data["frozen"]["execution_id"],
        "plan_digest": data["frozen"]["plan_digest"],
        "source_digest": campaign.digest(data),
        "study_count": summary["study_count"],
        "complete": summary["complete"],
        "charged_evaluations": summary["charged_evaluations"],
        "recorded_evaluations": summary["recorded_evaluations"],
        "reserved_evaluations": summary["reserved_evaluations"],
        "failed_attempts": summary["failed_attempts"],
    }


def _study_snapshot_summary(entry: dict) -> dict:
    summary = entry["summary"]
    return {
        "objective": entry["objective"],
        "baseline": entry["baseline"],
        "candidate": entry["candidate"],
        "study_digest": summary["study_digest"],
        "verdict": summary["verdict"],
        "baseline_confirmation_median": _confirmation_median(summary, entry["baseline"]),
        "candidate_confirmation_median": _confirmation_median(summary, entry["candidate"]),
        "charged_evaluations": summary["charged_evaluations"],
        "recorded_evaluations": summary["recorded_evaluations"],
        "failed_attempts": summary["failed_attempts"],
    }


def diff_campaigns(base_bundle: str | Path, target_bundle: str | Path) -> dict:
    """Verify two portable campaign bundles and compute their deterministic diff."""
    base_data = campaign.verify(base_bundle)
    target_data = campaign.verify(target_bundle)
    base_summary = campaign.summarize_campaign(base_data)
    target_summary = campaign.summarize_campaign(target_data)

    base_entries = {entry["id"]: entry for entry in base_summary["studies"]}
    target_entries = {entry["id"]: entry for entry in target_summary["studies"]}

    shared_ids = [entry["id"] for entry in base_summary["studies"] if entry["id"] in target_entries]
    removed_ids = [entry["id"] for entry in base_summary["studies"] if entry["id"] not in target_entries]
    added_ids = [entry["id"] for entry in target_summary["studies"] if entry["id"] not in base_entries]

    studies: list[dict] = []
    any_study_changed = bool(added_ids or removed_ids)

    for study_id in shared_ids:
        left = base_entries[study_id]
        right = target_entries[study_id]
        left_sum = left["summary"]
        right_sum = right["summary"]

        base_b_med = _confirmation_median(left_sum, left["baseline"])
        target_b_med = _confirmation_median(right_sum, right["baseline"])
        base_c_med = _confirmation_median(left_sum, left["candidate"])
        target_c_med = _confirmation_median(right_sum, right["candidate"])

        env_diff = _env_differences(
            base_data["snapshots"][study_id]["environment"],
            target_data["snapshots"][study_id]["environment"],
        )
        objective_changed = left["objective"] != right["objective"]
        protocol_changed = left_sum["study_digest"] != right_sum["study_digest"]
        verdict_changed = left_sum["verdict"] != right_sum["verdict"]
        changed = any((
            objective_changed,
            protocol_changed,
            verdict_changed,
            base_b_med != target_b_med,
            base_c_med != target_c_med,
            left_sum["charged_evaluations"] != right_sum["charged_evaluations"],
            left_sum["recorded_evaluations"] != right_sum["recorded_evaluations"],
            left_sum["failed_attempts"] != right_sum["failed_attempts"],
        ))
        if changed:
            any_study_changed = True

        studies.append({
            "id": study_id,
            "status": "changed" if changed else "unchanged",
            "objective_changed": objective_changed,
            "protocol_changed": protocol_changed,
            "environment_changed": bool(env_diff),
            "objective": {"base": left["objective"], "target": right["objective"]},
            "baseline": {"base": left["baseline"], "target": right["baseline"]},
            "candidate": {"base": left["candidate"], "target": right["candidate"]},
            "verdict": {"base": left_sum["verdict"], "target": right_sum["verdict"], "changed": verdict_changed},
            "baseline_confirmation_median": {
                "base": base_b_med,
                "target": target_b_med,
                "delta": None if objective_changed else _numeric_delta(base_b_med, target_b_med),
            },
            "candidate_confirmation_median": {
                "base": base_c_med,
                "target": target_c_med,
                "delta": None if objective_changed else _numeric_delta(base_c_med, target_c_med),
            },
            "charged_evaluations": {
                "base": left_sum["charged_evaluations"],
                "target": right_sum["charged_evaluations"],
                "delta": right_sum["charged_evaluations"] - left_sum["charged_evaluations"],
            },
            "recorded_evaluations": {
                "base": left_sum["recorded_evaluations"],
                "target": right_sum["recorded_evaluations"],
                "delta": right_sum["recorded_evaluations"] - left_sum["recorded_evaluations"],
            },
            "failed_attempts": {
                "base": left_sum["failed_attempts"],
                "target": right_sum["failed_attempts"],
                "delta": right_sum["failed_attempts"] - left_sum["failed_attempts"],
            },
            "environment_differences": env_diff,
        })

    for study_id in added_ids:
        studies.append({
            "id": study_id,
            "status": "added",
            "target": _study_snapshot_summary(target_entries[study_id]),
        })

    for study_id in removed_ids:
        studies.append({
            "id": study_id,
            "status": "removed",
            "base": _study_snapshot_summary(base_entries[study_id]),
        })

    same_plan = base_data["frozen"]["plan_digest"] == target_data["frozen"]["plan_digest"]
    return {
        "schema_version": 1,
        "type": "CampaignDiff",
        "same_plan": same_plan,
        "has_changes": (not same_plan) or any_study_changed,
        "environment_changed": any(bool(item.get("environment_differences")) for item in studies),
        "base": _bundle_header(base_data, base_summary),
        "target": _bundle_header(target_data, target_summary),
        "inventory": {
            "shared": shared_ids,
            "added": added_ids,
            "removed": removed_ids,
        },
        "studies": studies,
        "limitations": LIMITATIONS.copy(),
    }


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _fmt_num(value: int | float | None) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, int):
        return f"{value:+d}" if value != 0 else "0"
    return f"{value:+.6g}" if value != 0.0 else "0"


def render_markdown(diff_record: dict) -> str:
    """Render a verified CampaignDiff dictionary as a deterministic Markdown report."""
    base = diff_record["base"]
    target = diff_record["target"]
    lines = [
        "# Campaign Diff",
        "",
        f"- **Has changes:** `{diff_record['has_changes']}` · **Same plan:** `{diff_record['same_plan']}`",
        f"- **Base:** `{base['execution_id']}` ({base['study_count']} studies, {base['charged_evaluations']} charged, {base['failed_attempts']} failed)",
        f"- **Target:** `{target['execution_id']}` ({target['study_count']} studies, {target['charged_evaluations']} charged, {target['failed_attempts']} failed)",
        "",
        "| Study | Status | Objective | Verdict (base -> target) | Candidate median delta | Baseline median delta | Charged delta | Failed delta | Env diffs |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for item in diff_record["studies"]:
        sid = _cell(item["id"])
        status = _cell(item["status"])
        if status == "added":
            info = item["target"]
            lines.append(
                f"| `{sid}` | added | `{_cell(info['objective'])}` | — -> `{_cell(info['verdict'])}` "
                f"| n/a | n/a | {_fmt_num(info['charged_evaluations'])} | {_fmt_num(info['failed_attempts'])} | — |"
            )
        elif status == "removed":
            info = item["base"]
            lines.append(
                f"| `{sid}` | removed | `{_cell(info['objective'])}` | `{_cell(info['verdict'])}` -> — "
                f"| n/a | n/a | {_fmt_num(-info['charged_evaluations'])} | {_fmt_num(-info['failed_attempts'])} | — |"
            )
        else:
            obj = (
                f"`{_cell(item['objective']['base'])}`"
                if item["objective"]["base"] == item["objective"]["target"]
                else f"`{_cell(item['objective']['base'])}` -> `{_cell(item['objective']['target'])}`"
            )
            verdict = f"`{_cell(item['verdict']['base'])}` -> `{_cell(item['verdict']['target'])}`"
            env_keys = ", ".join(sorted(item["environment_differences"])) or "none"
            lines.append(
                f"| `{sid}` | {status} | {obj} | {verdict} "
                f"| {_fmt_num(item['candidate_confirmation_median']['delta'])} "
                f"| {_fmt_num(item['baseline_confirmation_median']['delta'])} "
                f"| {_fmt_num(item['charged_evaluations']['delta'])} "
                f"| {_fmt_num(item['failed_attempts']['delta'])} "
                f"| {_cell(env_keys)} |"
            )
    lines.append("")
    lines.append("## Limitations")
    lines.append("")
    for note in diff_record["limitations"]:
        lines.append(f"- {note}")
    lines.append("")
    return "\n".join(lines)
