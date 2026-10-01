"""Pure V2 runner tests; no model, simulator, worker or study execution.

Reconstructed before the prospective source freeze after an uncommitted test
filename collision. This is new test source, not a byte-identical restoration.
The independent reconciliation suite has its own distinct filename.
"""

import ast
from contextlib import ExitStack
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_vla_five_checkpoint_contrast_recovery_v2 as runner
import reconcile_vla_five_checkpoint_contrast_recovery_v2 as reconciliation
import vla_contrast_recovery_canonical as canonical


def frozen_comparator():
    """Compile only the unchanged pure comparator, never its native imports."""
    source = Path(__file__).resolve().parents[1] / "scripts/run_vla_closed_loop_contrast.py"
    functions = [node for node in ast.parse(source.read_text()).body
                 if isinstance(node, ast.FunctionDef) and node.name == "isolation_pair"]
    assert len(functions) == 1
    namespace = {}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), "exec"), namespace)
    return SimpleNamespace(isolation_pair=namespace["isolation_pair"])


def row_fixture(seed=992001, variant="model_42_strong"):
    setting = runner.original.variants()[variant]
    decision = {"expected_phase": 1, "control_step_index": 3, "simulation_seconds": 0.25,
                "controller_prefix": {"calls": 1, "sha256": "render"},
                "execution_prefix": {"control_steps": 3, "action_sha256": "action", "physics_qpos_sha256": "physics"},
                "image_transform": {"raw_rgb_sha256": "pixels"}}
    return {"seed": seed, "variant": variant, "model_seed": setting["model_seed"], "severity": setting["severity"],
            "initial_qpos_sha256": "initial", "randomization": {"object_offsets_m": {"spoon": (0.001, -0.002)}, "mass_scale": 1.0},
            "isolation": {"controller_render_trace": [{"index": 0, "sha256": "pixels"}, {"index": 1, "sha256": "next"}]},
            "decisions": [] if setting["model_seed"] is None else [decision], "gate_rejection": None,
            "action_sha256": "action", "physics_qpos_sha256": "physics", "control_steps": 3,
            "completed_steps": [1], "recovery_attempts": 0, "simulation_seconds": 0.25,
            "success": True, "independent_full_task_success": True,
            "controller_debug": {1: {"untouched": True}}, "evaluation": {"success": True}}


def queue_fixture():
    assigned = []
    for index, (seed, variant) in enumerate(runner.SCHEDULE):
        setting = runner.original.variants()[variant]
        assigned.append({"assignment_index": index, "cell_id": runner.cell_id(seed, variant), "seed": seed,
                         "variant": variant, "model_seed": setting["model_seed"], "condition": setting["severity"]})
    return {"assigned_total": 480, "completed_count": 2, "remaining_count": 478, "assigned_cells": assigned,
            "remaining_cells": copy.deepcopy(assigned[2:]), "cells": copy.deepcopy(assigned[2:]),
            "completed_cells": [{**assigned[index], "result": copy.deepcopy(runner.PRESERVED[key])}
                                for index, key in enumerate(runner.PRESERVED)]}


