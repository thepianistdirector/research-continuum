"""Bind owner-attested review evidence to a live GitHub pull request.

Only the trusted default-branch workflow publishes statuses. The preflight
subcommand uses an existing owner GitHub CLI session for read-only checks.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import subprocess
from pathlib import Path
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
REPO = "thepianistdirector/research-continuum"
URL = f"https://github.com/{REPO}"
MARKER = "review-bound/v1\n"
POLICY = ".github/review-models.json"
WORKFLOW = ".github/workflows/review-bound.yml"
PRIOR = ".github/review-rounds.json"
ARCHIVE = ".github/grouped-reviews.json"
METADATA = ".github/workflows/review-metadata.yml"
GROUP = "<!-- review-bound v1 -->"
OWNER = REPO.split("/")[0]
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

    if record["author"]["model"] == "external":
        fields(record["author"], "model evidence")
        evidence(record["author"])
        families = {"external"}
    else:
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


def subject_for(api, number, pr=None):
    require(type(number) is int and number > 0)
    pr = pr or api(f"pulls/{number}")
    require(positive(pr["number"]) == number and not pr["merged"] and pr["base"]["repo"]["full_name"] == REPO)
    require(pr["state"] == "open" and not pr["locked"], "Receipt channel closed")
    # The PR payload can report a historical base SHA for stacked branches.
    target = quote(pr["base"]["ref"], safe="/")
    tip = commit(api(f"git/ref/heads/{target}")["object"]["sha"])
    head = commit(pr["head"]["sha"])
    return dict(repository=REPO, pr=number, pr_body_sha256=body_hash(pr),
                author_id=positive(pr["user"]["id"]), head=head,
                target=pr["base"]["ref"], tip=tip, merge_base=merge_base(api, tip, head))


def comments(api, number):
    for page in range(1, 11):
        items = api(f"issues/{number}/comments?per_page=100&page={page}")
        require(isinstance(items, list))
        yield from items
        if len(items) < 100:
            return
    raise ValueError("Incomplete comment history")


def load_archive():
    return parse((ROOT / ARCHIVE).read_bytes())


def prior_rounds(number):
    # Additional constraints only. This index never grants archive membership.
    return parse((ROOT / PRIOR).read_bytes())[str(number)]


def body_hash(pr):
    return hashlib.sha256((pr["body"] or "").strip().encode()).hexdigest()


def declaration(pr, owner, policy):
    lines = (pr["body"] or "").splitlines()

    def values(prefix):
        return [s.removeprefix(prefix).strip() for s in lines if s.startswith(prefix)]

    models, efforts = values("Built-by:"), values("Built-by-effort:")
    if not models and not efforts and pr["user"]["id"] != owner:
        return "external", None
    require(len(models) == len(efforts) == 1, "Require exact author and effort")
    family(models[0], efforts[0], policy)
    return models[0], efforts[0]


def positive(n):
    require(type(n) is int and n > 0)
    return n


def digest(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) and value != "0"*64)
    return value


def owner_records(api, number, owner):
    """Take a complete, ordered snapshot. Never skip an invalid owner record."""
    records = {}
    for item in comments(api, number):
        user = item["user"]
        if not user or user["id"] != owner:
            continue
        body = item["body"].replace("\r\n", "\n").lstrip()
        if not body.startswith(("review-bound/", "<!-- review-bound")):
            continue
        require(user["type"] == "User" and user["login"].lower() == OWNER)
        key = positive(item["id"])
        require(key > max(records, default=0))
        nonempty(item["created_at"])
        require(item["created_at"] == item["updated_at"], "Edited evidence")
        if body.startswith(MARKER):
            data = parse(body[len(MARKER):])
            kind = "ordinary"
        else:
            match = re.fullmatch(re.escape(GROUP) + r"\s*```json\s*(.*?)\s*```\s*", body, re.S)
            require(match)
            data = parse(match[1])
            kind = "historical"
        require(isinstance(data, dict))
        records[key] = (kind, data)
    return records


def check_ci(api, subject, record):
    nonempty(record["checks"])
    head = subject["head"]
    current = api("commits/" + head)
    require(current["sha"] == head and len(current["parents"]) == 1
            and current["parents"][0]["sha"] == record["reviewed_parent"])
    run_id = positive(record["check_run_id"])
    run = api(f"actions/runs/{run_id}")
    ci = api("actions/workflows/ci.yml")
    require(positive(run["id"]) == run_id and run["workflow_id"] == positive(ci["id"])
            and run["path"] == ci["path"] == ".github/workflows/ci.yml"
            and run["head_sha"] == head and run["event"] == "pull_request"
            and run["status"] == "completed" and run["conclusion"] == "success"
            and run["repository"]["full_name"] == run["head_repository"]["full_name"] == REPO)
    require(any(p["number"] == subject["pr"] and p["head"]["sha"] == head
                for p in run["pull_requests"]))


def check_fixes(fixes, findings):
    require(isinstance(fixes, list) and fixes and len(fixes) == len(findings))
    for fix in fixes:
        fields(fix, "id finding test correction before after")
        for value in fix.values():
            nonempty(value)
        require(fix["id"] in findings and fix["before"].strip() != fix["after"].strip())
        for field, outcome in (("before", "FAIL"), ("after", "PASS")):
            require(re.fullmatch(outcome + r"\b[,: -]+.*\w.*", fix[field].strip(), re.S),
                    "Require the observed regression failure and passing result")
        findings.remove(fix["id"])
    require(not findings)


def historical(api, records, subject, author, policy):
    """Verify pinned provider records. The supplementary report never supplies a vote."""
    archive = load_archive()
    number, head = subject["pr"], subject["head"]
    require(number != 38 and archive["repository"] == REPO and author[0] == ASTRA)
    pin = archive["pulls"][str(number)]
    last = records[next(reversed(records))]
    common = "round head_sha base_sha pr_body_sha256 author_model author_effort"
    fixed = last["kind"] == "builder_correction"
    extra = "rounds fixes reviewed_parent checks check_run_id" if fixed else "technical supplementary"
    fields(last, common + " kind verdict mode repo pull_number target_sha evidence_sha256 quota_evidence_sha256 " + extra)
    require(last["mode"] == "neon-quota-outage" and last["repo"] == REPO
            and positive(last["pull_number"]) == number and last["target_sha"] == subject["tip"]
            and last["head_sha"] == head == pin["candidate"]
            and last["base_sha"] == subject["merge_base"] == pin["base"]
            and last["pr_body_sha256"] == subject["pr_body_sha256"]
            and (last["author_model"], last["author_effort"]) == author
            and positive(last["round"]) == pin["round"] == 3
            and digest(last["evidence_sha256"]) == pin["digest"]
            and digest(last["quota_evidence_sha256"]) == archive["quotaEvidence"] != pin["digest"])
    if fixed:
        require(last["verdict"] == "BUILDER_FIXED" and pin["astra"] == "FINDINGS")
        require(last["reviewed_parent"] == pin["reviewed"] != head)
        steps = last["rounds"]
        require(isinstance(steps, list) and len(steps) == 3)
    else:
        require(last["kind"] == "grouped_review" and last["verdict"] == "RECORDED"
                and pin["reviewed"] == head and pin["astra"] == "CLEAR")
        steps = [last]

    prior = prior_rounds(number) if fixed else []
    require(not fixed or len(prior) == 2)
    ids, sources, findings = [], set(), set()
    previous = None
    for index, step in enumerate(steps, 1):
        if fixed:
            fields(step, "round head_sha base_sha technical supplementary")
        n = positive(step["round"])
        require(n == (index if fixed else 3))
        reviewed = commit(step["head_sha"])
        require(merge_base(api, subject["tip"], reviewed) == step["base_sha"])
        if previous and previous != reviewed:
            require(merge_base(api, previous, reviewed) == previous)
        previous = reviewed
        body = None
        for role, model, provider, clear, negative in (
                ("technical", OPUS, "opus", "APPROVE", "CHANGES"),
                ("supplementary", ASTRA, "astra", "CLEAR", "FINDINGS")):
            key = positive(step[role])
            ids.append(key)
            row = records[key]
            suffix = " evidence_sha256" if "evidence_sha256" in row else ""
            fields(row, common + " reviewer_model effort verdict findings review_id" + suffix)
            require(row["reviewer_model"] == model and (row["author_model"], row["author_effort"]) == author)
            family(model, row["effort"], policy)
            source = digest(row["review_id"])
            require(source == archive["sources"][str(n)][provider] and source not in sources)
            sources.add(source)
            require(positive(row["round"]) == n and row["head_sha"] == reviewed
                    and row["base_sha"] == step["base_sha"])
            body = body or digest(row["pr_body_sha256"])
            require(row["pr_body_sha256"] == body)
            if not fixed:
                require(body == subject["pr_body_sha256"] and row["evidence_sha256"] == pin["digest"])
            elif suffix:
                require(row["evidence_sha256"] == pin["digest"])
            found = names(row["findings"])
            require(row["verdict"] == (negative if found else clear))
            findings.update(found)
            if n < 3:
                require(prior[n - 1]["head"] == reviewed and prior[n - 1][provider] == row["verdict"])
            else:
                require(reviewed == pin["reviewed"] and step["base_sha"] == pin["base"])
                require(row["verdict"] == pin[provider] and pin["opus"] == "APPROVE")

    # An intervening withdrawal, an extra record or a reordered pair invalidates this packet.
    require(ids == list(records)[:-1], "Superseded or incomplete review")
    if fixed:
        check_fixes(last["fixes"], findings)
        check_ci(api, subject, last)
    else:
        require(not findings)


def open_heads(api, head):
    matches = []
    for page in range(1, 11):
        pulls = api(f"pulls?state=open&per_page=100&page={page}")
        require(isinstance(pulls, list))
        matches.extend(pr["number"] for pr in pulls if pr["head"]["sha"] == head)
        if len(pulls) < 100:
            return matches
    raise ValueError("Incomplete open PR list")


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


def evaluate(api, number, owner, trusted, run_id, trigger=None):
    """Publish one terminal result. Never run a command from review evidence."""
    pr = api(f"pulls/{positive(number)}")
    if pr["state"] != "open" or pr["merged"]:
        return False
    head = commit(pr["head"]["sha"])
    if trigger is not None and head != trigger:
        return False
    label = "Invalid, stale or unavailable evidence"
    passed = False
    subject = None
    try:
        positive(owner)
        require(api("commits/main")["sha"] == trusted)
        subject = subject_for(api, number, pr)
        policy = parse((ROOT / POLICY).read_bytes())
        author = declaration(pr, owner, policy)
        records = owner_records(api, number, owner)
        if not records:
            label = "Missing owner receipt"
        else:
            if all(kind == "historical" for kind, _ in records.values()):
                require(subject["author_id"] == owner and pr["head"]["repo"]["full_name"] == REPO)
                historical(api, {k: row for k, (_, row) in records.items()}, subject, author, policy)
            else:
                require(len(records) == 1)
                record = next(iter(records.values()))[1]
                require((record["author"]["model"], record["author"].get("effort")) == author)
                validate(record, subject, policy)
                verify_history(api, record, subject)
            require(open_heads(api, head) == [number])
            require(owner_records(api, number, owner) == records)
            require(api("commits/main")["sha"] == trusted)
            passed = True
    except (ValueError, KeyError, TypeError, RecursionError, OSError, AttributeError, IndexError):
        pass
    current = api(f"pulls/{number}")
    if current["state"] != "open" or current["merged"] or current["head"]["sha"] != head:
        return False
    if passed:
        try:
            require(current["body"] == pr["body"] and current["head"]["repo"]["full_name"] == pr["head"]["repo"]["full_name"]
                    and subject_for(api, number, current) == subject)
            label = "Verified owner receipt"
        except (ValueError, KeyError, TypeError, OSError):
            passed = False
    api("statuses/" + head, dict(state="success" if passed else "failure", context="review-bound",
                                 description=f"{label} [{binding(subject)}]",
                                 target_url=f"{URL}/actions/runs/{run_id}"))
    return passed


def preflight(api, number, roles):
    """Refuse spending until an owner can use a deployed and working consumer."""
    main = commit(api("commits/main")["sha"])
    workflow = api("actions/workflows/review-bound.yml")
    require(workflow["state"] == "active" and workflow["path"] == WORKFLOW, "Consumer unavailable")
    for path in (WORKFLOW, POLICY, ARCHIVE, PRIOR, METADATA, "tools/review_bound.py"):
        deployed = api(f"contents/{path}?ref={main}")
        require(base64.b64decode(deployed["content"]) == (ROOT / path).read_bytes(),
                "Consumer or policy differs from main")
    repo = api("")
    owner = positive(repo["owner"]["id"])
    require(repo["full_name"] == REPO and repo["default_branch"] == "main"
            and repo["owner"]["login"].lower() == OWNER and repo["permissions"]["push"] is True
            and api("@user")["id"] == owner, "Owner receipt path unavailable")
    policy = parse((ROOT / POLICY).read_bytes())
    pr = api(f"pulls/{positive(number)}")
    subject = subject_for(api, number, pr)
    model, effort = declaration(pr, owner, policy)
    require(len(roles) == 3 and roles[0] == ("external" if effort is None else f"{model}@{effort}"))
    families = {family(model, effort, policy) if effort else "external"}
    for role in roles[1:]:
        require(role.count("@") == 1)
        families.add(family(*role.split("@"), policy))
    require(len(families) == 3, "Families must be independent")
    require(open_heads(api, subject["head"]) == [number])
    records = owner_records(api, number, owner)
    statuses = api(f"commits/{subject['head']}/status")["statuses"]
    status = next((s for s in statuses if s["context"] == "review-bound"), None)
    require(status and status["creator"]["login"] == "github-actions[bot]", "Consumer has not run")
    expected = {"failure": "Missing owner receipt", "success": "Verified owner receipt"}
    require(status["state"] in expected and bool(records) == (status["state"] == "success")
            and status["description"] == f"{expected[status['state']]} [{binding(subject)}]",
            "Receipt route unavailable or stale")
    match = re.fullmatch(re.escape(URL) + "/actions/runs/([1-9][0-9]*)", status["target_url"] or "")
    require(match, "Unknown consumer run")
    run = api("actions/runs/" + match[1])
    require(run["workflow_id"] == workflow["id"] and run["status"] == "completed"
            and run["path"] == WORKFLOW and run["conclusion"] == status["state"]
            and run["head_sha"] == main and run["event"] in ("workflow_run", "issue_comment"),
            "Consumer has not run on current main")
    current = api(f"pulls/{number}")
    require(current["body"] == pr["body"] and subject_for(api, number, current) == subject
            and api("commits/main")["sha"] == main and owner_records(api, number, owner) == records)
    return subject


def owner_read(path):
    """Use an existing GitHub CLI session only for explicit read-only preflight."""
    import subprocess
    endpoint = "user" if path == "@user" else f"repos/{REPO}" + ("/" + path if path else "")
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint],
                            capture_output=True, timeout=20, check=True)
    return parse(result.stdout)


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
    require(kind == "workflow_run" and run["event"] == "pull_request" and run["path"] in (".github/workflows/ci.yml", METADATA))
    return [p["number"] for p in run.get("pull_requests", [])]


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight")
    check.add_argument("number", type=int)
    check.add_argument("roles", nargs=3, metavar="MODEL@EFFORT")
    commands.add_parser("consume")
    args = parser.parse_args()
    if args.command == "preflight":
        print(json.dumps(preflight(owner_read, args.number, args.roles), sort_keys=True))
        return 0
    require(os.environ["GITHUB_REF"] == "refs/heads/main" and os.environ["GITHUB_REPOSITORY"] == REPO)
    event = parse(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    api = github(os.environ["GH_TOKEN"])
    require(event["repository"]["owner"]["login"].lower() == OWNER)
    numbers = event_prs(event, os.environ["GITHUB_EVENT_NAME"])
    trigger = None
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_run":
        trigger = commit(event["workflow_run"]["head_sha"])
        numbers = open_heads(api, trigger)[:1]
    if not numbers:
        return 0
    outcomes = [evaluate(api, n, event["repository"]["owner"]["id"], commit(os.environ["GITHUB_SHA"]),
                         int(os.environ["GITHUB_RUN_ID"]), trigger) for n in numbers]
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        sys.exit(f"Review-bound blocked ({type(exc).__name__}). Check the deployed consumer and evidence.")
