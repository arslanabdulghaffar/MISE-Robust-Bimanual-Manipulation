"""Pure/synthetic recovery-aware continuation regressions; never run science."""
import ast
import copy
import io
import json
from contextlib import contextmanager, redirect_stderr
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_recovered_runtime as runtime
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from mise import reviewer_round2_d_stage1_ledger as ledger
from test_reviewer_round2_d_stage1_recovery_ordering import build_test_fixture


def recovered_fixture():
    state = recovery.apply_recovery(**build_test_fixture())
    state["accounting_recovery"]["descriptor"] = {"path": recovery.ADOPTION, "sha256": runtime.ADOPTION_SHA}
    return state


def continuation_fixture():
    return {
        "schema": "mise.D.stage1.recovered-continuation.v1",
        "status": "VALIDATION_14129_14130_AND_TRAIN_VALIDATION_SEAL_ONLY",
        "baseline_repository_head": runtime.BASE,
        "allowed_operations": list(runtime.ALLOWED), "validation_seeds": [14129, 14130],
        "training_authorized": False, "model_inference_authorized": False,
        "scientific_analysis_authorized": False, "final_test_collection_authorized": False,
        "original_stage1_authority": {"path": recovery.AUTHORITY, "sha256": recovery.AUTHORITY_SHA},
        "recovery_amendment": {"path": recovery.AMENDMENT, "sha256": runtime.AMENDMENT_SHA},
        "recovery_adoption": {"path": recovery.ADOPTION, "sha256": runtime.ADOPTION_SHA},
        "continuation_source_sha256": {name: "a" * 64 for name in runtime.CONTINUATION_SOURCES},
        "live_preflight_path": runtime.LIVE_PREFLIGHT,
    }


class NarrowScope(unittest.TestCase):
    def test_only_two_collection_seeds(self):
        for seed in (14129, 14130):
            runtime.validate_scope("D1_VALIDATION_COLLECTION", seed=seed)

    def test_seal_and_remote_only_metadata(self):
        for op in runtime.ALLOWED[1:]:
            runtime.validate_scope(op)

    def test_14128_cannot_be_reclaimed(self):
        with self.assertRaises(PermissionError):
            runtime.validate_scope("D1_VALIDATION_COLLECTION", seed=14128)

    def test_other_seeds_never_authorized(self):
        for seed in (14001, 14101, 14127, 14131, 14180, 14181, None, True, 14129.0):
            with self.subTest(seed=seed), self.assertRaises(PermissionError):
                runtime.validate_scope("D1_VALIDATION_COLLECTION", seed=seed)

    def test_training_never_authorized_even_after_seal(self):
        for op in ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY"):
            with self.assertRaises(PermissionError):
                runtime.validate_scope(op)

    def test_other_stages_denied(self):
        for op in ("DATA_SEAL", "D1_FINAL_TEST_COLLECTION", "D1_TRAIN_COLLECTION", "D2_SCIENTIFIC_CLOSED_LOOP",
                   "D1_EFFECT_ANALYSIS", "D3_MODEL_POLICY_PROJECTION", "MANUSCRIPT_REVISION"):
            with self.assertRaises(PermissionError):
                runtime.validate_scope(op)

    def test_fit_arguments_denied(self):
        for kwargs in ({"cell": "P0"}, {"fit_seed": 42}):
            with self.assertRaises(PermissionError):
                runtime.validate_scope("D1_VALIDATION_COLLECTION", seed=14129, **kwargs)

    def test_metadata_cannot_select_source(self):
        for op in runtime.ALLOWED[1:]:
            with self.assertRaises(PermissionError):
                runtime.validate_scope(op, seed=14129)

    def test_generic_inference_and_training_denied_before_access(self):
        for op in ("inference", "training", "analysis"):
            with self.assertRaises(PermissionError):
                runtime.authorize(op, mode="scientific", protocol="unused", output="unused")


