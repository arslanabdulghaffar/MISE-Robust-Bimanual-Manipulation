"""Synthetic execution contracts; no simulator, Torch, tensor or model execution.

The simulation adapter and model runtimes are deliberately replaced before
import. PNG fixtures are plain constant-color arrays, never research images.
These tests check guards/accounting, not physical validity or model behavior.
"""
from contextlib import ExitStack
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest import mock

import numpy as np  # Load once outside the temporary sys.modules isolation.
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def json_bytes(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False)


def load_isolated(name):
    harness = ModuleType("useful_veto_harness")
    harness.ROOT, harness.digest, harness.json_bytes = ROOT, digest, json_bytes
    harness.write_new = write_new
    for attribute in ("intervene", "prerequisite_state", "save_native_rgb", "serialize", "state_record"):
        setattr(harness, attribute, mock.Mock(side_effect=AssertionError("No simulation in contract tests")))
    adapter = ModuleType("useful_veto_study_harness")
    for attribute in ("StudySession", "authorize_study", "restore_study"):
        setattr(adapter, attribute, mock.Mock(side_effect=AssertionError("No study construction in tests")))
    with mock.patch.dict(sys.modules, {"useful_veto_harness": harness,
            "useful_veto_study_harness": adapter, "mujoco": None, "torch": None, "torchvision": None}):
        spec = importlib.util.spec_from_file_location("isolated_" + name, ROOT / "scripts" / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


collector = load_isolated("collect_useful_veto_study")
inference = load_isolated("infer_useful_veto_study")


def native_context(boundary):
    return {"active_step": boundary,
            "completed_steps": [1, 7, *range(2, boundary)]}


def generation(boundary, assignment):
    original = [0.01 * index for index in range(12)]
    action = list(original)
    if boundary == 5 and assignment == "physical_disturbance":
        action[11] = .22
    return {"external_force_reset": True, "controller_motion_action_unchanged": True,
        "force_ticks": 30 if boundary == 3 else 6, "settle_ticks": 15 if boundary == 3 else 9,
        "original_action": original, "action": action,
        "force_N": -1.0 if boundary == 3 and assignment == "physical_disturbance" else 0.0}


class ExecutionContracts(unittest.TestCase):
    def test_cleanup_errors_stop_and_preserve_both_original_and_cleanup_context(self):
        collector.close_session(None, "not constructed")
        for original in (None, RuntimeError("original branch failure"), ValueError("handled generation failure")):
            with self.subTest(original=original):
                cleanup_error = ValueError("renderer release failed")
                session = SimpleNamespace(close=mock.Mock(side_effect=cleanup_error))
                with self.assertRaisesRegex(RuntimeError, "cleanup failed") as caught:
                    collector.close_session(session, "clone", original)
                session.close.assert_called_once()
                self.assertIs(caught.exception.__cause__, original if original is not None else cleanup_error)
                self.assertIs(caught.exception.__context__, cleanup_error)
                self.assertIn("renderer release failed", str(caught.exception))
                if original is not None: self.assertIn(str(original), str(caught.exception))

    def test_collector_closes_clone_and_source_and_stops_on_any_cleanup_failure(self):
        cases = ("generation", "continuation", "clone_cleanup", "source_cleanup",
                 "both_cleanup", "handled_generation_then_cleanup")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
                root = Path(temporary)
                namespace = root / "study"
                protocol = root / "protocol.yaml"; protocol.write_text("synthetic_fixture_only: true\n")
                simulated_module = ModuleType("mujoco"); simulated_module.__version__ = "mock-only"
                environment = {"python": collector.platform.python_version(), "mujoco": "mock-only",
                    "numpy": str(np.__version__), "render_backend": os.environ.get("MUJOCO_GL")}
                write_new(root / "artifacts/research/useful_veto_commissioning_v1/harness_validation_03/plan.json",
                          {"environment": environment})
                source = SimpleNamespace(run=mock.Mock(return_value="paused"), paused_boundary=3,
                    outcome=mock.Mock(return_value={}), close=mock.Mock())
                clone = SimpleNamespace(pause_targets=set(), run=mock.Mock(return_value="terminal"),
                    outcome=mock.Mock(return_value={}), trace=[], close=mock.Mock())
                intervention = mock.Mock(return_value=generation(3, collector.CONDITIONS[0]))
                if case in ("generation", "source_cleanup", "both_cleanup"):
                    intervention.side_effect = RuntimeError("original generation failure")
                if case == "handled_generation_then_cleanup":
                    intervention.side_effect = ValueError("handled generation failure")
                if case == "continuation": clone.run.side_effect = RuntimeError("original continuation failure")
                if case in ("clone_cleanup", "both_cleanup", "handled_generation_then_cleanup"):
                    clone.close.side_effect = ValueError("clone renderer release failed")
                if case in ("source_cleanup", "both_cleanup"):
                    source.close.side_effect = ValueError("source renderer release failed")
                stack.enter_context(mock.patch.dict(sys.modules, {"mujoco": simulated_module,
                    "torch": None, "torchvision": None}))
                for field, value in (("ROOT", root), ("NAMESPACE", namespace)):
                    stack.enter_context(mock.patch.object(collector, field, value))
                stack.enter_context(mock.patch.object(collector, "authorize_study", return_value=SimpleNamespace(
                    freeze_commit="f"*40, research_main_at_authorization="f"*40)))
                constructor = stack.enter_context(mock.patch.object(collector, "StudySession", return_value=source))
                restore = stack.enter_context(mock.patch.object(collector, "restore_study", return_value=clone))
                stack.enter_context(mock.patch.object(collector, "state_record", return_value=native_context(3)))
                stack.enter_context(mock.patch.object(collector, "serialize", return_value=b"synthetic non-pickle bytes"))
                stack.enter_context(mock.patch.object(collector, "prerequisite_state", return_value={"status": "valid"}))
                stack.enter_context(mock.patch.object(collector, "save_native_rgb", return_value={"synthetic": True}))
                stack.enter_context(mock.patch.object(collector, "intervene", intervention))
                with self.assertRaises(RuntimeError) as caught:
                    collector.collect(protocol, True)
                constructor.assert_called_once(); restore.assert_called_once()
                clone.close.assert_called_once(); source.close.assert_called_once()
                source.run.assert_called_once()
                directory = namespace / "physical_states"
                failure = json.loads((directory / "collection_failure.json").read_text())
                self.assertEqual(failure["completed_accounting_rows"], 1)
                self.assertFalse((directory / "physical_collection_seal.json").exists())
                self.assertFalse((directory / "source_11002.json").exists())
                plan = json.loads((directory / "collection_plan.json").read_text())
                self.assertEqual(plan["freeze_commit"], "f"*40)
                self.assertEqual(plan["private_research_main_verified_before_construction"], "f"*40)
                if case in ("source_cleanup", "both_cleanup"):
                    self.assertIn("original generation failure", failure["error"])
                    self.assertIn("source renderer release failed", failure["error"])
                    self.assertIsNotNone(caught.exception.__cause__)
                if case == "both_cleanup": self.assertIn("clone renderer release failed", failure["error"])
                if case == "handled_generation_then_cleanup":
                    self.assertIn("handled generation failure", failure["error"])

    def test_guard_precedes_constructor_and_any_scientific_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for module, method in ((collector, collector.collect), (inference, inference.infer)):
                with self.subTest(module=module.__name__), \
                     mock.patch.object(module, "authorize_study", side_effect=PermissionError("unapproved")), \
                     mock.patch.object(module, "NAMESPACE", root / "absent"), \
                     mock.patch.dict(sys.modules, {"mujoco": None, "torch": None, "torchvision": None}):
                    with self.assertRaisesRegex(PermissionError, "unapproved"):
                        method(root / "protocol.yaml", False)
                    self.assertFalse((root / "absent").exists())
            collector.StudySession.assert_not_called()

    def test_exact_intervention_contract_for_both_boundaries_and_assignments(self):
        for boundary in (3, 5):
            for assignment in collector.CONDITIONS:
                valid = generation(boundary, assignment)
                collector.check_intervention(valid, boundary, assignment)
                changes = (("external_force_reset", False), ("controller_motion_action_unchanged", False),
                    ("force_ticks", valid["force_ticks"] + 1), ("settle_ticks", valid["settle_ticks"] + 1),
                    ("force_N", valid["force_N"] + .1), ("action", [99] * 12))
                for key, value in changes:
                    invalid = copy.deepcopy(valid); invalid[key] = value
                    with self.subTest(boundary=boundary, assignment=assignment, field=key), \
                         self.assertRaises(RuntimeError):
                        collector.check_intervention(invalid, boundary, assignment)
        # In particular, an open-then-reclosed B5 action is not the frozen hold.
        invalid = generation(5, "physical_disturbance")
        invalid["action"][11] = invalid["original_action"][11]
        with self.assertRaises(RuntimeError):
            collector.check_intervention(invalid, 5, "physical_disturbance")

    def test_legal_context_includes_latest_canonical_phase_not_concurrent_step_seven(self):
        for boundary in (3, 5):
            raw = {"boundary": boundary, "state_at_authorization": native_context(boundary)}
            self.assertEqual(collector.legal_state(raw["state_at_authorization"], boundary)["legal_set"], [boundary-1, boundary])
            for phase in (boundary-1, boundary):
                decision = inference.decision_context(raw, phase)
                self.assertTrue(decision["accepted"])
                self.assertEqual(decision["legal_set"], [boundary-1, boundary])
            for phase in (0, 6):
                self.assertFalse(inference.decision_context(raw, phase)["accepted"])
            for phase in (7, -1, True, 2.0):
                with self.assertRaises(ValueError): inference.decision_context(raw, phase)
            for key, value in (("active_step", 1), ("completed_steps", [1, 7])):
                broken = copy.deepcopy(raw); broken["state_at_authorization"][key] = value
                with self.subTest(boundary=boundary, key=key), self.assertRaises(RuntimeError):
                    inference.decision_context(broken, boundary)
                with self.assertRaises(RuntimeError):
                    collector.legal_state(broken["state_at_authorization"], boundary)

    def test_missing_generation_accounting_does_not_fabricate_validity(self):
        for status, expected in (("boundary_unreached", "boundary_unreached"),
                                 ("generation_failed", "indeterminate"),
                                 ("harness_integrity_failure", "harness_integrity_failure")):
            row = collector.missing_row(11001, 3, collector.CONDITIONS[0], status, "synthetic reason")
            self.assertEqual(row["generation"]["after"]["status"], expected)
            self.assertNotIn("schedule_only_continuation", row)

    def make_physical_seal(self, root):
        namespace = root / "study"
        directory = namespace / "physical_states"
        protocol = root / "protocol.yaml"; protocol.write_text("model_registry: {}\n")
        summary = directory / "generation_summary.json"
        blind = directory / "blinded_observability_manifest.json"
        write_new(summary, {"records": []}); write_new(blind, {"records": []})
        seal = directory / "physical_collection_seal.json"
        write_new(seal, {"status": "sealed_before_model_inference", "protocol_sha256": inference.sha256(protocol),
            "files": {str(path.relative_to(root)): inference.sha256(path) for path in (summary, blind)}})
        return namespace, protocol, summary, seal

    def test_physical_seal_rejects_changed_bytes_unexpected_files_and_failure_record(self):
        for mutation in (None, "changed", "extra", "failure", "protocol"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                namespace, protocol, summary, seal = self.make_physical_seal(root)
                if mutation == "changed": summary.write_text('{"records":[1]}')
                if mutation == "extra": write_new(summary.parent / "extra.json", {})
                if mutation == "failure": write_new(summary.parent / "collection_failure.json", {})
                if mutation == "protocol": protocol.write_text("model_registry: {changed: true}\n")
                with mock.patch.object(inference, "ROOT", root), mock.patch.object(inference, "NAMESPACE", namespace):
                    if mutation:
                        with self.assertRaises((ValueError, RuntimeError)):
                            inference.verify_physical_seal(protocol)
                    else:
                        self.assertEqual(inference.verify_physical_seal(protocol), (seal, {"records": []}, {"records": []}))

    def test_blind_seal_requires_literal_false_flags_and_exact_native_identity(self):
        flags = ("model_prediction_visibility", "downstream_outcome_visibility", "privileged_truth_visibility", "assignment_visibility")
        cases = [(None, None)] + [(flag, value) for flag in flags for value in (None, True, 0, "false")]
        cases += [("image", "changed"), ("duplicate", True)]
        for key, value in cases:
            with self.subTest(key=key, value=value), tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
                root = Path(temporary)
                namespace, protocol, _, seal = self.make_physical_seal(root)
                image = {"path": "synthetic.png", "sha256": "a"*64, "pixel_sha256": "b"*64}
                blinded = {"records": [{"annotation_id": "opaque", "boundary": 3, "image": image}]}
                annotation = {"annotation_id": "opaque", "boundary": 3, "image": copy.deepcopy(image),
                    "visible_fault_cue": "none", "target_structure_visibility": "visible",
                    "image_grounded_rationale": "Synthetic contract fixture only.",
                    "hidden_predicate_flags": [], "annotator_type": "synthetic_test"}
                document = {**dict.fromkeys(flags, False), "records": [annotation]}
                if key in flags: document[key] = value
                if key == "image": annotation["image"]["sha256"] = "c"*64
                if key == "duplicate": document["records"].append(copy.deepcopy(annotation))
                annotations = root / "annotations.json"; write_new(annotations, document)
                stack.enter_context(mock.patch.object(inference, "ROOT", root))
                stack.enter_context(mock.patch.object(inference, "NAMESPACE", namespace))
                stack.enter_context(mock.patch.object(inference, "authorize_study"))
                stack.enter_context(mock.patch.object(inference, "verify_physical_seal", return_value=(seal, {"records": []}, blinded)))
                normalizer = stack.enter_context(mock.patch.object(inference, "normalize_records"))
                if key:
                    with self.assertRaises(RuntimeError): inference.seal_observability(protocol, annotations, True)
                    self.assertFalse((namespace / "observability_seal.json").exists())
                    normalizer.assert_not_called()
                else:
                    inference.seal_observability(protocol, annotations, True)
                    result = json.loads((namespace / "observability_seal.json").read_text())
                    self.assertEqual(result["annotation_count"], 1)
                    normalizer.assert_called_once()
                    with self.assertRaises(FileExistsError): inference.seal_observability(protocol, annotations, True)

    def infer_fixture(self, root, stack):
        from PIL import Image
        namespace = root / "study"; namespace.mkdir()
        checkpoint = root / "checkpoint.mock"; checkpoint.write_bytes(b"not model weights")
        authorization = root / "training.yaml"; authorization.write_text("synthetic_fixture_only: true\n")
        preflight = root / "preflight.json"
        environment = {"synthetic": True, "cuda_driver_identity": {"mig_uuid": "test-only"}}
        write_new(preflight, {"passed": True, "status": "complete", "replicas": [{"environment": environment}]})
        protocol = root / "protocol.yaml"
        protocol.write_text(yaml.safe_dump({"model_registry": {"vla_42": {
            "checkpoint_path": checkpoint.name, "checkpoint_sha256": inference.sha256(checkpoint)}},
            "numerical_preflight": {"path": preflight.name, "sha256": inference.sha256(preflight),
                "authorization_path": authorization.name, "authorization_sha256": inference.sha256(authorization)}}))
        seal = root / "physical_seal.json"; write_new(seal, {"synthetic": True})
        annotations = root / "annotations.json"; write_new(annotations, {"records": []})
        write_new(namespace / "observability_seal.json", {"status": "sealed_before_model_inference",
            "protocol_sha256": inference.sha256(protocol), "physical_collection_seal_sha256": inference.sha256(seal),
            "annotations": {"path": annotations.name, "sha256": inference.sha256(annotations)}})
        rows = []
        for index, boundary in enumerate((3, 5)):
            image_path = root / f"native_{index}.png"
            image = Image.new("RGB", (256, 256), (index, 13, 27)); image.save(image_path)
            rows.append({"annotation_id": f"synthetic_{index}", "boundary": boundary,
                "generation_status": "generated", "state_at_authorization": native_context(boundary),
                "state_sha256": "c"*64,
                "generation": {"camera_monitor": {"available": True, "accepted": True}},
                "native_rgb": {"path": image_path.name, "sha256": inference.sha256(image_path),
                    "pixel_sha256": digest(image.tobytes())}})
        fake_runtime = mock.Mock()
        fake_runtime.predict.return_value = {"phase": 2, "confidence": .75, "latency_ms": .2}
        runtime_type = mock.Mock(return_value=fake_runtime)
        runtime_module = ModuleType("mise.learning.vla_runtime"); runtime_module.TorchVLAPlanner = runtime_type
        image_module = ModuleType("mise.learning.useful_veto_image_only")
        image_module.ImageOnlyRuntime = mock.Mock(side_effect=AssertionError("No actual image-only runtime"))
        common = ModuleType("useful_veto_image_only_panel_common")
        common.verify_live_environment = mock.Mock(return_value=SimpleNamespace(cuda=mock.Mock()))
        stack.enter_context(mock.patch.dict(sys.modules, {"mise.learning.vla_runtime": runtime_module,
            "mise.learning.useful_veto_image_only": image_module,
            "useful_veto_image_only_panel_common": common,
            "torch": None, "torchvision": None, "mujoco": None}))
        stack.enter_context(mock.patch.dict("os.environ", {"CUBLAS_WORKSPACE_CONFIG": ":4096:8"}))
        for field, value in (("ROOT", root), ("NAMESPACE", namespace), ("MULTIMODAL", ("vla_42",)), ("IMAGE_ONLY", ())):
            stack.enter_context(mock.patch.object(inference, field, value))
        stack.enter_context(mock.patch.object(inference, "authorize_study", return_value=SimpleNamespace(
            freeze_commit="f"*40, research_main_at_authorization="f"*40)))
        stack.enter_context(mock.patch.object(inference, "normalize_records"))
        stack.enter_context(mock.patch.object(inference, "verify_physical_seal", return_value=(seal, {"records": rows}, {})))
        return SimpleNamespace(namespace=namespace, protocol=protocol, rows=rows, preflight=preflight,
            authorization=authorization, runtime=fake_runtime, runtime_type=runtime_type, common=common,
            environment=environment, checkpoint=checkpoint)

    def test_live_environment_failure_blocks_every_model_load_and_preserves_failure(self):
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            fixture = self.infer_fixture(Path(temporary), stack)
            fixture.common.verify_live_environment.side_effect = RuntimeError("synthetic MIG mismatch")
            with self.assertRaisesRegex(RuntimeError, "MIG mismatch"): inference.infer(fixture.protocol, True)
            fixture.runtime_type.assert_not_called(); fixture.runtime.predict.assert_not_called()
            directory = fixture.namespace / "inference"
            self.assertTrue((directory / "inference_failure.json").is_file())
            self.assertEqual((directory / "predictions.journal.jsonl").read_text(), "")

    def test_preflight_authorization_and_checkpoint_hash_mismatches_block_model_loading(self):
        for target in ("preflight", "authorization", "checkpoint"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
                fixture = self.infer_fixture(Path(temporary), stack)
                getattr(fixture, target).write_bytes(b"changed bytes")
                with self.assertRaisesRegex(ValueError, "hash mismatch"): inference.infer(fixture.protocol, True)
                fixture.runtime_type.assert_not_called()
                fixture.common.verify_live_environment.assert_not_called()

    def test_native_file_and_decoded_rgb_hashes_checked_before_model_loading(self):
        for target in ("sha256", "pixel_sha256"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
                fixture = self.infer_fixture(Path(temporary), stack)
                fixture.rows[0]["native_rgb"][target] = "0"*64
                with self.assertRaises((ValueError, RuntimeError)): inference.infer(fixture.protocol, True)
                fixture.runtime_type.assert_not_called(); fixture.runtime.predict.assert_not_called()
                self.assertTrue((fixture.namespace / "inference/inference_failure.json").is_file())

    def test_returned_prediction_is_fsynced_before_interpretation_and_not_retried(self):
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            fixture = self.infer_fixture(Path(temporary), stack)
            journal_path = fixture.namespace / "inference/predictions.journal.jsonl"
            fsync = stack.enter_context(mock.patch.object(inference.os, "fsync", wraps=inference.os.fsync))
            def reject_context(*_args):
                self.assertGreaterEqual(fsync.call_count, 1)
                saved = [json.loads(line) for line in journal_path.read_text().splitlines()]
                self.assertEqual(len(saved), 1)
                self.assertEqual(saved[0]["prediction"], fixture.runtime.predict.return_value)
                self.assertEqual(saved[0]["annotation_id"], "synthetic_0")
                raise RuntimeError("synthetic interpretation failure")
            stack.enter_context(mock.patch.object(inference, "decision_context", side_effect=reject_context))
            with self.assertRaisesRegex(RuntimeError, "interpretation failure"): inference.infer(fixture.protocol, True)
            fixture.runtime.predict.assert_called_once()
            self.assertTrue((fixture.namespace / "inference/inference_failure.json").is_file())
            self.assertFalse((fixture.namespace / "inference/predictions.json").exists())
            with self.assertRaises(FileExistsError): inference.infer(fixture.protocol, True)
            fixture.runtime.predict.assert_called_once()

    def test_mocked_completion_keeps_controls_and_not_applicable_b5_distinct(self):
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            fixture = self.infer_fixture(Path(temporary), stack)
            inference.infer(fixture.protocol, True)
            plan = json.loads((fixture.namespace / "inference/plan.json").read_text())
            self.assertEqual(plan["freeze_commit"], "f"*40)
            self.assertEqual(plan["private_research_main_verified_before_inference"], "f"*40)
            fixture.common.verify_live_environment.assert_called_once_with({
                "document": {"synthetic_fixture_only": True}, "environment": fixture.environment}, "cuda")
            self.assertEqual(fixture.runtime.predict.call_count, 2)
            records = json.loads((fixture.namespace / "inference/predictions.json").read_text())["records"]
            self.assertTrue(records["synthetic_0"]["vla_42"]["accepted"])
            self.assertFalse(records["synthetic_1"]["vla_42"]["accepted"])
            self.assertEqual(records["synthetic_1"]["deterministic_drawer"]["status"], "not_applicable")
            for decisions in records.values():
                self.assertFalse(decisions[inference.TEXT_CONTROL]["accepted"])
                self.assertTrue(decisions["always_continue"]["accepted"])
            self.assertEqual(len((fixture.namespace / "inference/predictions.journal.jsonl").read_text().splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
