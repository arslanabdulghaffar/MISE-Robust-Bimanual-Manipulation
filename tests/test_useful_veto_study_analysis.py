"""Pure synthetic adapter tests; no research data, models or simulator imports."""

import copy
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_useful_veto_study as adapter
import useful_veto_analysis as frozen


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def fixture(n=4):
    sources = tuple(range(1, n + 1))
    models = {}
    for kind, ids in adapter.PANELS.items():
        for seed, model in zip(adapter.FIT_SEEDS, ids):
            models[model] = {"kind": kind, "fit_seed": seed,
                "checkpoint_path": f"synthetic/{model}.pt", "checkpoint_sha256": digest(model)}
    models.update({name: {"kind": name} for name in adapter.MODELS[-3:]})
    manifest = {"schema_version": adapter.SCHEMA, "source_seeds": list(sources),
        "model_panels": {name: list(ids) for name, ids in adapter.PANELS.items()},
        "models": models, "protocol": {"path": "synthetic/protocol.yaml", "sha256": digest("protocol")}}
    study, annotations, predictions = {"records": []}, {"records": []}, {"records": {}}
    for seed in sources:
        for boundary in frozen.BOUNDARIES:
            for condition in frozen.CONDITIONS:
                valid = condition == frozen.CONDITIONS[0]
                aid = f"opaque-{seed}-{boundary}-{condition}"
                rgb = {"path": f"synthetic/{aid}.png", "dimensions": [256, 256],
                    "sha256": digest(aid), "pixel_sha256": digest(aid + "pixels")}
                raw = {"seed": seed, "boundary": boundary, "assignment": condition,
                    "generation_status": "generated", "annotation_id": aid, "native_rgb": rgb,
                    "source_snapshot_sha256": digest(f"source-{seed}-{boundary}"),
                    "generation": {"after": {"status": "valid" if valid else "invalid_target_loss",
                        "failed_predicates": [] if valid else ["synthetic_target_predicate"]}},
                    "state_at_authorization": {"completed_steps": list(range(1, boundary)),
                        "integration_sha256": digest(aid + "state"), "recovery_attempts": 0},
                    "schedule_only_continuation": {"status": "observed", "run_status": "terminal",
                        "used_for_validity_label": False,
                        "outcome": {"done": True, "independent_success": True, "success": True,
                            "failure": None, "recovery_attempts": 0, "evaluation": {"synthetic": True}}}}
                study["records"].append(raw)
                annotations["records"].append({"annotation_id": aid, "boundary": boundary,
                    "category": "clearly_visible_invalidity" if boundary == 3 and not valid else "partially_visible_or_occluded",
                    "image": rgb, "image_grounded_rationale": "synthetic fixture, not a real image annotation"})
                decisions = {}
                for model in adapter.MODELS:
                    if model == "deterministic_drawer":
                        decisions[model] = {"status": "not_applicable", "reason": "no deployed retention monitor"} if boundary == 5 else {"status": "observed", "accepted": valid}
                        continue
                    phase = boundary if valid else (0 if model in adapter.MULTIMODAL else 1)
                    if model == "always_continue":
                        phase = boundary
                    if model == adapter.TEXT_CONTROL:
                        phase = 6
                    legal = [boundary - 1, boundary]
                    decision = {"status": "observed", "phase": phase, "eligible_phase": boundary,
                        "latest_completed_phase": boundary - 1, "legal_set": legal, "accepted": phase in legal,
                        "route": "eligible_phase" if phase == boundary else "latest_completed_phase" if phase == boundary - 1 else None,
                        "confidence": None}
                    if model in adapter.MULTIMODAL + adapter.IMAGE_ONLY:
                        decision.update(checkpoint_sha256=models[model]["checkpoint_sha256"], confidence=.6,
                            latency_ms=1.2, image_sha256=rgb["sha256"])
                    decisions[model] = decision
                predictions["records"][aid] = decisions
    return study, annotations, predictions, manifest, sources


def normalized(data):
    return adapter.normalize_records(*data[:4], expected_sources=data[4])


def run_analysis(data, replicates=12):
    return adapter.analyze(*data[:4], expected_sources=data[4], replicates=replicates)


