"""Synthetic Phase 5 accounting tests; no simulator, policy, or study data."""

import copy
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_vla_closed_loop_contrast as analysis
from analyze_vla_closed_loop_50 import holm_adjust, wilson95
from test_vla_closed_loop_analysis import episode as phase4_episode, reject as phase4_reject


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def protocol():
    return {"variants": {variant: {"model_seed": None if variant == "ungated" else 2026,
                                    "severity": "clean" if variant in ("ungated", "vla_clean") else variant.split("_")[1]}
                         for variant in analysis.VARIANTS},
            "population": {"command": "Set the table."},
            "model": {"checkpoint_sha256": digest("checkpoint2026")},
            "statistics": {"independent_unit": "environment_seed", "single_checkpoint_no_model_seed_aggregation": True}}


def episode(seed=9101, variant="vla_clean", success=True):
    row = phase4_episode(seed=seed, variant="ungated" if variant == "ungated" else "vla_2026", success=success)
    row["variant"] = variant
    row["severity"] = protocol()["variants"][variant]["severity"]
    trace_count = 6 if success else 4
    trace = [{"index": index, "control_step_index": index, "camera": "top", "simulation_seconds": index + .5,
              "rgb_sha256": digest(f"controller_scene_{seed}_{index}")} for index in range(trace_count)]
    row["control_steps"] = trace_count
    row["object_write_audit"]["checks"] = trace_count + 1
    for index, decision in enumerate(row["decisions"]):
        raw = digest(f"raw_gate_scene_{seed}_{index}")
        decision.update(control_step_index=index, simulation_seconds=float(index),
                        image_transform={"severity": row["severity"], "factor": analysis.FACTORS[row["severity"]],
                                         "raw_rgb_sha256": raw,
                                         "gate_rgb_sha256": raw if row["severity"] == "clean" else digest(f"gate_{row['severity']}_{seed}_{index}"),
                                         "raw_unchanged": True, "disjoint_arrays": True, "transform_wall_ms": .2},
                        raw_unchanged_after_inference=True,
                        controller_prefix={"count": index, "trace_sha256": analysis.json_digest(trace[:index])},
                        execution_prefix={"action_sha256": digest(f"actions_{index}"), "physics_qpos_sha256": digest(f"physics_{index}"), "control_steps": index})
    row["isolation"] = {"controller_render_trace": trace,
                         "controller_render_summary": {"count": len(trace), "trace_sha256": analysis.json_digest(trace)},
                         "all_gate_raw_inputs_unchanged": True, "all_gate_inputs_disjoint": True}
    return row


def reject(row, predicted=0, phase=1):
    phase4_reject(row, predicted=predicted, expected=phase, latest=None if phase == 1 else phase-1)
    trace = row["isolation"]["controller_render_trace"][:phase-1]
    row["isolation"]["controller_render_trace"] = trace
    row["isolation"]["controller_render_summary"] = {"count": len(trace), "trace_sha256": analysis.json_digest(trace)}
    row["control_steps"] = phase-1
    row["object_write_audit"]["checks"] = phase
    return row


