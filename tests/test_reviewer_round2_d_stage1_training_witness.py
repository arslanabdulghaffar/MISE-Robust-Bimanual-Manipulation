"""Pure metadata/OS-process tests; no Torch, networks, images or simulator."""
import copy
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import random
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_training_witness as witness
from mise.reviewer_round2_d_stage1_ledger import read_bound, write_new


def initialization():
    hashes = {}
    for cell in witness.CELLS:
        hashes[cell] = {"backbone.weight": "a" * 64,
                       "fusion.4.weight": ("b" if cell.startswith("P") else "c") * 64,
                       "fusion.4.bias": ("d" if cell.startswith("P") else "e") * 64}
    return {"shared_equal": True, "within_target_heads_equal": True, "tensor_hashes": hashes,
            "parameter_counts": {"P0": 11415623, "P1": 11415623, "V0": 11414338, "V1": 11414338}}


def rows(split, *, d2=False):
    return [{"record_id": split + str(index), "split": split,
             "decoded_rgb_sha256": ("a" if split == "train" else "b") * 64,
             "native_image_sha256": ("c" if split == "train" else "d") * 64,
             "command": ("command " + str(index)) if d2 else "Set the table.",
             "physical_validity": "VALID" if index == 0 else "INVALID",
             "generation_status": "GENERATED"} for index in range(2)]


def fake_module(*, d2=False, fork_workers=False, bad_draw=False, wrong_init=False):
    module = types.ModuleType("mise._synthetic_observer_test")
    module.output_objects = []
    module.panels_built = 0
    module.validation_calls = 0

    def draw(seed, epoch, identity):
        result = {"apply": True, "factors": {"brightness": 1.0, "contrast": 1.0, "saturation": 1.0},
                  "order": ["contrast", "brightness", "saturation"]}
        if bad_draw:
            result["factors"]["brightness"] = 2.0
        return result

    def panel(*unused, **kwargs):
        module.panels_built += 1
        value = initialization()
        if wrong_init:
            value["tensor_hashes"]["P1"]["backbone.weight"] = "f" * 64
        result = (object(), value)
        module.last_panel_result = result
        return result

    class Dataset:
        def __init__(self, values, cell, seed, *, training):
            self.rows, self.cell, self.seed, self.training = values, cell, seed, training
            self.epoch = 1

        def __getitem__(self, index):
            row = self.rows[index]
            if self.training and self.cell in witness.AUGMENTED:
                self.last_draw = module.augmentation_draw(self.seed, self.epoch, row["decoded_rgb_sha256"])
            result = {"sentinel": index, "returned_draw": getattr(self, "last_draw", None)}
            module.output_objects.append(result)
            return result

    def visit(dataset):
        if fork_workers:
            processes = []
            for index in range(len(dataset.rows)):
                process = multiprocessing.get_context("fork").Process(target=dataset.__getitem__, args=(index,))
                process.start(); processes.append(process)
            for process in processes:
                process.join(10)
                if process.is_alive():
                    process.terminate(); process.join()
                    raise RuntimeError("Synthetic worker failed to exit")
                if process.exitcode:
                    raise RuntimeError("Synthetic worker failed")
        else:
            for index in range(len(dataset.rows)):
                result = dataset[index]
                assert result is module.output_objects[-1]

    def validate(model, dataset, *unused):
        module.validation_calls += 1
        visit(dataset)
        return {"not_a_scientific_metric": True}

    module.augmentation_draw, module.build_d1_panel = draw, panel
    module.RecordDataset, module._validate, module.visit = Dataset, validate, visit
    return module


