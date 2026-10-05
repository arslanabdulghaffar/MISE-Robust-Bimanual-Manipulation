"""Pure/synthetic preflight tests: no live audit, CUDA query, model or simulator."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import preflight_reviewer_round2_d_stage1_training as preflight
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery


def state_fixture():
    return {"state": {"events": 393, "last_sha256": preflight.REMOTE_SHA,
        "active": None, "stopped": False,
        "train": {s: {"status": "GENERATED"} for s in range(14001, 14101)},
        "validation": {**{s: {"status": "GENERATED"} for s in range(14101, 14131)},
            14128: {"status": recovery.RECOVERED, "terminal_accounting": recovery.SATISFIED,
                "original_outer_exit_code": None, "original_outer_exit_status": recovery.UNKNOWN,
                "original_outer_reap_status": recovery.UNKNOWN}},
        "claims": {key: {} for key in preflight.EXPECTED_SOURCES | {"train_validation_seal"}},
        "tv_seal": copy.deepcopy(preflight.SEALS),
        "tv_remote": {"sequence": 393, "kind": "REMOTE", "target": "tv_seal",
            "remote_verification_commit": preflight.FREEZE_COMMIT,
            "accounting_recovery_sha256": preflight.ADOPTION_SHA},
        "fits": [], "final_test": {}},
        "source_names": set(preflight.EXPECTED_SOURCES), "model_namespace_empty": True,
        "registry_absent": True, "free_bytes": preflight.MIN_FREE_BYTES, "processes": []}


def hardware_fixture():
    return {"cuda_available": True, "bf16_supported": True,
            "device_name": "SYNTHETIC_GPU_NOT_QUERIED", "total_memory_bytes": 1024,
            "model_instantiated": False, "weights_loaded": False}


def source_fixture():
    return {"source_file_bindings": [{"source_seed": seed,
        "split": "train" if seed <= 14100 else "validation",
        "files": [{"path": f"{preflight.DATA}/sources/source_{seed}/synthetic_{index}.bin",
                   "sha256": "0" * 64, "bytes": 1} for index in range(17)]}
        for seed in range(14001, 14131)]}


def boundary_fixture():
    rows = []
    for seed in range(14001, 14131):
        for phase in (3, 5):
            for arm in ("sham", "disturbance"):
                identity = f"SYNTHETIC_{seed}_{phase}_{arm}"
                digest = hashlib.sha256(identity.encode()).hexdigest()
                rows.append({"record_id": identity, "split": "train" if seed <= 14100 else "validation",
                    "source_seed": seed, "source_trajectory": f"synthetic_trajectory_{seed}",
                    "snapshot_identity": f"synthetic_snapshot_{seed}_{phase}", "descendant_identity": identity,
                    "boundary": phase, "assignment": arm, "native_image": f"synthetic/{identity}.png",
                    "native_image_sha256": digest, "decoded_rgb_sha256": digest,
                    "progress_target": phase, "eligible_phase": phase, "completed_ids": [phase - 1],
                    "physical_validity": "VALID" if arm == "sham" else "INVALID", "generation_status": "GENERATED"})
    return {"records": rows, "common_excluded_record_ids": []}


class TrainingPreflightStateTests(unittest.TestCase):
    def test_exact_accepted_state_passes_without_execution_permit(self):
        result = preflight.validate_initial_state(**state_fixture())
        self.assertEqual(result["train_ordinary_terminal_count"], 100)
        self.assertEqual(result["validation_ordinary_terminal_count"], 29)
        self.assertEqual(result["validation_recovered_accounting_count"], 1)
        self.assertFalse(result["execution_permit"])

    def test_different_ledger_head_or_count_rejected(self):
        for key, value in (("events", 394), ("last_sha256", "0" * 64)):
            with self.subTest(key=key):
                f = state_fixture(); f["state"][key] = value
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_active_or_stopped_rejected(self):
        for key, value in (("active", {"assignment_id": "fit"}), ("stopped", True)):
            with self.subTest(key=key):
                f = state_fixture(); f["state"][key] = value
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_missing_or_failed_population_rejected(self):
        for split, seed in (("train", 14001), ("validation", 14129)):
            with self.subTest(split=split):
                f = state_fixture(); del f["state"][split][seed]
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)
                f = state_fixture(); f["state"][split][seed]["status"] = "TECHNICAL_MISSING"
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_fabricated_recovery_fields_rejected(self):
        changes = {"status": "GENERATED", "terminal_accounting": "ORDINARY",
                   "original_outer_exit_code": 0, "original_outer_exit_status": "COMPLETE",
                   "original_outer_reap_status": "REAPED"}
        for key, value in changes.items():
            with self.subTest(key=key):
                f = state_fixture(); f["state"]["validation"][14128][key] = value
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_extra_assignment_rejected(self):
        f = state_fixture(); f["state"]["claims"]["P0_42"] = {}
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_all_later_stages_rejected(self):
        for key in ("fits", "final_test", "registry", "registry_remote", "final_seal", "export"):
            with self.subTest(key=key):
                f = state_fixture(); f["state"][key] = {"present": True}
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_every_seal_descriptor_change_rejected(self):
        for key in preflight.SEALS:
            with self.subTest(key=key):
                f = state_fixture(); f["state"]["tv_seal"][key]["sha256"] = "0" * 64
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_remote_barrier_tampering_rejected(self):
        for key in ("sequence", "kind", "target", "remote_verification_commit", "accounting_recovery_sha256"):
            with self.subTest(key=key):
                f = state_fixture(); del f["state"]["tv_remote"][key]
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_unknown_or_final_test_source_names_rejected(self):
        for name in ("source_14131", "source_15001", "source_14200", "unregistered"):
            with self.subTest(name=name):
                f = state_fixture(); f["source_names"].add(name)
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_existing_model_or_registry_rejected(self):
        for key in ("model_namespace_empty", "registry_absent"):
            with self.subTest(key=key):
                f = state_fixture(); f[key] = False
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_insufficient_disk_or_worker_rejected(self):
        for key, value in (("free_bytes", preflight.MIN_FREE_BYTES - 1), ("processes", [{"pid": 1}])):
            with self.subTest(key=key):
                f = state_fixture(); f[key] = value
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_boolean_is_not_disk_capacity(self):
        f = state_fixture(); f["free_bytes"] = True
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**f)

    def test_does_not_modify_fixture(self):
        f = state_fixture(); original = copy.deepcopy(f)
        preflight.validate_initial_state(**f)
        self.assertEqual(f, original)


class TrainingPreflightHardwareTests(unittest.TestCase):
    def test_synthetic_capability_passes(self):
        self.assertEqual(preflight.validate_hardware(hardware_fixture()), hardware_fixture())

    def test_no_cpu_or_bf16_fallback(self):
        for key in ("cuda_available", "bf16_supported"):
            with self.subTest(key=key):
                f = hardware_fixture(); f[key] = False
                with self.assertRaises(PermissionError): preflight.validate_hardware(f)

    def test_capability_identity_and_memory_required(self):
        for key in ("device_name", "total_memory_bytes"):
            with self.subTest(key=key):
                f = hardware_fixture(); del f[key]
                with self.assertRaises(PermissionError): preflight.validate_hardware(f)

    def test_preflight_cannot_load_model_or_weights(self):
        for key in ("model_instantiated", "weights_loaded"):
            with self.subTest(key=key):
                f = hardware_fixture(); f[key] = True
                with self.assertRaises(PermissionError): preflight.validate_hardware(f)


class TrainingPreflightBindingTests(unittest.TestCase):
    @patch.object(preflight, "verify_descriptor")
    def test_exact_source_population_hashes_each_binding(self, verify):
        updates = []
        result = preflight.verify_source_bindings(source_fixture(), root=Path("/synthetic"), progress=updates.append)
        self.assertEqual(verify.call_count, 2210)
        self.assertEqual(result["files_hashed"], 2210)
        self.assertFalse(result["snapshot_deserialization"])
        self.assertEqual(updates[-1]["source_clusters_hashed"], 130)

    @patch.object(preflight, "verify_descriptor")
    def test_final_test_or_wrong_cluster_rejected_before_file_access(self, verify):
        for target in ("source_14131/image.png", "source_14102/image.png", "source_14001/sealed_outcomes/x"):
            with self.subTest(target=target):
                verify.reset_mock(); f = source_fixture()
                f["source_file_bindings"][0]["files"][0]["path"] = preflight.DATA + "/sources/" + target
                with self.assertRaises(PermissionError): preflight.verify_source_bindings(f, root=Path("/synthetic"))
                verify.assert_not_called()

    @patch.object(preflight, "verify_descriptor")
    def test_outside_seed_population_rejected_without_access(self, verify):
        f = source_fixture(); f["source_file_bindings"][0]["source_seed"] = 14131
        with self.assertRaises(PermissionError): preflight.verify_source_bindings(f, root=Path("/synthetic"))
        verify.assert_not_called()

    @patch.object(preflight, "verify_descriptor")
    def test_wrong_split_rejected_before_access(self, verify):
        f = source_fixture(); f["source_file_bindings"][0]["split"] = "final_test"
        with self.assertRaises(PermissionError): preflight.verify_source_bindings(f, root=Path("/synthetic"))
        verify.assert_not_called()

    @patch.object(preflight, "verify_descriptor")
    def test_missing_file_population_rejected(self, verify):
        f = source_fixture(); f["source_file_bindings"][0]["files"].pop()
        with self.assertRaises(PermissionError): preflight.verify_source_bindings(f, root=Path("/synthetic"))

    @patch.object(preflight, "verify_descriptor")
    def test_duplicate_file_rejected(self, verify):
        f = source_fixture(); f["source_file_bindings"][0]["files"][1] = f["source_file_bindings"][0]["files"][0]
        with self.assertRaises(PermissionError): preflight.verify_source_bindings(f, root=Path("/synthetic"))
        self.assertEqual(verify.call_count, 1)

    @patch.object(preflight, "verify_descriptor", side_effect=PermissionError("SYNTHETIC_CHANGED_BYTE"))
    def test_byte_mismatch_stops_at_first_binding(self, verify):
        with self.assertRaisesRegex(PermissionError, "SYNTHETIC_CHANGED_BYTE"):
            preflight.verify_source_bindings(source_fixture(), root=Path("/synthetic"))
        self.assertEqual(verify.call_count, 1)

    def test_common_mask_is_identical_for_all_cells(self):
        result = preflight.verify_common_mask(boundary_fixture())
        self.assertEqual(result["train_records"], 400)
        self.assertEqual(result["validation_records"], 120)
        self.assertEqual(len(set(result["cell_common_mask_sha256"].values())), 1)

    def test_common_mask_rejects_additional_exclusions(self):
        f = boundary_fixture(); f["common_excluded_record_ids"] = [f["records"][0]["record_id"]]
        with self.assertRaises(PermissionError): preflight.verify_common_mask(f)

    def test_missing_record_rejected(self):
        f = boundary_fixture(); f["records"].pop()
        with self.assertRaises(PermissionError): preflight.verify_common_mask(f)

    def test_test_split_rejected_by_frozen_metadata_checker(self):
        f = boundary_fixture(); f["records"][0]["split"] = "final_test"
        with self.assertRaises(ValueError): preflight.verify_common_mask(f)

    def test_indeterminate_training_exclusion_changes_accepted_mask(self):
        f = boundary_fixture(); f["records"][0]["physical_validity"] = "INDETERMINATE"
        with self.assertRaises(PermissionError): preflight.verify_common_mask(f)

    def test_namespace_only_lists_source_directory_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / preflight.DATA / "sources"; source.mkdir(parents=True)
            (source / "source_14131").mkdir()
            result = preflight.namespace_snapshot(root=root)
            self.assertEqual(result["source_names"], {"source_14131"})
            self.assertTrue(result["model_namespace_empty"])
            self.assertTrue(result["registry_absent"])
            self.assertEqual(list((source / "source_14131").iterdir()), [])

    def test_empty_model_namespace_allowed_but_subdirectory_not_empty(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); (root / preflight.DATA / "sources").mkdir(parents=True)
            model = root / preflight.MODELS; model.mkdir(parents=True)
            self.assertTrue(preflight.namespace_snapshot(root=root)["model_namespace_empty"])
            (model / "d1").mkdir()
            self.assertFalse(preflight.namespace_snapshot(root=root)["model_namespace_empty"])


if __name__ == "__main__":
    unittest.main()
