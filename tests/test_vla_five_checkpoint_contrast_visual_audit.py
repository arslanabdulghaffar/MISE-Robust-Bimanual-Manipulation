"""Temporary synthetic images only; no research images, models or simulator."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageEnhance

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import vla_five_checkpoint_contrast_visual_audit as audit


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def pixel_sha(array):
    return hashlib.sha256(array.tobytes()).hexdigest()


def fixture(root):
    source = root / audit.TRANSFORM_SOURCE
    source.parent.mkdir(parents=True)
    source.write_bytes((SCRIPTS / "vla_ood_common.py").read_bytes())
    original = "eval/research/synthetic_original_protocol.yaml"
    write_json(root / original, {"visual": {"fixed_seed": 7, "contrast": {"moderate": .5, "strong": .25}}})
    namespace = "artifacts/research/synthetic_images/seed_12001"
    protocol = {"source_sha256": {audit.TRANSFORM_SOURCE: audit.sha(source), original: audit.sha(root / original)},
                "contrast_implementation": {"source_protocol": original}, "outputs": {"visualization": namespace},
                "visualization": {"preregistered_environment_seed": 12001, "model_seeds": list(audit.MODELS),
                                  "gate_conditions": list(audit.FACTORS), "max_visualization_PNGs": 180}}
    variants = {"ungated": (None, "clean"), **{
        f"model_{model}_{severity}": (model, severity)
        for model in audit.MODELS for severity in audit.FACTORS}}
    rows = []
    raw = np.arange(256 * 256 * 3, dtype=np.uint8).reshape((256, 256, 3))
    for seed in audit.SEEDS:
        for variant, (model, severity) in variants.items():
            row = {"seed": seed, "variant": variant, "model_seed": model, "severity": severity,
                   "failure": None, "visualization_frames": [], "decisions": [], "gate_rejection": None}
            if seed == 12001 and model is not None:
                gate = raw.copy() if severity == "clean" else np.array(ImageEnhance.Contrast(Image.fromarray(raw)).enhance(audit.FACTORS[severity]))
                decision = {"decision_index": 0, "expected_phase": 1, "accepted": True,
                            "raw_unchanged_after_inference": True,
                            "image_transform": {"severity": severity, "factor": audit.FACTORS[severity],
                                                "raw_unchanged": True, "disjoint_arrays": True,
                                                "raw_rgb_sha256": pixel_sha(raw), "gate_rgb_sha256": pixel_sha(gate)}}
                frame = {"decision": decision, "index": 0, "dimensions": [256, 256], "episode_failure": None}
                for kind, array in [("raw", raw), ("gate", gate)]:
                    relative = f"{namespace}/{variant}/decision_00_phase_1_{kind}.png"
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    Image.fromarray(array).save(path)
                    frame[f"{kind}_path"] = relative
                    frame[f"{kind}_file_sha256"] = audit.sha(path)
                    frame[f"{kind}_rgb_sha256"] = pixel_sha(array)
                row["decisions"] = [decision]
                row["visualization_frames"] = [frame]
                write_json(root / namespace / variant / "manifest.json",
                           {"schema_version": audit.MANIFEST_SCHEMA, "episode_failure": None, "frames": [frame]})
            rows.append(row)
    return protocol, rows


def selected(rows, variant="model_42_clean"):
    return next(row for row in rows if row["seed"] == 12001 and row["variant"] == variant)


def sync_manifest(root, protocol, row):
    write_json(root / protocol["outputs"]["visualization"] / row["variant"] / "manifest.json",
               {"schema_version": audit.MANIFEST_SCHEMA, "episode_failure": row["failure"],
                "frames": row["visualization_frames"]})


class VisualAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.protocol, self.rows = fixture(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def run_audit(self):
        return audit.validate_visualization(self.protocol, self.rows, self.root)

    def test_all_fifteen_streams_exact_native_pixels_and_inventory(self):
        result = self.run_audit()
        self.assertTrue(result["passed"])
        self.assertEqual(result["selected_streams"], 15)
        self.assertEqual(result["image_count"], 30)
        self.assertEqual(len(result["exact_inventory"]), 45)
        self.assertEqual(result["common_reached_raw_hash_comparisons"], 105)

    def test_missing_population_or_duplicate_identity_rejected(self):
        self.rows[-1] = self.rows[-2]
        with self.assertRaisesRegex(ValueError, "Duplicate/unassigned"):
            self.run_audit()

    def test_unselected_episode_frames_rejected(self):
        self.rows[-1]["visualization_frames"] = [{"not": "authorized"}]
        with self.assertRaisesRegex(ValueError, "Unselected"):
            self.run_audit()

    def test_missing_or_extra_reached_frame_rejected(self):
        row = selected(self.rows)
        row["visualization_frames"] = []
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "every reached decision"):
            self.run_audit()

    def test_extra_future_png_rejected(self):
        row = selected(self.rows)
        directory = self.root / self.protocol["outputs"]["visualization"] / row["variant"]
        (directory / "decision_05_phase_6_raw.png").write_bytes((self.root / row["visualization_frames"][0]["raw_path"]).read_bytes())
        with self.assertRaisesRegex(ValueError, "Missing/extra"):
            self.run_audit()

    def test_file_hash_drift_rejected(self):
        path = self.root / selected(self.rows)["visualization_frames"][0]["raw_path"]
        path.write_bytes(path.read_bytes() + b"drift")
        with self.assertRaisesRegex(ValueError, "file hash mismatch"):
            self.run_audit()

    def test_rehashed_wrong_transform_pixels_rejected(self):
        row = selected(self.rows, "model_42_strong")
        frame = row["visualization_frames"][0]
        path = self.root / frame["gate_path"]
        array = np.zeros((256, 256, 3), dtype=np.uint8)
        Image.fromarray(array).save(path)
        frame["gate_file_sha256"] = audit.sha(path)
        frame["gate_rgb_sha256"] = pixel_sha(array)
        frame["decision"]["image_transform"]["gate_rgb_sha256"] = pixel_sha(array)
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "exact frozen contrast pixels"):
            self.run_audit()

    def test_non_native_image_rejected_even_rehashed(self):
        row = selected(self.rows)
        frame = row["visualization_frames"][0]
        path = self.root / frame["raw_path"]
        Image.fromarray(np.zeros((128, 128, 3), dtype=np.uint8)).save(path)
        frame["raw_file_sha256"] = audit.sha(path)
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "native RGB256"):
            self.run_audit()

    def test_cross_model_raw_mismatch_rejected_after_exact_clean_transform(self):
        row = selected(self.rows)
        frame = row["visualization_frames"][0]
        array = np.zeros((256, 256, 3), dtype=np.uint8)
        for kind in ("raw", "gate"):
            path = self.root / frame[f"{kind}_path"]
            Image.fromarray(array).save(path)
            frame[f"{kind}_file_sha256"] = audit.sha(path)
            frame[f"{kind}_rgb_sha256"] = pixel_sha(array)
            frame["decision"]["image_transform"][f"{kind}_rgb_sha256"] = pixel_sha(array)
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "Matched raw image mismatch"):
            self.run_audit()

    def test_transform_source_drift_rejected(self):
        path = self.root / audit.TRANSFORM_SOURCE
        path.write_text(path.read_text() + "\n# changed\n")
        with self.assertRaisesRegex(ValueError, "transform source changed"):
            self.run_audit()

    def test_metadata_path_projection_not_allowed(self):
        row = selected(self.rows)
        row["visualization_frames"][0]["raw_path"] = "../outside.png"
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "image name/path"):
            self.run_audit()

    def test_rejected_boundary_kept_but_later_frames_forbidden(self):
        row = selected(self.rows)
        row["decisions"][0]["accepted"] = False
        row["gate_rejection"] = row["decisions"][0]
        sync_manifest(self.root, self.protocol, row)
        self.assertTrue(self.run_audit()["passed"])
        later = copy.deepcopy(row["decisions"][0])
        later.update({"decision_index": 1, "expected_phase": 2, "accepted": True})
        frame = copy.deepcopy(row["visualization_frames"][0])
        frame["decision"] = later
        row["decisions"].append(later)
        row["visualization_frames"].append(frame)
        sync_manifest(self.root, self.protocol, row)
        with self.assertRaisesRegex(ValueError, "after rejection"):
            self.run_audit()


if __name__ == "__main__":
    unittest.main()