class Fixture(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.seal = {
            "manifest": write_new(self.root / "seal/records.json", {"records": rows("train") + rows("validation")}, root=self.root),
            "audit": write_new(self.root / "seal/audit.json", {"synthetic": True}, root=self.root),
            "stage1_validation": write_new(self.root / "seal/stage1.json", {"synthetic": True}, root=self.root),
        }

    def directory(self, cell, seed=42):
        directory = self.root / witness.ASSIGNMENTS / f"fit_{cell}_{seed}"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def run_fit(self, cell, *, seed=42, fork_workers=False, bad_draw=False, wrong_init=False):
        module = fake_module(d2=cell == "D2_augmented", fork_workers=fork_workers, bad_draw=bad_draw, wrong_init=wrong_init)
        originals = (module.build_d1_panel, module.augmentation_draw, module._validate,
                     module.RecordDataset.__init__, module.RecordDataset.__getitem__)
        directory = self.directory(cell, seed)
        with witness.installed_observers(module, cell=cell, fit_seed=seed, assignment_dir=directory,
                                        training_seal=self.seal, root=self.root) as observer:
            if cell in witness.CELLS:
                result = module.build_d1_panel()
                self.assertIs(result, module.last_panel_result)
                self.assertTrue((directory / "initialization_witness.json").is_file())
                self.assertFalse((self.root / "artifacts/models").exists())
            train = module.RecordDataset(rows("train", d2=cell == "D2_augmented"), cell, seed, training=True)
            validation = module.RecordDataset(rows("validation", d2=cell == "D2_augmented"), cell, seed, training=False)
            for epoch in range(1, 13):
                train.epoch = epoch
                module.visit(train)
                module._validate(None, validation)
        self.assertEqual(originals, (module.build_d1_panel, module.augmentation_draw, module._validate,
                         module.RecordDataset.__init__, module.RecordDataset.__getitem__))
        self.assertEqual(module.panels_built, int(cell in witness.CELLS))
        self.assertEqual(module.validation_calls, 12)
        return module, observer, read_bound(observer.result, root=self.root)


class DrawContract(unittest.TestCase):
    def setUp(self):
        self.draw = {"apply": True, "factors": {"brightness": .8, "contrast": 1.3, "saturation": 1.2},
                     "order": ["brightness", "contrast", "saturation"]}

    def test_accepts_exact_bounds_and_preserves_object(self):
        before = copy.deepcopy(self.draw)
        self.assertEqual(len(witness.validate_draw(self.draw)), 64)
        self.assertEqual(self.draw, before)

    def test_does_not_consume_global_random(self):
        state = random.getstate()
        witness.validate_draw(self.draw)
        self.assertEqual(state, random.getstate())

    def test_rejects_outside_range(self):
        self.draw["factors"]["brightness"] = .799
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)

    def test_rejects_nan(self):
        self.draw["factors"]["saturation"] = float("nan")
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)

    def test_rejects_boolean_factor(self):
        self.draw["factors"]["contrast"] = True
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)

    def test_rejects_duplicate_operator(self):
        self.draw["order"] = ["contrast"] * 3
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)

    def test_rejects_extra_transform(self):
        self.draw["blur"] = .2
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)

    def test_rejects_nonboolean_application(self):
        self.draw["apply"] = 1
        with self.assertRaises(ValueError): witness.validate_draw(self.draw)


