"""Pure synthetic metadata tests; no checkpoint/corpus/simulator access."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import preflight_reviewer_round2_d_stage1_final_test_interface as p


def synthetic_state():
    """Synthetic bookkeeping of fixed historical identifiers, not new states."""
    validation = {seed: {"status": "GENERATED"} for seed in range(14101, 14131)}
    validation[14128] = {"status": p.recovery.RECOVERED, "terminal_accounting": p.recovery.SATISFIED,
        "original_outer_exit_code": None, "original_outer_exit_status": p.recovery.UNKNOWN,
        "original_outer_reap_status": p.recovery.UNKNOWN}
    claims = p.EXPECTED_SOURCES | {f"fit_{cell}_{seed}" for cell, seed in p.ledger.FIT_ORDER}
    claims |= {"train_validation_seal", "model_selection_registry"}
    return {"purpose": "SYNTHETIC_METADATA_ONLY", "events": 472, "last_sha256": p.replay.PREFIX_SHA,
        "active": None, "stopped": False, "train": {seed: {"status": "GENERATED"} for seed in range(14001, 14101)},
        "validation": validation, "fits": [{"cell": cell, "fit_seed": seed} for cell, seed in p.ledger.FIT_ORDER],
        "claims": {name: {} for name in claims}, "final_test": {}, "final_seal": None, "export": None,
        "registry": {"model_count": 25, "original_reference_count": 5,
                     "registry": {"sha256": p.runtime.REGISTRY_SHA}},
        "registry_remote": {"sequence": 472, "remote_verification_commit": p.runtime.FREEZE_COMMIT},
        "final_test_replay": {"status": "PASS", "historical_prefix_events": 472,
            "checkpoint_payload_opens": 0, "registry_current_head_exact_bytes_verified": True,
            "repository_head": "a" * 40, "remote_head": "a" * 40}}


def inputs():
    return {"source_names": sorted(p.EXPECTED_SOURCES), "forbidden_paths": [],
            "free_bytes": p.MIN_FREE_BYTES, "processes": [], "memory": {"effective_available_bytes": 1}}


class InitialStateTests(unittest.TestCase):
    def setUp(self):
        self.state = synthetic_state()
        self.inputs = inputs()

    def check(self):
        return p.validate_initial_state(self.state, **self.inputs)

    def test_exact_initial_state_passes_without_execution_permit(self):
        report = self.check()
        self.assertEqual(report["ordinary_completed_fit_count"], 25)
        self.assertEqual(report["final_test_seeds_unattempted"], list(range(14131, 14181)))
        self.assertFalse(report["execution_permit"])

    def test_event_count_or_hash_change_fails(self):
        for key, value in (("events", 471), ("events", 473), ("last_sha256", "f" * 64)):
            with self.subTest(key=key, value=value):
                state = synthetic_state(); state[key] = value
                with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_active_or_stopped_assignment_fails(self):
        for key, value in (("active", {"seed": 2000001}), ("stopped", True)):
            state = synthetic_state(); state[key] = value
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_missing_train_or_validation_source_fails(self):
        for split in ("train", "validation"):
            state = synthetic_state(); state[split].pop(next(iter(state[split])))
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_changed_recovered_unknown_or_ordinary_status_fails(self):
        for key, value in (("status", "GENERATED"), ("terminal_accounting", "COMPLETE"),
                           ("original_outer_exit_code", 0), ("original_outer_exit_status", "KNOWN"),
                           ("original_outer_reap_status", "REAPED")):
            state = synthetic_state(); state["validation"][14128][key] = value
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_missing_or_reordered_fit_fails(self):
        self.state["fits"].pop()
        with self.assertRaises(PermissionError): self.check()
        self.state = synthetic_state(); self.state["fits"].reverse()
        with self.assertRaises(PermissionError): self.check()

    def test_extra_or_missing_claim_fails(self):
        self.state["claims"]["source_2000001"] = {}
        with self.assertRaises(PermissionError): self.check()
        self.state = synthetic_state(); self.state["claims"].pop("model_selection_registry")
        with self.assertRaises(PermissionError): self.check()

    def test_any_final_stage_work_fails(self):
        for key in ("final_test", "final_seal", "export"):
            state = synthetic_state(); state[key] = {"unexpected": True}
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_registry_count_or_sha_change_fails(self):
        for key, value in (("model_count", 24), ("original_reference_count", 4),
                           ("registry", {"sha256": "f" * 64})):
            state = synthetic_state(); state["registry"][key] = value
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_wrong_remote_barrier_fails(self):
        for key, value in (("sequence", 471), ("remote_verification_commit", "f" * 40)):
            state = synthetic_state(); state["registry_remote"][key] = value
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_non_checkpoint_free_replay_fails(self):
        for key, value in (("status", "FAIL"), ("checkpoint_payload_opens", 1),
                           ("registry_current_head_exact_bytes_verified", False), ("remote_head", "f" * 40)):
            state = synthetic_state(); state["final_test_replay"][key] = value
            with self.assertRaises(PermissionError): p.validate_initial_state(state, **self.inputs)

    def test_extra_source_or_missing_source_fails(self):
        self.inputs["source_names"].append("source_2000001")
        with self.assertRaises(PermissionError): self.check()
        self.inputs = inputs(); self.inputs["source_names"].pop()
        with self.assertRaises(PermissionError): self.check()

    def test_final_namespace_presence_fails(self):
        self.inputs["forbidden_paths"] = ["SYNTHETIC/predictions"]
        with self.assertRaises(PermissionError): self.check()

    def test_frozen_disk_threshold_is_enforced(self):
        self.inputs["free_bytes"] = p.MIN_FREE_BYTES - 1
        with self.assertRaises(PermissionError): self.check()

    def test_stale_worker_or_no_memory_headroom_fails(self):
        self.inputs["processes"] = [{"pid": 2000001, "entrypoint": "SYNTHETIC"}]
        with self.assertRaises(PermissionError): self.check()
        self.inputs = inputs(); self.inputs["memory"]["effective_available_bytes"] = 0
        with self.assertRaises(PermissionError): self.check()


class ResourceAndGuardTests(unittest.TestCase):
    def test_cgroup_limit_not_host_total_controls_available_memory(self):
        value = p.memory_accounting("MemAvailable: 50000 kB\n", "10000000", "6000000", "oom 0\noom_kill 0\n")
        self.assertEqual(value["effective_available_bytes"], 4000000)
        self.assertEqual(value["container_headroom_bytes"], 4000000)

    def test_unlimited_cgroup_uses_host_available(self):
        value = p.memory_accounting("MemAvailable: 1024 kB\n", "max", "100", "oom 0\n")
        self.assertIsNone(value["container_limit_bytes"])
        self.assertEqual(value["effective_available_bytes"], 1048576)

    def test_exhausted_cgroup_or_host_is_rejected(self):
        for host, limit, current in (("MemAvailable: 0 kB", "100", "0"),
                                     ("MemAvailable: 1 kB", "100", "100")):
            with self.assertRaises(PermissionError): p.memory_accounting(host, limit, current, "oom 0")

    def test_missing_host_measurement_rejected(self):
        with self.assertRaises(PermissionError): p.memory_accounting("MemTotal: 100 kB", "max", "0", "oom 0")

    def test_namespace_inspection_reads_names_only(self):
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-preflight-") as directory:
            root = Path(directory)
            (root / p.DATA / "sources" / "source_2000001").mkdir(parents=True)
            (root / p.DATA / "predictions").mkdir()
            with patch.object(Path, "read_bytes", side_effect=AssertionError("No payload access")):
                with patch.object(Path, "read_text", side_effect=AssertionError("No payload access")):
                    snapshot = p.namespace_snapshot(root=root)
            self.assertEqual(snapshot["source_names"], ["source_2000001"])
            self.assertIn(p.DATA + "/predictions", snapshot["forbidden_paths"])

    def test_runtime_denial_check_never_reads_scientific_data(self):
        with patch.object(Path, "read_bytes", side_effect=AssertionError("No data read")):
            with patch.object(Path, "read_text", side_effect=AssertionError("No data read")):
                report = p.runtime_denial_check()
        self.assertEqual(report["operations"], list(p.runtime.ALLOWED))
        self.assertFalse(report["execution_permit"])

    def test_runtime_accidental_permit_is_rejected(self):
        with patch.object(p.runtime, "authorize_operation", return_value={"purpose": "SCIENTIFIC"}):
            with self.assertRaises(PermissionError): p.runtime_denial_check()

    def test_runtime_wrong_failure_cannot_count_as_expected_denial(self):
        with patch.object(p.runtime, "authorize_operation", side_effect=PermissionError("wrong authority")):
            with self.assertRaises(PermissionError): p.runtime_denial_check()

    def test_final_verifier_completeness_negative_check(self):
        from mise import reviewer_round2_d_stage1_final_provenance as verifier
        with patch.object(verifier, "verify_final_state", side_effect=PermissionError("Final sidecar requires completed seal/export")) as call:
            report = p.final_verifier_incomplete_check()
        call.assert_called_once_with(publish=False)
        self.assertTrue(report["current_incomplete_state_rejected"])

    def test_final_verifier_unexpected_failure_is_not_pass(self):
        from mise import reviewer_round2_d_stage1_final_provenance as verifier
        with patch.object(verifier, "verify_final_state", side_effect=PermissionError("changed registry")):
            with self.assertRaises(PermissionError): p.final_verifier_incomplete_check()

    def test_final_verifier_cannot_report_complete_for_uncollected_state(self):
        from mise import reviewer_round2_d_stage1_final_provenance as verifier
        with patch.object(verifier, "verify_final_state", return_value={"status": "PASS"}):
            with self.assertRaises(PermissionError): p.final_verifier_incomplete_check()

    def test_isolation_installed_before_manifest_read(self):
        order = []
        with patch.object(p.runtime, "install_review_isolation", side_effect=lambda: order.append("isolation")):
            with patch.object(p.runtime, "read_manifest", side_effect=PermissionError("SYNTHETIC-stop-before-I/O")):
                with self.assertRaises(PermissionError): p.audit()
        self.assertEqual(order, ["isolation"])

    def test_annotation_readiness_checks_sources_and_rubric_without_export(self):
        from mise import reviewer_round2_d_stage1_annotations_v2 as annotation
        with patch.object(annotation, "export_annotations", side_effect=AssertionError("No live export")):
            with patch.object(annotation, "export_synthetic_annotations", side_effect=AssertionError("No fixture export")):
                value = p.annotation_interface_check(None)
        self.assertTrue(value["historical_exporter_unchanged"])
        self.assertTrue(value["rubric_unchanged"])
        self.assertTrue(value["no_actual_template_or_package_exported"])
        self.assertEqual(value["null_response_fields"], ["category", "cue", "target_visibility", "rationale"])
        self.assertIsNone(value["pure_test_evidence"])

    def test_committed_audit_cannot_skip_manifest(self):
        with patch.object(p.runtime, "install_review_isolation"):
            with patch.object(p.authority, "read_authority", side_effect=AssertionError("No authority call")):
                with self.assertRaises(PermissionError): p.audit(require_committed=True, require_manifest=False)

    def test_ast_has_no_old_recovery_loader_or_payload_or_model_calls(self):
        tree = ast.parse(Path(p.__file__).read_text())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "recovery" and node.func.attr == "load_state": bad.append(node.lineno)
            if isinstance(node, ast.Import):
                self.assertFalse(any(alias.name.startswith(("torch", "mujoco", "numpy", "pickle")) for alias in node.names))
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn("mise.learning", node.module or "")
        self.assertEqual(bad, [])


class PublicationTests(unittest.TestCase):
    def test_stdout_only_never_writes_report(self):
        value = {"status": p.runtime.STATUS, "interface_manifest_verified": True}
        with patch.object(p, "audit", return_value=value) as audit:
            with patch.object(p.ledger, "write_new", side_effect=AssertionError("No write")):
                with patch("builtins.print"):
                    self.assertEqual(p.main(["--stdout-only"]), value)
        audit.assert_called_once_with(require_committed=False)

    def test_cli_never_accepts_development_report(self):
        value = {"status": p.DEVELOPMENT_STATUS, "interface_manifest_verified": False}
        with patch.object(p, "audit", return_value=value):
            with patch.object(p.ledger, "write_new", side_effect=AssertionError("No write")):
                with self.assertRaises(PermissionError): p.main(["--stdout-only"])

    def test_existing_report_is_never_overwritten(self):
        with patch.object(p.os.path, "lexists", return_value=True):
            with patch.object(p, "audit", side_effect=AssertionError("No audit/write")):
                with self.assertRaises(PermissionError): p.main([])

    def test_only_exact_report_path_is_published(self):
        value = {"status": p.runtime.STATUS, "interface_manifest_verified": True}
        with patch.object(p.os.path, "lexists", return_value=False):
            with patch.object(p, "audit", return_value=value):
                with patch.object(p.ledger, "write_new", return_value={"synthetic": True}) as write:
                    with patch("builtins.print"): p.main(["--require-committed"])
        write.assert_called_once_with(p.ROOT / p.OUTPUT, value)


if __name__ == "__main__":
    unittest.main()
