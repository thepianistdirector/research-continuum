"""Bind owner-attested review evidence to a live GitHub pull request.

Only the trusted default-branch workflow publishes statuses. The preflight
subcommand is read-only and needs no credentials for a public repository.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
REPO = "thepianistdirector/research-continuum"
URL = f"https://github.com/{REPO}"
MARKER = "review-bound/v1\n"
POLICY = ".github/review-models.json"
WORKFLOW = ".github/workflows/review-bound.yml"
OPUS, ASTRA = "claude-opus-5-5", "gpt-6.3-astra"
FAMILIES = {OPUS: "anthropic", ASTRA: "openai", "gemini-4-neon": "google",
            "gemini-4-neon-high": "google"}


def require(ok, reason="Invalid receipt"):
    if not ok:
        raise ValueError(reason)


def parse(raw):
    def unique(items):
        result = dict(items)
        require(len(result) == len(items), "Duplicate JSON key")
        return result

    return json.loads(raw, object_pairs_hook=unique)


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), "Unexpected receipt fields")


def nonempty(value):
    require(isinstance(value, str) and value.strip())


def commit(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value), "Invalid commit")
    return value


def family(model, effort, policy):
    require(isinstance(model, str) and model in FAMILIES, "Unsupported model")
    require(effort == "high" or (model == ASTRA and effort == "xhigh"), "Unsupported effort")
    require(policy["schema_version"] == 1 and policy["models"].get(model) == FAMILIES[model],
            "Model unavailable in trusted policy")
    return FAMILIES[model]


def names(values):
    require(isinstance(values, list))
    for value in values:
        nonempty(value)
    require(len(values) == len(set(values)))
    return set(values)


def check_correction(record, subject, person, evidence):
    rounds = record["rounds"]
    require(isinstance(rounds, list) and len(rounds) == 3)
    all_findings = set()
    for number, entry in enumerate(rounds, 1):
        fields(entry, "round head merge_base technical supplementary")
        require(type(entry["round"]) is int and entry["round"] == number)
        commit(entry["head"])
        require(entry["merge_base"] == subject["merge_base"])
        found = set()
        for role, model, clear, negative in (
                ("technical", OPUS, "APPROVE", "CHANGES"),
                ("supplementary", ASTRA, "CLEAR", "FINDINGS")):
            report = entry[role]
            person(report, "verdict findings")
            require(report["model"] == model)
            ids = names(report["findings"])
            require(report["verdict"] == (negative if ids else clear))
            found.update(ids)
        all_findings.update(found)
    require(found, "No final finding to correct")
    fix = record["correction"]
    fields(fix, "head reviewed evidence summary addressed tests")
    require(fix["reviewed"] == rounds[-1]["head"] != subject["head"])
    require(fix["head"] == subject["head"] and names(fix["addressed"]) == all_findings)
    nonempty(fix["summary"])
    evidence(fix)
    require(isinstance(fix["tests"], list) and fix["tests"])
    for test in fix["tests"]:
        fields(test, "command before after")
        nonempty(test["command"])
        for stage, result, head in (("before", "FAIL", fix["reviewed"]), ("after", "PASS", fix["head"])):
            run = test[stage]
            fields(run, "head result evidence")
            require(run["head"] == head and run["result"] == result)
            evidence(run)


def validate(record, subject, policy):
    """Each evidence digest identifies a distinct private, owner-verified record."""
    require(isinstance(record, dict))
    fixed = record.get("route") == "BUILDER_FIXED"
    fields(record, "version subject author route approvals" + (" rounds correction" if fixed else ""))
    require(type(record["version"]) is int and record["version"] == 1)
    require(fixed or record["route"] == "APPROVED")
    require(record["subject"] == subject and type(record["subject"]["pr"]) is int
            and type(record["subject"]["author_id"]) is int, "Wrong pull request or commit")
    seen = set()

    def evidence(item):
        digest = item["evidence"]
        require(isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest)
                and digest != "0" * 64 and digest not in seen, "Missing or reused evidence")
        seen.add(digest)

    def person(item, extra=""):
        fields(item, "model effort evidence " + extra)
        evidence(item)
        return family(item["model"], item["effort"], policy)

    families = {person(record["author"])}
    if fixed:
        check_correction(record, subject, person, evidence)
    # A correction receipt never promotes a supplementary or stale review.
    approvals = record["approvals"]
    require(isinstance(approvals, list) and len(approvals) == 2)
    for item in approvals:
        reviewer = person(item, "verdict head merge_base")
        require(reviewer not in families, "Families must be independent")
        families.add(reviewer)
        require(item["verdict"] == "APPROVE" and item["head"] == subject["head"]
                and item["merge_base"] == subject["merge_base"], "Approval not bound to this change")


def merge_base(api, base, head):
    pair = f"{commit(base)}...{commit(head)}"
    return commit(api(f"compare/{pair}?per_page=1")["merge_base_commit"]["sha"])


def subject_for(api, number):
    require(type(number) is int and number > 0)
    pr = api(f"pulls/{number}")
    require(pr["state"] == "open" and not pr["locked"], "Receipt channel closed")
    # The PR payload can report a historical base SHA for stacked branches.
    target = quote(pr["base"]["ref"], safe="/")
    tip = commit(api(f"git/ref/heads/{target}")["object"]["sha"])
    head = commit(pr["head"]["sha"])
    return dict(repository=REPO, pr=number, author_id=pr["user"]["id"], head=head,
                target=pr["base"]["ref"], tip=tip, merge_base=merge_base(api, tip, head))


def comments(api, number):
    for page in range(1, 11):
        items = api(f"issues/{number}/comments?per_page=100&page={page}")
        require(isinstance(items, list))
        yield from items
        if len(items) < 100:
            return
    raise ValueError("Incomplete comment history")


def owner_record(api, number, owner):
    records = []
    for item in comments(api, number):
        user = item["user"]
        if user and user["id"] == owner and user["type"] == "User":
            body = item["body"].replace("\r\n", "\n")
            if body.startswith("review-bound/"):
                require(body.startswith(MARKER))
                records.append(parse(body[len(MARKER):]))
    require(len(records) <= 1, "Ambiguous owner receipts")
    if records:
        require(isinstance(records[0], dict))
        return records[0]
    return None


def binding(subject):
    return hashlib.sha256(json.dumps(subject, sort_keys=True).encode()).hexdigest()[:24]


def verify_history(api, record, subject):
    previous = subject["merge_base"]
    for entry in record.get("rounds", []):
        reviewed = entry["head"]
        require(merge_base(api, previous, reviewed) == previous, "Unrelated review history")
        require(merge_base(api, subject["tip"], reviewed) == entry["merge_base"])
        previous = reviewed
    if "rounds" in record:
        require(merge_base(api, previous, subject["head"]) == previous, "Unrelated correction")


def evaluate(api, number, owner, trusted, run_id):
    """Read the receipt back before success. Never log comments or execute test strings."""
    subject = subject_for(api, number)
    path = "statuses/" + subject["head"]

    def post(state, message):
        api(path, dict(state=state, context="review-bound",
                       description=f"{message} [{binding(subject)}]",
                       target_url=f"{URL}/actions/runs/{run_id}"))

    post("pending", "Reading owner evidence")
    try:
        require(api("commits/main")["sha"] == trusted)
        record = owner_record(api, number, owner)
        if record is None:
            post("failure", "Missing owner receipt")
            return False
        validate(record, subject, parse((ROOT / POLICY).read_bytes()))
        verify_history(api, record, subject)
        require(owner_record(api, number, owner) == record)
        require(subject_for(api, number) == subject and api("commits/main")["sha"] == trusted)
    except (ValueError, KeyError, TypeError, RecursionError, OSError):
        post("failure", "Invalid, stale or unavailable evidence")
        return False
    post("success", "Verified owner receipt")
    return True


def preflight(api, number, roles):
    """Check deployed bytes and a completed consumer run, including the missing-receipt path."""
    main = commit(api("commits/main")["sha"])
    workflow = api("actions/workflows/review-bound.yml")
    require(workflow["state"] == "active", "Consumer disabled")
    for path in (WORKFLOW, POLICY, "tools/review_bound.py"):
        deployed = api(f"contents/{path}?ref={main}")
        require(base64.b64decode(deployed["content"]) == (ROOT / path).read_bytes(),
                "Consumer or policy differs from main")
    policy = parse((ROOT / POLICY).read_bytes())
    require(len(roles) == 3 and all(x.count("@") == 1 for x in roles))
    require(len({family(*x.split("@"), policy) for x in roles}) == 3, "Families must be independent")
    subject = subject_for(api, number)
    list(comments(api, number))
    statuses = api(f"commits/{subject['head']}/status")["statuses"]
    status = next((s for s in statuses if s["context"] == "review-bound"), None)
    require(status and status["creator"]["login"] == "github-actions[bot]", "Consumer has not run")
    expected = {"failure": "Missing owner receipt", "success": "Verified owner receipt"}
    require(status["state"] in expected and status["description"] ==
            f"{expected[status['state']]} [{binding(subject)}]", "Receipt route unavailable or stale")
    match = re.fullmatch(re.escape(URL) + "/actions/runs/([0-9]+)", status["target_url"] or "")
    require(match, "Unknown consumer run")
    run = api("actions/runs/" + match[1])
    require(run["workflow_id"] == workflow["id"] and run["status"] == "completed"
            and run["head_sha"] == main and run["event"] in ("workflow_run", "issue_comment"),
            "Consumer has not run on current main")
    return subject


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def github(token=None):
    opener = build_opener(NoRedirect)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token

    def request(path, data=None):
        payload = None
        if data is not None:
            require(token and re.fullmatch(r"statuses/[a-f0-9]{40}", path))
            payload = json.dumps(data).encode()
        req = Request(f"https://api.github.com/repos/{REPO}/{path}", payload, headers)
        with opener.open(req, timeout=15) as response:
            return json.load(response)
    return request


def event_prs(event, kind):
    repo = event["repository"]
    require(repo["full_name"] == REPO and repo["default_branch"] == "main")
    if kind == "issue_comment":
        require(event["issue"].get("pull_request") and event["comment"]["user"]["id"] == repo["owner"]["id"])
        return [event["issue"]["number"]]
    run = event["workflow_run"]
    require(kind == "workflow_run" and run["event"] == "pull_request" and run["path"] == ".github/workflows/ci.yml")
    return [p["number"] for p in run["pull_requests"]]


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight")
    check.add_argument("number", type=int)
    check.add_argument("roles", nargs=3, metavar="MODEL@EFFORT")
    commands.add_parser("consume")
    args = parser.parse_args()
    if args.command == "preflight":
        print(json.dumps(preflight(github(), args.number, args.roles), sort_keys=True))
        return 0
    require(os.environ["GITHUB_REF"] == "refs/heads/main" and os.environ["GITHUB_REPOSITORY"] == REPO)
    event = parse(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    numbers = event_prs(event, os.environ["GITHUB_EVENT_NAME"])
    require(numbers, "No associated pull request")
    api = github(os.environ["GH_TOKEN"])
    outcomes = [evaluate(api, n, event["repository"]["owner"]["id"], commit(os.environ["GITHUB_SHA"]),
                         int(os.environ["GITHUB_RUN_ID"])) for n in numbers]
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        sys.exit(f"Review-bound blocked ({type(exc).__name__}). Check the deployed consumer and evidence.")
