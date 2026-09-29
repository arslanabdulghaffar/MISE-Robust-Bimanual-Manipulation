"""Pre-outcome gate/visualization checks; no simulator or inference is run."""

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mise.full_task import FullTaskController
from vla_closed_loop_support import BoundaryFrames, gate_semantics, render_snapshot


def fake_controller(expected, predicted, completed):
    """Exercise the actual advance() gate without constructing MuJoCo objects."""
    controller = object.__new__(FullTaskController)
    controller.done = False
    controller.failed_reason = None
    controller.phase = "initial"
    controller.active_step = SimpleNamespace(id=expected, timeout_s=100, skill="test", arm="A", object="spoon", target="test")
    controller.completed_steps = list(completed)
    controller.evidence, controller.events = {}, []
    controller._segments = []
    controller._segment_index = controller._tick = 0
    controller._step_started = 0.0
    controller._pending_recovery = None
    controller._motion = SimpleNamespace(action=np.zeros(12))
    controller.env = SimpleNamespace(data=SimpleNamespace(time=0.0, qpos=np.arange(12, dtype=float)))
    controller._step_authorizer = Mock(return_value={"phase": predicted, "confidence": .99, "latency_ms": 1.0})

    def prepare():
        controller._segments = [("prepared", np.ones((1, 12)))]

    controller._prepare_step = Mock(side_effect=prepare)
    return controller


class GateSemanticsTests(unittest.TestCase):
    def test_matches_actual_production_gate_across_phases_and_predictions(self):
        for expected in range(1, 7):
            completed = list(range(1, expected)) + ([7] if expected > 1 else [])
            for predicted in range(-1, 9):
                with self.subTest(expected=expected, predicted=predicted):
                    controller = fake_controller(expected, predicted, completed)
                    decision = gate_semantics(predicted, expected, completed)
                    before = controller.env.data.qpos.copy()
                    controller.advance()
                    np.testing.assert_array_equal(controller.env.data.qpos, before)
                    self.assertEqual(decision["accepted"], controller.failed_reason is None)
                    self.assertEqual(len(controller.evidence["vla_decisions"]), 1)
                    if decision["accepted"]:
                        logged = controller.evidence["vla_decisions"][0]
                        self.assertEqual(logged["acceptance"], decision["acceptance_reason"])
                        self.assertEqual(logged["latest_completed_phase"], decision["latest_completed_phase"])
                        controller._prepare_step.assert_called_once()
                    else:
                        controller._prepare_step.assert_not_called()
                        self.assertIn(f"predicted phase {predicted}", controller.failed_reason)
                        self.assertIn(f"eligible phase is {expected}", controller.failed_reason)
                        controller.advance()
                        controller._step_authorizer.assert_called_once()

    def test_wait_is_rejected_and_parallel_mug_cannot_authorize_execution(self):
        self.assertEqual(gate_semantics(0, 2, [1, 7]), {
            "accepted": False, "acceptance_reason": None,
            "latest_completed_phase": 1, "rejection_reason": "class_zero_wait",
        })
        self.assertFalse(gate_semantics(7, 2, [1, 7])["accepted"])
        self.assertEqual(gate_semantics(1, 2, [1, 7])["acceptance_reason"], "completed_phase_progress")

    def test_latest_completed_is_max_execution_id_not_list_tail(self):
        decision = gate_semantics(3, 4, [3, 1, 7, 2])
        self.assertTrue(decision["accepted"])
        self.assertEqual(decision["latest_completed_phase"], 3)
        self.assertFalse(gate_semantics(2, 4, [3, 1, 7, 2])["accepted"])

    def test_empty_or_nonexecution_completion_does_not_authorize_other_phase(self):
        for completed in ([], [0, 7, 9]):
            self.assertIsNone(gate_semantics(6, 1, completed)["latest_completed_phase"])
            self.assertFalse(gate_semantics(6, 1, completed)["accepted"])


