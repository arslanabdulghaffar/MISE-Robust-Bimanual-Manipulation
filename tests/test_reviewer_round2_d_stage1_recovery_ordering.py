"""Synthetic accounting transitions only; no real evidence adoption or science."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_accounting_recovery as r
from mise import reviewer_round2_d_stage1_ledger as v1


def binding(name, digest="a" * 64):
    return {"path": name, "sha256": digest, "bytes": 1}


def build_test_fixture():
    """In-memory exact-scope fixture; descriptor bytes are not real evidence."""
    amendment = {
        "schema": "mise.D.stage1.accounting-recovery-authority.v1",
        "status": "ACCOUNTING_RECOVERY_AUTHORIZED_FOR_SOURCE_14128_ONLY",
        "baseline_repository_head": r.BASE, "scope": dict(r.SCOPE),
        "allows_accounting_adoption_only": True, "scientific_execution_authorized": False,
        "original_stage1_authority": binding(r.AUTHORITY, r.AUTHORITY_SHA),
        "review_protocol": binding(r.REVIEW, r.REVIEW_SHA),
        "ledger": {"root": r.LEDGER, "prefix_event_count": r.PREFIX_COUNT, "head_sha256": r.PREFIX_HEAD,
                   "claim": binding(r.LEDGER + "/000382.json", r.CLAIM_SHA),
                   "start": binding(r.LEDGER + "/000383.json", r.PREFIX_HEAD)},
        "recovery_source_sha256": {name: "a" * 64 for name in r.RECOVERY_SOURCES},
        "before_audit": binding(r.BEFORE_AUDIT),
    }
    active = {"kind": "CLAIM", "assignment_id": "source_14128", "operation": r.SCOPE["operation"],
              "seed": 14128, "output": r.SCOPE["output"], "sequence": 382,
              "authority_sha256": r.AUTHORITY_SHA, "protocol_sha256": r.AUTHORITY_SHA,
              "review_protocol_sha256": r.REVIEW_SHA, "no_retry": True,
              "command": ["SYNTHETIC_NEVER_EXECUTE"],
              "started": {"kind": "START", "sequence": 383, "pid": 993283,
                          "assignment_id": "source_14128", "operation": r.SCOPE["operation"]}}
    state = v1.initial_state()
    state.update(train={seed: {"status": "GENERATED"} for seed in v1.SPLITS["train"]},
                 validation={seed: {"status": "GENERATED"} for seed in range(14101, 14128)},
                 active=active, events=r.PREFIX_COUNT, last_sha256=r.PREFIX_HEAD)
    state["claims"] = {"source_" + str(seed): {"seed": seed} for seed in range(14001, 14128)}
    state["claims"]["source_14128"] = {key: value for key, value in active.items() if key != "started"}
    verification = {"status": "PASS", "source_seed": 14128, "operation": r.SCOPE["operation"],
                    "authority_sha256": r.AUTHORITY_SHA,
                    "inventory": [binding(r.SCOPE["output"] + "/records.json")],
                    "inner": {"model_inference_calls": 0, "descriptors": {
                        key: binding(r.SCOPE["output"] + "/" + key + ".json")
                        for key in ("claim", "started", "completion", "records", "parent_exit", "source_trace")}},
                    "inner_collection_completion_verified": True, "inner_environment_closed": True,
                    "inner_worker_exit_code": 0, "inner_worker_reaped": True,
                    "outer_process_currently_running": False, **r.OUTER_UNKNOWN}
    event = {"schema": "mise.D.stage1.accounting-recovery-adoption.v1",
             "kind": "ACCOUNTING_RECOVERY_ADOPTION", "assignment_id": "source_14128",
             "operation": r.SCOPE["operation"], "seed": 14128, "after_sequence": r.PREFIX_COUNT,
             "previous_sha256": r.PREFIX_HEAD, "authority_sha256": r.AUTHORITY_SHA,
             "protocol_sha256": r.AUTHORITY_SHA, "review_protocol_sha256": r.REVIEW_SHA,
             "amendment": binding(r.AMENDMENT), "verification_report": binding(r.VERIFICATION),
             "original_active_claim": copy.deepcopy(amendment["ledger"]["claim"]),
             "original_start": copy.deepcopy(amendment["ledger"]["start"]),
             "lifecycle_classification": r.RECOVERED, "terminal_accounting": r.SATISFIED,
             "scientific_evidence_status": "GENERATED", **r.OUTER_UNKNOWN, **r.NO_NEW_SCIENCE,
             "outer_process_currently_running": False,
             "process_observation_meaning": "CURRENTLY_NOT_RUNNING_NOT_HISTORICAL_EXIT_PROOF",
             "no_rerun": True, "no_replacement": True, "scientific_bytes_reused": True,
             "verified_inner_collection_descriptors": copy.deepcopy(verification["inner"]["descriptors"]),
             "model_inference_calls": 0, **{key: verification[key] for key in r.INNER_FIELDS}}
    return {"state": state, "event": event, "amendment": amendment, "verification": verification}


class RecoveryTransitionTests(unittest.TestCase):
    def setUp(self):
        self.f = build_test_fixture()

    def apply(self):
        return r.apply_recovery(**self.f)

    def test_exact_current_fixture_closes_only_accounting(self):
        original = copy.deepcopy(self.f)
        state = self.apply()
        self.assertEqual(self.f, original)
        self.assertIsNone(state["active"])
        self.assertEqual((len(state["train"]), len(state["validation"])), (100, 28))
        self.assertEqual(state["events"], 383)
        self.assertEqual(state["last_sha256"], r.PREFIX_HEAD)
        row = state["validation"][14128]
        self.assertEqual(row["status"], r.RECOVERED)
        self.assertEqual(row["scientific_evidence_status"], "GENERATED")
        self.assertEqual(row["terminal_accounting"], r.SATISFIED)
        self.assertIsNone(row["original_outer_exit_code"])
        self.assertEqual(row["original_outer_reap_status"], r.UNKNOWN)
        self.assertEqual(r._counts(state)["normal_validation_terminal_count"], 27)
        self.assertEqual(state["recovered_validation_terminal_count"], 1)
        self.assertEqual(state["validation_outer_lifecycle_unknown_count"], 1)
        self.assertFalse(state["fits"])
        self.assertFalse(state["final_test"])

    def test_adoption_is_single_use(self):
        self.f["state"] = self.apply()
        with self.assertRaisesRegex(PermissionError, "already applied"):
            self.apply()

    def test_missing_start_fails(self):
        del self.f["state"]["active"]["started"]
        with self.assertRaises(PermissionError):
            self.apply()

    def test_altered_start_pid_fails(self):
        self.f["state"]["active"]["started"]["pid"] = 123
        with self.assertRaises(PermissionError):
            self.apply()

    def test_existing_normal_terminal_fails(self):
        self.f["state"]["validation"][14128] = {"status": "GENERATED"}
        self.f["state"]["active"] = None
        with self.assertRaises(PermissionError):
            self.apply()

    def test_other_source_train_final_or_fit_fails(self):
        for operation, seed in (("D1_VALIDATION_COLLECTION", 14129), ("D1_TRAIN_COLLECTION", 14001),
                                ("D1_FINAL_TEST_COLLECTION", 14131), ("D1_TRAINING", None)):
            with self.subTest(operation=operation, seed=seed):
                self.f = build_test_fixture()
                self.f["state"]["active"].update(operation=operation, seed=seed)
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_nonexact_anchor_population_fails(self):
        self.f["state"]["train"][0] = self.f["state"]["train"].pop(14001)
        with self.assertRaises(PermissionError):
            self.apply()

    def test_wrong_prefix_fails(self):
        for key, value in (("events", 382), ("last_sha256", "0" * 64)):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["state"][key] = value
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_premature_seal_training_or_final_test_fails(self):
        for key in ("tv_seal", "registry", "final_seal", "fits", "final_test"):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["state"][key] = {"present": True}
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_outer_lifecycle_cannot_be_invented(self):
        for key, value in (("original_outer_terminal_record_present", True), ("original_outer_exit_code", 0),
                           ("original_outer_exit_status", "NORMAL_EXIT"), ("original_outer_reap_status", "REAPED"),
                           ("original_outer_wall_seconds", 66.5), ("outer_process_currently_running", True)):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["event"][key] = value
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_missing_unknown_field_is_not_null_equivalent(self):
        del self.f["event"]["original_outer_exit_code"]
        with self.assertRaises(PermissionError):
            self.apply()

    def test_regeneration_retry_or_replacement_fails(self):
        for key in ("source_rerun", "replacement_source_used", "scientific_output_regenerated"):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["event"][key] = True
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_invalid_inner_lifecycle_fails(self):
        for key, value in (("inner_collection_completion_verified", False), ("inner_environment_closed", False),
                           ("inner_worker_reaped", False), ("inner_worker_exit_code", 1),
                           ("outer_process_currently_running", True), ("original_outer_terminal_record_present", True)):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["verification"][key] = value
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_verified_inner_descriptors_must_be_explicit_and_exact(self):
        self.f["event"]["verified_inner_collection_descriptors"]["records"]["sha256"] = "0" * 64
        with self.assertRaises(PermissionError):
            self.apply()

    def test_event_cannot_misreport_inner_lifecycle(self):
        self.f["event"]["inner_worker_exit_code"] = 2
        with self.assertRaises(PermissionError):
            self.apply()

    def test_model_inference_calls_must_be_zero(self):
        self.f["verification"]["inner"]["model_inference_calls"] = 1
        self.f["event"]["model_inference_calls"] = 1
        with self.assertRaises(PermissionError):
            self.apply()

    def test_wrong_authority_fails(self):
        self.f["event"]["authority_sha256"] = "0" * 64
        with self.assertRaises(PermissionError):
            self.apply()

    def test_amendment_cannot_authorize_other_seed(self):
        self.f["amendment"]["scope"]["source_seed"] = 14129
        with self.assertRaises(PermissionError):
            self.apply()

    def test_amendment_cannot_expand_permissions(self):
        for key in ("scientific_execution_authorized", "execution_authorized", "training_authorized",
                    "study_collection_authorized", "model_inference_authorized", "scientific_analysis_authorized"):
            with self.subTest(key=key):
                self.f = build_test_fixture()
                self.f["amendment"][key] = True
                with self.assertRaises(PermissionError):
                    self.apply()

    def test_false_numeric_permission_rejected(self):
        self.f["amendment"]["training_authorized"] = 0
        with self.assertRaises(PermissionError):
            self.apply()

    def test_amendment_closed_code_allowlist(self):
        self.f["amendment"]["recovery_source_sha256"]["scripts/other.py"] = "0" * 64
        with self.assertRaises(PermissionError):
            self.apply()


class FutureStrictOrderingTests(unittest.TestCase):
    def recovered(self):
        return r.apply_recovery(**build_test_fixture())

    def test_retry_14128_remains_forbidden(self):
        with self.assertRaisesRegex(PermissionError, "no retry"):
            r.validate_stage_order("D1_VALIDATION_COLLECTION", self.recovered(), seed=14128)

    def test_14129_ordering_is_not_execution_permission(self):
        # This mirrors V1's pure barrier only. No authority/runtime is called.
        state = self.recovered()
        self.assertIsNone(r.validate_stage_order("D1_VALIDATION_COLLECTION", state, seed=14129))
        amendment = build_test_fixture()["amendment"]
        amendment["scope"]["source_seed"] = 14129
        with self.assertRaises(PermissionError):
            r.validate_amendment(amendment)
        self.assertFalse(amendment["scientific_execution_authorized"])

    def test_no_premature_seal(self):
        with self.assertRaises(PermissionError):
            r.validate_stage_order("TRAIN_VALIDATION_SEAL", self.recovered())

    def test_recovered_counts_only_for_future_validated_stage_ordering(self):
        state = self.recovered()
        state["validation"].update({14129: {"status": "GENERATED"}, 14130: {"status": "GENERATED"}})
        self.assertFalse(v1.terminal_population(state, "validation"))
        self.assertTrue(r.terminal_population(state, "validation"))
        self.assertIsNone(r.validate_stage_order("TRAIN_VALIDATION_SEAL", state))
        r._counts(state)
        self.assertEqual((state["normal_validation_terminal_count"], state["recovered_validation_terminal_count"]), (29, 1))

    def test_unbound_recovered_row_does_not_count(self):
        state = self.recovered()
        state["validation"].update({14129: {"status": "GENERATED"}, 14130: {"status": "GENERATED"}})
        del state["accounting_recovery"]
        self.assertFalse(r.terminal_population(state, "validation"))

    def test_second_recovered_row_does_not_count(self):
        state = self.recovered()
        state["validation"].update({14129: copy.deepcopy(state["validation"][14128]), 14130: {"status": "GENERATED"}})
        self.assertFalse(r.terminal_population(state, "validation"))

    def test_scientific_fit_still_needs_original_remote_seal(self):
        with self.assertRaises(PermissionError):
            r.validate_stage_order("D1_TRAINING", self.recovered(), cell="P0", fit_seed=42)

    def test_ast_route_preserves_all_original_syntax_except_four_calls(self):
        source = (r.ROOT / r.V1_SOURCE).read_text()
        tree, proof = r.transform_ledger_source(source)
        self.assertEqual(proof["routed_call_count"], 4)
        self.assertTrue(proof["reverse_AST_equality"])
        self.assertEqual(proof["original_ledger_sha256"], r.V1_SOURCE_SHA)
        original = ast.parse(source)
        for name in ("verify_terminal", "_apply", "_verify_evidence_tree"):
            a = next(node for node in original.body if isinstance(node, ast.FunctionDef) and node.name == name)
            b = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(ast.dump(a, include_attributes=False), ast.dump(b, include_attributes=False))

    def test_historical_module_globals_not_mutated(self):
        original_predicate = v1.terminal_population
        original_verify = v1.verify_terminal
        private = r._private_ledger()
        self.assertIs(v1.terminal_population, original_predicate)
        self.assertIs(v1.verify_terminal, original_verify)
        self.assertIsNot(private.verify_terminal, original_verify)
        self.assertIs(private._recovery_terminal_population, r.terminal_population)

    def terminal_fixture(self, directory, *, exit_code=None, reaped=False, status="GENERATED"):
        claim = build_test_fixture()["state"]["active"]
        parent = {key: claim[key] for key in ("operation", "assignment_id", "authority_sha256", "protocol_sha256", "review_protocol_sha256", "output")}
        parent.update(schema=v1.TERMINAL_SCHEMA, no_retry=True, worker_reaped=reaped,
                      exit_code=exit_code, child_pid=993283, status=status, evidence={})
        path = Path(directory) / "synthetic_terminal.json"
        path.write_text(json.dumps(parent))
        return claim, v1.descriptor(path, root=directory)

    def test_original_and_private_validator_both_reject_fabricated_normal_terminal(self):
        with tempfile.TemporaryDirectory() as directory:
            claim, descriptor = self.terminal_fixture(directory)
            for validator in (v1.verify_terminal, r._private_ledger().verify_terminal):
                with self.subTest(validator=validator):
                    with self.assertRaisesRegex(PermissionError, "actual exit status"):
                        validator(claim, descriptor, root=directory)

    def test_normal_failed_terminal_path_identical(self):
        with tempfile.TemporaryDirectory() as directory:
            claim, descriptor = self.terminal_fixture(directory, exit_code=9, reaped=True, status="FAILED")
            self.assertEqual(v1.verify_terminal(claim, descriptor, root=directory),
                             r._private_ledger().verify_terminal(claim, descriptor, root=directory))

    def test_future_apply_does_not_weaken_terminal_lifecycle(self):
        state = self.recovered()
        claim = {"kind": "CLAIM", "operation": "D1_VALIDATION_COLLECTION", "assignment_id": "source_14129",
                 "seed": 14129, "no_retry": True, "command": ["SYNTHETIC_NEVER_EXECUTE"]}
        r._private_ledger()._apply(state, claim, root=r.ROOT)
        r._private_ledger()._apply(state, {"kind": "START", "operation": claim["operation"],
                                         "assignment_id": claim["assignment_id"], "pid": 1}, root=r.ROOT)
        with tempfile.TemporaryDirectory() as directory:
            parent = {**state["active"], "schema": v1.TERMINAL_SCHEMA, "no_retry": True,
                      "exit_code": None, "worker_reaped": False, "child_pid": 1, "status": "GENERATED"}
            path = Path(directory) / "terminal.json"
            path.write_text(json.dumps(parent))
            with self.assertRaisesRegex(PermissionError, "actual exit status"):
                r._private_ledger()._apply(state, {"kind": "TERMINAL", "operation": claim["operation"],
                    "assignment_id": claim["assignment_id"], "parent_exit": v1.descriptor(path, root=directory)}, root=directory)


class TestReportTests(unittest.TestCase):
    def fixture(self):
        amendment = build_test_fixture()["amendment"]
        hashes = {name: "a" * 64 for name in r.EXPECTED_TESTS}
        report = {"schema": "mise.D.stage1.accounting-recovery-tests.v1", "purpose": "PURE_SYNTHETIC_VALIDATION",
                  "status": "PASS", "prior_suite_count": 21, "recovery_source_sha256": amendment["recovery_source_sha256"],
                  "results": [{"test": name, "source_sha256": hashes[name], "passed": True, "return_code": 0, "count": 1}
                              for name in r.EXPECTED_TESTS], "test_count": 25,
                  "source14128_and_original_ledger_bytes_unchanged": True,
                  "scientific_collection_training_inference": False, "native_environments_constructed": False,
                  "scientific_checkpoints_loaded": False, "commissioning_rerun": False}
        return report, amendment, hashes

    def test_complete_exact_source_registry_passes(self):
        r.validate_test_report(*self.fixture())

    def test_status_pass_without_actual_registry_fails(self):
        report, amendment, hashes = self.fixture()
        report["results"] = []
        with self.assertRaises(PermissionError):
            r.validate_test_report(report, amendment, hashes)

    def test_untested_code_hash_fails(self):
        report, amendment, hashes = self.fixture()
        report["recovery_source_sha256"] = {}
        with self.assertRaises(PermissionError):
            r.validate_test_report(report, amendment, hashes)

    def test_missing_or_failed_or_changed_suite_fails(self):
        for change in ("remove", "fail", "hash", "empty", "total"):
            with self.subTest(change=change):
                report, amendment, hashes = self.fixture()
                if change == "remove":
                    report["results"].pop()
                elif change == "fail":
                    report["results"][0]["passed"] = False
                elif change == "hash":
                    report["results"][0]["source_sha256"] = "0" * 64
                elif change == "empty":
                    report["results"][0]["count"] = 0
                else:
                    report["test_count"] = 26
                with self.assertRaises(PermissionError):
                    r.validate_test_report(report, amendment, hashes)

    def test_report_cannot_claim_native_execution(self):
        report, amendment, hashes = self.fixture()
        report["native_environments_constructed"] = True
        with self.assertRaises(PermissionError):
            r.validate_test_report(report, amendment, hashes)


if __name__ == "__main__":
    unittest.main()
