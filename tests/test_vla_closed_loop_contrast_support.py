"""Synthetic CPU-only checks for Phase 5 gate-input isolation and evidence."""

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import yaml
from PIL import Image, ImageEnhance

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vla_closed_loop_contrast_support import (
    ROOT,
    ControllerRenderAudit,
    GateFrames,
    prepare_gate_image,
    rgb_sha256,
)
from vla_ood_common import transform_image


def synthetic_image():
    y, x = np.indices((256, 256), dtype=np.uint16)
    return np.stack((x, y, (3 * x + 5 * y) % 256), axis=-1).astype(np.uint8)


class GateTransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = yaml.safe_load((ROOT / "eval/research/vla_ood_protocol.yaml").read_text())

    def test_exact_frozen_transform_and_direct_pillow_equivalence(self):
        raw = synthetic_image()
        before = raw.copy()
        for severity, factor in (("moderate", .5), ("strong", .25)):
            with self.subTest(severity=severity):
                gate, metadata = prepare_gate_image(raw, severity, self.protocol, "synthetic/frame")
                frozen = transform_image(Image.fromarray(raw), "synthetic/frame", {
                    "visual_family": "contrast", "visual_value": factor,
                }, self.protocol)
                pillow = ImageEnhance.Contrast(Image.fromarray(raw)).enhance(factor)
                np.testing.assert_array_equal(gate, np.asarray(frozen))
                np.testing.assert_array_equal(gate, np.asarray(pillow))
                np.testing.assert_array_equal(raw, before)
                self.assertFalse(np.shares_memory(raw, gate))
                self.assertTrue(metadata["raw_unchanged"])
                self.assertTrue(metadata["disjoint_arrays"])
                self.assertEqual(metadata["factor"], factor)
                self.assertEqual(metadata["severity"], severity)
                self.assertEqual(metadata["raw_rgb_sha256"], rgb_sha256(raw))
                self.assertEqual(metadata["gate_rgb_sha256"], rgb_sha256(gate))
                self.assertGreaterEqual(metadata["transform_wall_ms"], 0)

    def test_clean_is_pixel_identical_but_has_independent_storage(self):
        raw = synthetic_image()
        gate, metadata = prepare_gate_image(raw, "clean", self.protocol, "clean")
        np.testing.assert_array_equal(gate, raw)
        self.assertIsNone(metadata["factor"])
        self.assertEqual(metadata["raw_rgb_sha256"], metadata["gate_rgb_sha256"])
        self.assertFalse(np.shares_memory(raw, gate))
        gate[:] = 0
        self.assertFalse(np.array_equal(gate, raw))

    def test_readonly_noncontiguous_source_remains_untouched(self):
        raw = synthetic_image()[:, ::-1]
        raw.setflags(write=False)
        before = raw.copy()
        gate, metadata = prepare_gate_image(raw, "strong", self.protocol, "noncontiguous")
        np.testing.assert_array_equal(raw, before)
        self.assertFalse(raw.flags.writeable)
        self.assertFalse(np.shares_memory(raw, gate))
        self.assertTrue(metadata["raw_unchanged"])

    def test_invalid_inputs_and_retuned_factors_are_rejected(self):
        for bad in (np.zeros((128, 128, 3), np.uint8), np.zeros((256, 256, 4), np.uint8),
                    np.zeros((256, 256, 3), np.float32), [[[0, 0, 0]]]):
            with self.assertRaises(ValueError):
                prepare_gate_image(bad, "clean", self.protocol, "bad")
        for severity in ("mild", "brightness", "", None):
            with self.assertRaises(ValueError):
                prepare_gate_image(synthetic_image(), severity, self.protocol, "bad")
        for severity in ("moderate", "strong"):
            changed = copy.deepcopy(self.protocol)
            changed["visual"]["contrast"][severity] = .6
            with self.assertRaises(ValueError):
                prepare_gate_image(synthetic_image(), severity, changed, "retuned")
        with self.assertRaises(ValueError):
            prepare_gate_image(synthetic_image(), "clean", self.protocol, "")

    def test_existing_phase3b_function_is_called_before_any_resize(self):
        raw = synthetic_image()
        with patch("vla_closed_loop_contrast_support.transform_image", wraps=transform_image) as function:
            gate, _ = prepare_gate_image(raw, "moderate", self.protocol, "observation")
            image, identity, condition, protocol = function.call_args.args
            self.assertEqual(image.mode, "RGB")
            self.assertEqual(image.size, (256, 256))
            self.assertEqual(identity, "observation")
            self.assertEqual(condition, {"visual_family": "contrast", "visual_value": .5})
            self.assertIs(protocol, self.protocol)
            self.assertEqual(gate.shape, (256, 256, 3))


