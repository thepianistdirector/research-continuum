"""Offline contract tests. All records are invented and never sent to GitHub."""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from tools import review_bound as rb

ROOT = Path(__file__).resolve().parents[1]
HEAD, TIP, BASE, FIRST, SECOND, THIRD, MAIN = (c * 40 for c in "abcdef1")
OPUS, ASTRA, NEON = "claude-opus-5-5", "gpt-6.3-astra", "gemini-4-neon"
BODY = f"Built-by: {ASTRA}\nBuilt-by-effort: high"
SUBJECT = dict(pr_body_sha256=hashlib.sha256(BODY.encode()).hexdigest(), repository=rb.REPO, pr=41, author_id=68, head=HEAD,
               target="stack", tip=TIP, merge_base=BASE)
POLICY = json.loads((ROOT / ".github/review-models.json").read_text())


def sha(label):
    return hashlib.sha256(label.encode()).hexdigest()


def person(model, label):
    return dict(model=model, effort="high", evidence=sha(label))


def receipt():
    reviews = [dict(**person(model, model), verdict="APPROVE", head=HEAD, merge_base=BASE)
               for model in (OPUS, NEON)]
    return dict(version=1, subject=SUBJECT.copy(), author=person(ASTRA, "author"),
                route="APPROVED", approvals=reviews)


def fixed():
    record = receipt()
    rounds = []
    for i, (commit, opus, astra) in enumerate([
            (FIRST, "APPROVE", "FINDINGS"), (SECOND, "APPROVE", "CLEAR"),
            (THIRD, "CHANGES", "FINDINGS")], 1):
        rounds.append(dict(
            round=i, head=commit, merge_base=BASE,
            technical=dict(**person(OPUS, f"opus{i}"), verdict=opus,
                           findings=["path"] if i == 3 else []),
            supplementary=dict(**person(ASTRA, f"astra{i}"), verdict=astra,
                               findings=["inventory"] if i != 2 else [])))
    record.update(route="BUILDER_FIXED", rounds=rounds, correction=dict(
        head=HEAD, reviewed=THIRD, evidence=sha("correction"),
        summary="Validate output before creating directories.",
        addressed=["path", "inventory"],
        tests=[dict(command="python3 -m unittest test_inventory",
                    before=dict(head=THIRD, result="FAIL", evidence=sha("red")),
                    after=dict(head=HEAD, result="PASS", evidence=sha("green")))]))
    return record


class RecordTests(unittest.TestCase):
    def check(self, record):
        rb.validate(record, SUBJECT, POLICY)

    def test_direct_and_final_routes(self):
        self.check(receipt())
        self.check(fixed())
        other = receipt()
        other["author"] = person(OPUS, "new author")
        other["approvals"][0].update(person(ASTRA, "other reviewer"))
        self.check(other)

    def test_stale_partial_and_self_approval(self):
        for path, value in [
                ("subject.head", FIRST), ("subject.tip", BASE), ("subject.repository", "other"),
                ("subject.pr", True), ("subject.author_id", 99), ("subject.merge_base", TIP),
                ("subject.target", "other"), ("author.model", "gpt-6.2-astra"),
                ("author.model", "Codex"), ("author.effort", "medium"),
                ("author.effort", "HIGH"), ("author.evidence", "short"),
                ("approvals", []), ("approvals", receipt()["approvals"][:1]),
                ("approvals.0.model", ASTRA), ("approvals.0.model", "gemini-4-neon-high"),
                ("approvals.0.effort", "low"), ("approvals.0.verdict", "CHANGES"),
                ("approvals.0.head", THIRD), ("approvals.0.merge_base", TIP),
                ("approvals.0.evidence", sha("author")), ("approvals.1.model", "gemini-4-neon-medium"),
                ("approvals.1.evidence", sha(OPUS)), ("version", True),
                ("route", "OVERRIDE"), ("waiver", True)]:
            with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                self.check(alter(receipt(), path, value))
        for key in receipt():
            bad = receipt()
            del bad[key]
            with self.assertRaises(ValueError):
                self.check(bad)

    def test_no_relabelling_or_partial_builder_evidence(self):
        for path, value in [
                ("route", "APPROVED"), ("approvals", []), ("rounds", fixed()["rounds"][:2]),
                ("rounds.2.round", 4), ("rounds.2.head", HEAD),
                ("rounds.1.technical.verdict", "NEEDS_EVIDENCE"),
                ("rounds.2.technical.verdict", "APPROVE"),
                ("rounds.2.supplementary.verdict", "APPROVE"),
                ("rounds.2.supplementary.model", OPUS), ("rounds.2.technical.effort", "low"),
                ("rounds.2.technical.findings", []), ("rounds.2.supplementary.findings", []),
                ("correction.reviewed", FIRST), ("correction.head", SECOND),
                ("correction.addressed", ["path"]), ("correction.summary", " "),
                ("correction.tests", []), ("correction.tests.0.before.result", "PASS"),
                ("correction.tests.0.before.head", FIRST), ("correction.tests.0.after.head", FIRST),
                ("correction.tests.0.after.evidence", sha("red")), ("correction.tests.0.command", "")]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.check(alter(fixed(), path, value))

    def test_policy_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            rb.parse('{"a":1,"a":2}')
        bad = copy.deepcopy(POLICY)
        bad["models"][ASTRA] = "other"
        with self.assertRaises(ValueError):
            rb.validate(receipt(), SUBJECT, bad)


