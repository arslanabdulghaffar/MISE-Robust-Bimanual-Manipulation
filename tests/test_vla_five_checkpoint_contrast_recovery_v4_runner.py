"""Pure V4 runner authority/lifecycle tests; no native or real study execution."""
import ast
from contextlib import ExitStack
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_vla_five_checkpoint_contrast_recovery_v4 as runner


class TemporaryRunner(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(mock.patch.object(runner, "ROOT", self.root))
        self.protocol = {"models": {"checkpoints": {
            seed: {"path": f"models/{seed}.pt", "sha256": runner.structural.CHECKPOINT_SHA256[seed]}
            for seed in runner.original.MODELS}}, "outputs": {"operations": "artifacts/research/original"}}
        variants = list(runner.original.variants())
        self.plan = [(994001, variant) for variant in variants[:5]] + [(994002, variant) for variant in variants[1:]]
        self.cells = runner._commission_registry(self.plan, self.protocol)
        self.settings = {"_mode": "commission", "commission_cells": self.cells,
                         "_manifest_path": "manifest.json", "_manifest_sha256": "1" * 64,
                         "_authority": {"execution_commit": runner.BASE},
                         "outputs": {"namespace": runner.COMMISSION_NAMESPACE, "visualization": runner.COMMISSION_NAMESPACE + "/visualization"},
                         "orphan_reference_binding": {"seed": 994002, "cell_id": "seed_994002_ungated",
                                                      "kind": "NON_STUDY_MOCK_ORPHAN", "claim": {"path": "mock.json", "sha256": "2" * 64}},
                         "systemic_stop": {"new_native_termination_count": 0, "maximum_native_missing": 1}}

    def write(self, relative, payload):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload))
        return path


class AssignmentTests(TemporaryRunner):
    def test_exact_future_queue_271_excludes_all208_and_orphan(self):
        self.assertEqual(len(runner.FUTURE), 271)
        self.assertEqual(runner.FUTURE[0], (12014, "model_42_clean"))
        self.assertEqual(runner.FUTURE[-1], (12030, "model_7777_strong"))
        self.assertNotIn(runner.ORPHAN, runner.FUTURE)
        self.assertEqual(sum(v != "ungated" for _, v in runner.FUTURE), 255)
        self.assertEqual(sum(v == "ungated" for _, v in runner.FUTURE), 16)

    def test_commission20_exercises_full_orphan15_and_normal5(self):
        self.assertEqual(len(self.cells), 20)
        self.assertEqual({row["model_seed"] for row in self.cells}, {None, 42, 123, 2026, 3407, 7777})
        self.assertEqual({row["condition"] for row in self.cells}, {"clean", "moderate", "strong"})
        self.assertEqual(sum(row["seed"] == 994002 for row in self.cells), 15)
        self.assertNotIn((994002, "ungated"), self.plan)

    def test_assignment_index_exact_original_or_commission(self):
        self.assertEqual(runner.assignment_for(self.settings, 994002, "model_42_clean")["assignment_index"], 5)
        study = {"_mode": "study"}
        self.assertEqual(runner.assignment_for(study, 12014, "model_42_clean")["assignment_index"], 209)

    def test_duplicate_assignment_fails(self):
        self.settings["commission_cells"].append(copy.deepcopy(self.cells[0]))
        with self.assertRaisesRegex(ValueError, "unique registered"):
            runner.assignment_for(self.settings, *self.plan[0])

    def test_replacement_cell_fails(self):
        with self.assertRaisesRegex(ValueError, "unique registered"):
            runner.assignment_for(self.settings, 995555, "model_42_clean")

    def test_queue_changed_order_or_replacement_fails(self):
        rows = runner.structural.assignments()[209:]
        queue = {"cells": rows, "cell_ids": [row["cell_id"] for row in rows]}
        runner.validate_queue(queue)
        queue["cells"][0], queue["cells"][1] = queue["cells"][1], queue["cells"][0]
        with self.assertRaises(ValueError):
            runner.validate_queue(queue)

    def test_attempts_must_be_exact_ordered_prefix(self):
        self.assertEqual(runner.preflight_namespace(self.settings, self.plan), [])
        later = runner.paths_for(self.settings, *self.plan[1])["launches"]
        self.write(str(later.relative_to(self.root)), {})
        with self.assertRaisesRegex(ValueError, "ordered queue prefix"):
            runner.preflight_namespace(self.settings, self.plan)

    def test_unknown_orphan_or_wrong_cell_artifacts_fail_preflight(self):
        for filename in ("seed_994002_ungated.json", "seed_12014_ungated.json", "unregistered.json"):
            with self.subTest(filename=filename):
                path = self.write(runner.COMMISSION_NAMESPACE + "/completed/" + filename, {})
                with self.assertRaisesRegex(ValueError, "unknown/unassigned/orphan"):
                    runner.preflight_namespace(self.settings, self.plan)
                path.unlink()

    def test_duplicate_and_reordered_execution_lists_fail(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            runner.preflight_namespace(self.settings, self.plan + [self.plan[0]])
        with self.assertRaisesRegex(ValueError, "reordered"):
            runner.preflight_namespace(self.settings, list(reversed(self.plan)))

    def test_file_replaced_with_directory_fails_preflight(self):
        runner.paths_for(self.settings, *self.plan[0])["claims"].mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "replaced by a directory"):
            runner.preflight_namespace(self.settings, self.plan)

    def test_wrong_namespace_rejected_before_attempt_inspection(self):
        self.settings["outputs"]["namespace"] = runner.NAMESPACE
        with self.assertRaisesRegex(ValueError, "namespace"):
            runner.preflight_namespace(self.settings, self.plan)