class RecoveredOrdering(unittest.TestCase):
    def setUp(self):
        self.state = recovered_fixture()

    def test_baseline_accounting_exact(self):
        self.assertEqual(len(self.state["train"]), 100)
        self.assertEqual(sum(r["status"] == "GENERATED" for r in self.state["validation"].values()), 27)
        self.assertEqual(sum(r["status"] == recovery.RECOVERED for r in self.state["validation"].values()), 1)
        self.assertEqual(set(ledger.SPLITS["validation"]) - set(self.state["validation"]), {14129, 14130})
        self.assertIsNone(self.state["active"])

    def test_14129_is_next(self):
        recovery.validate_stage_order("D1_VALIDATION_COLLECTION", self.state, seed=14129)
        runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14129)

    def test_14130_before_14129_denied(self):
        with self.assertRaises(PermissionError):
            runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14130)

    def test_14130_requires_normal_generated_14129(self):
        for status in (recovery.RECOVERED, "TECHNICAL_MISSING", "FAILED", "INTEGRITY_FAILURE"):
            self.state["validation"][14129] = {"status": status}
            with self.subTest(status=status), self.assertRaises(PermissionError):
                runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14130)

    def test_14130_after_normal_14129_allowed(self):
        self.state["validation"][14129] = {"status": "GENERATED"}
        recovery.validate_stage_order("D1_VALIDATION_COLLECTION", self.state, seed=14130)
        runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14130)

    def test_seal_blocked_at_28(self):
        self.assertFalse(recovery.terminal_population(self.state, "validation"))
        with self.assertRaises(PermissionError):
            recovery.validate_stage_order("TRAIN_VALIDATION_SEAL", self.state)

    def test_seal_blocked_at_29(self):
        self.state["validation"][14129] = {"status": "GENERATED"}
        with self.assertRaises(PermissionError):
            recovery.validate_stage_order("TRAIN_VALIDATION_SEAL", self.state)

    def test_seal_eligible_at_29_normal_plus_one_recovered(self):
        self.state["validation"].update({seed: {"status": "GENERATED"} for seed in (14129, 14130)})
        self.assertTrue(recovery.terminal_population(self.state, "validation"))
        recovery.validate_stage_order("TRAIN_VALIDATION_SEAL", self.state)

    def test_recovery_status_must_not_be_converted_to_normal(self):
        self.state["validation"][14128]["status"] = "GENERATED"
        with self.assertRaises(PermissionError):
            runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14129)

    def test_overlay_binding_must_be_exact(self):
        self.state["accounting_recovery"]["descriptor"]["sha256"] = "0" * 64
        with self.assertRaises(PermissionError):
            runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", self.state, seed=14129)

    def test_remote_before_seal_denied(self):
        with self.assertRaises(PermissionError):
            runtime.validate_continuation_state("PROVENANCE_VERIFY", self.state)

    def test_only_first_tv_remote_authorized(self):
        self.state["tv_seal"] = {"fixture": True}
        runtime.validate_continuation_state("PROVENANCE_VERIFY", self.state)
        self.state["tv_remote"] = {"fixture": True}
        with self.assertRaises(PermissionError):
            runtime.validate_continuation_state("PROVENANCE_VERIFY", self.state)

    def test_no_later_stage_state(self):
        for key in ("fits", "final_test", "registry"):
            state = copy.deepcopy(self.state)
            state[key] = {"fixture": True}
            with self.assertRaises(PermissionError):
                runtime.validate_continuation_state("D1_VALIDATION_COLLECTION", state, seed=14129)

    def test_original_training_barrier_still_required(self):
        self.state["validation"].update({seed: {"status": "GENERATED"} for seed in (14129, 14130)})
        self.state["tv_seal"] = {"fixture": True}
        with self.assertRaises(PermissionError):
            recovery.validate_stage_order("D1_TRAINING", self.state, cell="P0", fit_seed=42)