def alter(data, path, value):
    obj = data
    *fields, last = path.split(".")
    for key in fields:
        obj = obj[int(key) if isinstance(obj, list) else key]
    obj[last] = value
    return data


class FakeGitHub:
    """Pinned API responses with no transport and no executable PR content."""
    def __init__(self):
        self.comments = []
        self.posts = []
        self.disabled = False
        self.moved = False
        self.tip = TIP
        self.ancestry = True
        self.history_queries = 0
        self.pr = dict(number=41, state="open", merged=False, user={"id": 68}, locked=False,
                       head={"sha": HEAD, "repo": {"full_name": rb.REPO}}, base={"ref": "stack", "sha": TIP, "repo": {"full_name": rb.REPO}},
                       body=BODY)
        self.comparison = BASE
        self.trusted = MAIN

    def comment(self, record, uid=19):
        self.comments.append(dict(id=len(self.comments)+1, user=dict(id=uid, type="User", login=rb.REPO.split("/")[0]),
                                  created_at="2026-12-12T00:00:00Z", updated_at="2026-12-12T00:00:00Z",
                                  body=rb.MARKER + json.dumps(record)))

    def __call__(self, path, data=None):
        if data is not None:
            if path != f"statuses/{HEAD}":
                raise AssertionError(path)
            self.posts.append(data)
            return {}
        if path == "@user":
            return {"id": 19}
        if path == "":
            return dict(owner=dict(id=19, login=rb.REPO.split("/")[0]), permissions=dict(push=True),
                        full_name=rb.REPO, default_branch="main")
        if path.startswith("pulls?"):
            return [self.pr]
        if path == "pulls/41":
            return self.pr
        if path == "git/ref/heads/stack":
            return {"object": {"sha": self.tip}}
        if path == "commits/main":
            return {"sha": self.trusted}
        if path.startswith("compare/"):
            base, head = path.split("/")[1].split("?")[0].split("...")
            historical = base != TIP
            if historical and not self.ancestry:
                return {"merge_base_commit": {"sha": "9"*40}}
            return {"merge_base_commit": {"sha": self.comparison if base == TIP else base}}
        if path.startswith("issues/41/comments?"):
            self.history_queries += 1
            if self.moved and self.history_queries > 1:
                return []
            return copy.deepcopy(self.comments)
        if path == "actions/workflows/review-bound.yml":
            return dict(id=123, path=rb.WORKFLOW, state="disabled" if self.disabled else "active")
        if path.startswith("contents/"):
            import base64
            filename = path.split("?")[0].removeprefix("contents/")
            return {"content": base64.b64encode((ROOT / filename).read_bytes()).decode()}
        if path.startswith(f"commits/{HEAD}/statuses?"):
            return [dict(**post, creator={"login": "github-actions[bot]"})
                    for post in reversed(self.posts)]
        if path == f"commits/{HEAD}/status":
            return {"statuses": [dict(**self.posts[-1], creator={"login": "github-actions[bot]"})]
                    if self.posts else []}
        if path == "actions/runs/17":
            return dict(workflow_id=123, path=rb.WORKFLOW, conclusion=self.posts[-1]["state"], head_sha=MAIN, status="completed", event="workflow_run")
        raise AssertionError(path)