class TemporaryRoot(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(mock.patch.object(runner, "ROOT", self.root))
        self.protocol_path = self.root / "eval/research/test-protocol.json"
        self.protocol_path.parent.mkdir(parents=True)
        self.protocol_path.write_text('{"synthetic":true}\n')
        self.stack.enter_context(mock.patch.object(runner.original, "PROTOCOL", self.protocol_path))
        self.protocol_ref = {"path": str(self.protocol_path.relative_to(self.root)), "sha256": runner.sha(self.protocol_path)}
        self.protocol = {"outputs": {"operations": "artifacts/research/synthetic-original-operations"}}
        self.settings = {"_mode": "commission", "_manifest_path": "eval/research/synthetic-manifest.json", "_manifest_sha256": "m" * 64,
                         "original_protocol": self.protocol_ref, "_authority": {"execution_commit": "a" * 40},
                         "outputs": {"namespace": "artifacts/research/synthetic-v2", "visualization": "artifacts/research/synthetic-v2/visualization"},
                         "systemic_stop": {"maximum_native_missing": 1},
                         "commission_cells": [{"seed": 992001, "variant": "ungated"}, {"seed": 992001, "variant": "model_42_clean"}]}

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
        return {"path": str(path.relative_to(self.root)), "sha256": runner.sha(path), "bytes": path.stat().st_size}


class ComparisonTests(TemporaryRoot):
    def setUp(self):
        super().setUp()
        self.frozen = frozen_comparator()

    def references(self, row):
        control = json.loads(json.dumps(row_fixture(row["seed"], "ungated")))
        clean = json.loads(json.dumps(row_fixture(row["seed"], "model_42_clean")))
        references = {"ungated": control, "model_42_clean": clean}
        self.stack.enter_context(mock.patch.object(runner, "read_complete", side_effect=lambda protocol, settings, seed, variant: references[variant]))
        self.stack.enter_context(mock.patch.object(runner, "result_reference", side_effect=lambda settings, seed, variant: {"path": f"synthetic/{variant}.json", "sha256": "a" * 64}))
        return references

    def test_historical_tuple_list_failure_passes_exact_canonical_copy(self):
        live = row_fixture()
        loaded = json.loads(json.dumps(live))
        old = self.frozen.isolation_pair(loaded, live)
        self.assertFalse(old["passed"])
        self.assertEqual(old["initial_environment_mismatches"], ["randomization"])
        left, right = runner.comparison_operands(loaded, live)
        audit = canonical.compare_metadata(left, right)
        self.assertTrue(audit["passed"])
        self.assertIn("builtins.list", json.dumps(audit["raw_left"]))
        self.assertIn("builtins.tuple", json.dumps(audit["raw_right"]))
        self.assertTrue(self.frozen.isolation_pair(runner.isolation_view(loaded), runner.isolation_view(live))["passed"])
        self.assertIsInstance(live["randomization"]["object_offsets_m"]["spoon"], tuple)

    def test_commissioning_does_not_skip_reference_reload_or_scientific_fields(self):
        row = row_fixture()
        before = copy.deepcopy(row)
        self.references(row)
        matched, missing = runner._matched_isolation(self.frozen, self.protocol, self.settings, row)
        self.assertEqual(set(matched), {"shared_ungated", "same_model_clean", "shared_ungated_complete_execution"})
        self.assertTrue(all(value["passed"] for value in matched.values()))
        self.assertEqual(missing, [])
        self.assertEqual({key: value for key, value in row.items() if key != "v2_comparison_validation"}, before)
        identity = row["v2_comparison_validation"]["protocol_identity"]
        self.assertTrue(identity["left"]["bytes_assertion_supplied"])
        self.assertFalse(identity["right"]["bytes_assertion_supplied"])

    def test_genuine_value_order_length_pixel_and_boundary_changes_still_fail(self):
        original = row_fixture()
        mutations = [
            lambda row: row["randomization"]["object_offsets_m"].update(spoon=(0.0010000000001, -0.002)),
            lambda row: row["randomization"]["object_offsets_m"].update(spoon=(-0.002, 0.001)),
            lambda row: row["randomization"]["object_offsets_m"].update(spoon=(0.001, -0.002, 0.0)),
            lambda row: row["decisions"][0]["image_transform"].update(raw_rgb_sha256="changed"),
            lambda row: row["decisions"][0].update(control_step_index=4),
            lambda row: row["isolation"]["controller_render_trace"][0].update(sha256="changed"),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                candidate = copy.deepcopy(original)
                mutate(candidate)
                left, right = runner.comparison_operands(original, candidate)
                self.assertFalse(canonical.compare_metadata(left, right)["passed"])
                self.assertFalse(self.frozen.isolation_pair(runner.isolation_view(original), runner.isolation_view(candidate))["passed"])

    def test_genuine_full_execution_mismatch_is_not_normalized(self):
        row = row_fixture()
        self.references(row)
        row["physics_qpos_sha256"] = "changed"
        matched, _ = runner._matched_isolation(self.frozen, self.protocol, self.settings, row)
        self.assertFalse(matched["shared_ungated_complete_execution"]["passed"])
        self.assertEqual(matched["shared_ungated_complete_execution"]["mismatched_fields"], ["physics_qpos_sha256"])
        self.assertFalse(row["v2_comparison_validation"]["complete_execution"]["passed"])

    def test_comparator_disagreement_saves_both_operands_before_raising(self):
        row = row_fixture()
        self.references(row)
        row["randomization"]["mass_scale"] = 1  # Frozen Python equality allows1==1.0; canonical types remain exact.
        with self.assertRaisesRegex(ValueError, "disagrees"):
            runner._matched_isolation(self.frozen, self.protocol, self.settings, row)
        saved = json.loads(runner.paths_for(self.settings, row["seed"], row["variant"])["comparison_failure"].read_text())
        self.assertEqual(saved["kind"], "canonical_and_frozen_comparator_disagreement")
        self.assertFalse(saved["comparison"]["passed"])
        self.assertTrue(saved["frozen_isolation"]["passed"])
        self.assertTrue(all(key in saved["comparison"] for key in ("raw_left", "raw_right", "canonical_left", "canonical_right")))

    def test_invalid_postevaluation_protocol_assertion_is_retained(self):
        row = row_fixture()
        self.settings["original_protocol"] = {**self.protocol_ref, "bytes": self.protocol_path.stat().st_size + 1}
        with self.assertRaisesRegex(ValueError, "byte-length"):
            runner._matched_isolation(self.frozen, self.protocol, self.settings, row)
        saved = json.loads(runner.paths_for(self.settings, row["seed"], row["variant"])["comparison_failure"].read_text())
        self.assertEqual(saved["kind"], "post_evaluation_protocol_identity_failure")
        self.assertEqual(saved["raw_right"]["bytes"], self.protocol_path.stat().st_size + 1)
        self.assertEqual(saved["returned_evaluation_result"]["success"], row["success"])

    def test_protocol_identity_normalizes_only_verified_reference_schema(self):
        sized = {**self.protocol_ref, "bytes": self.protocol_path.stat().st_size}
        self.assertNotEqual(sized, self.protocol_ref)
        self.assertTrue(canonical.compare_protocol_references(sized, self.protocol_ref, root=self.root)["passed"])
        for bad in ({**sized, "bytes": sized["bytes"] + 1}, {**sized, "sha256": "0" * 64}, {**sized, "path": "../outside"}):
            with self.subTest(reference=bad), self.assertRaises(ValueError):
                canonical.compare_protocol_references(bad, self.protocol_ref, root=self.root)

    def test_missing_reference_is_explicitly_unavailable_not_fabricated(self):
        row = row_fixture()
        with mock.patch.object(runner, "read_complete", return_value=None), \
             mock.patch.object(runner, "classify_cell", return_value="TECHNICAL_MISSING_NATIVE_RUNTIME"):
            matched, unavailable = runner._matched_isolation(self.frozen, self.protocol, self.settings, row)
        self.assertEqual(matched, {})
        self.assertEqual([entry["reference"] for entry in unavailable], ["shared_ungated", "same_model_clean"])
        self.assertTrue(all(entry["status"] == "TECHNICAL_MISSING_NATIVE_RUNTIME" for entry in unavailable))
        with mock.patch.object(runner, "read_complete", return_value=None), \
             mock.patch.object(runner, "classify_cell", return_value="UNSTARTED"), self.assertRaises(ValueError):
            runner._matched_isolation(self.frozen, self.protocol, self.settings, row)


class QueueAndHooksTests(unittest.TestCase):
    def test_exact478_suffix_preserves_both_completed_identities(self):
        queue = queue_fixture()
        self.assertEqual(len(runner.validate_queue(queue)), 478)
        changes = [lambda q: q["cells"].reverse(),
                   lambda q: q["cells"].__setitem__(0, copy.deepcopy(q["assigned_cells"][0])),
                   lambda q: q["completed_cells"][1]["result"].update(sha256="0" * 64)]
        for change in changes:
            bad = copy.deepcopy(queue)
            change(bad)
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.validate_queue(bad)

    def test_hooks_restore_globals_on_nested_and_exceptional_exit(self):
        names = ("__file__", "ROOT", "read_amendment", "read_commission_manifest", "assert_frozen", "read_complete", "paths_for", "_matched_isolation", "_authority")
        before = {name: getattr(runner.v1, name) for name in names}
        worker = runner.v1._worker
        with self.assertRaisesRegex(RuntimeError, "synthetic"):
            with runner.operational_hooks():
                self.assertEqual(runner.v1.__file__, runner.__file__)
                self.assertIs(runner.v1._worker, worker)
                with runner.operational_hooks():
                    self.assertIs(runner.v1._matched_isolation, runner._matched_isolation)
                self.assertIs(runner.v1.read_amendment, runner.read_amendment)
                raise RuntimeError("synthetic")
        self.assertEqual({name: getattr(runner.v1, name) for name in names}, before)
        self.assertIs(runner._V1["_worker"], worker)

    def test_parent_and_direct_child_refuse_preserved_cells_before_native_body(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(runner._V1, {"_worker": mock.Mock(side_effect=AssertionError("native forbidden")), "launch_worker": mock.Mock(side_effect=AssertionError("native forbidden"))}):
            for seed, variant in runner.PRESERVED:
                with self.assertRaises(ValueError):
                    runner.launch_worker({}, {"_mode": "study"}, seed, variant)
                path = Path(directory) / f"{variant}.json"
                path.write_text(json.dumps({"mode": "study", "seed": seed, "variant": variant}))
                with self.assertRaises(ValueError):
                    runner._worker(path)

    def test_parent_dispatch_routes_subprocess_script_to_v2_and_restores_it(self):
        prior = runner.v1.__file__
        def operational_launch(protocol, settings, seed, variant):
            self.assertEqual(runner.v1.__file__, runner.__file__)
            self.assertIs(runner.v1.read_amendment, runner.read_amendment)
            self.assertIs(runner.v1._worker, runner._V1["_worker"])
            return "synthetic dispatch; no process"
        with mock.patch.dict(runner._V1, {"launch_worker": operational_launch}):
            self.assertEqual(runner.launch_worker({}, {"_mode": "study"}, *runner.SCHEDULE[2]), "synthetic dispatch; no process")
        self.assertEqual(runner.v1.__file__, prior)


class CollectionTests(TemporaryRoot):
    def setUp(self):
        super().setUp()
        (self.root / self.protocol["outputs"]["operations"]).mkdir(parents=True)
        (self.root / "artifacts/research/vla_five_checkpoint_contrast_recovery_v1").mkdir(parents=True)
        self.stack.enter_context(mock.patch.object(runner, "assert_frozen", return_value=self.protocol))
        self.stack.enter_context(mock.patch.object(runner.subprocess, "check_output", return_value="a" * 40))
        self.stack.enter_context(mock.patch.object(runner, "stop_reason", return_value=None))
        self.read_complete = self.stack.enter_context(mock.patch.object(runner, "read_complete", return_value=row_fixture(992001, "ungated")))
        self.completed = set()
        self.stack.enter_context(mock.patch.object(runner, "classify_cell", side_effect=lambda protocol, settings, seed, variant: "COMPLETE" if (seed, variant) in self.completed else "UNSTARTED"))
        self.validate = self.stack.enter_context(mock.patch.object(reconciliation, "validate_parent_cell", side_effect=lambda protocol, settings, seed, variant: {"cell_id": runner.cell_id(seed, variant), "passed": True}))
        self.final_validation = self.stack.enter_context(mock.patch.object(reconciliation, "validate_commissioning", return_value={"passed": True}))
        self.launch = self.stack.enter_context(mock.patch.object(runner, "launch_worker", side_effect=self.fake_launch))
        self.stack.enter_context(mock.patch("builtins.print"))

    def fake_launch(self, protocol, settings, seed, variant):
        # A mock event only: no process/model/simulator is ever created.
        keys = [(cell["seed"], cell["variant"]) for cell in settings["commission_cells"]]
        index = keys.index((seed, variant))
        for earlier in keys[:index]:
            self.assertTrue(runner.paths_for(settings, *earlier)["parent_validation"].is_file())
        self.completed.add((seed, variant))
        event = {"native_termination": False, "returncode": 0, "valid_completion": True, "process_cleanup_verified": True}
        self.write(runner.paths_for(settings, seed, variant)["worker_exits"], event)
        return event, row_fixture(seed, variant)

    def interrupted_attempt(self, parent=None, *, write_exit=True):
        seed, variant = 992001, "ungated"
        paths = runner.paths_for(self.settings, seed, variant)
        self.write(paths["launches"], {"synthetic": True})
        if write_exit:
            self.write(paths["worker_exits"], {"native_termination": False, "returncode": 0, "valid_completion": True, "process_cleanup_verified": True})
            self.completed.add((seed, variant))
        if parent is not None:
            self.write(paths["parent_validation"], parent)
        return paths

    def test_twenty_mock_cells_validate_each_parent_before_next_and_final_population(self):
        self.settings["commission_cells"] = [{"seed": seed, "variant": variant} for seed, variant in reconciliation.commission_keys()]
        result = runner.collect(self.settings)
        self.assertEqual(result["status"], "QUEUE_EXHAUSTED")
        self.assertEqual(self.launch.call_count, 20)
        self.assertEqual(self.validate.call_count, 20)
        self.final_validation.assert_called_once()
        summary = json.loads((self.root / self.settings["outputs"]["namespace"] / "summary.json").read_text())
        self.assertTrue(summary["passed"])
        self.assertEqual(summary["clean_worker_exits"], 20)

    def test_interrupted_failed_parent_validation_forces_stop_without_next_claim(self):
        saved = {"cell_id": "seed_992001_ungated", "passed": False, "traceback": "synthetic parent failure", "raw_evidence_retained": True, "no_rerun": True}
        paths = self.interrupted_attempt(saved)
        before = paths["parent_validation"].read_bytes()
        result = runner.collect(self.settings, resume=True)
        self.assertEqual(result["status"], "PROSPECTIVE_STOP")
        self.assertEqual(result["reason"], "v2_parent_reconciliation_mismatch")
        self.launch.assert_not_called()
        self.assertEqual(paths["parent_validation"].read_bytes(), before)
        self.assertFalse(runner.paths_for(self.settings, 992001, "model_42_clean")["claims"].exists())

    def test_interrupted_exit_without_parent_validation_is_fail_closed_and_unchanged(self):
        paths = self.interrupted_attempt()
        before = {name: path.read_bytes() for name, path in paths.items() if path.is_file()}
        with self.assertRaisesRegex(RuntimeError, "lacks its durable parent validation"):
            runner.collect(self.settings, resume=True)
        self.launch.assert_not_called()
        self.validate.assert_not_called()
        self.assertEqual({name: path.read_bytes() for name, path in paths.items() if path.is_file()}, before)
        self.assertFalse((self.root / self.settings["outputs"]["namespace"] / "terminal.json").exists())

    def test_interrupted_launch_without_parent_validation_cannot_be_restarted(self):
        self.interrupted_attempt(write_exit=False)
        with self.assertRaisesRegex(RuntimeError, "lacks its durable parent validation"):
            runner.collect(self.settings, resume=True)
        self.launch.assert_not_called()

    def test_resume_revalidates_saved_pass_and_refuses_changed_or_wrong_identity(self):
        paths = self.interrupted_attempt({"cell_id": "seed_992001_ungated", "passed": True})
        self.validate.side_effect = None
        self.validate.return_value = {"cell_id": "seed_992001_ungated", "passed": False}
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            runner.collect(self.settings, resume=True)
        self.launch.assert_not_called()
        self.write(paths["parent_validation"], {"cell_id": "wrong", "passed": True})
        with self.assertRaisesRegex(ValueError, "identity/status"):
            runner.collect(self.settings, resume=True)
        self.launch.assert_not_called()

    def test_resume_validates_and_skips_completed_cell_without_reexecuting_it(self):
        self.interrupted_attempt({"cell_id": "seed_992001_ungated", "passed": True})
        result = runner.collect(self.settings, resume=True)
        self.assertEqual(result["status"], "QUEUE_EXHAUSTED")
        self.launch.assert_called_once_with(self.protocol, self.settings, 992001, "model_42_clean")
        self.assertEqual(self.validate.call_count, 2)


class AmendmentBindingTests(TemporaryRoot):
    def fixture(self, *, manifest_changes=None, summary_changes=None, parent_changes=None, parent_reference_changes=None):
        implementation = {"scripts/synthetic-v2.py": "a" * 64}
        manifest = {"implementation_sha256": implementation, "output_namespace": "artifacts/research/synthetic-commission"}
        if manifest_changes:
            manifest.update(manifest_changes)
        manifest_ref = self.write(self.root / "eval/research/synthetic-manifest.json", manifest)
        authority = {"mode": "commission", "diagnostic_manifest_sha256": manifest_ref["sha256"], "parent_commit": "b" * 40}
        parent = {"passed": True, "manifest_sha256": manifest_ref["sha256"], "output_namespace": manifest["output_namespace"], "recovery_authority": authority}
        if parent_changes:
            parent.update(parent_changes)
        parent_ref = self.write(self.root / "artifacts/research/synthetic-commission/parent_reconciliation.json", parent)
        summary = {"passed": True, "clean_worker_exits": 20, "native_terminations": 0, "full_path_parent_reconciliation_passed": True,
                   "manifest_sha256": manifest_ref["sha256"], "output_namespace": manifest["output_namespace"], "terminal": {"recovery_authority": authority},
                   "parent_reconciliation": {**parent_ref, **(parent_reference_changes or {})}}
        if summary_changes:
            summary.update(summary_changes)
        summary_ref = self.write(self.root / "artifacts/research/synthetic-commission/summary.json", summary)
        prior_ref = self.write(self.root / runner.PRIOR_AMENDMENT, {"synthetic": True})
        queue = queue_fixture()
        queue["original_protocol"] = {**self.protocol_ref, "bytes": self.protocol_path.stat().st_size}
        queue_ref = self.write(self.root / "artifacts/research/synthetic-queue.json", queue)
        settings = {"status": "FROZEN_READY_FOR_EXECUTION", "original_protocol": self.protocol_ref,
                    "execution_freeze_commit": runner.FREEZE, "interruption_commit": runner.INTERRUPTION,
                    "v1_recovery_commit": runner.V1_COMMIT, "prospective_stop_commit": runner.BASE,
                    "systemic_stop": {"maximum_native_missing": 2}, "implementation_sha256": implementation,
                    "outputs": self.settings["outputs"], "queue": queue_ref, "prior_amendment": prior_ref,
                    "diagnostic_commissioning": {f"{label}_{key}": ref[key] for label, ref in (("manifest", manifest_ref), ("summary", summary_ref), ("parent_reconciliation", parent_ref)) for key in ("path", "sha256")}}
        path = self.root / "eval/research/amendment.json"
        self.write(path, settings)
        return path

    def read(self, path):
        with mock.patch.object(runner, "ORIGINAL_SHA", self.protocol_ref["sha256"]), \
             mock.patch.object(runner, "_check_namespace"):
            return runner.read_amendment(path, check_files=False)

    def test_actual_source_manifest_parent_namespace_and_authority_bindings_accept(self):
        self.assertEqual(self.read(self.fixture())["_mode"], "study")

    def test_stale_code_manifest_namespace_authority_or_parent_reference_is_rejected(self):
        cases = [
            {"manifest_changes": {"implementation_sha256": {"different.py": "b" * 64}}},
            {"summary_changes": {"manifest_sha256": "0" * 64}},
            {"summary_changes": {"output_namespace": "artifacts/research/wrong"}},
            {"parent_changes": {"manifest_sha256": "0" * 64}},
            {"parent_changes": {"recovery_authority": {"mode": "study", "diagnostic_manifest_sha256": "0" * 64}}},
            {"parent_reference_changes": {"bytes": 1}},
            {"parent_reference_changes": {"sha256": "0" * 64}},
            {"summary_changes": {"clean_worker_exits": 19}},
            {"summary_changes": {"native_terminations": 1}},
        ]
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.read(self.fixture(**changes))


class CommissionManifestTests(TemporaryRoot):
    def test_exact20_schedule_seed_clearance_and_two_field_protocol_boundary(self):
        audit = {"status": "PASS", "approved_for_nonstudy_diagnostics": True, "reserved_diagnostic_seeds": [992001, 992002],
                 "confirmed_execution_collisions": [], "confirmed_model_seed_collisions": [], "unresolved_seed_candidates": []}
        path = self.root / "eval/research/nonstudy-manifest.json"
        audit_path = self.root / "artifacts/research/nonstudy-audit.json"
        manifest = {"classification": "NON_STUDY_DIAGNOSTIC", "original_protocol_sha256": self.protocol_ref["sha256"],
                    "original_protocol": self.protocol_ref, "output_namespace": self.settings["outputs"]["namespace"],
                    "implementation_sha256": {}, "reserved_seed_audit": self.write(audit_path, audit),
                    "cells": [{"seed": seed, "variant": variant} for seed, variant in reconciliation.commission_keys()]}
        with mock.patch.object(runner, "ORIGINAL_SHA", self.protocol_ref["sha256"]), \
             mock.patch.object(runner, "_check_namespace"), mock.patch.object(runner, "assert_frozen") as guard, \
             mock.patch.object(runner.subprocess, "check_output", return_value="b" * 40):
            self.write(path, manifest)
            self.assertEqual(len(runner.read_commission_manifest(path)["commission_cells"]), 20)
            guard.assert_called_once()
            invalid = copy.deepcopy(manifest)
            invalid["original_protocol"]["bytes"] = self.protocol_path.stat().st_size
            self.write(path, invalid)
            with self.assertRaisesRegex(ValueError, "bytes assertion"):
                runner.read_commission_manifest(path)
            invalid = copy.deepcopy(manifest)
            invalid["cells"].reverse()
            self.write(path, invalid)
            with self.assertRaisesRegex(ValueError, "full16"):
                runner.read_commission_manifest(path)
            audit["approved_for_nonstudy_diagnostics"] = False
            manifest["reserved_seed_audit"] = self.write(audit_path, audit)
            self.write(path, manifest)
            with self.assertRaisesRegex(ValueError, "clearance"):
                runner.read_commission_manifest(path)


if __name__ == "__main__":
    unittest.main()
