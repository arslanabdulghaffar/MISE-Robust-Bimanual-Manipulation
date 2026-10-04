"""Metadata/synthetic pixel tests; no scientific model or simulator execution."""
import copy
import hashlib
import importlib
import random
import sys
import unittest
from unittest.mock import patch

from mise.learning import reviewer_round2_d_models as d


def fixtures():
    rows = []
    for split, seed in (("train", 1000019), ("validation", 1000020)):
        for boundary in (3, 5):
            for assignment, truth in (("sham", "VALID"), ("disturbance", "INVALID")):
                key = f"{seed}-{boundary}-{assignment}"
                h = hashlib.sha256(key.encode()).hexdigest()
                rows.append({"record_id": key, "split": split, "source_seed": seed,
                             "source_trajectory": str(seed), "snapshot_identity": f"{seed}-{boundary}",
                             "descendant_identity": key, "boundary": boundary, "assignment": assignment,
                             "native_image": key + ".png", "native_image_sha256": h, "decoded_rgb_sha256": h,
                             "progress_target": boundary, "physical_validity": truth, "eligible_phase": boundary,
                             "completed_ids": [1, 7, 2] if boundary == 3 else [1, 7, 2, 3, 4]})
    return rows


class PureModelContracts(unittest.TestCase):
    def test_scientific_unsealed_data_rejected(self):
        with self.assertRaises(PermissionError):
            d.validate_data_seal({}, {}, stage="train_validation", protocol_sha256="a"*64, manifest_sha256="b"*64)

    def test_scientific_data_seal_exact_stage_and_hash(self):
        manifest = {"partition": "train_validation", "protocol_sha256": "a"*64, "sealed_outcomes_read": False,
                    "model_inference_calls": 0, "source_file_bindings": [{"source_seed": 14001}]}
        audit = {"schema": "mise.D.data-seal.audit.v1", "purpose": "SCIENTIFIC", "stage": "train_validation",
                 "status": "PASS_FIXED_ASSIGNMENT_INTEGRITY", "protocol_sha256": "a"*64,
                 "all_assigned_slots_accounted": True, "sealed_outcomes_read": False, "cross_split_identity_collisions": 0,
                 "manifest": {"path": "data/reviewer_round2_experiment_d_v1/manifests/train_validation/records.json", "sha256": "b"*64}}
        self.assertTrue(d.validate_data_seal(manifest, audit, stage="train_validation", protocol_sha256="a"*64, manifest_sha256="b"*64))
        with self.assertRaises(PermissionError):
            d.validate_data_seal(manifest, audit, stage="final_test", protocol_sha256="a"*64, manifest_sha256="b"*64)

    def registry_fixture(self):
        return [{"cell": cell, "fit_seed": seed, "purpose": "SCIENTIFIC", "selected_epoch": 2,
                 "checkpoint_selection": d.SELECTION_D1 if cell in d.CELLS else d.SELECTION_D2,
                 "checkpoint_sha256": "a" * 64, "training_provenance_sha256": "b" * 64,
                 "data_binding": {"manifest_sha256": "c" * 64 if cell in d.CELLS else d.ORIGINAL_RECORDS_SHA256,
                                  "common_record_ids_sha256": "d" * 64, "record_ids_sha256": "e" * 64}}
                for cell in (*d.CELLS, "D2_augmented") for seed in d.FIT_SEEDS]

    def test_registry_requires_exact25(self):
        rows = self.registry_fixture()
        self.assertEqual(len(d.validate_registry_entries(rows)), 25)
        with self.assertRaises(ValueError): d.validate_registry_entries(rows[:-1])

    def test_registry_no_best_seed_duplicate(self):
        rows = self.registry_fixture(); rows[-1] = copy.deepcopy(rows[-2])
        with self.assertRaises(ValueError): d.validate_registry_entries(rows)

    def test_registry_common_population_binding(self):
        rows = self.registry_fixture(); rows[0]["data_binding"]["common_record_ids_sha256"] = "f" * 64
        with self.assertRaises(ValueError): d.validate_registry_entries(rows)

    def test_registry_commissioning_fit_rejected(self):
        rows = self.registry_fixture(); rows[0]["purpose"] = "NON_STUDY_COMMISSIONING"
        with self.assertRaises(ValueError): d.validate_registry_entries(rows)

    def test_registry_selection_rule_fixed(self):
        rows = self.registry_fixture(); rows[0]["checkpoint_selection"] = "best_test"
        with self.assertRaises(ValueError): d.validate_registry_entries(rows)

    def test_augmentation_draw_deterministic(self):
        self.assertEqual(d.augmentation_draw(42, 1, "a" * 64), d.augmentation_draw(42, 1, "a" * 64))

    def test_p1_v1_same_draw_and_d2_text_independence(self):
        # There is deliberately no cell/command argument in the policy key.
        draws = [d.augmentation_draw(123, 8, "b" * 64) for _ in ("P1", "V1", "full", "matching", "blocked")]
        self.assertTrue(all(x == draws[0] for x in draws))

    def test_augmentation_does_not_consume_global_random(self):
        random.seed(52); before = random.getstate()
        d.augmentation_draw(42, 3, "c" * 64)
        self.assertEqual(before, random.getstate())

    def test_augmentation_bounds_and_permutation(self):
        for seed in d.FIT_SEEDS:
            for epoch in range(1, 13):
                a = d.augmentation_draw(seed, epoch, "f" * 64)
                self.assertEqual(set(a["order"]), {"brightness", "contrast", "saturation"})
                for key, lo, hi in (("brightness", .8, 1.2), ("contrast", .7, 1.3), ("saturation", .8, 1.2)):
                    self.assertTrue(lo <= a["factors"][key] <= hi)

    def test_augmentation_rejects_unsealed_identity(self):
        with self.assertRaises(ValueError): d.augmentation_draw(42, 1, "image.jpg")
        with self.assertRaises(ValueError): d.augmentation_draw(42, 13, "a" * 64)

    def test_named_streams_distinct(self):
        values = {d.stream_seed(42, x) for x in ("shared", "head-P", "head-V", "dropout", "batch-train")}
        self.assertEqual(len(values), 5)

    def test_cpu_initialization_does_not_seed_unforked_cuda_generators(self):
        import inspect
        self.assertNotIn("torch.manual_seed(", inspect.getsource(d.build_d1_panel))
        self.assertIn("torch.default_generator.manual_seed(", inspect.getsource(d.build_d1_panel))
        self.assertNotIn("torch.manual_seed(", inspect.getsource(d.DropoutStream))
        self.assertIn("torch.cuda.default_generators[self.devices[0]]", inspect.getsource(d.DropoutStream))

    def test_fixed_panel_enforced(self):
        with self.assertRaises(ValueError): d.stream_seed(1, "shared")

    def test_valid_boundary_manifest(self):
        rows, excluded = d.validate_boundary_records(fixtures(), training=True)
        self.assertEqual(len(rows), 8); self.assertEqual(excluded, [])

    def test_invalid_does_not_become_WAIT(self):
        rows = fixtures(); rows[1]["progress_target"] = 0
        with self.assertRaises(ValueError): d.validate_boundary_records(rows, training=True)

    def test_progress_targets_both_required(self):
        rows = [r for r in fixtures() if r["boundary"] == 3]
        with self.assertRaises(ValueError): d.validate_boundary_records(rows, training=True)

    def test_validity_targets_both_required(self):
        rows = fixtures()
        for row in rows: row["physical_validity"] = "VALID"
        with self.assertRaises(ValueError): d.validate_boundary_records(rows, training=True)

    def test_indeterminate_common_mask(self):
        rows = fixtures(); rows[0]["physical_validity"] = "INDETERMINATE"
        kept, excluded = d.validate_boundary_records(rows, training=True)
        self.assertEqual(excluded, [rows[0]["record_id"]]); self.assertEqual(len(kept), 7)

    def test_missing_slots_excluded_without_image_or_truth_invention(self):
        rows = fixtures()
        missing = {k: rows[0][k] for k in ("record_id", "source_seed", "split", "boundary", "assignment")}
        missing["generation_status"] = "TECHNICAL_MISSING"
        rows[0] = missing
        kept, excluded = d.validate_boundary_records(rows, training=True)
        self.assertEqual(len(kept), 7); self.assertEqual(excluded, [missing["record_id"]])

    def test_boundary_unreached_accounting_has_no_prediction(self):
        rows = fixtures()
        rows[0] = {**{k: rows[0][k] for k in ("record_id", "source_seed", "split", "boundary", "assignment")}, "generation_status": "BOUNDARY_UNREACHED"}
        kept, excluded = d.validate_boundary_records(rows)
        self.assertEqual(len(kept), 7); self.assertEqual(len(excluded), 1)

    def test_integrity_failure_globally_blocks(self):
        rows = fixtures(); rows[0]["generation_status"] = "INTEGRITY_FAILURE"
        with self.assertRaises(RuntimeError): d.validate_boundary_records(rows)

    def test_assigned_not_terminal_blocks(self):
        rows = fixtures(); rows[0]["generation_status"] = "ASSIGNED"
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_test_rows_forbidden_to_training(self):
        rows = fixtures(); rows[0]["split"] = "final_test"
        with self.assertRaises(ValueError): d.validate_boundary_records(rows, training=True)

    def test_continuation_payload_forbidden(self):
        rows = fixtures(); rows[0]["eventual_task_success"] = True
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_cross_split_hash_overlap(self):
        rows = fixtures(); rows[4]["decoded_rgb_sha256"] = rows[0]["decoded_rgb_sha256"]
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_cross_split_source_overlap(self):
        rows = fixtures(); rows[4]["source_seed"] = rows[0]["source_seed"]
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_duplicate_descendant(self):
        rows = fixtures(); rows[1]["descendant_identity"] = rows[0]["descendant_identity"]
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_commission_forbids_scientific_capacity(self):
        rows = fixtures(); rows[0]["source_seed"] = 14181
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_scientific_split_allocation(self):
        rows = fixtures()
        for row in rows:
            row["source_seed"] = 14001 if row["split"] == "train" else 14101
        d.validate_boundary_records(rows, training=True, scientific=True)
        rows[0]["source_seed"] = 14131
        with self.assertRaises(ValueError): d.validate_boundary_records(rows, scientific=True)

    def test_canonical_command(self):
        rows = fixtures(); rows[0]["command"] = "Do something else"
        with self.assertRaises(ValueError): d.validate_boundary_records(rows)

    def test_clean_six_routes(self):
        completed = ([], [1, 7], [1, 7, 2], [1, 7, 2, 3], [1, 7, 2, 3, 4], [1, 7, 2, 3, 4, 5])
        routes = [d.progress_authorization(p, i+1, completed[i])["route"] for i, p in enumerate((1, 1, 2, 3, 5, 5))]
        self.assertEqual(routes, ["eligible_phase", "completed_phase_progress", "completed_phase_progress", "completed_phase_progress", "eligible_phase", "completed_phase_progress"])

    def test_WAIT_illegal_rejects(self):
        self.assertFalse(d.progress_authorization(0, 3, [1, 7, 2])["accepted"])
        self.assertFalse(d.progress_authorization(6, 3, [1, 7, 2])["accepted"])

    def test_binary_routes_not_invented(self):
        r = d.readout(0, "V0", 3, [1, 7, 2])
        self.assertFalse(r["accepted"]); self.assertIsNone(r["predicted_phase"])
        self.assertEqual(r["route"], "NOT_APPLICABLE")
        self.assertTrue(d.readout(1, "V1", 5, [1, 7, 2, 3, 4])["accepted"])

    def test_checkpoint_selection_earliest_ties(self):
        self.assertTrue(d.select_checkpoint(.5, .6, family="d1"))
        self.assertFalse(d.select_checkpoint(.5, .5, family="d1"))
        self.assertTrue(d.select_checkpoint(.9, .8, family="d2"))
        self.assertFalse(d.select_checkpoint(.9, .9, family="d2"))

    def test_nonfinite_selection_rejected(self):
        with self.assertRaises(ValueError): d.select_checkpoint(float("nan"), .2, family="d1")

    def test_contrast_grid_exact(self):
        self.assertEqual(d.CONTRAST_GRID, (1., .8, .5, .375, .25))

    def test_synthetic_pixel_pipeline_shape_and_dtype(self):
        import numpy as np
        from PIL import Image
        im = Image.fromarray(np.full((256, 256, 3), 120, dtype=np.uint8))
        values = d.preprocess(im)
        self.assertEqual(values.shape, (3, 128, 128)); self.assertEqual(values.dtype, np.float32)

    def test_synthetic_pixel_matched_draw_identical(self):
        import numpy as np
        from PIL import Image
        im = Image.fromarray(np.arange(256*256*3, dtype=np.uint8).reshape(256, 256, 3))
        a = d.augmentation_draw(42, 1, d.decoded_hash(im))
        self.assertTrue(np.array_equal(d.preprocess(im, augment=a), d.preprocess(im, augment=copy.deepcopy(a))))

    def test_geometry_and_combined_test_train_rejected(self):
        from PIL import Image
        with self.assertRaises(ValueError): d.preprocess(Image.new("RGB", (128, 128)))
        with self.assertRaises(ValueError): d.preprocess(Image.new("RGB", (256, 256)), contrast=.3)
        with self.assertRaises(ValueError): d.preprocess(Image.new("RGB", (256, 256)), augment={"apply": False}, contrast=.5)

    def test_missing_permit_blocks_before_Torch(self):
        with self.assertRaises(PermissionError): d.build_d1_panel(None, 42, "/nonexistent")

    def test_train_script_import_does_not_import_Torch(self):
        import subprocess
        result = subprocess.run([sys.executable, "-B", "-c", "import sys; import mise.learning.reviewer_round2_d_models; assert 'torch' not in sys.modules; assert 'mujoco' not in sys.modules"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_scientific_cli_blocks_before_data_and_torch(self):
        import subprocess
        script = """
import runpy,sys
sys.argv = ARGS
try:
 runpy.run_path(sys.argv[0], run_name='__main__')
except PermissionError:
 assert 'torch' not in sys.modules
 assert 'mujoco' not in sys.modules
else:
 raise AssertionError('Scientific draft unexpectedly authorized execution')
"""
        common = ["--protocol", "eval/research/reviewer_round2_experiment_d_protocol_draft.yaml", "--mode", "scientific",
                  "--manifest", "DOES_NOT_EXIST", "--output", "artifacts/models/reviewer_round2_experiment_d_v1/FORBIDDEN"]
        cases = [
            ["scripts/train_reviewer_round2_d1.py", *common, "--pretrained-weights", "DOES_NOT_EXIST", "--cell", "P0", "--fit-seed", "42"],
            ["scripts/train_reviewer_round2_d2_augmented.py", *common, "--pretrained-weights", "DOES_NOT_EXIST", "--fit-seed", "42"],
            ["scripts/infer_reviewer_round2_d_boundary.py", *common, "--checkpoint", "DOES_NOT_EXIST", "--checkpoint-sha256", "a"*64],
        ]
        for args in cases:
            with self.subTest(script=args[0]):
                result = subprocess.run([sys.executable, "-B", "-c", script.replace("ARGS", repr(args))], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
