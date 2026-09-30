"""Synthetic accounting only; never read study evidence or execute a model/simulator."""

import copy
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import useful_veto_recovery_accounting as recovery


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def reference(path):
    return {"path": path, "sha256": sha(path)}


def fixture():
    old, new, missing = [], [], []
    inventory, captures, annotations, links = [], [], [], []
    def register(path, pixel=False):
        ref = reference(path)
        item = {**ref, "size_bytes": 123}
        if pixel:
            item["pixel_sha256"] = sha(path + "pixels")
        inventory.append(item)
        return ref
    interruption = register("synthetic/interruption.json")
    for seed in (1, 2):
        for boundary in recovery.BOUNDARIES:
            for assignment in recovery.ASSIGNMENTS:
                key = {"seed": seed, "boundary": boundary, "assignment": assignment}
                if seed == 1 and (boundary, assignment) != (3, recovery.ASSIGNMENTS[0]):
                    missing.append({**key, "generation_status": recovery.TECHNICAL_MISSING,
                        "reason": "synthetic worker interruption; no replay", "interruption_artifact": interruption})
                    continue
                aid = f"synthetic-{seed}-{boundary}-{assignment}"
                image = {**register(f"synthetic/{aid}.png", pixel=True), "dimensions": [256, 256],
                         "pixel_sha256": sha(f"synthetic/{aid}.pngpixels")}
                raw = {**key, "generation_status": "generated", "annotation_id": aid, "native_rgb": image,
                    "generation": {"after": {"status": "valid" if assignment == recovery.ASSIGNMENTS[0] else "invalid_target_loss"}},
                    "schedule_only_continuation": {"status": "observed"}}
                (old if seed == 1 else new).append(raw)
                captures.append({"annotation_id": aid, "boundary": boundary, "image": image})
                annotations.append({**captures[-1], "category": "partially_visible_or_occluded"})
                links.append({**key, "state_artifact": register(f"synthetic/{aid}_state.json"),
                              "continuation_artifact": register(f"synthetic/{aid}_continuation.json")})
    image = {**register("synthetic/source.png", pixel=True), "dimensions": [256, 256],
             "pixel_sha256": sha("synthetic/source.pngpixels")}
    captures.append({"annotation_id": "source-only-opaque", "boundary": 3, "image": image})
    annotations.append({**captures[-1], "category": "history_dependent_not_recoverable_from_one_image"})
    packaged = [{"artifact": register("synthetic/annotations.json"), "document": {
        **{flag: False for flag in recovery.VISIBILITY_FLAGS}, "records": annotations}}]
    statuses = [{"seed": 1, "status": "technical_interruption", "artifacts": [interruption]},
                {"seed": 2, "status": "completed", "artifacts": [register("synthetic/completion_2.json")]}]
    required = tuple(recovery.slot_key(row) for row in missing)
    population = recovery.reconcile_population(old, new, missing, expected_sources=(1, 2),
        original_sources=(1,), resumed_sources=(2,), required_technical_keys=required)
    return population, links, captures, packaged, inventory, statuses, (old, new, missing, required)


def audit(data):
    return recovery.reconcile_artifact_links(*data[:6])


