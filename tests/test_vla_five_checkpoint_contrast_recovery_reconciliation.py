"""Pure synthetic reconciliation tests; never access study evidence or models."""

import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile_vla_five_checkpoint_contrast_recovery as reconcile
from test_vla_five_checkpoint_contrast_analysis import fixture


def ref(label, digest=None):
    return {"path": f"synthetic/{label}", "sha256": digest or hashlib.sha256(label.encode()).hexdigest(), "bytes": 1}


def event_for(cell, code=0, *, claimed=True, launched=True):
    pid = cell["result"]["worker_process_id"] if cell["result"] else 200001
    return {
        "cell_id": cell["cell_id"], "seed": cell["seed"], "variant": cell["variant"],
        "worker_pid": pid if launched else None, "parent_pid": 123,
        "returncode": code, "native_termination": reconcile.recovery.native_returncode(code),
        "signal": -code if type(code) is int and code < 0 else None,
        "claim_exists": claimed, "valid_completion": cell["status"] == reconcile.COMPLETE,
        "completion_validation_error": None, "parent_started_at": "synthetic-start", "finished_at": "synthetic-end",
        "wall_seconds": 1.0, "peak_observed_rss_bytes": 256, "starting_process": None,
        "last_alive_process": None, "ending_process_after_exit": None,
        "resource_before": {}, "resource_after": {}, "resource_health_findings": [],
        "process_cleanup_verified": True, "log": "synthetic/log", "log_sha256": ref("log")["sha256"],
        "child_telemetry": None, "child_telemetry_sha256": None,
        "parent_error": None, "parent_errors": [], "go_sent": claimed, "worker_launched": launched,
    }


def terminal_for(cells, *, stop=None):
    return {"assigned_total": 480, "counts": {status: sum(c["status"] == status for c in cells) for status in reconcile.STATUSES},
            "status": "PROSPECTIVE_STOP" if stop else "QUEUE_EXHAUSTED", "reason": stop,
            "at": "synthetic-terminal", "no_further_execution_authorized": True, "no_rerun_or_replacement": True,
            "native_termination_count": sum(reconcile.recovery.native_returncode(c["worker_exit"]["returncode"])
                                            for c in cells[1:] if c["worker_exit"])}


def make_unstarted(cell):
    cell.update(status=reconcile.UNSTARTED, result=None, artifacts={}, worker_exit=None, technical_reason=None)


def make_missing(cell, code=-11):
    cell.update(status=reconcile.NATIVE_MISSING if reconcile.recovery.native_returncode(code) else reconcile.OTHER_MISSING,
                result=None, technical_reason=f"synthetic returncode={code}")
    cell["artifacts"].pop("completion", None)
    cell["artifacts"]["missing"] = ref(cell["cell_id"] + "/missing")
    cell["worker_exit"] = event_for(cell, code)


def population_fixture():
    protocol, rows, offline = fixture()
    assigned = reconcile.assignment_registry(protocol)
    for index, row in enumerate(rows[1:], 1):
        row["worker_process_id"] = 200000 + index
        row["model_call_start_index_in_worker"] = 0 if row["model_seed"] is not None else None
        for decision in row["decisions"]:
            decision["model_call_index_in_worker"] = decision["decision_index"]
            decision["first_call_in_worker_for_model"] = decision["decision_index"] == 0
    cells = []
    for assignment, row in zip(assigned, rows):
        cell = {"cell_id": assignment["cell_id"], "seed": assignment["seed"], "variant": assignment["variant"],
                "status": reconcile.COMPLETE, "result": row, "artifacts": {
                    label: ref(f"{assignment['cell_id']}/{label}") for label in ("result", "claim", "completion", "launch", "worker_exit")},
                "worker_exit": None, "technical_reason": None}
        if cells:
            cell["worker_exit"] = event_for(cell)
        else:
            cell["artifacts"]["result"] = ref("preserved-original-result", reconcile.PRESERVED_RESULT_SHA256)
            cell["artifacts"].pop("worker_exit")
        cells.append(cell)
    queue = {"assigned_total": 480, "completed_count": 1, "remaining_count": 479,
             "assigned_cells": assigned, "remaining_cells": copy.deepcopy(assigned[1:]), "cells": copy.deepcopy(assigned[1:]),
             "completed_cells": [copy.deepcopy({**assigned[0], **cells[0]["artifacts"]})]}
    return protocol, rows, offline, queue, cells


class AccountingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = population_fixture()

    def setUp(self):
        self.protocol, self.rows, self.offline, self.queue, self.cells = copy.deepcopy(self.base)

    def account(self, stop=None):
        return reconcile.account_assigned_population(self.protocol, self.queue, self.cells, terminal_for(self.cells, stop=stop))

    def test_complete480_exact_frozen_delegation_and450_actual_first_calls(self):
        accounting = self.account()
        provenance = {"synthetic": True}
        observed = reconcile.frozen_analysis_or_withhold(self.protocol, accounting, self.offline, provenance)
        expected = reconcile.frozen.analyze_rows(self.protocol, self.rows, self.offline, provenance)
        self.assertEqual(observed, expected)
        self.assertEqual(observed[0]["completeness"]["actual_first_calls_after_worker_model_load"], 450)
        self.assertEqual(observed[0]["completeness"]["first_call_condition_counts"], {"clean": 150, "moderate": 150, "strong": 150})
        self.assertEqual(accounting["resumed_cells_completed"], 479)
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells))

    def test_native_missing_blocks_every_estimate_without_available_case(self):
        make_missing(self.cells[2])
        accounting = self.account()
        with mock.patch.object(reconcile.frozen, "analyze_rows", side_effect=AssertionError("must not estimate")):
            analysis, publication = reconcile.frozen_analysis_or_withhold(self.protocol, accounting, None)
        self.assertFalse(accounting["frozen_complete_analysis_eligible"])
        self.assertEqual(analysis["status_counts"][reconcile.NATIVE_MISSING], 1)
        self.assertEqual(len(publication["assigned_cells"]), 480)
        self.assertIsNone(publication["assigned_cells"][2]["observed_success"])
        for variant in analysis["variants"].values():
            self.assertEqual(variant["assigned"], 30)
            self.assertIsNone(variant["success_rate"])
            self.assertIsNone(variant["wilson95"])
        for comparison in analysis["primary_comparisons"]:
            for name in ("estimate", "estimate_percentage_points", "confidence_interval", "exact_mcnemar_p", "holm_adjusted_p"):
                self.assertIsNone(comparison[name])
        self.assertIsNone(analysis["finite_panel_descriptive"])
        self.assertIsNone(analysis["shared_ungated_diagnostics"])
        self.assertIsNone(analysis["offline_strong_to_closed_loop_join"])

    def test_other_missing_and_unstarted_remain_separate_from_scientific_failure(self):
        make_missing(self.cells[1], 1)
        for cell in self.cells[2:]:
            make_unstarted(cell)
        result = self.account("non_native_worker_error")
        self.assertEqual(result["status_counts"], {reconcile.COMPLETE: 1, reconcile.NATIVE_MISSING: 0, reconcile.OTHER_MISSING: 1, reconcile.UNSTARTED: 478})
        self.assertEqual((result["successes"], result["scientific_physical_failures"], result["gate_rejections"]), (1, 0, 0))
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop="non_native_worker_error"))

    def test_complete_then_native_exit_remains_scientifically_complete(self):
        self.cells[1]["worker_exit"] = event_for(self.cells[1], -11)
        result = self.account()
        self.assertEqual(result["status_counts"][reconcile.COMPLETE], 480)
        self.assertEqual(result["resumed_native_termination_events"], 1)
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells))

    def test_two_native_events_trigger_stop_even_one_is_completed(self):
        self.cells[1]["worker_exit"] = event_for(self.cells[1], -11)
        make_missing(self.cells[2])
        for cell in self.cells[3:]:
            make_unstarted(cell)
        stop = "prospective_native_termination_limit_reached"
        self.account(stop)
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop=stop))

    def test_any_execution_after_prospective_stop_rejected(self):
        make_missing(self.cells[1], 1)
        with self.assertRaisesRegex(ValueError, "after the prospective"):
            reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop="non_native_worker_error"))

    def test_preclaim_process_launch_failure_stays_unstarted(self):
        for cell in self.cells[1:]:
            make_unstarted(cell)
        cell = self.cells[1]
        cell["artifacts"] = {name: ref(name) for name in ("launch", "worker_exit", "log")}
        cell["preclaim_worker_attempt"] = True
        event = event_for(cell, None, claimed=False, launched=False)
        event["parent_error"] = {"stage": "launch", "traceback": "synthetic exception"}
        event["parent_errors"] = [event["parent_error"]]
        cell["worker_exit"] = event
        result = self.account("parent_orchestration_error")
        self.assertEqual(result["status_counts"][reconcile.UNSTARTED], 479)
        self.assertEqual(result["resumed_cells_attempted"], 0)
        self.assertEqual(result["resumed_worker_launch_attempts_including_preclaim"], 1)
        self.assertEqual(result["resumed_worker_processes_launched"], 0)
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop="parent_orchestration_error"))

    def test_resource_warning_requires_same_prospective_stop(self):
        event = self.cells[1]["worker_exit"]
        event["resource_health_findings"] = [{"finding": "positive synthetic warning"}]
        for cell in self.cells[2:]:
            make_unstarted(cell)
        stop = "positive_systemic_resource_health_warning"
        reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop=stop))
        with self.assertRaises(ValueError):
            reconcile.validate_stop_policy(self.cells, terminal_for(self.cells, stop="other reason"))

    def test_queue_reorder_replacement_or_extra_assignment_rejected(self):
        for field in ("assigned_cells", "remaining_cells", "cells"):
            queue = copy.deepcopy(self.queue)
            queue[field][1], queue[field][2] = queue[field][2], queue[field][1]
            with self.assertRaises(ValueError):
                reconcile.validate_queue(self.protocol, queue)
        self.queue["remaining_count"] = 480
        with self.assertRaises(ValueError):
            self.account()

    def test_missing_duplicate_invented_cells_rejected(self):
        terminal = terminal_for(self.cells)
        for cells in (self.cells[:-1], self.cells[:-1] + [self.cells[0]]):
            with self.assertRaises(ValueError):
                reconcile.account_assigned_population(self.protocol, self.queue, cells, terminal)
        self.cells[-1]["cell_id"] = "invented"
        with self.assertRaises(ValueError):
            self.account()

    def test_preserved_original_digest_and_outcome_must_not_change(self):
        self.cells[0]["artifacts"]["result"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Original successful"):
            self.account()
        self.cells[0]["artifacts"]["result"]["sha256"] = reconcile.PRESERVED_RESULT_SHA256
        self.queue["completed_cells"][0]["result"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Preserved result"):
            self.account()

    def test_null_bool_exitcode_for_claimed_cells_rejected(self):
        for code in (None, True, "-11"):
            self.cells[1]["worker_exit"]["returncode"] = code
            with self.assertRaisesRegex(ValueError, "literal exit code"):
                self.account()

    def test_missingness_never_receives_outcome_and_unstarted_never_claim(self):
        row = self.cells[1]["result"]
        make_missing(self.cells[1])
        self.cells[1]["result"] = row
        with self.assertRaisesRegex(ValueError, "scientific outcome"):
            self.account()
        make_unstarted(self.cells[1])
        self.cells[1]["artifacts"]["claim"] = ref("unexpectedclaim")
        with self.assertRaisesRegex(ValueError, "execution evidence"):
            self.account("synthetic stop")

    def test_attempts_after_unstarted_suffix_rejected(self):
        make_unstarted(self.cells[1])
        with self.assertRaisesRegex(ValueError, "queue order"):
            self.account("synthetic stop")

    def test_missing_native_status_cannot_be_other_or_scientific_failure(self):
        make_missing(self.cells[1])
        self.cells[1]["status"] = reconcile.OTHER_MISSING
        with self.assertRaisesRegex(ValueError, "classification"):
            self.account()

    def test_terminal_counts_scope_and_native_events_checked(self):
        for key, value in (("assigned_total", 479), ("no_further_execution_authorized", False), ("native_termination_count", 1)):
            terminal = terminal_for(self.cells)
            terminal[key] = value
            with self.assertRaises(ValueError):
                reconcile.account_assigned_population(self.protocol, self.queue, self.cells, terminal)


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def journal(self, payload, complete=False):
        path = self.root / "synthetic.jsonl"
        path.write_bytes(payload)
        return reconcile.journal_audit(path, "synthetic-cell", complete=complete)

    def record(self, index=0):
        return {"cell_id": "synthetic-cell", "recorded_at": "synthetic-time", "decision": {"decision_index": index, "predicted_phase": 999}}

    def test_empty_ungated_and_exact_raw_prediction_preservation(self):
        self.assertEqual(self.journal(b"", True)["decoded_record_count"], 0)
        record = self.record()
        result = self.journal((json.dumps(record) + "\n").encode(), True)
        self.assertEqual(result["decoded_records"], [record])

    def test_truncated_last_record_retained_explicitly_only_if_missing(self):
        payload = (json.dumps(self.record()) + '\n{"cell_id":').encode()
        result = self.journal(payload)
        self.assertEqual(result["decoded_record_count"], 1)
        self.assertEqual(result["malformed_final_record"]["line_index"], 1)
        self.assertFalse(result["scientific_endpoint_available"])
        with self.assertRaises(ValueError):
            self.journal(payload, True)

    def test_malformed_interior_identity_and_decision_order_rejected(self):
        for payload in (b"{\n{}\n", (json.dumps(self.record(1)) + "\n").encode(), b'{"cell_id":"other","recorded_at":"x","decision":{"decision_index":0}}\n'):
            with self.assertRaises(ValueError):
                self.journal(payload)

    def test_unterminated_valid_record_remains_observed(self):
        result = self.journal(json.dumps(self.record()).encode())
        self.assertTrue(result["unterminated_final_line"])
        self.assertEqual(result["decoded_record_count"], 1)

    def test_artifact_path_escape_and_symlink_rejected(self):
        for relative in ("../escape", "/absolute"):
            with self.assertRaises(ValueError):
                reconcile._path(self.root, relative)
        path = self.root / "real"
        path.write_text("synthetic")
        (self.root / "link").symlink_to(path)
        with self.assertRaises(ValueError):
            reconcile._path(self.root, "link")

    def test_bound_hash_and_during_read_mutation_rejected(self):
        path = self.root / "record.json"
        path.write_text('{"synthetic":true}')
        inventory = {}
        ref_value = reconcile._reference(self.root, path, inventory)
        document, _ = reconcile._bound_document(self.root, ref_value, inventory)
        self.assertTrue(document["synthetic"])
        with self.assertRaises(ValueError):
            reconcile._bound_document(self.root, {**ref_value, "sha256": "0" * 64}, {})
        path.write_text('{"synthetic":false}')
        with self.assertRaisesRegex(ValueError, "changed during"):
            reconcile._reference(self.root, path, inventory)


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        protocol, _, _, _, cells = population_fixture()
        self.assignment = reconcile.assignment_registry(protocol)[1]
        self.cell = cells[1]
        self.event = self.cell["worker_exit"]
        self.refs = {"log": ref("log"), "child_telemetry": ref("child")}
        self.event["child_telemetry"] = self.refs["child_telemetry"]["path"]
        self.event["child_telemetry_sha256"] = self.refs["child_telemetry"]["sha256"]
        pid = self.event["worker_pid"]
        self.claim = {"worker_pid": pid, "parent_pid": 123}
        self.documents = {"child_telemetry": {"cell_id": self.cell["cell_id"], "start": {"pid": pid},
                          "end": {"pid": pid, "environment_closed": True, "exactly_one_evaluation_call": True}}}

    def validate(self, status=reconcile.COMPLETE, claim=True):
        reconcile._validate_exit(self.assignment, self.event, status, self.claim if claim else None, self.documents, self.refs)

    def test_complete_one_cell_lifecycle(self):
        self.validate()

    def test_valid_complete_with_unconfirmed_go_retained_only_for_send_go_error(self):
        self.event["go_sent"] = False
        self.event["parent_error"] = {"stage": "send_go", "traceback": "synthetic flush confirmation error"}
        self.event["parent_errors"] = [self.event["parent_error"]]
        self.validate()
        self.assertEqual(reconcile.recovery.stop_reason(self.event, self.cell["result"], 0, 2), "parent_orchestration_error")
        self.event["parent_error"]["stage"] = "write_claim"
        with self.assertRaisesRegex(ValueError, "Unconfirmed GO"):
            self.validate()

    def test_complete_native_teardown_can_have_missing_or_partial_child_telemetry(self):
        self.event.update(returncode=-11, native_termination=True, signal=11)
        self.documents = {}
        self.validate()
        self.refs.pop("child_telemetry")
        self.event.update(child_telemetry=None, child_telemetry_sha256=None)
        self.validate()

    def test_clean_complete_missing_telemetry_or_false_close_rejected(self):
        self.documents = {}
        with self.assertRaisesRegex(ValueError, "malformed ending"):
            self.validate()
        self.refs.pop("child_telemetry")
        self.event.update(child_telemetry=None, child_telemetry_sha256=None)
        with self.assertRaisesRegex(ValueError, "required ending"):
            self.validate()

    def test_null_pid_returncode_requires_preclaim_launch_error(self):
        self.event = event_for({**self.cell, "result": None, "status": reconcile.UNSTARTED}, None, claimed=False, launched=False)
        self.event["parent_error"] = {"stage": "launch", "traceback": "synthetic"}
        self.event["parent_errors"] = [self.event["parent_error"]]
        self.refs.pop("child_telemetry")
        self.documents = {}
        self.validate(reconcile.UNSTARTED, False)
        self.event["worker_launched"] = True
        with self.assertRaisesRegex(ValueError, "literal exit code"):
            self.validate(reconcile.UNSTARTED, False)

    def test_positive_resource_warning_must_match_snapshots(self):
        self.event["resource_before"] = {"container_memory": {"memory.events": "oom 0\noom_kill 0\n"}}
        self.event["resource_after"] = {"container_memory": {"memory.events": "oom 1\noom_kill 1\n"}}
        with self.assertRaisesRegex(ValueError, "Resource-health"):
            self.validate()
        self.event["resource_health_findings"] = reconcile.recovery.resource_health_findings(self.event["resource_before"], self.event["resource_after"], self.event["worker_pid"])
        self.validate()

    def test_pid_hash_signal_go_and_parent_error_bindings(self):
        mutations = (("worker_pid", 1), ("log_sha256", "0" * 64), ("signal", 11), ("go_sent", False),
                     ("parent_error", {"stage": "error", "traceback": "unrecorded"}))
        original = copy.deepcopy(self.event)
        for key, value in mutations:
            self.event = {**original, key: value}
            with self.assertRaises(ValueError):
                self.validate()


class ExclusiveOutputTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.protocol, self.rows, self.offline, self.queue, self.cells = population_fixture()
        self.accounting = reconcile.account_assigned_population(self.protocol, self.queue, self.cells, terminal_for(self.cells))
        self.amendment = {"outputs": {"visualization": "synthetic/recovered_visualization"}}

    def run_mocked(self, *, visual=None):
        with mock.patch.object(reconcile.recovery, "ROOT", self.root), \
             mock.patch.object(reconcile.frozen.runner, "read_protocol", return_value=self.protocol), \
             mock.patch.object(reconcile, "load_recovery_inputs", return_value=(self.protocol, self.amendment, self.accounting, self.offline, {"synthetic": True})), \
             mock.patch.object(reconcile.frozen, "validate_visualization", return_value={"passed": True}, side_effect=visual) as validator:
            result = reconcile.reconcile()
            return result, validator

    def test_complete_exclusive_outputs_and_only_visual_path_projection(self):
        before = copy.deepcopy(self.protocol)
        result, validator = self.run_mocked()
        self.assertEqual(result["scientific_analysis"], "UNCHANGED_FROZEN_ANALYSIS")
        self.assertEqual(self.protocol, before)
        projected = validator.call_args.args[0]
        expected = copy.deepcopy(before)
        expected["outputs"]["visualization"] = self.amendment["outputs"]["visualization"]
        self.assertEqual(projected, expected)
        self.assertEqual(len(list(self.root.rglob("*.json"))), 4)
        with self.assertRaises(FileExistsError):
            self.run_mocked()

    def test_incomplete_writes_only_counts_and_never_runs_visual_or_estimator(self):
        make_missing(self.cells[1])
        self.accounting = reconcile.account_assigned_population(self.protocol, self.queue, self.cells, terminal_for(self.cells))
        with mock.patch.object(reconcile.frozen, "analyze_rows", side_effect=AssertionError("not authorized")):
            result, validator = self.run_mocked()
        validator.assert_not_called()
        self.assertEqual(result["scientific_analysis"], "WITHHELD_COUNTS_ONLY")
        saved = json.loads((self.root / self.protocol["outputs"]["analysis"]).read_text())
        self.assertFalse(saved["available_case_estimator_performed"])
        self.assertTrue(saved["no_further_execution_authorized"])

    def test_visual_failure_writes_nothing(self):
        with self.assertRaises(ValueError):
            self.run_mocked(visual=ValueError("synthetic visual mismatch"))
        self.assertEqual(list(self.root.rglob("*.json")), [])


class FilesystemProvenanceTests(unittest.TestCase):
    """Full hash/claim/journal traversal over temporary synthetic files only."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.protocol, self.rows, _, self.queue, self.cells = population_fixture()
        self.protocol["scene"] = {"sha256": "a" * 64}
        self.authority = {"parent_commit": "b" * 40, "original_protocol_sha256": reconcile.recovery.ORIGINAL_SHA,
                          "amendment_sha256": "c" * 64, "diagnostic_manifest_sha256": None, "mode": "study"}
        self.amendment = {"_mode": "study", "_amendment_path": "synthetic/amendment.yaml", "_amendment_sha256": "c" * 64,
                          "outputs": {"namespace": reconcile.NAMESPACE, "visualization": reconcile.NAMESPACE + "/visualization"},
                          "original_protocol": {"path": "synthetic/original.yaml", "sha256": reconcile.recovery.ORIGINAL_SHA},
                          "implementation_sha256": {}, "interruption_commit": reconcile.recovery.INTERRUPTION,
                          "systemic_stop": {"maximum_native_missing": 2}}
        self.fp = {"synthetic_only": True}
        for target, name, value in ((reconcile.recovery, "ROOT", self.root), (reconcile.frozen.runner, "ROOT", self.root),
                                    (reconcile.frozen.runner, "fingerprint", lambda protocol: self.fp),
                                    (reconcile.frozen.runner, "read_protocol", lambda **kw: self.protocol),
                                    (reconcile.recovery, "read_amendment", lambda *args, **kw: self.amendment),
                                    (reconcile, "_verify_committed_authority", lambda *args: None)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        old_result, old_claim, old_marker = reconcile.frozen.runner.paths_for(self.protocol, *reconcile.PRESERVED_KEY)
        result_ref = self.write(old_result, {"fingerprint": self.fp, "result": self.rows[0]})
        claim_ref = self.write(old_claim, {"fingerprint": self.fp, "seed": 12001, "variant": "ungated"})
        marker_ref = self.write(old_marker, {"seed": 12001, "variant": "ungated", "result_sha256": result_ref["sha256"], "claim_sha256": claim_ref["sha256"]})
        launch_ref = self.write(self.root / "synthetic/original_launch.json", {"synthetic": True})
        self.queue["completed_cells"][0].update(result=result_ref, claim=claim_ref, completion=marker_ref, launch=launch_ref)
        for module, name in ((reconcile, "PRESERVED_RESULT_SHA256"), (reconcile.recovery, "COMPLETED_SHA")):
            patch = mock.patch.object(module, name, result_ref["sha256"])
            patch.start()
            self.addCleanup(patch.stop)
        self.queue.update(original_protocol=self.amendment["original_protocol"], execution_freeze_commit=reconcile.recovery.FREEZE,
                          interruption_commit=reconcile.recovery.INTERRUPTION)
        self.amendment["queue"] = self.write(self.root / "synthetic/queue.json", self.queue)
        self.complete_paths = self.worker(1, complete=True)
        self.missing_paths = self.worker(2, complete=False)
        for cell in self.cells[3:]:
            make_unstarted(cell)
        terminal = terminal_for(self.cells, stop="prospective_native_termination_limit_reached")
        terminal["recovery_authority"] = self.authority
        self.write(self.root / reconcile.NAMESPACE / "terminal.json", terminal)

    def write(self, path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document))
        return {"path": str(path.relative_to(self.root)), "sha256": reconcile.recovery.sha(path), "bytes": path.stat().st_size}

    def worker(self, index, *, complete):
        assignment = self.queue["assigned_cells"][index]
        cell = self.cells[index]
        paths = reconcile.recovery.paths_for(self.amendment, assignment["seed"], assignment["variant"])
        if not complete:
            make_missing(cell)
        event = event_for(cell, -11)
        cell["worker_exit"] = event
        launch = {"seed": cell["seed"], "variant": cell["variant"], "mode": "study", "parent_commit": self.authority["parent_commit"],
                  "outputs": self.amendment["outputs"], "amendment_path": self.amendment["_amendment_path"], "manifest_path": None}
        launch_ref = self.write(paths["launches"], launch)
        ready = {"cell_id": cell["cell_id"], "worker_pid": event["worker_pid"], "launch_sha256": launch_ref["sha256"]}
        self.write(paths["ready"], ready)
        claim = {key: assignment[key] for key in ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint")}
        claim.update(worker_pid=event["worker_pid"], parent_pid=123, parent_commit=self.authority["parent_commit"],
                     start_timestamp="synthetic-start", protocol_sha256=reconcile.recovery.ORIGINAL_SHA,
                     amendment_sha256=self.amendment["_amendment_sha256"], recovery_authority=self.authority,
                     launch_sha256=launch_ref["sha256"])
        claim_ref = self.write(paths["claims"], claim)
        paths["predictions"].parent.mkdir(parents=True, exist_ok=True)
        if complete:
            paths["predictions"].write_text("".join(json.dumps({"cell_id": cell["cell_id"], "recorded_at": "synthetic", "decision": decision}) + "\n" for decision in cell["result"]["decisions"]))
            payload = {"schema_version": "mise.research.five-checkpoint-contrast-episode.v1", "classification": "STUDY",
                       "authority": {"execution_commit": self.authority["parent_commit"]}, "recovery_authority": self.authority,
                       "fingerprint": self.fp, "result": cell["result"]}
            result_ref = self.write(paths["episodes"], payload)
            self.write(paths["completed"], {"cell_id": cell["cell_id"], "seed": cell["seed"], "variant": cell["variant"],
                                            "worker_pid": event["worker_pid"], "result_sha256": result_ref["sha256"],
                                            "claim_sha256": claim_ref["sha256"], "prediction_journal_sha256": reconcile.recovery.sha(paths["predictions"]),
                                            "environment_closed_before_result_publication": True})
        else:
            paths["predictions"].write_bytes(b'{"unfinished_native_record":')
        paths["log"].parent.mkdir(parents=True, exist_ok=True)
        paths["log"].write_text("synthetic native termination, no inferred cause")
        event.update(log=str(paths["log"].relative_to(self.root)), log_sha256=reconcile.recovery.sha(paths["log"]))
        exit_ref = self.write(paths["worker_exits"], event)
        if not complete:
            self.write(paths["missing"], {"cell_id": cell["cell_id"], "status": reconcile.NATIVE_MISSING,
                                          "claim_sha256": claim_ref["sha256"], "worker_exit_sha256": exit_ref["sha256"],
                                          "scientific_success": None, "gate_rejection": None, "retained_partial_result": None,
                                          "prediction_journal": str(paths["predictions"].relative_to(self.root)),
                                          "prediction_journal_sha256": reconcile.recovery.sha(paths["predictions"])})
        return paths

    def test_real_hash_traversal_preserves_complete_native_and_partial_missing_journal(self):
        _, _, accounting, offline, provenance = reconcile.load_recovery_inputs()
        self.assertEqual(accounting["status_counts"], {reconcile.COMPLETE: 2, reconcile.NATIVE_MISSING: 1, reconcile.OTHER_MISSING: 0, reconcile.UNSTARTED: 477})
        self.assertIsNone(offline)
        self.assertGreater(len(provenance["input_inventory"]), 20)
        missing = provenance["prediction_journal_audits"][self.cells[2]["cell_id"]]
        self.assertEqual(missing["malformed_final_record"]["line_index"], 0)
        self.assertFalse(missing["scientific_endpoint_available"])

    def test_completed_journal_byte_drift_rejected(self):
        with self.complete_paths["predictions"].open("a") as handle:
            handle.write("\n")
        with self.assertRaises(ValueError):
            reconcile.load_recovery_inputs()

    def test_claim_checkpoint_drift_detected_even_after_consistent_rehash(self):
        claim = json.loads(self.complete_paths["claims"].read_text())
        claim["checkpoint"]["sha256"] = "0" * 64
        changed = self.write(self.complete_paths["claims"], claim)
        marker = json.loads(self.complete_paths["completed"].read_text())
        marker["claim_sha256"] = changed["sha256"]
        self.write(self.complete_paths["completed"], marker)
        with self.assertRaisesRegex(ValueError, "checkpoint assignment"):
            reconcile.load_recovery_inputs()

    def test_replacement_or_rerun_artifact_rejected(self):
        path = self.complete_paths["claims"].parent / "seed_12031_ungated.json"
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Extra/repeated"):
            reconcile.load_recovery_inputs()

    def test_original_namespace_reexecution_rejected(self):
        path = reconcile.frozen.runner.paths_for(self.protocol, self.cells[3]["seed"], self.cells[3]["variant"])[1]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError, "old namespace"):
            reconcile.load_recovery_inputs()

    def partial_claim_fixture(self, *, stage="write_claim", go=False):
        paths = self.missing_paths
        raw_claim = b'{"cell_id":"synthetic-interrupted-write'
        paths["claims"].write_bytes(raw_claim)
        paths["predictions"].unlink()  # Only this test's temporary, generated bytes.
        event = json.loads(paths["worker_exits"].read_text())
        event.update(returncode=1, native_termination=False, signal=None, go_sent=go,
                     parent_error={"stage": stage, "traceback": "synthetic write/flush error"})
        event["parent_errors"] = [event["parent_error"]]
        event_ref = self.write(paths["worker_exits"], event)
        missing = json.loads(paths["missing"].read_text())
        missing.update(status=reconcile.OTHER_MISSING, claim_sha256=reconcile.recovery.sha(paths["claims"]),
                       worker_exit_sha256=event_ref["sha256"], prediction_journal=None, prediction_journal_sha256=None)
        self.write(paths["missing"], missing)
        self.cells[2].update(status=reconcile.OTHER_MISSING, worker_exit=event)
        terminal = terminal_for(self.cells, stop="parent_orchestration_error")
        terminal["recovery_authority"] = self.authority
        self.write(self.root / reconcile.NAMESPACE / "terminal.json", terminal)
        return raw_claim

    def test_partial_claim_is_explicit_other_missing_with_no_invented_claim_fields(self):
        raw_claim = self.partial_claim_fixture()
        _, _, accounting, offline, provenance = reconcile.load_recovery_inputs()
        self.assertEqual(accounting["status_counts"], {reconcile.COMPLETE: 2, reconcile.NATIVE_MISSING: 0, reconcile.OTHER_MISSING: 1, reconcile.UNSTARTED: 477})
        observed = accounting["cells"][2]
        self.assertIsNone(observed["result"])
        self.assertFalse(observed["preclaim_worker_attempt"])
        self.assertFalse(observed["partial_claim_provenance"]["claim_fields_validated"])
        self.assertFalse(observed["partial_claim_provenance"]["scientific_outcome_inferred"])
        self.assertEqual(self.missing_paths["claims"].read_bytes(), raw_claim)
        self.assertEqual(observed["artifacts"]["claim"]["sha256"], hashlib.sha256(raw_claim).hexdigest())
        self.assertEqual(observed["partial_json_parse_errors"]["claim"]["status"], "PRESERVED_UNPARSEABLE_PARTIAL_BYTES")
        self.assertIsNone(offline)
        self.assertTrue(provenance["input_inventory"])

    def test_partial_claim_without_exact_parent_write_error_or_with_go_is_rejected(self):
        self.partial_claim_fixture(stage="send_go")
        with self.assertRaisesRegex(ValueError, "Partial CLAIM is allowed"):
            reconcile.load_recovery_inputs()

    def test_partial_claim_cannot_acquire_go_or_native_evidence(self):
        self.partial_claim_fixture(go=True)
        with self.assertRaisesRegex(ValueError, "Partial CLAIM is allowed"):
            reconcile.load_recovery_inputs()

    def test_partial_claim_requires_exact_ready_pid(self):
        self.partial_claim_fixture()
        ready = json.loads(self.missing_paths["ready"].read_text())
        ready["worker_pid"] += 1
        self.write(self.missing_paths["ready"], ready)
        with self.assertRaisesRegex(ValueError, "READY/launch/PID"):
            reconcile.load_recovery_inputs()


if __name__ == "__main__":
    unittest.main()