class ImportRouting(unittest.TestCase):
    def test_authority_routes_only_two_accounting_imports(self):
        path = runtime.ROOT / runtime.SOURCE_PATHS["authority"]
        tree, proof = runtime.transform_interface_source("authority", path.read_text())
        self.assertTrue(proof["full_AST_reverse_equality"])
        self.assertEqual(len(proof["routes"]), 1)
        self.assertEqual(proof["routes"][0]["names"], ["load_state", "validate_stage_order"])
        imports = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertTrue(any(n.module == "mise.reviewer_round2_d_stage1_ledger" and [a.name for a in n.names] == ["assignment_id"] for n in imports))

    def test_coordinator_retains_strict_terminal_validator(self):
        tree, proof = runtime.transform_interface_source("coordinator", (runtime.ROOT / runtime.SOURCE_PATHS["coordinator"]).read_text())
        self.assertTrue(proof["full_AST_reverse_equality"])
        imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertTrue(any(n.module == "mise.reviewer_round2_d_stage1_ledger" and "verify_terminal" in [a.name for a in n.names] for n in imports))
        routed = [n for n in imports if n.module == runtime.RECOVERY_MODULE]
        self.assertEqual([a.name for n in routed for a in n.names], ["append_event", "load_state"])

    def test_coordinator_seal_uses_versioned_interface(self):
        tree, _ = runtime.transform_interface_source("coordinator", (runtime.ROOT / runtime.SOURCE_PATHS["coordinator"]).read_text())
        self.assertTrue(any(isinstance(n, ast.ImportFrom) and n.module == runtime.SEAL_MODULE for n in ast.walk(tree)))

    def test_collector_keeps_scientific_ast(self):
        name = "collect_reviewer_round2_d1"
        source = (runtime.ROOT / runtime.original_bridge.FROZEN_SOURCES[name]).read_text()
        old, oldproof = runtime.original_bridge.transform_frozen_source(name, source)
        _, proof = runtime.transform_interface_source(name, old)
        self.assertTrue(oldproof["scientific_AST_reverse_equality"])
        self.assertTrue(proof["full_AST_reverse_equality"])
        self.assertEqual([c["names"] for c in proof["routes"] if c["kind"] == "import"], [["authorize"]])
        self.assertEqual(sum(c["kind"] == "worker" for c in proof["routes"]), 1)

    def test_sealer_keeps_scientific_ast(self):
        name = "seal_reviewer_round2_d_data"
        source = (runtime.ROOT / runtime.original_bridge.FROZEN_SOURCES[name]).read_text()
        old, oldproof = runtime.original_bridge.transform_frozen_source(name, source)
        _, proof = runtime.transform_interface_source(name, old)
        self.assertTrue(oldproof["scientific_AST_reverse_equality"])
        self.assertTrue(proof["full_AST_reverse_equality"])
        self.assertEqual([c["names"] for c in proof["routes"]], [["authorize"]])

    def test_private_authority_does_not_patch_original_module(self):
        original = runtime.original_authority.authorize_operation
        adapted = runtime._load_private("authority")
        self.assertIs(runtime.original_authority.authorize_operation, original)
        self.assertIsNot(adapted.authorize_operation, original)

    def test_private_coordinator_uses_new_child_path(self):
        adapted = runtime._load_private("coordinator")
        self.assertEqual(adapted.__file__, str(runtime.ROOT / runtime.SCRIPT))
        self.assertIs(adapted.load_state, recovery.load_state)
        self.assertIs(adapted.append_event, recovery.append_event)
        self.assertIs(adapted.verify_terminal, ledger.verify_terminal)

    def test_no_models_can_be_loaded(self):
        for name in ("train_reviewer_round2_d1", "train_reviewer_round2_d2_augmented", "reviewer_round2_d_models", "other"):
            with self.assertRaises(PermissionError):
                runtime.load_frozen_module(name)

    def test_unknown_transform_source_denied(self):
        with self.assertRaises(PermissionError):
            runtime.transform_interface_source("other", "pass")