class AuthorityTests(TemporaryRunner):
    def test_V5_false_without_sidecar_cannot_execute(self):
        settings = {"status": "READY_FOR_AUTHOR_EXECUTION_REVIEW", "execution_authorized": False,
                    "original_protocol": {"path": runner.structural.PINNED["protocol"][0], "sha256": runner.ORIGINAL_SHA},
                    "systemic_stop": {"new_native_termination_count": 0, "maximum_native_missing": 2},
                    "outputs": {"namespace": runner.NAMESPACE}, "queue": {}, "orphan_reference_binding": {}}
        path = self.write("ready.json", settings)
        with mock.patch.object(runner, "_json_ref", return_value={}), mock.patch.object(runner, "validate_queue"), \
             mock.patch.object(runner, "_validate_orphan_binding"), mock.patch.object(runner, "assert_frozen") as frozen:
            with self.assertRaisesRegex(PermissionError, "separate future"):
                runner.read_amendment(path, require_remote=True)
        frozen.assert_not_called()

    def test_mutating_V5_boolean_is_not_execution_approval(self):
        path = self.write("ready.json", {"status": "READY_FOR_AUTHOR_EXECUTION_REVIEW", "execution_authorized": True})
        with self.assertRaisesRegex(ValueError, "immutable V5"):
            runner.read_amendment(path, require_remote=True)

    def test_protocol_identical_hash_under_substitute_path_rejected(self):
        with self.assertRaisesRegex(ValueError, "protocol path/SHA"):
            runner.require_original_protocol({"path": "copied_protocol.yaml", "sha256": runner.ORIGINAL_SHA})

    def test_direct_launch_must_be_next_prefix_cell(self):
        with self.assertRaisesRegex(ValueError, "next exact"):
            runner.launch_worker(self.protocol, self.settings, *self.plan[1])

    def test_pre_READY_metadata_capability_cannot_collect(self):
        settings = {**self.settings, "_mode": "study", "_execution_authority_sha256": "a" * 64,
                    "_execution_authority_preflight_only": True}
        with self.assertRaisesRegex(ValueError, "no separate future"):
            runner.collect(settings)

    def test_retrospective_commission_read_is_allowed_but_cannot_execute(self):
        manifest = {"classification": "NON_STUDY_DIAGNOSTIC", "base_research_commit": runner.BASE,
                    "original_protocol_sha256": runner.ORIGINAL_SHA,
                    "original_protocol": {"path": runner.structural.PINNED["protocol"][0], "sha256": runner.ORIGINAL_SHA},
                    "author_approval": {}, "reserved_seed_audit": {}, "cells": self.cells,
                    "output_namespace": runner.COMMISSION_NAMESPACE,
                    "orphan_reference_binding": self.settings["orphan_reference_binding"], "implementation_sha256": {}}
        path = self.write("manifest.json", manifest)
        audit = {"status": "PASS", "approved_for_nonstudy_diagnostics": True,
                 "reserved_diagnostic_seeds": [994001, 994002], "confirmed_execution_collisions": [],
                 "confirmed_model_seed_collisions": [], "unresolved_seed_candidates": []}
        with mock.patch.object(runner, "_bound"), mock.patch.object(runner, "_json_ref", return_value=audit), \
             mock.patch.object(runner, "_validate_orphan_binding"), mock.patch.object(runner.original, "read_protocol", return_value=self.protocol), \
             mock.patch.object(runner.subprocess, "run"), mock.patch.object(runner, "assert_frozen", return_value=self.protocol), \
             mock.patch.object(runner.subprocess, "check_output", return_value="a" * 40):
            settings = runner.read_commission_manifest(path)
            self.assertEqual(settings["_authority"]["execution_commit"], runner.BASE)
            with self.assertRaisesRegex(ValueError, "collection execution HEAD"):
                runner.collect(settings)
        self.assertFalse((self.root / runner.COMMISSION_NAMESPACE).exists())

    def test_private_study_worker_without_sidecar_fails_before_frozen_worker(self):
        path = self.write("launch.json", {"mode": "study", "seed": 12014, "variant": "model_42_clean"})
        with mock.patch.dict(runner._FROZEN, {"_worker": mock.Mock()}) as methods:
            with self.assertRaisesRegex(ValueError, "separate execution"):
                runner._worker(path)
            methods["_worker"].assert_not_called()

    def test_private_worker_cannot_rerun_orphan_or_historical(self):
        for seed, variant in ((12014, "ungated"), (12001, "ungated"), (12001, "model_42_clean")):
            with self.subTest(cell=(seed, variant)):
                path = self.write("launch.json", {"mode": "study", "seed": seed, "variant": variant,
                                                   "execution_authority_path": "fake.json"})
                with self.assertRaisesRegex(ValueError, "historical completion/orphan"):
                    runner._worker(path)

    def test_direct_scheduler_rejects_orphan_and_no_authority(self):
        settings = {**self.settings, "_mode": "study"}
        for cell in ((12014, "ungated"), (12014, "model_42_clean")):
            with self.subTest(cell=cell):
                with self.assertRaisesRegex(ValueError, "preserved/orphan/unapproved"):
                    runner.launch_worker(self.protocol, settings, *cell)

    def test_collect_rejects_study_without_authority_before_native(self):
        settings = {**self.settings, "_mode": "study"}
        with mock.patch.object(runner, "assert_frozen") as frozen:
            with self.assertRaisesRegex(ValueError, "no separate future"):
                runner.collect(settings)
        frozen.assert_not_called()

    def test_namespace_cannot_overlap_old_evidence(self):
        for mode, namespace in (("study", runner.NAMESPACE + "_other"), ("commission", runner.NAMESPACE),
                                ("study", "artifacts/research/vla_five_checkpoint_contrast_recovery_v2")):
            with self.assertRaisesRegex(ValueError, "namespace"):
                runner._check_namespace(namespace, mode)

    def test_frozen_source_guard_does_not_decode_historical_results(self):
        parsed = ast.parse(Path(runner.__file__).read_text())
        node = next(n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name == "assert_frozen")
        code = ast.unparse(node)
        self.assertIn("original.read_protocol()", code)
        self.assertNotIn("read_complete", code)
        self.assertNotIn("v1.assert_frozen", code)
        self.assertNotIn("v2.assert_frozen", code)


