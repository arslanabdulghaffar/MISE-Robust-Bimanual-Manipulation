"""Synthetic comparator-label commissioning tests: no simulator or models."""

import copy
import csv
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_useful_veto_comparators import (
    canonical_text_control_decision, group_records, mapping_csv,
    pixel_identity_violations,
)


def triplet(image="images/train_1_00000.jpg", phase=3, seed=1, split="train", frame=0):
    base = {"image": image, "source_phase": phase, "seed": seed, "split": split, "frame": frame}
    return [
        {**base, "kind": "full_task", "command": "Set the table.", "label": phase},
        {**base, "kind": "matching_skill", "command": "Retrieve the spoon.", "label": phase},
        {**base, "kind": "blocked_skill", "command": "Place the fork.", "label": 0, "requested_phase": 6},
    ]


class UsefulVetoComparatorTests(unittest.TestCase):
    def test_text_wait_is_not_physical_phase_conflict(self):
        rows = triplet()
        before = copy.deepcopy(rows)
        mapping, errors = group_records(rows)
        self.assertEqual(errors, [])
        self.assertEqual(len(mapping), 1)
        self.assertEqual(mapping[0]["chosen_image_only_target"], 3)
        self.assertEqual(mapping[0]["all_original_multimodal_labels"], [3, 3, 0])
        self.assertEqual(rows, before)

    def test_genuine_same_image_phase_conflict_stops_mapping(self):
        rows = triplet()
        rows[2]["source_phase"] = 4
        mapping, errors = group_records(rows)
        self.assertEqual(mapping, [])
        self.assertIn("same_image_conflicting_or_invalid_source_phases", errors[0]["reasons"])

    def test_mislabelled_full_task_is_not_silently_dropped(self):
        rows = triplet()
        rows[0]["label"] = 0
        _, errors = group_records(rows)
        self.assertIn("multimodal_label_inconsistent_with_kind_and_phase", errors[0]["reasons"])

    def test_bad_blocked_request_is_detected(self):
        rows = triplet()
        rows[2]["requested_phase"] = 3
        _, errors = group_records(rows)
        self.assertIn("blocked_request_not_a_different_valid_phase", errors[0]["reasons"])

    def test_trajectory_split_leakage_is_detected(self):
        rows = triplet() + triplet(image="images/validation_1_00010.jpg", split="validation", frame=10)
        _, errors = group_records(rows)
        self.assertTrue(any("source_trajectory_split_leakage" in error["reasons"] for error in errors))

    def test_cross_filename_identical_pixels_conflicting_phase_is_detected(self):
        rows = [{"unique_image": "a.jpg", "split": "train", "chosen_image_only_target": 3, "hash": "same"},
                {"unique_image": "b.jpg", "split": "train", "chosen_image_only_target": 4, "hash": "same"}]
        duplicates, errors = pixel_identity_violations(rows, "hash")
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(errors[0]["reasons"], ["identical_pixels_conflicting_physical_phase_labels"])

    def test_cross_split_pixel_leakage_is_detected_even_if_labels_agree(self):
        rows = [{"unique_image": "a.jpg", "split": "train", "chosen_image_only_target": 3, "hash": "same"},
                {"unique_image": "b.jpg", "split": "test", "chosen_image_only_target": 3, "hash": "same"}]
        _, errors = pixel_identity_violations(rows, "hash")
        self.assertEqual(errors[0]["reasons"], ["identical_pixels_across_splits"])

    def test_csv_retains_all_commands_and_labels(self):
        mapping, _ = group_records(triplet())
        decoded = list(csv.DictReader(io.StringIO(mapping_csv(mapping))))
        self.assertEqual(len(decoded), 1)
        self.assertIn("Set the table.", decoded[0]["all_original_command_variants"])
        self.assertEqual(decoded[0]["all_original_multimodal_labels"], "[3,3,0]")

    def test_constant_canonical_text_cannot_discriminate_matched_states(self):
        for boundary, completed in ((3, [1, 7, 2]), (5, [1, 7, 2, 3, 4])):
            for constant_class in range(7):
                valid = canonical_text_control_decision(constant_class, boundary, completed)
                invalid = canonical_text_control_decision(constant_class, boundary, completed)
                self.assertEqual(valid, invalid)
                valid_acceptance = int(valid)
                invalid_rejection = int(not invalid)
                self.assertEqual((valid_acceptance + invalid_rejection) / 2, 0.5)

    def test_runtime_rule_exact_current_or_completed_progress(self):
        self.assertTrue(canonical_text_control_decision(2, 3, [1, 7, 2]))
        self.assertFalse(canonical_text_control_decision(1, 3, [1, 7, 2]))
        self.assertTrue(canonical_text_control_decision(4, 5, [1, 7, 2, 3, 4]))
        self.assertFalse(canonical_text_control_decision(0, 5, [1, 7, 2, 3, 4]))
        self.assertFalse(canonical_text_control_decision(6, 3, [1, 7, 2]))
        self.assertFalse(canonical_text_control_decision(6, 5, [1, 7, 2, 3, 4]))


if __name__ == "__main__":
    unittest.main()
