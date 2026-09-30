"""Synthetic missingness/parity checks, not study execution or efficacy analysis."""

import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_useful_veto_recovery as recovery
import useful_veto_recovery_accounting as accounting
from test_useful_veto_study_analysis import fixture


def recovered_fixture(with_missing=True, n=4):
    study, annotations, predictions, manifest, sources = fixture(n=n)
    original, resumed, missing = [], [], []
    required = []
    for row in study["records"]:
        if with_missing and row["seed"] == 1 and (row["boundary"], row["assignment"]) != (3, accounting.ASSIGNMENTS[0]):
            required.append(accounting.slot_key(row))
            missing.append({"seed": row["seed"], "boundary": row["boundary"], "assignment": row["assignment"],
                "generation_status": accounting.TECHNICAL_MISSING, "reason": "synthetic external interruption, no replay",
                "interruption_artifact": {"path": "synthetic/interruption.json", "sha256": "1" * 64}})
            del predictions["records"][row["annotation_id"]]
            annotations["records"] = [item for item in annotations["records"] if item["annotation_id"] != row["annotation_id"]]
        else:
            (original if row["seed"] == 1 else resumed).append(row)
    population = accounting.reconcile_population(original, resumed, missing, expected_sources=sources,
        original_sources=(1,), resumed_sources=sources[1:], required_technical_keys=required)
    return population, annotations, predictions, manifest, sources


def analyze(data, replicates=20):
    return recovery.analyze_recovered(*data[:4], expected_sources=data[4], replicates=replicates)


class RecoveryAnalysisTests(unittest.TestCase):
    def test_technical_missing_blocks_primary_macro_and_intervals_without_bootstrap(self):
        data = recovered_fixture()
        with patch.object(recovery.frozen, "cluster_resamples", side_effect=AssertionError("Bootstrap must remain blocked")):
            result, uncertainty, publication = analyze(data)
        self.assertIsNone(result["multimodal_primary"]["primary_paired_difference_vs_control"])
        self.assertIsNone(result["multimodal_primary"]["fixed_model_panel"]["finite_panel_mean"])
        self.assertTrue(all(value is None for key, value in result["point_metrics"].items()
            if key.endswith("/macro") or key.startswith("contrast/")))
        self.assertEqual(uncertainty["status"], "blocked_missing_state_records")
        self.assertEqual(uncertainty["intervals"], {})
        self.assertEqual(result["multimodal_primary"]["accounting"]["assigned_source_clusters"], 4)
        self.assertEqual(result["multimodal_primary"]["accounting"]["missing_record_count"], 3)
        self.assertEqual(len(publication["state_model_heatmap"]), 16 * 13)

    def test_technical_missing_is_not_indeterminate_failed_or_rejection(self):
        result, uncertainty, publication = analyze(recovered_fixture())
        raw = result["assigned_slot_records"]
        technical = [row for row in raw if row["generation_status"] == accounting.TECHNICAL_MISSING]
        self.assertEqual(len(technical), 3)
        self.assertTrue(all("generation" not in row and "decisions" not in row for row in technical))
        self.assertNotIn("indeterminate", result["multimodal_primary"]["accounting"]["truth_counts"])
        cells = [row for row in publication["state_model_heatmap"] if row["decision_status"] == accounting.TECHNICAL_MISSING]
        self.assertEqual(len(cells), 3 * 13)
        self.assertTrue(all(row["ground_truth"] is None and row["accepted"] is None and row["observability"] is None for row in cells))

    def test_no_missingness_preserves_exact_frozen_points_and_bootstrap(self):
        data = recovered_fixture(with_missing=False)
        physical, technical, _ = recovery.physical_projection(data[0], expected_sources=data[4])
        expected = recovery.original.analyze(physical, *data[1:4], expected_sources=data[4], replicates=30)
        actual = analyze(data, replicates=30)
        self.assertEqual(actual[0]["point_metrics"], expected[0]["point_metrics"])
        self.assertEqual(actual[0]["multimodal_primary"], expected[0]["multimodal_primary"])
        self.assertEqual(actual[1]["intervals"], expected[1]["intervals"])
        self.assertEqual(actual[1]["rng_seed"], 271828)
        self.assertFalse(technical)

    def test_projection_input_is_not_mutated(self):
        data = recovered_fixture()
        before = copy.deepcopy(data)
        analyze(data)
        self.assertEqual(data, before)

    def test_unaccounted_slot_cannot_be_silently_technical(self):
        data = recovered_fixture()
        data[0]["records"].pop()
        with self.assertRaisesRegex(accounting.ReconciliationError, "Unaccounted"):
            analyze(data)

    def test_boundary_descriptives_and_downstream_denominators_remain_explicit(self):
        result, _, publication = analyze(recovered_fixture())
        self.assertEqual(result["downstream"]["assigned_slots"], 16)
        self.assertEqual(result["downstream"]["generated_states"], 13)
        self.assertEqual(result["downstream"]["observed_continuations"], 13)
        self.assertIn("available observed", result["recovery_accounting"]["descriptive_scope"])
        self.assertIsNotNone(result["point_metrics"]["vla_42/boundary_3/balanced_monitoring_accuracy"])
        self.assertEqual(len(publication["assigned_slot_statuses"]), 16)

    def test_exact_production_population_preserved_in_projection(self):
        data = recovered_fixture(n=50)
        remap = dict(zip(data[4], accounting.SOURCES))
        for row in data[0]["records"]:
            row["seed"] = remap[row["seed"]]
        data[0]["source_seeds"] = list(accounting.SOURCES)
        data[3]["source_seeds"] = list(accounting.SOURCES)
        result, uncertainty, publication = recovery.analyze_recovered(*data[:4])
        audit = result["recovery_accounting"]["assigned_population"]
        self.assertEqual(audit["assigned_source_clusters"], 50)
        self.assertEqual(audit["assigned_state_slots"], 200)
        self.assertEqual(audit["observed_physical_states"], 197)
        self.assertEqual(len(publication["state_model_heatmap"]), 2600)
        self.assertFalse(result["recovery_accounting"]["bootstrap_executed"])

    def test_frozen_primary_gate_defense_is_checked(self):
        data = recovered_fixture()
        original = recovery.original.analyze
        def corrupted(*args, **kwargs):
            result = original(*args, **kwargs)
            result[0]["point_metrics"]["contrast/multimodal_minus_always_continue/macro"] = .1
            return result
        with patch.object(recovery.original, "analyze", side_effect=corrupted):
            with self.assertRaisesRegex(accounting.ReconciliationError, "macro or contrast"):
                analyze(data)


if __name__ == "__main__":
    unittest.main()