class ContinuationBinding(unittest.TestCase):
    def test_exact_document(self):
        document = continuation_fixture()
        self.assertIs(runtime.validate_continuation(document), document)

    def test_wrong_baseline(self):
        document = continuation_fixture(); document["baseline_repository_head"] = "0" * 40
        with self.assertRaises(PermissionError): runtime.validate_continuation(document)

    def test_changed_recovery_hash(self):
        for key in ("recovery_amendment", "recovery_adoption", "original_stage1_authority"):
            document = continuation_fixture(); document[key]["sha256"] = "0" * 64
            with self.assertRaises(PermissionError): runtime.validate_continuation(document)

    def test_added_scientific_permission(self):
        for key in ("training_authorized", "model_inference_authorized", "scientific_analysis_authorized", "final_test_collection_authorized"):
            document = continuation_fixture(); document[key] = True
            with self.assertRaises(PermissionError): runtime.validate_continuation(document)

    def test_expanded_seed_or_operation_denied(self):
        for key, value in (("validation_seeds", [14128, 14129, 14130]), ("allowed_operations", list(runtime.ALLOWED) + ["D1_TRAINING"])):
            document = continuation_fixture(); document[key] = value
            with self.assertRaises(PermissionError): runtime.validate_continuation(document)

    def test_source_registry_closed(self):
        document = continuation_fixture(); document["continuation_source_sha256"]["arbitrary.py"] = "a" * 64
        with self.assertRaises(PermissionError): runtime.validate_continuation(document)
        document = continuation_fixture(); del document["continuation_source_sha256"][runtime.SCRIPT]
        with self.assertRaises(PermissionError): runtime.validate_continuation(document)

    def test_preflight_path_cannot_be_overridden(self):
        document = continuation_fixture(); document["live_preflight_path"] = "arbitrary.json"
        with self.assertRaises(PermissionError): runtime.validate_continuation(document)


class TestReportBinding(unittest.TestCase):
    def setUp(self):
        self.document = continuation_fixture()
        self.hashes = {name: "b" * 64 for name in runtime.EXPECTED_TESTS}
        self.report = {
            "schema": "mise.D.stage1.recovered-continuation-tests.v1",
            "status": "PASS", "purpose": "PURE_SYNTHETIC_VALIDATION",
            "continuation_source_sha256": copy.deepcopy(self.document["continuation_source_sha256"]),
            "results": [{"test": name, "source_sha256": self.hashes[name], "count": 1,
                         "passed": True, "return_code": 0} for name in runtime.EXPECTED_TESTS],
            "test_count": len(runtime.EXPECTED_TESTS),
            "source14128_and_original_ledger_bytes_unchanged": True,
            "scientific_collection_training_inference": False,
            "native_environments_constructed": False, "checkpoints_loaded": False,
        }

    def validate(self):
        runtime.validate_test_report(self.report, self.document, source_hashes=self.hashes)

    def test_exact_complete_pure_report(self):
        self.validate()

    def test_omitted_prior_suite_denied(self):
        self.report["results"].pop(0)
        with self.assertRaises(PermissionError): self.validate()

    def test_failed_suite_denied(self):
        self.report["results"][-1]["passed"] = False
        with self.assertRaises(PermissionError): self.validate()

    def test_wrong_test_source_hash_denied(self):
        self.report["results"][-1]["source_sha256"] = "0" * 64
        with self.assertRaises(PermissionError): self.validate()

    def test_wrong_continuation_source_hash_denied(self):
        self.report["continuation_source_sha256"][runtime.SCRIPT] = "0" * 64
        with self.assertRaises(PermissionError): self.validate()

    def test_wrong_count_denied(self):
        self.report["test_count"] += 1
        with self.assertRaises(PermissionError): self.validate()

    def test_preservation_must_pass(self):
        self.report["source14128_and_original_ledger_bytes_unchanged"] = False
        with self.assertRaises(PermissionError): self.validate()

    def test_no_science_test_report_required(self):
        for flag in ("scientific_collection_training_inference", "native_environments_constructed", "checkpoints_loaded"):
            self.report[flag] = True
            with self.assertRaises(PermissionError): self.validate()
            self.report[flag] = False