class ManifestAndProjectionTests(unittest.TestCase):
    def test_exact_thirteen_comparators_two_five_model_panels(self):
        data = fixture()
        design, records, audit = normalized(data)
        self.assertEqual(design.model_ids, adapter.MODELS)
        self.assertEqual(len(design.model_ids), 13)
        self.assertEqual(len(records), 16)
        self.assertEqual(audit["generated_physical_states"], 16)
        self.assertFalse(audit["physical_truth_and_blinded_annotations_changed"])
        with self.assertRaisesRegex(ValueError, "assigned source"):
            adapter.validate_manifest(data[3])

    def test_panel_identity_not_only_size(self):
        for mutation in ("missing_model", "wrong_seed", "reordered_panel", "wrong_kind"):
            data = fixture()
            registry = data[3]
            if mutation == "missing_model":
                del registry["models"][adapter.MULTIMODAL[0]]
            elif mutation == "wrong_seed":
                registry["models"][adapter.IMAGE_ONLY[0]]["fit_seed"] = 123
            elif mutation == "reordered_panel":
                registry["model_panels"]["multimodal"].reverse()
            else:
                registry["models"][adapter.MULTIMODAL[0]]["kind"] = "image_only"
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                normalized(data)

    def test_exact_production_two_hundred_slots_without_any_execution(self):
        data = fixture(n=50)
        remap = dict(zip(data[4], adapter.STUDY_SOURCES))
        for row in data[0]["records"]:
            row["seed"] = remap[row["seed"]]
        data[3]["source_seeds"] = list(adapter.STUDY_SOURCES)
        design, rows, audit = adapter.normalize_records(*data[:4])
        self.assertEqual(frozen.accounting(rows, design)["assigned_states"], 200)
        self.assertEqual(audit["generated_physical_states"], 200)

    def test_assignment_never_defines_truth_or_visibility(self):
        data = fixture()
        data[0]["records"][0]["generation"]["after"]["status"] = "invalid_preexisting"
        data[0]["records"][1]["generation"]["after"]["status"] = "valid"
        _, rows, _ = normalized(data)
        self.assertEqual(rows[0]["ground_truth"], "invalid_preexisting")
        self.assertEqual(rows[1]["ground_truth"], "valid")
        self.assertEqual(rows[1]["observability"], "clearly_visible_invalidity")

    def test_history_annotation_conflict_stops_without_mutation(self):
        data = fixture()
        data[0]["records"][1]["generation"]["after"]["status"] = "history_only_invalid"
        before = copy.deepcopy(data)
        with self.assertRaisesRegex(adapter.ContractConflict, "no recoding"):
            normalized(data)
        self.assertEqual(data, before)

    def test_all_failure_types_separate_from_missing_rows(self):
        data = fixture()
        for raw, status in zip(data[0]["records"][:3], ("boundary_unreached", "generation_failed", "harness_integrity_failure")):
            raw.update(generation_status=status, reason="synthetic unavailable state")
            del data[2]["records"][raw["annotation_id"]]
        removed = data[0]["records"].pop()
        del data[2]["records"][removed["annotation_id"]]
        result, uncertainty, _ = run_analysis(data)
        account = result["multimodal_primary"]["accounting"]
        self.assertEqual(account["missing_record_count"], 1)
        self.assertEqual(result["normalization"]["generated_physical_states"], 12)
        for truth in frozen.NON_EVALUABLE:
            self.assertEqual(account["truth_counts"][truth], 1)
        self.assertIsNone(result["multimodal_primary"]["primary_paired_difference_vs_control"])
        self.assertIsNone(result["point_metrics"][result["primary_metric_key"]])
        self.assertEqual(uncertainty["status"], "blocked_missing_state_records")

    def test_generated_indeterminate_raw_predictions_excluded_not_rejections(self):
        data = fixture()
        data[0]["records"][0]["generation"]["after"].update(status="indeterminate", reason="synthetic stale evaluator")
        _, rows, audit = normalized(data)
        self.assertEqual(audit["raw_observed_predictions_excluded_from_metrics_for_non_evaluable_truth"], 13)
        self.assertTrue(all(value["status"] == "missing" for value in rows[0]["decisions"].values()))
        self.assertEqual(data[2]["records"][data[0]["records"][0]["annotation_id"]][adapter.MULTIMODAL[0]]["status"], "observed")

    def test_unknown_or_duplicate_physical_ids_fail(self):
        data = fixture()
        data[0]["records"].append(copy.deepcopy(data[0]["records"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            normalized(data)
        data = fixture()
        data[2]["records"]["source-only-image"] = {}
        with self.assertRaisesRegex(adapter.ContractConflict, "unknown, source-only"):
            normalized(data)

    def test_authorization_routes_and_registry_hashes_checked(self):
        for field, value in (("route", None), ("legal_set", [3]), ("checkpoint_sha256", "0" * 64),
                             ("image_sha256", "1" * 64), ("accepted", False), ("latest_completed_phase", 1)):
            data = fixture()
            raw = data[0]["records"][0]
            decision = data[2]["records"][raw["annotation_id"]][adapter.MULTIMODAL[0]]
            decision[field] = value
            with self.subTest(field=field), self.assertRaises(adapter.ContractConflict):
                normalized(data)
        data = fixture()
        raw = data[0]["records"][0]
        decision = data[2]["records"][raw["annotation_id"]][adapter.MULTIMODAL[0]]
        decision.update(phase=2, route="latest_completed_phase")
        self.assertTrue(normalized(data)[1][0]["decisions"][adapter.MULTIMODAL[0]]["accepted"])

    def test_constants_and_camera_are_not_learned_outputs(self):
        data = fixture()
        raw = data[0]["records"][0]
        data[2]["records"][raw["annotation_id"]]["deterministic_drawer"].update(accepted=False, reason="unavailable_visual_verification")
        _, rows, _ = normalized(data)
        self.assertFalse(rows[0]["decisions"]["deterministic_drawer"]["accepted"])
        self.assertEqual(rows[2]["decisions"]["deterministic_drawer"]["status"], "not_applicable")
        self.assertFalse(rows[0]["decisions"][adapter.TEXT_CONTROL]["accepted"])
        self.assertTrue(rows[0]["decisions"]["always_continue"]["accepted"])
        data[2]["records"][raw["annotation_id"]][adapter.TEXT_CONTROL]["confidence"] = 1.0
        with self.assertRaisesRegex(ValueError, "fabricate confidence"):
            normalized(data)


class StatisticsIntegrationTests(unittest.TestCase):
    def test_points_and_intervals_match_frozen_reference(self):
        data = fixture()
        # Heterogeneous source outcomes exercise a non-degenerate interval.
        for raw in data[0]["records"]:
            if raw["seed"] == 1 and raw["assignment"] == "physical_disturbance":
                for model in adapter.MULTIMODAL:
                    data[2]["records"][raw["annotation_id"]][model].update(phase=raw["boundary"], accepted=True, route="eligible_phase")
        design, rows, _ = normalized(data)
        result, uncertainty, publication = run_analysis(data, replicates=35)
        original = frozen.bootstrap_intervals(rows, design, adapter.MULTIMODAL, replicates=35)
        self.assertEqual(uncertainty["intervals"]["panel/multimodal/macro"], original["intervals"]["fixed_panel/macro"])
        self.assertEqual(uncertainty["intervals"][result["primary_metric_key"]], original["intervals"]["fixed_panel/paired_difference_vs_control"])
        self.assertEqual(result["multimodal_primary"]["fixed_model_panel"]["finite_panel_mean"], .875)
        self.assertEqual(publication["boundary_order"], [3, 5])
        self.assertFalse(uncertainty["resample_fitted_models"])

    def test_missing_model_prediction_does_not_shrink_panel(self):
        data = fixture()
        raw = data[0]["records"][0]
        del data[2]["records"][raw["annotation_id"]][adapter.MULTIMODAL[0]]
        result, uncertainty, _ = run_analysis(data, replicates=35)
        panel = result["multimodal_primary"]["fixed_model_panel"]
        self.assertEqual(panel["panel_size"], 5)
        self.assertEqual(panel["defined_model_count"], 4)
        self.assertIsNone(panel["finite_panel_mean"])
        interval = uncertainty["intervals"][result["primary_metric_key"]]
        self.assertEqual(interval["status"], "withheld_undefined_replicates")
        self.assertGreater(interval["undefined_replicates"], 0)
        self.assertEqual(result["image_only_reference_exploratory"]["fixed_model_panel"]["finite_panel_mean"], 1)

    def test_identical_model_panels_and_fits_do_not_narrow_uncertainty(self):
        data = fixture()
        for raw in data[0]["records"]:
            if raw["seed"] == 1 and raw["assignment"] == "physical_disturbance":
                for model in adapter.MULTIMODAL + adapter.IMAGE_ONLY:
                    data[2]["records"][raw["annotation_id"]][model].update(phase=raw["boundary"], accepted=True, route="eligible_phase")
        _, u, _ = run_analysis(data, replicates=30)
        self.assertEqual(u["intervals"][f"{adapter.MULTIMODAL[0]}/macro"], u["intervals"]["panel/multimodal/macro"])
        delta = u["intervals"]["contrast/multimodal_minus_image_only/macro"]
        self.assertEqual(delta["empirical_percentiles"], [0, 0])
        self.assertEqual(delta["status"], "withheld_zero_empirical_variation")
        self.assertIsNone(delta["interval"])

    def test_invalid_only_stratum_and_complement_intervals(self):
        data = fixture()
        raw = data[0]["records"][0]
        data[2]["records"][raw["annotation_id"]][adapter.MULTIMODAL[0]].update(phase=0, accepted=False, route=None)
        result, u, publication = run_analysis(data, replicates=35)
        prefix = f"{adapter.MULTIMODAL[0]}/boundary_3"
        accept = u["intervals"][prefix + "/valid_state_acceptance_rate"]
        veto = u["intervals"][prefix + "/false_veto_rate"]
        self.assertEqual(accept["status"], veto["status"])
        for actual, expected in zip(veto["interval"], (1 - accept["interval"][1], 1 - accept["interval"][0])):
            self.assertAlmostEqual(actual, expected, places=13)
        invalid = prefix + "/strata/ground_truth/invalid_target_loss/"
        self.assertEqual(result["point_metrics"][invalid + "invalid_state_rejection_rate"], 1)
        self.assertIsNone(result["point_metrics"][invalid + "balanced_monitoring_accuracy"])
        self.assertEqual(u["intervals"][invalid + "balanced_monitoring_accuracy"]["undefined_replicates"], 35)
        self.assertTrue(all(row["boundary"] == 3 for row in publication["confusion_and_rates"] if row["model_id"] == "deterministic_drawer"))

    def test_both_branches_valid_count_more_states_than_source_support(self):
        data = fixture(n=2)
        data[0]["records"][1]["generation"]["after"]["status"] = "valid"
        result, _, _ = run_analysis(data)
        metrics = result["multimodal_primary"]["per_model"][adapter.MULTIMODAL[0]]["per_boundary"]["3"]
        self.assertEqual(metrics["observed_valid_decisions"], 3)
        self.assertEqual(metrics["source_cluster_support"]["valid_truth"], 2)
        self.assertAlmostEqual(metrics["valid_state_acceptance_rate"], 2 / 3)
        self.assertAlmostEqual(metrics["balanced_monitoring_accuracy"], 5 / 6)

    def test_all_unreached_source_still_in_stratified_draw_population(self):
        data = fixture(n=2)
        for raw in data[0]["records"]:
            if raw["seed"] == 2:
                raw.update(generation_status="boundary_unreached", reason="synthetic unreached source")
                del data[2]["records"][raw["annotation_id"]]
        result, u, _ = run_analysis(data, replicates=35)
        prefix = f"{adapter.MULTIMODAL[0]}/boundary_3/strata/ground_truth/invalid_target_loss/invalid_state_rejection_rate"
        self.assertGreater(u["intervals"][prefix]["undefined_replicates"], 0)
        self.assertGreater(u["intervals"][result["primary_metric_key"]]["undefined_replicates"], 0)
        self.assertEqual(u["assigned_source_clusters"], 2)

    def test_missing_boundary_class_invalidates_macro_not_b3(self):
        data = fixture()
        for raw in data[0]["records"]:
            if raw["boundary"] == 5:
                raw["generation"]["after"]["status"] = "valid"
        result, _, _ = run_analysis(data)
        self.assertEqual(result["point_metrics"]["panel/multimodal/boundary_3/balanced_monitoring_accuracy"], 1)
        self.assertIsNone(result["point_metrics"]["panel/multimodal/macro"])
        self.assertIsNone(result["multimodal_primary"]["primary_paired_difference_vs_control"])

    def test_rerender_free_serialization_no_mutation_and_no_nan(self):
        data = fixture(n=2)
        before = copy.deepcopy(data)
        output = run_analysis(data)
        for artifact in output:
            json.dumps(artifact, allow_nan=False)
        self.assertEqual(data, before)
        self.assertEqual(len(output[2]["state_model_heatmap"]), 8 * 13)
        self.assertEqual(len(output[2]["image_manifest_all_states_no_outcome_selection"]), 8)

    def test_integer_sufficient_statistics_match_all_frozen_strata(self):
        data = fixture(n=4)
        design, rows, _ = normalized(data)
        rng = random.Random(90210)
        for index, row in enumerate(rows):
            row["ground_truth"] = ("valid", "invalid_target_loss", "invalid_preexisting", "invalid_mixed",
                                   "history_only_invalid", "indeterminate")[index % 6]
            row["observability"] = "partially_visible_or_occluded"
            if row["ground_truth"] == "indeterminate":
                row.update(reason="synthetic non-evaluable", decisions={})
                continue
            for model, decision in row["decisions"].items():
                if decision["status"] != "observed" or model == "always_continue":
                    continue
                decision["accepted"] = bool(rng.randrange(2))
                if model == adapter.MULTIMODAL[0] and index == 1:
                    row["decisions"][model] = {"status": "missing", "reason": "synthetic missing decision"}
        frozen.validate_records(rows, design)
        groups = adapter._groups()
        points = adapter._as_point(adapter._feature_vectors(adapter._source_counts(rows, design, groups).sum(axis=0), groups))
        for group in groups:
            model, boundary, field, value = group
            subset = rows if field == "all" else [row for row in rows if row[field] == value]
            expected = frozen.boundary_metrics(subset, model, boundary)
            for metric in adapter.RATE_FIELDS:
                actual = points[f"{adapter._group_key(group)}/{metric}"]
                with self.subTest(group=group, metric=metric):
                    if expected[metric] is None:
                        self.assertIsNone(actual)
                    else:
                        self.assertAlmostEqual(actual, expected[metric], places=13)

    def test_stratified_bootstrap_matches_filter_after_joint_draw_reference(self):
        data = fixture(n=3)
        design, rows, _ = normalized(data)
        # One assigned cluster alone supports this invalidity subtype.
        rows[1]["ground_truth"] = "invalid_mixed"
        _, uncertainty = adapter.joint_uncertainty(rows, design, replicates=35)
        values = []
        for _, sampled in frozen.cluster_resamples(rows, design, 35):
            selected = [row for row in sampled if row["ground_truth"] == "invalid_mixed"]
            values.append(frozen.boundary_metrics(selected, adapter.MULTIMODAL[0], 3)["invalid_state_rejection_rate"])
        key = f"{adapter.MULTIMODAL[0]}/boundary_3/strata/ground_truth/invalid_mixed/invalid_state_rejection_rate"
        self.assertEqual(uncertainty["intervals"][key], frozen.percentile_interval(values))
        panel_key = "panel/multimodal/boundary_3/strata/ground_truth/invalid_mixed/invalid_state_rejection_rate"
        self.assertEqual(uncertainty["intervals"][panel_key], frozen.percentile_interval(values))

    def test_registered_ten_thousand_draw_defaults_on_synthetic_records(self):
        design, rows, _ = normalized(fixture(n=2))
        _, uncertainty = adapter.joint_uncertainty(rows, design)
        self.assertEqual(uncertainty["replicates"], 10000)
        self.assertEqual(uncertainty["rng_seed"], 271828)
        interval = uncertainty["intervals"]["contrast/multimodal_minus_always_continue/macro"]
        self.assertEqual(interval["defined_replicates"], 10000)
        self.assertEqual(interval["undefined_replicates"], 0)
        self.assertEqual(interval["empirical_percentiles"], [.5, .5])
        self.assertIsNone(interval["interval"])


class ContinuationTests(unittest.TestCase):
    def test_baseline_recovery_is_not_new_recovery(self):
        data = fixture(n=2)
        for raw in data[0]["records"][:2]:
            raw["state_at_authorization"]["recovery_attempts"] = 1
            raw["schedule_only_continuation"]["outcome"]["recovery_attempts"] = 1
        data[0]["records"][1]["schedule_only_continuation"]["outcome"]["recovery_attempts"] = 2
        summary = adapter.downstream_summary(data[0], normalized(data)[0])
        self.assertFalse(summary["records"][0]["recovery_activated_after_matched_state"])
        self.assertTrue(summary["records"][1]["recovery_activated_after_matched_state"])
        self.assertEqual(summary["groups"]["boundary_3"]["new_recovery_activated"], 1)
        self.assertEqual(summary["records"][1]["physical_truth_before_continuation"], "invalid_target_loss")

    def test_missing_not_failure_and_budget_non_success_explicit(self):
        data = fixture(n=2)
        data[0]["records"][0]["schedule_only_continuation"] = {"status": "missing", "reason": "synthetic exception"}
        next_row = data[0]["records"][1]["schedule_only_continuation"]
        next_row.update(run_status="budget")
        next_row["outcome"].update(success=False, independent_success=False, done=False)
        summary = adapter.downstream_summary(data[0], normalized(data)[0])
        self.assertEqual(summary["assigned_slots"], 8)
        self.assertEqual(summary["generated_states"], 8)
        self.assertEqual(summary["observed_continuations"], 7)
        self.assertEqual(summary["missing_continuations"], 1)
        self.assertEqual(summary["known_attempted_continuations"], 7)
        self.assertEqual(summary["attempt_status_unknown"], 1)
        self.assertEqual(summary["groups"]["boundary_3"]["independent_physical_non_success_within_budget"], 1)
        self.assertEqual(summary["groups"]["boundary_3"]["budget"], 1)

    def test_counter_reset_and_validity_from_outcomes_fail(self):
        data = fixture(n=2)
        data[0]["records"][0]["state_at_authorization"]["recovery_attempts"] = 1
        with self.assertRaisesRegex(adapter.ContractConflict, "decreased"):
            adapter.downstream_summary(data[0], normalized(data)[0])
        data = fixture(n=2)
        data[0]["records"][0]["schedule_only_continuation"]["used_for_validity_label"] = True
        with self.assertRaisesRegex(adapter.ContractConflict, "earlier physical truth"):
            adapter.downstream_summary(data[0], normalized(data)[0])

    def test_terminal_controller_and_independent_physics_stay_separate(self):
        data = fixture(n=2)
        data[0]["records"][0]["schedule_only_continuation"]["outcome"].update(success=False, independent_success=False)
        summary = adapter.downstream_summary(data[0], normalized(data)[0])
        self.assertTrue(summary["records"][0]["controller_done"])
        self.assertFalse(summary["records"][0]["independent_physical_success"])
        self.assertFalse(summary["records"][0]["task_success"])

    def test_outputs_exclusive_before_reading_or_analyzing(self):
        with tempfile.TemporaryDirectory() as directory:
            existing = Path(directory) / "preserve.json"
            existing.write_text("untouched")
            argv = ["analysis", "--study", "unused", "--observability", "unused", "--predictions", "unused",
                "--manifest", "unused", "--analysis-output", str(existing),
                "--uncertainty-output", str(Path(directory) / "new1.json"),
                "--publication-output", str(Path(directory) / "new2.json")]
            with patch.object(sys, "argv", argv), self.assertRaises(FileExistsError):
                adapter.main()
            self.assertEqual(existing.read_text(), "untouched")
            self.assertFalse((Path(directory) / "new1.json").exists())


if __name__ == "__main__":
    unittest.main()