class ContrastAnalysisTests(unittest.TestCase):
    def test_thirty_trial_endpoint_and_no_pooling_across_conditions(self):
        rows = {variant: {seed: episode(seed, variant, success=seed not in (9102, 9103)) for seed in analysis.SEEDS}
                for variant in analysis.VARIANTS}
        with patch.object(analysis, "load_and_validate", return_value=({}, protocol(), rows)), \
             patch.object(analysis, "validate_visualization", return_value={"synthetic": True}), \
             patch.object(analysis, "sha256", return_value=digest("synthetic")):
            result = analysis.analyze(analysis.ROOT / "synthetic_contrast.json")
        self.assertEqual(result["episodes_verified"], 120)
        self.assertEqual(result["independent_environment_seeds"], 30)
        self.assertTrue(result["single_checkpoint_no_model_seed_aggregation"])
        self.assertNotIn("model_seed_variation", result)
        for variant in analysis.VARIANTS:
            self.assertEqual(result["variants"][variant]["episodes"], 30)
            self.assertEqual(result["variants"][variant]["full_task_successes"], 28)
            self.assertEqual(result["variants"][variant]["full_task_wilson95"], wilson95(28, 30))
        self.assertEqual(len(result["paired_comparisons"]), 2)
        self.assertNotIn("Holm_adjusted_p_across_two_primary_comparisons", result["baseline_clean_diagnostic"]["paired_outcomes"])

    def test_exact_paired_thirty_seed_effect_and_holm_two(self):
        clean = {seed: {"success": True} for seed in analysis.SEEDS}
        corrupted = {seed: {"success": False} for seed in analysis.SEEDS}
        result = analysis.paired_contrast(clean, corrupted, analysis.SEEDS)
        self.assertEqual(result["transition_counts"], {"both_succeed": 0, "both_fail": 0, "clean_only_succeeds": 30, "corrupted_only_succeeds": 0})
        self.assertEqual(result["effect_percentage_points_corrupted_minus_clean"], -100)
        self.assertEqual(result["exact_two_sided_mcnemar_p"], 2**-29)
        self.assertEqual(holm_adjust({"moderate": .03125, "strong": .25}), {"moderate": .0625, "strong": .25})
        self.assertEqual(wilson95(0, 30)[0], 0)
        self.assertEqual(wilson95(30, 30)[1], 1)
        identical = analysis.paired_contrast(clean, clean, analysis.SEEDS)
        self.assertEqual(identical["exact_two_sided_mcnemar_p"], 1)

    def test_all_legal_variants_and_typed_gate_failures_validate(self):
        for variant in analysis.VARIANTS:
            analysis.validate_episode(episode(variant=variant), variant, 9101, protocol())
        for predicted in (0, 6):
            row = reject(episode(variant="vla_strong"), predicted=predicted)
            analysis.validate_episode(row, "vla_strong", 9101, protocol())
        rows = {9101: reject(episode(9101, "vla_strong")), 9102: reject(episode(9102, "vla_strong"), predicted=6)}
        summary = analysis.variant_summary(rows, [9101, 9102])
        self.assertEqual(summary["decisions"]["class_zero_rejections"], 1)
        self.assertEqual(summary["decisions"]["illegal_phase_rejections"], 1)
        self.assertEqual(summary["failure_taxonomy"]["vla_gate_failure"]["count"], 2)
        self.assertEqual(summary["failure_taxonomy"]["physical_controller_failure"]["count"], 0)

    def test_omitted_log_and_rejection_completion_contradiction_are_rejected(self):
        row = episode()
        row["decisions"].pop()
        row["decision_count"] = row["vla_decision_count"] = 5
        with self.assertRaisesRegex(ValueError, "lacks all six"):
            analysis.validate_episode(row, "vla_clean", 9101, protocol())
        row = reject(episode(), phase=6)
        row.update(controller_done=True, independent_full_task_success=True, success=True, controller_failure=None)
        with self.assertRaisesRegex(ValueError, "rejected authorization cannot complete"):
            analysis.validate_episode(row, "vla_clean", 9101, protocol())

    def test_unfrozen_contrast_level_rejected(self):
        row = episode(variant="vla_moderate")
        row["decisions"][0]["image_transform"]["factor"] = .6
        with self.assertRaisesRegex(ValueError, "unfrozen gate contrast"):
            analysis.validate_episode(row, "vla_moderate", 9101, protocol())

    def test_shortened_rejected_trace_preserves_common_camera_prefix(self):
        rows = {variant: {9101: episode(variant=variant)} for variant in analysis.VARIANTS}
        reject(rows["vla_strong"][9101], phase=3)
        result = analysis.isolation_analysis(rows, [9101])
        self.assertTrue(result["all_common_controller_render_prefixes_identical"])
        self.assertTrue(result["all_common_controller_render_prefixes_match_clean_VLA"])
        self.assertTrue(result["all_common_clean_contrast_gate_boundaries_identical_before_transform"])
        self.assertTrue(result["all_logged_gate_input_isolation_checks_clear"])
        strong = next(row for row in result["controller_trace_comparisons_to_ungated"] if row["variant"] == "vla_strong")
        self.assertTrue(strong["shortened_trace_with_gate_rejection"])
        self.assertEqual(strong["common_render_count"], 2)

    def test_bad_trace_prefix_evidence_reported_without_exclusion(self):
        rows = {variant: {9101: episode(variant=variant)} for variant in analysis.VARIANTS}
        rows["vla_moderate"][9101]["decisions"][1]["controller_prefix"]["trace_sha256"] = digest("incorrect_prefix")
        result = analysis.isolation_analysis(rows, [9101])
        self.assertFalse(result["all_logged_gate_input_isolation_checks_clear"])
        self.assertIn("decision_1_controller_prefix_digest_mismatch", result["isolation_evidence_mismatches"][0]["problems"])
        self.assertFalse(result["all_common_clean_contrast_gate_boundaries_identical_before_transform"])
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(result["controller_trace_comparisons_to_ungated"]), 3)

    def test_altered_controller_pixels_and_initial_scene_are_reported(self):
        rows = {variant: {9101: episode(variant=variant)} for variant in analysis.VARIANTS}
        rows["vla_strong"][9101]["isolation"]["controller_render_trace"][0]["rgb_sha256"] = digest("altered_pixels")
        rows["vla_strong"][9101]["initial_qpos_sha256"] = digest("changed_scene")
        result = analysis.isolation_analysis(rows, [9101])
        self.assertFalse(result["all_initial_randomized_scenes_identical"])
        self.assertFalse(result["all_common_controller_render_prefixes_identical"])
        comparison = next(row for row in result["controller_trace_comparisons_to_ungated"] if row["variant"] == "vla_strong")
        self.assertEqual(comparison["mismatch_indices"], [0])

    def test_false_input_isolation_flags_are_not_silently_accepted(self):
        rows = {variant: {9101: episode(variant=variant)} for variant in analysis.VARIANTS}
        rows["vla_moderate"][9101]["decisions"][0]["raw_unchanged_after_inference"] = False
        result = analysis.isolation_analysis(rows, [9101])
        self.assertFalse(result["all_logged_gate_input_isolation_checks_clear"])
        self.assertIn("gate_raw_input_changed", result["isolation_evidence_mismatches"][0]["problems"])
        self.assertIn("aggregate_isolation_flags_disagree_with_decisions", result["isolation_evidence_mismatches"][0]["problems"])


if __name__ == "__main__":
    unittest.main()