class RuntimeGuard(unittest.TestCase):
    def test_forbidden_operation_denied_before_bindings_or_science(self):
        with patch.object(runtime, "read_continuation") as reader, self.assertRaises(PermissionError):
            runtime.authorize_operation("D1_TRAINING", "fixture", output="fixture")
        reader.assert_not_called()

    def test_accepted_operation_preserves_every_original_gate_argument(self):
        guard = {"state": recovered_fixture(), "synthetic": True}
        adapted = types.SimpleNamespace(authorize_operation=unittest.mock.Mock(return_value=guard))
        with patch.object(runtime, "read_continuation") as binding, patch.object(runtime, "verify_live_preflight") as preflight, \
                patch.object(runtime, "_load_private", return_value=adapted):
            value = runtime.authorize_operation("D1_VALIDATION_COLLECTION", "fixture", output="fixture", seed=14129, for_claim=True)
        self.assertIs(value, guard)
        binding.assert_called_once_with(root=runtime.ROOT)
        preflight.assert_called_once_with(root=runtime.ROOT)
        adapted.authorize_operation.assert_called_once_with("D1_VALIDATION_COLLECTION", "fixture", output="fixture",
            seed=14129, cell=None, fit_seed=None, root=runtime.ROOT, check_order=True,
            embedded_continuation=False, for_claim=True)

    def test_missing_preflight_denies_before_authority_or_science(self):
        with patch.object(runtime, "read_continuation"), patch.object(runtime, "verify_live_preflight", side_effect=PermissionError("No preflight")), \
                patch.object(runtime, "_load_private") as loader, self.assertRaises(PermissionError):
            runtime.authorize_operation("D1_VALIDATION_COLLECTION", "fixture", output="fixture", seed=14129)
        loader.assert_not_called()

    def test_wrong_runtime_root_denied(self):
        with patch.object(runtime, "read_continuation") as binding, self.assertRaises(PermissionError):
            runtime.authorize_operation("D1_VALIDATION_COLLECTION", "fixture", output="fixture", seed=14129, root="/tmp")
        binding.assert_not_called()

    def test_original_authority_failure_not_bypassed(self):
        adapted = types.SimpleNamespace(authorize_operation=unittest.mock.Mock(side_effect=PermissionError("Original authority denial")))
        with patch.object(runtime, "read_continuation"), patch.object(runtime, "verify_live_preflight"), \
                patch.object(runtime, "_load_private", return_value=adapted), self.assertRaisesRegex(PermissionError, "Original authority denial"):
            runtime.authorize_operation("D1_VALIDATION_COLLECTION", "fixture", output="fixture", seed=14129)


