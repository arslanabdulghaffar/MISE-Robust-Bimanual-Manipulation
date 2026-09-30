"""Pure panel-accounting/guard tests: no Torch import, GPU, model or simulator."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import useful_veto_image_only_panel_common as common
import run_useful_veto_image_only_panel as launcher
import evaluate_useful_veto_image_only_panel as evaluator


def fixture_gate():
    sources = {path: "frozen" for path in ("scripts/train_useful_veto_image_only.py",
        "src/mise/learning/useful_veto_image_only.py", "docs/research/useful-veto-comparator-design.md")}
    return {"authorization": SimpleNamespace(protocol_sha256="authorized"),
        "environment": {"python": "py", "numpy": "np", "torch": "torch", "torchvision": "tv",
            "cuda_runtime": "cuda", "device_name": "H100", "device": "cuda"},
        "binding": {"source_sha256": sources}, "verified_HEAD": "f"*40}


def fixture_document(seed=42):
    gate = fixture_gate()
    matrix = [[count if i == j else 0 for j in range(6)] for i, count in enumerate(common.frozen.VALIDATION_COUNTS)]
    validation = {"accuracy": 1.0, "macro_recall": 1.0, "total": 707,
        "per_class_recall": {str(i): 1.0 for i in range(1, 7)},
        "confusion_rows_true_columns_predicted_phases_1to6": matrix}
    provenance = {"fit_seed": seed, "protocol_sha256": "authorized", "recipe": common.frozen.RECIPE,
        "mapping_sha256": common.frozen.MAPPING_SHA256, "pretrained_sha256": common.frozen.PRETRAINED_SHA256,
        "records_sha256": common.frozen.RECORDS_SHA256, "metadata_sha256_provenance_only": common.frozen.METADATA_SHA256,
        "source_manifest_sha256": common.frozen.MANIFEST_SHA256, "parameter_count": common.frozen.EXPECTED_PARAMETERS,
        "train_images": 2794, "validation_images": 707, "train_generator_seed": seed, "validation_generator_seed": seed+1,
        "deterministic_algorithms": True, "cudnn_deterministic": True, "cudnn_benchmark": False,
        "no_test_images_loaded_or_evaluated": True, "source_sha256": gate["binding"]["source_sha256"],
        "python": "py", "numpy": "np", "torch": "torch", "torchvision": "tv", "cuda": "cuda", "gpu": "H100",
        "device": "cuda", "local_training_HEAD": "f"*40}
    return {"status": "complete", "optimizer_updates": 264, "test_evaluation_performed": False,
        "provenance": provenance, "epochs": [{"epoch": epoch, "optimizer_updates": epoch*22,
            "train_loss": 0.5, "validation": copy.deepcopy(validation)} for epoch in range(1, 13)],
        "best_epoch": 1, "best_validation_macro_recall": 1.0, "selected_epoch_checkpoint": "checkpoint_epoch_01.pt",
        "checkpoint_sha256": common.digest(b"synthetic checkpoint bytes, not tensors"), "training_wall_seconds": 10.0}


class PanelContracts(unittest.TestCase):
    def test_imports_do_not_load_torch_or_simulator(self):
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
            for name in ("useful_veto_image_only_panel_common", "run_useful_veto_image_only_panel", "evaluate_useful_veto_image_only_panel"):
                spec = importlib.util.spec_from_file_location("safe_"+name, ROOT / "scripts" / (name+".py"))
                spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_frozen_disabled_protocol_blocks_before_preflight_or_torch(self):
        args = SimpleNamespace(protocol=ROOT / "eval/research/useful_veto_protocol_v1.yaml")
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None}), \
             mock.patch.object(common.preflight, "authorize_preflight") as next_guard:
            with self.assertRaises(PermissionError):
                common.verify_gate(args, operation="training", acknowledged=True)
            next_guard.assert_not_called()

    def test_failed_incomplete_or_unbound_preflight_cannot_authorize(self):
        for report in ({"passed": False}, {"schema_version": common.preflight.SCHEMA, "passed": True, "status": "failed"},
                       {"schema_version": common.preflight.SCHEMA, "passed": True, "status": "complete", "authorization_sha256": "wrong"}):
            with self.subTest(report=report), self.assertRaises((PermissionError, ValueError)):
                common.validate_preflight_report(report, "authorized")

    def test_exact_committed_bytes_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "config.json"
            path.write_bytes(b"frozen")
            with mock.patch.object(common, "ROOT", root), \
                 mock.patch.object(common.subprocess, "check_output", side_effect=["f"*40+"\n", b"frozen"]):
                head, hashes = common.committed_hashes([path])
                self.assertEqual(head, "f"*40)
                self.assertEqual(hashes["config.json"], common.digest(b"frozen"))
            with mock.patch.object(common, "ROOT", root), \
                 mock.patch.object(common.subprocess, "check_output", side_effect=["f"*40+"\n", b"changed"]):
                with self.assertRaises(ValueError):
                    common.committed_hashes([path])

    def test_full_recipe_and_earliest_strict_best_selection(self):
        document = fixture_document()
        self.assertEqual(common.validate_fit_document(document, 42, fixture_gate()), [1])
        for key, value in (("best_epoch", 12), ("optimizer_updates", 263), ("test_evaluation_performed", True), ("status", "failed")):
            broken = copy.deepcopy(document); broken[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                common.validate_fit_document(broken, 42, fixture_gate())
        for change in ("count", "source", "environment", "epochs"):
            broken = copy.deepcopy(document)
            if change == "count": broken["epochs"][0]["validation"]["confusion_rows_true_columns_predicted_phases_1to6"][0][0] -= 1
            if change == "source": broken["provenance"]["source_sha256"] = {}
            if change == "environment": broken["provenance"]["gpu"] = "different"
            if change == "epochs": broken["epochs"] = broken["epochs"][:-1]
            with self.subTest(change=change), self.assertRaises(ValueError):
                common.validate_fit_document(broken, 42, fixture_gate())

    def test_complete_fit_hashes_plans_epochs_and_partial_stop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fit = root / "models/seed_42"
            fit.mkdir(parents=True)
            with mock.patch.object(common, "ROOT", root), \
                 mock.patch.object(common, "committed_hashes", return_value=("f"*40, fixture_gate()["binding"]["source_sha256"])) as historical:
                with self.assertRaises(ValueError):
                    common.verify_fit(42, fixture_gate(), root=root / "models")
                doc = fixture_document()
                common.write_new(fit / "training_provenance.json", doc)
                common.write_new(fit / "training_plan.json", {key: value for key, value in doc["provenance"].items() if key != "parameter_count"})
                for row in doc["epochs"]:
                    common.write_new(fit / f"epoch_{row['epoch']:02d}.json", row)
                for name in ("checkpoint.pt", "checkpoint_epoch_01.pt"):
                    (fit / name).write_bytes(b"synthetic checkpoint bytes, not tensors")
                result = common.verify_fit(42, fixture_gate(), root=root / "models")
                self.assertEqual(result["best_epoch"], 1)
                self.assertEqual(result["sha256"], doc["checkpoint_sha256"])
                historical.assert_called_once_with(
                    [root / path for path in fixture_gate()["binding"]["source_sha256"]], "f"*40)
                (fit / "checkpoint.pt").write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    common.verify_fit(42, fixture_gate(), root=root / "models")

    def test_every_completed_fit_requires_exact_historical_commit_binding(self):
        # Stop at the commit check, before any checkpoint, epoch or GPU access.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fit = root / "models/seed_42"
            fit.mkdir(parents=True)
            document = fixture_document()
            common.write_new(fit / "training_provenance.json", document)
            for returned in (("e"*40, fixture_gate()["binding"]["source_sha256"]), ("f"*40, {})):
                with self.subTest(returned=returned), mock.patch.object(common, "ROOT", root), \
                     mock.patch.object(common, "committed_hashes", return_value=returned) as historical:
                    with self.assertRaisesRegex(ValueError, "Recorded training commit"):
                        common.verify_fit(42, fixture_gate(), root=root / "models")
                    historical.assert_called_once()
            with mock.patch.object(common, "ROOT", root), \
                 mock.patch.object(common, "committed_hashes", side_effect=ValueError("uncommitted historical source")):
                with self.assertRaisesRegex(ValueError, "uncommitted historical source"):
                    common.verify_fit(42, fixture_gate(), root=root / "models")
            for invalid in ("HEAD", None, "f"*39):
                changed = copy.deepcopy(document)
                changed["provenance"]["local_training_HEAD"] = invalid
                with mock.patch.object(common, "ROOT", root), \
                     mock.patch.object(common, "read", return_value=changed), \
                     mock.patch.object(common, "committed_hashes") as historical:
                    with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "exact local training commit"):
                        common.verify_fit(42, fixture_gate(), root=root / "models")
                    historical.assert_not_called()

    def test_late_partial_fit_blocks_all_earlier_missing_fits(self):
        args = SimpleNamespace(acknowledge_authorized_training=True)
        with mock.patch.object(common, "verify_gate", return_value=fixture_gate()), \
             mock.patch.object(common, "verify_fit", side_effect=[None, None, None, None, ValueError("partial seed 7777")]), \
             mock.patch.object(common, "verify_live_environment") as hardware, \
             mock.patch.object(launcher.subprocess, "run") as fit:
            with self.assertRaises(ValueError): launcher.run(args)
            hardware.assert_not_called(); fit.assert_not_called()

    def test_complete_sealed_panel_skips_without_gpu_or_fit(self):
        with tempfile.TemporaryDirectory() as directory:
            panel = Path(directory) / "panel.json"; panel.write_text("{}")
            args = SimpleNamespace(acknowledge_authorized_training=True, panel=panel)
            with mock.patch.object(common, "verify_gate", return_value=fixture_gate()), \
                 mock.patch.object(common, "verify_fit", return_value={"complete": True}), \
                 mock.patch.object(common, "verify_panel") as verify, \
                 mock.patch.object(common, "verify_live_environment") as hardware, \
                 mock.patch.object(launcher.subprocess, "run") as fit:
                self.assertEqual(launcher.run(args), 0)
                verify.assert_called_once(); hardware.assert_not_called(); fit.assert_not_called()

    def test_all_five_panel_required_before_heldout_or_gpu(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(output=Path(directory) / "new.json", panel=Path(directory) / "panel.json", acknowledge_held_out_evaluation=True)
            args.panel.write_text("{}")
            with mock.patch.object(common, "verify_gate", return_value=fixture_gate()), \
                 mock.patch.object(common, "verify_fit", return_value=None), \
                 mock.patch.object(common, "verify_live_environment") as hardware:
                with self.assertRaises(ValueError): evaluator.evaluate(args)
                hardware.assert_not_called()

    def test_phase_metrics_and_trajectory_units(self):
        rows = [{"chosen_image_only_target": phase, "source_trajectory": trajectory, "source_seed": seed}
                for phase, trajectory, seed in ((1, "a", 1), (2, "a", 1), (2, "b", 2), (6, "b", 2))]
        result = evaluator.summarize_predictions(rows, [1, 1, 2, 6])
        self.assertEqual(result["unique_image_metrics"]["accuracy"], .75)
        self.assertAlmostEqual(result["unique_image_metrics"]["macro_recall"], 2.5/6)
        self.assertEqual(set(result["per_trajectory"]), {"a", "b"})
        self.assertEqual(result["per_trajectory"]["a"]["total"], 2)
        self.assertEqual(result["per_trajectory"]["b"]["accuracy"], 1)
        for predictions in ([1, 1, 2], [0, 1, 2, 6]):
            with self.assertRaises(ValueError): evaluator.summarize_predictions(rows, predictions)


if __name__ == "__main__":
    unittest.main()
