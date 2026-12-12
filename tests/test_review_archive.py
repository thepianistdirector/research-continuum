"""In-memory owner records and Actions responses. Never submit these fixtures."""
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from test_review_bound import (rb, FakeGitHub, ASTRA, OPUS, NEON, HEAD, BASE, TIP,
                               MAIN, FIRST, SECOND, THIRD, sha, alter)

BODY = "Built-by: gpt-6.3-astra\nBuilt-by-effort: high"


def batch(fixed):
    archive = dict(repository=rb.REPO, quotaEvidence=sha("quota"),
                   sources={str(i): dict(opus=sha(f"o{i}"), astra=sha(f"a{i}")) for i in (1, 2, 3)},
                   pulls={"41": dict(reviewed=THIRD if fixed else HEAD, candidate=HEAD,
                                     digest=sha("batch"), base=BASE, round=3, opus="APPROVE",
                                     astra="FINDINGS" if fixed else "CLEAR")})
    common = dict(author_model=ASTRA, author_effort="high", head_sha=HEAD, base_sha=BASE,
                  pr_body_sha256=sha(BODY), evidence_sha256=sha("batch"), round=3)
    rows, steps = [], []
    for i, head in (enumerate([FIRST, SECOND, THIRD], 1) if fixed else [(3, HEAD)]):
        steps.append(dict(round=i, head_sha=head, base_sha=BASE, technical=len(rows)+1,
                          supplementary=len(rows)+2))
        for model, source in [(OPUS, "opus"), (ASTRA, "astra")]:
            row = dict(common, head_sha=head, round=i, reviewer_model=model, effort="high",
                       review_id=archive["sources"][str(i)][source], findings=[])
            if model == OPUS:
                row["verdict"] = "APPROVE"
            else:
                row.update(verdict="FINDINGS" if fixed else "CLEAR", findings=[f"F{i}"] if fixed else [])
            rows.append(row)
    last = dict(common, target_sha=TIP, repo=rb.REPO, pull_number=41, mode="neon-quota-outage",
                quota_evidence_sha256=archive["quotaEvidence"])
    if fixed:
        last.update(kind="builder_correction", verdict="BUILDER_FIXED", rounds=steps,
                    reviewed_parent=THIRD, check_run_id=83, checks="CI",
                    fixes=[dict(id=f"F{i}", finding="wrong count", correction="pin count",
                                test="python3 -m unittest", before="FAIL, count differs",
                                after="PASS, counts agree") for i in (1, 2, 3)])
    else:
        last.update(kind="grouped_review", verdict="RECORDED", technical=1, supplementary=2)
    return archive, rows + [last]


class ArchiveAPI(FakeGitHub):
    def __init__(self, fixed):
        super().__init__()
        self.archive, self.rows = batch(fixed)
        self.pr.update(body=BODY, user={"id": 19}, number=41)
        self.parent = [dict(sha=THIRD)]
        self.ci = dict(id=83, workflow_id=88, path=".github/workflows/ci.yml", head_sha=HEAD,
                       status="completed", conclusion="success", event="pull_request",
                       repository=dict(full_name=rb.REPO), head_repository=dict(full_name=rb.REPO),
                       pull_requests=[dict(number=41, head=dict(sha=HEAD))])

    def __call__(self, path, data=None):
        if path == "actions/runs/83":
            return self.ci
        if path == "actions/workflows/ci.yml":
            return dict(id=88, path=".github/workflows/ci.yml")
        if path == f"commits/{HEAD}":
            return dict(sha=HEAD, parents=self.parent)
        return super().__call__(path, data)


