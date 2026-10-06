"""Pure SYNTHETIC execution-routing tests; no worker/model/simulator runs."""
import ast
import copy
from contextlib import redirect_stderr
import io
from pathlib import Path
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_final_test_execution_runtime as runtime


class ScopeTests(unittest.TestCase):
    def test_exact_fifty_seeds(self):
        for seed in range(14131, 14181): runtime.validate_scope("D1_FINAL_TEST_COLLECTION", seed=seed)

    def test_capacity_train_validation_and_noninteger_rejected(self):
        for seed in (14001, 14128, 14130, 14181, 14200, True, 14131.0, None):
            with self.subTest(seed=seed), self.assertRaises(PermissionError):
                runtime.validate_scope("D1_FINAL_TEST_COLLECTION", seed=seed)

    def test_three_metadata_operations(self):
        for op in runtime.ALLOWED[2:]: runtime.validate_scope(op)

    def test_metadata_seed_rejected(self):
        for op in runtime.ALLOWED[2:]:
            with self.subTest(op=op), self.assertRaises(PermissionError): runtime.validate_scope(op, seed=14131)

    def test_continuation_only_embedded(self):
        with self.assertRaises(PermissionError): runtime.validate_scope("D1_FINAL_TEST_SCHEDULE_CONTINUATION", seed=14131)
        runtime.validate_scope("D1_FINAL_TEST_SCHEDULE_CONTINUATION", seed=14131, embedded_continuation=True)

    def test_other_operation_cannot_impersonate_embedded(self):
        with self.assertRaises(PermissionError): runtime.validate_scope("D1_FINAL_TEST_COLLECTION", seed=14131, embedded_continuation=True)

    def test_all_forbidden_work_denied_before_authority_access(self):
        forbidden = ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY", "D1_FINAL_TEST_MODEL_INFERENCE",
            "D1_CONTRAST_RESPONSE_INFERENCE", "D2_SCIENTIFIC_CLOSED_LOOP", "D1_EFFECT_ANALYSIS", "D2_EFFECT_ANALYSIS",
            "D3_MODEL_POLICY_PROJECTION", "MANUSCRIPT_REVISION", "EXPERIMENT_C", "SECOND_TASK")
        with patch.object(runtime, "verify_execution_inputs", side_effect=AssertionError("scope must fail first")):
            for op in forbidden:
                with self.subTest(op=op), self.assertRaises(PermissionError): runtime.authorize_operation(op, output="unused")

    def test_fit_parameters_rejected(self):
        for kwargs in ({"cell": "P0"}, {"fit_seed": 42}):
            with self.subTest(kwargs=kwargs), self.assertRaises(PermissionError):
                runtime.validate_scope("D1_FINAL_TEST_COLLECTION", seed=14131, **kwargs)

    def test_order_cannot_be_disabled(self):
        with self.assertRaises(PermissionError): runtime.authorize_operation("DATA_SEAL", output="unused", check_order=False)

    def test_generic_scientific_expansion_rejected(self):
        for operation, mode, population in (("training", "scientific", "d1"), ("inference", "scientific", "d1"),
                ("analysis", "scientific", "d1"), ("collection", "commissioning", "d1"), ("collection", "scientific", "d2")):
            with self.subTest(operation=operation, mode=mode), self.assertRaises(PermissionError):
                runtime.authorize(operation, mode=mode, protocol="unused", output="unused", population=population)