class BoundaryFramesTests(unittest.TestCase):
    def test_disabled_capture_reads_no_environment_and_creates_no_artifacts(self):
        frames = BoundaryFrames(object(), None)
        frames.capture("initial", object())
        self.assertEqual(frames.snapshots, [])
        self.assertEqual(frames.finish(None), [])

    def test_capture_retains_immutable_state_and_exact_gate_pixels(self):
        controller = fake_controller(2, 1, [1, 7])
        rgb = np.full((256, 256, 3), 81, dtype=np.uint8)
        decision = {"predicted_phase": 1, "nested": {"accepted": True}}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "frames"
            frames = BoundaryFrames(controller.env, output)
            frames.capture("plate_start_after_drawer_mug", controller, decision, rgb)
            self.assertFalse(output.exists())
            snapshot = frames.snapshots[0]
            controller.env.data.qpos[:] = -1
            controller.completed_steps.append(2)
            decision["nested"]["accepted"] = False
            rgb[:] = 0
            self.assertFalse(snapshot["qpos"].flags.writeable)
            self.assertFalse(snapshot["raw_rgb"].flags.writeable)
            np.testing.assert_array_equal(snapshot["qpos"], np.arange(12))
            self.assertTrue(np.all(snapshot["raw_rgb"] == 81))
            self.assertEqual(snapshot["metadata"]["completed_steps"], [1, 7])
            self.assertTrue(snapshot["metadata"]["decision"]["nested"]["accepted"])

    def test_finish_saves_only_reached_boundaries_and_failure_metadata(self):
        controller = fake_controller(1, 0, [])
        raw = np.full((256, 256, 3), 18, dtype=np.uint8)
        high = np.full((768, 768, 3), 36, dtype=np.uint8)
        with tempfile.TemporaryDirectory() as directory:
            frames = BoundaryFrames(controller.env, Path(directory))
            frames.capture("initial", controller)
            frames.capture("drawer_mug_start", controller, {"accepted": False}, raw)
            frames.capture("terminal", controller)
            with patch("vla_closed_loop_support._SnapshotRenderer") as factory:
                factory.return_value.render.return_value = high
                result = frames.finish("VLA gate rejection")
                factory.assert_called_once_with(controller.env)
                self.assertEqual(factory.return_value.render.call_count, 3)
                factory.return_value.close.assert_called_once()
            self.assertEqual([row["label"] for row in result], ["initial", "drawer_mug_start", "terminal"])
            for row in result:
                self.assertEqual(row["episode_failure"], "VLA gate rejection")
                path = Path(row["high_quality_frame"])
                with Image.open(path) as saved:
                    self.assertEqual(saved.size, (768, 768))
                self.assertEqual(row["high_quality_frame_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertIsNone(result[0]["gate_observation_frame"])
            with Image.open(result[1]["gate_observation_frame"]) as saved:
                np.testing.assert_array_equal(np.asarray(saved), raw)
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
            self.assertEqual(manifest["frames"], result)
            self.assertEqual(manifest["episode_failure"], "VLA gate rejection")
            with self.assertRaises(RuntimeError):
                frames.finish(None)

    def test_existing_frame_is_rejected_before_render_or_partial_write(self):
        controller = fake_controller(1, 1, [])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            existing = output / "00_initial_overhead768.png"
            existing.write_bytes(b"original research frame")
            frames = BoundaryFrames(controller.env, output)
            frames.capture("initial", controller)
            with patch("vla_closed_loop_support._SnapshotRenderer") as factory:
                with self.assertRaises(FileExistsError):
                    frames.finish(None)
                factory.assert_not_called()
            self.assertEqual(existing.read_bytes(), b"original research frame")
            self.assertEqual(len(list(output.iterdir())), 1)

    def test_unsafe_or_duplicate_labels_and_non_native_pixels_are_rejected(self):
        controller = fake_controller(1, 1, [])
        frames = BoundaryFrames(controller.env, Path("unused"))
        for label in ("../elsewhere", "Upper Case", ""):
            with self.assertRaises(ValueError):
                frames.capture(label, controller)
        with self.assertRaises(ValueError):
            frames.capture("initial", controller, raw_rgb=np.zeros((128, 128, 3), dtype=np.uint8))
        frames.capture("initial", controller)
        with self.assertRaises(ValueError):
            frames.capture("initial", controller)

    def test_renderer_uses_only_copied_model_and_data_and_preserves_options(self):
        class Model:
            def __init__(self):
                self.vis = SimpleNamespace(global_=SimpleNamespace(offwidth=256, offheight=256))

            def __copy__(self):
                return copy.deepcopy(self)

        model = Model()
        live_data = SimpleNamespace(qpos=np.arange(4, dtype=float))
        options = SimpleNamespace(geomgroup=np.array([1, 1, 1, 0, 1, 1]))
        mj = SimpleNamespace(
            MjData=Mock(side_effect=lambda copied: SimpleNamespace(qpos=np.zeros(4))),
            mj_forward=Mock(), Renderer=Mock(),
        )
        mj.Renderer.return_value.render.return_value = np.zeros((768, 768, 3), dtype=np.uint8)
        env = SimpleNamespace(model=model, data=live_data, _mj=mj, _render_options=options)
        image = render_snapshot(env, np.array([9., 8., 7., 6.]))
        copied_model = mj.MjData.call_args.args[0]
        self.assertIsNot(copied_model, model)
        self.assertEqual(copied_model.vis.global_.offwidth, 768)
        self.assertEqual(model.vis.global_.offwidth, 256)
        self.assertEqual(model.vis.global_.offheight, 256)
        forwarded_model, forwarded_data = mj.mj_forward.call_args.args
        self.assertIs(forwarded_model, copied_model)
        self.assertIsNot(forwarded_data, live_data)
        np.testing.assert_array_equal(forwarded_data.qpos, [9., 8., 7., 6.])
        np.testing.assert_array_equal(live_data.qpos, np.arange(4))
        scene_call = mj.Renderer.return_value.update_scene.call_args
        self.assertEqual(scene_call.kwargs["camera"], "top")
        np.testing.assert_array_equal(scene_call.kwargs["scene_option"].geomgroup, options.geomgroup)
        mj.Renderer.return_value.close.assert_called_once()
        self.assertEqual(image.shape, (768, 768, 3))


if __name__ == "__main__":
    unittest.main()
