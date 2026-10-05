"""Synthetic metadata-only live-preflight contract tests; no actual live audit."""
import copy
import unittest

import preflight_reviewer_round2_d_stage1_recovered as preflight
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery


def fixture():
    return {"state": {"events": 383, "last_sha256": recovery.PREFIX_HEAD, "active": None,
        "stopped": False, "train": {seed: {"status": "GENERATED"} for seed in range(14001, 14101)},
        "validation": {**{seed: {"status": "GENERATED"} for seed in range(14101, 14128)},
                       14128: {"status": recovery.RECOVERED, "terminal_accounting": recovery.SATISFIED,
                           "original_outer_exit_code": None, "original_outer_exit_status": recovery.UNKNOWN,
                           "original_outer_reap_status": recovery.UNKNOWN}},
        "claims": {name: {} for name in preflight.EXPECTED_SOURCES}, "fits": [], "final_test": {}},
        "source_names": set(preflight.EXPECTED_SOURCES), "models_absent": True, "seals_absent": True,
        "annotations_absent": True, "free_bytes": preflight.MIN_FREE_BYTES, "task_processes": []}


class InitialPreflightTests(unittest.TestCase):
    def test_exact_adopted_population_passes_without_execution_permit(self):
        report = preflight.validate_initial_state(**fixture())
        self.assertEqual(report["validation_unattempted"], [14129, 14130])
        self.assertEqual(report["validation_ordinary_terminal_count"], 27)
        self.assertEqual(report["validation_recovered_accounting_count"], 1)
        self.assertIsNone(report["active_assignment"])
        self.assertFalse(report["execution_permit"])

    def test_wrong_ledger_prefix_rejected(self):
        data = fixture(); data["state"]["events"] = 384
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_active_claim_rejected(self):
        data = fixture(); data["state"]["active"] = {"seed": 14129}
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_fabricated_ordinary_14128_rejected(self):
        data = fixture(); data["state"]["validation"][14128]["status"] = "GENERATED"
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_fabricated_outer_exit_rejected(self):
        data = fixture(); data["state"]["validation"][14128]["original_outer_exit_code"] = 0
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_any_additional_source_including_final_test_rejected(self):
        for seed in (14129, 14130, 14131, 14181):
            with self.subTest(seed=seed):
                data = fixture(); data["source_names"].add(f"source_{seed}")
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_source_missing_rejected(self):
        data = fixture(); data["source_names"].remove("source_14128")
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_models_seals_or_annotations_rejected(self):
        for key in ("models_absent", "seals_absent", "annotations_absent"):
            with self.subTest(key=key):
                data = fixture(); data[key] = False
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_all_later_stage_metadata_rejected(self):
        for key in ("fits", "final_test", "tv_seal", "tv_remote", "registry", "registry_remote", "final_seal", "export"):
            with self.subTest(key=key):
                data = fixture(); data["state"][key] = {"present": True}
                with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_disk_below_frozen_cutoff_rejected(self):
        data = fixture(); data["free_bytes"] -= 1
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_stale_worker_rejected(self):
        data = fixture(); data["task_processes"] = [{"pid": 123, "purpose": "SYNTHETIC"}]
        with self.assertRaises(PermissionError): preflight.validate_initial_state(**data)

    def test_no_mutation_of_metadata_fixture(self):
        data = fixture(); original = copy.deepcopy(data)
        preflight.validate_initial_state(**data)
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
