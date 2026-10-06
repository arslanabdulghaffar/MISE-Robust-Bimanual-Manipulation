"""Pure synthetic metadata/temp-byte fixtures; no scientific payload access."""
import copy
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_final_provenance as reviewed
from mise import reviewer_round2_d_stage1_ledger as ledger
from test_reviewer_round2_d_stage1_final_provenance import synthetic_bundle, descriptor

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/archive_reviewer_round2_d_stage1_final_test.py"
spec = importlib.util.spec_from_file_location("final_test_archival", SCRIPT)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


def fixture():
    bundle = synthetic_bundle()
    seal = dict(bundle["observation"]["descriptors"], outcome_seal=descriptor(
        reviewed.seals.DATA_ROOT + "/manifests/final_test/continuation_outcome_seal.json"))
    sources = [{key: source[key] for key in ("seed", "outer", "inner_parent", "completion", "records")}
               for source in bundle["sources"]]
    state = {"active": None, "stopped": False,
        "final_test": {seed: {"status": "GENERATED", "parent_exit": descriptor(
            f"{archive.authority.LEDGER}/assignments/source_{seed}/parent_exit.json")} for seed in reviewed.FINAL_SEEDS},
        "claims": {f"source_{seed}": {"seed": seed, "operation": "D1_FINAL_TEST_COLLECTION", "assignment_id": f"source_{seed}"}
                   for seed in reviewed.FINAL_SEEDS},
        "final_seal": seal, "export": None, "registry_remote": {"sequence": 472,
            "remote_verification_commit": reviewed.REGISTRY_FREEZE},
        "final_test_replay": {"checkpoint_payload_opens": 0}, "events": 625, "last_sha256": "a" * 64}
    observation = {"manifest": bundle["observation"]["manifest"], "audit": bundle["observation"]["audit"],
                   "stage1_validation": bundle["observation"]["stage1"]}
    return {"state": state, "sources": sources, "observation": observation, "outcome_seal": bundle["outcome"],
            "forbidden": {"counts": dict.fromkeys(reviewed.FORBIDDEN_COUNTERS, 0), "artifacts": [], "manuscript_changes": []}}


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.inputs = fixture()

    def build(self):
        return archive.build_accounting(**self.inputs, synthetic=True)

    def test_exact_reviewed_schema_and_no_export_needed(self):
        report = self.build()
        self.assertEqual(report["schema"], reviewed.ACCOUNTING_SCHEMA)
        self.assertEqual(report["ordinary_terminal_count"], 50)
        self.assertEqual(report["assigned_slot_count"], 200)
        self.assertEqual(report["continuation_count"], 200)
        self.assertEqual(report["boundaries"]["B3"]["generated_physical_validity_counts"],
                         {"VALID": 0, "INVALID": 100, "INDETERMINATE": 0})
        self.assertIsNone(self.inputs["state"]["export"])
        self.assertFalse(report["raw_continuation_outcomes_parsed"])
        self.assertFalse(report["success_aggregation_performed"])

    def test_generated_accounting_accepted_by_full_reviewed_verifier(self):
        bundle = synthetic_bundle()
        bundle["accounting"] = self.build()
        report = reviewed.validate_final_documents(bundle, synthetic=True)
        self.assertEqual(report["status"], "PASS_SYNTHETIC_FINAL_STATE")

    def test_unreached_fixed_slots_not_replaced_or_continued(self):
        source = self.inputs["sources"][0]
        removed = set()
        for row in source["records"]["records"]:
            if row["boundary"] == 5:
                removed.add(row["record_id"])
                row.update(generation_status="BOUNDARY_UNREACHED", physical_validity="INDETERMINATE",
                           physical_truth="INDETERMINATE")
        outcome = self.inputs["outcome_seal"]
        outcome["records"] = [row for row in outcome["records"] if row["record_id"] not in removed]
        outcome["generated_branch_count"] = 198
        report = self.build()
        self.assertEqual(report["assigned_slot_count"], 200)
        self.assertEqual(report["continuation_count"], 198)
        b5 = report["boundaries"]["B5"]
        self.assertEqual(b5["reached_sources"], 49)
        self.assertEqual(b5["boundary_unreached_slots"], 2)
        self.assertEqual(b5["generated_physical_validity_counts"]["INDETERMINATE"], 0)
        self.assertEqual(b5["all_assigned_slot_physical_validity_counts"]["INDETERMINATE"], 2)

    def test_49_sources_rejected(self):
        del self.inputs["state"]["final_test"][14180]
        with self.assertRaisesRegex(PermissionError, "50"): self.build()

    def test_capacity_seed_rejected(self):
        self.inputs["state"]["final_test"][14181] = self.inputs["state"]["final_test"].pop(14180)
        with self.assertRaises(PermissionError): self.build()

    def test_reordered_sources_rejected(self):
        claims = self.inputs["state"]["claims"]
        claims["source_14131"] = claims.pop("source_14131")
        with self.assertRaisesRegex(PermissionError, "order"): self.build()

    def test_duplicate_source_claim_rejected(self):
        self.inputs["state"]["claims"]["duplicate"] = copy.deepcopy(self.inputs["state"]["claims"]["source_14131"])
        with self.assertRaises(PermissionError): self.build()

    def test_active_rejected(self):
        self.inputs["state"]["active"] = {"assignment_id": "source_14180"}
        with self.assertRaises(PermissionError): self.build()

    def test_stopped_rejected(self):
        self.inputs["state"]["stopped"] = True
        with self.assertRaises(PermissionError): self.build()

    def test_no_final_seal_rejected(self):
        self.inputs["state"]["final_seal"] = None
        with self.assertRaises(PermissionError): self.build()

    def test_every_nonordinary_status_rejected(self):
        for status in ("TECHNICAL_MISSING", "INTEGRITY_FAILURE", "RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN"):
            with self.subTest(status=status):
                self.inputs["state"]["final_test"][14131]["status"] = status
                with self.assertRaises(PermissionError): self.build()

    def test_missing_reap_rejected(self):
        self.inputs["sources"][0]["outer"]["worker_reaped"] = False
        with self.assertRaises(PermissionError): self.build()

    def test_unknown_exit_not_normalized(self):
        self.inputs["sources"][0]["outer"]["exit_code"] = None
        with self.assertRaises(PermissionError): self.build()

    def test_environment_close_failure_rejected(self):
        self.inputs["sources"][0]["completion"]["environment_closed"] = False
        with self.assertRaises(PermissionError): self.build()

    def test_learned_gate_call_rejected(self):
        self.inputs["sources"][0]["records"]["learned_gate_calls"] = 1
        with self.assertRaises(PermissionError): self.build()

    def test_inference_call_rejected(self):
        self.inputs["sources"][0]["records"]["model_inference_calls"] = 1
        with self.assertRaises(PermissionError): self.build()

    def test_checkpoint_open_rejected(self):
        self.inputs["state"]["final_test_replay"]["checkpoint_payload_opens"] = 1
        with self.assertRaises(PermissionError): self.build()

    def test_no_outcome_leak_into_observation(self):
        self.inputs["observation"]["manifest"]["eventual_task_success"] = True
        with self.assertRaises((ValueError, PermissionError)): self.build()

    def test_duplicate_continuation_rejected(self):
        self.inputs["outcome_seal"]["records"].append(self.inputs["outcome_seal"]["records"][0])
        with self.assertRaises(PermissionError): self.build()

    def test_missing_continuation_rejected(self):
        self.inputs["outcome_seal"]["records"].pop()
        with self.assertRaises(PermissionError): self.build()

    def test_raw_success_not_accepted_as_seal_metadata(self):
        self.inputs["outcome_seal"]["records"][0]["success"] = True
        with self.assertRaises(PermissionError): self.build()

    def test_continuation_identity_mismatch_rejected(self):
        self.inputs["outcome_seal"]["records"][0]["source_seed"] = 14132
        with self.assertRaises(PermissionError): self.build()

    def test_cross_source_continuation_path_rejected(self):
        self.inputs["outcome_seal"]["records"][0]["outcome"]["path"] = "wrong.json"
        with self.assertRaises(PermissionError): self.build()

    def test_physical_truth_disagreement_rejected(self):
        self.inputs["sources"][0]["records"]["records"][0]["physical_truth"] = "VALID"
        with self.assertRaises(PermissionError): self.build()

    def test_effect_artifact_rejected(self):
        self.inputs["forbidden"]["artifacts"] = ["d1_effects.json"]
        with self.assertRaises(PermissionError): self.build()

    def test_manuscript_change_rejected(self):
        self.inputs["forbidden"]["manuscript_changes"] = ["paper/new.md"]
        with self.assertRaises(PermissionError): self.build()

    def test_forbidden_nonzero_counter_rejected(self):
        for key in reviewed.FORBIDDEN_COUNTERS:
            with self.subTest(key=key):
                self.inputs["forbidden"]["counts"] = dict.fromkeys(reviewed.FORBIDDEN_COUNTERS, 0)
                self.inputs["forbidden"]["counts"][key] = 1
                with self.assertRaises(PermissionError): self.build()

    def test_input_documents_unchanged(self):
        original = copy.deepcopy(self.inputs)
        self.build()
        self.assertEqual(self.inputs, original)

    def test_accounting_builder_performs_no_file_reads(self):
        with patch.object(Path, "open", side_effect=AssertionError("pure metadata builder opened a file")):
            report = self.build()
        self.assertEqual(report["status"], "PASS")

    def test_incomplete_live_state_denied_before_final_metadata_reads(self):
        from mise import reviewer_round2_d_stage1_final_test_execution_runtime as runtime
        state = self.inputs["state"]
        del state["final_test"][14180]
        with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
             patch.object(runtime, "install_execution_isolation"), \
             patch.object(archive.replay, "load_state", return_value=state), \
             patch.object(reviewed, "_json", side_effect=AssertionError("early scientific metadata access")):
            with self.assertRaisesRegex(PermissionError, "50"):
                archive.archive_accounting()

    def test_no_authority_no_replay(self):
        from mise import reviewer_round2_d_stage1_final_test_execution_runtime as runtime
        with patch.object(runtime, "verify_execution_inputs", side_effect=PermissionError("not authorized")), \
             patch.object(archive.replay, "load_state", side_effect=AssertionError("unauthorized replay")):
            with self.assertRaisesRegex(PermissionError, "not authorized"):
                archive.archive_accounting()

    def test_synthetic_root_cannot_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(PermissionError, "Synthetic"):
                archive.archive_accounting(root=Path(temporary))

    def test_publication_requires_explicit_purpose_boolean(self):
        with self.assertRaises(PermissionError): archive.build_accounting(**self.inputs, synthetic=None)


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = {"source_file_bindings": []}
        self.outcome = {"records": []}
        self.specs = {"manifest": descriptor("manifest.json"), "outcome_seal": descriptor("outcomes.json")}
        for seed in reviewed.FINAL_SEEDS:
            directory = self.root / reviewed.seals.DATA_ROOT / "sources" / f"source_{seed}"
            item = ledger.write_new(directory / "source_trace.json", {"synthetic_bytes_only": True}, root=self.root)
            self.manifest["source_file_bindings"].append({"source_seed": seed, "split": "final_test", "files": [item]})
            for name in archive.SUPPLEMENTAL:
                ledger.write_new(directory / name, {"synthetic_lifecycle_metadata": True}, root=self.root)

    def build(self):
        return archive.build_retention_inventory(self.manifest, self.outcome, self.specs, root=self.root)

    def test_complete_inventory_no_payload_hash_reopen(self):
        original = ledger.sha256
        def allow_only_supplemental(path):
            self.assertIn(Path(path).name, archive.SUPPLEMENTAL)
            return original(path)
        with patch.object(ledger, "sha256", side_effect=allow_only_supplemental):
            report = self.build()
        self.assertEqual(report["source_count"], 50)
        self.assertEqual(report["file_count"], 200)
        self.assertEqual(report["supplemental_file_count"], 150)
        self.assertEqual(report["total_bytes"], sum(path.stat().st_size for path in self.root.rglob("*") if path.is_file()))
        self.assertEqual(report["backup_status"], "OFFHOST_BACKUP_NOT_VERIFIED")

    def test_unbound_extra_file_rejected(self):
        path = self.root / reviewed.seals.DATA_ROOT / "sources/source_14131/extra.json"
        ledger.write_new(path, {}, root=self.root)
        with self.assertRaisesRegex(PermissionError, "population"): self.build()

    def test_changed_size_rejected(self):
        self.manifest["source_file_bindings"][0]["files"][0]["bytes"] += 1
        with self.assertRaisesRegex(PermissionError, "size"): self.build()

    def test_missing_source_rejected(self):
        self.manifest["source_file_bindings"].pop()
        with self.assertRaises(PermissionError): self.build()

    def test_duplicate_descriptor_rejected(self):
        entries = self.manifest["source_file_bindings"]
        entries[0]["files"].append(entries[0]["files"][0])
        with self.assertRaisesRegex(PermissionError, "Duplicate"): self.build()

    def test_observation_outcome_binding_rejected(self):
        self.manifest["source_file_bindings"][0]["files"][0]["path"] = "data/sealed_outcomes/a.json"
        with self.assertRaisesRegex(PermissionError, "includes outcomes"): self.build()

    def test_model_name_denied_without_hash_open(self):
        self.manifest["source_file_bindings"][0]["files"][0]["path"] = (
            reviewed.seals.DATA_ROOT + "/sources/source_14131/model.onnx")
        with patch.object(ledger, "sha256", side_effect=AssertionError("payload open forbidden")):
            with self.assertRaisesRegex(PermissionError, "payload name"): self.build()

    def test_private_map_denied_as_retained_source(self):
        self.manifest["source_file_bindings"][0]["files"][0]["path"] = (
            reviewed.seals.DATA_ROOT + "/annotations/private/private-map.json")
        with self.assertRaises(PermissionError): self.build()

    def test_symlink_rejected(self):
        path = self.root / reviewed.seals.DATA_ROOT / "sources/source_14131/alias"
        path.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(PermissionError, "Symlink"): self.build()


