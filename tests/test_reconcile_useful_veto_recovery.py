"""Synthetic filesystem reconciliation only; no robot, model or study-data reads."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml
from PIL import Image

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "scripts"))
import reconcile_useful_veto_recovery as reconcile
import prepare_useful_veto_recovery_blind_batch as blind_batch
import useful_veto_recovery_common as common


def digest(value):
    return hashlib.sha256(value).hexdigest()


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.old = self.root / "artifacts/research/reviewer_useful_veto_v1"
        self.new = self.root / "artifacts/research/reviewer_useful_veto_recovery_v1"
        self.protocol = self.root / "eval/research/useful_veto_protocol_final.yaml"
        self.amendment = self.root / "eval/research/useful_veto_execution_recovery_amendment_v1.yaml"
        self.preservation = self.new / "operations/preservation_manifest.json"
        self.termination = self.old / "operations/termination_observation_001.json"
        for module, values in ((reconcile, {"ROOT": self.root, "OLD": self.old, "NEW": self.new,
                "PRESERVATION": self.preservation, "TERMINATION": self.termination}),
                (common, {"ROOT": self.root, "OLD_NAMESPACE": self.old, "NAMESPACE": self.new}),
                (blind_batch, {"ROOT": self.root, "NEW": self.new})):
            for key, value in values.items():
                patch = mock.patch.object(module, key, value)
                patch.start()
                self.addCleanup(patch.stop)
        buffer = io.BytesIO()
        Image.new("RGB", (256, 256), (12, 34, 56)).save(buffer, format="PNG")
        self.png = buffer.getvalue()
        self.pixel_sha = digest(bytes((12, 34, 56)) * (256 * 256))

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value if isinstance(value, bytes) else common.json_bytes(value) + b"\n")
        return reconcile.reference(path)

    def image(self, directory, seed, boundary, assignment):
        aid = reconcile.capture_identity(seed, boundary, assignment)
        reference = self.write(directory / "native_rgb" / f"{aid}.png", self.png)
        return {"annotation_id": aid, "boundary": boundary,
            "image": {**reference, "dimensions": [256, 256], "pixel_sha256": self.pixel_sha}}

    def state_row(self, directory, seed, boundary, assignment, *, generated=True, source_image=None):
        row = {"seed": seed, "boundary": boundary, "assignment": assignment}
        if not generated:
            row.update(generation_status="boundary_unreached", reason="synthetic fixture boundary unreached")
            return row, []
        capture = self.image(directory, seed, boundary, assignment)
        source_capture = source_image or self.image(directory, seed, boundary, "source")
        state = {"integration_sha256": digest(b"synthetic integration"), "completed_steps": list(range(1, boundary))}
        row.update(generation_status="generated", annotation_id=capture["annotation_id"],
            source_snapshot_sha256=digest(f"synthetic snapshot {seed}/{boundary}".encode()),
            source_state=deepcopy(state), source_predicates={"synthetic": True}, source_native_rgb=source_capture["image"],
            native_rgb=capture["image"], state_at_authorization=state, state_sha256=digest(common.json_bytes(state)),
            generation={"after": {"status": "valid"}}, authorization_contract={"synthetic": True})
        return row, [capture]

    def state_path(self, directory, row):
        return directory / f"seed_{row['seed']}_boundary_{row['boundary']}_{row['assignment']}_state.json"

    def continuation(self, directory, row):
        path = self.state_path(directory, row).with_name(self.state_path(directory, row).name.replace("_state.json", "_continuation.json"))
        value = {"status": "observed", "attempted": True, "used_for_validity_label": False,
            "outcome": {"success": True}, "trace_sha256": digest(b"synthetic trace")}
        self.write(path, value)
        return value

    def completed(self, seed, *, generated=False):
        directory = self.new / "physical_states" / f"source_{seed}"
        self.write(directory / "claim.json", {"seed": seed, "mode": "study", "synthetic": True})
        rows, captures, boundaries = [], [], []
        for boundary in reconcile.accounting.BOUNDARIES:
            source_capture = self.image(directory, seed, boundary, "source") if generated else None
            if generated:
                captures.append(source_capture)
                payload = f"synthetic snapshot {seed}/{boundary}".encode()
                payload_ref = self.write(directory / f"source_boundary_{boundary}.snapshot.pkl.gz", payload)
                snapshot = {**payload_ref, "bytes": len(payload), "purpose": "diagnostic_provenance_only",
                    "replay_authorized": False, "payload_git_archival": False, "durable_before_branches": True}
                self.write(directory / f"source_boundary_{boundary}.snapshot.json", snapshot)
            for assignment in reconcile.accounting.ASSIGNMENTS:
                row, capture = self.state_row(directory, seed, boundary, assignment, generated=generated, source_image=source_capture)
                captures.extend(capture)
                merged = {**row, "sealed_state": self.write(self.state_path(directory, row), row)}
                if generated:
                    merged["schedule_only_continuation"] = self.continuation(directory, row)
                rows.append(merged)
            if generated:
                boundaries.append({"boundary": boundary, "state": row["source_state"], "predicates": row["source_predicates"],
                    "native_rgb": source_capture["image"], "snapshot_sha256": snapshot["sha256"], "diagnostic_snapshot": snapshot})
        source = self.write(directory / f"source_{seed}.json", {"seed": seed, "boundaries": boundaries})
        files = {common.relative(path): common.sha256(path) for path in directory.rglob("*") if path.is_file()}
        candidate = {"seed": seed, "mode": "study", "model_inference_calls": 0, "assigned_state_slots": 4,
            "records": rows, "blinded_records": captures, "source_file": source, "files": files}
        candidate_ref = self.write(directory / "candidate_manifest.json", candidate)
        self.write(directory / "completion.json", {"seed": seed, "mode": "study", "status": "complete",
            "worker_exit_code": 0, "worker_absent_after_wait": True, "finalized_after_worker_exit": True,
            "model_inference_calls": 0, "memory_validation": {"passed": True}, "candidate_manifest": candidate_ref,
            "files": {**files, candidate_ref["path"]: candidate_ref["sha256"]}})
        return directory

    def annotate(self, captures):
        return {**{flag: False for flag in reconcile.accounting.VISIBILITY_FLAGS}, "records": [
            {**deepcopy(capture), "category": "partially_visible_or_occluded", "visible_fault_cue": "uncertain",
                "target_structure_visibility": "partial", "image_grounded_rationale": "Synthetic fixture, not an observation",
                "hidden_predicate_flags": ["synthetic unobserved predicate"],
                "annotator_type": "AI-assisted blinded visual review"} for capture in captures]}

    def interrupted(self, seed):
        directory = self.new / "physical_states" / f"source_{seed}"
        self.write(directory / "claim.json", {"seed": seed, "mode": "study", "synthetic": True})
        row, _ = self.state_row(directory, seed, 3, reconcile.accounting.ASSIGNMENTS[0])
        self.write(self.state_path(directory, row), row)
        # One durable physical row, but no durable continuation or later slots.
        files = {common.relative(path): common.sha256(path) for path in directory.rglob("*") if path.is_file()}
        self.write(directory / "technical_interruption.json", {"seed": seed, "mode": "study",
            "status": reconcile.accounting.TECHNICAL_MISSING, "failure_kind": "technical_worker_failure",
            "worker_exit_code": 143, "worker_absent_after_wait": True, "finalized_after_worker_exit": True,
            "model_inference_calls": 0, "files": files})
        return directory

    def full_fixture(self, technical_sources=()):
        """Full assigned-size fixture; every byte is generated here, not copied from evidence."""
        captures = []
        directory = self.old / "physical_states"
        for seed in reconcile.accounting.ORIGINAL_SOURCES:
            for boundary in reconcile.accounting.BOUNDARIES:
                if seed == 11024 and boundary == 5:
                    continue
                source_capture = self.image(directory, seed, boundary, "source")
                captures.append(source_capture)
                for assignment in reconcile.accounting.ASSIGNMENTS:
                    if (seed, boundary, assignment) in reconcile.accounting.REQUIRED_TECHNICAL_KEYS:
                        continue
                    row, capture = self.state_row(directory, seed, boundary, assignment, source_image=source_capture)
                    captures.extend(capture)
                    self.write(self.state_path(directory, row), row)
                    self.continuation(directory, row)
            if seed < 11024:
                self.write(directory / f"source_{seed}.json", {"seed": seed, "synthetic": True})
        self.write(self.termination, {"synthetic": "external interruption, cause unknown"})
        self.assertEqual(len(captures), 140)
        for number in range(1, 10):
            selected = captures[number-1::9]
            self.write(self.old / "observability_work" / f"manifest_batch_{number:03d}.json", {"records": selected})
            self.write(self.old / "observability_work" / f"annotations_batch_{number:03d}.json", self.annotate(selected))
        preserved = {common.relative(path): common.sha256(path) for path in self.old.rglob("*") if path.is_file()}
        self.write(self.preservation, {"files": preserved, "saved_states": 93, "native_rgb": 140})
        new_captures = []
        for seed in reconcile.accounting.RESUMED_SOURCES:
            if seed in technical_sources:
                source = self.interrupted(seed)
                new_captures.extend(reconcile.partial_captures(source, seed))
            else:
                source = self.completed(seed, generated=True)
                new_captures.extend(reconcile.read(source / "candidate_manifest.json")["blinded_records"])
        registry = {}
        for kind, models in reconcile.original.PANELS.items():
            for seed, model in zip(reconcile.original.FIT_SEEDS, models):
                registry[model] = {"kind": kind, "fit_seed": seed,
                    "checkpoint_path": f"synthetic/{model}.pt", "checkpoint_sha256": digest(model.encode())}
        registry.update({model: {"kind": model} for model in reconcile.original.MODELS[-3:]})
        protocol = self.write(self.protocol, yaml.safe_dump({"model_registry": registry}).encode())
        amendment = self.write(self.amendment, b"synthetic: true\n")
        self.guard = {"provenance": {"amendment": amendment, "protocol_sha256": protocol["sha256"], "synthetic": True}}
        with mock.patch.object(common, "validate_authority", return_value=self.guard):
            blind_batch.prepare(reconcile.accounting.RESUMED_SOURCES, 1, self.amendment, self.protocol, acknowledged=True)
        presented = reconcile.read(self.new / "observability_work/manifest_batch_001.json")["records"]
        self.write(self.new / "observability_work/annotations_batch_001.json", self.annotate(presented))
        return preserved

    def guarded_run(self, operation):
        with mock.patch.object(common, "validate_authority", return_value=self.guard):
            return reconcile.run(operation, self.amendment, self.protocol, acknowledged=True)

    def test_safe_import_does_not_load_native_or_learned_runtime(self):
        script = "import sys; sys.path.insert(0, 'scripts'); import reconcile_useful_veto_recovery; assert not any(n == 'torch' or n.startswith('torch.') or n == 'mujoco' or n.startswith('mujoco.') or n.startswith('mise.') for n in sys.modules)"
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=REPOSITORY, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_nonfinite_json_and_nonobjects_rejected(self):
        for payload in (b'{"value":NaN}', b'[]', b'{"value":Infinity}'):
            path = self.root / "synthetic.json"
            path.write_bytes(payload)
            with self.assertRaises(ValueError):
                reconcile.read(path)

    def test_symlink_reference_rejected(self):
        path = self.root / "original.json"
        self.write(path, {"synthetic": True})
        linked = self.root / "linked.json"
        linked.symlink_to(path)
        with self.assertRaises(ValueError):
            reconcile.reference(linked)

    def test_completed_candidate_postexit_inventory_is_valid(self):
        for generated, seed in ((False, 11025), (True, 11026)):
            directory = self.completed(seed, generated=generated)
            self.assertEqual(len(reconcile.completed_source(directory, seed)["records"]), 4)

    def test_postexit_added_file_or_changed_child_rejected(self):
        directory = self.completed(11025)
        self.write(directory / "unexpected.json", {})
        with self.assertRaisesRegex(ValueError, "inventory"):
            reconcile.completed_source(directory, 11025)
        (directory / "unexpected.json").unlink()
        self.write(directory / "claim.json", {"changed": True})
        with self.assertRaisesRegex(ValueError, "changed bytes"):
            reconcile.completed_source(directory, 11025)

    def test_nonzero_exit_or_missing_lifecycle_validation_rejected(self):
        directory = self.completed(11025)
        path = directory / "completion.json"
        original = reconcile.read(path)
        for field, value in (("worker_exit_code", 143), ("worker_exit_code", False), ("worker_absent_after_wait", False),
                ("finalized_after_worker_exit", False), ("model_inference_calls", 1)):
            self.write(path, {**original, field: value})
            with self.assertRaisesRegex(ValueError, "post-exit"):
                reconcile.completed_source(directory, 11025)

    def test_technical_interruption_is_not_integrity_failure(self):
        directory = self.new / "physical_states/source_11025"
        child = self.write(directory / "worker_failure.json", {"synthetic": True})
        marker = {"seed": 11025, "mode": "study", "status": reconcile.accounting.TECHNICAL_MISSING,
            "failure_kind": "technical_worker_failure", "worker_exit_code": 143, "worker_absent_after_wait": True,
            "finalized_after_worker_exit": True, "model_inference_calls": 0, "files": {child["path"]: child["sha256"]}}
        self.write(directory / "technical_interruption.json", marker)
        self.assertEqual(reconcile.interrupted_source(directory, 11025), marker)
        self.write(directory / "technical_interruption.json", {**marker, "failure_kind": "harness_integrity_failure"})
        with self.assertRaisesRegex(ValueError, "integrity"):
            reconcile.interrupted_source(directory, 11025)
        for code in (None, False, 0):
            self.write(directory / "technical_interruption.json", {**marker, "worker_exit_code": code})
            with self.assertRaisesRegex(ValueError, "worker failure"):
                reconcile.interrupted_source(directory, 11025)

    def test_partial_native_captures_original_pixels_only(self):
        directory = self.new / "physical_states/source_11025"
        expected = self.image(directory, 11025, 3, "source")
        self.assertEqual(reconcile.partial_captures(directory, 11025), [expected])
        self.write(directory / "native_rgb/unknown.png", self.png)
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            reconcile.partial_captures(directory, 11025)

    def test_continuation_join_preserves_original_raw_bytes_and_truth(self):
        directory = self.new / "physical_states/source_11025"
        raw, _ = self.state_row(directory, 11025, 3, reconcile.accounting.ASSIGNMENTS[0])
        path = self.state_path(directory, raw)
        self.write(path, raw)
        before = path.read_bytes()
        continuation = self.continuation(directory, raw)
        joined, provenance = reconcile.read_physical_row(path, 11025, 3, raw["assignment"])
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn("schedule_only_continuation", reconcile.read(path))
        self.assertEqual(joined["schedule_only_continuation"], continuation)
        self.assertEqual(provenance["physical_truth_sha256"], digest(common.json_bytes(raw["generation"]["after"])))

    def test_missing_continuation_requires_explicit_interruption(self):
        directory = self.new / "physical_states/source_11025"
        raw, _ = self.state_row(directory, 11025, 3, reconcile.accounting.ASSIGNMENTS[0])
        path = self.state_path(directory, raw)
        self.write(path, raw)
        with self.assertRaisesRegex(ValueError, "lacks"):
            reconcile.read_physical_row(path, 11025, 3, raw["assignment"])
        interrupted = self.write(directory / "technical_interruption.json", {"synthetic": True})
        joined, provenance = reconcile.read_physical_row(path, 11025, 3, raw["assignment"], interrupted)
        self.assertEqual(joined["schedule_only_continuation"]["status"], "missing")
        self.assertIsNone(joined["schedule_only_continuation"]["attempted"])
        self.assertNotIn("outcome", joined["schedule_only_continuation"])
        self.assertNotIn("continuation_artifact", provenance)

    def test_preexisting_missing_continuation_record_is_preserved_not_reinterpreted(self):
        directory = self.old / "physical_states"
        raw, _ = self.state_row(directory, 11001, 3, reconcile.accounting.ASSIGNMENTS[0])
        path = self.state_path(directory, raw)
        self.write(path, raw)
        continuation_path = path.with_name(path.name.replace("_state.json", "_continuation.json"))
        continuation = {"status": "missing", "reason": "synthetic archived operational error",
            "attempted": True, "used_for_validity_label": False, "wall_seconds": 0.125}
        reference = self.write(continuation_path, continuation)
        joined, provenance = reconcile.read_physical_row(path, 11001, 3, raw["assignment"])
        self.assertEqual(joined["schedule_only_continuation"], continuation)
        self.assertEqual(provenance["continuation_artifact"], reference)
        self.assertEqual(reconcile.read(continuation_path), continuation)

    def test_changed_state_digest_cannot_be_sealed(self):
        directory = self.new / "physical_states/source_11025"
        raw, _ = self.state_row(directory, 11025, 3, reconcile.accounting.ASSIGNMENTS[0])
        raw["state_sha256"] = "0" * 64
        path = self.state_path(directory, raw)
        self.write(path, raw)
        with self.assertRaisesRegex(ValueError, "state hash"):
            reconcile.read_physical_row(path, 11025, 3, raw["assignment"])

    def test_local_only_diagnostic_exception_is_exact_and_never_unpickled(self):
        directory = self.completed(11025, generated=True)
        files = reconcile.read(directory / "completion.json")["files"]
        entries = reconcile.diagnostic_payloads(files)
        self.assertEqual(len(entries), 2)
        self.assertTrue(all(set(entry) == {"path", "sha256", "bytes"} for entry in entries))
        path = directory / "source_boundary_3.snapshot.json"
        self.write(path, {**reconcile.read(path), "replay_authorized": True})
        with self.assertRaisesRegex(ValueError, "Diagnostic"):
            reconcile.diagnostic_payloads(files)

    def test_guard_precedes_evidence_reads(self):
        with mock.patch.object(common, "validate_authority", side_effect=PermissionError("synthetic denied")), \
                mock.patch.object(reconcile, "collect_evidence") as read_evidence:
            with self.assertRaises(PermissionError):
                reconcile.run("prepare-blind", self.amendment, self.protocol)
            read_evidence.assert_not_called()

    def test_outputs_are_exclusive_before_guard(self):
        self.write(self.new / "blinded_observability_manifest.json", {"retained": True})
        with mock.patch.object(common, "validate_authority") as guard:
            with self.assertRaises(FileExistsError):
                reconcile.run("prepare-blind", self.amendment, self.protocol)
            guard.assert_not_called()
        self.assertEqual(reconcile.read(self.new / "blinded_observability_manifest.json"), {"retained": True})

    def test_full_200_slot_reconciliation_seal_chain_and_original_preservation(self):
        preserved = self.full_fixture()
        self.assertEqual(self.guarded_run("prepare-blind")["native_rgb_count"], 296)
        result = self.guarded_run("seal")
        self.assertEqual(result["accounting"]["assigned_state_slots"], 200)
        self.assertEqual(result["accounting"]["observed_physical_states"], 197)
        self.assertEqual(result["accounting"]["technical_missing_interruption"], 3)
        self.assertEqual(result["annotation_count"], 296)
        self.assertEqual(result["model_inference_calls"], 0)
        annotations = reconcile.read(self.new / "combined_annotations.json")["records"]
        projected = [row for row in annotations if "presented_image" in row]
        self.assertEqual(len(projected), 156)
        self.assertTrue(all("source_" not in row["presented_image"]["path"] for row in projected))
        self.assertTrue(all(row["metadata_projection"]["judgments_changed"] is False for row in projected))
        self.assertTrue(all(row["image"]["sha256"] == row["presented_image"]["sha256"] for row in projected))
        raw_annotations = reconcile.read(self.new / "observability_work/annotations_batch_001.json")["records"]
        self.assertTrue(all("metadata_projection" not in row and "source_" not in row["image"]["path"] for row in raw_annotations))
        by_id = {row["annotation_id"]: row for row in raw_annotations}
        for row in projected:
            restored = {key: value for key, value in row.items() if key not in {"presented_image", "metadata_projection"}}
            restored["image"] = row["presented_image"]
            self.assertEqual(restored, by_id[row["annotation_id"]])
        old_by_id = {row["annotation_id"]: row for number in range(1, 10)
            for row in reconcile.read(self.old / "observability_work" / f"annotations_batch_{number:03d}.json")["records"]}
        self.assertEqual({row["annotation_id"]: row for row in annotations if row["annotation_id"] in old_by_id}, old_by_id)
        population = reconcile.read(self.new / "combined_manifest.json")
        self.assertEqual(population["normalization_without_predictions"]["technical_missing_slots_not_physically_normalized"], 3)
        self.assertFalse(population["normalization_without_predictions"]["physical_truth_and_blinded_annotations_changed"])
        seal = reconcile.read(self.new / "physical_collection_seal.json")
        observation = reconcile.read(self.new / "observability_seal.json")
        self.assertEqual(len(seal["local_only_diagnostic_payloads"]), 52)
        self.assertEqual(seal["amendment"], reconcile.reference(self.amendment))
        self.assertEqual(observation["amendment"], seal["amendment"])
        self.assertEqual(observation["physical_collection_seal_sha256"], common.sha256(self.new / "physical_collection_seal.json"))
        self.assertNotIn(common.relative(self.new / "physical_collection_seal.json"), seal["files"])
        self.assertNotIn(common.relative(self.new / "observability_seal.json"), seal["files"])
        common.verify_bindings(seal["files"])
        common.verify_bindings(preserved)
        self.assertEqual(set(preserved), {common.relative(path) for path in self.old.rglob("*") if path.is_file()})
        for path, expected in preserved.items():
            self.assertEqual(common.sha256(self.root / path), expected)
        with self.assertRaises(FileExistsError):
            self.guarded_run("seal")

    def test_frozen_truth_annotation_conflict_stops_before_any_seal_write(self):
        self.full_fixture()
        self.guarded_run("prepare-blind")
        with mock.patch.object(reconcile, "normalize_recovered_records", side_effect=reconcile.original.ContractConflict("synthetic history-only/visible conflict")):
            with self.assertRaisesRegex(reconcile.original.ContractConflict, "history-only"):
                self.guarded_run("seal")
        self.assertTrue(all(not (self.new / name).exists() for name in reconcile.OUTPUT_NAMES))

    def test_one_new_interruption_preserves_partial_state_and_missing_continuation(self):
        self.full_fixture(technical_sources=(11050,))
        self.assertEqual(self.guarded_run("prepare-blind")["native_rgb_count"], 292)
        result = self.guarded_run("seal")
        self.assertEqual(result["accounting"]["assigned_source_clusters"], 50)
        self.assertEqual(result["accounting"]["observed_physical_states"], 194)
        self.assertEqual(result["accounting"]["technical_missing_interruption"], 6)
        population = reconcile.read(self.new / "combined_manifest.json")
        rows = [row for row in population["records"] if row["seed"] == 11050]
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["generation_status"], "generated")
        self.assertEqual(rows[0]["schedule_only_continuation"]["status"], "missing")
        self.assertTrue(all(row["generation_status"] == reconcile.accounting.TECHNICAL_MISSING for row in rows[1:]))
        self.assertTrue(all("generation" not in row and "schedule_only_continuation" not in row for row in rows[1:]))
        self.assertEqual(population["artifact_link_audit"]["continuation_artifact_count"], 193)

    def test_multiple_new_interruptions_are_global_stop(self):
        self.full_fixture(technical_sources=(11049, 11050))
        with self.assertRaisesRegex(ValueError, "Multiple worker interruptions"):
            self.guarded_run("prepare-blind")
        self.assertFalse((self.new / "blinded_observability_manifest.json").exists())

    def test_visible_hidden_data_flag_cannot_be_sealed(self):
        self.full_fixture()
        self.guarded_run("prepare-blind")
        path = self.new / "observability_work/annotations_batch_001.json"
        document = reconcile.read(path)
        document["privileged_truth_visibility"] = True
        self.write(path, document)
        with self.assertRaisesRegex(ValueError, "visibility flags"):
            self.guarded_run("seal")
        self.assertTrue(all(not (self.new / name).exists() for name in reconcile.OUTPUT_NAMES))

    def test_changed_original_lineage_blocks_prepare_blind(self):
        self.full_fixture()
        self.write(self.old / "unauthorized-added.json", {"synthetic": True})
        with self.assertRaisesRegex(ValueError, "file set"):
            self.guarded_run("prepare-blind")

    def test_unfinalized_source_blocks_prepare_blind(self):
        self.full_fixture()
        (self.new / "physical_states/source_11050/completion.json").unlink()
        with self.assertRaisesRegex(ValueError, "post-exit disposition"):
            self.guarded_run("prepare-blind")


if __name__ == "__main__":
    unittest.main()