class FakeEnv:
    def __init__(self):
        self.data = SimpleNamespace(time=0.6)
        self.image = synthetic_image()
        self.calls = []

    def render(self, camera):
        self.calls.append(camera)
        return self.image


class ControllerRenderAuditTests(unittest.TestCase):
    def test_wrapper_returns_original_array_and_gate_bypasses_trace(self):
        env = FakeEnv()
        before = env.image.copy()
        audit = ControllerRenderAudit(env)
        try:
            audit.control_step_index = 17
            self.assertIs(env.render("top"), env.image)
            prefix = audit.snapshot()
            self.assertIs(audit.render_gate("top"), env.image)
            self.assertEqual(audit.snapshot(), prefix)
            self.assertEqual(env.calls, ["top", "top"])
            self.assertEqual(audit.trace, [{"index": 0, "control_step_index": 17,
                "camera": "top", "simulation_seconds": .6, "rgb_sha256": rgb_sha256(before)}])
            canonical = json.dumps(audit.trace, sort_keys=True, separators=(",", ":"))
            self.assertEqual(prefix, {"count": 1, "trace_sha256": hashlib.sha256(canonical.encode()).hexdigest()})
            np.testing.assert_array_equal(env.image, before)
        finally:
            original = audit.original_render
            audit.close()
        self.assertIs(env.render, original)
        audit.close()
        self.assertIs(env.render("top"), env.image)
        with self.assertRaises(RuntimeError):
            audit.render_gate("top")

    def test_controller_trace_prefix_matches_despite_extra_corrupted_gate_reads(self):
        clean, shifted = FakeEnv(), FakeEnv()
        audits = ControllerRenderAudit(clean), ControllerRenderAudit(shifted)
        protocol = yaml.safe_load((ROOT / "eval/research/vla_ood_protocol.yaml").read_text())
        try:
            for step in range(3):
                for env, audit in zip((clean, shifted), audits):
                    env.data.time = .6 + step
                    audit.control_step_index = step
                    env.render("top")
                prefix = audits[0].snapshot()
                raw = audits[1].render_gate("top")
                transformed, _ = prepare_gate_image(raw, "strong", protocol, f"step{step}")
                self.assertFalse(np.array_equal(raw, transformed))
                self.assertEqual(audits[1].snapshot(), prefix)
                np.testing.assert_array_equal(clean.image, shifted.image)
                self.assertEqual(audits[0].trace, audits[1].trace)
            self.assertEqual(len(clean.calls), 3)
            self.assertEqual(len(shifted.calls), 6)
        finally:
            for audit in audits:
                audit.close()

    def test_nested_audits_and_unrelated_callback_replacement_are_protected(self):
        env = FakeEnv()
        audit = ControllerRenderAudit(env)
        with self.assertRaises(ValueError):
            ControllerRenderAudit(env)
        installed = env.render
        replacement = lambda camera: env.image
        env.render = replacement
        with self.assertRaises(RuntimeError):
            audit.close()
        self.assertIs(env.render, replacement)
        env.render = installed
        audit.close()