class LiveMetadataObservation(Fixture):
    def test_complete_p0_without_models_or_images(self):
        _, observer, value = self.run_fit("P0")
        self.assertEqual(value["status"], "PASS")
        self.assertEqual(value["total_observed_calls"], 48)
        self.assertEqual(value["augmentation_calls"], 0)
        self.assertEqual(witness.verify_summary(observer.directory, cell="P0", fit_seed=42, root=self.root), observer.result)

    def test_four_cells_share_actual_initializations_and_draws(self):
        values = [self.run_fit(cell)[2] for cell in witness.CELLS]
        self.assertEqual(values[3]["d1_p1_v1_common_draw_equality"], "PASS")
        self.assertEqual(values[1]["augmentation_common_draws_sha256"], values[3]["augmentation_common_draws_sha256"])
        self.assertEqual(values[1]["augmentation_unique_image_epoch_keys"], 12)
        self.assertEqual(values[1]["augmentation_calls"], 24)

    def test_repeated_d1_image_and_same_command_allowed(self):
        self.run_fit("P0")
        _, _, value = self.run_fit("P1")
        self.assertEqual(value["command_variants_maximum_per_image_epoch"], 1)
        self.assertEqual(value["augmentation_unique_image_epoch_keys"], 12)

    def test_d2_different_commands_share_actual_draw(self):
        _, _, value = self.run_fit("D2_augmented")
        self.assertEqual(value["d2_command_variant_common_draw_equality"], "PASS")
        self.assertEqual(value["command_variants_maximum_per_image_epoch"], 2)
        self.assertIsNone(value["initialization"])

    def test_fork_worker_logs_survive_actual_process_exit(self):
        _, _, value = self.run_fit("D2_augmented", fork_workers=True)
        self.assertEqual(len(value["worker_pids"]), 48)
        self.assertNotIn(os.getpid(), value["worker_pids"])
        self.assertEqual(value["total_observed_calls"], 48)

    def test_global_random_unchanged_for_complete_observation(self):
        before = random.getstate()
        self.run_fit("D2_augmented")
        self.assertEqual(before, random.getstate())

    def test_initialization_mismatch_fails_without_pass_summary(self):
        with self.assertRaises(ValueError): self.run_fit("P0", wrong_init=True)
        self.assertFalse((self.directory("P0") / witness.SUMMARY_NAME).exists())

    def test_later_cell_requires_previous_completed_witness(self):
        with self.assertRaises((ValueError, FileNotFoundError)): self.run_fit("P1")

    def test_bad_actual_augmentation_fails(self):
        with self.assertRaises(ValueError): self.run_fit("D2_augmented", bad_draw=True)
        self.assertFalse((self.directory("D2_augmented") / witness.SUMMARY_NAME).exists())

    def test_summary_tampering_rejected(self):
        _, observer, _ = self.run_fit("P0")
        with patch.object(witness, "read_bound", return_value={"status": "PASS"}):
            with self.assertRaises(ValueError): witness.verify_summary(observer.directory, cell="P0", fit_seed=42, root=self.root)

    def test_bound_log_tampering_rejected(self):
        _, observer, value = self.run_fit("P0")
        log = self.root / value["call_logs"][0]["path"]
        with log.open("ab") as stream: stream.write(b"[]\n")
        with self.assertRaises(PermissionError): witness.verify_summary(observer.directory, cell="P0", fit_seed=42, root=self.root)

    def test_no_retry_in_same_assignment(self):
        self.run_fit("P0")
        with self.assertRaises(ValueError): self.run_fit("P0")

    def test_incomplete_epochs_rejected_and_wrappers_restored(self):
        module = fake_module()
        original = module.augmentation_draw
        with self.assertRaises(ValueError):
            with witness.installed_observers(module, cell="P0", fit_seed=42,
                    assignment_dir=self.directory("P0"), training_seal=self.seal, root=self.root):
                module.build_d1_panel()
        self.assertIs(module.augmentation_draw, original)

    def test_error_does_not_swallow_original_failure(self):
        module = fake_module()
        original = module.build_d1_panel
        with self.assertRaisesRegex(RuntimeError, "sentinel original failure"):
            with witness.installed_observers(module, cell="P0", fit_seed=42,
                    assignment_dir=self.directory("P0"), training_seal=self.seal, root=self.root):
                raise RuntimeError("sentinel original failure")
        self.assertIs(module.build_d1_panel, original)

    def test_only_private_module_observed(self):
        module = fake_module(); module.__name__ = "mise.learning.reviewer_round2_d_models"
        with self.assertRaises(ValueError):
            with witness.installed_observers(module, cell="P0", fit_seed=42,
                    assignment_dir=self.directory("P0"), training_seal=self.seal, root=self.root): pass

    def test_same_seed_prior_init_hash_mismatch_rejected(self):
        self.run_fit("P0")
        module = fake_module()
        original = module.build_d1_panel
        def changed(*args, **kwargs):
            models, value = original(*args, **kwargs)
            for cell in witness.CELLS: value["tensor_hashes"][cell]["backbone.weight"] = "f" * 64
            return models, value
        module.build_d1_panel = changed
        with self.assertRaisesRegex(ValueError, "preceding same-seed"):
            with witness.installed_observers(module, cell="P1", fit_seed=42,
                    assignment_dir=self.directory("P1"), training_seal=self.seal, root=self.root): module.build_d1_panel()

    def test_actual_v1_draw_mismatch_stops_before_original_dataset_returns(self):
        for cell in ("P0", "P1", "V0"): self.run_fit(cell)
        module = fake_module()
        original = module.augmentation_draw
        def changed(*args):
            value = original(*args); value["factors"]["contrast"] = 1.1; return value
        module.augmentation_draw = changed
        with self.assertRaisesRegex(ValueError, "matching P1"):
            with witness.installed_observers(module, cell="V1", fit_seed=42,
                    assignment_dir=self.directory("V1"), training_seal=self.seal, root=self.root):
                module.build_d1_panel()
                dataset = module.RecordDataset(rows("train"), "V1", 42, training=True)
                dataset[0]
        self.assertEqual(module.output_objects, [])