class PublicationAndHooksTests(TemporaryRunner):
    def test_assignment_index_added_to_launch_claim_ready_marker_exit_telemetry(self):
        seed, variant = self.plan[5]
        cid = runner.cell_id(seed, variant)
        for kind in ("ready", "claims", "completed", "worker_exits", "child_telemetry"):
            with self.subTest(kind=kind):
                path = runner.paths_for(self.settings, seed, variant)[kind]
                runner._dump_with_assignment(self.settings, path, {"cell_id": cid})
                self.assertEqual(json.loads(path.read_text())["assignment_index"], 5)
        launch = runner.paths_for(self.settings, seed, variant)["launches"]
        runner._dump_with_assignment(self.settings, launch, {"mode": "commission", "outputs": {}, "seed": seed, "variant": variant})
        document = json.loads(launch.read_text())
        self.assertEqual(document["assignment_index"], 5)
        self.assertIsNone(document["execution_authority_path"])

    def test_assignment_index_added_to_payload_and_result_without_mutating_input(self):
        seed, variant = self.plan[5]
        value = {"result": {"seed": seed, "variant": variant}}
        path = runner.paths_for(self.settings, seed, variant)["episodes"]
        runner._dump_with_assignment(self.settings, path, value)
        document = json.loads(path.read_text())
        self.assertEqual(document["assignment_index"], 5)
        self.assertEqual(document["result"]["assignment_index"], 5)
        self.assertNotIn("assignment_index", value["result"])
        with self.assertRaises(FileExistsError):
            runner._dump_with_assignment(self.settings, path, value)

    def test_hooks_restore_after_exception(self):
        before = {key: getattr(runner.v1, key) for key in ("ROOT", "__file__", "read_complete", "dump_new", "scientific_integrity_failure")}
        with self.assertRaisesRegex(RuntimeError, "synthetic"):
            with runner.operational_hooks(self.settings):
                self.assertEqual(runner.v1.__file__, runner.__file__)
                raise RuntimeError("synthetic")
        for key, value in before.items():
            self.assertIs(getattr(runner.v1, key), value)

    def test_native_body_remains_unchanged_single_call(self):
        body = ast.parse(Path(runner.v1.__file__).read_text())
        worker = next(node for node in body.body if isinstance(node, ast.FunctionDef) and node.name == "_worker")
        calls = [node for node in ast.walk(worker) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "evaluate_episode"]
        self.assertEqual(len(calls), 1)
        source = ast.unparse(worker)
        self.assertLess(source.index("CLAIM_DURABLE_GO"), source.index("import torch"))
        self.assertIn("environment_closed_before_result_publication", source)

    def test_new_module_top_level_has_no_native_import(self):
        parsed = ast.parse(Path(runner.__file__).read_text())
        names = {alias.name for node in ast.walk(parsed) if isinstance(node, ast.Import) for alias in node.names}
        self.assertFalse(any(name.startswith(("torch", "mujoco", "mise")) for name in names))


