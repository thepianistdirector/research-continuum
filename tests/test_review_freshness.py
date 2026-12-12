"""Regression tests for stale green results. GitHub calls stay in memory."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_review_bound import (ASTRA, HEAD, MAIN, NEON, OPUS, SECOND, FakeGitHub,
                               rb, receipt, sha)

ROLES = [f"{model}@high" for model in (ASTRA, OPUS, NEON)]
OWNER = dict(id=19, login=rb.OWNER)
ROOT = Path(__file__).resolve().parents[1]


def consume(api, kind, **payload):
    event = dict(repository=dict(full_name=rb.REPO, default_branch="main", owner=OWNER), **payload)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "event.json"
        path.write_text(json.dumps(event))
        env = dict(GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=rb.REPO, GITHUB_SHA=MAIN,
                   GITHUB_EVENT_PATH=str(path), GITHUB_EVENT_NAME=kind,
                   GH_TOKEN="fixture", GITHUB_RUN_ID="18")
        with (patch.dict(rb.os.environ, env, clear=True), patch.object(rb, "github", return_value=api),
              patch.object(rb.sys, "argv", ["review_bound.py", "consume"])):
            return rb.main()


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeGitHub()
        self.api.comment(receipt())
        self.assertTrue(rb.evaluate(self.api, 41, 19, MAIN, 17))
        self.assertEqual(rb.preflight(self.api, 41, ROLES)["head"], HEAD)

    def test_revoked_before_status_refresh(self):
        self.api.comment({"verdict": "CHANGES"})
        with self.assertRaises(ValueError, msg="preflight accepted withdrawn approval"):
            rb.preflight(self.api, 41, ROLES)

    def test_replacement_cannot_borrow_status(self):
        other = receipt()
        other["approvals"][0]["evidence"] = sha("replacement")
        self.api.comment(other)
        self.api.comments.pop(0)
        with self.assertRaises(ValueError, msg="replacement inherited previous success"):
            rb.preflight(self.api, 41, ROLES)

    def test_deleted_withdrawal_stays_blocking(self):
        self.api.comment({"verdict": "CHANGES"})
        self.assertFalse(rb.evaluate(self.api, 41, 19, MAIN, 18))
        self.api.comments.pop()
        self.assertFalse(rb.evaluate(self.api, 41, 19, MAIN, 19), "deleted withdrawal restored success")
        self.assertEqual(self.api.posts[-1]["state"], "failure")

    def test_delete_arrives_before_reader_observes_withdrawal(self):
        self.api.comment({"verdict": "CHANGES"})
        removed = self.api.comments.pop()
        consume(self.api, "issue_comment", action="deleted", issue=dict(number=41, pull_request={"id": 1}),
                comment=removed)
        self.assertEqual(self.api.posts[-1]["state"], "failure", "deletion ignored")
        self.assertFalse(rb.evaluate(self.api, 41, 19, MAIN, 19))

    def test_inaccessible_history_blocks(self):
        def unavailable(path, data=None):
            if "/statuses?" in path:
                raise OSError("history unavailable")
            return self.api(path, data)
        self.assertFalse(rb.evaluate(unavailable, 41, 19, MAIN, 19))

    def test_target_push_invalidates_unchanged_head(self):
        self.api.tip = SECOND
        run = dict(event="push", path=rb.METADATA, head_branch="stack", head_sha=SECOND,
                   head_repository=dict(full_name=rb.REPO), pull_requests=[])
        consume(self.api, "workflow_run", workflow_run=run)
        self.assertEqual([s["state"] for s in self.api.posts], ["success", "failure"])

    def test_target_notifications_are_scoped_and_preflight_catches_missed_push(self):
        run = dict(event="push", path=rb.METADATA, head_branch="stack", head_sha=self.api.tip,
                   head_repository=dict(full_name=rb.REPO), pull_requests=[])
        consume(self.api, "workflow_run", workflow_run=run)
        self.assertEqual(len(self.api.posts), 1, "unchanged status rewritten")
        self.api.tip = SECOND
        consume(self.api, "workflow_run", workflow_run=dict(run, head_branch="other"))
        self.assertEqual(len(self.api.posts), 1, "unrelated push rewrote status")
        with self.assertRaises(ValueError):
            rb.preflight(self.api, 41, ROLES)
        self.assertEqual(len(self.api.posts), 1, "preflight wrote a status")

    def test_scheduled_execution_and_status_are_rejected(self):
        with self.assertRaises(ValueError):
            consume(self.api, "schedule")

        def scheduled_run(path):
            data = self.api(path)
            return dict(data, event="schedule") if path == "actions/runs/17" else data

        with self.assertRaises(ValueError):
            rb.preflight(scheduled_run, 41, ROLES)

    def test_notification_has_no_permissions(self):
        note = (ROOT / rb.METADATA).read_text()
        self.assertIn("  push:", note, "no target push signal")
        self.assertIn("permissions: {}", note)
        self.assertNotIn("checkout", note)
        workflow = (ROOT / rb.WORKFLOW).read_text()
        for config in (workflow, note):
            self.assertNotIn("schedule", config)
            self.assertNotIn("cron:", config)
        self.assertNotIn("  push:", workflow)

    def test_prior_partial_packet_can_grow_but_cannot_lose_an_objection(self):
        from test_review_archive import ArchiveAPI
        for withdrawn in (False, True):
            api = ArchiveAPI(False)

            def add(row, key):
                api.comment(row)
                api.comments[-1].update(id=key, body=rb.GROUP + "\n```json\n" + json.dumps(row) + "\n```")

            add(api.rows[0], 1)
            if withdrawn:
                add({"verdict": "CHANGES"}, 2)
            with patch.object(rb, "load_archive", return_value=api.archive):
                self.assertFalse(rb.evaluate(api, 41, 19, MAIN, 17))
                if withdrawn:
                    api.comments.pop()
                add(api.rows[1], 3)
                add(dict(api.rows[2], supplementary=3), 4)
                self.assertEqual(rb.evaluate(api, 41, 19, MAIN, 18), not withdrawn)

    def test_last_read_failure_cannot_leave_success(self):
        reads = 0

        def flaky(path, data=None):
            nonlocal reads
            if path == "pulls/41":
                reads += 1
                if reads == 2:
                    raise OSError("final read unavailable")
            return self.api(path, data)
        self.assertFalse(rb.evaluate(flaky, 41, 19, MAIN, 18))
        self.assertEqual(self.api.posts[-1]["state"], "failure")
