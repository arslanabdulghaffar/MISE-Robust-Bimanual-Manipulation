"""Pure source-14128 recovery evidence regressions; no scientific execution.

All fixture files are temporary SYNTHETIC metadata, solid RGB images, and opaque
non-pickle bytes. No real source, model, checkpoint or simulator is opened.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_recovery_evidence as evidence

AUTH = evidence.AUTHORITY
REVIEW = "71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2"


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def synthetic_fixture(root):
    """Create one complete, four-GENERATED, explicitly synthetic test fixture."""
    from PIL import Image

    root = Path(root)
    source = evidence.SOURCE

    def raw_file(name, raw):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}

    def json_file(name, value):
        return raw_file(name, json_bytes(value))

    def png(name, color):
        image = Image.new("RGB", (256, 256), color)
        payload = io.BytesIO()
        image.save(payload, format="PNG")
        return {**raw_file(name, payload.getvalue()), "dimensions": [256, 256],
                "pixel_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
                "resized_sha256": hashlib.sha256(image.resize((128, 128), Image.Resampling.BILINEAR).tobytes()).hexdigest()}

    active = {"kind": "CLAIM", "sequence": 1, "assignment_id": "source_14128",
              "operation": evidence.OPERATION, "seed": 14128, "output": source,
              "authority_sha256": AUTH, "protocol_sha256": AUTH,
              "review_protocol_sha256": REVIEW, "no_retry": True,
              "fixture_purpose": "SYNTHETIC"}
    start = {"kind": "START", "sequence": 2, "assignment_id": "source_14128",
             "operation": evidence.OPERATION, "pid": 654321,
             "authority_sha256": AUTH, "protocol_sha256": AUTH,
             "review_protocol_sha256": REVIEW}
    json_file(evidence.LEDGER + "/000001.json", active)
    json_file(evidence.LEDGER + "/000002.json", start)
    active["started"] = start
    identity = {"seed": 14128, "mode": "scientific", "purpose": "SCIENTIFIC", "protocol_sha256": AUTH}
    claim = {**identity, "status": "ASSIGNED", "no_retry": True}
    started = {"seed": 14128, "pid": 654322, "purpose": "SCIENTIFIC"}
    rows, states, checks, closed = [], {}, [], ["source"]
    for boundary in (3, 5):
        snapshot = raw_file(source + f"/snapshot_B{boundary}.pkl.gz",
                            f"SYNTHETIC opaque bytes B{boundary}; NOT a gzip or pickle".encode())
        source_image = png(source + f"/source_B{boundary}.png", (boundary, 11, 22))
        before = {"control_step": boundary * 100, "time": float(boundary),
                  "controller_sha256": "c" * 64, "environment_rng_sha256": "d" * 64,
                  "completed_steps": list(range(1, boundary)), "active_step": boundary}
        ticks = 45 if boundary == 3 else 15
        for index, assignment in enumerate(("sham", "disturbance")):
            rid = hashlib.sha256(f"mise-D-v1/14128/{boundary}/{assignment}".encode()).hexdigest()[:24]
            native = png(source + f"/native_rgb/{rid}.png", (boundary, index, 55))
            original = [0.1] * 12
            action = list(original)
            if boundary == 5 and assignment == "disturbance":
                action[11] = .22
            force = -1. if boundary == 3 and assignment == "disturbance" else 0.
            after = {**copy.deepcopy(before), "control_step": before["control_step"] + ticks,
                     "time": before["time"] + ticks / 30.}
            row = {"record_id": rid, "source_seed": 14128, "split": "validation",
                   "source_trajectory": "D-source-14128", "snapshot_identity": snapshot["sha256"],
                   "descendant_identity": rid, "boundary": boundary, "assignment": assignment,
                   "generation_status": "GENERATED", "physical_validity": "VALID", "physical_truth": "VALID",
                   "fault_category": "valid", "failed_predicates": [], "truth_components": {},
                   "progress_target": boundary, "eligible_phase": boundary,
                   "completed_ids": list(range(1, boundary)), "legal_set": [boundary - 1, boundary],
                   "native_image": native["path"], "native_image_sha256": native["sha256"],
                   "decoded_rgb_sha256": native["pixel_sha256"], "resized_rgb_sha256": native["resized_sha256"],
                   "command": "Set the table.", "observability_category": "OBSERVABILITY_UNDETERMINED",
                   "annotation_complete": False, "monitor_decision": "RESERVED_FOR_LATER_AUTHORIZED_INFERENCE"}
            generation = {"boundary": boundary, "disturbed": assignment == "disturbance",
                          "force_ticks": 30 if boundary == 3 else 6, "settle_ticks": 15 if boundary == 3 else 9,
                          "external_force_reset": True, "controller_motion_action_unchanged": True,
                          "original_action": original, "action": action, "force_N": force,
                          "trace": [{} for _ in range(ticks)],
                          "actual_actuator_force_trace": [{"action": list(action), "drawer_force": force if tick < 30 else 0.}
                                                          for tick in range(ticks)],
                          "start_time": before["time"], "end_time": after["time"], "duration_s": ticks / 30.,
                          "after": {"status": "valid", "failed_predicates": [], "predicates": {}}}
            state = {"record": copy.deepcopy(row), "snapshot": copy.deepcopy(snapshot),
                     "source_image": copy.deepcopy(source_image), "source_state": copy.deepcopy(before),
                     "generation": generation, "state_at_authorization": after,
                     "validity_sealed_before_any_continuation": True}
            row["physical_record"] = json_file(source + f"/states/{rid}.json", state)
            states[rid] = state
            rows.append(row)
            checks.append({"record_id": rid, "boundary": boundary, "assignment": assignment,
                           "snapshot_state_equal": True, "native_rgb_equal": True, "actual_tick_contract_verified": True})
            closed.append(f"clone-B{boundary}-{assignment}")
    records = {"schema": "mise.D.boundary.records.v1", "source_seed": 14128, "split": "validation",
               "purpose": "SCIENTIFIC", "protocol_sha256": AUTH, "source_budget": 7500,
               "model_inference_calls": 0, "environment_close_completed_before_publication": True,
               "records": rows, "closed_sessions": closed, "operational_checks": checks}
    record_binding = json_file(source + "/records.json", records)
    completion = {**identity, "status": "COMPLETE", "environment_closed": True,
                  "scientific": True, "records": record_binding}
    completion_binding = json_file(source + "/completion.json", completion)
    parent = {"seed": 14128, "status": "GENERATED", "exit_code": 0, "worker_reaped": True,
              "completion_verified": True, "no_retry": True, "failure": None,
              "verified": {"completion_sha256": completion_binding["sha256"], "result": record_binding}}
    trace = [{"control_step": 0}, {"control_step": 750}]
    for name, value in (("claim", claim), ("started", started), ("parent_exit", parent), ("source_trace", trace)):
        json_file(source + f"/{name}.json", value)
    raw_file(source + "/stdout.log", b"")
    raw_file(source + "/stderr.log", b"")
    docs = {"claim": claim, "started": started, "completion": completion,
            "parent_exit": parent, "records": records, "states": states, "source_trace": trace}
    process = {"outer_pid": start["pid"], "outer_status": "CURRENTLY_NOT_RUNNING",
               "inner_worker_pid": started["pid"], "inner_status": "CURRENTLY_NOT_RUNNING",
               "no_task_workers": True, "task_worker_pids": []}
    return docs, active, process


class RecoveryEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-accounting-SYNTHETIC-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.docs, self.active, self.process = synthetic_fixture(self.root)
        # Every negative test starts from a independently passing fixture.
        self.assertEqual(self.validate()["generated_slots"], 4)

    def validate(self):
        return evidence.validate_documents(self.docs, self.active, AUTH, process_observations=self.process)

    def verify(self, **kwargs):
        with patch.object(evidence, "observe_processes", return_value=self.process):
            return evidence.verify_existing(self.root, self.active, AUTH, **kwargs)

    def assert_denied(self, function=None):
        with self.assertRaisesRegex(PermissionError, "ACCOUNTING_RECOVERY_NOT_JUSTIFIED"):
            (function or self.validate)()

    def test_exact_14128_four_generated_synthetic_fixture_passes(self):
        report = self.verify()
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(len(report["inventory"]), 20)
        self.assertEqual(report["inner"]["native_images_verified"], 6)

    def test_negative01_other_source(self):
        self.active.update(seed=14129, assignment_id="source_14129")
        self.assert_denied()

    def test_negative02_train_source(self):
        self.active.update(seed=14001, assignment_id="source_14001", operation="D1_TRAIN_COLLECTION")
        self.assert_denied()

    def test_negative03_final_test_source(self):
        self.active.update(seed=14131, assignment_id="source_14131", operation="D1_FINAL_TEST_COLLECTION")
        self.assert_denied()

    def test_negative04_training_fit(self):
        self.active.update(operation="D1_TRAINING", assignment_id="fit_P0_42", cell="P0", fit_seed=42)
        self.assert_denied()

    def test_negative05_missing_start(self):
        del self.active["started"]
        self.assert_denied()

    def test_negative06_existing_normal_terminal(self):
        path = self.root / evidence.ASSIGNMENT / "parent_exit.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"fixture":"SYNTHETIC existing terminal"}')
        self.assert_denied(self.verify)

    def test_negative07_outer_pid_running(self):
        self.process["outer_status"] = "CURRENTLY_PRESENT"
        self.assert_denied()

    def test_negative08_missing_inner_completion(self):
        del self.docs["completion"]
        self.assert_denied()

    def test_negative09_environment_not_closed(self):
        for value in (False, None, 1, "true"):
            with self.subTest(value=value):
                self.docs["completion"]["environment_closed"] = value
                self.assert_denied()

    def test_negative10_inner_worker_not_reaped(self):
        self.docs["parent_exit"]["worker_reaped"] = False
        self.assert_denied()

    def test_negative11_inner_nonzero_exit(self):
        self.docs["parent_exit"]["exit_code"] = 1
        self.assert_denied()

    def test_negative12_incomplete_source_slots(self):
        self.docs["records"]["records"].pop()
        self.assert_denied()

    def test_negative13_wrong_authority(self):
        self.active["authority_sha256"] = "a" * 64
        self.assert_denied()

    def test_negative14_wrong_split(self):
        self.docs["records"]["split"] = "train"
        self.assert_denied()

    def test_negative15_wrong_scientific_source_seed(self):
        self.docs["records"]["source_seed"] = 14129
        self.assert_denied()

    def test_negative16_model_inference(self):
        self.docs["records"]["model_inference_calls"] = 1
        self.assert_denied()

    def test_negative17_altered_payload_hash(self):
        path = self.root / evidence.SOURCE / "snapshot_B3.pkl.gz"
        path.write_bytes(path.read_bytes() + b"SYNTHETIC tamper")
        self.assert_denied(self.verify)

    def test_negative18_duplicate_output_namespace(self):
        (self.root / "data/reviewer_round2_experiment_d_v1/duplicate_source_14128").mkdir()
        self.assert_denied(self.verify)

    def test_negative19_integrity_failure(self):
        self.docs["records"]["integrity_failures"] = ["SYNTHETIC violation"]
        self.assert_denied()

    def test_outer_unknown_never_fabricates_exit_reap_or_wall_time(self):
        report = self.verify()
        self.assertFalse(report["original_outer_terminal_record_present"])
        self.assertIsNone(report["original_outer_exit_code"])
        self.assertIsNone(report["original_outer_wall_seconds"])
        self.assertEqual(report["original_outer_exit_status"], evidence.UNKNOWN)
        self.assertEqual(report["original_outer_reap_status"], evidence.UNKNOWN)

    def test_verified_payloads_remain_byte_identical(self):
        before = evidence.inventory_source(self.root)
        report = self.verify(expected_inventory=before)
        self.assertEqual(before, report["inventory"])
        self.assertEqual(before, evidence.inventory_source(self.root))
        self.assertFalse((self.root / evidence.ASSIGNMENT / "parent_exit.json").exists())

    def test_changed_preexisting_inventory_rejected(self):
        inventory = evidence.inventory_source(self.root)
        inventory[0]["sha256"] = "0" * 64
        self.assert_denied(lambda: self.verify(expected_inventory=inventory))

    def test_file_added_to_scientific_directory_rejected(self):
        (self.root / evidence.SOURCE / "unexpected.json").write_bytes(b"{}")
        self.assert_denied(self.verify)

    def test_source_path_symlink_rejected(self):
        path = self.root / evidence.SOURCE / "stdout.log"
        path.unlink()
        path.symlink_to(self.root / evidence.SOURCE / "stderr.log")
        self.assert_denied(self.verify)

    def test_missing_referenced_branch_record_rejected(self):
        del self.docs["states"][self.docs["records"]["records"][0]["record_id"]]
        self.assert_denied()

    def test_wrong_source_budget_rejected(self):
        self.docs["records"]["source_budget"] = 7499
        self.assert_denied()

    def test_false_is_not_integer_zero_exit(self):
        self.docs["parent_exit"]["exit_code"] = False
        self.assert_denied()

    def test_false_is_not_integer_zero_inference(self):
        self.docs["records"]["model_inference_calls"] = False
        self.assert_denied()

    def test_inner_worker_still_present_rejected(self):
        self.process["inner_status"] = "CURRENTLY_PRESENT"
        self.assert_denied()

    def test_task_owned_child_still_present_rejected(self):
        self.process.update(no_task_workers=False, task_worker_pids=[654323])
        self.assert_denied()

    def test_completion_hash_mismatch_rejected(self):
        path = self.root / evidence.SOURCE / "completion.json"
        path.write_bytes(path.read_bytes() + b" ")
        self.assert_denied(self.verify)

    def test_duplicate_ledger_claim_rejected(self):
        path = self.root / evidence.LEDGER / "000003.json"
        path.write_bytes(json_bytes({k: v for k, v in self.active.items() if k != "started"}))
        self.assert_denied(self.verify)

    def test_existing_ledger_terminal_rejected(self):
        path = self.root / evidence.LEDGER / "000003.json"
        path.write_bytes(json_bytes({"kind": "TERMINAL", "assignment_id": "source_14128"}))
        self.assert_denied(self.verify)

    def test_failure_marker_file_rejected(self):
        (self.root / evidence.SOURCE / "failure.json").write_bytes(b'{"status":"INTEGRITY_FAILURE"}')
        self.assert_denied(self.verify)

    def test_future_continuation_directory_rejected(self):
        (self.root / evidence.SOURCE / "sealed_outcomes").mkdir()
        self.assert_denied(self.verify)

    def test_missing_native_file_rejected(self):
        row = self.docs["records"]["records"][0]
        (self.root / row["native_image"]).unlink()
        self.assert_denied(self.verify)

    def test_missing_snapshot_file_rejected(self):
        (self.root / evidence.SOURCE / "snapshot_B5.pkl.gz").unlink()
        self.assert_denied(self.verify)

    def test_B5_additive_target_rejected(self):
        row = next(r for r in self.docs["records"]["records"] if r["boundary"] == 5 and r["assignment"] == "disturbance")
        self.docs["states"][row["record_id"]]["generation"]["action"][11] = .32
        self.assert_denied()

    def test_mismatched_matched_branch_clock_rejected(self):
        row = self.docs["records"]["records"][0]
        self.docs["states"][row["record_id"]]["generation"]["end_time"] += .1
        self.assert_denied()

    def test_future_prediction_field_rejected(self):
        self.docs["records"]["records"][0]["prediction"] = 3
        self.assert_denied()

    def test_physical_label_rewrite_rejected(self):
        row = self.docs["records"]["records"][0]
        row.update(physical_validity="INVALID", physical_truth="INVALID")
        self.assert_denied()

    def test_no_new_execution_authority_in_evidence_report(self):
        report = self.verify()
        for name in ("models_or_simulators_loaded", "scientific_analysis_performed", "new_scientific_execution",
                     "scientific_output_regenerated", "source_rerun", "replacement_source_used"):
            self.assertIs(report[name], False)
        self.assertTrue(report["scientific_output_reused"])

    def test_replay_does_not_claim_current_process_observation(self):
        report = self.verify(check_processes=False)
        self.assertFalse(report["process_check_performed"])
        self.assertIsNone(report["process_state"])
        self.assertIsNone(report["outer_process_currently_running"])

    def overlay_metadata(self, **changes):
        document = {"schema": "mise.D.stage1.accounting-recovery-adoption.v1",
                    "kind": "ACCOUNTING_RECOVERY_ADOPTION", "assignment_id": "source_14128",
                    "operation": evidence.OPERATION, "seed": 14128,
                    "authority_sha256": AUTH, "protocol_sha256": AUTH,
                    "original_outer_terminal_record_present": False,
                    "original_outer_exit_code": None, "original_outer_exit_status": evidence.UNKNOWN,
                    "original_outer_reap_status": evidence.UNKNOWN, **changes}
        path = self.root / evidence.RECOVERY_METADATA / "adoption.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(json_bytes(document))
        return path

    def test_exact_overlay_metadata_preserves_all_scientific_bytes(self):
        # This is ONLY the evidence-reader namespace test, not valid adoption:
        # ledger/amendment authorization is tested by the separate ordering suite.
        before = evidence.inventory_source(self.root)
        self.overlay_metadata()
        report = self.verify(expected_inventory=before)
        self.assertEqual(report["inventory"], before)
        self.assertEqual(evidence.inventory_source(self.root), before)

    def test_overlay_cannot_fabricate_outer_zero_exit(self):
        self.overlay_metadata(original_outer_exit_code=0)
        self.assert_denied(self.verify)

    def test_overlay_wrong_seed_is_not_exempt(self):
        self.overlay_metadata(seed=14129)
        self.assert_denied(self.verify)

    def test_overlay_cannot_hide_additional_payload(self):
        self.overlay_metadata()
        (self.root / evidence.RECOVERY_METADATA / "snapshot.pkl.gz").write_bytes(b"SYNTHETIC forbidden payload")
        self.assert_denied(self.verify)

    def test_alternate_overlay_namespace_is_not_exempt(self):
        (self.root / evidence.LEDGER / "recovery_14128_v2").mkdir()
        self.assert_denied(self.verify)

    def test_stdout_integrity_marker_rejected(self):
        (self.root / evidence.SOURCE / "stdout.log").write_bytes(b"SYNTHETIC INTEGRITY_FAILURE")
        self.assert_denied(self.verify)

    def test_stderr_unauthorized_write_marker_rejected(self):
        (self.root / evidence.SOURCE / "stderr.log").write_bytes(b"SYNTHETIC Direct integration-state write")
        self.assert_denied(self.verify)

    def test_completed_source_cannot_be_relabelled_technical_missing(self):
        self.docs["records"]["records"][0]["generation_status"] = "TECHNICAL_MISSING"
        self.assert_denied()

    def test_recorded_source_rerun_is_rejected(self):
        self.docs["records"]["source_rerun"] = True
        self.assert_denied()

    def test_recovery_module_import_loads_no_native_or_model_modules(self):
        code = ("import sys\nfrom mise import reviewer_round2_d_stage1_recovery_evidence\n"
                "assert not any(n == 'torch' or n.startswith('torch.') or n == 'mujoco' "
                "or n.startswith('mujoco.') or n.startswith('mise.learning.') for n in sys.modules)\n"
                "print('PURE_IMPORT_ONLY')\n")
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "PURE_IMPORT_ONLY")


if __name__ == "__main__":
    unittest.main()