class PopulationTests(unittest.TestCase):
    def test_full_fifty_source_two_hundred_accounting_no_execution(self):
        original, resumed, missing = [], [], []
        for seed in recovery.SOURCES:
            for boundary in recovery.BOUNDARIES:
                for assignment in recovery.ASSIGNMENTS:
                    raw = {"seed": seed, "boundary": boundary, "assignment": assignment}
                    if (seed, boundary, assignment) in recovery.REQUIRED_TECHNICAL_KEYS:
                        missing.append({**raw, "generation_status": recovery.TECHNICAL_MISSING,
                            "reason": "synthetic interruption", "interruption_artifact": reference("synthetic/interrupt.json")})
                    else:
                        raw.update(generation_status="generated", generation={"after": {"status": "valid"}})
                        (original if seed <= 11024 else resumed).append(raw)
        before = copy.deepcopy((original, resumed, missing))
        result = recovery.reconcile_population(original, resumed, missing)
        self.assertEqual(result["accounting"]["assigned_source_clusters"], 50)
        self.assertEqual(result["accounting"]["assigned_state_slots"], 200)
        self.assertEqual(result["accounting"]["observed_physical_states"], 197)
        self.assertEqual(result["accounting"]["technical_missing_interruption"], 3)
        self.assertEqual((original, resumed, missing), before)
        result["records"][0]["generation"]["after"]["status"] = "indeterminate"
        self.assertEqual((original, resumed, missing), before)

    def test_missing_slot_never_silently_synthesized(self):
        data = fixture()
        with self.assertRaisesRegex(recovery.ReconciliationError, "Unaccounted"):
            recovery.validate_population(data[0]["records"][:-1], expected_sources=(1, 2))

    def test_duplicate_or_unassigned_slot_rejected(self):
        for mutation in ("duplicate", "outside", "boolean"):
            data = fixture()
            if mutation == "duplicate":
                data[0]["records"].append(copy.deepcopy(data[0]["records"][0]))
            elif mutation == "outside":
                data[0]["records"][0]["seed"] = 3
            else:
                data[0]["records"][0]["seed"] = True
            with self.subTest(mutation=mutation), self.assertRaises(recovery.ReconciliationError):
                recovery.validate_population(data[0]["records"], expected_sources=(1, 2))

    def test_technical_missing_cannot_acquire_physical_or_model_evidence(self):
        for field in ("ground_truth", "generation", "native_rgb", "annotation_id", "decisions", "schedule_only_continuation"):
            data = fixture()
            row = next(row for row in data[0]["records"] if row["generation_status"] == recovery.TECHNICAL_MISSING)
            row[field] = None
            with self.subTest(field=field), self.assertRaisesRegex(recovery.ReconciliationError, "imputed"):
                recovery.validate_population(data[0]["records"], expected_sources=(1, 2))

    def test_technical_missing_requires_reason_and_interruption_hash(self):
        for field in ("reason", "interruption_artifact"):
            data = fixture()
            row = next(row for row in data[0]["records"] if row["generation_status"] == recovery.TECHNICAL_MISSING)
            del row[field]
            with self.subTest(field=field), self.assertRaises(recovery.ReconciliationError):
                recovery.validate_population(data[0]["records"], expected_sources=(1, 2))

    def test_required_original_missing_slots_cannot_be_relabelled(self):
        data = fixture()
        old, new, missing, required = data[6]
        missing[0]["generation_status"] = "generation_failed"
        with self.assertRaisesRegex(recovery.ReconciliationError, "retain TECHNICAL"):
            recovery.reconcile_population(old, new, missing, expected_sources=(1, 2), original_sources=(1,),
                resumed_sources=(2,), required_technical_keys=required)

    def test_original_source_cannot_move_to_resumed_segment(self):
        old, new, missing, required = fixture()[6]
        new.append(old.pop())
        with self.assertRaisesRegex(recovery.ReconciliationError, "crosses execution lineage"):
            recovery.reconcile_population(old, new, missing, expected_sources=(1, 2), original_sources=(1,),
                resumed_sources=(2,), required_technical_keys=required)

    def test_all_missingness_kinds_remain_separate(self):
        rows = fixture()[0]["records"]
        rows[0].update(generation_status="boundary_unreached", reason="synthetic unreached")
        rows[4]["generation"]["after"]["status"] = "indeterminate"
        rows[5].update(generation_status="harness_integrity_failure", reason="synthetic integrity")
        rows[6].update(generation_status="generation_failed", reason="synthetic existing generation failure")
        result = recovery.validate_population(rows, expected_sources=(1, 2))
        self.assertEqual(result["technical_missing_interruption"], 3)
        self.assertEqual(result["boundary_unreached"], 1)
        self.assertEqual(result["physical_indeterminate"], 1)
        self.assertEqual(result["harness_integrity_failure_slots"], 1)
        self.assertEqual(result["generation_failed_separately_recorded"], 1)


