"""Selective offline exchange with human-controlled, append-only decisions."""
import argparse
from contextlib import contextmanager
import difflib
import json
import os
import re
from pathlib import Path
import sys

from . import check_plan, digest, inside, inspect, read_json, store, write_new_json, write_new_text

ACTIONS = ("check_step", "transfer", "repeat", "audit", "adjudicate")


def _proposal(data, head):
    if (not isinstance(data, dict) or set(data) != {"version", "base", "action", "reason"}
            or type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("expected a version 1 decision proposal without extra fields")
    if data["base"] != head:
        raise ValueError("stale proposal, export the current revision and reconcile edits")
    reason = data["reason"]
    if (data["action"] not in ACTIONS or not isinstance(reason, str)
            or not reason.strip() or not reason.isprintable() or len(reason) > 600):
        raise ValueError("expected an allowed action and one printable line of up to 600 characters")
    return {"action": data["action"], "reason": reason}


def _entry(history, operation, value):
    last = history[-1]
    if operation == "restore":
        if type(value) is not int or not 0 <= value < len(history):
            raise ValueError("unknown revision")
        choice = history[value]["decision"]
    elif operation in ("accept", "reject"):
        proposed = _proposal(value, last["head"])
        choice = proposed if operation == "accept" else last["decision"]
    else:
        raise ValueError("unknown decision")
    row = {"revision": len(history), "parent": last["head"], "operation": operation,
           "input": value, "decision": choice}
    return {**row, "head": digest(row)}


def _history(directory):
    root = Path(directory)
    result = inspect(root)
    if result["next"]["action"] == "review":
        raise ValueError("edit the original study, then review its repeat")
    initial = {"revision": 0, "source": result["source_digest"],
               "decision": {"action": result["next"]["action"], "reason": result["next"]["why"]}}
    history = [{**initial, "head": digest(initial)}]
    path = root / "decisions"
    if not os.path.lexists(path):
        return history
    if path.is_symlink() or not path.is_dir():
        raise ValueError("unsafe history directory")
    for file in sorted(path.iterdir()):
        # Only the numbered link commits a decision. A crash can leave its
        # unpublished staging file behind before or after that link.
        if (file.name == ".DS_Store" or
                re.fullmatch(r"\.[0-9]{6}\.json\.[a-f0-9]{32}\.staging", file.name)):
            if file.is_symlink() or not file.is_file():
                raise ValueError("unsafe history metadata")
            continue
        if re.fullmatch(r"\._[0-9]{6}\.json", file.name):
            raise ValueError("AppleDouble metadata in history. Verify a clean copy against the saved head.")
        index = len(history)
        if file.name != f"{index:06d}.json" or index > 1000:
            raise ValueError("unexpected history inventory or revision limit")
        raw = read_json(file, limit=32768)
        if not isinstance(raw, dict):
            raise ValueError("malformed history")
        expected = _entry(history, raw.get("operation"), raw.get("input"))
        if digest(expected) != digest(raw):
            raise ValueError("changed decision history")
        history.append(expected)
    return history


def current(directory):
    return _history(directory)[-1]


def selection(directory):
    """Return the audit head and the effective explicit choice, if any."""
    history = _history(directory)
    choices = [None]
    for row in history[1:]:
        if row["operation"] == "restore":
            choice = choices[row["input"]]
        elif row["operation"] == "reject":
            choice = choices[-1]
        else:
            choice = row["decision"]
        choices.append(choice)
    return history[-1]["head"], choices[-1]


def export(directory, destination, *, evidence=False):
    """Select a fixed set of fields. Never copy arbitrary notebook or ledger files."""
    root, out = Path(directory), Path(destination)
    if inside(out, root):
        raise ValueError("choose a new directory outside the inquiry")
    latest = current(root)
    plan = check_plan(root)
    context = {"version": 1, "base": latest["head"], "question": plan["question"],
               "hypotheses": plan["hypotheses"], "metric": plan["metric"],
               "actions": list(ACTIONS), "current_action": latest["decision"]["action"]}
    if evidence:
        result = inspect(root)
        context["evidence"] = {key: result[key] for key in (
            "source_digest", "verdict", "medians", "pairs", "interval", "charged", "failures")}
    out.mkdir(parents=True)
    write_new_json(out / "context.json", context)
    write_new_json(out / "proposal.json", {"version": 1, "base": latest["head"],
                                           "action": context["current_action"], "reason": ""})
    write_new_text(out / "README.md", f"""# Propose the next question

{plan['question']}

Read context.json. Edit only action and reason in proposal.json.
Choose an action from the supplied list. Give one short reason. Return
the proposal for human review. No execution, publication or budget change
is authorized. Evidence, if included, describes a synthetic fixture only.
""")
    return context


def _preview(last, data):
    choice = _proposal(data, last["head"])
    before, after = [json.dumps(item, indent=2, sort_keys=True).splitlines(keepends=True)
                     for item in (last["decision"], choice)]
    return {"diff": "".join(difflib.unified_diff(before, after, "current", "proposed")),
            "token": digest(data), "base": last["head"]}


def preview(directory, proposal):
    return _preview(current(directory), read_json(proposal, limit=16384))


def _append(root, history, operation, value):
    if len(history) > 1000:
        raise ValueError("revision limit reached")
    row = _entry(history, operation, value)
    write_new_json(root / "decisions" / f"{row['revision']:06d}.json", row)
    return row


@contextmanager
def _locked_history(root):
    # Check before creating the lock file, then use only the state read under lock.
    _history(root)
    with store._writer_lock(root / "decisions"):
        yield _history(root)


def decide(directory, proposal, token, operation):
    root = Path(directory)
    with _locked_history(root) as history:
        data = read_json(proposal, limit=16384)
        if _preview(history[-1], data)["token"] != token:
            raise ValueError("preview differs, review this proposal again")
        return _append(root, history, operation, data)


def restore(directory, revision, expected_head):
    root = Path(directory)
    with _locked_history(root) as history:
        if history[-1]["head"] != expected_head:
            raise ValueError("stale restore request")
        return _append(root, history, "restore", revision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    actions = {"current": current, "export": export, "preview": preview, "decide": decide, "restore": restore}
    for name in actions:
        cmd = commands.add_parser(name)
        cmd.add_argument("directory")
        if name == "export":
            cmd.add_argument("destination")
            cmd.add_argument("--evidence", action="store_true")
        if name in ("preview", "decide"):
            cmd.add_argument("proposal")
        if name == "decide":
            cmd.add_argument("operation", choices=["accept", "reject"])
            cmd.add_argument("--token", required=True)
        if name == "restore":
            cmd.add_argument("revision", type=int)
            cmd.add_argument("--expected-head", required=True)
    args = vars(parser.parse_args())
    try:
        result = actions[args.pop("command")](**args)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, RuntimeError) as error:
        print("ERROR:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
