"""Pure interface/ordering tests; no model creation, data collection or fits."""
from __future__ import annotations

import ast
import copy
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_training_runtime as r


def document():
    return {
        "schema": "mise.D.stage1.training-continuation.v1",
        "baseline_repository_head": r.BASE,
        "allowed_operations": list(r.ALLOWED),
        "fit_order": [{"cell": c, "fit_seed": s} for c, s in r.FIT_ORDER],
        "training_authorized": True,
        "model_inference_authorized": False,
        "scientific_analysis_authorized": False,
        "final_test_collection_authorized": False,
        "study_collection_authorized": False,
        "original_stage1_authority": {"path": r.recovery.AUTHORITY, "sha256": r.recovery.AUTHORITY_SHA},
        "recovery_amendment": {"path": r.recovery.AMENDMENT, "sha256": r.AMENDMENT_SHA},
        "recovery_adoption": {"path": r.recovery.ADOPTION, "sha256": r.ADOPTION_SHA},
        "accepted_seal_remote": {"path": r.SEAL_REMOTE, "sha256": r.SEAL_REMOTE_SHA},
        "accepted_training_seal": copy.deepcopy(r.SEALS),
        "approval": {"path": r.APPROVAL, "sha256": "a" * 64},
        "pure_tests": {"path": "artifacts/research/pure-synthetic.json", "sha256": "b" * 64},
        "continuation_source_sha256": {name: "c" * 64 for name in r.REQUIRED_SOURCES},
        "live_preflight_path": r.LIVE_PREFLIGHT,
    }


def state():
    from mise.reviewer_round2_d_stage1_ledger import initial_state
    value = initial_state()
    value.update(tv_seal=copy.deepcopy(r.SEALS), tv_remote={"sequence": 393},
                 accounting_recovery={"descriptor": {"sha256": r.ADOPTION_SHA}})
    value["validation"][14128] = {"status": r.recovery.RECOVERED, "original_outer_exit_code": None,
        "original_outer_exit_status": r.recovery.UNKNOWN, "original_outer_reap_status": r.recovery.UNKNOWN}
    return value


def preflight():
    return {"schema": "mise.D.stage1.training-preflight.v1", "status": "PASS_BEFORE_FIT_1",
        "repository_head": "a" * 40, "remote_head": "a" * 40,
        "authority_sha256": r.recovery.AUTHORITY_SHA, "recovery_amendment_sha256": r.AMENDMENT_SHA,
        "recovery_adoption_sha256": r.ADOPTION_SHA, "training_seal": copy.deepcopy(r.SEALS),
        "preservation_verified": True, "continuation": {"path": r.CONTINUATION, "sha256": "b" * 64}}