class ArchiveTests(unittest.TestCase):
    def assess(self, api, edited=None, spoof=None, wrong_login=None, event=False):
        api.comments = []
        for i, row in enumerate(api.rows):
            api.comment(row, 68 if i == spoof else 19)
            c = api.comments[-1]
            c["body"] = "<!-- review-bound v1 -->\n```json\n" + json.dumps(row) + "\n```"
            if edited == i:
                c["updated_at"] = "later"
            if wrong_login == i:
                c["user"]["login"] = "not-owner"
        prior = [dict(head=head, opus="APPROVE", astra="FINDINGS") for head in (FIRST, SECOND)]
        with (patch.object(rb, "load_archive", return_value=api.archive),
              patch.object(rb, "prior_rounds", return_value=prior)):
            if event:
                passed = self.consume(api)
            else:
                passed = rb.evaluate(api, 41, 19, MAIN, 17)
        self.assertEqual(len(api.posts), 1)
        self.assertEqual(api.posts[0]["state"], "success" if passed else "failure")
        return passed

    def test_pinned_direct_and_single_parent_correction(self):
        for fixed in (False, True):
            self.assertTrue(self.assess(ArchiveAPI(fixed)))

    def test_owner_only_and_unedited(self):
        for i in range(7):
            for field in ("edited", "spoof", "wrong_login"):
                with self.subTest(index=i, field=field):
                    self.assertFalse(self.assess(ArchiveAPI(True), **{field: i}))

    def test_original_records_and_revocation(self):
        for fixed in (False, True):
            for entry in (None, {}, "bad", dict(verdict="CHANGES", reviewer_model=OPUS,
                                                head_sha=THIRD if fixed else HEAD)):
                for after in (False, True):
                    api = ArchiveAPI(fixed)
                    if after:
                        api.rows.append(entry)
                    else:
                        api.rows.insert(-2, entry)
                        link = api.rows[-1]["rounds"][-1] if fixed else api.rows[-1]
                        link["supplementary"] += 1
                    self.assertFalse(self.assess(api))

    def test_binding_and_model_failures(self):
        for key, value in [
                ("archive", {}), ("archive.pulls.41.candidate", FIRST),
                ("archive.pulls.41.opus", "CHANGES"), ("archive.pulls.41.reviewed", THIRD),
                ("archive.pulls.41.astra", "FINDINGS"), ("archive.repository", "wrong"),
                ("pr.user.id", 33), ("pr.body", BODY + " changed"), ("pr.body", "no declaration"),
                ("rows.0.effort", "medium"), ("rows.0.reviewer_model", ASTRA),
                ("rows.0.author_model", "gpt-6.2-astra"), ("rows.0.verdict", "CHANGES"),
                ("rows.0.findings", ["x"]), ("rows.1.verdict", "APPROVE"),
                ("rows.1.reviewer_model", "gpt-6.3-astra-high"), ("rows.1.head_sha", THIRD),
                ("rows.1.effort", None), ("rows.1.review_id", sha("o3")),
                ("rows.1.verdict", "UNVERIFIED"), ("rows.2.evidence_sha256", "prefix"),
                ("rows.2.pull_number", 38), ("rows.2.supplementary", True),
                ("rows.2.base_sha", TIP), ("rows.2.target_sha", BASE), ("rows.2.mode", "other"),
                ("rows.2.quota_evidence_sha256", sha("other"))]:
            api = ArchiveAPI(False)
            alter(vars(api), key, value)
            with self.subTest(key=key):
                self.assertFalse(self.assess(api))

    def test_correction_cannot_drop_proof_or_borrow_ci(self):
        for key, value in [
                ("rows.6.rounds", []), ("rows.6.rounds.0.technical", 3),
                ("rows.6.fixes.0.after", "FAIL, count differs"), ("rows.6.fixes.1.test", ""),
                ("rows.6.fixes.0.after", "FAIL, still broken"), ("rows.6.fixes.1.id", "F3"), ("rows.6.fixes.2.correction", ""),
                ("rows.6.reviewed_parent", FIRST), ("rows.6.checks", ""),
                ("rows.0.review_id", sha("o3")), ("rows.2.effort", "low"),
                ("rows.1.verdict", "UNVERIFIED"), ("rows.1.findings", ["other"]),
                ("rows.4.verdict", "NEEDS_EVIDENCE"), ("rows.5.findings", []),
                ("ancestry", False), ("parent", [dict(sha=THIRD), dict(sha=TIP)]),
                ("parent.0.sha", FIRST), ("ci.head_repository.full_name", "other"),
                ("ci.repository.full_name", "other"), ("ci.workflow_id", 89),
                ("ci.head_sha", THIRD), ("ci.event", "push"), ("ci.status", "queued"),
                ("ci.pull_requests.0.number", 42), ("ci.conclusion", "failure"),
                ("ci.path", ".github/workflows/other.yml")]:
            api = ArchiveAPI(True)
            alter(vars(api), key, value)
            with self.subTest(key=key):
                self.assertFalse(self.assess(api))

    def test_real_registry_scope(self):
        archive = rb.load_archive()
        self.assertEqual(set(map(int, archive["pulls"])), {24,25,26,27,28,29,30,31,33,34,35})
        self.assertEqual(archive["repository"], rb.REPO)
        self.assertNotIn("38", archive["pulls"])
        self.assertEqual(sum(row["candidate"] == row["reviewed"] for row in archive["pulls"].values()), 4)

    def test_round_one_cannot_be_replaced_by_another_ancestor_or_relabelled(self):
        for change in ("ancestor", "verdict"):
            api = ArchiveAPI(True)
            if change == "ancestor":
                api.rows[-1]["rounds"][0]["head_sha"] = "9" * 40
                for row in api.rows[:2]:
                    row["head_sha"] = "9" * 40
            else:
                api.rows[0].update(verdict="CHANGES", findings=["F1"])
            self.assertFalse(self.assess(api))

    def test_closed_ambiguous_and_changing_inputs(self):
        api = ArchiveAPI(False)
        api.pr["state"] = "closed"
        self.assertFalse(rb.evaluate(api, 41, 19, MAIN, 17))
        self.assertEqual(api.posts, [])
        with patch.object(rb, "open_heads", return_value=[41, 42]):
            self.assertFalse(self.assess(ArchiveAPI(False)))
        api = ArchiveAPI(False)
        api.moved = True
        self.assertFalse(self.assess(api))

    def test_preflight_matches_verified_owner_and_author(self):
        api = FakeGitHub()
        self.assertFalse(rb.evaluate(api, 41, 19, MAIN, 17))
        roles = [ASTRA+"@high", OPUS+"@high", NEON+"@high"]
        for role in ("external", ASTRA+"@xhigh", ASTRA+"@medium", "codex@high"):
            with self.assertRaises(ValueError):
                rb.preflight(api, 41, [role, *roles[1:]])
        for path, override in [
                ("@user", {"id": 20}), ("actions/runs/17", {"conclusion": "startup_failure"}),
                ("actions/runs/17", {"path": ".github/workflows/ci.yml"}),
                ("actions/runs/17", {"head_sha": HEAD})]:
            def modified(request):
                value = api(request)
                return dict(value, **override) if request == path else value
            with self.assertRaises(ValueError):
                rb.preflight(modified, 41, roles)
        api.pr["body"] = "External contribution"
        self.assertFalse(rb.evaluate(api, 41, 19, MAIN, 17))
        self.assertEqual(rb.preflight(api, 41, ["external", *roles[1:]])["author_id"], 68)
        api.pr["user"]["id"] = 19
        with self.assertRaises(ValueError):
            rb.preflight(api, 41, ["external", *roles[1:]])

    def consume(self, api):
        owner = dict(id=19, login=rb.OWNER)
        event = dict(repository=dict(full_name=rb.REPO, default_branch="main", owner=owner),
                     issue=dict(number=41, pull_request={"url": "unused"}), comment=dict(user=owner))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "event.json"
            path.write_text(json.dumps(event))
            env = dict(GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=rb.REPO, GITHUB_SHA=MAIN,
                       GITHUB_EVENT_PATH=str(path), GITHUB_EVENT_NAME="issue_comment",
                       GH_TOKEN="fixture", GITHUB_RUN_ID="17")
            with (patch.dict(rb.os.environ, env, clear=True), patch.object(rb, "github", return_value=api),
                  patch.object(rb.sys, "argv", ["review_bound.py", "consume"])):
                return rb.main() == 0

    def test_owner_comment_through_entrypoint(self):
        for fixed in (False, True):
            self.assertTrue(self.assess(ArchiveAPI(fixed), event=True))
            api = ArchiveAPI(fixed)
            api.rows[-1]["target_sha"] = FIRST
            self.assertFalse(self.assess(api, event=True))

    def test_ordinary_receipt_bound_to_body_and_owner(self):
        from test_review_bound import receipt
        for case in ("changed", "edited", "revoked", "ambiguous"):
            api = FakeGitHub()
            api.comment(receipt())
            if case == "changed":
                api.pr["body"] += " changed"
            if case == "edited":
                api.comments[0]["updated_at"] = "later"
            if case == "revoked":
                api.comment({"verdict": "CHANGES"})
            if case == "ambiguous":
                api.pr["body"] += "\nBuilt-by: gpt-6.3-astra"
            self.assertFalse(self.consume(api))
            self.assertEqual([x["state"] for x in api.posts], ["failure"])
