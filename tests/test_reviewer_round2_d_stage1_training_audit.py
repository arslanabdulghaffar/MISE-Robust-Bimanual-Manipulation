"""Pure synthetic accounting tests: no Torch, models, data or simulator."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from mise import reviewer_round2_d_stage1_training_audit as audit


def history(cell="P0"):
    scores = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1, 1]
    if cell == "D2_augmented":
        scores = [.1, .2, .2, .3, .3, .3, .4, .4, .4, .4, .4, .4]
    metric = "macro_recall" if cell == "D2_augmented" else "mean_unweighted_cross_entropy"
    return [{"epoch": i + 1, "validation": {metric: score}} for i, score in enumerate(scores)]


class Selection(unittest.TestCase):
    def test_p_strict_improvements(self):
        self.assertEqual(audit.improvement_epochs(history(), "P0"), [1, 2, 4, 7])

    def test_v_strict_improvements(self):
        self.assertEqual(audit.improvement_epochs(history(), "V1"), [1, 2, 4, 7])

    def test_d2_strict_improvements(self):
        self.assertEqual(audit.improvement_epochs(history("D2_augmented"), "D2_augmented"), [1, 2, 4, 7])

    def test_incomplete_epochs_stop(self):
        with self.assertRaises(ValueError):
            audit.improvement_epochs(history()[:11], "P0")

    def test_nonfinite_stop(self):
        rows = history(); rows[2]["validation"]["mean_unweighted_cross_entropy"] = float("nan")
        with self.assertRaises(ValueError):
            audit.improvement_epochs(rows, "P0")

    def test_unknown_fit_stop(self):
        for cell, seed in (("P9", 42), ("P0", 43)):
            with self.assertRaises(PermissionError):
                audit.expected_fit_files(cell, seed, history())

    def test_no_extra_checkpoint_opportunity(self):
        files = audit.expected_fit_files("P0", 42, history())
        self.assertEqual(len(files), 19)
        self.assertFalse(any("epoch_03.pt" in name for name in files))


class Namespace(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.row = {"cell": "P0", "fit_seed": 42, "epochs_recorded": history()}

    def populate(self):
        for name in audit.expected_fit_files("P0", 42, history()):
            path = self.root / name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic-not-a-checkpoint")

    def test_absent_empty_prefix(self):
        self.assertEqual(audit.validate_model_namespace([], root=self.root)["file_count"], 0)

    def test_empty_root_empty_prefix(self):
        (self.root / audit.MODEL_ROOT).mkdir(parents=True)
        self.assertEqual(audit.validate_model_namespace([], root=self.root)["file_count"], 0)

    def test_complete_prefix(self):
        self.populate()
        result = audit.validate_model_namespace([self.row], root=self.root)
        self.assertEqual(result["scientific_fit_count"], 1)
        self.assertEqual(result["file_count"], 19)

    def test_missing_namespace(self):
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_extra_file(self):
        self.populate(); (self.root / audit.MODEL_ROOT / "extra.pt").write_bytes(b"not-model")
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_extra_empty_fit_directory(self):
        self.populate(); (self.root / audit.MODEL_ROOT / "d1/P1/seed_42").mkdir(parents=True)
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_extra_checkpoint(self):
        self.populate()
        (self.root / audit.MODEL_ROOT / "d1/P0/seed_42/checkpoint_epoch_03.pt").write_bytes(b"extra")
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_wrong_fit_order(self):
        row = copy.deepcopy(self.row); row["cell"] = "P1"
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([row], root=self.root)

    def test_partial_registry(self):
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root, registry=True)

    def test_no_early_registry(self):
        self.populate(); (self.root / audit.MODEL_ROOT / "model_selection_registry.json").write_text("{}")
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_alias(self):
        self.populate(); (self.root / audit.MODEL_ROOT / "alias").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)

    def test_missing_epoch(self):
        self.populate(); (self.root / audit.MODEL_ROOT / "d1/P0/seed_42/epoch_12.json").unlink()
        with self.assertRaises(PermissionError):
            audit.validate_model_namespace([self.row], root=self.root)


if __name__ == "__main__":
    unittest.main()
