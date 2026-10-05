"""Focused pure saved-witness regressions; every payload is synthetic/temp-only."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from mise import reviewer_round2_d_stage1_recovery_evidence as evidence

_spec = importlib.util.spec_from_file_location("mise_synthetic_recovery_fixture",
    Path(__file__).with_name("test_reviewer_round2_d_stage1_accounting_recovery_v1.py"))
_fixtures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixtures)
synthetic_fixture = _fixtures.synthetic_fixture


class SavedWitnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-witness-SYNTHETIC-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.documents, self.active, self.process = synthetic_fixture(self.root)
        self.assertEqual(self.validate()["generated_slots"], 4)

    def validate(self):
        return evidence.validate_documents(self.documents, self.active, evidence.AUTHORITY,
                                           process_observations=self.process)

    def state(self, boundary=3, assignment="sham"):
        row = next(r for r in self.documents["records"]["records"] if r["boundary"] == boundary and r["assignment"] == assignment)
        return self.documents["states"][row["record_id"]]

    def denied(self):
        with self.assertRaisesRegex(PermissionError, "ACCOUNTING_RECOVERY_NOT_JUSTIFIED"):
            self.validate()

    def test_b5_disturbance_is_absolute_point22_not_increment(self):
        state = self.state(5, "disturbance")
        state["generation"]["action"][11] = state["generation"]["original_action"][11] + .22
        self.denied()

    def test_b3_saved_motor_action_cannot_change(self):
        self.state()["generation"]["action"][0] += .1
        self.denied()

    def test_actual_actuator_vector_must_match_every_tick(self):
        self.state()["generation"]["actual_actuator_force_trace"][17]["action"][1] += .1
        self.denied()

    def test_b3_force_must_stop_after_tick30(self):
        self.state(3, "disturbance")["generation"]["actual_actuator_force_trace"][30]["drawer_force"] = -1.
        self.denied()

    def test_actual_tick_count_required(self):
        self.state()["generation"]["actual_actuator_force_trace"].pop()
        self.denied()

    def test_saved_trace_tick_count_required(self):
        self.state(5)["generation"]["trace"].pop()
        self.denied()

    def test_force_reset_witness_cannot_be_false(self):
        self.state()["generation"]["external_force_reset"] = False
        self.denied()

    def test_controller_action_preservation_witness_cannot_be_false(self):
        self.state()["generation"]["controller_motion_action_unchanged"] = False
        self.denied()

    def test_intervention_controller_state_cannot_change(self):
        self.state()["state_at_authorization"]["controller_sha256"] = "e" * 64
        self.denied()

    def test_intervention_environment_rng_cannot_change(self):
        self.state()["state_at_authorization"]["environment_rng_sha256"] = "e" * 64
        self.denied()

    def test_nonfinite_actuator_rejected(self):
        self.state()["generation"]["original_action"][0] = float("nan")
        self.denied()

    def test_control_clock_increment_frozen(self):
        self.state()["state_at_authorization"]["control_step"] += 1
        self.denied()

    def test_generation_clock_bound_to_source(self):
        self.state()["generation"]["start_time"] += .1
        self.denied()

    def test_matched_branches_share_source_state(self):
        state = self.state(3, "disturbance")
        state["source_state"]["controller_sha256"] = "e" * 64
        state["state_at_authorization"]["controller_sha256"] = "e" * 64
        self.denied()

    def test_matched_branches_share_source_image(self):
        self.state(3, "disturbance")["source_image"]["pixel_sha256"] = "e" * 64
        self.denied()

    def test_duplicate_operational_witness_rejected(self):
        self.documents["records"]["operational_checks"].append(copy.deepcopy(self.documents["records"]["operational_checks"][0]))
        self.denied()

    def test_saved_rgb_restore_witness_required(self):
        self.documents["records"]["operational_checks"][0]["native_rgb_equal"] = False
        self.denied()

    def test_truth_is_transcription_not_recomputed_or_relabelled(self):
        self.state()["generation"]["after"]["status"] = "invalid_target_loss"
        self.denied()

    def test_future_model_prediction_field_rejected(self):
        self.documents["records"]["records"][0]["prediction"] = 3
        self.denied()

    def test_source_trace_cannot_exceed_frozen_budget(self):
        self.documents["source_trace"][-1]["control_step"] = 7501
        self.denied()

    def test_source_trace_cannot_reverse_control_clock(self):
        self.documents["source_trace"] = [{"control_step": 10}, {"control_step": 9}]
        self.denied()

    def test_boolean_is_not_integer_zero_inference(self):
        self.documents["records"]["model_inference_calls"] = False
        self.denied()

    def overlay(self):
        folder = self.root / evidence.RECOVERY_METADATA
        folder.mkdir(parents=True)
        document = {"schema": "mise.D.stage1.accounting-recovery-adoption.v1",
                    "kind": "ACCOUNTING_RECOVERY_ADOPTION", "assignment_id": "source_14128",
                    "operation": evidence.OPERATION, "seed": 14128,
                    "authority_sha256": evidence.AUTHORITY, "protocol_sha256": evidence.AUTHORITY,
                    "original_outer_terminal_record_present": False, "original_outer_exit_code": None,
                    "original_outer_exit_status": evidence.UNKNOWN, "original_outer_reap_status": evidence.UNKNOWN}
        (folder / "adoption.json").write_text(json.dumps(document))
        return folder

    def test_exact_overlay_metadata_allowed_without_touching_science(self):
        before = evidence.inventory_source(self.root)
        self.overlay()
        evidence.verify_no_duplicate_namespace(self.root)
        self.assertEqual(before, evidence.inventory_source(self.root))

    def test_overlay_extra_file_rejected(self):
        (self.overlay() / "records.json").write_text('{}')
        with self.assertRaises(PermissionError):
            evidence.verify_no_duplicate_namespace(self.root)

    def test_overlay_extra_subdirectory_rejected(self):
        (self.overlay() / "scientific_payload").mkdir()
        with self.assertRaises(PermissionError):
            evidence.verify_no_duplicate_namespace(self.root)

    def test_overlay_wrong_filename_rejected(self):
        folder = self.overlay()
        (folder / "adoption.json").rename(folder / "adoption_copy.json")
        with self.assertRaises(PermissionError):
            evidence.verify_no_duplicate_namespace(self.root)

    def test_other_seed_metadata_directory_not_exempt(self):
        self.overlay().rename(self.root / evidence.LEDGER / "recovery_14128_v2")
        with self.assertRaises(PermissionError):
            evidence.verify_no_duplicate_namespace(self.root)


if __name__ == "__main__":
    unittest.main()