class GuardTests(unittest.TestCase):
    def test_model_imports_rejected(self):
        for name in ("torch", "torch.nn", "torchvision", "mise.learning.vla_planner", "openvino", "onnxruntime"):
            with self.subTest(name=name), self.assertRaises(PermissionError): runtime.execution_access_guard("import", (name,))

    def test_native_import_permitted_only_by_execution_guard(self):
        runtime.execution_access_guard("import", ("mujoco",))
        runtime.execution_access_guard("import", ("dm_control",))

    def test_checkpoint_formats_denied(self):
        for suffix in (".pt", ".pth", ".onnx", ".safetensors", ".ckpt", ".PT"):
            with self.subTest(suffix=suffix), self.assertRaises(PermissionError):
                runtime.execution_access_guard("open", (str(runtime.ROOT / ("SYNTHETIC" + suffix)), "rb", 0))

    def test_nonjson_model_namespace_denied(self):
        for name in ("checkpoint.bin", "model.xml", "README.md"):
            with self.subTest(name=name), self.assertRaises(PermissionError):
                runtime.execution_access_guard("open", (str(runtime.ROOT / "artifacts/models" / name), "rb", 0))

    def test_metadata_json_allowed_for_checkpoint_free_replay(self):
        for name in ("model_selection_registry.json", "training_provenance.json", "epoch_01.json"):
            runtime.execution_access_guard("open", (str(runtime.ROOT / "artifacts/models/SYNTHETIC" / name), "r", 0))

    def test_physical_snapshots_not_model_payloads(self):
        runtime.execution_access_guard("open", (str(runtime.ROOT / "data/SYNTHETIC/snapshot_B3.pkl.gz"), "rb", 0))

    def test_export_denies_outcome_read_and_hash_open(self):
        for name in ("data/SYNTHETIC/sealed_outcomes/branch.json", "data/SYNTHETIC/manifests/continuation_outcome_seal.json"):
            for mode in ("r", "rb"):
                with self.subTest(name=name, mode=mode), self.assertRaises(PermissionError):
                    runtime.export_access_guard("open", (str(runtime.ROOT / name), mode, 0))

    def test_export_allows_observation_and_receipt_metadata(self):
        for name in ("data/SYNTHETIC/native_rgb/branch.png", "data/SYNTHETIC/records.json", "artifacts/SYNTHETIC/outcome_acceptance.json"):
            runtime.export_access_guard("open", (str(runtime.ROOT / name), "rb", 0))


class PrivateRoutingTests(unittest.TestCase):
    def test_all_eight_actual_interfaces_reverse_exactly_without_execution(self):
        for kind in runtime.SOURCE_PATHS:
            with self.subTest(kind=kind):
                path, source = runtime._verified_source(kind)
                tree, proof = runtime.transform_interface_source(kind, source)
                self.assertTrue(proof["full_AST_reverse_equality"])
                self.assertTrue(proof["routes"])
                compile(tree, str(path), "exec")

    def test_unknown_kind_denied(self):
        with self.assertRaises(PermissionError): runtime.transform_interface_source("model", "pass")

    def test_missing_route_denied(self):
        with self.assertRaises(PermissionError): runtime.transform_interface_source("coordinator", "value=1")

    def test_collector_scientific_body_and_worker_expression_unchanged(self):
        _, source = runtime._verified_source("collector")
        tree, _ = runtime.transform_interface_source("collector", source)
        original = ast.parse(source)
        before = next(node for node in original.body if isinstance(node, ast.FunctionDef) and node.name == "run")
        after = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "run")
        self.assertEqual(ast.dump(before, include_attributes=False), ast.dump(after, include_attributes=False))

    def test_replay_only_authorizer_import_is_routed(self):
        _, source = runtime._verified_source("replay")
        _, proof = runtime.transform_interface_source("replay", source)
        self.assertEqual(len(proof["routes"]), 1)
        self.assertEqual(proof["routes"][0]["names"], ["authorize_operation"])
        tree, _ = runtime.transform_interface_source("replay", source)
        routed = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == runtime.MODULE]
        self.assertEqual([(alias.name, alias.asname) for alias in routed[0].names],
                         [("authorize_append_operation", "authorize_operation")])

    def test_reviewed_exporter_relative_import_routed_absolutely(self):
        _, source = runtime._verified_source("annotations")
        tree, _ = runtime.transform_interface_source("annotations", source)
        routed = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == runtime.MODULE]
        self.assertEqual(len(routed), 1); self.assertEqual(routed[0].level, 0)

    def test_private_collector_file_routes_worker_without_ast_mutation(self):
        with patch.dict(runtime._CACHE, {}, clear=True):
            module = runtime._load_private("collector")
            self.assertEqual(module.__file__, str(runtime.ROOT / runtime.SCRIPT))
            self.assertIs(module.authorize, runtime.authorize)

    def test_private_authority_keeps_full_original_guard_body(self):
        with patch.dict(runtime._CACHE, {}, clear=True):
            module = runtime._load_private("authority")
            self.assertIsNot(module.authorize_operation, runtime.original_authority.authorize_operation)
            self.assertIs(module.read_authority.__globals__["validate_authority_document"], module.validate_authority_document)
            self.assertEqual(module.authorize_operation.__code__.co_argcount,
                             runtime.original_authority.authorize_operation.__code__.co_argcount)

    def test_original_modules_not_monkeypatched(self):
        self.assertIs(runtime.original_bridge.authorize.__globals__["authorize_operation"], runtime.original_authority.authorize_operation)
        self.assertIs(runtime.reviewed_replay.validate_stage_order.__globals__["v1"], runtime.reviewed_replay.v1)

    def test_model_module_load_denied(self):
        for name in ("reviewer_round2_d_models", "train_reviewer_round2_d1", "arbitrary"):
            with self.subTest(name=name), self.assertRaises(PermissionError): runtime.load_frozen_module(name)


