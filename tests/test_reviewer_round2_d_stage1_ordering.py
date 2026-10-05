"""Synthetic-only Stage 1 state-machine and append-only lifecycle regressions."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_ledger as ledger

AUTH = "a" * 64
REVIEW = "b" * 64
HEAD = "c" * 40


def completed_sources(state, split):
    state[split] = {seed: {"status": "GENERATED"} for seed in ledger.SPLITS[split]}


def tv_state():
    state = ledger.initial_state()
    completed_sources(state, "train")
    completed_sources(state, "validation")
    state["tv_seal"] = {"manifest": {"path": "synthetic_manifest.json", "sha256": AUTH}}
    state["tv_remote"] = {"commit": HEAD}
    return state


def model_state():
    state = tv_state()
    state["fits"] = [{"cell": cell, "fit_seed": seed} for cell, seed in ledger.FIT_ORDER]
    state["registry"] = {"model_count": 25, "original_reference_count": 5}
    state["registry_remote"] = {"commit": HEAD}
    return state


class OrderingTests(unittest.TestCase):
    def denied(self, op, state, **kwargs):
        with self.assertRaises(PermissionError):
            ledger.validate_stage_order(op, state, **kwargs)

    def test_train_initial_allowed(self):
        ledger.validate_stage_order("D1_TRAIN_COLLECTION", ledger.initial_state(), seed=14001)

    def test_validation_before_train_denied(self):
        self.denied("D1_VALIDATION_COLLECTION", ledger.initial_state(), seed=14101)

    def test_validation_missing_one_train_denied(self):
        state = ledger.initial_state(); completed_sources(state, "train"); del state["train"][14100]
        self.denied("D1_VALIDATION_COLLECTION", state, seed=14101)

    def test_unattempted_is_not_terminal(self):
        state = ledger.initial_state(); completed_sources(state, "train"); state["train"][14001] = {"status": "UNATTEMPTED"}
        self.denied("D1_VALIDATION_COLLECTION", state, seed=14101)

    def test_wrong_source_population_denied(self):
        for seed in (True, 14000, 14101, 14181, 15001):
            self.denied("D1_TRAIN_COLLECTION", ledger.initial_state(), seed=seed)

    def test_seal_before_validation_denied(self):
        state = ledger.initial_state(); completed_sources(state, "train")
        self.denied("TRAIN_VALIDATION_SEAL", state)

    def test_seal_missing_one_validation_denied(self):
        state = tv_state(); state["tv_seal"] = None; del state["validation"][14130]
        self.denied("TRAIN_VALIDATION_SEAL", state)

    def test_fit_before_seal_denied(self):
        self.denied("D1_TRAINING", ledger.initial_state(), cell="P0", fit_seed=42)

    def test_fit_before_remote_seal_denied(self):
        state = tv_state(); state["tv_remote"] = None
        self.denied("D1_TRAINING", state, cell="P0", fit_seed=42)

    def test_first_fit_fixed(self):
        ledger.validate_stage_order("D1_TRAINING", tv_state(), cell="P0", fit_seed=42)
        self.denied("D1_TRAINING", tv_state(), cell="P1", fit_seed=42)

    def test_seed_major_fit_order(self):
        self.assertEqual(ledger.FIT_ORDER[:5], (("P0", 42), ("P1", 42), ("V0", 42), ("V1", 42), ("P0", 123)))
        self.assertEqual(ledger.FIT_ORDER[20:], tuple(("D2_augmented", s) for s in ledger.FIT_SEEDS))

    def test_d2_fit_not_early(self):
        self.denied("D2_AUGMENTED_TRAINING", tv_state(), cell="D2_augmented", fit_seed=42)

    def test_training_operation_mismatch_denied(self):
        state = tv_state(); state["fits"] = [{"cell": c, "fit_seed": s} for c, s in ledger.FIT_ORDER[:20]]
        self.denied("D1_TRAINING", state, cell="D2_augmented", fit_seed=42)

    def test_registry_before_25_fits_denied(self):
        state = tv_state(); state["fits"] = [{"cell": c, "fit_seed": s} for c, s in ledger.FIT_ORDER[:24]]
        self.denied("MODEL_SELECTION_REGISTRY", state)

    def test_registry_wrong_order_denied(self):
        state = model_state(); state["registry"] = None; state["fits"].reverse()
        self.denied("MODEL_SELECTION_REGISTRY", state)

    def test_final_before_registry_creation_denied(self):
        self.denied("D1_FINAL_TEST_COLLECTION", tv_state(), seed=14131)

    def test_final_before_registry_remote_denied(self):
        state = model_state(); state["registry_remote"] = None
        self.denied("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_final_with_incomplete_registry_denied(self):
        state = model_state(); state["registry"]["model_count"] = 24
        self.denied("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_final_with_missing_originals_denied(self):
        state = model_state(); state["registry"]["original_reference_count"] = 4
        self.denied("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_final_seal_before_fifty_sources_denied(self):
        state = model_state(); completed_sources(state, "final_test"); del state["final_test"][14180]
        self.denied("DATA_SEAL", state)

    def test_export_before_observation_seal_denied(self):
        self.denied("BLIND_ANNOTATION_EXPORT", model_state())

    def test_export_requires_separate_outcome_descriptor(self):
        state = model_state(); state["final_seal"] = {"manifest": {"path": "observation.json"}}
        self.denied("BLIND_ANNOTATION_EXPORT", state)

    def test_forbidden_and_unknown_fail_closed(self):
        for op in ("D2_SCIENTIFIC_CLOSED_LOOP", "D1_FINAL_TEST_MODEL_INFERENCE", "D3_MODEL_POLICY_PROJECTION", "D1_EFFECT_ANALYSIS", "UNKNOWN"):
            self.denied(op, model_state())

    def test_standalone_continuation_denied(self):
        self.denied("D1_FINAL_TEST_SCHEDULE_CONTINUATION", model_state(), seed=14131)

    def test_only_active_same_source_may_continue(self):
        state = model_state(); state["active"] = {"operation": "D1_FINAL_TEST_COLLECTION", "assignment_id": "source_14131", "seed": 14131}
        ledger.validate_stage_order("D1_FINAL_TEST_SCHEDULE_CONTINUATION", state, seed=14131)
        self.denied("D1_FINAL_TEST_SCHEDULE_CONTINUATION", state, seed=14132)

    def test_active_claim_allows_revalidation_not_other_source(self):
        state = ledger.initial_state(); claim = {"operation": "D1_TRAIN_COLLECTION", "assignment_id": "source_14001", "seed": 14001}
        state["active"] = claim; state["claims"]["source_14001"] = claim
        ledger.validate_stage_order("D1_TRAIN_COLLECTION", state, seed=14001)
        self.denied("D1_TRAIN_COLLECTION", state, seed=14002)

    def test_prior_claim_prevents_retry(self):
        state = ledger.initial_state(); state["claims"]["source_14001"] = {}
        self.denied("D1_TRAIN_COLLECTION", state, seed=14001)

    def test_any_failed_assignment_stops_later_work(self):
        state = tv_state(); state["stopped"] = True
        self.denied("D1_TRAINING", state, cell="P0", fit_seed=42)

    def test_stop_after_export(self):
        state = model_state(); state["export"] = {"complete": True}
        self.denied("PROVENANCE_VERIFY", state)

    def test_correct_full_synthetic_sequence(self):
        state = ledger.initial_state()
        for split, operation in (("train", "D1_TRAIN_COLLECTION"), ("validation", "D1_VALIDATION_COLLECTION")):
            for seed in ledger.SPLITS[split]:
                ledger.validate_stage_order(operation, state, seed=seed)
                state[split][seed] = {"status": "GENERATED"}
        ledger.validate_stage_order("TRAIN_VALIDATION_SEAL", state)
        state["tv_seal"] = {"manifest": {"path": "synthetic_tv.json", "sha256": AUTH}}
        ledger.validate_stage_order("PROVENANCE_VERIFY", state)
        state["tv_remote"] = {"commit": HEAD}  # explicit synthetic state, no live-remote helper mocked in production
        for cell, fit_seed in ledger.FIT_ORDER:
            operation = "D2_AUGMENTED_TRAINING" if cell == "D2_augmented" else "D1_TRAINING"
            ledger.validate_stage_order(operation, state, cell=cell, fit_seed=fit_seed)
            state["fits"].append({"cell": cell, "fit_seed": fit_seed})
        ledger.validate_stage_order("MODEL_SELECTION_REGISTRY", state)
        state["registry"] = {"model_count": 25, "original_reference_count": 5}
        ledger.validate_stage_order("PROVENANCE_VERIFY", state); state["registry_remote"] = {"commit": HEAD}
        for seed in ledger.SPLITS["final_test"]:
            ledger.validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=seed)
            state["active"] = {"operation": "D1_FINAL_TEST_COLLECTION", "assignment_id": f"source_{seed}", "seed": seed}
            ledger.validate_stage_order("D1_FINAL_TEST_SCHEDULE_CONTINUATION", state, seed=seed)
            state["active"] = None; state["final_test"][seed] = {"status": "GENERATED"}
        ledger.validate_stage_order("DATA_SEAL", state)
        state["final_seal"] = {"manifest": {"path": "synthetic_obs.json"}, "outcome_seal": {"path": "synthetic_outcomes.json"}}
        ledger.validate_stage_order("BLIND_ANNOTATION_EXPORT", state)
        state["export"] = {"complete": True}
        self.denied("D1_TRAINING", state, cell="P0", fit_seed=42)


class LedgerLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.directory = self.root / "ledger"
        self.claim = {"kind": "CLAIM", "operation": "D1_TRAIN_COLLECTION", "assignment_id": "source_14001",
                      "seed": 14001, "cell": None, "fit_seed": None, "output": "synthetic/source_14001",
                      "command": ["python", "synthetic-child"], "input_seals": {}, "no_retry": True}

    def append(self, payload):
        return ledger.append_event(self.directory, payload, authority_sha256=AUTH, protocol_sha256=AUTH,
                                   review_protocol_sha256=REVIEW, repository_head=HEAD, root=self.root)

    def load(self):
        return ledger.load_state(self.directory, AUTH, AUTH, review_protocol_sha256=REVIEW, root=self.root)

    def failure(self, *, started=False, integrity=False):
        self.append(self.claim)
        if started:
            self.append({"kind": "START", "operation": self.claim["operation"], "assignment_id": self.claim["assignment_id"], "pid": 12345})
        parent = {"schema": ledger.TERMINAL_SCHEMA, **{k: v for k, v in self.claim.items() if k != "kind"},
                  "authority_sha256": AUTH, "protocol_sha256": AUTH, "review_protocol_sha256": REVIEW,
                  "status": "INTEGRITY_FAILURE" if integrity else "FAILED", "worker_reaped": started,
                  "child_pid": 12345 if started else None, "process_not_started": not started,
                  "exit_code": 0 if integrity else 1 if started else None, "evidence": {}}
        binding = ledger.write_new(self.root / "parent_exit.json", parent, root=self.root)
        self.append({"kind": "TERMINAL", "operation": self.claim["operation"], "assignment_id": self.claim["assignment_id"], "parent_exit": binding})
        return binding

    def test_absent_ledger_read_does_not_create_directory(self):
        self.assertFalse(self.load()["active"])
        self.assertFalse(self.directory.exists())

    def test_claim_durable_before_any_start(self):
        self.append(self.claim)
        state = self.load()
        self.assertEqual(state["active"]["assignment_id"], "source_14001")
        self.assertNotIn("started", state["active"])

    def test_duplicate_claim_rejected(self):
        self.append(self.claim)
        with self.assertRaises(PermissionError): self.append(self.claim)

    def test_pre_plan_launch_failure_is_durable_and_blocks(self):
        self.failure()
        state = self.load()
        self.assertTrue(state["stopped"])
        self.assertIsNone(state["active"])
        self.assertEqual(state["train"], {})  # never attempted != technical missing
        with self.assertRaises(PermissionError): self.append({**self.claim, "seed": 14002, "assignment_id": "source_14002"})

    def test_started_child_failure_is_durable(self):
        self.failure(started=True)
        self.assertTrue(self.load()["stopped"])

    def test_integrity_failure_preserves_actual_zero_child_exit(self):
        binding = self.failure(started=True, integrity=True)
        self.assertEqual(ledger.read_bound(binding, root=self.root)["exit_code"], 0)
        self.assertTrue(self.load()["stopped"])

    def test_event_tampering_breaks_hash_chain(self):
        self.append(self.claim)
        self.append({"kind": "START", "operation": self.claim["operation"], "assignment_id": self.claim["assignment_id"], "pid": 12345})
        path = self.directory / "000001.json"
        document = json.loads(path.read_text()); document["timestamp"] = "changed"
        path.write_text(json.dumps(document))  # synthetic tamper fixture only
        with self.assertRaises(PermissionError): self.load()

    def test_missing_event_rejected(self):
        self.append(self.claim)
        (self.directory / "000001.json").rename(self.directory / "000002.json")
        with self.assertRaises(PermissionError): self.load()

    def test_authority_change_rejected(self):
        self.append(self.claim)
        with self.assertRaises(PermissionError): ledger.load_state(self.directory, "e" * 64, AUTH, root=self.root)

    def test_terminal_artifact_tamper_rejected(self):
        binding = self.failure()
        (self.root / binding["path"]).write_text("{}")
        with self.assertRaises(PermissionError): self.load()

    def test_immutable_event_fields_cannot_be_overridden(self):
        with self.assertRaises(PermissionError): self.append({**self.claim, "authority_sha256": "wrong"})

    def test_terminal_without_claim_denied(self):
        with self.assertRaises(PermissionError): self.append({"kind": "TERMINAL", "operation": self.claim["operation"], "assignment_id": "source_14001", "parent_exit": {}})

    def test_duplicate_start_denied(self):
        self.append(self.claim)
        start = {"kind": "START", "operation": self.claim["operation"], "assignment_id": "source_14001", "pid": 1}
        self.append(start)
        with self.assertRaises(PermissionError): self.append(start)

    def test_outcome_seal_replay_does_not_open_outcome_bytes(self):
        # Bound descriptor identity is retained in terminal/result bytes; the
        # export authorization path never opens this deliberately absent file.
        ledger._verify_evidence_tree({"outcome_seal": {"path": "must_not_open.json", "sha256": AUTH}}, root=self.root)

    def test_non_outcome_missing_descriptor_fails(self):
        with self.assertRaises(PermissionError):
            ledger._verify_evidence_tree({"manifest": {"path": "missing.json", "sha256": AUTH}}, root=self.root)

    def test_path_escape_denied(self):
        with self.assertRaises(PermissionError): ledger.path_in_root("../outside.json", self.root)

    def test_parent_symlink_alias_denied(self):
        (self.root / "real").mkdir()
        (self.root / "alias").symlink_to(self.root / "real", target_is_directory=True)
        with self.assertRaises(PermissionError): ledger.path_in_root("alias/new.json", self.root)

    def test_new_file_never_overwrites(self):
        ledger.write_new(self.root / "once.json", {}, root=self.root)
        with self.assertRaises(FileExistsError): ledger.write_new(self.root / "once.json", {}, root=self.root)

    def generated_source(self):
        self.append(self.claim)
        self.append({"kind": "START", "operation": self.claim["operation"], "assignment_id": self.claim["assignment_id"], "pid": 12345})
        identity = {"seed": 14001, "mode": "scientific", "purpose": "SCIENTIFIC", "protocol_sha256": AUTH}
        inner = ledger.write_new(self.root / "source/claim.json", identity, root=self.root)
        records = ledger.write_new(self.root / "source/records.json", {"source_seed": 14001, "purpose": "SCIENTIFIC", "protocol_sha256": AUTH,
            "split": "train", "source_budget": 7500, "model_inference_calls": 0, "environment_close_completed_before_publication": True,
            "records": [{"source_seed": 14001, "boundary": b, "assignment": a, "generation_status": "BOUNDARY_UNREACHED"} for b in (3, 5) for a in ("sham", "disturbance")]}, root=self.root)
        completion = ledger.write_new(self.root / "source/completion.json", {**identity, "status": "COMPLETE", "environment_closed": True, "records": records}, root=self.root)
        worker = ledger.write_new(self.root / "source/parent_exit.json", {"seed": 14001, "status": "GENERATED", "exit_code": 0, "worker_reaped": True,
            "completion_verified": True, "verified": {"completion_sha256": completion["sha256"], "result": records}}, root=self.root)
        claim = self.load()["active"]
        parent = {"schema": ledger.TERMINAL_SCHEMA, **{k: v for k, v in claim.items() if k not in ("schema", "kind")},
                  "status": "GENERATED", "worker_reaped": True, "child_pid": 12345, "process_not_started": False,
                  "exit_code": 0, "evidence": {"claim": inner, "records": records, "completion": completion, "worker_parent_exit": worker}}
        return claim, parent

    def test_successful_source_terminal_unlocks_next_assignment(self):
        _, parent = self.generated_source()
        item = ledger.write_new(self.root / "success.json", parent, root=self.root)
        self.append({"kind": "TERMINAL", "operation": self.claim["operation"], "assignment_id": self.claim["assignment_id"], "parent_exit": item})
        state = self.load()
        self.assertEqual(state["train"][14001]["status"], "GENERATED")
        self.assertIsNone(state["active"])
        ledger.validate_stage_order("D1_TRAIN_COLLECTION", state, seed=14002)

    def test_completed_child_pid_must_match_start(self):
        claim, parent = self.generated_source(); parent["child_pid"] = 999
        item = ledger.write_new(self.root / "wrong_pid.json", parent, root=self.root)
        with self.assertRaises(PermissionError): ledger.verify_terminal(claim, item, root=self.root)

    def test_success_cannot_use_nonzero_child_exit(self):
        claim, parent = self.generated_source(); parent["exit_code"] = 1
        item = ledger.write_new(self.root / "nonzero.json", parent, root=self.root)
        with self.assertRaises(PermissionError): ledger.verify_terminal(claim, item, root=self.root)

    def test_completion_marker_without_environment_close_rejected(self):
        claim, parent = self.generated_source()
        original = ledger.read_bound(parent["evidence"]["completion"], root=self.root)
        parent["evidence"]["completion"] = ledger.write_new(self.root / "bad_completion.json", {**original, "environment_closed": False}, root=self.root)
        item = ledger.write_new(self.root / "bad_close.json", parent, root=self.root)
        with self.assertRaises(PermissionError): ledger.verify_terminal(claim, item, root=self.root)

    def test_preplan_training_failure_does_not_require_plan_file(self):
        claim = {**self.claim, "operation": "D1_TRAINING", "cell": "P0", "fit_seed": 42,
                 "assignment_id": "fit_P0_42", "authority_sha256": AUTH, "protocol_sha256": AUTH, "review_protocol_sha256": REVIEW,
                 "started": {"pid": 12345}}
        parent = {**claim, "schema": ledger.TERMINAL_SCHEMA, "status": "FAILED", "child_pid": 12345,
                  "exit_code": 1, "worker_reaped": True, "process_not_started": False, "evidence": {}}
        item = ledger.write_new(self.root / "preplan_fit_failure.json", parent, root=self.root)
        self.assertEqual(ledger.verify_terminal(claim, item, root=self.root)["status"], "FAILED")

    def test_unattempted_technical_missing_is_rejected(self):
        claim = {**self.claim, "authority_sha256": AUTH, "protocol_sha256": AUTH, "review_protocol_sha256": REVIEW}
        parent = {**claim, "schema": ledger.TERMINAL_SCHEMA, "status": "TECHNICAL_MISSING", "child_pid": None,
                  "exit_code": None, "worker_reaped": False, "process_not_started": True, "evidence": {}}
        item = ledger.write_new(self.root / "unattempted.json", parent, root=self.root)
        with self.assertRaises(PermissionError): ledger.verify_terminal(claim, item, root=self.root)


class DispatcherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "scripts/run_reviewer_round2_d_stage1.py"
        spec = importlib.util.spec_from_file_location("stage1_dispatcher_pure_test", path)
        cls.module = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.module)

    def test_closed_dispatch_does_not_offer_forbidden_operations(self):
        self.assertNotIn("D2_SCIENTIFIC_CLOSED_LOOP", self.module.DISPATCH_OPERATIONS)
        self.assertNotIn("D1_FINAL_TEST_MODEL_INFERENCE", self.module.DISPATCH_OPERATIONS)
        self.assertNotIn("D1_FINAL_TEST_SCHEDULE_CONTINUATION", self.module.DISPATCH_OPERATIONS)

    def test_gate_precedes_dispatch_and_no_child_on_denial(self):
        with patch.object(self.module, "gate", side_effect=PermissionError("synthetic denial")), patch.object(self.module, "supervise") as launch:
            with self.assertRaises(PermissionError): self.module.main(["--operation", "D1_TRAIN_COLLECTION", "--authority", "synthetic", "--seed", "14001"])
            launch.assert_not_called()

    def test_remote_barrier_uses_actual_helper_for_each_descriptor(self):
        document = {"path": "synthetic.json", "sha256": AUTH}
        state = ledger.initial_state(); state["tv_seal"] = {"manifest": document}
        proof = {"commit": HEAD}
        with patch.object(self.module, "state_now", return_value=state), patch.object(self.module, "verify_remote_binding", return_value=proof) as remote, patch.object(self.module, "append", return_value="synthetic_event") as append:
            self.assertEqual(self.module.verify_remote_barrier({}), "synthetic_event")
            remote.assert_called_once_with(document)
            self.assertEqual(append.call_args.args[1]["remote_verification_commit"], HEAD)

    def test_remote_failure_never_records_barrier(self):
        state = ledger.initial_state(); state["tv_seal"] = {"manifest": {"path": "synthetic.json", "sha256": AUTH}}
        with patch.object(self.module, "state_now", return_value=state), patch.object(self.module, "verify_remote_binding", side_effect=PermissionError("unpublished")), patch.object(self.module, "append") as append:
            with self.assertRaises(PermissionError): self.module.verify_remote_barrier({})
            append.assert_not_called()

    def test_internal_child_requires_release_channel(self):
        with patch.object(self.module, "gate") as gate:
            with self.assertRaises(PermissionError): self.module.main(["--operation", "D1_TRAIN_COLLECTION", "--authority", "synthetic", "--seed", "14001", "--child"])
            gate.assert_not_called()

    def test_unreleased_child_never_authorizes(self):
        with patch.object(self.module.os, "read", return_value=b""), patch.object(self.module.os, "close"), patch.object(self.module, "gate") as gate:
            with self.assertRaises(PermissionError): self.module.main(["--operation", "D1_TRAIN_COLLECTION", "--authority", "synthetic", "--seed", "14001", "--child", "--release-fd", "99"])
            gate.assert_not_called()

    def test_parent_cannot_supply_child_release_option(self):
        with patch.object(self.module, "gate") as gate:
            with self.assertRaises(PermissionError): self.module.main(["--operation", "D1_TRAIN_COLLECTION", "--authority", "synthetic", "--seed", "14001", "--release-fd", "99"])
            gate.assert_not_called()

    def test_failed_fit_preserves_partial_epoch_and_checkpoint_metadata(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); output = root / "fit"; assignment = root / "assignment"
            ledger.write_new(output / "epoch_01.json", {"epoch": 1}, root=root)
            ledger.write_new(output / "epoch_02.json", {"epoch": 999}, root=root)
            ledger.write_new(output / "checkpoint_epoch_01.pt", {"synthetic_not_a_real_checkpoint": True}, root=root)
            with patch.object(self.module, "descriptor", side_effect=lambda path: ledger.descriptor(path, root=root)):
                evidence = self.module.failure_evidence("D1_TRAINING", output, assignment)
            partial = evidence["partial_training_state"]
            self.assertEqual(partial["last_durable_epoch"], 1)
            self.assertEqual(len(partial["epoch_metadata"]), 2)
            self.assertEqual(len(partial["checkpoint_artifacts"]), 1)
            self.assertIs(partial["checkpoint_payloads_deserialized"], False)
            self.assertEqual(partial["status"], "PRESERVED_NOT_A_COMPLETE_FIT")

    def test_failed_fit_before_any_epoch_has_explicit_empty_state(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            evidence = self.module.failure_evidence("D1_TRAINING", root / "absent_fit", root / "absent_assignment")
            partial = evidence["partial_training_state"]
            self.assertIsNone(partial["last_durable_epoch"])
            self.assertEqual(partial["epoch_metadata"], [])
            self.assertEqual(partial["checkpoint_artifacts"], [])

    def test_initial_data_seal_rejects_missing_outcome_file(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            manifest = ledger.write_new(root / "manifest.json", {}, root=root)
            result = {"operation": "DATA_SEAL", "authority_sha256": AUTH,
                      "outputs": {"manifest": manifest, "outcome_seal": {"path": "absent_outcomes.json", "sha256": AUTH}}}
            with self.assertRaises(PermissionError): self.module.verify_new_outcome_seal(result, root=root)

    def test_initial_data_seal_reconstructs_exact_outcomes_then_receipt_is_replay_safe(self):
        from mise import reviewer_round2_d_stage1_seals as seals
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            manifest = ledger.write_new(root / "manifest.json", {"synthetic": True}, root=root)
            expected = {"synthetic_outcome_metadata": True}
            outcome = ledger.write_new(root / "outcomes.json", {**expected, "observation_manifest": manifest}, root=root)
            result = {"operation": "DATA_SEAL", "authority_sha256": AUTH, "outputs": {"manifest": manifest, "outcome_seal": outcome}}
            with patch.object(seals, "build_outcome_seal", return_value=expected) as rebuild:
                receipt = self.module.verify_new_outcome_seal(result, root=root)
                rebuild.assert_called_once_with(root=root, manifest={"synthetic": True}, authority_sha256=AUTH)
            self.assertEqual(receipt["status"], "PASS")
            (root / "outcomes.json").unlink()  # synthetic file only
            ledger._verify_evidence_tree(receipt, root=root)  # still no B read

    def test_export_cannot_request_initial_outcome_verification(self):
        with self.assertRaises(PermissionError): self.module.verify_new_outcome_seal({"operation": "BLIND_ANNOTATION_EXPORT"})


if __name__ == "__main__":
    unittest.main()
