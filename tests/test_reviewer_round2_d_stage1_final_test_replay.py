"""Pure SYNTHETIC metadata tests; no checkpoint bytes, models, or simulation."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_final_test_replay as replay


def descriptor(name, label="SYNTHETIC"):
    return {"path": name, "sha256": hashlib.sha256(label.encode()).hexdigest(), "bytes": 17}


def synthetic_archive():
    registry = {"models": [], "original_d2_references": []}
    inventory = {"status": "PASS", "scientific_checkpoint_payloads": [], "frozen_original_references": []}
    completion = {"fits": []}
    remote = {"status": "PASS", "ledger_events": 472, "ordinary_completed_fits": 25,
        "active_assignment": None, "stopped_due_to_failure": False,
        "registry": {"path": replay.REGISTRY, "sha256": replay.REGISTRY_SHA, "bytes": replay.REGISTRY_BYTES},
        "registry_freeze_commit": replay.REGISTRY_FREEZE, "remote_event_sequence": 472,
        "remote_provenance_event": {"sha256": replay.PREFIX_SHA},
        "remote_event_recovery_adoption_sha256": replay.ADOPTION_SHA,
        "recovery_disclosure_preserved": True, "source14128_outer_exit": replay.recovery.UNKNOWN,
        "source14128_outer_reap": replay.recovery.UNKNOWN,
        "all_25_selected_checkpoint_descriptors": [], "five_frozen_original_reference_descriptors": []}
    for cell, seed in replay.v1.FIT_ORDER:
        name = f"artifacts/models/SYNTHETIC/{cell}/{seed}/checkpoint.pt"
        binding = descriptor(name, name)
        epoch = descriptor(name.replace("checkpoint.pt", "checkpoint_epoch_01.pt"), name)
        identity = {"cell": cell, "fit_seed": seed}
        registry["models"].append({**identity, "checkpoint_path": name,
                                  "checkpoint_sha256": binding["sha256"], "selected_epoch": 1})
        inventory["scientific_checkpoint_payloads"].extend([
            {**binding, **identity, "canonical_selected": True}, {**epoch, **identity, "canonical_selected": False}])
        completion["fits"].append({**identity, "checkpoint": binding,
                                  "selected_epoch_checkpoint": epoch, "selected_epoch": 1})
        remote["all_25_selected_checkpoint_descriptors"].append({**binding, **identity, "selected_epoch": 1})
    for index in range(141):
        inventory["scientific_checkpoint_payloads"].append(descriptor(f"artifacts/models/SYNTHETIC/extra_{index}.pt", str(index)))
    for seed in replay.v1.FIT_SEEDS:
        binding = descriptor(f"artifacts/models/SYNTHETIC/original_{seed}.pt", str(seed))
        inventory["frozen_original_references"].append(binding)
        registry["original_d2_references"].append({**binding, "purpose": "FROZEN_ORIGINAL_REFERENCE"})
        remote["five_frozen_original_reference_descriptors"].append(binding)
    return registry, inventory, completion, remote


def synthetic_state():
    state = replay.v1.initial_state()
    state["fits"] = [{"cell": cell, "fit_seed": seed} for cell, seed in replay.v1.FIT_ORDER]
    state["registry_remote"] = {"sequence": 472, "remote_verification_commit": replay.REGISTRY_FREEZE}
    state["registry"] = {"model_count": 25, "original_reference_count": 5}
    return state


class PureArchiveTests(unittest.TestCase):
    def test_complete_synthetic_archive_uses_only_descriptors(self):
        with patch.object(Path, "open", side_effect=AssertionError("No payload or metadata I/O in pure helper")):
            self.assertEqual(len(replay._validate_archive(*synthetic_archive())), 196)

    def test_wrong_registry_hash(self):
        values = synthetic_archive(); values[3]["registry"]["sha256"] = "0" * 64
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_wrong_registry_size(self):
        values = synthetic_archive(); values[3]["registry"]["bytes"] += 1
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_wrong_registry_freeze(self):
        values = synthetic_archive(); values[3]["registry_freeze_commit"] = "0" * 40
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_wrong_event472(self):
        values = synthetic_archive(); values[3]["remote_provenance_event"]["sha256"] = "0" * 64
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_incomplete_fit_order(self):
        values = synthetic_archive(); values[0]["models"].pop()
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_missing_original_reference(self):
        values = synthetic_archive(); values[0]["original_d2_references"].pop()
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_missing_inventory_reference(self):
        values = synthetic_archive(); values[1]["frozen_original_references"].pop()
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_missing_complete_fit_witness(self):
        values = synthetic_archive(); values[2]["fits"].pop()
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_changed_selected_epoch(self):
        values = synthetic_archive(); values[2]["fits"][0]["selected_epoch"] = 12
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_changed_epoch_payload_descriptor(self):
        values = synthetic_archive(); values[2]["fits"][0]["selected_epoch_checkpoint"] = descriptor("unknown.pt")
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_recovery_unknown_cannot_become_normal(self):
        values = synthetic_archive(); values[3]["source14128_outer_exit"] = 0
        with self.assertRaises(PermissionError): replay._validate_archive(*values)

    def test_failed_or_active_training_prefix_rejected(self):
        for key, value in (("stopped_due_to_failure", True), ("active_assignment", "fit_P0_42")):
            with self.subTest(key=key):
                values = synthetic_archive(); values[3][key] = value
                with self.assertRaises(PermissionError): replay._validate_archive(*values)


class PureMetadataReaderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.committed = type("SyntheticCommit", (), {"get": lambda instance, name: instance.data[name]})()
        self.committed.data = {}
        self.reader = replay.MetadataReader(self.root, self.committed)

    def put(self, name, value):
        raw = json.dumps(value).encode(); path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
        self.committed.data[name] = raw
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}

    def test_nonexistent_checkpoint_descriptor_does_not_open_or_stat(self):
        item = descriptor("artifacts/models/SYNTHETIC/checkpoint.pt")
        self.reader.checkpoints[item["path"]] = item
        with patch.object(Path, "open", side_effect=AssertionError("Payload open")), \
             patch.object(Path, "stat", side_effect=AssertionError("Payload stat")):
            self.reader.verify(item)
        self.assertEqual(self.reader.checkpoint_descriptor_checks, 1)

    def test_unknown_checkpoint_rejected_without_open(self):
        with patch.object(Path, "open", side_effect=AssertionError("Payload open")):
            with self.assertRaises(PermissionError): self.reader.verify(descriptor("unknown.pt"))

    def test_wrong_checkpoint_hash_and_size_rejected(self):
        item = descriptor("artifacts/models/SYNTHETIC/checkpoint.pt")
        self.reader.checkpoints[item["path"]] = item
        for key, value in (("bytes", 18), ("sha256", "0" * 64)):
            with self.subTest(key=key):
                with self.assertRaises(PermissionError): self.reader.verify({**item, key: value})

    def test_json_content_is_read_and_bound_not_only_exists(self):
        item = self.put("artifacts/models/SYNTHETIC/training_provenance.json", {"purpose": "SYNTHETIC"})
        self.assertEqual(self.reader.read(item), {"purpose": "SYNTHETIC"})
        (self.root / item["path"]).write_text('{"purpose":"changed"}')
        with self.assertRaises(PermissionError): self.reader.read(item)

    def test_local_and_descriptor_tamper_still_fails_committed_comparison(self):
        item = self.put("historical.json", {"purpose": "SYNTHETIC"})
        raw = b'{"purpose":"changed"}'; (self.root / item["path"]).write_bytes(raw)
        with self.assertRaises(PermissionError):
            self.reader.read({"path": item["path"], "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})

    def test_missing_historical_metadata_rejected(self):
        with self.assertRaises(FileNotFoundError): self.reader.read(descriptor("missing.json"))

    def test_missing_committed_metadata_rejected(self):
        item = self.put("historical.json", {"purpose": "SYNTHETIC"}); self.committed.data.clear()
        with self.assertRaises(KeyError): self.reader.read(item)

    def test_late_metadata_mutation_rejected(self):
        item = self.put("historical.json", {"purpose": "SYNTHETIC"}); self.reader.read(item)
        (self.root / item["path"]).write_text("{}")
        with self.assertRaises(PermissionError): self.reader.unchanged()

    def test_git_reader_rejects_payload_before_subprocess(self):
        reader = replay.CommittedMetadata(self.root)
        with patch.object(replay.subprocess, "Popen", side_effect=AssertionError("No Git payload request")):
            for name in ("model.pt", "model.pth", "model.onnx", "model.safetensors", "artifacts/models/model.txt", "../x.json"):
                with self.subTest(name=name):
                    with self.assertRaises(PermissionError): reader.get(name)

    def test_reader_cannot_parse_checkpoint_as_json(self):
        with self.assertRaises(PermissionError): self.reader.read(descriptor("checkpoint.pt"))


class PureFinalOrderTests(unittest.TestCase):
    def test_first_source_allowed(self):
        replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", synthetic_state(), seed=14131)

    def test_skipped_source_rejected(self):
        with self.assertRaises(PermissionError): replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", synthetic_state(), seed=14132)

    def test_sequential_source_allowed(self):
        state = synthetic_state(); state["final_test"][14131] = {"status": "GENERATED"}
        replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=14132)

    def test_no_retry(self):
        state = synthetic_state(); state["claims"]["source_14131"] = {"assignment_id": "source_14131"}
        with self.assertRaises(PermissionError): replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_failure_requires_stop(self):
        state = synthetic_state(); state["stopped"] = True
        with self.assertRaises(PermissionError): replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_no_training_registry_inference_or_D2(self):
        for op in ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY", "D2_EVALUATION", "MODEL_INFERENCE"):
            with self.subTest(operation=op):
                with self.assertRaises(PermissionError): replay.validate_stage_order(op, synthetic_state())

    def test_continuation_requires_own_active_source(self):
        state = synthetic_state()
        with self.assertRaises(PermissionError): replay.validate_stage_order("D1_FINAL_TEST_SCHEDULE_CONTINUATION", state, seed=14131)
        state["active"] = {"operation": "D1_FINAL_TEST_COLLECTION", "seed": 14131}
        replay.validate_stage_order("D1_FINAL_TEST_SCHEDULE_CONTINUATION", state, seed=14131)

    def test_final_sidecar_requires_completed_export(self):
        state = synthetic_state()
        with self.assertRaises(PermissionError): replay.validate_stage_order("PROVENANCE_VERIFY", state)
        state["final_test"] = {seed: {"status": "GENERATED"} for seed in replay.v1.SPLITS["final_test"]}
        state["final_seal"] = {key: descriptor("SYNTHETIC_" + key + ".json")
                               for key in ("manifest", "audit", "stage1_validation", "outcome_seal")}
        state["export"] = {"export_provenance": descriptor("SYNTHETIC_export.json")}
        replay.validate_stage_order("PROVENANCE_VERIFY", state)

    def test_sidecar_never_adds_remote_event(self):
        with self.assertRaises(PermissionError): replay._validate_future_event(
            {"kind": "REMOTE", "operation": "PROVENANCE_VERIFY", "sequence": 629}, synthetic_state())

    def test_future_failed_state_blocks_every_lifecycle(self):
        state = synthetic_state(); state["stopped"] = True
        for kind in ("CLAIM", "START", "TERMINAL"):
            with self.subTest(kind=kind):
                with self.assertRaises(PermissionError): replay._validate_future_event(
                    {"kind": kind, "operation": "D1_FINAL_TEST_COLLECTION", "sequence": 473}, state)

    def test_wrong_barrier_or_incomplete_fits_rejected(self):
        for mutate in (lambda s: s["registry_remote"].update(sequence=471), lambda s: s["fits"].pop(),
                       lambda s: s["registry"].update(original_reference_count=4)):
            state = synthetic_state(); mutate(state)
            with self.assertRaises(PermissionError): replay.validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=14131)

    def test_historical_functions_are_not_monkeypatched(self):
        self.assertIs(replay.v1.verify_terminal.__globals__["verify_descriptor"], replay.v1.verify_descriptor)
        self.assertIs(replay.seals.verify_registry_files.__globals__["verify_descriptor"], replay.seals.verify_descriptor)

    def test_direct_append_denied_before_any_lock_or_file_access(self):
        with patch.object(Path, "open", side_effect=AssertionError("Append lock/file must not open")):
            with self.assertRaisesRegex(PermissionError, "IMPLEMENTATION_ONLY_PENDING_AUTHOR_EXECUTION_APPROVAL"):
                replay.append_event(replay.recovery.LEDGER,
                    {"kind": "CLAIM", "operation": "D1_FINAL_TEST_COLLECTION", "seed": 14131,
                     "output": "data/reviewer_round2_experiment_d_v1/sources/source_14131"},
                    authority_sha256=replay.recovery.AUTHORITY_SHA,
                    protocol_sha256=replay.recovery.AUTHORITY_SHA,
                    review_protocol_sha256=replay.recovery.REVIEW_SHA, repository_head=replay.BASELINE)


if __name__ == "__main__":
    unittest.main()
