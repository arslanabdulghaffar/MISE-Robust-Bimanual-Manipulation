"""Prospective pure/synthetic Experiment B checks; never read study outcomes."""

import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_vla_five_checkpoint_contrast as analysis


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def fixture():
    protocol = {
        "status": "FROZEN_READY_FOR_EXECUTION", "study_id": "synthetic-only-B",
        "population": {"seeds": list(analysis.SEEDS), "control_step_budget": 7500},
        "models": {"training_seeds": list(analysis.MODELS), "checkpoints": {
            model: {"path": f"synthetic/{model}.pt", "sha256": digest(str(model))} for model in analysis.MODELS}},
        "variants": analysis.runner.variants(), "source_sha256": {},
        "outputs": {"study": "synthetic/study.json", "episodes": "synthetic/episodes",
                    "operations": "synthetic/operations", "analysis": "synthetic/analysis.json",
                    "publication_data": "synthetic/publication.json"},
        "offline_strong_reference": {"path": "synthetic/offline.json", "sha256": digest("offline")},
    }
    offline = {"status": "complete", "condition": {"id": "contrast_strong", "visual_family": "contrast", "visual_value": .25},
               "examples": 10080, "independent_represented_trajectories": 24, "per_seed": []}
    for model in analysis.MODELS:
        matrix = [[0]*7 for _ in range(7)]
        matrix[0][0], matrix[0][1] = 5040, 5040
        offline["per_seed"].append({"training_seed": model, "checkpoint_sha256": digest(str(model)),
                                     "frame_command_metrics": {"accuracy": .5, "examples": 10080,
                                         "confusion_matrix_true_rows_predicted_columns": matrix}})
    rows = []
    for seed, variant in analysis.runner.schedule():
        settings = protocol["variants"][variant]
        model, condition = settings["model_seed"], settings["severity"]
        call_offset = {"clean": 0, "moderate": 6, "strong": 12}[condition]
        reject = model is not None and condition == "strong" and seed == analysis.SEEDS[0]
        decisions = []
        for phase in range(1, (3 if reject else 6) + 1) if model is not None else ():
            rejected_here = reject and phase == 3
            predicted = 0 if rejected_here else phase
            completed = list(range(1, phase)) + ([7] if phase > 1 else [])
            latest = phase - 1 if phase > 1 else None
            raw_sha = digest(f"{seed}/{phase}")
            decisions.append({
                "decision_index": phase - 1, "expected_phase": phase, "predicted_phase": predicted,
                "model_call_index_in_worker": call_offset + phase - 1,
                "first_call_in_worker_for_model": call_offset + phase - 1 == 0,
                "latest_completed_phase": latest, "completed_IDs_before_decision": completed,
                "legal_set": sorted({phase} | ({latest} if latest else set())),
                "accepted": not rejected_here, "acceptance_reason": None if rejected_here else "eligible_phase",
                "rejection_reason": "class_zero_wait" if rejected_here else None,
                "active_step": {"id": phase}, "command": "Set the table.", "confidence": .75,
                "inference_latency_ms": 5.0 if phase == 1 and condition == "clean" else 1.0,
                "control_step_index": phase*10, "simulation_seconds": float(phase),
                "next_registered_execution_phase": phase, "camera": "top", "image_shape": [256, 256, 3], "image_dtype": "uint8",
                "image_transform": {"severity": condition, "factor": {"clean": None, "moderate": .5, "strong": .25}[condition],
                    "disjoint_arrays": True, "raw_unchanged": True, "raw_rgb_sha256": raw_sha,
                    "gate_rgb_sha256": raw_sha if condition == "clean" else digest(f"{seed}/{phase}/{condition}"), "transform_wall_ms": .25},
                "raw_unchanged_after_inference": True,
                "controller_prefix": {"count": 0, "trace_sha256": analysis._digest([])},
                "execution_prefix": {"action_sha256": digest(f"action/{phase}"), "physics_qpos_sha256": digest(f"physics/{phase}"), "control_steps": phase*10},
            })
        failure = "VLA progress gate predicted phase 0; eligible phase is 3, latest completed visual phase is 2." if reject else None
        row = {"seed": seed, "variant": variant, "model_seed": model, "severity": condition,
               "worker_process_id": seed + 100000, "model_call_start_index_in_worker": call_offset if model is not None else None,
               "command": "Set the table.", "success": not reject, "controller_done": not reject,
               "independent_full_task_success": not reject, "controller_failure": failure,
               "direct_object_write": False, "runner_exception": None,
               "completed_steps": [1, 2, 7] if reject else list(range(1, 8)),
               "recovery_attempts": 0, "control_steps": 30 if reject else 60,
               "decision_count": len(decisions), "vla_decision_count": len(decisions),
               "simulation_seconds": 3.0 if reject else 6.0, "wall_seconds": 1.0,
               "object_write_audit": {"checks": 61, "violations": []}, "decisions": decisions,
               "gate_rejection": decisions[-1] if reject else None,
               "gate_failure_reason": failure, "physical_failure_reason": None,
               "failure_category": "vla_gate_failure" if reject else "success", "failure": failure,
               "failure_step": {"id": 3} if reject else None,
               "action_sha256": digest("action"), "physics_qpos_sha256": digest("physics"),
               "initial_qpos_sha256": digest(str(seed)), "randomization": {},
               "evaluation": {"synthetic": True, "success": not reject},
               "isolation": {"controller_render_trace": [], "controller_render_summary": {"count": 0, "trace_sha256": analysis._digest([])},
                             "all_gate_raw_inputs_unchanged": True, "all_gate_inputs_disjoint": True},
               "study_id": protocol["study_id"], "checkpoint_sha256": digest(str(model)) if model is not None else None}
        row["execution_reached_mask"] = analysis.runner.execution_mask(row)
        rows.append(row)
    refresh_isolation(rows)
    return protocol, rows, offline


