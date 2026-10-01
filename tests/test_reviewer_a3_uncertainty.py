"""Synthetic checks only: no research outcomes, simulator or model execution."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import analyze_reviewer_a3_uncertainty as a3


def metric(matrix):
    matrix = np.asarray(matrix, dtype=np.int64)
    return {a3.MATRIX: matrix.tolist(), "examples": int(matrix.sum()),
            "accuracy": float(np.trace(matrix) / matrix.sum()),
            "record_count": int(matrix.sum()),
            "all_examples_correct": bool(np.trace(matrix) == matrix.sum())}


class CountTests(unittest.TestCase):
    def test_exact_confusion_counts(self):
        m = np.eye(7, dtype=np.int64)
        m[0, 1] = 3
        self.assertTrue(np.array_equal(a3.checked_matrix(metric(m)), m))

    def test_confusion_rejects_bad_point_or_denominator(self):
        for key, value in [("accuracy", .9), ("examples", 8),
                           ("record_count", 8), ("all_examples_correct", False)]:
            m = metric(np.eye(7, dtype=np.int64))
            m[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                a3.checked_matrix(m)

    def test_confusion_rejects_float_bool_negative_and_shape(self):
        for value in [1.0, True, -1]:
            m = metric(np.eye(7, dtype=np.int64))
            m[a3.MATRIX][0][0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                a3.checked_matrix(m)
        with self.assertRaises(ValueError):
            a3.checked_matrix({a3.MATRIX: [[1]]})

    def test_prediction_confusion_and_invalid_classes(self):
        result = a3.prediction_matrix([0, 0, 2], [0, 1, 2])
        self.assertEqual(result.sum(), 3)
        self.assertEqual(np.trace(result), 2)
        for preds in [[0], [0, 1, 7], [0, 1, True]]:
            with self.subTest(predictions=preds), self.assertRaises(ValueError):
                a3.prediction_matrix([0, 0, 2], preds)

    def test_duplicate_model_seed_rejected(self):
        with self.assertRaises(ValueError):
            a3.indexed_models([{"training_seed": 42}] * 5)


class ClusterTests(unittest.TestCase):
    def test_record_weighted_original_point_not_cluster_mean(self):
        # Two intact clusters, of sizes 1 and 9; identical five fitted models.
        correct = np.array([[[1, 0]] * 5])
        result = a3.cluster_bootstrap(correct, np.array([1, 9]), replicates=100)
        row = result["conditions"][0]
        self.assertAlmostEqual(row["point_estimate"], .1)
        self.assertEqual(row["trajectory_mean_accuracies"], [1, 0])
        self.assertEqual(row["trajectory_five_model_mean_distribution"]["median"], .5)
        self.assertEqual(row["trajectories_with_error_in_any_model"], 1)

    def test_shared_draws_paired_identity_exact_zero_drop(self):
        condition = [[1, 2, 4], [0, 3, 2]]
        result = a3.cluster_bootstrap(np.array([condition, condition]), np.array([1, 3, 4]), replicates=123)
        self.assertEqual(result["conditions"][0]["confidence_interval"], result["conditions"][1]["confidence_interval"])
        self.assertEqual(result["conditions"][1]["paired_clean_minus_condition"],
                         {"point_estimate": 0.0, "confidence_interval": [0.0, 0.0]})

    def test_rng_and_fixed_model_panel_reproducible(self):
        counts = np.array([[[1, 0, 2], [0, 1, 1]]])
        first = a3.cluster_bootstrap(counts, np.array([2, 2, 2]), replicates=100, seed=17)
        second = a3.cluster_bootstrap(counts, np.array([2, 2, 2]), replicates=100, seed=17)
        third = a3.cluster_bootstrap(counts, np.array([2, 2, 2]), replicates=100, seed=18)
        self.assertEqual(first, second)
        self.assertNotEqual(first["draw_multiplicity_sha256"], third["draw_multiplicity_sha256"])
        self.assertEqual(len(first["conditions"][0]["per_model_confidence_intervals"]), 2)

    def test_duplicate_records_do_not_increase_independent_units(self):
        counts = np.array([[[1, 0, 2], [0, 1, 1]]])
        first = a3.cluster_bootstrap(counts, np.array([2, 2, 2]), replicates=100)
        second = a3.cluster_bootstrap(counts * 9, np.array([18, 18, 18]), replicates=100)
        self.assertEqual(first["conditions"][0]["confidence_interval"], second["conditions"][0]["confidence_interval"])
        self.assertEqual(first["draw_multiplicity_sha256"], second["draw_multiplicity_sha256"])

    def test_invalid_counts_rejected(self):
        for counts, totals in [(np.array([[[3]]]), np.array([2])),
                                (np.array([[[1.0]]]), np.array([2])),
                                (np.array([[[0]]]), np.array([0])),
                                (np.array([[[1, 2]]]), np.array([2]))]:
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                a3.cluster_bootstrap(counts, totals)


class PairAndProvenanceTests(unittest.TestCase):
    def test_matched_identity_and_literal_bool_required(self):
        self.assertEqual(a3.outcome_map([{"seed": 1, "success": True}], [1], "success"), {1: True})
        for rows, seeds in [([{"seed": 1, "success": 1}], [1]),
                            ([{"seed": 2, "success": True}], [1]),
                            ([{"seed": 1, "success": True}] * 2, [1, 2]),
                            ([{"seed": 1, "success": True, "direct_object_write": True}], [1])]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                a3.outcome_map(rows, seeds, "success")

    def test_paired_orientation_and_transition_identities(self):
        result = a3.paired_record({1: True, 2: False, 3: False}, {1: True, 2: True, 3: False},
                                  identifier="toy", reference_name="r", candidate_name="c",
                                  endpoint="success", scope="synthetic")
        self.assertEqual(result["transition_seed_ids"], {"both_success": [1], "reference_only": [],
                                                      "candidate_only": [2], "neither_success": [3]})
        self.assertAlmostEqual(result["estimate"], 1 / 3)
        self.assertEqual(result["effect_direction"], "candidate_minus_reference")
        with self.assertRaises(ValueError):
            a3.paired_record({1: True}, {2: True}, identifier="toy", reference_name="r",
                             candidate_name="c", endpoint="success", scope="synthetic")

    def test_zero_discordance_non_degenerate(self):
        result = a3.paired_record({s: True for s in range(50)}, {s: True for s in range(50)},
                                  identifier="toy", reference_name="r", candidate_name="c",
                                  endpoint="success", scope="synthetic")
        self.assertTrue(result["zero_discordance"])
        self.assertLess(result["confidence_interval"][0], 0)
        self.assertGreater(result["confidence_interval"][1], 0)

    def test_existing_output_refused_before_scientific_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "artifacts/research").mkdir(parents=True)
            target = root / a3.OUTPUT
            target.write_text("preserve")
            with patch.object(a3, "ROOT", root), patch.object(a3, "offline_inputs") as loader:
                with self.assertRaises(FileExistsError):
                    a3.main([])
                loader.assert_not_called()
            self.assertEqual(target.read_text(), "preserve")

    def test_frozen_binding_and_recheck(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "input.json").write_text('{"x":1}')
            reader = a3.FrozenInputs(root=root)
            process = type("Process", (), {"stdout": b'{"x":1}'})()
            with patch.object(a3.subprocess, "run", return_value=process):
                self.assertEqual(reader.json("input.json", ["x"]), {"x": 1})
                reader.recheck()
                (root / "input.json").write_text('{"x":2}')
                with self.assertRaises(ValueError):
                    reader.recheck()
                with self.assertRaises(ValueError):
                    reader.read("input.json", ["x"])


if __name__ == "__main__":
    unittest.main()
