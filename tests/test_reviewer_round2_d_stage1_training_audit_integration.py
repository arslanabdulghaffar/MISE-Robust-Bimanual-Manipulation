"""Synthetic end-to-end training metadata checks; checkpoint files are plain text.

Temporary trees, mocked seal digests and a synthetic witness reader are used
only here. These tests import no Torch and never create a scientific model.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_training_audit as audit


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def synthetic_history(cell):
    metric = "mean_unweighted_cross_entropy" if cell in audit.frozen.CELLS else "macro_recall"
    scores = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1, 1]
    if cell not in audit.frozen.CELLS:
        scores = [.1, .2, .2, .3, .3, .3, .4, .4, .4, .4, .4, .4]
    step = 13 if cell in audit.frozen.CELLS else 66
    return [{"epoch": index, "validation": {metric: score}, "optimizer_updates": index * step,
             "wall_seconds": float(index), "train_loss": .5}
            for index, score in enumerate(scores, 1)]


def synthetic_initialization(cell, seed):
    digest = lambda label: hashlib.sha256(f"SYNTHETIC|{seed}|{label}".encode()).hexdigest()
    shared = {"visual_backbone.synthetic": digest("shared")}
    if cell not in audit.frozen.CELLS:
        return {"tensor_hashes": shared, "parameter_count": 11415623,
                "initialization": "SYNTHETIC_NOT_MODEL"}
    hashes = {family + variant: {**shared, "fusion.4.weight": digest(family + "weight"),
                                "fusion.4.bias": digest(family + "bias")}
              for family in ("P", "V") for variant in ("0", "1")}
    return {"shared_equal": True, "within_target_heads_equal": True, "tensor_hashes": hashes,
            "parameter_counts": {"P0": 11415623, "P1": 11415623, "V0": 11414338, "V1": 11414338}}


class SyntheticTrainingAuditIntegration(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = {"common_excluded_record_ids": [], "records": [
            {"record_id": "SYNTHETIC_TRAIN_A"}, {"record_id": "SYNTHETIC_VALIDATION_B"}]}
        self.seals = {}
        for key, filename in (("manifest", "records.json"), ("audit", "seal_audit.json"),
                              ("stage1_validation", "stage1_audit.json")):
            path = self.root / "data/reviewer_round2_experiment_d_v1/manifests/train_validation" / filename
            write_json(path, self.manifest if key == "manifest" else {"purpose": "SYNTHETIC_TEST"})
            self.seals[key] = audit.ledger.descriptor(path, root=self.root)
        seal_patch = patch.object(audit, "SEAL_HASHES", {key: item["sha256"] for key, item in self.seals.items()})
        seal_patch.start(); self.addCleanup(seal_patch.stop)
        # The production witness module is not executed; only a pure synthetic
        # metadata response is supplied to the integration hook under test.
        witness = types.ModuleType("mise.reviewer_round2_d_stage1_training_witness")
        witness.verify_summary = lambda directory, *, cell, fit_seed, root: {
            "schema": "SYNTHETIC_WITNESS_NOT_SCIENTIFIC", "cell": cell, "fit_seed": fit_seed}
        witness_patch = patch.dict(sys.modules, {witness.__name__: witness})
        witness_patch.start(); self.addCleanup(witness_patch.stop)

    def build_fit(self, cell, seed):
        directory = self.root / audit.frozen.fit_directory(cell, seed)
        directory.mkdir(parents=True, exist_ok=False)
        history = synthetic_history(cell)
        selected = 7
        for epoch in audit.improvement_epochs(history, cell):
            (directory / f"checkpoint_epoch_{epoch:02d}.pt").write_bytes(
                f"SYNTHETIC_PLAIN_TEXT_NOT_A_NETWORK|{cell}|{seed}|{epoch}".encode())
        payload = (directory / f"checkpoint_epoch_{selected:02d}.pt").read_bytes()
        (directory / "checkpoint.pt").write_bytes(payload)
        data_binding = {"manifest_sha256": audit.frozen.ORIGINAL_RECORDS_SHA256}
        if cell in audit.frozen.CELLS:
            ids = [r["record_id"] for r in self.manifest["records"]]
            data_binding = {"manifest_sha256": self.seals["manifest"]["sha256"],
                "data_seal_sha256": self.seals["audit"]["sha256"],
                "common_record_ids_sha256": hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
                "common_excluded_record_ids": []}
        plan = {"cell": cell, "fit_seed": seed, "purpose": "SCIENTIFIC",
            "protocol_sha256": audit.recovery.AUTHORITY_SHA, "test_images_accessed": False,
            "epochs": 12, "data_binding": data_binding, "initialization": synthetic_initialization(cell, seed),
            "checkpoint_selection": audit.frozen.CRITERIA["d1" if cell in audit.frozen.CELLS else "d2"]}
        source = {**plan, "status": "complete", "epochs_recorded": history,
            "optimizer_updates": 156 if cell in audit.frozen.CELLS else 792,
            "best_epoch": selected, "checkpoint_sha256": hashlib.sha256(payload).hexdigest()}
        write_json(directory / "training_plan.json", plan)
        for row in history:
            write_json(directory / f"epoch_{row['epoch']:02d}.json", row)
        write_json(directory / "training_provenance.json", source)
        return source

    def update_source(self, cell, seed, mutate):
        path = self.root / audit.frozen.fit_directory(cell, seed) / "training_provenance.json"
        source = json.loads(path.read_text()); mutate(source); write_json(path, source)

    def assignment(self, cell, seed):
        path = self.root / audit.recovery.LEDGER / "assignments" / f"fit_{cell}_{seed}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def terminal(self, cell, seed):
        assignment = self.assignment(cell, seed)
        binding = audit.verify_fit_before_terminal(root=self.root, cell=cell, fit_seed=seed,
            assignment_dir=assignment, training_seal=self.seals)
        outer = {"cell": cell, "fit_seed": seed, "status": "COMPLETE", "worker_reaped": True,
                 "exit_code": 0, "evidence": {"training_witness": binding}}
        write_json(assignment / "parent_exit.json", outer)
        return audit.ledger.descriptor(assignment / "parent_exit.json", root=self.root)

    def test_d1_fit_metadata_reproduces_frozen_fields(self):
        source = self.build_fit("P0", 42)
        actual, witness = audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)
        self.assertEqual(actual, source)
        self.assertEqual(witness["selected_epoch"], 7)
        self.assertEqual(witness["checkpoint"]["sha256"], witness["selected_epoch_checkpoint"]["sha256"])

    def test_d2_fit_metadata_reproduces_frozen_fields(self):
        source = self.build_fit("D2_augmented", 42)
        actual, witness = audit.verify_fit_metadata("D2_augmented", 42, self.seals, root=self.root)
        self.assertEqual(actual, source)
        self.assertEqual(actual["optimizer_updates"], 792)
        self.assertEqual(witness["selected_epoch"], 7)

    def test_completed_fit_prefix_is_exact_and_initialization_matches(self):
        for cell in audit.frozen.CELLS:
            self.build_fit(cell, 42)
        rows = audit.completed_prefix_sources("V1", 42, root=self.root)
        self.assertEqual([(r["cell"], r["fit_seed"]) for r in rows], list(audit.ledger.FIT_ORDER[:4]))
        self.assertTrue(all(r["initialization"] == rows[0]["initialization"] for r in rows))

    def test_initial_training_plan_drift_rejected(self):
        self.build_fit("P0", 42)
        self.update_source("P0", 42, lambda r: r.update(epochs=13))
        with self.assertRaisesRegex(PermissionError, "Initial training plan"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_invalid_training_identity_or_status_rejected(self):
        for field, value in (("cell", "P1"), ("fit_seed", 123), ("purpose", "NON_STUDY_COMMISSIONING"),
                             ("status", "partial"), ("test_images_accessed", True), ("protocol_sha256", "0" * 64)):
            with self.subTest(field=field):
                if not (self.root / audit.frozen.fit_directory("P0", 42)).exists(): self.build_fit("P0", 42)
                path = self.root / audit.frozen.fit_directory("P0", 42) / "training_provenance.json"
                original = json.loads(path.read_text())
                changed = copy.deepcopy(original); changed[field] = value; write_json(path, changed)
                with self.assertRaises(PermissionError): audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)
                write_json(path, original)

    def test_mismatched_durable_epoch_rejected(self):
        self.build_fit("P0", 42)
        path = self.root / audit.frozen.fit_directory("P0", 42) / "epoch_12.json"
        row = json.loads(path.read_text()); row["optimizer_updates"] += 1; write_json(path, row)
        with self.assertRaisesRegex(PermissionError, "Durable epoch"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_checkpoint_selection_tie_must_choose_earliest(self):
        self.build_fit("P0", 42)
        self.update_source("P0", 42, lambda r: r.update(best_epoch=8))
        with self.assertRaisesRegex(PermissionError, "Selected epoch"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_optimizer_budget_mismatch_rejected(self):
        self.build_fit("P0", 42)
        self.update_source("P0", 42, lambda r: r.update(optimizer_updates=155))
        with self.assertRaisesRegex(PermissionError, "epoch/update budget"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_selected_checkpoint_corruption_rejected_without_loading_it(self):
        self.build_fit("P0", 42)
        (self.root / audit.frozen.fit_directory("P0", 42) / "checkpoint.pt").write_bytes(b"SYNTHETIC_CHANGED_BYTE")
        with self.assertRaisesRegex(PermissionError, "checkpoint byte/hash"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_common_mask_hash_difference_rejected(self):
        self.build_fit("P0", 42)
        directory = self.root / audit.frozen.fit_directory("P0", 42)
        for name in ("training_plan.json", "training_provenance.json"):
            value = json.loads((directory / name).read_text())
            value["data_binding"]["common_record_ids_sha256"] = "0" * 64
            write_json(directory / name, value)
        with self.assertRaisesRegex(PermissionError, "Common sealed D1 population"):
            audit.verify_fit_metadata("P0", 42, self.seals, root=self.root)

    def test_before_terminal_publishes_additive_report_outside_model_namespace(self):
        self.build_fit("P0", 42)
        binding = self.terminal("P0", 42)
        outer = audit.ledger.read_bound(binding, root=self.root)
        report = audit.ledger.read_bound(outer["evidence"]["training_witness"], root=self.root)
        self.assertEqual(report["status"], "PASS")
        self.assertFalse(report["checkpoint_deserialized"])
        self.assertEqual(report["model_namespace_audit"]["scientific_fit_count"], 1)
        self.assertIn("stage1_ledger/assignments/fit_P0_42", outer["evidence"]["training_witness"]["path"])

    def test_before_terminal_preserves_no_overwrite_policy(self):
        self.build_fit("P0", 42); self.terminal("P0", 42)
        with self.assertRaises(FileExistsError): self.terminal("P0", 42)

    def test_before_terminal_wrong_assignment_directory_rejected(self):
        self.build_fit("P0", 42)
        with self.assertRaisesRegex(PermissionError, "Wrong outer assignment"):
            audit.verify_fit_before_terminal(root=self.root, cell="P0", fit_seed=42,
                assignment_dir=self.assignment("P1", 42), training_seal=self.seals)

    def test_before_terminal_missing_prior_fit_rejected(self):
        self.build_fit("P1", 42)
        with self.assertRaises(FileNotFoundError): self.terminal("P1", 42)

    def test_before_terminal_failed_prior_fit_rejected(self):
        self.build_fit("P0", 42); self.build_fit("P1", 42)
        self.update_source("P0", 42, lambda r: r.update(status="partial"))
        with self.assertRaisesRegex(PermissionError, "prior ordered fit"):
            self.terminal("P1", 42)

    def test_before_terminal_different_same_seed_initialization_rejected(self):
        self.build_fit("P0", 42); self.build_fit("P1", 42)
        self.update_source("P0", 42, lambda r: r["initialization"].update(extra="SYNTHETIC_DIFFERENCE"))
        with self.assertRaisesRegex(PermissionError, "Same-seed scientific fits"):
            self.terminal("P1", 42)

    def test_registry_rejects_partial_fit_panel(self):
        with self.assertRaisesRegex(PermissionError, "Partial registry"):
            audit.verify_registry_inputs(root=self.root, training_seal=self.seals, fit_witnesses=[])

    def test_all25_frozen_order_metadata_and_registry_inputs_pass(self):
        witnesses = []
        for cell, seed in audit.ledger.FIT_ORDER:
            self.build_fit(cell, seed)
            witnesses.append(self.terminal(cell, seed))
        self.assertIsNone(audit.verify_registry_inputs(root=self.root, training_seal=self.seals, fit_witnesses=witnesses))
        sources = audit.completed_prefix_sources("D2_augmented", 7777, root=self.root)
        self.assertEqual(len(sources), 25)
        self.assertEqual(audit.validate_model_namespace(sources, root=self.root)["scientific_fit_count"], 25)

    def test_registry_rejects_misordered_complete_witnesses(self):
        witnesses = []
        for cell, seed in audit.ledger.FIT_ORDER:
            self.build_fit(cell, seed); witnesses.append(self.terminal(cell, seed))
        witnesses[0], witnesses[1] = witnesses[1], witnesses[0]
        with self.assertRaisesRegex(PermissionError, "Normal completed fit lifecycle"):
            audit.verify_registry_inputs(root=self.root, training_seal=self.seals, fit_witnesses=witnesses)

    def test_registry_rejects_terminal_without_additive_witness(self):
        witnesses = []
        for cell, seed in audit.ledger.FIT_ORDER:
            self.build_fit(cell, seed); witnesses.append(self.terminal(cell, seed))
        path = self.root / witnesses[0]["path"]
        value = json.loads(path.read_text()); value["evidence"] = {}; write_json(path, value)
        witnesses[0] = audit.ledger.descriptor(path, root=self.root)
        with self.assertRaisesRegex(PermissionError, "lacks additive witness"):
            audit.verify_registry_inputs(root=self.root, training_seal=self.seals, fit_witnesses=witnesses)


if __name__ == "__main__":
    unittest.main()