class WorkflowTests(unittest.TestCase):
    def run_check(self, api):
        return rb.evaluate(api, 41, 19, MAIN, 17)

    def test_only_live_owner_record_can_pass(self):
        api = FakeGitHub()
        for record in (receipt(), fixed()):
            with self.subTest(route=record["route"]):
                api.comments = []
                api.posts = []
                api.comment(record)
                self.assertTrue(self.run_check(api))
                self.assertEqual([p["state"] for p in api.posts], ["success"])
                self.assertEqual(api.posts[-1]["context"], "review-bound")

    def test_pr_body_spoof_missing_deleted_partial_stale_or_ambiguous(self):
        for case in ("missing", "spoofed", "partial", "stale", "duplicate", "bad", "deleted"):
            api = FakeGitHub()
            if case != "missing":
                api.comment(receipt(), 68 if case == "spoofed" else 19)
            if case == "spoofed":
                api.pr["body"] += "\n" + rb.MARKER + json.dumps(receipt())
            if case == "partial":
                api.comments[0]["body"] = rb.MARKER + "{}"
            if case == "bad":
                api.comments[0]["body"] = rb.MARKER + "{"
            if case == "stale":
                api.comparison = THIRD
            if case == "duplicate":
                api.comment(receipt())
            if case == "deleted":
                self.assertTrue(self.run_check(api))
                api.comments.clear()
            with self.subTest(case=case):
                self.assertFalse(self.run_check(api))
                self.assertEqual(api.posts[-1]["state"], "failure")

    def test_target_tip_is_read_from_branch_and_merge_base_is_computed(self):
        api = FakeGitHub()
        api.pr["base"]["sha"] = BASE  # GitHub can return the historical branch point.
        self.assertEqual(rb.subject_for(api, 41), SUBJECT)
        api.comment(receipt())
        api.tip = SECOND
        self.assertFalse(self.run_check(api))
        self.assertEqual(api.posts[-1]["state"], "failure")

    def test_edited_during_read_and_unrelated_round(self):
        api = FakeGitHub()
        api.comment(fixed())
        api.moved = True
        self.assertFalse(self.run_check(api))
        api.moved, api.ancestry = False, False
        self.assertFalse(self.run_check(api))

    def test_event_scope(self):
        repo = dict(full_name=rb.REPO, default_branch="main", owner={"id": 19})
        comment = dict(repository=repo, issue=dict(number=41, pull_request={"url": "unused"}),
                       comment=dict(user={"id": 19}))
        self.assertEqual(rb.event_prs(comment, "issue_comment"), [41])
        comment["comment"]["user"]["id"] = 68
        with self.assertRaises(ValueError):
            rb.event_prs(comment, "issue_comment")
        run = dict(repository=repo, workflow_run=dict(event="pull_request", path=".github/workflows/ci.yml",
                                                      pull_requests=[{"number": 41}]))
        self.assertEqual(rb.event_prs(run, "workflow_run"), [41])
        run["workflow_run"]["path"] = ".github/workflows/other.yml"
        with self.assertRaises(ValueError):
            rb.event_prs(run, "workflow_run")

    def test_preflight_requires_real_consumer_and_channel(self):
        api = FakeGitHub()
        roles = [ASTRA+"@high", OPUS+"@high", NEON+"@high"]
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, roles)
        self.assertFalse(self.run_check(api))  # The receipt is missing, but the reader ran.
        self.assertEqual(rb.preflight(api, 41, roles), SUBJECT)
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, ["gpt-6.2-astra@high", *roles[1:]])
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, [roles[0], roles[0], roles[2]])
        api.disabled = True
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, roles)
        api.disabled = False
        api.pr["locked"] = True
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, roles)

    def test_default_branch_events_only(self):
        yml = (ROOT / ".github/workflows/review-bound.yml").read_text()
        for text in ("issue_comment:", "workflow_run:", "statuses: write", "persist-credentials: false",
                     "ref: ${{ github.sha }}", "python3 -I tools/review_bound.py"):
            self.assertIn(text, yml)
        for text in ("pull_request_target", "contents: write", "secrets: inherit",
                     "github.event.comment.body", "download-artifact", "workflow_dispatch:"):
            self.assertNotIn(text, yml)
