"""Synthetic fixtures only: no study seeds, simulation, training or inference."""

import copy
import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import useful_veto_analysis as analysis


PANEL = ("vla_42", "vla_123", "vla_2026", "vla_3407", "vla_7777")
MODELS = PANEL + ("image_only_42", "canonical_text_only", "always_continue", "deterministic_drawer")


def fixture(n=4):
    design = analysis.Design(tuple(range(1, n + 1)), MODELS)
    rows = []
    for seed in design.source_seeds:
        for boundary in design.boundaries:
            for condition in design.conditions:
                valid = condition == analysis.CONDITIONS[0]
                decisions = {model: {"status": "observed", "accepted": valid} for model in MODELS}
                decisions["always_continue"]["accepted"] = True
                decisions["canonical_text_only"]["accepted"] = True
                if boundary == 5:
                    decisions["deterministic_drawer"] = {"status": "not_applicable", "reason": "not deployed"}
                rows.append({"source_seed": seed, "boundary": boundary, "condition": condition,
                    "ground_truth": "valid" if valid else "invalid_target_loss",
                    "observability": "not_applicable" if valid else "clearly_visible_invalidity",
                    "decisions": decisions})
    return design, rows


class AccountingTests(unittest.TestCase):
    def test_assigned_pairs_counts_and_primary_exact(self):
        design, rows = fixture()
        result = analysis.score_dataset(rows, design, PANEL)
        acc = result["accounting"]
        self.assertEqual(acc["assigned_states"], 16)
        self.assertEqual(acc["assigned_source_clusters"], 4)
        self.assertEqual(acc["pair_status_counts"], {"valid_sham_isolated_loss_pair": 8})
        self.assertEqual(result["fixed_model_panel"]["finite_panel_mean"], 1)
        self.assertEqual(result["primary_paired_difference_vs_control"], .5)
        self.assertEqual(result["per_model"]["always_continue"]["boundary_macro_balanced_monitoring_accuracy"], .5)

    def test_duplicate_and_out_of_design_records_raise(self):
        design, rows = fixture()
        for mutation in (rows + [rows[0]], [dict(rows[0], source_seed=999)], [dict(rows[0], source_seed=True)],
                         [dict(rows[0], boundary=7)], [dict(rows[0], condition="invented")]):
            with self.subTest(mutation=mutation[-1].get("source_seed")), self.assertRaises(ValueError):
                analysis.validate_records(mutation, design)

    def test_unknown_truth_and_comparator_fail(self):
        design, rows = fixture()
        with self.assertRaises(ValueError):
            analysis.validate_records([dict(rows[0], ground_truth="disturbance_assigned")], design)
        rows[0]["decisions"]["undeclared"] = {"status": "observed", "accepted": True}
        with self.assertRaises(ValueError):
            analysis.validate_records(rows, design)

    def test_missing_unreached_indeterminate_integrity_remain_distinct(self):
        design, rows = fixture()
        rows.pop()
        for row, status in zip(rows[:3], ("indeterminate", "boundary_unreached", "harness_integrity_failure")):
            row.update(ground_truth=status, reason="synthetic reason", decisions={}, observability="indeterminate")
        result = analysis.score_dataset(rows, design, PANEL)
        for status in analysis.NON_EVALUABLE:
            self.assertEqual(result["accounting"]["truth_counts"][status], 1)
        self.assertEqual(result["accounting"]["missing_record_count"], 1)
        self.assertIsNone(result["primary_paired_difference_vs_control"])
        self.assertEqual(analysis.bootstrap_intervals(rows, design, PANEL, replicates=10)["status"], "blocked_missing_state_records")

    def test_assignment_is_not_truth_and_generation_yield_is_scored(self):
        design, rows = fixture()
        rows[1]["ground_truth"] = "valid"
        result = analysis.accounting(rows, design)
        self.assertEqual(result["generation_by_assignment"]["3:physical_disturbance"]["isolated_target_loss_count"], 3)
        self.assertEqual(result["pair_status_counts"]["both_evaluable_other_truth_pair"], 1)

    def test_non_evaluable_reason_and_observed_decision_guard(self):
        design, rows = fixture()
        rows[0]["ground_truth"] = "indeterminate"
        with self.assertRaisesRegex(ValueError, "reason"):
            analysis.validate_records(rows, design)
        rows[0]["reason"] = "missing trace"
        with self.assertRaisesRegex(ValueError, "non-evaluable"):
            analysis.validate_records(rows, design)

    def test_explicit_decision_types_and_control_are_checked(self):
        for decision in ({"status": "observed", "accepted": 1}, {"status": "missing"},
                         {"status": "missing", "reason": "absent", "accepted": False},
                         {"status": "not_applicable", "reason": "shortcut"}):
            design, rows = fixture()
            rows[0]["decisions"][PANEL[0]] = decision
            with self.subTest(decision=decision), self.assertRaises(ValueError):
                analysis.validate_records(rows, design)
        design, rows = fixture()
        rows[0]["decisions"]["always_continue"]["accepted"] = False
        with self.assertRaises(ValueError):
            analysis.validate_records(rows, design)

    def test_history_only_cannot_be_recorded_as_visible_loss(self):
        design, rows = fixture()
        rows[1]["ground_truth"] = "history_only_invalid"
        with self.assertRaisesRegex(ValueError, "history-only"):
            analysis.validate_records(rows, design)
        rows[1]["observability"] = "history_dependent_not_recoverable_from_one_image"
        analysis.validate_records(rows, design)


