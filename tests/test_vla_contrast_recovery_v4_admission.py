"""Pure/mock future-bundle tests; temporary files, no models or simulators."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vla_contrast_recovery_v4_admission as admission
import run_vla_five_checkpoint_contrast_recovery_v4 as runner
from test_vla_five_checkpoint_contrast_recovery_reconciliation import population_fixture, event_for


class RealBundleMockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_protocol, cls.base_rows, _, _, _ = population_fixture()
        cls.intrinsic, cls.extraction = admission._intrinsic_extraction()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.protocol = copy.deepcopy(self.base_protocol)
        protocol_path = self.root / "synthetic_protocol.json"
        protocol_path.write_text(json.dumps(self.protocol))
        self.protocol_sha = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
        plan = [(997101, "ungated"), (997101, "model_42_clean"),
                (997102, "model_42_clean"), (997102, "model_42_moderate"), (997102, "model_123_clean")]
        claim_path = self.root / "mock_orphan.json"
        claim_path.write_text(json.dumps({"classification": "NON_STUDY_MOCK_ORPHAN", "scientific_outcome": None}))
        self.settings = {"_mode": "commission", "_manifest_path": "manifest.json", "_manifest_sha256": "d" * 64,
                         "_authority": {"execution_commit": "b" * 40},
                         "outputs": {"namespace": "artifacts/research/synthetic_v4_commission", "visualization": "synthetic/visual"},
                         "original_protocol": {"path": "synthetic_protocol.json", "sha256": self.protocol_sha},
                         "implementation_sha256": {admission.SOURCE_PATH: "e" * 64},
                         "commission_cells": runner._commission_registry(plan, self.protocol),
                         "orphan_reference_binding": {"seed": 997102, "cell_id": "seed_997102_ungated",
                             "kind": "NON_STUDY_MOCK_ORPHAN", "claim": {"path": "mock_orphan.json", "sha256": runner.sha(claim_path)}}}
        v2 = admission.dependencies()
        for target, key, value in ((admission, "ROOT", self.root), (runner, "ROOT", self.root),
                                    (runner.v1, "ROOT", self.root), (runner.original, "ROOT", self.root),
                                    (runner.v1, "ORIGINAL_SHA", self.protocol_sha), (runner, "ORIGINAL_SHA", self.protocol_sha),
                                    (runner.original, "fingerprint", lambda protocol: {"synthetic": True}),
                                    (admission, "_assert_settings", mock.Mock()),
                                    (admission, "_intrinsic_extraction", lambda: (self.__class__.intrinsic, self.extraction))):
            patch = mock.patch.object(target, key, value)
            patch.start()
            self.addCleanup(patch.stop)
        rows = {row["variant"]: row for row in self.base_rows if row["seed"] == 12002}
        self.plan = plan
        for index, (seed, variant) in enumerate(plan):
            row = copy.deepcopy(rows[variant])
            row.update(seed=seed, worker_process_id=710000 + index, assignment_index=index,
                       model_call_start_index_in_worker=0 if row["model_seed"] is not None else None,
                       randomization={"offset": (.001, -.002)})
            for decision in row["decisions"]:
                decision["model_call_index_in_worker"] = decision["decision_index"]
                decision["first_call_in_worker_for_model"] = decision["decision_index"] == 0
            row.update(admission.derive_matched_validation(self.protocol, self.settings, row))
            self.write_cell(row)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return {"path": str(path.relative_to(self.root)), "sha256": runner.sha(path), "bytes": path.stat().st_size}

    def write_cell(self, row):
        seed, variant = row["seed"], row["variant"]
        index = row["assignment_index"]
        paths = runner.paths_for(self.settings, seed, variant)
        authority = runner._authority(self.settings)
        assignment = runner.assignment_for(self.settings, seed, variant)
        launch = {"mode": "commission", "seed": seed, "variant": variant, "outputs": self.settings["outputs"],
                  "amendment_path": None, "manifest_path": self.settings["_manifest_path"],
                  "parent_commit": authority["parent_commit"], "assignment_index": index}
        launch_ref = self.write(paths["launches"], launch)
        start = {"pid": row["worker_process_id"], "at": "2030-01-01T00:00:01+00:00", "process": {}, "container_memory": {}}
        claim = {key: assignment[key] for key in ("assignment_index", "cell_id", "seed", "variant", "model_seed", "condition", "checkpoint")}
        claim.update(worker_pid=row["worker_process_id"], parent_pid=123, parent_commit=authority["parent_commit"],
                     start_timestamp="2030-01-01T00:00:02+00:00", protocol_sha256=self.protocol_sha,
                     amendment_sha256=None, recovery_authority=authority, launch_sha256=launch_ref["sha256"])
        claim_ref = self.write(paths["claims"], claim)
        self.write(paths["ready"], {"cell_id": assignment["cell_id"], "assignment_index": index,
                                  "worker_pid": row["worker_process_id"], "launch_sha256": launch_ref["sha256"], "child_start": start})
        paths["predictions"].parent.mkdir(parents=True, exist_ok=True)
        paths["predictions"].write_text("".join(json.dumps({"cell_id": assignment["cell_id"], "recorded_at": "synthetic",
                                                           "decision": decision}) + "\n" for decision in row["decisions"]))
        result_ref = self.write(paths["episodes"], {"classification": "NON_STUDY_DIAGNOSTIC", "assignment_index": index,
                                "fingerprint": {"synthetic": True}, "recovery_authority": authority,
                                "authority": {"execution_commit": authority["parent_commit"]}, "result": row,
                                "created_at": "2030-01-01T00:00:03+00:00", "completed_at": "2030-01-01T00:00:04+00:00"})
        self.write(paths["completed"], {"cell_id": assignment["cell_id"], "assignment_index": index, "seed": seed, "variant": variant,
                                      "worker_pid": row["worker_process_id"], "result_sha256": result_ref["sha256"],
                                      "claim_sha256": claim_ref["sha256"], "prediction_journal_sha256": runner.sha(paths["predictions"]),
                                      "environment_closed_before_result_publication": True, "completed_at": "2030-01-01T00:00:05+00:00"})
        end = {"pid": row["worker_process_id"], "at": "2030-01-01T00:00:06+00:00", "process": {}, "container_memory": {},
               "environment_closed": True, "exactly_one_evaluation_call": True, "peak_rss_bytes": 100,
               "cuda_device": "synthetic_no_device", "gpu_memory_before_bytes": {}, "gpu_memory_after_bytes": {},
               "gpu_peak_allocated_bytes": 0, "gpu_peak_reserved_bytes": 0}
        child_ref = self.write(paths["child_telemetry"], {"cell_id": assignment["cell_id"], "assignment_index": index,
                              "start": start, "end": end, "scientific_integrity_failure": False})
        paths["log"].parent.mkdir(parents=True, exist_ok=True)
        paths["log"].write_text("synthetic; no native execution")
        cell = {"cell_id": assignment["cell_id"], "seed": seed, "variant": variant, "status": "COMPLETE", "result": row}
        event = event_for(cell)
        event.update(assignment_index=index, parent_started_at="2030-01-01T00:00:00+00:00", finished_at="2030-01-01T00:00:07+00:00",
                     log=str(paths["log"].relative_to(self.root)), log_sha256=runner.sha(paths["log"]),
                     child_telemetry=child_ref["path"], child_telemetry_sha256=child_ref["sha256"])
        self.write(paths["worker_exits"], event)
        self.write(paths["parent_validation"], admission.validate_parent_cell(self.protocol, self.settings, seed, variant))

    def admit(self, key=None):
        return admission.admit_complete(self.protocol, self.settings, *(key or self.plan[1]))

    def mutate(self, label, operation, key=None, rebind=False):
        paths = runner.paths_for(self.settings, *(key or self.plan[1]))
        data = json.loads(paths[label].read_text())
        operation(data)
        self.write(paths[label], data)
        if rebind and label == "episodes":
            marker = json.loads(paths["completed"].read_text())
            marker["result_sha256"] = runner.sha(paths["episodes"])
            self.write(paths["completed"], marker)

    def test_real_path_roundtrip_admits_synthetic_bundles_only(self):
        for key in self.plan:
            with self.subTest(key=key):
                cell = self.admit(key)
                self.assertEqual(cell["status"], "COMPLETE")
                self.assertTrue(cell["validation"]["passed"])
                self.assertIn("parent_validation", cell["artifacts"])

    def test_full20_mock_commission_exact_production_admission(self):
        variants = list(runner.original.variants())
        plan = [(997101, variant) for variant in variants[:5]] + [(997102, variant) for variant in variants[1:]]
        self.settings["outputs"]["namespace"] = runner.COMMISSION_NAMESPACE
        self.settings["commission_cells"] = runner._commission_registry(plan, self.protocol)
        rows = {row["variant"]: row for row in self.base_rows if row["seed"] == 12002}
        for index, (seed, variant) in enumerate(plan):
            row = copy.deepcopy(rows[variant])
            row.update(seed=seed, worker_process_id=730000 + index, assignment_index=index,
                       model_call_start_index_in_worker=0 if row["model_seed"] is not None else None,
                       randomization={"offset": (.001, -.002)})
            for decision in row["decisions"]:
                decision["model_call_index_in_worker"] = decision["decision_index"]
                decision["first_call_in_worker_for_model"] = decision["decision_index"] == 0
            row.update(admission.derive_matched_validation(self.protocol, self.settings, row))
            self.write_cell(row)
        report = admission.validate_commissioning(self.protocol, self.settings, plan)
        self.assertTrue(report["passed"])
        self.assertEqual(report["completed_workers"], 20)
        self.assertEqual(report["mock_orphan_gated_cells"], 15)
        with self.assertRaisesRegex(ValueError, "population/order"):
            admission.validate_commissioning(self.protocol, self.settings, list(reversed(plan)))

    def test_each_missing_required_bundle_file_fails_closed(self):
        for label in ("ready", "claims", "episodes", "completed", "worker_exits", "child_telemetry", "parent_validation", "predictions"):
            with self.subTest(label=label):
                path = runner.paths_for(self.settings, *self.plan[1])[label]
                original = path.read_bytes()
                path.unlink()  # Only disposable synthetic fixtures.
                try:
                    with self.assertRaises((ValueError, RuntimeError, FileNotFoundError, KeyError)):
                        self.admit()
                finally:
                    path.write_bytes(original)

    def test_bad_result_hash_fails(self):
        self.mutate("completed", lambda marker: marker.update(result_sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "hash|mismatch"):
            self.admit()

    def test_wrong_checkpoint_fails_even_rehashed(self):
        self.mutate("episodes", lambda data: data["result"].update(checkpoint_sha256="0" * 64), rebind=True)
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            self.admit()

    def test_wrong_seed_fails_even_rehashed(self):
        self.mutate("episodes", lambda data: data["result"].update(seed=997199), rebind=True)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.admit()

    def test_wrong_condition_fails_even_rehashed(self):
        self.mutate("episodes", lambda data: data["result"].update(severity="strong"), rebind=True)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.admit()

    def test_wrong_assignment_index_fails(self):
        self.mutate("ready", lambda data: data.update(assignment_index=17))
        with self.assertRaisesRegex(ValueError, "assignment index"):
            self.admit()

    def test_replacement_identity_fails(self):
        with self.assertRaisesRegex(ValueError, "unique registered"):
            self.admit((997199, "model_42_clean"))

    def test_duplicate_assignment_fails(self):
        self.settings["commission_cells"].append(copy.deepcopy(self.settings["commission_cells"][1]))
        with self.assertRaisesRegex(ValueError, "unique registered"):
            self.admit()

    def test_orphan_completion_is_never_admitted(self):
        with self.assertRaisesRegex(ValueError, "unique registered"):
            self.admit((997102, "ungated"))

    def test_prefix_mismatch_fails(self):
        paths = runner.paths_for(self.settings, *self.plan[1])
        row = runner.read_complete(self.protocol, self.settings, *self.plan[1])
        row["randomization"]["offset"][0] += .3
        derived = admission.derive_matched_validation(self.protocol, self.settings, row)
        self.assertFalse(derived["matched_isolation"]["shared_ungated"]["passed"])
        self.mutate("episodes", lambda data: data["result"].update(derived, randomization=row["randomization"]), rebind=True)
        with self.assertRaisesRegex(ValueError, "integrity/prefix mismatch"):
            self.admit()

    def test_journal_result_disagreement_fails(self):
        paths = runner.paths_for(self.settings, *self.plan[1])
        records = [json.loads(line) for line in paths["predictions"].read_text().splitlines()]
        records[0]["decision"]["confidence"] = .125
        paths["predictions"].write_text("".join(json.dumps(row) + "\n" for row in records))
        marker = json.loads(paths["completed"].read_text())
        marker["prediction_journal_sha256"] = runner.sha(paths["predictions"])
        self.write(paths["completed"], marker)
        with self.assertRaisesRegex(ValueError, "journal|mismatch"):
            self.admit()

    def test_false_shared_control_PASS_at_mock_orphan_fails(self):
        self.mutate("episodes", lambda data: data["result"]["matched_isolation"]["shared_ungated"].update(passed=True),
                    key=self.plan[2], rebind=True)
        with self.assertRaisesRegex(ValueError, "orphan PASS"):
            self.admit(self.plan[2])

    def test_orphan_unavailable_has_null_passed_and_cross_model_init_required(self):
        for key in self.plan[2:]:
            cell = self.admit(key)
            check = cell["validation"]["derived_matched_isolation"]["shared_ungated"]
            self.assertEqual(check["status"], admission.UNAVAILABLE)
            self.assertIsNone(check["passed"])
        row = runner.read_complete(self.protocol, self.settings, *self.plan[-1])
        row["initial_qpos_sha256"] = "0" * 64
        derived = admission.derive_matched_validation(self.protocol, self.settings, row)
        self.assertFalse(derived["v4_comparison_validation"]["cross_gated_initialization"]["passed"])

    def test_same_model_clean_still_required_at_orphan(self):
        path = runner.paths_for(self.settings, *self.plan[2])["completed"]
        path.unlink()
        with self.assertRaisesRegex(ValueError, "required matched reference"):
            row = json.loads(runner.paths_for(self.settings, *self.plan[3])["episodes"].read_text())["result"]
            admission.derive_matched_validation(self.protocol, self.settings, row)

    def test_stale_GPU_process_fails(self):
        def stale(event):
            event["resource_after"] = {"gpu": {"returncode": 0, "process_memory_csv": f"{event['worker_pid']}, 42"}}
            event["resource_health_findings"] = runner.v1.resource_health_findings(event["resource_before"], event["resource_after"], event["worker_pid"])
        self.mutate("worker_exits", stale)
        with self.assertRaisesRegex(ValueError, "resource warning/stale GPU"):
            self.admit()

    def test_unverifiable_cleanup_fails(self):
        self.mutate("worker_exits", lambda event: event.update(process_cleanup_verified=False))
        with self.assertRaisesRegex(ValueError, "cleanup"):
            self.admit()

    def test_parent_validation_false_or_rehashed_drift_fails(self):
        self.mutate("parent_validation", lambda report: report.update(passed=False))
        with self.assertRaisesRegex(ValueError, "saved parent validation differs"):
            self.admit()

    def test_postcompletion_native_without_required_child_telemetry_is_not_admitted(self):
        paths = runner.paths_for(self.settings, *self.plan[1])
        paths["child_telemetry"].unlink()
        self.mutate("worker_exits", lambda event: event.update(returncode=-11, native_termination=True, signal=11,
                                                               child_telemetry=None, child_telemetry_sha256=None))
        with self.assertRaisesRegex(ValueError, "required provenance"):
            self.admit()

    def test_postcompletion_native_with_all_required_evidence_is_retained(self):
        self.mutate("worker_exits", lambda event: event.update(returncode=-11, native_termination=True, signal=11))
        paths = runner.paths_for(self.settings, *self.plan[1])
        self.write(paths["parent_validation"], admission.validate_parent_cell(self.protocol, self.settings, *self.plan[1]))
        cell = self.admit()
        self.assertEqual(cell["status"], "COMPLETE")
        self.assertTrue(cell["worker_exit"]["native_termination"])

    def test_non_native_error_does_not_admit(self):
        self.mutate("worker_exits", lambda event: event.update(returncode=2))
        with self.assertRaisesRegex(ValueError, "non-native worker error"):
            self.admit()

    def test_lifecycle_timestamp_order_fails(self):
        self.mutate("completed", lambda marker: marker.update(completed_at="2029-01-01T00:00:00+00:00"))
        with self.assertRaisesRegex(ValueError, "timestamp ordering"):
            self.admit()

    def test_intrinsic_trace_and_action_hash_mutations_fail(self):
        self.mutate("episodes", lambda data: data["result"]["isolation"]["controller_render_summary"].update(count=999), rebind=True)
        with self.assertRaisesRegex(ValueError, "trace summary"):
            self.admit()


class SourceAndAnalysisBoundaryTests(unittest.TestCase):
    def test_caller_cannot_change_bound_orphan_queue_or_stop_semantics(self):
        trusted = {"_mode": "commission", "_manifest_path": "fixture.json", "original_protocol": {"sha256": "a" * 64},
                   "orphan_reference_binding": {"seed": 997102}, "systemic_stop": {"maximum_native_missing": 1},
                   "commission_cells": [{"cell_id": "synthetic"}], "outputs": {"namespace": "synthetic"},
                   "implementation_sha256": {admission.SOURCE_PATH: "b" * 64}}
        protocol = {"synthetic": True}
        factory = SimpleNamespace(assert_frozen=lambda settings: protocol, _authority=lambda settings: {"bound": True},
                                  read_commission_manifest=lambda path: copy.deepcopy(trusted))
        with mock.patch.object(admission, "runner_module", return_value=factory), mock.patch.object(admission, "_bound"):
            admission._assert_settings(protocol, trusted)
            for key in ("original_protocol", "orphan_reference_binding", "systemic_stop", "commission_cells"):
                changed = copy.deepcopy(trusted)
                changed[key] = {"forged": True}
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "source-bound settings"):
                    admission._assert_settings(protocol, changed)

    def test_unmocked_hooks_enter_restore_real_dependency_names(self):
        v2 = admission.dependencies()
        originals = (v2.runner_module, v2.derive_validation, v2.ROOT)
        with admission._hooks():
            self.assertIs(v2.runner_module, admission.runner_module)
            self.assertIs(v2.derive_validation, admission._derive_validation)
        self.assertEqual((v2.runner_module, v2.derive_validation, v2.ROOT), originals)

    def test_exact_intrinsic_AST_prefix_parity_without_estimator_dispatch(self):
        function, audit = admission._intrinsic_extraction()
        self.assertTrue(audit["selected_statements_unchanged"])
        self.assertEqual(audit["selected_prefix_statements"], 14)
        self.assertEqual(audit["selected_ast_sha256"], "cab649b4fe30ea625e8e7168a5f129b5959858317ee869013e76cb2427d44ef5")
        self.assertFalse(audit["numerical_estimator_called"])
        protocol, rows, _, _, _ = population_fixture()
        with mock.patch.object(admission.dependencies().legacy.frozen, "analyze_rows", side_effect=AssertionError("forbidden")):
            function(protocol, rows[1])

    def test_current_preparation_authority_cannot_load_analysis_outcomes(self):
        with mock.patch.object(admission, "runner_module") as factory, \
             mock.patch.object(admission, "verify_historical_evidence", side_effect=AssertionError("no outcomes before authority")):
            factory.return_value.read_amendment.side_effect = ValueError("execution not authorized")
            with self.assertRaisesRegex(ValueError, "explicit execution-authority"):
                admission.load_analysis_population("draft.yaml")
            with self.assertRaisesRegex(ValueError, "not authorized"):
                admission.load_analysis_population("draft.yaml", execution_authority_path="future.json")

    def test_execution_authority_alone_does_not_authorize_analysis(self):
        with mock.patch.object(admission, "runner_module") as factory, \
             mock.patch.object(admission, "verify_historical_evidence", side_effect=AssertionError("no history decode")):
            factory.return_value.read_amendment.return_value = {"_mode": "study", "_scientific_analysis_authorized": False}
            with self.assertRaisesRegex(ValueError, "analysis lacks explicit authorization"):
                admission.load_analysis_population("draft.yaml", execution_authority_path="future.json")

    def test_old_completed_raw_hash_mutation_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "old_result.json"
            file.write_bytes(b"historical raw fixture")
            ref = {"path": "old_result.json", "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
            with mock.patch.object(admission, "ROOT", root):
                admission._bound(ref)
                file.write_bytes(b"mutated")
                with self.assertRaisesRegex(ValueError, "hash/length"):
                    admission._bound(ref)

    def test_no_native_module_imported(self):
        for module in ("torch", "mujoco", "mise.full_task", "mise.learning.vla_runtime"):
            self.assertNotIn(module, sys.modules)


class FinalPopulationMockTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        assigned = admission.structure.assignments()[209:]
        self.expected = [(row["seed"], row["variant"]) for row in assigned]
        self.settings = {"outputs": {"namespace": "future"}, "systemic_stop": {"maximum_native_missing": 2}}
        self.cells = {key: {"seed": key[0], "variant": key[1], "status": "COMPLETE",
                           "result": {"model_seed": row["model_seed"], "initial_qpos_sha256": "a" * 64, "randomization": {}},
                           "worker_exit": {"native_termination": False}}
                      for key, row in zip(self.expected, assigned)}
        self.terminal = {"assigned_total": 480, "native_event_counter_initial_value": 0, "recovery_authority": {"synthetic": True},
                         "no_rerun_or_replacement": True, "native_termination_count": 0,
                         "counts": {"COMPLETE": 479, "CLAIMED_INCOMPLETE": 1}, "status": "QUEUE_EXHAUSTED", "reason": None}
        self.path = self.root / "future/terminal.json"
        self.path.parent.mkdir()
        self.write_terminal()
        factory = SimpleNamespace(preflight_namespace=lambda *args, **kwargs: self.expected,
                                  _authority=lambda settings: {"synthetic": True},
                                  stop_reason=lambda event, row, count, maximum, settings: "native_limit" if count >= maximum else None)
        for target, name, value in ((admission, "ROOT", self.root), (admission, "runner_module", lambda: factory),
                                    (admission, "admit_complete", lambda protocol, settings, seed, variant: self.cells[seed, variant])):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write_terminal(self):
        self.path.write_text(json.dumps(self.terminal))

    def audit(self):
        return admission._final_population_admission({}, self.settings)

    def test_exact271_terminal_and_cross15_initialization(self):
        cells, ref = self.audit()
        self.assertEqual(len(cells), 271)
        self.assertEqual(ref["path"], "future/terminal.json")

    def test_terminal_counter_mismatch_fails(self):
        self.terminal["native_termination_count"] = 1
        self.write_terminal()
        with self.assertRaisesRegex(ValueError, "counters disagree"):
            self.audit()

    def test_launch_after_second_native_stop_fails(self):
        for key in self.expected[:2]:
            self.cells[key]["worker_exit"]["native_termination"] = True
        with self.assertRaisesRegex(ValueError, "after a prospective stop"):
            self.audit()

    def test_second_native_at_last_valid_completion_preserves_admission(self):
        for key in (self.expected[0], self.expected[-1]):
            self.cells[key]["worker_exit"]["native_termination"] = True
        self.terminal.update(native_termination_count=2, status="PROSPECTIVE_STOP", reason="native_limit")
        self.write_terminal()
        self.assertEqual(len(self.audit()[0]), 271)

    def test_wrong_native_baseline_fails(self):
        self.terminal["native_event_counter_initial_value"] = 1
        self.write_terminal()
        with self.assertRaisesRegex(ValueError, "baseline"):
            self.audit()

    def test_cross_five_clean_initialization_mismatch_fails(self):
        self.cells[12014, "model_123_clean"]["result"]["initial_qpos_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "all15 gated initialization"):
            self.audit()


class PostcommissionStructureMockTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        source_map = {}
        for source in runner.REQUIRED_SOURCES:
            path = self.root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic source")
            source_map[source] = runner.sha(path)
        self.namespace = self.root / runner.COMMISSION_NAMESPACE
        self.namespace.mkdir(parents=True)
        # Invalid JSON proves raw namespace bytes are hashed rather than decoded.
        (self.namespace / "raw.bin").write_bytes(b"\x80\xff raw synthetic evidence")
        parent_ref = self.write(str((self.namespace / "parent_reconciliation.json").relative_to(self.root)),
                                {"passed": True, "completed_workers": 20})
        approval_ref = self.write("approval.json", {"synthetic_preparation_approval": True})
        manifest_ref = self.write("manifest.json", {"implementation_sha256": source_map, "output_namespace": runner.COMMISSION_NAMESPACE,
                                                     "author_approval": approval_ref})
        summary_ref = self.write(str((self.namespace / "summary.json").relative_to(self.root)),
                                 {"passed": True, "clean_worker_exits": 20, "manifest_sha256": manifest_ref["sha256"],
                                  "parent_reconciliation": parent_ref})
        files = [{"path": str(path.relative_to(self.root)), "sha256": runner.sha(path), "bytes": path.stat().st_size}
                 for path in sorted(self.namespace.iterdir())]
        inventory_ref = self.write("commission_inventory.json", {"namespace": runner.COMMISSION_NAMESPACE, "files": files})
        self.settings = {"status": "READY_FOR_AUTHOR_EXECUTION_REVIEW", "execution_authorized": False,
                         "author_approval": approval_ref,
                         "original_protocol": {"path": admission.structure.PINNED["protocol"][0], "sha256": admission.structure.PINNED["protocol"][1]},
                         "queue": {"path": admission.structure.PINNED["queue"][0], "sha256": admission.structure.PINNED["queue"][1]},
                         "implementation_sha256": source_map, "outputs": {"namespace": runner.NAMESPACE},
                         "diagnostic_commissioning": {"manifest": manifest_ref, "summary": summary_ref,
                                                      "parent_reconciliation": parent_ref, "inventory": inventory_ref}}
        self.path = self.root / "v5.yaml"
        self.path.write_text(json.dumps(self.settings))
        fake_history = {"queue": {"cell_ids": [row["cell_id"] for row in admission.structure.assignments()[209:]]}}
        for target, key, value in ((admission, "ROOT", self.root), (runner, "ROOT", self.root),
                                    (admission, "verify_historical_evidence", lambda: fake_history),
                                    (runner, "read_amendment", lambda path, **kwargs: copy.deepcopy(self.settings))):
            patch = mock.patch.object(target, key, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
        return {"path": relative, "sha256": runner.sha(path), "bytes": path.stat().st_size}

    def test_structure_CLI_accepts_exact_bound_commission_inventory_only(self):
        result = admission.load_current_structure(self.path)
        self.assertEqual(result["status_counts"], {"COMPLETE": 208, "CLAIMED_INCOMPLETE": 1, "UNSTARTED": 271})
        self.assertFalse(result["scientific_result_values_decoded"])
        self.assertFalse(result["scientific_analysis_performed"])

    def test_structure_CLI_relative_and_absolute_paths_agree(self):
        self.assertEqual(admission.load_current_structure(self.path), admission.load_current_structure("v5.yaml"))

    def test_structure_CLI_requires_production_readiness_policy_validation(self):
        with mock.patch.object(runner, "read_amendment", side_effect=ValueError("orphan or native-event policy changed")) as reader:
            with self.assertRaisesRegex(ValueError, "native-event policy"):
                admission.load_current_structure(self.path)
            reader.assert_called_once_with(self.path, require_remote=False)

    def test_structure_CLI_rejects_unapproved_extra_commission_file(self):
        (self.namespace / "extra.json").write_text('{"passed":true}')
        with self.assertRaisesRegex(ValueError, "extra/missing/unapproved"):
            admission.load_current_structure(self.path)

    def test_structure_CLI_rejects_changed_commission_raw_hash(self):
        (self.namespace / "raw.bin").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "hash/length"):
            admission.load_current_structure(self.path)

    def test_structure_CLI_rejects_any_future_attempt(self):
        row = admission.structure.assignments()[209]
        path = self.root / runner.NAMESPACE / "claims" / (row["cell_id"] + ".json")
        path.parent.mkdir(parents=True)
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError, "untouched"):
            admission.load_current_structure(self.path)


if __name__ == "__main__":
    unittest.main()
