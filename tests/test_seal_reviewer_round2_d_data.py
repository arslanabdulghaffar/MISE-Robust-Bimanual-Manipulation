"""Synthetic-file metadata tests; no scientific source or environment is read."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
from mise import reviewer_round2_d_authority as authority

SPEC = importlib.util.spec_from_file_location("d_data_sealer", Path(__file__).resolve().parents[1] / "scripts/seal_reviewer_round2_d_data.py")
seal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seal)


class SealTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.commission = self.root / "artifacts/research/reviewer_round2_d_commissioning_v1"
        self.patches = [patch.object(module, name, value) for module in (authority, seal)
                        for name, value in (("ROOT", self.root), ("COMMISSION_ROOT", self.commission))]
        for patcher in self.patches:
            patcher.start()
        self.guard = {"mode": "commissioning", "purpose": "NON_STUDY_COMMISSIONING",
                      "protocol": "fixture.yaml", "protocol_sha256": "a"*64,
                      "document": {"commissioning_seeds": {"collection": [1000001, 1000002, 1000003]},
                                   "collection_cases": {"1000001": {"split": "train"},
                                                        "1000002": {"split": "validation"},
                                                        "1000003": {"split": "final_test"}}}}

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.temp.cleanup()

    def write(self, path, value):
        return authority.write_new(path, value)

    def image(self, path, color):
        path.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGB", (256, 256), color)
        image.save(path)
        return {"path": str(path.relative_to(self.root)), "sha256": authority.sha256(path),
                "pixel_sha256": hashlib.sha256(image.tobytes()).hexdigest(), "dimensions": [256, 256],
                "resized_rgb_sha256": hashlib.sha256(image.resize((128, 128), Image.Resampling.BILINEAR).tobytes()).hexdigest()}

    def source(self, seed, split, *, status="GENERATED", image_seed=None):
        directory = authority.canonical_worker_output("commissioning", "collection", seed)
        directory.mkdir(parents=True)
        identity = {"seed": seed, "mode": "commissioning", "purpose": self.guard["purpose"],
                    "protocol_sha256": self.guard["protocol_sha256"]}
        self.write(directory / "claim.json", {**identity, "status": "ASSIGNED", "no_retry": True})
        if status in ("TECHNICAL_MISSING", "INTEGRITY_FAILURE"):
            failure = {"status": status, "error": "SYNTHETIC_TEST_ONLY", "no_retry": True}
            self.write(directory / "failure.json", failure)
            self.write(directory / "parent_exit.json", {"seed": seed, "exit_code": 1, "status": status,
                "worker_reaped": True, "completion_verified": False, "verified": None, "failure": failure, "no_retry": True})
            return directory
        rows, checks, closed = [], [], ["source"]
        self.write(directory / "source_trace.json", [])
        for boundary in (3, 5):
            snapshot = self.write(directory / f"snapshot_B{boundary}.pkl.gz", f"SYNTHETIC_NOT_PICKLE:{seed}:{boundary}".encode())
            base = (image_seed or seed) % 100
            source_image = self.image(directory / f"source_B{boundary}.png", (base, boundary, 99))
            for index, assignment in enumerate(("sham", "disturbance")):
                rid = hashlib.sha256(f"mise-D-v1/{seed}/{boundary}/{assignment}".encode()).hexdigest()[:24]
                image = self.image(directory / "native_rgb" / f"{rid}.png", (base, boundary, index))
                row = {"record_id": rid, "source_seed": seed, "split": split, "boundary": boundary,
                       "assignment": assignment, "generation_status": "GENERATED", "physical_validity": "VALID" if index == 0 else "INVALID",
                       "physical_truth": "VALID" if index == 0 else "INVALID", "source_trajectory": f"D-source-{seed}",
                       "snapshot_identity": snapshot["sha256"], "descendant_identity": rid, "progress_target": boundary,
                       "eligible_phase": boundary, "completed_ids": list(range(1, boundary)), "legal_set": [boundary-1, boundary],
                       "native_image": image["path"], "native_image_sha256": image["sha256"],
                       "decoded_rgb_sha256": image["pixel_sha256"], "resized_rgb_sha256": image["resized_rgb_sha256"],
                       "command": "Set the table.", "annotation_complete": False,
                       "observability_category": "OBSERVABILITY_UNDETERMINED",
                       "fault_category": "valid" if index == 0 else "invalid_target_loss",
                       "failed_predicates": [] if index == 0 else ["synthetic_predicate"], "truth_components": {}}
                state = {"record": dict(row), "snapshot": snapshot, "source_image": source_image,
                         "generation": {"after": {"status": row["fault_category"],
                                                    "failed_predicates": row["failed_predicates"], "predicates": {}}},
                         "validity_sealed_before_any_continuation": True}
                row["physical_record"] = self.write(directory / "states" / f"{rid}.json", state)
                rows.append(row)
                checks.append({"record_id": rid, "boundary": boundary, "assignment": assignment,
                               "snapshot_state_equal": True, "native_rgb_equal": True, "actual_tick_contract_verified": True})
                closed.append(f"clone-B{boundary}-{assignment}")
        result = {"schema": seal.SCHEMA, "purpose": self.guard["purpose"], "protocol_sha256": self.guard["protocol_sha256"],
                  "source_seed": seed, "split": split, "records": rows, "model_inference_calls": 0,
                  "environment_close_completed_before_publication": True, "closed_sessions": closed, "operational_checks": checks}
        descriptor = self.write(directory / "records.json", result)
        self.write(directory / "completion.json", {**identity, "status": "COMPLETE", "records": descriptor,
                                                    "environment_closed": True, "scientific": False})
        verified = authority.verify_completion(directory, identity, "collection")
        self.write(directory / "parent_exit.json", {"seed": seed, "exit_code": 0, "status": "GENERATED",
            "worker_reaped": True, "completion_verified": True, "verified": verified, "failure": None, "no_retry": True})
        return directory

    def trainval(self, *, second_status="GENERATED", image_seed=None):
        self.source(1000001, "train")
        self.source(1000002, "validation", status=second_status, image_seed=image_seed)
        return seal.assemble(self.guard, "train_validation")

    def publish_trainval(self, outputs):
        directory = self.commission / "data_seal/train_validation"
        manifest = self.write(directory / "records.json", outputs["manifest"])
        self.write(directory / "seal_audit.json", {**outputs["audit"], "manifest": manifest})

    def mutate_json(self, path, operation):
        data = json.loads(path.read_text())
        operation(data)
        path.write_text(json.dumps(data))

    def test_trainval_does_not_require_or_read_final_test(self):
        result = self.trainval()
        self.assertEqual(result["manifest"]["assigned_slot_count"], 8)
        self.assertEqual({r["source_seed"] for r in result["manifest"]["records"]}, {1000001, 1000002})
        self.assertFalse(authority.canonical_worker_output("commissioning", "collection", 1000003).exists())
        self.assertEqual(result["manifest"]["common_excluded_record_ids"], [])

    def test_final_stage_compares_prior_metadata_and_never_reads_outcomes(self):
        self.publish_trainval(self.trainval())
        directory = self.source(1000003, "final_test")
        self.write(directory / "sealed_outcomes/DO_NOT_READ.json", {"forbidden": "not an input"})
        original = Path.open
        def checked_open(path, *args, **kwargs):
            self.assertNotIn("sealed_outcomes", path.parts)
            return original(path, *args, **kwargs)
        with patch.object(Path, "open", checked_open):
            result = seal.assemble(self.guard, "final_test")
        self.assertEqual(len(result["manifest"]["records"]), 4)
        self.assertTrue(all(r["split"] == "final_test" for r in result["manifest"]["records"]))
        self.assertEqual(len(result["audit"]["prior_train_validation_bindings"]), 2)
        self.assertFalse(result["audit"]["sealed_outcomes_read"])

    def test_final_stage_requires_prior_trainval_seal(self):
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            seal.assemble(self.guard, "final_test")

    def test_technical_missing_retains_four_assigned_slots(self):
        result = self.trainval(second_status="TECHNICAL_MISSING")
        self.assertEqual(len(result["manifest"]["records"]), 8)
        self.assertEqual(len(result["manifest"]["common_excluded_record_ids"]), 4)
        self.assertEqual(result["audit"]["generation_status_counts"]["TECHNICAL_MISSING"], 4)

    def test_integrity_failure_never_becomes_exclusion(self):
        with self.assertRaisesRegex(RuntimeError, "global STOP"):
            self.trainval(second_status="INTEGRITY_FAILURE")

    def test_unattempted_assignment_blocks_seal(self):
        self.source(1000001, "train")
        with self.assertRaisesRegex(RuntimeError, "not attempted"):
            seal.assemble(self.guard, "train_validation")

    def test_cross_split_native_or_resized_identity_stops(self):
        with self.assertRaisesRegex(RuntimeError, "Cross-split leakage"):
            self.trainval(image_seed=1000001)

    def test_test_image_collision_with_prior_trainval_stops(self):
        self.publish_trainval(self.trainval())
        self.source(1000003, "final_test", image_seed=1000001)
        with self.assertRaisesRegex(RuntimeError, "Cross-split leakage"):
            seal.assemble(self.guard, "final_test")

    def test_parent_completion_hash_changed_stops(self):
        directory = self.source(1000001, "train")
        self.mutate_json(directory / "completion.json", lambda d: d.update(extra="tampered"))
        with self.assertRaisesRegex(RuntimeError, "Parent verification"):
            seal.read_source(self.guard, 1000001, "train")

    def test_claim_seed_mismatch_stops(self):
        directory = self.source(1000001, "train")
        self.mutate_json(directory / "claim.json", lambda d: d.update(seed=1000002))
        with self.assertRaises(PermissionError):
            seal.read_source(self.guard, 1000001, "train")

    def test_native_bytes_changed_stops(self):
        directory = self.source(1000001, "train")
        row = json.loads((directory / "records.json").read_text())["records"][0]
        Image.new("RGB", (256, 256), (255, 255, 255)).save(self.root / row["native_image"])
        with self.assertRaisesRegex(RuntimeError, "Native image file hash"):
            seal.read_source(self.guard, 1000001, "train")

    def test_snapshot_bytes_changed_stops_without_unpickling(self):
        directory = self.source(1000001, "train")
        (directory / "snapshot_B3.pkl.gz").write_bytes(b"ALTERED_SYNTHETIC_BYTES")
        with self.assertRaisesRegex(RuntimeError, "descriptor path/hash"):
            seal.read_source(self.guard, 1000001, "train")

    def test_hash_registry_tampering_stops(self):
        self.publish_trainval(self.trainval())
        self.mutate_json(self.commission / "data_seal/train_validation/seal_audit.json", lambda d: d.update(identity_registry=[]))
        with self.assertRaisesRegex(RuntimeError, "registry fails"):
            seal.assemble(self.guard, "final_test")

    def test_guard_denial_precedes_source_open(self):
        args = SimpleNamespace(mode="scientific", protocol="not_authorized.yaml", output="anything", stage="train_validation")
        with patch.object(seal, "authorize", side_effect=PermissionError("not approved")) as auth, \
             patch.object(seal, "assemble", side_effect=AssertionError("must not reach source access")) as assemble:
            with self.assertRaises(PermissionError):
                seal.run(args)
        auth.assert_called_once()
        assemble.assert_not_called()

    def test_scientific_assignment_is_exact_and_no_capacity_replacement(self):
        guard = {"mode": "scientific", "document": {"population": {"d1": {"splits": seal.FIXED_SPLITS}},
                 "scientific_output_roots": {"collection": "data/reviewer_round2_experiment_d_v1"}}}
        self.assertEqual(len(seal.assignments(guard)), 180)
        changed = {key: list(value) for key, value in seal.FIXED_SPLITS.items()}
        changed["train"][-1] = 14181
        guard["document"]["population"]["d1"]["splits"] = changed
        with self.assertRaisesRegex(RuntimeError, "split assignment"):
            seal.assignments(guard)


if __name__ == "__main__":
    unittest.main()