class MetricTests(unittest.TestCase):
    def test_confusion_orientation_and_class_denominators(self):
        design, rows = fixture()
        rows[0]["decisions"][PANEL[0]]["accepted"] = False
        rows[1]["decisions"][PANEL[0]]["accepted"] = True
        metrics = analysis.score_dataset(rows, design, PANEL)["per_model"][PANEL[0]]["per_boundary"]["3"]
        self.assertEqual(metrics["confusion"], {"true_accept_valid": 3, "false_veto_valid": 1,
            "correct_rejection_invalid": 3, "inappropriate_continuation_invalid": 1,
            "missing_valid_decision": 0, "missing_invalid_decision": 0})
        self.assertEqual(metrics["sensitivity"], .75)
        self.assertEqual(metrics["specificity"], .75)
        self.assertEqual(metrics["false_veto_rate"], .25)
        self.assertEqual(metrics["inappropriate_continuation_rate"], .25)
        self.assertEqual(metrics["balanced_monitoring_accuracy"], .75)
        self.assertEqual(metrics["source_cluster_support"]["invalid_truth"], 4)

    def test_missing_decisions_are_not_rejections_or_ignored_in_primary(self):
        design, rows = fixture()
        rows[1]["decisions"][PANEL[0]] = {"status": "missing", "reason": "synthetic unavailable decision"}
        result = analysis.score_dataset(rows, design, PANEL)
        metrics = result["per_model"][PANEL[0]]["per_boundary"]["3"]
        self.assertEqual(metrics["confusion"]["missing_invalid_decision"], 1)
        self.assertEqual(metrics["confusion"]["correct_rejection_invalid"], 3)
        self.assertIsNone(metrics["invalid_state_rejection_rate"])
        self.assertEqual(metrics["available_case_rates"]["invalid_state_rejection"], 1)
        self.assertEqual(metrics["missing_decision_identification_bounds"]["invalid_rejection"], [.75, 1])
        self.assertIsNone(result["fixed_model_panel"]["finite_panel_mean"])
        self.assertIsNone(result["primary_paired_difference_vs_control"])

    def test_missing_class_blocks_boundary_and_macro_without_renormalization(self):
        design, rows = fixture()
        for row in rows:
            if row["boundary"] == 5:
                row["ground_truth"] = "valid"
        result = analysis.score_dataset(rows, design, PANEL)
        self.assertEqual(result["per_model"][PANEL[0]]["per_boundary"]["3"]["balanced_monitoring_accuracy"], 1)
        self.assertIsNone(result["per_model"][PANEL[0]]["per_boundary"]["5"]["balanced_monitoring_accuracy"])
        self.assertIsNone(result["primary_paired_difference_vs_control"])

    def test_boundary_macro_is_not_state_pooled(self):
        design, rows = fixture()
        for row in rows:
            if row["boundary"] == 5:
                row["decisions"][PANEL[0]]["accepted"] = True
                if row["source_seed"] != 1:
                    row.update(ground_truth="boundary_unreached", reason="synthetic prefix", decisions={}, observability="indeterminate")
        result = analysis.score_dataset(rows, design, PANEL)
        self.assertEqual(result["per_model"][PANEL[0]]["boundary_macro_balanced_monitoring_accuracy"], .75)

    def test_fixed_model_panel_sd_not_binomial_replicates(self):
        result = analysis.finite_panel_summary({"a": .5, "b": .75, "c": 1.0})
        self.assertEqual(result["finite_panel_mean"], .75)
        self.assertEqual(result["fitted_model_sample_sd"], .25)
        self.assertEqual(result["fitted_model_range"], [.5, 1])
        self.assertIsNone(analysis.finite_panel_summary({"a": .5, "b": None})["finite_panel_mean"])
        for value in (math.nan, math.inf, -.1, 1.1, True):
            with self.assertRaises(ValueError):
                analysis.finite_panel_summary({"bad": value})

    def test_pairing_counts_shared_physical_states(self):
        design, rows = fixture()
        table = analysis.paired_state_table(rows, PANEL[0], "always_continue", 3)
        self.assertEqual(table["valid"]["both_accept"], 4)
        self.assertEqual(table["invalid"]["control_only_accept"], 4)
        self.assertEqual(table["invalid"]["missing_decision"], 0)

    def test_strata_preserved_and_no_privileged_boundary5_comparator(self):
        design, rows = fixture()
        rows[1].update(ground_truth="history_only_invalid", observability="history_dependent_not_recoverable_from_one_image")
        rows[5]["ground_truth"] = "invalid_mixed"
        result = analysis.score_dataset(rows, design, PANEL)
        strata = result["per_model"][PANEL[0]]["strata"]
        self.assertIn("history_only_invalid", strata["ground_truth"])
        self.assertIn("invalid_mixed", strata["ground_truth"])
        self.assertIn("history_dependent_not_recoverable_from_one_image", strata["observability"])
        deterministic = result["per_model"]["deterministic_drawer"]
        self.assertFalse(deterministic["per_boundary"]["5"]["applicable"])
        self.assertIsNone(deterministic["boundary_macro_balanced_monitoring_accuracy"])

    def test_eventual_task_outcome_is_not_boundary_truth(self):
        design, rows = fixture()
        original = analysis.score_dataset(rows, design, PANEL)
        for row in rows:
            row["downstream_task_success"] = row["ground_truth"] != "valid"
            row["completed_ids"] = []
        self.assertEqual(analysis.score_dataset(rows, design, PANEL), original)


