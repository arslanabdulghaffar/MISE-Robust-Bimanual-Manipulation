"""Review-only capability tests; no scientific execution or model payloads."""
import copy
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_final_test_runtime as r


def document():
    return {"schema": "mise.D.stage1.final-test-interface.v1", "status": r.STATUS,
        "baseline_repository_head": r.BASE, "future_operation_scope": list(r.ALLOWED),
        "final_test_seeds": list(r.SEEDS), **{flag: False for flag in r.FLAGS},
        "original_authority": {"path": r.AUTHORITY, "sha256": r.AUTHORITY_SHA},
        "review_protocol_sha256": r.REVIEW_SHA,
        "registry": {"path": r.REGISTRY, "sha256": r.REGISTRY_SHA},
        "registry_freeze_commit": r.FREEZE_COMMIT, "registry_remote_event": 472,
        "interface_source_sha256": {"src/mise/" + name + ".py": "a" * 64 for name in (
            "reviewer_round2_d_stage1_final_test_runtime", "reviewer_round2_d_stage1_final_test_replay",
            "reviewer_round2_d_stage1_annotations_v2", "reviewer_round2_d_stage1_final_provenance")},
        "private_map_retention": "LOCAL_RESTRICTED_CONTENT_HASH_SIZE_PROVENANCE_ONLY"}


class ScopeTests(unittest.TestCase):
    def test_module_is_model_free(self):
        code = "import sys; from mise import reviewer_round2_d_stage1_final_test_runtime as r; r.install_review_isolation(); assert not any(n=='torch' or n=='mujoco' for n in sys.modules)"
        p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_exact_50_static_identities(self):
        self.assertEqual(r.SEEDS, tuple(range(14131, 14181)))
        for seed in r.SEEDS:
            r.validate_scope("D1_FINAL_TEST_COLLECTION", seed=seed)

    def test_capacity_and_other_splits_denied(self):
        for seed in (14130, 14181, 14200, 15001, True, "14131", None):
            with self.subTest(seed=seed), self.assertRaises(PermissionError):
                r.validate_scope("D1_FINAL_TEST_COLLECTION", seed=seed)

    def test_standalone_continuation_denied(self):
        with self.assertRaises(PermissionError):
            r.validate_scope("D1_FINAL_TEST_SCHEDULE_CONTINUATION", seed=14131)

    def test_embedded_continuation_scope_only(self):
        r.validate_scope("D1_FINAL_TEST_SCHEDULE_CONTINUATION", seed=14131, embedded_continuation=True)

    def test_metadata_cannot_select_seed(self):
        for op in r.ALLOWED[2:]:
            with self.assertRaises(PermissionError):
                r.validate_scope(op, seed=14131)

    def test_training_registry_and_inference_denied(self):
        for op in ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY",
                   "D1_FINAL_TEST_MODEL_INFERENCE", "D1_CONTRAST_RESPONSE_INFERENCE",
                   "D2_SCIENTIFIC_CLOSED_LOOP", "D1_EFFECT_ANALYSIS", "D2_EFFECT_ANALYSIS",
                   "D3_MODEL_POLICY_PROJECTION", "MANUSCRIPT_REVISION", "EXPERIMENT_C", "SECOND_TASK", "unknown"):
            with self.subTest(op=op), self.assertRaises(PermissionError):
                r.validate_scope(op)

    def test_no_fit_arguments(self):
        with self.assertRaises(PermissionError):
            r.validate_scope("DATA_SEAL", cell="P0", fit_seed=42)

    def test_every_runtime_entry_denied_before_file_access(self):
        with patch.object(Path, "read_text", side_effect=AssertionError("Unexpected read")):
            for op in r.ALLOWED:
                kw = {"seed": 14131} if op in r.ALLOWED[:2] else {}
                if op == r.ALLOWED[1]: kw["embedded_continuation"] = True
                with self.subTest(op=op), self.assertRaisesRegex(PermissionError, "PENDING_AUTHOR"):
                    r.authorize_operation(op, "unused", output="unused", **kw)


class ManifestTests(unittest.TestCase):
    def test_valid_review_manifest(self):
        self.assertEqual(r.validate_manifest(document())["status"], r.STATUS)

    def test_no_flag_can_grant_execution(self):
        for flag in r.FLAGS:
            value = document(); value[flag] = True
            with self.subTest(flag=flag), self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_no_missing_flag(self):
        for flag in r.FLAGS:
            value = document(); del value[flag]
            with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_wrong_baseline(self):
        value = document(); value["baseline_repository_head"] = "b" * 40
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_wrong_registry(self):
        value = document(); value["registry"]["sha256"] = "b" * 64
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_wrong_event(self):
        value = document(); value["registry_remote_event"] = 471
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_wrong_freeze_commit(self):
        value = document(); value["registry_freeze_commit"] = "b" * 40
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_no_missing_adapter(self):
        value = document(); value["interface_source_sha256"].pop(next(iter(value["interface_source_sha256"])))
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_source_traversal_forbidden(self):
        value = document(); value["interface_source_sha256"]["src/mise/../bad.py"] = "a" * 64
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_completed_status_forbidden(self):
        value = document(); value["status"] = "FINAL_TEST_COLLECTION_COMPLETE"
        with self.assertRaises(PermissionError): r.validate_manifest(value)

    def test_private_content_publication_forbidden(self):
        value = document(); value["private_map_retention"] = "PUBLIC"
        with self.assertRaises(PermissionError): r.validate_manifest(value)


class NegativeCapabilityTests(unittest.TestCase):
    def test_model_imports_blocked(self):
        for name in ("torch", "torch.nn", "torchvision.models", "mise.learning", "mise.learning.vla"):
            with self.assertRaises(PermissionError): r.review_access_guard("import", (name,))

    def test_simulator_imports_blocked(self):
        for name in ("mujoco", "mujoco._structs", "dm_control", "gymnasium"):
            with self.assertRaises(PermissionError): r.review_access_guard("import", (name,))

    def test_registry_json_allowed(self):
        r.review_access_guard("open", (r.ROOT / r.REGISTRY, "r", 0))

    def test_scientific_checkpoint_reads_blocked(self):
        for name in ("checkpoint.pt", "weights.pth", "weights.safetensors", "model.onnx", "unknown.bin"):
            with self.assertRaises(PermissionError):
                r.review_access_guard("open", (r.ROOT / "artifacts/models" / name, "r", 0))

    def test_imagenet_payload_read_blocked(self):
        with self.assertRaises(PermissionError):
            r.review_access_guard("open", ("/root/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth", "r", 0))

    def test_scientific_state_writes_blocked(self):
        for path in ("data/reviewer_round2_experiment_d_v1/sources/source_14131/records.json",
                     "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json",
                     "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/000473.json"):
            with self.assertRaises(PermissionError): r.review_access_guard("open", (r.ROOT / path, "x", 0))

    def test_synthetic_external_dummy_bytes_allowed(self):
        r.review_access_guard("open", ("/tmp/explicit-synthetic-fixture/checkpoint.pt", "r", 0))

    def test_real_hook_blocks_import_in_fresh_process(self):
        code = "from mise.reviewer_round2_d_stage1_final_test_runtime import install_review_isolation; install_review_isolation(); import torch"
        p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("Model/simulator imports", p.stderr)


if __name__ == "__main__": unittest.main()
