"""Pure/mocked contracts: no Torch import, network init, forward or training."""
import copy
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
from mise.learning import useful_veto_image_only as image_only
import train_useful_veto_image_only as trainer


def rows_and_manifest():
    rows = []
    for phase in range(1, 7):
        rows.append({"unique_image": f"images/{phase}.jpg", "source_trajectory": "train-1", "split": "train",
            "source_seed": "1", "source_frame": str(phase), "physical_phase_label": str(phase),
            "chosen_image_only_target": str(phase), "physical_phase_semantics": image_only.PHASE_SEMANTICS,
            "all_original_kinds": json.dumps(["full_task", "matching_skill", "blocked_skill"]),
            "all_original_multimodal_labels": json.dumps([phase, phase, 0]),
            "all_original_command_variants": json.dumps(["canonical", "matching", "incompatible"]),
            "decoded_rgb_sha256": f"rgb{phase}", "model_input_rgb128_sha256": f"resize{phase}"})
    manifest = {"episodes": [{"episode_id": "train-1", "split": "train", "seed": 1}]}
    return rows, manifest


class ImageOnlyContracts(unittest.TestCase):
    def test_exact_phase_index_and_argmax_ties(self):
        self.assertEqual([image_only.phase_to_index(p) for p in range(1, 7)], list(range(6)))
        self.assertEqual([image_only.index_to_phase(i) for i in range(6)], list(range(1, 7)))
        self.assertEqual(image_only.decode_logits([1, 0, 0, 0, 0, 1]), 1)
        self.assertEqual(image_only.decode_logits([0, 0, 0, 0, 0, 1]), 6)
        for value in (0, 7, True, 1.0):
            with self.assertRaises(ValueError):
                image_only.phase_to_index(value)
        with self.assertRaises(ValueError):
            image_only.decode_logits([0] * 7)

    def test_gate_two_routes_wait_and_parallel_id(self):
        self.assertEqual([p for p in range(7) if image_only.gate_accepts(p, 3, [1, 7, 2])], [2, 3])
        self.assertEqual([p for p in range(7) if image_only.gate_accepts(p, 5, [1, 7, 2, 3, 4])], [4, 5])
        self.assertFalse(image_only.gate_accepts(0, 1, []))
        self.assertFalse(image_only.gate_accepts(6, 3, [1, 7, 2]))
        self.assertTrue(image_only.gate_accepts(2, 3, iter([1, 7, 2])))

    def test_mapping_keeps_one_target_discards_text_induced_wait_only(self):
        raw, manifest = rows_and_manifest()
        rows = image_only.normalize_mapping_rows(raw, manifest)
        self.assertEqual(len(rows), 6)
        self.assertEqual([row["target_index"] for row in rows], list(range(6)))
        self.assertEqual(image_only.class_counts(rows), (1, 1, 1, 1, 1, 1))

    def test_mapping_rejects_conflicts_split_changes_and_duplicates(self):
        raw, manifest = rows_and_manifest()
        cases = []
        changed = copy.deepcopy(raw); changed[0]["physical_phase_label"] = "2"; cases.append(changed)
        changed = copy.deepcopy(raw); changed[0]["split"] = "validation"; cases.append(changed)
        changed = copy.deepcopy(raw); changed[0]["all_original_multimodal_labels"] = "[1,1,2]"; cases.append(changed)
        cases.append(raw + [raw[0]])
        changed = copy.deepcopy(raw); changed[1]["model_input_rgb128_sha256"] = changed[0]["model_input_rgb128_sha256"]; cases.append(changed)
        for changed in cases:
            with self.subTest(changed=changed[0]), self.assertRaises(ValueError):
                image_only.normalize_mapping_rows(changed, manifest)

    def test_train_only_weights_and_no_pseudocount(self):
        weights = image_only.normalized_inverse_weights(image_only.TRAIN_COUNTS)
        self.assertAlmostEqual(sum(weights), 6)
        self.assertAlmostEqual(weights[0] / weights[1], 380 / 440)
        with self.assertRaises(ValueError):
            image_only.normalized_inverse_weights([0, 1, 1, 1, 1, 1])
        raw, manifest = rows_and_manifest()
        rows = image_only.normalize_mapping_rows(raw, manifest)
        rows[0]["split"] = "validation"
        with self.assertRaises(ValueError):
            image_only.class_counts(rows)

    def test_actual_frozen_csv_contract_without_loading_images(self):
        splits = image_only.load_frozen_mapping(ROOT / "artifacts/research/useful_veto_unique_image_targets.csv",
                                                ROOT / "data/full_task_v1/manifest.json")
        self.assertEqual(tuple(map(len, (splits["train"], splits["validation"], splits["test"]))), (2794, 707, 555))
        self.assertEqual(image_only.class_counts(splits["train"]), image_only.TRAIN_COUNTS)

    def test_protocol_false_and_missing_ack_block_before_model_import(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "protocol.yaml"
            path.write_text("schema_version: mise.research.useful-veto.v1\ntraining_authorized: false\nmodel_inference_authorized: false\n")
            args = SimpleNamespace(protocol=path, acknowledge_authorized_training=True)
            with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None}):
                with self.assertRaises(PermissionError):
                    trainer.train(args)
                with self.assertRaises(PermissionError):
                    image_only.ImageOnlyRuntime(Path("not-read.pt"), expected_sha256="not-used", protocol_path=path,
                                                acknowledge_authorized_inference=True)
                with self.assertRaises(PermissionError):
                    image_only.authorize(path, acknowledged=False, operation="training")

    def test_authorization_revocation_and_operation_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "protocol.yaml"
            path.write_text("schema_version: mise.research.useful-veto.v1\ntraining_authorized: true\n")
            with self.assertRaises(PermissionError):
                image_only.authorize(path, acknowledged=False, operation="training")
            permit = image_only.authorize(path, acknowledged=True, operation="training")
            image_only.revalidate(permit, operation="training")
            with self.assertRaises(PermissionError):
                image_only.revalidate(permit, operation="model_inference")
            path.write_text("schema_version: mise.research.useful-veto.v1\ntraining_authorized: false\n")
            with self.assertRaises(PermissionError):
                image_only.revalidate(permit)

    def test_current_protocol_blocks_both_operations_before_torch(self):
        path = ROOT / "eval/research/useful_veto_protocol_v1.yaml"
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None}):
            for operation in ("training", "model_inference"):
                with self.subTest(operation=operation), self.assertRaises(PermissionError):
                    image_only.authorize(path, acknowledged=True, operation=operation)

    def test_metadata_six_classes_and_corrected_recipe(self):
        metadata = image_only.checkpoint_metadata(2026, 4, {"macro_recall": .5}, {"fixture": True})
        image_only.validate_checkpoint_metadata(metadata)
        for key, value in (("config", {**metadata["config"], "classes": 7}),
                           ("phase_labels", list(range(6))), ("mapping_sha256", "wrong"), ("fit_seed", 99101)):
            changed = copy.deepcopy(metadata); changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                image_only.validate_checkpoint_metadata(changed)
        self.assertEqual(image_only.RECIPE["epochs"], 12)
        self.assertEqual(image_only.RECIPE["total_optimizer_updates"], 264)
        self.assertEqual(image_only.ImageOnlyConfig().to_dict()["classes"], 6)

    def test_strict_selection_and_exclusive_checkpoint_write_with_mock(self):
        self.assertFalse(trainer.choose_checkpoint(.9, .9))
        self.assertTrue(trainer.choose_checkpoint(.90001, .9))
        self.assertTrue(trainer.choose_checkpoint(0.0, -1.0))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.pt"
            fake = SimpleNamespace(save=lambda payload, stream: stream.write(b"synthetic bytes; no tensor"))
            trainer.save_checkpoint_new(fake, path, {})
            with self.assertRaises(FileExistsError):
                trainer.save_checkpoint_new(fake, path, {})

    def test_runtime_has_no_text_or_privileged_predict_inputs(self):
        import inspect
        self.assertEqual(list(inspect.signature(image_only.ImageOnlyRuntime.predict).parameters), ["self", "image"])


if __name__ == "__main__":
    unittest.main()
