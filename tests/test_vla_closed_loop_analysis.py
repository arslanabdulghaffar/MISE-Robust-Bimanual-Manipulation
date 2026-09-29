"""Pre-outcome statistics and accounting tests; no simulator or inference."""

import copy
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_vla_closed_loop_50 as analysis


def episode(seed=9001, variant="vla_42", success=True):
    model_seed = int(variant[4:]) if variant.startswith("vla_") else None
    decisions = []
    if variant != "ungated":
        decisions = [{"decision_index": phase - 1, "expected_phase": phase, "predicted_phase": phase,
                      "latest_completed_phase": None if phase == 1 else phase - 1,
                      "accepted": True, "acceptance_reason": "eligible_phase",
                      "rejection_reason": None, "active_step": {"id": phase}, "command": "Set the table.",
                      "confidence": .9 if model_seed is not None else None,
                      "inference_latency_ms": 2.0 if model_seed is not None else None}
                     for phase in range(1, 7 if success else 5)]
    return {"seed": seed, "variant": variant, "model_seed": model_seed, "command": "Set the table.",
            "success": success, "controller_done": success, "independent_full_task_success": success,
            "controller_failure": None if success else "synthetic physical failure",
            "failure": None if success else "synthetic physical failure",
            "physical_failure_reason": None if success else "synthetic physical failure",
            "gate_failure_reason": None, "failure_category": "success" if success else "physical_controller_failure",
            "runner_exception": None, "failure_step": None if success else {"id": 4},
            "completed_steps": [1, 2, 3, 4, 5, 6, 7] if success else [1, 2, 3],
            "direct_object_write": False, "object_write_audit": {"checks": 2, "violations": []},
            "control_steps": 1, "recovery_attempts": 0, "simulation_seconds": 1.0, "wall_seconds": 2.0,
            "decisions": decisions, "decision_count": len(decisions), "vla_decision_count": len(decisions) if model_seed is not None else 0,
            "gate_rejection": None, "action_sha256": "action", "physics_qpos_sha256": "physics",
            "initial_qpos_sha256": "initial", "randomization": {"example": 1}, "visualization_frames": []}


def reject(row, predicted=0, expected=1, latest=None):
    failure = (f"VLA progress gate predicted phase {predicted}; eligible phase is {expected}, "
               f"latest completed visual phase is {latest}.")
    row.update(success=False, controller_done=False, independent_full_task_success=False,
               controller_failure=failure, failure=failure, physical_failure_reason=None,
               gate_failure_reason=failure, failure_category="vla_gate_failure")
    row["decisions"] = row["decisions"][:expected]
    row["decision_count"] = row["vla_decision_count"] = len(row["decisions"])
    row["completed_steps"] = list(range(1, expected)) + ([7] if expected > 1 else [])
    row["failure_step"] = {"id": expected}
    decision = row["decisions"][-1]
    decision.update(expected_phase=expected, predicted_phase=predicted, latest_completed_phase=latest,
                    accepted=False, acceptance_reason=None, rejection_reason="class_zero_wait" if predicted == 0 else "illegal_phase",
                    active_step={"id": expected})
    row["gate_rejection"] = copy.deepcopy(decision)
    return row


