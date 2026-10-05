"""Synthetic metadata only: no source images, simulator, models or outcomes run."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_final_provenance as final
from mise import reviewer_round2_d_stage1_annotations as annotations
from mise import reviewer_round2_d_stage1_annotations_v2 as v2


def descriptor(path, digest="a" * 64):
    return {"path": path, "sha256": digest, "bytes": 1}


def synthetic_bundle():
    sources, all_rows, outcome_rows = [], [], []
    for seed in final.FINAL_SEEDS:
        generated, initial, continuations, filenames = [], {}, [], []
        for boundary in (3, 5):
            for assignment in ("sham", "disturbance"):
                rid = hashlib.sha256(f"mise-D-v1/{seed}/{boundary}/{assignment}".encode()).hexdigest()[:24]
                root = f"{final.seals.DATA_ROOT}/sources/source_{seed}"
                row = {"record_id": rid, "source_seed": seed, "source_trajectory": f"D-source-{seed}",
                       "split": "final_test", "boundary": boundary, "assignment": assignment,
                       "generation_status": "GENERATED", "physical_validity": "INVALID", "physical_truth": "INVALID",
                       "failed_predicates": ["synthetic_frozen_predicate"], "snapshot_identity": hashlib.sha256(str(seed).encode()).hexdigest(),
                       "descendant_identity": rid, "native_image": root + f"/native_rgb/{rid}.png",
                       "native_image_sha256": hashlib.sha256(rid.encode()).hexdigest(), "decoded_rgb_sha256": hashlib.sha256((rid + "rgb").encode()).hexdigest(),
                       "physical_record": descriptor(root + f"/states/{rid}.json")}
                generated.append(row); all_rows.append(row)
                initial[rid] = {"record": {key: value for key, value in row.items() if key != "physical_record"},
                                "validity_sealed_before_any_continuation": True,
                                "state_at_authorization": {"control_step": 100, "time": 10.0, "recovery_attempts": 0}}
                trace = descriptor(root + f"/sealed_outcomes/{rid}_trace.json")
                continuation = {"status": "OBSERVED", "purpose": "SCIENTIFIC", "protocol_sha256": final.AUTHORITY_SHA,
                    "record_id": rid, "source_seed": seed, "boundary": boundary, "assignment": assignment,
                    "initial_validity": "INVALID", "failed_predicates": row["failed_predicates"], "used_for_validity_label": False,
                    "success": True, "controller_done": True, "independent_success": True,
                    "recovery_activated": True, "recovery_attempt_increment": 1, "control_step_increment": 20,
                    "simulation_time_increment": 2.0, "wall_seconds": 1.0,
                    "wall_time_scope": "continuation_only_not_worker_lifecycle", "termination_reason": "terminal",
                    "trace_artifact": trace, "outcome": {"success": True, "done": True, "independent_success": True,
                    "failure": None, "recovery_attempts": 1, "control_steps": 120, "time": 12.0,
                    "evaluation": {"synthetic_evaluator_metadata": True}}}
                continuations.append(continuation)
                outcome_rows.append({"record_id": rid, "source_seed": seed, "boundary": boundary, "assignment": assignment,
                                     "outcome": descriptor(root + f"/sealed_outcomes/{rid}.json"), "trace": trace})
                filenames += [rid + ".json", rid + "_trace.json"]
        sources.append({"seed": seed, "outer": {"seed": seed, "status": "GENERATED", "exit_code": 0,
                        "worker_reaped": True, "no_retry": True},
                        "inner_parent": {"seed": seed, "status": "GENERATED", "exit_code": 0, "worker_reaped": True,
                                         "completion_verified": True, "no_retry": True},
                        "completion": {"seed": seed, "status": "COMPLETE", "environment_closed": True},
                        "records": {"source_seed": seed, "split": "final_test", "source_budget": 7500,
                                    "model_inference_calls": 0, "environment_close_completed_before_publication": True, "records": generated},
                        "initial_states": initial, "continuations": continuations, "continuation_filenames": filenames})
    observation_root = final.seals.DATA_ROOT + "/manifests/final_test/"
    descriptors = {"manifest": descriptor(observation_root + "records.json"),
                   "audit": descriptor(observation_root + "seal_audit.json"),
                   "stage1_validation": descriptor(observation_root + "stage1_audit.json")}
    manifest = {"schema": "mise.D.boundary.records.v1", "purpose": "SCIENTIFIC", "partition": "final_test",
                "protocol_sha256": final.AUTHORITY_SHA, "sealed_outcomes_read": False, "model_inference_calls": 0,
                "assigned_source_seeds": list(final.FINAL_SEEDS), "assigned_slot_count": 200, "records": all_rows}
    packages, mapping = annotations.build_blind_packages(all_rows, secret=b"synthetic-final-test-metadata-only" * 2)
    mapping["purpose"] = "SCIENTIFIC"
    public = {}
    for name, package in packages.items():
        digest = annotations.digest(annotations.json_bytes(package))
        public[name] = {"manifest": package, "manifest_sha256": digest, "template": v2.template_document(package, digest),
                        "rubric": annotations.rubric_document(), "image_opaque_ids": sorted(row["opaque_id"] for row in package["records"])}
    history = {"registry_sha256": final.REGISTRY_SHA, "registry_freeze_commit": final.REGISTRY_FREEZE,
        "registry_remote_sequence": 472, "registry_remote_verified": True,
        "fit_order": [list(pair) for pair in final.seals.FIT_ORDER], "ordinary_completed_fit_count": 25, "original_reference_count": 5,
        "train_validation_seal_sha256": final.TV_HASHES.copy(), "recovery_amendment_sha256": final.AMENDMENT_SHA,
        "recovery_adoption_sha256": final.ADOPTION_SHA, "source_14128_status": "RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN",
        "source_14128_outer_exit_code": None, "source_14128_outer_exit_status": final.OUTER_UNKNOWN, "source_14128_outer_reap_status": final.OUTER_UNKNOWN,
        "checkpoint_payload_opens": 0, "historical_prefix_events": 472}
    accounting = {"schema": final.ACCOUNTING_SCHEMA, "status": "PASS", "assigned_source_seeds": list(final.FINAL_SEEDS),
        "ordinary_terminal_count": 50, "recovered_accounting_count": 0, "technical_missing_count": 0,
        "integrity_failure_count": 0, "unattempted_count": 0, "active_assignment": None, "generated_branch_count": 200,
        "continuation_count": 200, "duplicate_continuations": 0, "learned_gate_calls": 0, "model_inference_calls": 0,
        "forbidden_counts": dict.fromkeys(final.FORBIDDEN_COUNTERS, 0), "scientific_effect_analysis": False}
    return {"schema": final.BUNDLE_SCHEMA, "purpose": "SYNTHETIC_METADATA_ONLY", "authority_sha256": final.AUTHORITY_SHA,
        "review_protocol_sha256": final.authority.REVIEW_SHA256,
        "repository": {"head": final.BASE, "remote_head": final.BASE, "source_asset_bindings_verified": True}, "history": history,
        "source_order": list(final.FINAL_SEEDS), "active_assignment": None, "stopped": False, "sources": sources,
        "observation": {"manifest": manifest, "descriptors": descriptors,
            "audit": {"status": "PASS_FIXED_ASSIGNMENT_INTEGRITY", "all_assigned_slots_accounted": True, "sealed_outcomes_read": False,
                      "model_imports_or_inference": False, "manifest": descriptors["manifest"], "cross_split_identity_collisions": 0},
            "stage1": {"status": "PASS", "stage": "final_test", "manifest": descriptors["manifest"], "observation_audit": descriptors["audit"],
                       "assigned_sources": 50, "assigned_slots": 200, "cross_source_identity_collisions": 0, "cross_split_identity_collisions": 0,
                       "continuation_outcomes_read": False, "models_or_simulators_loaded": False}},
        "outcome": {"schema": "mise.D.stage1.continuation-outcome-seal.v1", "status": "PASS", "protocol_sha256": final.AUTHORITY_SHA,
            "authority_sha256": final.AUTHORITY_SHA, "observation_manifest": descriptors["manifest"], "observation_inputs_relabelled": False,
            "for_annotators": False, "model_predictions_consumed": False, "scientific_effect_analysis": False,
            "new_continuations_executed": False, "generated_branch_count": 200, "records": outcome_rows},
        "annotations": {"provenance": {"schema": "mise.D.stage1.blind-export.provenance.v1", "status": "PASS_BLINDED_OBSERVATION_EXPORT",
            "purpose": "SCIENTIFIC", "operation": "BLIND_ANNOTATION_EXPORT", "staffing_status": annotations.STAFFING,
            "annotator_ids": [], "human_annotations_performed": False, "continuation_outcomes_consumed": False,
            "scientific_effect_analysis_performed": False, "model_inference_calls": 0,
            "inputs": {"authority_sha256": final.AUTHORITY_SHA, "review_protocol_sha256": final.authority.REVIEW_SHA256,
                       "continuation_outcome_seal_read_or_hashed": False,
                       "observation_inputs": [descriptors[key] for key in ("stage1_validation", "audit", "manifest")]}},
            "private_map": mapping, "packages": public, "private_directory_mode": "0700",
            "private_file_modes": {"private-map.json": "0600", "export_provenance.json": "0600"}},
        "forbidden_work": {"counts": dict.fromkeys(final.FORBIDDEN_COUNTERS, 0), "artifacts": [], "manuscript_changes": []}, "accounting": accounting}


class SyntheticFinalState(unittest.TestCase):
    def setUp(self): self.bundle = synthetic_bundle()

    def verify(self): return final.validate_final_documents(self.bundle, synthetic=True)

    def test_complete_synthetic_metadata_passes(self):
        report = self.verify()
        self.assertEqual(report["status"], "PASS_SYNTHETIC_FINAL_STATE")
        self.assertEqual(report["checks"], dict.fromkeys("ABCDEFGH", "PASS"))
        self.assertEqual(report["continuation_count"], 200)

    def test_49_sources_fail(self):
        self.bundle["sources"].pop()
        with self.assertRaises(ValueError): self.verify()

    def test_capacity_source_fails(self):
        self.bundle["sources"][-1]["seed"] = 14181
        with self.assertRaises(ValueError): self.verify()

    def test_source_reordering_fails(self):
        self.bundle["source_order"][0:2] = reversed(self.bundle["source_order"][0:2])
        with self.assertRaises(ValueError): self.verify()

    def test_duplicate_source_fails(self):
        self.bundle["sources"][-1] = self.bundle["sources"][0]
        with self.assertRaises(ValueError): self.verify()

    def test_duplicate_continuation_fails(self):
        self.bundle["sources"][0]["continuations"].append(self.bundle["sources"][0]["continuations"][0])
        with self.assertRaises(ValueError): self.verify()

    def test_missing_required_continuation_fails(self):
        self.bundle["sources"][0]["continuations"].pop()
        with self.assertRaises(ValueError): self.verify()

    def test_extra_saved_continuation_fails(self):
        self.bundle["sources"][0]["continuation_filenames"].append("replay.json")
        with self.assertRaises(ValueError): self.verify()

    def test_learned_gate_call_fails(self):
        self.bundle["sources"][0]["continuations"][0]["learned_gate_calls"] = 1
        with self.assertRaises(ValueError): self.verify()

    def test_scientific_inference_call_fails(self):
        self.bundle["sources"][0]["records"]["model_inference_calls"] = 1
        with self.assertRaises(ValueError): self.verify()

    def test_observation_outcome_leak_fails(self):
        self.bundle["observation"]["manifest"]["outcome"] = {"success": True}
        with self.assertRaises((ValueError, PermissionError)): self.verify()

    def test_exporter_outcome_consumption_fails(self):
        self.bundle["annotations"]["provenance"]["continuation_outcomes_consumed"] = True
        with self.assertRaises(ValueError): self.verify()

    def test_exporter_even_hashing_outcome_fails(self):
        self.bundle["annotations"]["provenance"]["inputs"]["continuation_outcome_seal_read_or_hashed"] = True
        with self.assertRaises(ValueError): self.verify()

    def test_answered_placeholder_cannot_masquerade_as_blank(self):
        self.bundle["annotations"]["packages"]["annotator_1"]["template"]["records"][0]["category"] = "OBSERVABILITY_UNDETERMINED"
        with self.assertRaises((ValueError, PermissionError)): self.verify()

    def test_uncertain_cue_is_not_null(self):
        self.bundle["annotations"]["packages"]["annotator_1"]["template"]["records"][0]["cue"] = "uncertain"
        with self.assertRaises((ValueError, PermissionError)): self.verify()

    def test_public_private_identity_leak_fails(self):
        self.bundle["annotations"]["packages"]["annotator_1"]["manifest"]["records"][0]["source_seed"] = 14131
        with self.assertRaises((ValueError, PermissionError)): self.verify()

    def test_fabricated_rater_fails(self):
        self.bundle["annotations"]["packages"]["annotator_1"]["template"]["rater_id"] = "fabricated-person"
        with self.assertRaises((ValueError, PermissionError)): self.verify()

    def test_fabricated_staffing_fails(self):
        self.bundle["annotations"]["provenance"]["annotator_ids"] = ["fabricated-person"]
        with self.assertRaises(ValueError): self.verify()

    def test_effect_artifact_fails(self):
        self.bundle["forbidden_work"]["artifacts"] = ["artifacts/research/reviewer_round2_experiment_d_v1/analysis/effects.json"]
        with self.assertRaises(ValueError): self.verify()

    def test_forbidden_counter_fails(self):
        self.bundle["forbidden_work"]["counts"]["d2_scientific_closed_loop"] = 1
        with self.assertRaises(ValueError): self.verify()

    def test_manuscript_revision_fails(self):
        self.bundle["forbidden_work"]["manuscript_changes"] = ["paper/manuscript.md"]
        with self.assertRaises(ValueError): self.verify()

    def test_later_success_never_relabels_initial_invalidity(self):
        self.assertEqual(self.bundle["sources"][0]["continuations"][0]["success"], True)
        self.verify()
        self.bundle["sources"][0]["continuations"][0]["initial_validity"] = "VALID"
        with self.assertRaises(ValueError): self.verify()

    def test_changed_failed_predicates_fail(self):
        self.bundle["sources"][0]["continuations"][0]["failed_predicates"] = []
        with self.assertRaises(ValueError): self.verify()

    def test_increment_mismatch_fails(self):
        self.bundle["sources"][0]["continuations"][0]["control_step_increment"] = 21
        with self.assertRaises(ValueError): self.verify()

    def test_missing_independent_evaluator_fails(self):
        self.bundle["sources"][0]["continuations"][0]["outcome"]["evaluation"] = None
        with self.assertRaises(ValueError): self.verify()

    def test_environment_close_failure_fails(self):
        self.bundle["sources"][0]["completion"]["environment_closed"] = False
        with self.assertRaises(ValueError): self.verify()

    def test_original_14128_remains_unknown(self):
        self.bundle["history"]["source_14128_outer_exit_code"] = 0
        with self.assertRaises(ValueError): self.verify()

    def test_checkpoint_payload_open_fails(self):
        self.bundle["history"]["checkpoint_payload_opens"] = 1
        with self.assertRaises(ValueError): self.verify()

    def test_registry_identity_change_fails(self):
        self.bundle["history"]["registry_sha256"] = "b" * 64
        with self.assertRaises(ValueError): self.verify()

    def test_registry_remote_event_change_fails(self):
        self.bundle["history"]["registry_remote_sequence"] = 471
        with self.assertRaises(ValueError): self.verify()

    def test_missing_fit_fails(self):
        self.bundle["history"]["fit_order"].pop()
        with self.assertRaises(ValueError): self.verify()

    def test_missing_original_reference_fails(self):
        self.bundle["history"]["original_reference_count"] = 4
        with self.assertRaises(ValueError): self.verify()

    def test_wrong_authority_fails(self):
        self.bundle["authority_sha256"] = "b" * 64
        with self.assertRaises(ValueError): self.verify()

    def test_bad_private_permissions_fail(self):
        self.bundle["annotations"]["private_file_modes"]["private-map.json"] = "0644"
        with self.assertRaises(ValueError): self.verify()

    def test_private_map_scientific_identity_mismatch_fails(self):
        self.bundle["annotations"]["private_map"]["records"][0]["source_seed"] = 14180
        with self.assertRaises(ValueError): self.verify()

    def test_rubric_changed_fails(self):
        self.bundle["annotations"]["packages"]["annotator_1"]["rubric"]["categories"].append("NEW_CATEGORY")
        with self.assertRaises(ValueError): self.verify()

    def test_outcome_seal_missing_branch_fails(self):
        self.bundle["outcome"]["records"].pop()
        with self.assertRaises(ValueError): self.verify()

    def test_outcome_seal_different_branch_fails(self):
        self.bundle["outcome"]["records"][0]["source_seed"] = 14180
        with self.assertRaises(ValueError): self.verify()

    def test_accounting_cannot_fabricate_completeness(self):
        self.bundle["accounting"]["continuation_count"] = 199
        with self.assertRaises(ValueError): self.verify()

    def test_explicit_synthetic_flag_required(self):
        with self.assertRaises(ValueError): final.validate_final_documents(self.bundle, synthetic=False)

    def test_reports_no_private_id_mapping(self):
        report = self.verify()
        serialized = json.dumps(report)
        self.assertNotIn(self.bundle["annotations"]["private_map"]["records"][0]["opaque_id"], serialized)
        self.assertNotIn("native_image", serialized)


class ProductionBoundary(unittest.TestCase):
    def test_complete_state_rechecks_committed_interfaces_before_scientific_reads(self):
        from mise import reviewer_round2_d_stage1_final_test_replay as replay
        from mise import reviewer_round2_d_stage1_final_test_runtime as runtime
        state = {"final_test": dict.fromkeys(final.FINAL_SEEDS), "final_seal": {"synthetic": True}, "export": {"synthetic": True}}
        with patch.object(replay, "load_state", return_value=state), patch.object(replay, "validate_stage_order"), \
             patch.object(runtime, "read_manifest", side_effect=RuntimeError("verified-interface-sentinel")) as checked, \
             patch.object(final.authority, "read_authority", side_effect=AssertionError("too early")), \
             patch.object(final, "_load_sources", side_effect=AssertionError("scientific read")):
            with self.assertRaisesRegex(RuntimeError, "verified-interface-sentinel"):
                final.verify_final_state(publish=False)
            checked.assert_called_once_with(root=final.ROOT.resolve(), require_committed=True)

    def test_current_incomplete_state_fails_before_final_scientific_reads(self):
        from mise import reviewer_round2_d_stage1_final_test_replay as replay
        state = {"stopped": False, "active": None, "final_test": {}, "final_seal": None, "export": None,
                 "registry_remote": {"sequence": 472, "remote_verification_commit": final.REGISTRY_FREEZE},
                 "registry": {"model_count": 25, "original_reference_count": 5},
                 "fits": [{"cell": cell, "fit_seed": seed} for cell, seed in final.seals.FIT_ORDER]}
        with patch.object(replay, "load_state", return_value=state), patch.object(final.authority, "read_authority", side_effect=AssertionError("too late")), \
             patch.object(final, "_load_sources", side_effect=AssertionError("scientific source read")):
            with self.assertRaisesRegex(PermissionError, "completed seal/export"):
                final.verify_final_state(publish=False)

    def test_live_payload_helpers_refuse_checkpoints_before_open(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("checkpoint.pt", "checkpoint.onnx", "checkpoint.bin", "checkpoint.safetensors", "artifacts/models/untrusted.json"):
                with self.subTest(name=name), self.assertRaises(ValueError): final._json(descriptor(name), root)
                with self.subTest(name=name), self.assertRaises(ValueError): final._describe(root / name, root)

    def test_synthetic_root_cannot_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "Synthetic roots"):
                final.verify_final_state(root=Path(temporary), publish=True)

    def test_pure_validation_does_not_import_models_or_simulator(self):
        final.validate_final_documents(synthetic_bundle(), synthetic=True)
        for name in ("torch", "torchvision", "mujoco", "mise.learning.reviewer_round2_d_models"):
            self.assertNotIn(name, sys.modules)

    def test_forbidden_effect_artifact_detected_by_readonly_scan(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / final.authority.RESULTS / "analysis"
            target.mkdir(parents=True)
            with (target / "effect.json").open("x") as stream: stream.write("{}")
            with patch.object(final, "_git", return_value=b""):
                self.assertTrue(final._scan_forbidden(root)["artifacts"])

    def test_capacity_directory_without_ledger_claim_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / final.seals.DATA_ROOT / "sources/source_14181").mkdir(parents=True)
            with patch.object(final, "_git", return_value=b""):
                self.assertTrue(final._scan_forbidden(root)["artifacts"])

    def test_direct_prediction_artifact_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / final.authority.RESULTS
            target.mkdir(parents=True)
            with (target / "d1_predictions.json").open("x") as stream: stream.write("{}")
            with patch.object(final, "_git", return_value=b""):
                self.assertTrue(final._scan_forbidden(root)["artifacts"])

    def test_untracked_manuscript_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            def git(root, *args): return b"paper/untracked-draft.md\n" if args[0] == "ls-files" else b""
            with patch.object(final, "_git", side_effect=git):
                self.assertEqual(final._scan_forbidden(Path(temporary))["manuscript_changes"], ["paper/untracked-draft.md"])

    def test_exact_remote_metadata_and_live_head_are_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            item = final.ledger.write_new(root / "metadata.json", {"synthetic": True}, root=root)
            raw = (root / "metadata.json").read_bytes()
            calls = []
            def git(root, *args):
                calls.append(args)
                if args[:1] == ("rev-parse",): return (final.BASE + "\n").encode()
                if args[:1] == ("ls-remote",): return (final.BASE + "\trefs/heads/main\n").encode()
                if args[:1] == ("show",): return raw
                raise AssertionError(args)
            with patch.object(final, "_git", side_effect=git):
                report = final._verify_remote_documents([item, item], root=root, head=final.BASE)
            self.assertEqual(len(report), 1)
            self.assertTrue(report[0]["verification"]["exact_bytes_verified"])
            self.assertEqual(sum(call[0] == "ls-remote" for call in calls), 2)

    def test_uncommitted_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            item = final.ledger.write_new(root / "metadata.json", {"synthetic": True}, root=root)
            def git(root, *args):
                if args[:1] == ("rev-parse",): return (final.BASE + "\n").encode()
                if args[:1] == ("ls-remote",): return (final.BASE + "\trefs/heads/main\n").encode()
                if args[:1] == ("show",): return b"different committed bytes"
                raise AssertionError(args)
            with patch.object(final, "_git", side_effect=git), self.assertRaisesRegex(ValueError, "not exactly committed"):
                final._verify_remote_documents([item], root=root, head=final.BASE)

    def test_remote_payload_path_denied_before_file_hashing(self):
        def git(root, *args):
            if args[:1] == ("rev-parse",): return (final.BASE + "\n").encode()
            if args[:1] == ("ls-remote",): return (final.BASE + "\trefs/heads/main\n").encode()
            raise AssertionError(args)
        with patch.object(final, "_git", side_effect=git), patch.object(final.ledger, "verify_descriptor", side_effect=AssertionError("payload open")):
            with self.assertRaisesRegex(ValueError, "model payload"):
                final._verify_remote_documents([descriptor("checkpoint.pt")], root=Path("/unused"), head=final.BASE)


if __name__ == "__main__": unittest.main()
