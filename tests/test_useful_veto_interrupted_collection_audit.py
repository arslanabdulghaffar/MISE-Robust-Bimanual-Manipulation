"""Pure temporary fixtures only; no real collection reads or scientific imports."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("interruption_audit", ROOT / "scripts/audit_useful_veto_interrupted_collection.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def fixture(root):
    physical = root / audit.NAMESPACE / "physical_states"
    working = root / audit.NAMESPACE / "observability_work"
    collector = root / "scripts/collect_useful_veto_study.py"
    collector.parent.mkdir(parents=True); collector.write_bytes(b"synthetic collector source, never executed")
    asset = root / "asset.mock"; asset.write_bytes(b"synthetic asset, never loaded")
    protocol = root / audit.PROTOCOL; protocol.parent.mkdir(parents=True)
    protocol.write_text(yaml.safe_dump({"schema_version": "mise.research.useful-veto.v1",
        "status": "FROZEN_READY_FOR_EXECUTION", "source_seeds": list(audit.SEEDS),
        "source_sha256": {collector.relative_to(root).as_posix(): audit.sha256(collector)},
        "asset_sha256": {asset.name: audit.sha256(asset)}}))
    freeze = "a"*40
    write_json(physical / "collection_plan.json", {"protocol_path": audit.PROTOCOL,
        "protocol_sha256": audit.sha256(protocol), "source_seeds": list(audit.SEEDS),
        "boundaries": [3, 5], "assignments": list(audit.ASSIGNMENTS), "no_model_inference": True,
        "collector_sha256": audit.sha256(collector), "freeze_commit": freeze,
        "private_research_main_verified_before_construction": freeze})
    image = Image.new("RGB", (256, 256), (17, 29, 41))
    buffer = io.BytesIO(); image.save(buffer, format="PNG")
    image_bytes, pixels_hash = buffer.getvalue(), audit.digest(image.tobytes())
    captured = []
    def capture(seed, boundary, condition):
        identifier = audit.digest(f"SYNTHETIC-FIXTURE-{seed}-{boundary}-{condition}".encode())[:20]
        path = physical / "native_rgb" / f"{identifier}.png"
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(image_bytes)
        metadata = {"path": path.relative_to(root).as_posix(), "dimensions": [256, 256],
                    "sha256": audit.digest(image_bytes), "pixel_sha256": pixels_hash}
        captured.append({"annotation_id": identifier, "boundary": boundary, "image": metadata})
        return identifier, metadata
    def states_for(seed, boundaries, conditions):
        source_boundaries = []
        for boundary in boundaries:
            _, source_image = capture(seed, boundary, "source")
            source_state = {"active_step": boundary, "completed_steps": [1, 7, *range(2, boundary)],
                            "control_step": 123, "time": 4.125, "synthetic_only": True}
            snapshot = audit.digest(f"synthetic snapshot {seed}/{boundary}".encode())
            source_boundaries.append({"boundary": boundary, "state": source_state,
                "snapshot_sha256": snapshot, "native_rgb": source_image})
            for condition in conditions:
                identifier, native = capture(seed, boundary, condition)
                row = {"seed": seed, "boundary": boundary, "assignment": condition,
                    "generation_status": "generated", "annotation_id": identifier,
                    "source_state": source_state, "source_snapshot_sha256": snapshot,
                    "source_native_rgb": source_image, "native_rgb": native,
                    "state_at_authorization": source_state, "state_sha256": audit.digest(audit.json_bytes(source_state))}
                prefix = f"seed_{seed}_boundary_{boundary}_{condition}"
                write_json(physical / f"{prefix}_state.json", row)
                write_json(physical / f"{prefix}_continuation.json", {"attempted": True,
                    "used_for_validity_label": False, "status": "observed", "run_status": "terminal",
                    "outcome": {"synthetic_only": True}, "trace_sha256": "b"*64})
        return source_boundaries
    def batch(number, rows):
        write_json(working / f"manifest_batch_{number:03d}.json", {"records": rows})
        annotations = [{**copy.deepcopy(row), "category": "partially_visible_or_occluded",
            "visible_fault_cue": "uncertain", "target_structure_visibility": "Synthetic fixture only.",
            "image_grounded_rationale": "No actual observation or physical judgment was made.",
            "hidden_predicate_flags": ["synthetic"], "annotator_type": "AI-assisted synthetic contract fixture"} for row in rows]
        write_json(working / f"annotations_batch_{number:03d}.json", {
            **dict.fromkeys(audit.FLAGS, False), "coverage": {"fixture_count": len(rows)}, "records": annotations})
    for seed in audit.SEEDS[:20]:
        boundaries = states_for(seed, audit.BOUNDARIES, audit.ASSIGNMENTS)
        write_json(physical / f"source_{seed}.json", {"seed": seed, "boundaries": boundaries,
                   "outcome": {"synthetic_only": True}})
    batch(1, copy.deepcopy(captured))
    checkpoint = root / audit.CHECKPOINT
    write_json(checkpoint, {"schema_version": "mise.useful-veto.operational-checkpoint.v1",
        "completed_source_seeds_archived": list(audit.SEEDS[:20]), "completed_assigned_state_slots_archived": 80,
        "frozen_protocol": {"path": audit.PROTOCOL, "sha256": audit.sha256(protocol),
                            "preregistered_execution_commit": freeze},
        "files": audit.inventory(root, root / audit.NAMESPACE)})
    captured.clear()
    states_for(11021, (3,), (audit.ASSIGNMENTS[0],))
    batch(2, copy.deepcopy(captured))
    return {"root": root, "physical": physical, "working": working, "protocol": protocol,
        "checkpoint": checkpoint, "partial_state": physical / "seed_11021_boundary_3_equal_duration_sham_state.json",
        "partial_continuation": physical / "seed_11021_boundary_3_equal_duration_sham_continuation.json",
        "partial_annotation": working / "annotations_batch_002.json", "partial_manifest": working / "manifest_batch_002.json"}


class InterruptionAudit(unittest.TestCase):
    def test_import_is_torch_and_simulator_free(self):
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
            module = importlib.util.module_from_spec(SPEC)
            SPEC.loader.exec_module(module)

    def test_canonical_saved_json_encoding_matches_frozen_harness_contract(self):
        value = {"z": [True, None, 1.0], "a": {"b": "é"}}
        self.assertEqual(audit.json_bytes(value), b'{"a":{"b":"\\u00e9"},"z":[true,null,1.0]}')
        with self.assertRaises(ValueError): audit.json_bytes({"bad": float("nan")})

    def test_complete_integrity_accounting_and_no_files_changed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); fixture(root)
            before = audit.inventory(root, root)
            with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
                result = audit.audit(root)
            self.assertEqual(before, audit.inventory(root, root))
            self.assertTrue(result["passed"])
            self.assertEqual(result["status"], audit.STATUS)
            self.assertFalse(result["final_collection_seal_created"])
            self.assertFalse(result["scientific_results_computed"])
            self.assertFalse(result["resumption_authorized"])
            self.assertEqual(result["completed_source_ids"], list(range(11001, 11021)))
            self.assertEqual(result["incomplete_started_source_ids"], [11021])
            self.assertEqual(result["never_started_source_ids"], list(range(11022, 11051)))
            counts = result["counts"]
            self.assertEqual((counts["saved_state_records"], counts["saved_continuations"], counts["referenced_native_images"]), (81, 81, 122))
            self.assertEqual(counts["blind_annotation_records"], 122)
            self.assertEqual(counts["unrecorded_state_slots"], 119)
            self.assertEqual(counts["unrecorded_interrupted_source_slots"], 3)
            self.assertEqual(counts["unrecorded_never_started_source_slots"], 116)
            self.assertEqual(set(before), set(result["all_file_sha256"]))

    def test_refuses_final_seal_or_any_inference_namespace(self):
        for relative in ("physical_states/physical_collection_seal.json", "inference"):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); fixture(root)
                path = root / audit.NAMESPACE / relative
                if relative == "inference": path.mkdir()
                else: write_json(path, {})
                with self.assertRaisesRegex(audit.AuditError, "Refusing"):
                    audit.audit(root)

    def test_state_digest_and_paired_continuation_contracts(self):
        for change in ("state_digest", "identity", "continuation_missing", "continuation_flag", "continuation_status"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); data = fixture(root)
                state = audit.read_json(data["partial_state"])
                continuation = audit.read_json(data["partial_continuation"])
                if change == "state_digest":
                    state["state_at_authorization"]["time"] = 5.0; write_json(data["partial_state"], state)
                if change == "identity":
                    state["seed"] = 11099; write_json(data["partial_state"], state)
                if change == "continuation_missing": data["partial_continuation"].unlink()
                if change == "continuation_flag":
                    continuation["used_for_validity_label"] = True; write_json(data["partial_continuation"], continuation)
                if change == "continuation_status":
                    continuation["run_status"] = "paused"; write_json(data["partial_continuation"], continuation)
                with self.assertRaises(audit.AuditError): audit.audit(root)

    def test_native_pixels_dimensions_and_orphan_capture_are_checked(self):
        for change in ("pixel_digest", "dimensions", "orphan"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); data = fixture(root)
                state = audit.read_json(data["partial_state"])
                if change == "pixel_digest":
                    state["native_rgb"]["pixel_sha256"] = "0"*64; write_json(data["partial_state"], state)
                if change == "dimensions":
                    path = root / state["native_rgb"]["path"]
                    Image.new("RGB", (255, 256)).save(path)
                    state["native_rgb"]["sha256"] = audit.sha256(path); write_json(data["partial_state"], state)
                if change == "orphan":
                    path = data["physical"] / "native_rgb" / ("f"*20 + ".png")
                    Image.new("RGB", (256, 256)).save(path)
                with self.assertRaises(audit.AuditError): audit.audit(root)

    def test_blind_union_flags_and_metadata_but_not_judgment_adjudication(self):
        for change in ("flag", "duplicate", "missing", "metadata", "missing_field", "category_unchanged"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); data = fixture(root)
                annotations = audit.read_json(data["partial_annotation"])
                if change == "flag": annotations[audit.FLAGS[0]] = 0
                if change == "duplicate": annotations["records"].append(copy.deepcopy(annotations["records"][0]))
                if change == "missing": annotations["records"].pop()
                if change == "metadata": annotations["records"][0]["image"]["pixel_sha256"] = "0"*64
                if change == "missing_field": del annotations["records"][0]["image_grounded_rationale"]
                if change == "category_unchanged":
                    annotations["records"][0]["category"] = "clearly_visible_invalidity"
                    annotations["records"][0]["visible_fault_cue"] = "present"
                write_json(data["partial_annotation"], annotations)
                if change == "category_unchanged":
                    before = data["partial_annotation"].read_bytes()
                    self.assertTrue(audit.audit(root)["passed"])
                    self.assertEqual(before, data["partial_annotation"].read_bytes())
                else:
                    with self.assertRaises(audit.AuditError): audit.audit(root)

    def test_source_checkpoint_and_source_ledger_mismatches_reject(self):
        for change in ("checkpoint", "source_bytes", "paired_source", "missing_source_boundary"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); data = fixture(root)
                if change == "checkpoint":
                    checkpoint = audit.read_json(data["checkpoint"])
                    checkpoint["files"][audit.NAMESPACE + "/physical_states/source_11001.json"] = "0"*64
                    write_json(data["checkpoint"], checkpoint)
                if change == "source_bytes": (root / "scripts/collect_useful_veto_study.py").write_bytes(b"modified")
                if change == "paired_source":
                    state = audit.read_json(data["partial_state"])
                    state["source_native_rgb"]["dimensions"] = [128, 128]
                    write_json(data["partial_state"], state)
                if change == "missing_source_boundary":
                    path = data["physical"] / "source_11001.json"
                    source = audit.read_json(path); source["boundaries"].pop(); write_json(path, source)
                    checkpoint = audit.read_json(data["checkpoint"])
                    checkpoint["files"][path.relative_to(root).as_posix()] = audit.sha256(path)
                    write_json(data["checkpoint"], checkpoint)
                with self.assertRaises(audit.AuditError): audit.audit(root)

    def test_duplicate_json_keys_and_escaped_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "duplicate.json"; path.write_text('{"seed":11001,"seed":11002}')
            with self.assertRaisesRegex(audit.AuditError, "Duplicate JSON"): audit.read_json(path)
            with self.assertRaises(audit.AuditError): audit.path_in(root, "../not-allowed.json")

    def test_cli_emits_failure_json_without_creating_outputs(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch("sys.stdout", new_callable=io.StringIO) as stdout:
            root = Path(temporary)
            self.assertEqual(audit.main(["--root", str(root)]), 1)
            self.assertFalse(json.loads(stdout.getvalue())["passed"])
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
