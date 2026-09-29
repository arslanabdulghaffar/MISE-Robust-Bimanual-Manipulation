"""Pre-outcome checks for label semantics, corruption determinism and preprocessing."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vla_ood_common import ROOT, PROTOCOL, command_for, conditions, language_audit, transform_image
from evaluate_vla_planner_causal import MEAN, STD, preprocess


class VLAOODTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = yaml.safe_load(PROTOCOL.read_text())
        cls.paraphrases = json.loads((ROOT / cls.protocol["language"]["companion"]).read_text())
        root = ROOT / cls.protocol["population"]["dataset"]
        cls.rows = [json.loads(line) for line in (root / "records.jsonl").read_text().splitlines()]
        cls.path = root / cls.rows[0]["image"]

    def test_blocked_templates_keep_requested_action_and_wait_label(self):
        for row in self.rows:
            original = dict(row)
            for key in ("1", "2", "3"):
                command = command_for(row, key, self.paraphrases)
                if row["kind"] == "blocked_skill":
                    self.assertEqual(command, self.paraphrases["sets"][key]["skills"][str(row["requested_phase"])])
                    self.assertNotEqual(row["requested_phase"], row["source_phase"])
                    self.assertEqual(row["label"], 0)
            self.assertEqual(row, original)

    def test_language_is_unseen_without_truncation_or_representation_collisions(self):
        report = language_audit(self.protocol, self.rows)
        self.assertEqual(report["exact_overlap_count"], 0)
        self.assertEqual(report["unique_token_multisets"], 21)
        for template in report["templates"]:
            self.assertFalse(template["truncated"])
            self.assertFalse(template["token_multiset_collision_with_canonical"])
            if template["set"] == "1":
                self.assertEqual(template["unknown_tokens"], [])

    def test_camera_corruptions_are_repeatable_and_leave_source_untouched(self):
        source = Image.open(self.path).convert("RGB")
        before = np.asarray(source).copy()
        for condition in conditions(self.protocol):
            first = transform_image(source, self.rows[0]["image"], condition, self.protocol)
            second = transform_image(source, self.rows[0]["image"], condition, self.protocol)
            self.assertTrue(np.array_equal(first, second), condition["id"])
            self.assertEqual(first.size, source.size)
            self.assertEqual(first.mode, "RGB")
            self.assertTrue(np.array_equal(source, before))

    def test_noise_is_path_determined_and_shared_within_an_image(self):
        source = Image.open(self.path).convert("RGB")
        condition = next(c for c in conditions(self.protocol) if c["id"] == "gaussian_noise_strong")
        first = transform_image(source, "image_a", condition, self.protocol)
        other = transform_image(source, "image_b", condition, self.protocol)
        self.assertFalse(np.array_equal(first, other))

    def test_uncorrupted_cache_preprocessing_equals_frozen_evaluator(self):
        source = Image.open(self.path).convert("RGB")
        condition = conditions(self.protocol)[0]
        cached = np.asarray(transform_image(source, self.rows[0]["image"], condition, self.protocol)
                            .resize((128, 128), Image.Resampling.BILINEAR))
        processed = (cached.astype(np.float32).transpose(2, 0, 1) / 255.0 - MEAN) / STD
        np.testing.assert_array_equal(processed, preprocess(self.path, 128))


if __name__ == "__main__":
    unittest.main()
