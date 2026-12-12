"""Check the repository's model map without simulating a review decision."""
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReviewModelTests(unittest.TestCase):
    def test_current_model_families(self):
        policy = json.loads((ROOT / ".github/review-models.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["schema_version"], 1)
        models = policy["models"]
        self.assertEqual(models.get("gpt-6.3-astra"), "openai")
        for alias in ("gpt-6.2-astra", "gpt", "gpt-6.3", "GPT-6.3-Astra",
                      "gpt-6.3-astra-low", "gpt-6.3-astra-high"):
            with self.subTest(alias=alias):
                self.assertNotIn(alias, models)
        self.assertEqual(models["claude-opus-5-5"], "anthropic")
        for suffix in ("", "-high", "-medium"):
            self.assertEqual(models["gemini-4-neon" + suffix], "google")

    def test_original_artwork_credit_is_preserved(self):
        notes = (ROOT / "docs/assets/tanduna/IMAGES.md").read_text(encoding="utf-8")
        self.assertTrue(any("2026-12-08" in line and "model `gpt-6.2-astra`" in line
                            for line in notes.splitlines()))