class MetadataPathTests(unittest.TestCase):
    def test_exact_metadata_paths_no_private_or_payload(self):
        state = fixture()["state"]
        paths = archive.metadata_commit_paths(state)
        self.assertIn(reviewed.ACCOUNTING_PATH, paths)
        self.assertIn(archive.INVENTORY_PATH, paths)
        self.assertIn(f"{archive.authority.LEDGER}/000625.json", paths)
        self.assertFalse(any("private-map" in path or path.endswith((".png", ".pkl.gz")) for path in paths))

    def test_export_candidates_only_metadata(self):
        state = fixture()["state"]
        state["export"] = {"export_provenance": descriptor(
            reviewed.seals.DATA_ROOT + "/annotations/private/export_provenance.json")}
        paths = archive.metadata_commit_paths(state)
        self.assertIn(reviewed.seals.DATA_ROOT + "/annotations/public/annotator_1/annotation-template.json", paths)
        self.assertIn(reviewed.seals.DATA_ROOT + "/annotations/private/export_provenance.json", paths)
        self.assertFalse(any("private-map.json" in path for path in paths))

    def test_data_seal_acceptance_receipt_is_committed_metadata(self):
        state = fixture()["state"]
        state["claims"]["data_seal"] = {"operation": "DATA_SEAL", "assignment_id": "data_seal"}
        paths = archive.metadata_commit_paths(state)
        self.assertIn(f"{archive.authority.LEDGER}/assignments/data_seal/outcome_acceptance.json", paths)
        self.assertIn(f"{archive.authority.LEDGER}/assignments/data_seal/result.json", paths)

    def test_no_default_live_action(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit): archive.main([])

    def test_verify_delegates_to_reviewed_wrapper_without_publish(self):
        from mise import reviewer_round2_d_stage1_final_test_execution_runtime as runtime
        report = {key: None for key in ("status", "checks", "assigned_sources", "continuation_count",
                                        "repository_head", "remote_head", "exact_remote_bytes_verified")}
        with patch.object(runtime, "verify_final_state", return_value=report) as verify, redirect_stdout(io.StringIO()):
            archive.main(["--verify"])
        verify.assert_called_once_with(publish=False)

    def test_publish_delegates_to_authorized_reviewed_wrapper(self):
        from mise import reviewer_round2_d_stage1_final_test_execution_runtime as runtime
        report = {key: None for key in ("status", "checks", "assigned_sources", "continuation_count",
                                        "repository_head", "remote_head", "exact_remote_bytes_verified")}
        with patch.object(runtime, "verify_final_state", return_value=report) as verify, redirect_stdout(io.StringIO()):
            archive.main(["--publish"])
        verify.assert_called_once_with(publish=True)


if __name__ == "__main__":
    unittest.main()