class SyntheticAuthorizationTests(unittest.TestCase):
    def synthetic_guard(self):
        return {"authority_sha256": runtime.reviewed_replay.recovery.AUTHORITY_SHA,
                "protocol_sha256": runtime.reviewed_replay.recovery.AUTHORITY_SHA,
                "document": {"population": "SYNTHETIC_FROZEN_FULL_DOCUMENT"},
                "authority_document": {"SYNTHETIC": True}, "state": {"active": None},
                "purpose": "SCIENTIFIC", "physical_contract": "SYNTHETIC_UNFILTERED"}

    def test_uncommitted_or_missing_preflight_denies_before_private_authority(self):
        with patch.object(runtime, "verify_execution_inputs", side_effect=PermissionError("not published")), \
             patch.object(runtime, "_load_private", side_effect=AssertionError("Must not reach original gate")):
            with self.assertRaises(PermissionError): runtime.authorize_operation("D1_FINAL_TEST_COLLECTION", output="unused", seed=14131)

    def test_complete_original_guard_preserved(self):
        guard = self.synthetic_guard()
        private = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: copy.deepcopy(guard))
        with patch.object(runtime, "verify_execution_inputs", return_value=({"SYNTHETIC": "authority"}, {"SYNTHETIC": "preflight"})), \
             patch.object(runtime, "_load_private", return_value=private):
            result = runtime.authorize_operation("D1_FINAL_TEST_COLLECTION", output="unused", seed=14131)
        for key, value in guard.items(): self.assertEqual(result[key], value)

    def test_new_claim_checks_stale_workers(self):
        private = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: self.synthetic_guard())
        with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
             patch.object(runtime, "_load_private", return_value=private), \
             patch.object(runtime, "assert_no_stale_task_workers", side_effect=PermissionError("stale")):
            with self.assertRaisesRegex(PermissionError, "stale"):
                runtime.authorize_operation("D1_FINAL_TEST_COLLECTION", output="unused", seed=14131, for_claim=True)

    def test_claim_cannot_relaunch_active(self):
        guard = self.synthetic_guard(); guard["state"]["active"] = {"assignment_id": "source_14131"}
        private = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: guard)
        with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
             patch.object(runtime, "_load_private", return_value=private):
            with self.assertRaisesRegex(PermissionError, "relaunched"):
                runtime.authorize_operation("D1_FINAL_TEST_COLLECTION", output="unused", seed=14131, for_claim=True)

    def test_original_authority_hash_cannot_change(self):
        guard = self.synthetic_guard(); guard["authority_sha256"] = "0" * 64
        private = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: guard)
        with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
             patch.object(runtime, "_load_private", return_value=private):
            with self.assertRaises(PermissionError): runtime.authorize_operation("DATA_SEAL", output="unused")

    def test_append_requires_private_context(self):
        with self.assertRaises(PermissionError): runtime.authorize_append_operation("DATA_SEAL", "unused", output=None)

    def test_remote_and_recovery_appends_denied(self):
        for kind, op in (("REMOTE", "PROVENANCE_VERIFY"), ("RECOVERY", "D1_FINAL_TEST_COLLECTION"), ("CLAIM", "D1_TRAINING")):
            with self.subTest(kind=kind), self.assertRaises(PermissionError):
                runtime.append_event("unused", {"kind": kind, "operation": op})

    def test_append_context_reset_on_failure(self):
        private = types.SimpleNamespace(append_event=lambda *a, **k: (_ for _ in ()).throw(PermissionError("synthetic")))
        with patch.object(runtime, "_load_private", return_value=private):
            with self.assertRaises(PermissionError): runtime.append_event("unused", {"kind": "CLAIM", "operation": "DATA_SEAL"})
        self.assertIsNone(runtime._APPEND_CONTEXT.get())

    def test_claim_append_uses_full_gate(self):
        payload = {"kind": "CLAIM", "operation": "D1_FINAL_TEST_COLLECTION"}
        token = runtime._APPEND_CONTEXT.set(payload)
        try:
            with patch.object(runtime, "authorize_operation", return_value={"SYNTHETIC": True}) as gate:
                runtime.authorize_append_operation(payload["operation"], "unused", output="unused", seed=14131, for_claim=True)
                self.assertTrue(gate.call_args.kwargs["for_claim"])
        finally: runtime._APPEND_CONTEXT.reset(token)

    def test_start_and_terminal_use_existing_active_not_next_source_order(self):
        active = {"operation": "D1_FINAL_TEST_COLLECTION", "assignment_id": "source_14131", "seed": 14131,
            "cell": None, "fit_seed": None, "output": "data/SYNTHETIC/source_14131", "no_retry": True,
            "authority_sha256": runtime.reviewed_replay.recovery.AUTHORITY_SHA}
        for kind in ("START", "TERMINAL"):
            token = runtime._APPEND_CONTEXT.set({"kind": kind, "operation": active["operation"], "assignment_id": active["assignment_id"]})
            try:
                with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
                     patch.object(runtime.original_authority, "read_authority", return_value=({}, {}, Path("SYNTHETIC.yaml"))), \
                     patch.object(runtime.original_authority, "sha256", return_value=active["authority_sha256"]), \
                     patch.object(runtime.original_authority, "validate_permission"), \
                     patch.object(runtime.original_authority, "validate_assignment"), \
                     patch.object(runtime, "load_state", return_value={"active": active, "stopped": False}), \
                     patch.object(runtime, "validate_stage_order", side_effect=AssertionError("Do not rerun next-source gate")), \
                     patch.object(runtime, "authorize_operation", side_effect=AssertionError("Do not recurse to ordinary gate")):
                    result = runtime.authorize_append_operation(active["operation"], "unused", output=None)
                    self.assertEqual(result["active"], active)
            finally: runtime._APPEND_CONTEXT.reset(token)