class FutureRecoveryEventBindings(unittest.TestCase):
    """Exercise real append/replay header checks, mocking historical evidence only."""
    def append_fixture(self, root, payload):
        directory = root / recovery.LEDGER
        directory.mkdir(parents=True)
        (directory / ".append.lock").write_bytes(b"")
        adoption = root / recovery.ADOPTION
        adoption.parent.mkdir()
        adoption.write_text("{}\n")
        state = recovered_fixture()
        private = types.SimpleNamespace(_apply=unittest.mock.Mock())
        with patch.object(recovery, "load_state", return_value=state), patch.object(recovery, "_private_ledger", return_value=private):
            binding = recovery.append_event(directory, payload,
                authority_sha256=recovery.AUTHORITY_SHA, protocol_sha256=recovery.AUTHORITY_SHA,
                review_protocol_sha256=recovery.REVIEW_SHA, repository_head="a" * 40, root=root)
        return binding, private

    def test_all_four_future_event_kinds_emit_exact_approved_overlay_header(self):
        for kind in ("CLAIM", "START", "TERMINAL", "REMOTE"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                payload = {"kind": kind, "operation": "PROVENANCE_VERIFY" if kind == "REMOTE" else "D1_VALIDATION_COLLECTION"}
                binding, private = self.append_fixture(root, payload)
                event = json.loads((root / binding["path"]).read_text())
                self.assertEqual(event["accounting_recovery_sha256"], runtime.ADOPTION_SHA)
                self.assertEqual(event["sequence"], 384)
                self.assertEqual(event["previous_sha256"], recovery.PREFIX_HEAD)
                self.assertEqual(event["authority_sha256"], recovery.AUTHORITY_SHA)
                self.assertEqual(event["review_protocol_sha256"], recovery.REVIEW_SHA)
                private._apply.assert_called_once()
                self.assertEqual(private._apply.call_args.args[1], event)

    def test_even_exact_overlay_cannot_be_supplied_as_payload_override(self):
        for digest in (runtime.ADOPTION_SHA, "0" * 64, None):
            with self.subTest(digest=digest), tempfile.TemporaryDirectory() as temporary, self.assertRaisesRegex(PermissionError, "override"):
                self.append_fixture(Path(temporary), {"kind": "CLAIM", "operation": "D1_VALIDATION_COLLECTION",
                    "accounting_recovery_sha256": digest})

    def test_append_cannot_create_another_recovery_adoption(self):
        with tempfile.TemporaryDirectory() as temporary, self.assertRaisesRegex(PermissionError, "another gap"):
            self.append_fixture(Path(temporary), {"kind": "ACCOUNTING_RECOVERY_ADOPTION", "operation": "D1_VALIDATION_COLLECTION", "seed": 14129})

    @contextmanager
    def replay_fixture(self):
        """Synthetic 383-event shell; authentic header and future replay code.

        Historical event application, the fixed prefix digest and existing
        scientific-evidence verification are fixtures. Prospective event JSON,
        sequence/hash chaining, overlay binding checks and recovery application
        execute their actual frozen implementations. No science is loaded.
        """
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / recovery.LEDGER
            directory.mkdir(parents=True)
            f = build_test_fixture()
            amendment = root / recovery.AMENDMENT
            amendment.parent.mkdir(parents=True)
            amendment.write_text("SYNTHETIC_AMENDMENT_NOT_AUTHORITY\n")
            f["event"]["amendment"] = ledger.descriptor(amendment, root=root)
            overlay = root / recovery.ADOPTION
            overlay.parent.mkdir()
            overlay.write_text(json.dumps(f["event"]))
            overlay_sha = ledger.sha256(overlay)
            actual_sha = ledger.sha256
            previous = None
            for sequence in range(1, 384):
                path = directory / f"{sequence:06d}.json"
                event = {"schema": ledger.SCHEMA, "sequence": sequence, "previous_sha256": previous,
                    "authority_sha256": recovery.AUTHORITY_SHA, "protocol_sha256": recovery.AUTHORITY_SHA,
                    "review_protocol_sha256": recovery.REVIEW_SHA, "timestamp": "SYNTHETIC",
                    "repository_head": "a" * 40, "kind": "SYNTHETIC_PREFIX", "operation": "D1_VALIDATION_COLLECTION"}
                path.write_text(json.dumps(event))
                previous = actual_sha(path)

            def historical_apply(state, event, *, root):
                if event["sequence"] == 383:
                    state.clear()
                    state.update(copy.deepcopy(f["state"]))

            def fixture_sha(path):
                return recovery.PREFIX_HEAD if Path(path) == directory / "000383.json" else actual_sha(path)

            def future(sequence, kind, *, binding=overlay_sha, **fields):
                previous = recovery.PREFIX_HEAD if sequence == 384 else actual_sha(directory / f"{sequence - 1:06d}.json")
                event = {"schema": ledger.SCHEMA, "sequence": sequence, "previous_sha256": previous,
                    "authority_sha256": recovery.AUTHORITY_SHA, "protocol_sha256": recovery.AUTHORITY_SHA,
                    "review_protocol_sha256": recovery.REVIEW_SHA, "timestamp": "SYNTHETIC",
                    "repository_head": "a" * 40, "kind": kind, "operation": "D1_VALIDATION_COLLECTION", **fields}
                if binding is not None:
                    event["accounting_recovery_sha256"] = binding
                path = directory / f"{sequence:06d}.json"
                path.write_text(json.dumps(event))
                return event

            def replay():
                return recovery.load_state(directory, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA,
                    root=root, review_protocol_sha256=recovery.REVIEW_SHA)

            with patch.object(recovery, "read_amendment", return_value=f["amendment"]), \
                    patch.object(recovery, "_verification_envelope", return_value=f["verification"]), \
                    patch.object(recovery, "_verify_current_source"), patch.object(ledger, "_apply", side_effect=historical_apply), \
                    patch.object(ledger, "sha256", side_effect=fixture_sha):
                yield root, future, replay

    def test_future_replay_rejects_missing_overlay_for_each_normal_kind(self):
        with self.replay_fixture() as (_, future, replay):
            for kind in ("CLAIM", "START", "TERMINAL", "REMOTE"):
                with self.subTest(kind=kind):
                    future(384, kind, binding=None)
                    with self.assertRaisesRegex(PermissionError, "overlay binding"):
                        replay()

    def test_future_replay_rejects_wrong_overlay_for_each_normal_kind(self):
        with self.replay_fixture() as (_, future, replay):
            for kind in ("CLAIM", "START", "TERMINAL", "REMOTE"):
                with self.subTest(kind=kind):
                    future(384, kind, binding="0" * 64)
                    with self.assertRaisesRegex(PermissionError, "overlay binding"):
                        replay()

    def test_future_replay_rejects_second_adoption_even_with_correct_binding(self):
        with self.replay_fixture() as (_, future, replay):
            future(384, "ACCOUNTING_RECOVERY_ADOPTION", seed=14129)
            with self.assertRaisesRegex(PermissionError, "cannot reuse this recovery"):
                replay()

    def test_unfinished_14129_remains_active_and_is_not_automatically_recovered(self):
        with self.replay_fixture() as (_, future, replay):
            future(384, "CLAIM", assignment_id="source_14129", seed=14129, no_retry=True,
                   output=runtime.original_authority.DATA + "/sources/source_14129", command=["SYNTHETIC_NEVER_EXECUTE"])
            future(385, "START", assignment_id="source_14129", pid=12345)
            state = replay()
            self.assertEqual(state["active"]["assignment_id"], "source_14129")
            self.assertNotIn(14129, state["validation"])
            self.assertEqual(state["recovered_validation_terminal_count"], 1)
            self.assertEqual(state["validation"][14128]["status"], recovery.RECOVERED)
            with self.assertRaises(PermissionError):
                recovery.validate_stage_order("D1_VALIDATION_COLLECTION", state, seed=14130)
            with self.assertRaises(PermissionError):
                recovery.validate_stage_order("TRAIN_VALIDATION_SEAL", state)

    def test_bound_future_terminal_still_rejects_unknown_exit_and_missing_reap(self):
        with self.replay_fixture() as (root, future, replay):
            claim = future(384, "CLAIM", assignment_id="source_14129", seed=14129, no_retry=True,
                           output=runtime.original_authority.DATA + "/sources/source_14129", command=["SYNTHETIC_NEVER_EXECUTE"])
            future(385, "START", assignment_id="source_14129", pid=12345)
            parent = {**claim, "schema": ledger.TERMINAL_SCHEMA, "exit_code": None, "worker_reaped": False,
                      "child_pid": 12345, "status": "GENERATED", "evidence": {}}
            path = root / "synthetic_incomplete_terminal.json"
            path.write_text(json.dumps(parent))
            future(386, "TERMINAL", assignment_id="source_14129", parent_exit=ledger.descriptor(path, root=root))
            with self.assertRaisesRegex(PermissionError, "actual exit status"):
                replay()


class CLI(unittest.TestCase):
    def test_only_narrow_outer_options(self):
        args = runtime.parser().parse_args(["--operation", "D1_VALIDATION_COLLECTION", "--authority", "fixture", "--seed", "14129"])
        self.assertEqual(args.seed, 14129)

    def test_denied_cli_stages_no_dispatch(self):
        for args in (
            ["--operation", "D1_TRAINING", "--authority", "fixture"],
            ["--operation", "D1_VALIDATION_COLLECTION", "--authority", "fixture", "--seed", "14128"],
            ["--operation", "TRAIN_VALIDATION_SEAL", "--authority", "fixture", "--pretrained-weights", "fixture"],
        ):
            with patch.object(runtime, "_load_private") as load, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                runtime.main(args)
            load.assert_not_called()

    def test_valid_outer_delegates_unchanged_arguments(self):
        args = ["--operation", "D1_VALIDATION_COLLECTION", "--authority", "fixture", "--seed", "14129"]
        module = types.SimpleNamespace(main=unittest.mock.Mock(return_value="synthetic"))
        with patch.object(runtime, "_load_private", return_value=module):
            self.assertEqual(runtime.main(args), "synthetic")
        module.main.assert_called_once_with(args)

    def test_inner_worker_rejects_recovered_seed_without_import(self):
        args = ["--worker", "--mode", "scientific", "--protocol", "fixture", "--seed", "14128", "--output", "fixture"]
        with patch.object(runtime, "load_frozen_module") as load, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runtime.main(args)
        load.assert_not_called()

    def test_inner_worker_not_parent_collection_mode(self):
        args = ["--mode", "scientific", "--protocol", "fixture", "--seed", "14129", "--output", "fixture"]
        with patch.object(runtime, "load_frozen_module") as load, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runtime.main(args)
        load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