class ScopeTests(unittest.TestCase):
    def test_import_is_model_free(self):
        result = subprocess.run([sys.executable, "-B", "-c",
            "import sys; import mise.reviewer_round2_d_stage1_training_runtime; "
            "assert not any(n == 'torch' or n.startswith('torch.') or n == 'mujoco' for n in sys.modules)"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exact_25_training_pairs(self):
        self.assertEqual(len(r.FIT_ORDER), 25)
        for cell, seed in r.FIT_ORDER:
            r.validate_scope("D1_TRAINING" if cell in r.CELLS else "D2_AUGMENTED_TRAINING", cell=cell, fit_seed=seed)

    def test_metadata_scope(self):
        for operation in r.ALLOWED[2:]:
            r.validate_scope(operation)

    def test_all_out_of_scope_operations_rejected_before_checks(self):
        denied = ("D1_TRAIN_COLLECTION", "D1_VALIDATION_COLLECTION", "TRAIN_VALIDATION_SEAL",
            "D1_FINAL_TEST_COLLECTION", "D1_FINAL_TEST_SCHEDULE_CONTINUATION", "D1_FINAL_TEST_MODEL_INFERENCE",
            "D1_CONTRAST_RESPONSE_INFERENCE", "D2_SCIENTIFIC_CLOSED_LOOP", "D1_EFFECT_ANALYSIS", "D2_EFFECT_ANALYSIS",
            "D3_MODEL_POLICY_PROJECTION", "BLIND_ANNOTATION_EXPORT", "DATA_SEAL", "MANUSCRIPT_REVISION", "EXPERIMENT_C", "SECOND_TASK")
        with patch.object(r, "read_continuation") as reader:
            for operation in denied:
                with self.subTest(operation=operation), self.assertRaises(PermissionError):
                    r.authorize_operation(operation, "never-read", output="never-opened")
            reader.assert_not_called()

    def test_no_seed_can_be_selected(self):
        for seed in (14128, 14131, 15001, None):
            if seed is None:
                continue
            with self.assertRaises(PermissionError):
                r.validate_scope("D1_TRAINING", seed=seed, cell="P0", fit_seed=42)

    def test_no_extra_fit_seed(self):
        for seed in (0, 1, 43, "42", True):
            with self.subTest(seed=seed), self.assertRaises(PermissionError):
                r.validate_scope("D1_TRAINING", cell="P0", fit_seed=seed)

    def test_family_mismatch(self):
        for operation, cell in (("D1_TRAINING", "D2_augmented"), ("D2_AUGMENTED_TRAINING", "P1")):
            with self.assertRaises(PermissionError):
                r.validate_scope(operation, cell=cell, fit_seed=42)

    def test_metadata_fit_disallowed(self):
        with self.assertRaises(PermissionError):
            r.validate_scope("MODEL_SELECTION_REGISTRY", cell="P0", fit_seed=42)

    def test_generic_helper_denies_nontraining(self):
        for operation in ("collection", "inference", "analysis", "closed_loop"):
            with self.assertRaises(PermissionError):
                r.authorize(operation, mode="scientific", protocol="unused", output="unused")

    def test_commissioning_denied(self):
        with self.assertRaises(PermissionError):
            r.authorize("training", mode="commissioning", protocol="unused", output="unused")

    def test_module_export_surface_denies_inference(self):
        for name in ("GuardedGate", "predict", "infer_boundary", "seal_model_selection_registry"):
            with self.assertRaises(AttributeError):
                r.__getattr__(name)

    def test_collection_module_denied_without_read(self):
        with patch.object(Path, "read_text", side_effect=AssertionError("unexpected input")):
            with self.assertRaises(PermissionError):
                r.load_frozen_module("collect_reviewer_round2_d1")


class BindingTests(unittest.TestCase):
    def test_exact_document(self):
        self.assertEqual(r.validate_continuation(document())["accepted_training_seal"], r.SEALS)

    def test_changed_frozen_descriptors(self):
        for key in ("original_stage1_authority", "recovery_amendment", "recovery_adoption", "accepted_seal_remote"):
            changed = document(); changed[key]["sha256"] = "f" * 64
            with self.subTest(key=key), self.assertRaises(PermissionError):
                r.validate_continuation(changed)

    def test_changed_training_seal(self):
        for key in r.SEALS:
            changed = document(); changed["accepted_training_seal"][key]["sha256"] = "f" * 64
            with self.assertRaises(PermissionError):
                r.validate_continuation(changed)

    def test_missing_code_binding(self):
        for source in r.REQUIRED_SOURCES:
            changed = document(); changed["continuation_source_sha256"].pop(source)
            with self.assertRaises(PermissionError):
                r.validate_continuation(changed)

    def test_unrestricted_flags_denied(self):
        for key in ("model_inference_authorized", "scientific_analysis_authorized", "final_test_collection_authorized", "study_collection_authorized"):
            changed = document(); changed[key] = True
            with self.assertRaises(PermissionError):
                r.validate_continuation(changed)

    def test_order_changes_denied(self):
        changed = document(); changed["fit_order"][0], changed["fit_order"][1] = changed["fit_order"][1], changed["fit_order"][0]
        with self.assertRaises(PermissionError):
            r.validate_continuation(changed)

    def test_incorrect_approval_denied(self):
        changed = document(); changed["approval"]["path"] = "elsewhere.txt"
        with self.assertRaises(PermissionError):
            r.validate_continuation(changed)

    def test_valid_preflight(self):
        r.validate_live_preflight(preflight())

    def test_failed_preflight(self):
        for key, value in (("status", "FAILED"), ("remote_head", "b" * 40), ("preservation_verified", False),
                           ("authority_sha256", "c" * 64), ("training_seal", {})):
            changed = preflight(); changed[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError):
                r.validate_live_preflight(changed)

    def test_complete_pure_report(self):
        doc = document(); test = "tests/test_reviewer_round2_d_stage1_training_runtime.py"
        report = {"schema": "mise.D.stage1.training-continuation-tests.v1", "status": "PASS",
            "continuation_source_sha256": doc["continuation_source_sha256"], "test_count": 1,
            "results": [{"test": test, "source_sha256": "d" * 64, "passed": True, "return_code": 0, "count": 1}],
            "scientific_collection_training_inference": False, "native_environments_constructed": False, "checkpoints_loaded": False}
        r.validate_test_report(report, doc, source_hashes={test: "d" * 64})
        report["checkpoints_loaded"] = True
        with self.assertRaises(PermissionError):
            r.validate_test_report(report, doc, source_hashes={test: "d" * 64})


class RoutingTests(unittest.TestCase):
    def test_full_original_interface_ast_reversal(self):
        for kind, path in r.SOURCE_PATHS.items():
            tree, proof = r.transform_interface_source(kind, (r.ROOT / path).read_text())
            self.assertTrue(proof["full_AST_reverse_equality"])
            compile(tree, path, "exec")
            if kind == "authority":
                self.assertTrue(any(row["new_module"] == r.RECOVERY_MODULE for row in proof["routes"]))
            if kind == "coordinator":
                self.assertTrue(any("run" in row["names"] for row in proof["routes"]))

    def test_frozen_scientific_ast_double_reversal(self):
        for name in ("train_reviewer_round2_d1", "train_reviewer_round2_d2_augmented", "reviewer_round2_d_models"):
            path = r.ROOT / r.original_bridge.FROZEN_SOURCES[name]
            old, first = r.original_bridge.transform_frozen_source(name, path.read_text())
            new, second = r.transform_interface_source(name, old)
            self.assertTrue(first["scientific_AST_reverse_equality"])
            self.assertTrue(second["full_AST_reverse_equality"])
            compile(new, str(path), "exec")

    def test_split_import_keeps_nonrouted_names(self):
        source = "from mise.reviewer_round2_d_stage1_ledger import ROOT, load_state, append_event\nx=3\n"
        tree, _ = r.transform_interface_source("coordinator", source)
        imports = [node for node in tree.body if isinstance(node, ast.ImportFrom)]
        self.assertEqual([a.name for a in imports[0].names], ["ROOT"])
        self.assertEqual(imports[1].module, r.RECOVERY_MODULE)
        self.assertEqual(tree.body[-1].value.value, 3)

    def test_empty_or_unknown_transform_denied(self):
        for name, source in (("coordinator", "x=3"), ("inference", "x=3")):
            with self.assertRaises(PermissionError):
                r.transform_interface_source(name, source)

    def test_parser_rejects_finaltest_and_sources(self):
        for argv in (("--operation", "D1_FINAL_TEST_COLLECTION", "--authority", "unused"),
                     ("--operation", "D1_TRAINING", "--authority", "unused", "--seed", "14131")):
            with patch("sys.stderr"), self.assertRaises(SystemExit):
                r.parser().parse_args(argv)

    def test_main_no_cpu_fallback_or_metadata_weights(self):
        arguments = ("--operation", "D1_TRAINING", "--authority", "unused", "--cell", "P0", "--fit-seed", "42", "--pretrained-weights", "unused")
        with self.assertRaises(PermissionError):
            r.main([*arguments, "--device", "cpu"])
        with self.assertRaises(PermissionError):
            r.main(["--operation", "MODEL_SELECTION_REGISTRY", "--authority", "unused", "--pretrained-weights", "unused"])

    def test_observer_requires_durable_current_process(self):
        fake = state(); fake["active"] = {"operation": "D1_TRAINING", "started": {"pid": -1}}
        with patch.object(r.recovery, "load_state", return_value=fake), self.assertRaises(PermissionError):
            r._observed_trainer_main(lambda argv: self.fail("trainer should not run"), [])

    def test_trainer_import_is_late_bound_to_live_observer(self):
        captured = r.train_records
        calls = []
        models = types.SimpleNamespace(train_records=lambda *a, **kw: self.fail("stale trainer"))
        with patch.object(r, "load_frozen_module", return_value=models):
            models.train_records = lambda *a, **kw: (calls.append((a, kw)), "observed")[1]
            self.assertEqual(captured("synthetic", cell="P1"), "observed")
        self.assertEqual(calls, [(("synthetic",), {"cell": "P1"})])

    def test_live_trainer_call_is_inside_observer_context(self):
        fake = state(); fake["active"] = {"operation": "D1_TRAINING", "started": {"pid": os.getpid()},
            "assignment_id": "synthetic_fit", "cell": "P0", "fit_seed": 42, "input_seals": copy.deepcopy(r.SEALS)}
        events = []
        @contextmanager
        def observe(module, **kwargs):
            self.assertEqual(kwargs["training_seal"], r.SEALS)
            events.append("enter")
            yield
            events.append("finalize")
        witness = types.ModuleType("mise.reviewer_round2_d_stage1_training_witness")
        witness.installed_observers = observe
        witness.training_access_guard = lambda *a: None
        with patch.dict(sys.modules, {witness.__name__: witness}), \
             patch.object(r.recovery, "load_state", return_value=fake), \
             patch.object(r, "load_frozen_module", return_value=object()), \
             patch.object(r, "_TRAINING_ISOLATION_INSTALLED", False), \
             patch.object(sys, "addaudithook") as install:
            output = r._observed_trainer_main(lambda argv: (events.append("fit"), "done")[1], ["synthetic"])
            install.assert_called_once_with(witness.training_access_guard)
        self.assertEqual(output, "done")
        self.assertEqual(events, ["enter", "fit", "finalize"])

    def test_witness_failure_cannot_become_fit_success(self):
        fake = state(); fake["active"] = {"operation": "D1_TRAINING", "started": {"pid": os.getpid()},
            "assignment_id": "synthetic_fit", "cell": "P0", "fit_seed": 42, "input_seals": copy.deepcopy(r.SEALS)}
        @contextmanager
        def observe(module, **kwargs):
            yield
            raise ValueError("synthetic witness failure")
        witness = types.ModuleType("mise.reviewer_round2_d_stage1_training_witness")
        witness.installed_observers = observe
        witness.training_access_guard = lambda *a: None
        with patch.dict(sys.modules, {witness.__name__: witness}), \
             patch.object(r.recovery, "load_state", return_value=fake), \
             patch.object(r, "load_frozen_module", return_value=object()), \
             patch.object(r, "_TRAINING_ISOLATION_INSTALLED", True), \
             self.assertRaisesRegex(ValueError, "witness failure"):
            r._observed_trainer_main(lambda argv: "completed trainer alone is insufficient", [])

    def test_scope_gate_precedes_private_authority(self):
        with patch.object(r, "_load_private") as private, self.assertRaises(PermissionError):
            r.authorize_operation("D1_FINAL_TEST_COLLECTION", "unused", output="unused")
        private.assert_not_called()

    def test_original_authority_invoked_after_new_barriers(self):
        order = []; fake = state()
        authority = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: (order.append("original"), {"state": fake})[1])
        with patch.object(r, "read_continuation", side_effect=lambda **kw: order.append("continuation")), \
             patch.object(r, "verify_live_preflight", side_effect=lambda **kw: order.append("preflight")), \
             patch.object(r, "_load_private", return_value=authority):
            r.authorize_operation("D1_TRAINING", "unused", output="unused", cell="P0", fit_seed=42, for_claim=True)
        self.assertEqual(order, ["continuation", "preflight", "original"])


class StateTests(unittest.TestCase):
    def test_accepted_recovered_state(self):
        r.validate_continuation_state("D1_TRAINING", state(), cell="P0", fit_seed=42)

    def test_no_normalized_14128(self):
        for key, value in (("status", "GENERATED"), ("original_outer_exit_code", 0), ("original_outer_reap_status", "KNOWN")):
            changed = state(); changed["validation"][14128][key] = value
            with self.assertRaises(PermissionError):
                r.validate_continuation_state("D1_TRAINING", changed)

    def test_finaltest_or_export_state_rejected(self):
        for key in ("final_test", "final_seal", "export"):
            changed = state(); changed[key] = {"synthetic_forbidden": True}
            with self.assertRaises(PermissionError):
                r.validate_continuation_state("D1_TRAINING", changed)

    def test_remote_operation_is_registry_only(self):
        with self.assertRaises(PermissionError):
            r.validate_continuation_state("PROVENANCE_VERIFY", state())
        changed = state(); changed["fits"] = [{"cell": c, "fit_seed": s} for c, s in r.FIT_ORDER]; changed["registry"] = {"synthetic": True}
        r.validate_continuation_state("PROVENANCE_VERIFY", changed)
        changed["registry_remote"] = {"synthetic": True}
        with self.assertRaises(PermissionError):
            r.validate_continuation_state("PROVENANCE_VERIFY", changed)

    def test_state_fit_order_is_exact(self):
        changed = state(); changed["fits"] = [{"cell": "P1", "fit_seed": 42}]
        with self.assertRaises(PermissionError):
            r.validate_continuation_state("D1_TRAINING", changed)

    def test_original_ordering_no_retries(self):
        from mise.reviewer_round2_d_stage1_ledger import assignment_id
        changed = state(); identity = assignment_id("D1_TRAINING", cell="P0", fit_seed=42)
        r.recovery.validate_stage_order("D1_TRAINING", changed, cell="P0", fit_seed=42)
        changed["claims"][identity] = {"synthetic": True}
        with self.assertRaises(PermissionError):
            r.recovery.validate_stage_order("D1_TRAINING", changed, cell="P0", fit_seed=42)

    def test_original_ordering_each_next_pair(self):
        changed = state()
        for index, (cell, seed) in enumerate(r.FIT_ORDER):
            op = "D1_TRAINING" if cell in r.CELLS else "D2_AUGMENTED_TRAINING"
            r.recovery.validate_stage_order(op, changed, cell=cell, fit_seed=seed)
            if index + 1 < len(r.FIT_ORDER):
                next_cell, next_seed = r.FIT_ORDER[index + 1]
                next_op = "D1_TRAINING" if next_cell in r.CELLS else "D2_AUGMENTED_TRAINING"
                with self.assertRaises(PermissionError):
                    r.recovery.validate_stage_order(next_op, changed, cell=next_cell, fit_seed=next_seed)
            changed["fits"].append({"cell": cell, "fit_seed": seed})
        r.recovery.validate_stage_order("MODEL_SELECTION_REGISTRY", changed)

    def test_active_other_fit_blocks(self):
        changed = state(); changed["active"] = {"assignment_id": "fit_P0_42", "operation": "D1_TRAINING"}
        with self.assertRaises(PermissionError):
            r.recovery.validate_stage_order("D1_TRAINING", changed, cell="P1", fit_seed=42)

    def test_failed_state_stops(self):
        changed = state(); changed["stopped"] = {"synthetic_failure": True}
        with self.assertRaises(PermissionError):
            r.recovery.validate_stage_order("D1_TRAINING", changed, cell="P0", fit_seed=42)


if __name__ == "__main__":
    unittest.main()