class StatisticalTests(unittest.TestCase):
    def test_wilson_extremes_and_symmetry(self):
        zero, all_success = analysis.wilson95(0, 50), analysis.wilson95(50, 50)
        self.assertEqual(zero[0], 0)
        self.assertAlmostEqual(zero[1], .07134759913335872)
        self.assertEqual(all_success[1], 1)
        self.assertAlmostEqual(all_success[0], 1-zero[1])
        middle = analysis.wilson95(25, 50)
        self.assertAlmostEqual(middle[0] + middle[1], 1)

    def test_exact_mcnemar_known_discordance_tables(self):
        for first, second, expected in ((0, 0, 1), (0, 5, .0625), (1, 9, .021484375), (10, 10, 1)):
            self.assertEqual(analysis.exact_mcnemar_p(first, second), expected)
            self.assertEqual(analysis.exact_mcnemar_p(second, first), expected)

    def test_holm_ten_tests_step_down_and_ties(self):
        values = [.001, .003, .01, .04, .04, .2, .4, .6, .8, 1]
        expected = [.01, .027, .08, .28, .28, 1, 1, 1, 1, 1]
        adjusted = analysis.holm_adjust({str(index): value for index, value in enumerate(values)})
        for index, value in enumerate(expected):
            self.assertAlmostEqual(adjusted[str(index)], value)

    def test_quantiles_match_numpy_linear_interpolation(self):
        for values in ([2], [5, 10, 40, 60], [10, 0, 7, 2, 7, 90, 100]):
            for q in (0, 50, 95, 100):
                self.assertAlmostEqual(analysis.percentile(values, q), np.percentile(values, q, method="linear"))
        self.assertIsNone(analysis.percentile([], 95))
        self.assertEqual(analysis.describe([1, 2, 3], "model_seed")["sample_standard_deviation"], 1)

    def test_matched_transitions_and_effect_sign(self):
        seeds = list(range(5))
        control = {seed: {"success": seed < 4} for seed in seeds}
        learned = {seed: {"success": seed == 0} for seed in seeds}
        result = analysis.paired_table(control, learned, seeds)
        self.assertEqual(result["transition_counts"], {"both_succeed": 1, "control_only_succeeds": 3, "VLA_only_succeeds": 0, "both_fail": 1})
        self.assertEqual(result["effect_percentage_points_VLA_minus_control"], -60)
        self.assertEqual(result["exact_two_sided_mcnemar_p"], .25)
        self.assertEqual(sum(result["transition_counts"].values()), 5)


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.protocol = {"variants": {variant: {"model_seed": int(variant[4:]) if variant.startswith("vla_") else None} for variant in analysis.VARIANTS},
                         "population": {"command": "Set the table."}}

    def test_episode_validators_accept_legal_variants_and_fail_closed_rejection(self):
        for variant in analysis.VARIANTS:
            analysis.validate_episode(episode(variant=variant), variant, 9001, self.protocol)
        analysis.validate_episode(reject(episode()), "vla_42", 9001, self.protocol)
        analysis.validate_episode(reject(episode(), predicted=2, expected=6, latest=5), "vla_42", 9001, self.protocol)
        progress = episode()
        progress["decisions"][2].update(predicted_phase=2, acceptance_reason="completed_phase_progress")
        analysis.validate_episode(progress, "vla_42", 9001, self.protocol)

    def test_validator_rejects_omitted_reordered_and_incomplete_decision_logs(self):
        omitted_middle = episode()
        omitted_middle["decisions"].pop(2)
        reordered = episode()
        reordered["decisions"][1], reordered["decisions"][2] = reordered["decisions"][2], reordered["decisions"][1]
        missing_terminal = episode()
        missing_terminal["decisions"].pop()
        controller_done_only = copy.deepcopy(missing_terminal)
        controller_done_only.update(success=False, independent_full_task_success=False,
                                    failure_category="physical_controller_failure", physical_failure_reason="independent evaluator failed")
        for row in (omitted_middle, reordered, missing_terminal, controller_done_only):
            for index, decision in enumerate(row["decisions"]):
                decision["decision_index"] = index
            row["decision_count"] = row["vla_decision_count"] = len(row["decisions"])
            with self.subTest(expected_phases=[decision["expected_phase"] for decision in row["decisions"]], success=row["success"]):
                with self.assertRaises(ValueError):
                    analysis.validate_episode(row, "vla_42", 9001, self.protocol)

    def test_validator_rejects_incorrect_latest_completed_phase(self):
        for phase, latest in ((1, 1), (3, 1), (6, None)):
            row = episode()
            row["decisions"][phase - 1]["latest_completed_phase"] = latest
            with self.subTest(phase=phase, latest=latest), self.assertRaises(ValueError):
                analysis.validate_episode(row, "vla_42", 9001, self.protocol)

    def test_validator_rejects_success_or_controller_completion_after_gate_rejection(self):
        for success in (False, True):
            row = reject(episode(), predicted=0, expected=6, latest=5)
            row.update(success=success, controller_done=True, independent_full_task_success=success,
                       controller_failure=None if success else row["controller_failure"])
            with self.subTest(success=success), self.assertRaisesRegex(ValueError, "rejected authorization cannot complete"):
                analysis.validate_episode(row, "vla_42", 9001, self.protocol)

    def test_validator_requires_controller_failure_to_match_rejected_phase(self):
        for failure in (None, "unrelated physical failure", "VLA progress gate predicted phase 6; eligible phase is 1, latest completed visual phase is None."):
            row = reject(episode())
            row["controller_failure"] = failure
            with self.subTest(failure=failure), self.assertRaisesRegex(ValueError, "controller failure does not record"):
                analysis.validate_episode(row, "vla_42", 9001, self.protocol)

    def test_validator_rejects_wait_authorization_count_corruption_and_retries(self):
        wrong = reject(episode())
        wrong["decisions"][0]["accepted"] = True
        with self.assertRaises(ValueError):
            analysis.validate_episode(wrong, "vla_42", 9001, self.protocol)
        wrong = episode()
        wrong["vla_decision_count"] = 0
        with self.assertRaises(ValueError):
            analysis.validate_episode(wrong, "vla_42", 9001, self.protocol)
        wrong = reject(episode())
        second = copy.deepcopy(wrong["decisions"][0])
        second["decision_index"] = 1
        wrong["decisions"].append(second)
        wrong["decision_count"] = wrong["vla_decision_count"] = 2
        with self.assertRaises(ValueError):
            analysis.validate_episode(wrong, "vla_42", 9001, self.protocol)

    def test_integrity_violation_fails_primary_endpoint(self):
        row = episode()
        row["direct_object_write"] = True
        row["object_write_audit"]["violations"] = [{"control_step": 1}]
        with self.assertRaises(ValueError):
            analysis.validate_episode(row, "vla_42", 9001, self.protocol)
        row.update(success=False, failure_category="mixed_other")
        analysis.validate_episode(row, "vla_42", 9001, self.protocol)

    def test_decision_rates_and_rejection_confusion_orientation(self):
        first, second = episode(seed=9001), reject(episode(seed=9002), predicted=0, expected=5, latest=4)
        summary = analysis.decision_summary({9001: first, 9002: second}, [9001, 9002])
        self.assertEqual(summary["fractions"], {"eligible_phase": 10/11, "completed_phase_progress": 0, "rejected": 1/11})
        self.assertEqual(summary["rejection_confusion_expected_rows_predicted_columns"][5][0], 1)
        self.assertEqual(summary["class_zero_rejections"], 1)
        self.assertEqual(summary["inference_latency_ms"]["n"], 11)

    def test_structural_mismatch_is_reported_without_exclusion(self):
        rows = {variant: {9001: episode(variant=variant)} for variant in analysis.VARIANTS}
        rows["oracle"][9001]["physics_qpos_sha256"] = "changed"
        rows["vla_42"][9001]["initial_qpos_sha256"] = "different_initial_scene"
        summary = analysis.structural_integrity(rows, [9001])
        self.assertFalse(summary["structural_control_exact_match"])
        self.assertIn("physics_qpos_sha256", summary["structural_control_mismatches"][0]["fields"])
        self.assertFalse(summary["all_seven_variants_same_initial_environment"])
        self.assertEqual(len(rows), 7)

    def test_matrix_distinguishes_training_seed_variation_and_physical_failure(self):
        rows = {variant: {seed: episode(seed, variant, success=seed != 9001) for seed in (9001, 9002)} for variant in analysis.VARIANTS}
        reject(rows["vla_42"][9002])
        matrix, patterns = analysis.outcome_matrix(rows, [9001, 9002])
        self.assertTrue(matrix[0]["physical_failure_all_seven_variants"])
        self.assertEqual(matrix[1]["VLA_models_succeeding"], 4)
        self.assertTrue(matrix[1]["outcome_differs_across_model_training_seeds"])
        self.assertEqual(patterns["baseline_succeeds_and_at_least_one_VLA_rejects"]["seeds"], [9002])

    def test_final_evaluation_failure_is_not_assigned_an_execution_phase(self):
        row = episode(success=False)
        row.update(controller_done=True, failure_step=None)
        self.assertEqual(analysis.failure_location(row), "final_independent_evaluation")


if __name__ == "__main__":
    unittest.main()