class ArtifactLinkTests(unittest.TestCase):
    def test_links_source_captures_annotations_and_scope(self):
        data = fixture()
        before = copy.deepcopy(data)
        result = audit(data)
        self.assertEqual(result["native_rgb_count"], 6)
        self.assertEqual(result["blinded_annotation_count"], 6)
        self.assertEqual(result["native_captures_without_generated_state_record"], 1)
        self.assertEqual(result["continuation_artifact_count"], 5)
        self.assertFalse(result["collection_seal_created"])
        self.assertFalse(result["artifact_bytes_verified_by_this_pure_function"])
        self.assertEqual(data, before)

    def test_hash_inventory_disagreement_rejected(self):
        data = fixture()
        data[4][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(recovery.ReconciliationError, "hash differs"):
            audit(data)

    def test_native_pixel_hash_disagreement_rejected(self):
        data = fixture()
        next(row for row in data[4] if "pixel_sha256" in row)["pixel_sha256"] = "0" * 64
        with self.assertRaisesRegex(recovery.ReconciliationError, "pixel hash"):
            audit(data)

    def test_native_size_or_duplicate_identity_rejected(self):
        for mutation in ("size", "duplicate"):
            data = fixture()
            if mutation == "size":
                data[2][0]["image"]["dimensions"] = [512, 512]
            else:
                data[2].append(copy.deepcopy(data[2][0]))
            with self.subTest(mutation=mutation), self.assertRaises(recovery.ReconciliationError):
                audit(data)

    def test_annotation_flag_or_image_change_rejected(self):
        for mutation in ("flag", "image", "extra", "missing"):
            data = fixture()
            document = data[3][0]["document"]
            if mutation == "flag":
                document[recovery.VISIBILITY_FLAGS[0]] = True
            elif mutation == "image":
                document["records"][0] = copy.deepcopy(document["records"][0])
                document["records"][0]["image"]["sha256"] = "0" * 64
            elif mutation == "extra":
                document["records"].append({**copy.deepcopy(document["records"][0]), "annotation_id": "extra"})
            else:
                document["records"].pop()
            with self.subTest(mutation=mutation), self.assertRaises(recovery.ReconciliationError):
                audit(data)

    def test_state_and_continuation_links_are_required(self):
        for mutation in ("state", "continuation"):
            data = fixture()
            if mutation == "state":
                data[1].pop()
            else:
                data[1][0].pop("continuation_artifact")
            with self.subTest(mutation=mutation), self.assertRaises(recovery.ReconciliationError):
                audit(data)

    def test_explicit_missing_continuation_is_not_fabricated(self):
        data = fixture()
        data[0]["records"][0]["schedule_only_continuation"] = {"status": "missing", "reason": "synthetic interruption"}
        data[1][0].pop("continuation_artifact")
        result = audit(data)
        self.assertEqual(result["continuation_artifact_count"], 4)

    def test_interrupted_source_cannot_be_complete(self):
        data = fixture()
        data[5][0]["status"] = "completed"
        with self.assertRaisesRegex(recovery.ReconciliationError, "completed source"):
            audit(data)

    def test_source_status_population_cannot_shrink(self):
        data = fixture()
        data[5].pop()
        with self.assertRaisesRegex(recovery.ReconciliationError, "incomplete"):
            audit(data)

    def test_pure_bytes_checker_and_safe_paths(self):
        payload = b"synthetic fixture, no study evidence"
        ref = {"path": "synthetic/test.json", "sha256": hashlib.sha256(payload).hexdigest(), "size_bytes": len(payload)}
        recovery.verify_bytes(ref, payload)
        with self.assertRaisesRegex(recovery.ReconciliationError, "byte hash"):
            recovery.verify_bytes(ref, payload + b"changed")
        for path in ("/absolute", "../escape", "a/../escape", "./a", "a//b", "a\\b"):
            with self.subTest(path=path), self.assertRaises(recovery.ReconciliationError):
                recovery.artifact_reference({"path": path, "sha256": "0" * 64})


if __name__ == "__main__":
    unittest.main()