class GateFramesTests(unittest.TestCase):
    def test_disabled_frames_do_not_inspect_inputs_or_create_output(self):
        frames = GateFrames(None)
        frames.capture(object(), object(), object())
        self.assertEqual(frames.frames, [])
        self.assertEqual(frames.finish(None), [])

    def test_exact_native_pixels_decisions_hashes_and_failure_are_preserved(self):
        raw = synthetic_image()
        gate = np.full_like(raw, 91)
        original_raw, original_gate = raw.copy(), gate.copy()
        decision = {"decision_index": 0, "expected_phase": 1, "predicted_phase": 0,
                    "accepted": False, "extra": {"command": "Set the table."}}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            frames = GateFrames(output)
            frames.capture(raw, gate, decision)
            self.assertFalse(output.exists())
            self.assertFalse(frames.frames[0]["raw"].flags.writeable)
            self.assertFalse(frames.frames[0]["gate"].flags.writeable)
            raw[:] = 0
            gate[:] = 0
            decision["extra"]["command"] = "changed"
            records = frames.finish("gate rejection")
            self.assertEqual(len(records), 1)
            record = records[0]
            self.assertEqual(record["decision"]["extra"]["command"], "Set the table.")
            self.assertEqual(record["episode_failure"], "gate rejection")
            self.assertEqual(record["dimensions"], [256, 256])
            for kind, expected in (("raw", original_raw), ("gate", original_gate)):
                path = Path(record[f"{kind}_path"])
                self.assertEqual(path.name, f"decision_00_phase_1_{kind}.png")
                with Image.open(path) as image:
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(image.size, (256, 256))
                    np.testing.assert_array_equal(np.asarray(image), expected)
                self.assertEqual(record[f"{kind}_file_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertEqual(record[f"{kind}_rgb_sha256"], rgb_sha256(expected))
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertEqual(manifest["frames"], records)
            self.assertEqual(manifest["episode_failure"], "gate rejection")
            with self.assertRaises(RuntimeError):
                frames.finish(None)

    def test_existing_artifact_is_rejected_before_any_other_write(self):
        raw = synthetic_image()
        for existing_name in ("decision_00_phase_1_raw.png", "decision_00_phase_1_gate.png", "manifest.json"):
            with self.subTest(existing_name=existing_name), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / existing_name
                path.write_bytes(b"preserved")
                frames = GateFrames(Path(directory))
                frames.capture(raw, raw, {"expected_phase": 1})
                with self.assertRaises(FileExistsError):
                    frames.finish(None)
                self.assertEqual(path.read_bytes(), b"preserved")
                self.assertEqual(len(list(Path(directory).iterdir())), 1)

    def test_paths_are_repo_relative_with_external_absolute_fallback(self):
        from vla_closed_loop_contrast_support import _portable_path
        self.assertEqual(_portable_path(ROOT / "artifacts/research/example.png"), "artifacts/research/example.png")
        with tempfile.TemporaryDirectory() as directory:
            external = Path(directory) / "example.png"
            self.assertEqual(_portable_path(external), str(external.resolve()))

    def test_empty_reached_sequence_is_preserved_without_inventing_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            frames = GateFrames(Path(directory))
            self.assertEqual(frames.finish("stopped before a gate decision"), [])
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
            self.assertEqual(manifest["frames"], [])
            self.assertEqual(list(Path(directory).iterdir()), [Path(directory) / "manifest.json"])

    def test_non_native_images_invalid_phase_and_reordered_decisions_are_rejected(self):
        frames = GateFrames(Path("unused"))
        raw = synthetic_image()
        with self.assertRaises(ValueError):
            frames.capture(raw[:128], raw, {"expected_phase": 1})
        with self.assertRaises(ValueError):
            frames.capture(raw, raw, {"expected_phase": 0})
        with self.assertRaises(ValueError):
            frames.capture(raw, raw, {"expected_phase": 1, "decision_index": 1})


if __name__ == "__main__":
    unittest.main()
