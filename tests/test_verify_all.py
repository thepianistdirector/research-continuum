"""A broken sibling must not hide a valid study or campaign."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from continuum import campaign


class VerifyAllTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()

    def check_directory(self):
        return subprocess.run([sys.executable, "-m", "continuum", "verify-all",
                               "--dir", self.inbox], text=True, capture_output=True, timeout=30)

    def test_mixed_directory_rejects_damage_and_continues(self):
        plan = campaign.default_plan()
        plan["studies"] = plan["studies"][:1]
        plan["studies"][0]["study"].update(evaluations_per_policy=8, development_seeds=[11],
                                          confirmation_seeds=[101])
        directory = self.root / "run"
        campaign.create(plan, directory)
        campaign.export(campaign.run(directory), self.inbox / "campaign")
        study = shutil.copytree(self.inbox / "campaign/studies/rosenbrock", self.inbox / "study")
        (self.inbox / "notes.txt").write_text("ignore plain files")
        good = self.check_directory()
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(good.stdout.splitlines(), ['PASS "campaign"', 'PASS "study"'])

        damaged = shutil.copytree(study, self.inbox / "broken\nPASS")
        (damaged / "evidence.json").write_bytes(b"{}")
        (self.inbox / "campaign/manifest.json").unlink()
        (self.inbox / "link").symlink_to(study)
        result = self.check_directory()
        self.assertEqual(result.returncode, 2)
        rows = result.stdout.splitlines()
        self.assertEqual(len(rows), 4)
        self.assertIn(json.dumps(damaged.name), rows[0])
        self.assertIn("checksum/size mismatch: evidence.json", rows[0])
        self.assertIn('FAIL "campaign"', rows[1])
        self.assertIn('FAIL "link"', rows[2])
        self.assertEqual(rows[3], 'PASS "study"')

    def test_empty_or_incomplete_directory_cannot_pass(self):
        result = self.check_directory()
        self.assertEqual(result.returncode, 2)
        self.assertIn("no bundle", result.stderr)
        (self.inbox / "empty").mkdir()
        result = self.check_directory()
        self.assertEqual(result.returncode, 2)
        self.assertIn('FAIL "empty"', result.stdout)

    def test_unexpected_verifier_error_does_not_hide_siblings(self):
        import contextlib
        import io
        from unittest.mock import patch
        from continuum.__main__ import verify_directory
        for name in ("a", "b"):
            (self.inbox / name).mkdir()
        output = io.StringIO()
        with patch("continuum.evidence.verify_bundle", side_effect=[AttributeError("bad input"), {}]):
            with contextlib.redirect_stdout(output):
                self.assertEqual(verify_directory(self.inbox), 2)
        self.assertEqual(output.getvalue().splitlines(), ['FAIL "a" AttributeError "bad input"', 'PASS "b"'])