class IntegrityAndStops(TemporaryRunner):
    def row(self, seed=994002):
        return {"seed": seed, "model_seed": 42, "runner_exception": None, "direct_object_write": False,
                "isolation": {"all_gate_raw_inputs_unchanged": True, "all_gate_inputs_disjoint": True},
                "matched_isolation": {"shared_ungated": {"status": "UNAVAILABLE_BOUND_SECONDARY_ORPHAN", "passed": None,
                                                          "reference_cell_id": "seed_994002_ungated"}},
                "v4_comparison_validation": {"cross_gated_initialization": {"status": "ANCHOR_SELF", "passed": True}}}

    def event(self):
        return {"parent_error": None, "resource_health_findings": [], "completion_validation_error": None,
                "claim_exists": True, "process_cleanup_verified": True, "returncode": -11, "native_termination": True}

    def test_bound_secondary_unavailable_is_not_scientific_failure(self):
        self.assertFalse(runner.scientific_integrity_failure(self.row(), self.settings))

    def test_false_shared_control_PASS_and_missing_cross_proof_fail(self):
        row = self.row()
        row["matched_isolation"]["shared_ungated"] = {"passed": True}
        self.assertTrue(runner.scientific_integrity_failure(row, self.settings))
        row = self.row()
        del row["v4_comparison_validation"]["cross_gated_initialization"]
        self.assertTrue(runner.scientific_integrity_failure(row, self.settings))

    def test_unavailable_at_wrong_seed_or_label_fails(self):
        wrong = self.row(994001)
        self.assertTrue(runner.scientific_integrity_failure(wrong, self.settings))
        wrong = self.row()
        wrong["matched_isolation"]["same_model_clean"] = wrong["matched_isolation"].pop("shared_ungated")
        self.assertTrue(runner.scientific_integrity_failure(wrong, self.settings))

    def test_cross_model_initialization_mismatch_fails(self):
        row = self.row()
        row["v4_comparison_validation"]["cross_gated_initialization"]["passed"] = False
        self.assertTrue(runner.scientific_integrity_failure(row, self.settings))

    def test_genuine_prefix_failure_and_direct_write_fail(self):
        for key in ("prefix", "direct_write"):
            row = self.row()
            if key == "prefix":
                row["matched_isolation"]["same_model_clean"] = {"passed": False}
            else:
                row["direct_object_write"] = True
            self.assertTrue(runner.scientific_integrity_failure(row, self.settings))

    def test_first_native_may_continue_second_stops_at_unchanged_threshold(self):
        event = self.event()
        self.assertIsNone(runner.stop_reason(event, None, 1, 2, self.settings))
        self.assertEqual(runner.stop_reason(event, None, 2, 2, self.settings), "prospective_native_termination_limit_reached")

    def test_postcompletion_native_counts_and_stops(self):
        self.assertEqual(runner.stop_reason(self.event(), self.row(), 2, 2, self.settings),
                         "prospective_native_termination_limit_reached")

    def test_stale_GPU_process_immediate_stop(self):
        event = self.event()
        event["resource_health_findings"] = [{"finding": "reaped_worker_still_listed_in_gpu_process_snapshot"}]
        self.assertEqual(runner.stop_reason(event, None, 1, 2, self.settings), "positive_systemic_resource_health_warning")

    def test_parent_error_hash_error_cleanup_and_nonnative_stop(self):
        cases = [("parent_error", {"stage": "write_claim"}, "parent_orchestration_error"),
                 ("completion_validation_error", "bad hash", "completion_or_hash_integrity_failure"),
                 ("process_cleanup_verified", False, "worker_lifecycle_not_verified")]
        for key, value, reason in cases:
            event = self.event()
            event[key] = value
            self.assertEqual(runner.stop_reason(event, None, 1, 2, self.settings), reason)
        event = self.event()
        event.update(returncode=2, native_termination=False)
        self.assertEqual(runner.stop_reason(event, None, 0, 2, self.settings), "non_native_worker_error")


if __name__ == "__main__":
    unittest.main()