class UncertaintyTests(unittest.TestCase):
    def test_cluster_resampling_preserves_every_boundary_branch_and_model_panel(self):
        design, rows = fixture()
        original = copy.deepcopy(rows)
        for draws, sampled in analysis.cluster_resamples(rows, design, 20):
            self.assertEqual(len(draws), 4)
            for seed, multiplicity in Counter(draws).items():
                cluster = [row for row in sampled if row["source_seed"] == seed]
                self.assertEqual(len(cluster), multiplicity * 4)
                self.assertEqual(Counter((row["boundary"], row["condition"]) for row in cluster),
                                 Counter({(b, c): multiplicity for b in design.boundaries for c in design.conditions}))
                self.assertTrue(all(set(row["decisions"]) == set(MODELS) for row in cluster))
        self.assertEqual(rows, original)

    def test_unreached_cluster_is_not_removed_from_resampling_population(self):
        design, rows = fixture(2)
        for row in rows:
            if row["source_seed"] == 2:
                row.update(ground_truth="boundary_unreached", reason="synthetic unreachable", decisions={}, observability="indeterminate")
        samples = list(analysis.cluster_resamples(rows, design, 50))
        self.assertTrue(any(draws == (2, 2) for draws, _ in samples))
        result = analysis.bootstrap_intervals(rows, design, PANEL, replicates=50)
        interval = result["intervals"]["fixed_panel/macro"]
        self.assertGreater(interval["undefined_replicates"], 0)
        self.assertIsNone(interval["interval"])
        self.assertEqual(interval["status"], "withheld_undefined_replicates")

    def test_bootstrap_is_reproducible_joint_and_preserves_paired_difference(self):
        design, rows = fixture()
        a = analysis.bootstrap_intervals(rows, design, PANEL, replicates=25)
        b = analysis.bootstrap_intervals(rows, design, PANEL, replicates=25)
        self.assertEqual(a, b)
        self.assertFalse(a["resample_fitted_models"])
        interval = a["intervals"]["fixed_panel/paired_difference_vs_control"]
        self.assertEqual(interval["empirical_percentiles"], [.5, .5])
        self.assertIsNone(interval["interval"])
        self.assertEqual(interval["status"], "withheld_zero_empirical_variation")

    def test_identical_fixed_models_do_not_artificially_narrow_interval(self):
        design, rows = fixture()
        for row in rows:
            if row["source_seed"] == 1:
                for model in PANEL:
                    row["decisions"][model]["accepted"] = True
        result = analysis.bootstrap_intervals(rows, design, PANEL, replicates=100)
        first = result["intervals"][f"{PANEL[0]}/macro"]
        panel = result["intervals"]["fixed_panel/macro"]
        self.assertEqual(first, panel)
        self.assertEqual(panel["status"], "defined")

    def test_percentile_known_answers_and_explicit_undefined_policy(self):
        self.assertEqual(analysis.percentile([1, 2, 3, 4], .25), 1.75)
        self.assertEqual(analysis.percentile([4], .5), 4)
        self.assertEqual(analysis.percentile_interval([0, 1])["interval"], [.025000000000000022, .975])
        interval = analysis.percentile_interval([0, None, 1])
        self.assertEqual(interval["undefined_replicates"], 1)
        self.assertEqual(interval["defined_replicates"], 2)
        self.assertIsNone(interval["interval"])
        constant = analysis.percentile_interval([1, 1, 1])
        self.assertEqual(constant["empirical_percentiles"], [1, 1])
        self.assertIsNone(constant["interval"])
        with self.assertRaises(ValueError):
            analysis.percentile_interval([math.nan])

    def test_one_source_is_not_enough_for_cluster_uncertainty(self):
        design, rows = fixture(1)
        result = analysis.bootstrap_intervals(rows, design, PANEL, replicates=10)
        self.assertEqual(result["status"], "blocked_fewer_than_two_source_clusters")

    def test_zero_event_wilson_bound_and_middle_symmetry(self):
        self.assertAlmostEqual(analysis.wilson_interval(0, 50)[1], .07134759913335872)
        self.assertEqual(analysis.wilson_interval(0, 50)[0], 0)
        self.assertEqual(analysis.wilson_interval(50, 50)[1], 1)
        interval = analysis.wilson_interval(25, 50)
        self.assertAlmostEqual(sum(interval), 1)
        self.assertIsNone(analysis.wilson_interval(0, 0))

    def test_design_enumeration_uses_no_favorable_effect_and_shows_yield_cost(self):
        report = analysis.precision_design()
        self.assertEqual(report["assigned_source_clusters"], 50)
        self.assertEqual(report["maximum_physical_state_records"], 200)
        rows = report["yield_scenarios"]
        self.assertEqual([row["qualifying_source_clusters_per_boundary_and_intended_class"] for row in rows], [50, 40, 30, 25, 20, 10])
        widths = [row["maximum_wilson95_width_over_all_binomial_counts"] for row in rows]
        self.assertEqual(widths, sorted(widths))
        self.assertAlmostEqual(widths[0], .2671097136634284)
        self.assertGreater(rows[-1]["wilson95_upper_bound_if_zero_events_observed"], .27)
        json.dumps(report, allow_nan=False)

    def test_result_serialization_has_no_nan_or_infinity(self):
        design, rows = fixture()
        json.dumps(analysis.score_dataset(rows, design, PANEL), allow_nan=False)
        json.dumps(analysis.bootstrap_intervals(rows, design, PANEL, replicates=10), allow_nan=False)


if __name__ == "__main__":
    unittest.main()