class ReplayFailures(Fixture):
    def mutated_replay(self, mutate):
        _, _, document = self.run_fit("D2_augmented")
        path = self.root / document["call_logs"][0]["path"]
        original = path.read_text().splitlines()
        values = [json.loads(line) for line in original]
        mutate(values)
        # Synthetic replacement lives at a new path, never overwrites a witness.
        replacement = self.root / "synthetic_replay" / path.name
        replacement.parent.mkdir()
        with replacement.open("x") as stream:
            stream.write("\n".join(json.dumps(value) for value in values) + "\n")
        logs = [{**witness.descriptor(replacement, root=self.root), "pid": document["call_logs"][0]["pid"], "rows": len(values) - 1}]
        return lambda: witness.replay_call_logs(root=self.root, cell="D2_augmented", fit_seed=42,
                                                datasets=document["datasets"], call_logs=logs)

    def test_missing_visit_rejected(self):
        call = self.mutated_replay(lambda values: values.pop())
        with self.assertRaisesRegex(ValueError, "Incomplete twelve"): call()

    def test_repeated_record_visit_rejected(self):
        call = self.mutated_replay(lambda values: values.append(values[1]))
        with self.assertRaisesRegex(ValueError, "more than once"): call()

    def test_augmented_validation_rejected(self):
        def mutate(values):
            next(row for row in values[1:] if row[0] == "validation")[3] = "a" * 64
        call = self.mutated_replay(mutate)
        with self.assertRaisesRegex(ValueError, "clean/nonaugmented"): call()

    def test_command_variant_draw_difference_rejected(self):
        def mutate(values):
            next(row for row in values[1:] if row[:3] == ["train", 1, 1])[3] = "f" * 64
        call = self.mutated_replay(mutate)
        with self.assertRaisesRegex(ValueError, "command variants"): call()

    def test_extra_epoch_rejected(self):
        def mutate(values): values[1][1] = 13
        call = self.mutated_replay(mutate)
        with self.assertRaisesRegex(ValueError, "fixed dataset/epochs"): call()


class NegativeCapabilities(unittest.TestCase):
    def test_torch_and_historical_models_allowed(self):
        witness.training_access_guard("import", ("torch",))
        witness.training_access_guard("import", ("torchvision.models",))
        witness.training_access_guard("open", (str(witness.ROOT / "artifacts/models/vla_planner_multiseed/seed_42/checkpoint.pt"),))

    def test_simulator_import_denied(self):
        for name in ("mujoco", "mujoco._structs", "dm_control", "mise.sim.tasks", "gymnasium"):
            with self.subTest(name=name), self.assertRaises(ValueError): witness.training_access_guard("import", (name,))

    def test_new_final_source_open_denied(self):
        for seed in (14131, 14180, 14181, 15001):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                witness.training_access_guard("open", (str(witness.ROOT / witness.DATA_ROOT / f"sources/source_{seed}/records.json"),))

    def test_train_validation_and_original_d2_allowed(self):
        for name in (witness.DATA_ROOT + "/sources/source_14128/records.json",
                     witness.DATA_ROOT + "/sources/source_14130/B3_sham.png", "data/vla_planner_v1/records.jsonl"):
            witness.training_access_guard("open", (str(witness.ROOT / name),))

    def test_outcomes_annotations_and_final_seal_denied(self):
        for name in ("manifests/final_test/records.json", "annotations/public/task.json", "sealed_outcomes/outcomes.json"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                witness.training_access_guard("open", (str(witness.ROOT / witness.DATA_ROOT / name),))

    def test_integer_file_descriptors_allowed(self):
        witness.training_access_guard("open", (5,))

    def test_module_import_does_not_import_scientific_libraries(self):
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("torchvision", sys.modules)
        self.assertNotIn("mujoco", sys.modules)


if __name__ == "__main__":
    unittest.main()
