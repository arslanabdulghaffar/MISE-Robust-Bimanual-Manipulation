"""Pure Stage 1 capability/adapter regressions; never construct science."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_authority as a
from mise import reviewer_round2_d_stage1_bridge as b


def authority_fixture():
    return {"schema": "mise.D.stage1.authority.v2", "status": "STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW",
            "baseline_repository_head": a.BASE, "review_protocol": {"path": a.REVIEW, "sha256": a.REVIEW_SHA256},
            "permissions": {**{f: True for f in a.PERMISSIONS.values()}, **{f: False for f in a.DENIALS.values()}},
            "allowed_operations": list(a.PERMISSIONS), "denied_operations": list(a.DENIALS),
            **{f: False for f in a.HISTORICAL_FLAGS}, "fit_order": [{"cell": c, "fit_seed": s} for c, s in a.FIT_ORDER],
            "stage_ledger_root": a.LEDGER, "staffing_status": "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED",
            "scientific_execution_in_this_repair_phase": False}


class Capabilities(unittest.TestCase):
    def setUp(self):
        self.doc = authority_fixture()

    def test_exact_closed_registry(self):
        self.assertIs(a.validate_authority_document(self.doc), self.doc)
        self.assertEqual(set(a.Operation), set(map(a.Operation, [*a.PERMISSIONS, *a.DENIALS])))

    def test_all_explicit_positive_operations(self):
        for operation in a.PERMISSIONS:
            self.assertEqual(a.validate_permission(self.doc, operation), operation)

    def test_all_explicit_denials(self):
        for operation in a.DENIALS:
            with self.subTest(operation=operation), self.assertRaises(PermissionError):
                a.validate_permission(self.doc, operation)

    def test_unknown_operation(self):
        for operation in ("run", "D2", "", None, 0, "d1_train_collection"):
            with self.assertRaises(PermissionError):
                a.validate_permission(self.doc, operation)

    def test_train_collection_cannot_authorize_d2(self):
        self.doc["execution_authorized"] = True
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D2_SCIENTIFIC_CLOSED_LOOP")

    def test_validation_collection_cannot_authorize_d2(self):
        self.doc["permissions"]["validation_collection_authorized"] = True
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D2_SCIENTIFIC_CLOSED_LOOP")

    def test_training_cannot_authorize_inference(self):
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D1_FINAL_TEST_MODEL_INFERENCE")

    def test_registry_cannot_authorize_analysis(self):
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D1_EFFECT_ANALYSIS")

    def test_export_cannot_authorize_analysis(self):
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D2_EFFECT_ANALYSIS")

    def test_registry_cannot_authorize_inference(self):
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D1_FINAL_TEST_MODEL_INFERENCE")

    def test_blind_export_compatible_with_false_analysis(self):
        self.assertFalse(self.doc["scientific_analysis_authorized"])
        self.assertEqual(a.validate_permission(self.doc, "BLIND_ANNOTATION_EXPORT"), "BLIND_ANNOTATION_EXPORT")

    def test_generic_flag_cannot_override_any_denial(self):
        self.doc.update({f: True for f in a.HISTORICAL_FLAGS})
        for operation in a.DENIALS:
            with self.assertRaises(PermissionError):
                a.validate_permission(self.doc, operation)

    def test_generic_flag_rejected_by_full_document(self):
        self.doc["execution_authorized"] = True
        with self.assertRaises(PermissionError):
            a.validate_authority_document(self.doc)

    def test_missing_permission(self):
        del self.doc["permissions"]["blind_annotation_export_authorized"]
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "BLIND_ANNOTATION_EXPORT")

    def test_truthy_nonboolean_not_permission(self):
        self.doc["permissions"]["d1_training_authorized"] = 1
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D1_TRAINING")

    def test_forbidden_flag_true_rejects_even_allowed_operation(self):
        self.doc["permissions"]["d3_projection_authorized"] = True
        with self.assertRaises(PermissionError):
            a.validate_permission(self.doc, "D1_TRAIN_COLLECTION")

    def test_fit_order_not_adaptive(self):
        self.doc["fit_order"].reverse()
        with self.assertRaises(PermissionError):
            a.validate_authority_document(self.doc)

    def test_wrong_protocol_denied(self):
        self.doc["review_protocol"]["sha256"] = "0" * 64
        with self.assertRaises(PermissionError):
            a.validate_authority_document(self.doc)

    def test_invented_staffing_denied(self):
        self.doc["staffing_status"] = "RESOLVED"
        with self.assertRaises(PermissionError):
            a.validate_authority_document(self.doc)

    def test_execution_during_repair_denied(self):
        self.doc["scientific_execution_in_this_repair_phase"] = True
        with self.assertRaises(PermissionError):
            a.validate_authority_document(self.doc)


class Assignments(unittest.TestCase):
    def test_exact_source_splits(self):
        for op, seed in (("D1_TRAIN_COLLECTION", 14001), ("D1_VALIDATION_COLLECTION", 14101), ("D1_FINAL_TEST_COLLECTION", 14131)):
            a.validate_assignment(op, f"{a.DATA}/sources/source_{seed}", seed=seed)

    def test_wrong_split_denied(self):
        with self.assertRaises(PermissionError):
            a.validate_assignment("D1_TRAIN_COLLECTION", f"{a.DATA}/sources/source_14131", seed=14131)

    def test_unassigned_capacity_denied(self):
        for seed in (14181, 14200, 15001):
            with self.assertRaises(PermissionError):
                a.validate_assignment("D1_FINAL_TEST_COLLECTION", f"{a.DATA}/sources/source_{seed}", seed=seed)

    def test_alternate_output_denied(self):
        with self.assertRaises(PermissionError):
            a.validate_assignment("D1_TRAIN_COLLECTION", f"{a.DATA}/alternate/source_14001", seed=14001)

    def test_all_25_fit_paths(self):
        for cell, seed in a.FIT_ORDER:
            op = "D2_AUGMENTED_TRAINING" if cell == "D2_augmented" else "D1_TRAINING"
            path = f"{a.MODELS}/d2_augmented/seed_{seed}" if cell == "D2_augmented" else f"{a.MODELS}/d1/{cell}/seed_{seed}"
            a.validate_assignment(op, path, cell=cell, fit_seed=seed)

    def test_path_traversal(self):
        with self.assertRaises(PermissionError):
            a.safe_path("data/../data/file")

    def test_symlink_component(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "original").mkdir(); (root / "alias").symlink_to(root / "original", target_is_directory=True)
            with self.assertRaises(PermissionError):
                a.safe_path("alias/file", root=root)

    def test_export_cannot_target_outcome_namespace(self):
        with self.assertRaises(PermissionError):
            a.validate_assignment("BLIND_ANNOTATION_EXPORT", f"{a.DATA}/sources/source_14131/sealed_outcomes")

    def test_bridge_d2_runner_is_not_registered(self):
        with self.assertRaises(PermissionError):
            b.load_frozen_module("run_reviewer_round2_d2_closed_loop")

    def test_bridge_inference_cli_is_not_registered(self):
        with self.assertRaises(PermissionError):
            b.load_frozen_module("infer_reviewer_round2_d_boundary")

    def test_bridge_generic_forbidden_ops(self):
        for operation in ("analysis", "inference", "closed_loop"):
            with self.assertRaises(PermissionError):
                b.mapped_operation(operation, a.RESULTS + "/anything")


class NativeIsolation(unittest.TestCase):
    def test_collection_checkpoint_open_denied(self):
        for path in ("fake.pt", "fake.pth", "fake.safetensors", str(a.ROOT / "artifacts/models/fake.bin")):
            with self.assertRaises(PermissionError):
                b.collection_access_guard("open", (path, "r", 0))

    def test_collection_model_import_denied(self):
        for name in ("torch", "torchvision.models", "mise.learning.vla_planner"):
            with self.assertRaises(PermissionError):
                b.collection_access_guard("import", (name,))

    def test_snapshot_read_not_checkpoint(self):
        b.collection_access_guard("open", (str(a.ROOT / a.DATA / "synthetic_snapshot.pkl.gz"), "r", 0))

    def test_real_audit_hook_blocks_before_model_import(self):
        code = "from mise.reviewer_round2_d_stage1_bridge import install_collection_isolation\ninstall_collection_isolation()\ntry:\n import torch\nexcept PermissionError:\n print('DENIED_BEFORE_IMPORT')\nelse:\n raise SystemExit(2)\n"
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "DENIED_BEFORE_IMPORT")

    def test_real_audit_hook_blocks_before_checkpoint_open(self):
        code = "from mise.reviewer_round2_d_stage1_bridge import install_collection_isolation\ninstall_collection_isolation()\ntry:\n open('/tmp/stage1-never-created.pt','rb')\nexcept PermissionError:\n print('DENIED_BEFORE_OPEN')\nelse:\n raise SystemExit(2)\n"
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "DENIED_BEFORE_OPEN")

    def test_all_actual_frozen_entrypoint_ASTs_preserved(self):
        freeze = json.loads((a.ROOT / "eval/research/reviewer_round2_d_source_freeze_v3.json").read_text())
        for name, path in b.FROZEN_SOURCES.items():
            raw = (a.ROOT / path).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), freeze["source_sha256"][path])
            tree, proof = b.transform_frozen_source(name, raw.decode())
            self.assertTrue(proof["scientific_AST_reverse_equality"])
            self.assertFalse(any(isinstance(n, ast.ImportFrom) and n.module in b.IMPORT_ROUTES for n in ast.walk(tree)))

    def test_worker_entrypoint_routed_once(self):
        _, proof = b.transform_frozen_source("collect_reviewer_round2_d1", (a.ROOT / b.FROZEN_SOURCES["collect_reviewer_round2_d1"]).read_text())
        routes = [r for r in proof["routes"] if r[0] == "worker"]
        self.assertEqual(len(routes), 1)
        self.assertTrue(routes[0][3].endswith(b.WORKER))

    def test_unknown_frozen_module_transform_denied(self):
        with self.assertRaises(PermissionError):
            b.transform_frozen_source("arbitrary", "pass")

    def test_missing_expected_worker_route_denied(self):
        with self.assertRaises(PermissionError):
            b.transform_frozen_source("collect_reviewer_round2_d1", "from mise.reviewer_round2_d_authority import authorize")


class RemoteBarrier(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "seal.json"; self.path.write_bytes(b'{"synthetic":true}\n')
        self.hash = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.head = "a" * 40

    def test_exact_remote_bytes_pass_synthetic_mock_only(self):
        with patch.object(a.subprocess, "check_output", side_effect=[self.head + "\n", self.path.read_bytes(), self.head + "\trefs/heads/main\n"]):
            result = a.verify_remote_binding("seal.json", self.hash, root=self.root)
        self.assertTrue(result["exact_bytes_verified"])

    def test_remote_head_mismatch(self):
        with patch.object(a.subprocess, "check_output", side_effect=[self.head, self.path.read_bytes(), "b" * 40 + "\trefs/heads/main\n"]):
            with self.assertRaises(PermissionError):
                a.verify_remote_binding("seal.json", self.hash, root=self.root)

    def test_committed_bytes_mismatch(self):
        with patch.object(a.subprocess, "check_output", side_effect=[self.head, b"different"]):
            with self.assertRaises(PermissionError):
                a.verify_remote_binding("seal.json", self.hash, root=self.root)

    def test_local_hash_mismatch(self):
        with self.assertRaises(PermissionError):
            a.verify_remote_binding("seal.json", "0" * 64, root=self.root)


if __name__ == "__main__":
    unittest.main()