class PureCliTests(unittest.TestCase):
    def test_parser_has_no_batch_model_or_alternative_output(self):
        for argv in (["--operation", "D1_TRAINING", "--authority", "unused"],
                     ["--operation", "D1_FINAL_TEST_SCHEDULE_CONTINUATION", "--authority", "unused", "--seed", "14131"],
                     ["--operation", "D1_FINAL_TEST_COLLECTION", "--authority", "unused", "--seed", "14181"],
                     ["--operation", "DATA_SEAL", "--authority", "unused", "--output", "other"]):
            with self.subTest(argv=argv), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): runtime.parser().parse_args(argv)

    def test_source_dispatch_uses_original_coordinator_not_batch(self):
        original = types.SimpleNamespace(main=lambda argv: {"SYNTHETIC": argv})
        argv = ["--operation", "D1_FINAL_TEST_COLLECTION", "--authority", "unused", "--seed", "14131"]
        with patch.object(runtime, "install_execution_isolation"), patch.object(runtime, "_load_private", return_value=original) as load:
            self.assertEqual(runtime.main(argv), {"SYNTHETIC": argv})
        load.assert_called_once_with("coordinator")

    def test_provenance_never_enters_old_remote_branch(self):
        argv = ["--operation", "PROVENANCE_VERIFY", "--authority", "unused"]
        with patch.object(runtime, "install_execution_isolation"), patch.object(runtime, "authorize_operation"), \
             patch.object(runtime, "verify_final_state", return_value={"status": "SYNTHETIC"}) as verify, \
             patch.object(runtime, "_load_private", side_effect=AssertionError("No old coordinator REMOTE")), \
             patch("builtins.print"):
            runtime.main(argv)
        verify.assert_called_once_with(publish=True)

    def test_provenance_child_denied(self):
        with patch.object(runtime, "install_execution_isolation"), self.assertRaises(PermissionError):
            runtime.main(["--operation", "PROVENANCE_VERIFY", "--authority", "unused", "--child"])

    def test_final_verifier_requires_execution_inputs_before_loading(self):
        with patch.object(runtime, "verify_execution_inputs", side_effect=PermissionError("no authority")), \
             patch.object(runtime, "_load_private", side_effect=AssertionError("Not before authority")):
            with self.assertRaises(PermissionError): runtime.verify_final_state(publish=True)

    def test_direct_final_verifier_also_installs_payload_isolation(self):
        private = types.SimpleNamespace(verify_final_state=lambda **kwargs: {"SYNTHETIC": kwargs})
        with patch.object(runtime, "verify_execution_inputs", return_value=({}, {})), \
             patch.object(runtime, "install_execution_isolation") as isolation, \
             patch.object(runtime, "_load_private", return_value=private):
            result = runtime.verify_final_state(publish=False)
        isolation.assert_called_once_with()
        self.assertFalse(result["SYNTHETIC"]["publish"])


if __name__ == "__main__":
    unittest.main()