def refresh_isolation(rows):
    indexed = {(row["seed"], row["variant"]): row for row in rows}
    for row in rows:
        model, seed = row["model_seed"], row["seed"]
        references = {"shared_ungated": indexed[seed, "ungated"]} if model is not None else {}
        if model is not None and row["severity"] != "clean":
            references["same_model_clean"] = indexed[seed, f"model_{model}_clean"]
        row["matched_isolation"] = {key: analysis._isolation_pair(value, row) for key, value in references.items()}
        if model is not None and row["gate_rejection"] is None:
            fields = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps",
                      "recovery_attempts", "simulation_seconds", "success", "independent_full_task_success")
            mismatch = [key for key in fields if row[key] != indexed[seed, "ungated"][key]]
            row["matched_isolation"]["shared_ungated_complete_execution"] = {"passed": not mismatch, "mismatched_fields": mismatch}


class PureAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.protocol, self.rows, self.offline = fixture()

    def test_complete_population_and_all_ten_primary_comparisons(self):
        result, publication = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        self.assertEqual(result["completeness"]["completed_episodes"], 480)
        self.assertEqual(result["completeness"]["environment_clusters"], 30)
        self.assertEqual(len(result["primary_comparisons"]), 10)
        self.assertEqual(len(publication["episode_matrix"]), 480)
        for primary in result["primary_comparisons"]:
            self.assertEqual(primary["n_pairs"], 30)
            self.assertEqual(primary["holm_family_size"], 10)
            self.assertFalse(primary["interval_is_exact"])
            self.assertFalse(primary["interval_multiplicity_adjusted"])
            if primary["candidate"] == "strong":
                self.assertEqual(primary["paired_table"], {"both_success": 29, "reference_only": 1, "candidate_only": 0, "neither_success": 0})
                self.assertAlmostEqual(primary["estimate_percentage_points"], -100/30)
            else:
                self.assertEqual(primary["estimate"], 0)
                self.assertLess(primary["confidence_interval"][0], 0)
        self.assertEqual(len(result["shared_ungated_diagnostics"]), 15)
        self.assertNotIn("exact_mcnemar_p", result["shared_ungated_diagnostics"][0])

    def test_missing_duplicate_and_unexpected_cells_block(self):
        for rows in (self.rows[:-1], self.rows + [self.rows[0]], self.rows[:-1] + [self.rows[0]]):
            with self.assertRaises(ValueError):
                analysis.analyze_rows(self.protocol, rows, self.offline)
        self.rows[0]["seed"] = 999
        with self.assertRaises(ValueError):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)

    def test_stopped_future_phases_unobserved_not_failure(self):
        result, publication = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        row = next(r for r in publication["episode_matrix"] if r["seed"] == analysis.SEEDS[0] and r["variant"] == "model_42_strong")
        self.assertEqual(row["execution_reached_mask"]["3"], "REJECTED_BEFORE_EXECUTION")
        self.assertEqual(row["execution_reached_mask"]["4"], "UNOBSERVED")
        self.assertEqual(row["predicted_phase_by_boundary"]["4"], "UNOBSERVED")
        phase4 = result["variants"]["model_42_strong"]["phases"]["4"]
        self.assertEqual(phase4["observed_decisions"], 29)
        self.assertEqual(phase4["episodes_without_observed_decision"], 1)
        self.assertEqual(phase4["decision_counts"]["rejected"], 0)
        self.assertEqual(sum(phase4["execution_disposition_counts"].values()), 30)

    def test_reach_specific_latency_keeps_150_cold_calls(self):
        result, publication = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        audit = result["completeness"]
        self.assertEqual(audit["model_environment_blocks_with_observed_calls"], 150)
        self.assertEqual(audit["actual_first_calls_after_worker_model_load"], 150)
        self.assertEqual(audit["first_call_condition_counts"], {"clean": 150})
        self.assertEqual(audit["actual_learned_calls"], 2685)
        latency = result["latency_all_actual_calls"]
        self.assertEqual(latency["first_call_after_environment_model_load_ms"]["n"], 150)
        self.assertEqual(latency["first_call_after_environment_model_load_ms"]["mean"], 5)
        self.assertEqual(latency["subsequent_calls_ms"]["n"], 2535)
        self.assertEqual(latency["subsequent_calls_ms"]["mean"], 1)
        self.assertEqual(len(publication["reached_decisions"]), 2685)

    def test_valid_between_cell_resume_additional_cold_call_retained(self):
        for row in self.rows:
            if row["seed"] == analysis.SEEDS[0] and row["model_seed"] == 42 and row["severity"] != "clean":
                row["worker_process_id"] = 900001
                row["model_call_start_index_in_worker"] -= 6
                for decision in row["decisions"]:
                    decision["model_call_index_in_worker"] -= 6
                    decision["first_call_in_worker_for_model"] = decision["model_call_index_in_worker"] == 0
        result, _ = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        audit = result["completeness"]
        self.assertEqual(audit["model_environment_blocks_with_observed_calls"], 150)
        self.assertEqual(audit["actual_first_calls_after_worker_model_load"], 151)
        self.assertEqual(audit["first_call_condition_counts"], {"clean": 150, "moderate": 1})

    def test_false_first_call_and_skipped_worker_call_indices_block(self):
        row = next(row for row in self.rows if row["variant"] == "model_42_clean")
        row["decisions"][0]["first_call_in_worker_for_model"] = False
        with self.assertRaisesRegex(ValueError, "first-call metadata"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)
        row["decisions"][0]["first_call_in_worker_for_model"] = True
        row = next(row for row in self.rows if row["variant"] == "model_42_moderate")
        row["model_call_start_index_in_worker"] += 1
        for decision in row["decisions"]:
            decision["model_call_index_in_worker"] += 1
        with self.assertRaisesRegex(ValueError, "sequential prefix"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)

    def test_finite_panel_descriptive_only_and_offline_join(self):
        result, _ = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        panel = result["finite_panel_descriptive"]
        self.assertEqual(panel["success_rates"]["strong"]["n"], 5)
        self.assertAlmostEqual(panel["effects_percentage_points"]["strong"]["mean"], -100/30)
        self.assertEqual(panel["effects_percentage_points"]["strong"]["sample_standard_deviation"], 0)
        self.assertFalse(panel["bootstrap_performed"])
        self.assertFalse(panel["correlation_test_performed"])
        self.assertEqual(len(result["offline_strong_to_closed_loop_join"]), 5)
        self.assertTrue(all(row["offline_records"] == 10080 and row["offline_represented_trajectories"] == 24 for row in result["offline_strong_to_closed_loop_join"]))

    def test_input_records_not_mutated_and_output_is_json_safe(self):
        before = copy.deepcopy((self.protocol, self.rows, self.offline))
        result = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        self.assertEqual(before, (self.protocol, self.rows, self.offline))
        json.dumps(result, allow_nan=False)

    def test_each_variant_has_exact_denominator_and_wilson(self):
        result, _ = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        self.assertEqual(len(result["variants"]), 16)
        for summary in result["variants"].values():
            self.assertEqual(summary["episodes"], 30)
            self.assertEqual(sum(summary["first_rejected_boundary_counts"].values()), 30)
            self.assertEqual(summary["wilson95"], analysis.wilson95(summary["successes"], 30))

    def test_completed_phase_progress_route_is_retained(self):
        row = next(row for row in self.rows if row["variant"] == "model_42_clean")
        decision = row["decisions"][1]
        decision["predicted_phase"] = 1
        decision["acceptance_reason"] = "completed_phase_progress"
        refresh_isolation(self.rows)
        result, _ = analysis.analyze_rows(self.protocol, self.rows, self.offline)
        counts = result["variants"]["model_42_clean"]["phases"]["2"]["decision_counts"]
        self.assertEqual(counts["completed_phase_progress"], 1)
        self.assertEqual(counts["eligible_phase"], 29)

    def test_malformed_execution_masks_or_prefixes_block(self):
        row = next(row for row in self.rows if row["variant"] == "model_42_strong")
        row["execution_reached_mask"]["4"] = "COMPLETED"
        with self.assertRaisesRegex(ValueError, "execution mask"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)
        row["execution_reached_mask"] = analysis.runner.execution_mask(row)
        row["decisions"][0]["controller_prefix"]["trace_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "prefix digest"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)

    def test_complete_execution_integrity_failure_not_excluded(self):
        row = next(row for row in self.rows if row["variant"] == "model_42_clean")
        row["action_sha256"] = digest("different")
        refresh_isolation(self.rows)
        with self.assertRaisesRegex(ValueError, "matched isolation"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)

    def test_hash_model_and_offline_condition_disagreements_block(self):
        bad = copy.deepcopy(self.offline)
        bad["per_seed"][0]["checkpoint_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "checkpoint hashes"):
            analysis.analyze_rows(self.protocol, self.rows, bad)
        bad = copy.deepcopy(self.offline)
        bad["condition"]["visual_value"] = .5
        with self.assertRaisesRegex(ValueError, "condition mismatch"):
            analysis.analyze_rows(self.protocol, self.rows, bad)
        self.offline["per_seed"][0]["frame_command_metrics"]["accuracy"] = .7
        with self.assertRaisesRegex(ValueError, "confusion counts"):
            analysis.analyze_rows(self.protocol, self.rows, self.offline)

    def test_offline_panel_missing_or_duplicate_blocks(self):
        for records in (self.offline["per_seed"][:-1], self.offline["per_seed"] + [self.offline["per_seed"][0]]):
            bad = {**self.offline, "per_seed": records}
            with self.assertRaises(ValueError):
                analysis.analyze_rows(self.protocol, self.rows, bad)

    def test_pairing_direction_can_be_reversed_without_selection(self):
        # Direct synthetic paired rows: candidate benefits remain positive.
        reference = {seed: {"success": seed != analysis.SEEDS[0]} for seed in analysis.SEEDS}
        candidate = {seed: {"success": True} for seed in analysis.SEEDS}
        table, members = analysis.transition_table(reference, candidate)
        self.assertEqual(table.candidate_only, 1)
        self.assertEqual(table.reference_only, 0)
        self.assertEqual(table.estimate, 1/30)
        self.assertEqual(members["candidate_only"], [analysis.SEEDS[0]])

    def test_ungated_active_failure_has_started_not_unobserved_mask(self):
        row = {"decisions": [], "completed_steps": [1, 2, 7], "failure_step": {"id": 3}}
        mask = analysis.runner.execution_mask(row)
        self.assertEqual(mask["3"], "EXECUTION_STARTED_NOT_COMPLETED")
        self.assertEqual(mask["4"], "UNOBSERVED")
        self.assertIn(mask["3"], analysis.DISPOSITIONS)


class IOContractTests(unittest.TestCase):
    def synthetic_input_context(self):
        protocol, rows, offline = fixture()
        root = analysis.runner.ROOT
        fingerprint = {"protocol_sha256": digest("protocol"), "source_sha256": {}, "scene_sha256": digest("scene")}
        authority = {"execution_commit": "1"*40, "research_main_before_execution": "1"*40}
        entries, documents, hashes = [], {}, {}
        indexed = {(row["seed"], row["variant"]): row for row in rows}
        for seed, variant in analysis.runner.schedule():
            path = analysis.runner.paths_for(protocol, seed, variant)[0]
            hashes[str(path)] = digest(str(path))
            entries.append({"seed": seed, "variant": variant, "path": str(path.relative_to(root)), "sha256": hashes[str(path)]})
            documents[str(path)] = {"schema_version": "mise.research.five-checkpoint-contrast-episode.v1", "fingerprint": fingerprint,
                                     "authority": authority, "completed_at": "synthetic-time", "result": indexed[seed, variant]}
        study = {"schema_version": "mise.research.five-checkpoint-contrast-study.v1", "status": "COMPLETE",
                 "study_id": protocol["study_id"], "fingerprint": fingerprint, "launch": {"fingerprint": fingerprint, "authority": authority},
                 "population": protocol["population"], "variants": protocol["variants"], "completed_at": "synthetic-time", "episodes": entries}
        documents[str(root / protocol["outputs"]["study"])] = study
        hashes[str(root / protocol["outputs"]["study"])] = digest("study")
        documents[str(root / protocol["offline_strong_reference"]["path"])] = offline
        hashes[str(root / protocol["offline_strong_reference"]["path"])] = protocol["offline_strong_reference"]["sha256"]
        return protocol, rows, offline, fingerprint, documents, hashes, indexed, study

    def load_mocked(self, fixture_data):
        protocol, rows, offline, fingerprint, documents, hashes, indexed, study = fixture_data
        def read_text(path, *args, **kwargs):
            return json.dumps(documents[str(path)])
        with mock.patch.object(Path, "read_text", new=read_text), \
             mock.patch.object(analysis.runner, "fingerprint", return_value=fingerprint), \
             mock.patch.object(analysis.runner, "sha", side_effect=lambda path: hashes[str(path)]), \
             mock.patch.object(analysis.runner, "read_complete", side_effect=lambda p, seed, variant: indexed[seed, variant]):
            return analysis.load_inputs(protocol)

    def test_input_chain_requires_all480_episode_hashes_and_offline_hash(self):
        context = self.synthetic_input_context()
        rows, offline, provenance = self.load_mocked(context)
        self.assertEqual(rows, context[1])
        self.assertEqual(offline, context[2])
        self.assertEqual(len(provenance["episode_hashes"]), 480)
        self.assertEqual(provenance["offline_strong_reference"], context[0]["offline_strong_reference"])

    def test_aggregate_missing_entry_blocks_input_loading(self):
        context = self.synthetic_input_context()
        context[-1]["episodes"].pop()
        with self.assertRaisesRegex(ValueError, "population/order"):
            self.load_mocked(context)

    def test_changed_episode_hash_blocks_input_loading(self):
        context = self.synthetic_input_context()
        path = str(analysis.runner.ROOT / context[-1]["episodes"][0]["path"])
        context[5][path] = digest("tampered")
        with self.assertRaisesRegex(ValueError, "path/hash"):
            self.load_mocked(context)

    def test_changed_offline_hash_blocks_input_loading(self):
        context = self.synthetic_input_context()
        path = str(analysis.runner.ROOT / context[0]["offline_strong_reference"]["path"])
        context[5][path] = digest("tampered")
        with self.assertRaisesRegex(ValueError, "offline strong-contrast artifact"):
            self.load_mocked(context)

    def test_changed_episode_authority_blocks_input_loading(self):
        context = self.synthetic_input_context()
        path = str(analysis.runner.ROOT / context[-1]["episodes"][0]["path"])
        context[4][path]["authority"] = {"execution_commit": "2"*40}
        with self.assertRaisesRegex(ValueError, "authority"):
            self.load_mocked(context)

    def test_existing_output_stops_before_input_read_or_write(self):
        protocol, _, _ = fixture()
        with mock.patch.object(analysis.runner, "read_protocol", return_value=protocol), \
             mock.patch.object(Path, "exists", return_value=True), \
             mock.patch.object(analysis, "load_inputs") as load, \
             mock.patch.object(analysis.runner, "dump_new") as write:
            with self.assertRaises(FileExistsError):
                analysis.analyze()
        load.assert_not_called()
        write.assert_not_called()

    def test_both_outputs_exclusive_and_only_after_complete_pure_analysis(self):
        protocol, rows, offline = fixture()
        with mock.patch.object(analysis.runner, "read_protocol", return_value=protocol), \
             mock.patch.object(Path, "exists", return_value=False), \
             mock.patch.object(analysis.runner, "require_pushed") as pushed, \
             mock.patch.object(analysis, "load_inputs", return_value=(rows, offline, {"synthetic": True})), \
             mock.patch.object(analysis, "validate_visualization", return_value={"passed": True, "synthetic": True}) as visuals, \
             mock.patch.object(analysis.runner, "dump_new") as write:
            result = analysis.analyze()
        pushed.assert_called_once_with(protocol)
        self.assertEqual(write.call_count, 2)
        self.assertEqual(result["completeness"]["completed_episodes"], 480)
        self.assertEqual(write.call_args_list[0].args[0], analysis.runner.ROOT / protocol["outputs"]["analysis"])
        visuals.assert_called_once_with(protocol, rows, analysis.runner.ROOT)
        self.assertEqual(result["visualization"], {"passed": True, "synthetic": True})

    def test_visual_evidence_failure_never_writes_either_output(self):
        protocol, rows, offline = fixture()
        with mock.patch.object(analysis.runner, "read_protocol", return_value=protocol), \
             mock.patch.object(Path, "exists", return_value=False), \
             mock.patch.object(analysis.runner, "require_pushed"), \
             mock.patch.object(analysis, "load_inputs", return_value=(rows, offline, {})), \
             mock.patch.object(analysis, "validate_visualization", side_effect=ValueError("synthetic visual mismatch")), \
             mock.patch.object(analysis.runner, "dump_new") as write:
            with self.assertRaisesRegex(ValueError, "visual mismatch"):
                analysis.analyze()
        write.assert_not_called()

    def test_incomplete_population_never_writes(self):
        protocol, rows, offline = fixture()
        with mock.patch.object(analysis.runner, "read_protocol", return_value=protocol), \
             mock.patch.object(Path, "exists", return_value=False), \
             mock.patch.object(analysis.runner, "require_pushed"), \
             mock.patch.object(analysis, "load_inputs", return_value=(rows[:-1], offline, {})), \
             mock.patch.object(analysis.runner, "dump_new") as write:
            with self.assertRaisesRegex(ValueError, "480"):
                analysis.analyze()
        write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
