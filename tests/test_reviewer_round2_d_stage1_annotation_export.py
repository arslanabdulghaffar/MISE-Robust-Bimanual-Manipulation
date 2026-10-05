"""Pure SYNTHETIC temporary PNG/metadata fixtures; no scientific observations."""
from __future__ import annotations

import ast
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import random
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from PIL import Image, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise import reviewer_round2_d_stage1_annotations as a

AUTHORITY = "a" * 64
REVIEW = "b" * 64
SECRET = b"synthetic-only-private-order-key-32-bytes"


def fixtures():
    rows, raw_by_record = [], {}
    for index, (seed, boundary, assignment) in enumerate((s, b, x)
            for s in (2000001, 2000002) for b in (3, 5) for x in ("sham", "disturbance")):
        image = Image.new("RGB", (256, 256), (index * 21, index * 17, index * 13))
        stream = io.BytesIO(); image.save(stream, format="PNG"); raw = stream.getvalue()
        rid = f"SYNTHETIC-{seed}-{boundary}-{assignment}"
        row = {"record_id": rid, "source_seed": seed, "split": "final_test", "boundary": boundary,
               "assignment": assignment, "generation_status": "GENERATED", "synthetic_fixture": True,
               "native_image": f"SYNTHETIC-fixtures/{rid}.png", "native_image_sha256": a.digest(raw),
               "decoded_rgb_sha256": a.digest(image.tobytes()), "physical_validity": "INVALID",
               "failed_predicates": ["SYNTHETIC-private-predicate"], "source_trajectory": f"SYNTHETIC-source-{seed}",
               "snapshot_identity": f"SYNTHETIC-snapshot-{seed}-{boundary}", "descendant_identity": rid}
        rows.append(row); raw_by_record[rid] = raw
    manifest = {"schema": "mise.D.boundary.records.v1", "purpose": "SYNTHETIC", "partition": "final_test",
                "protocol_sha256": AUTHORITY, "assigned_source_seeds": [2000001, 2000002], "assigned_slot_count": 8,
                "sealed_outcomes_read": False, "model_inference_calls": 0, "records": rows}
    return manifest, raw_by_record


class BlindStage1ExportTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.raw = fixtures()

    def validate(self, manifest=None):
        return a.validate_observation_manifest(manifest or self.manifest, purpose="SYNTHETIC",
                                               authority_sha256=AUTHORITY, expected_seeds=[2000001, 2000002])

    def prepared(self):
        records = self.validate()
        packages, mapping = a.build_blind_packages(records, secret=SECRET)
        images = {row["opaque_id"]: self.raw[row["record_id"]] for row in mapping["records"]}
        return packages, mapping, images

    def test_complete_synthetic_observation_contract_passes(self):
        self.assertEqual(len(self.validate()), 8)

    def test_train_validation_input_rejected(self):
        self.manifest["partition"] = "train_validation"
        with self.assertRaises(PermissionError): self.validate()

    def test_wrong_authority_rejected(self):
        self.manifest["protocol_sha256"] = "f" * 64
        with self.assertRaises(PermissionError): self.validate()

    def test_missing_assignment_not_silently_dropped(self):
        self.manifest["records"].pop()
        with self.assertRaises(PermissionError): self.validate()

    def test_duplicate_assignment_rejected(self):
        self.manifest["records"][-1] = copy.deepcopy(self.manifest["records"][0])
        with self.assertRaises(PermissionError): self.validate()

    def test_unattempted_and_integrity_failure_rejected(self):
        for status in ("ASSIGNED", "INTEGRITY_FAILURE"):
            with self.subTest(status=status):
                bad = copy.deepcopy(self.manifest); bad["records"][0]["generation_status"] = status
                with self.assertRaises(PermissionError): self.validate(bad)

    def test_missing_terminal_observations_accounted_not_exported(self):
        for row in self.manifest["records"][:2]: row["generation_status"] = "BOUNDARY_UNREACHED"
        packages, mapping = a.build_blind_packages(self.validate(), secret=SECRET)
        self.assertEqual(len(packages["annotator_1"]["records"]), 6)
        self.assertEqual(len(mapping["records"]), 6)

    def test_synthetic_fixture_marker_required(self):
        self.manifest["records"][0]["synthetic_fixture"] = False
        with self.assertRaises(PermissionError): self.validate()

    def test_synthetic_images_never_use_scientific_environment_ids(self):
        self.manifest["records"][0]["source_seed"] = 14131
        with self.assertRaises(PermissionError): self.validate()

    def test_outcome_fields_rejected_even_nested(self):
        for key in ("eventual_task_success", "continuation", "recovery_outcome", "model_predictions"):
            with self.subTest(key=key):
                bad = copy.deepcopy(self.manifest); bad["metadata"] = {key: {"value": 1}}
                with self.assertRaises(PermissionError): self.validate(bad)

    def test_outcome_descriptor_rejected_without_opening(self):
        bad = copy.deepcopy(self.manifest)
        bad["source_file_bindings"] = [{"path": "never-open/sealed_outcomes/private.json", "sha256": "a" * 64}]
        with patch.object(Path, "read_bytes", side_effect=AssertionError("No I/O allowed")):
            with self.assertRaises(PermissionError): self.validate(bad)

    def test_outcome_seal_input_path_rejected_before_authority_or_io(self):
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Outcome must not be opened")):
            with self.assertRaises(PermissionError):
                a.export_annotations(authority_path="unused", observation_seal="data/continuation_outcome_seal.json",
                    public_output=a.PUBLIC_OUTPUT, private_output=a.PRIVATE_OUTPUT)

    def test_false_no_outcome_attestation_rejected(self):
        self.manifest["sealed_outcomes_read"] = True
        with self.assertRaises(PermissionError): self.validate()

    def test_model_predictions_attestation_rejected(self):
        self.manifest["model_inference_calls"] = 1
        with self.assertRaises(PermissionError): self.validate()

    def test_public_manifests_are_exact_whitelists(self):
        packages, mapping, _ = self.prepared()
        for package in packages.values():
            self.assertEqual(set(package), {"schema", "records"})
            for row in package["records"]:
                self.assertEqual(set(row), a.PUBLIC_KEYS)
            serialized = json.dumps(package)
            for token in ("2000001", "2000002", "sham", "disturbance", "physical_validity", "failed_predicates", "SYNTHETIC-private"):
                self.assertNotIn(token, serialized)
        self.assertFalse(mapping["for_annotators"])

    def test_independent_orderings_share_ids_not_source_order(self):
        packages, _, _ = self.prepared()
        left = [r["opaque_id"] for r in packages["annotator_1"]["records"]]
        right = [r["opaque_id"] for r in packages["annotator_2"]["records"]]
        self.assertEqual(set(left), set(right)); self.assertNotEqual(left, right)

    def test_keyed_randomization_does_not_consume_global_rng(self):
        before = random.getstate(); self.prepared(); self.assertEqual(random.getstate(), before)

    def test_private_mapping_contains_state_identity_only(self):
        _, mapping, _ = self.prepared()
        self.assertEqual(mapping["staffing_status"], a.STAFFING)
        self.assertEqual(mapping["annotator_ids"], [])
        for row in mapping["records"]:
            self.assertIn("source_seed", row)
            self.assertNotIn("physical_validity", row)
            self.assertNotIn("assignment", row)
            self.assertNotIn("eventual_task_success", row)

    def test_unassigned_humans_remain_blank(self):
        package = self.prepared()[0]["annotator_1"]
        template = a.template_document(package, "c" * 64)
        self.assertIsNone(template["rater_id"]); self.assertFalse(template["independent_blinded"])
        self.assertTrue(all(set(row) == a.ANNOTATION_KEYS for row in template["records"]))

    def test_frozen_rubric_categories_preserved(self):
        rubric = a.rubric_document()
        self.assertEqual(rubric["categories"], list(a.CATEGORIES))
        self.assertEqual(rubric["boundary_definitions"], list(a.BOUNDARY_DEFINITIONS.values()))

    def test_native_png_hash_and_size_pass(self):
        row = self.manifest["records"][0]; raw = self.raw[row["record_id"]]
        self.assertEqual(a.native_png(raw, expected_sha256=row["native_image_sha256"],
            expected_decoded_sha256=row["decoded_rgb_sha256"]), raw)

    def test_changed_native_or_decoded_hash_fails(self):
        row = self.manifest["records"][0]; raw = self.raw[row["record_id"]]
        for native, decoded in (("f" * 64, row["decoded_rgb_sha256"]), (row["native_image_sha256"], "f" * 64)):
            with self.assertRaises(PermissionError): a.native_png(raw, expected_sha256=native, expected_decoded_sha256=decoded)

    def test_non_native_size_fails(self):
        image = Image.new("RGB", (128, 128)); stream = io.BytesIO(); image.save(stream, format="PNG")
        with self.assertRaises(PermissionError): a.native_png(stream.getvalue(), expected_sha256=a.digest(stream.getvalue()), expected_decoded_sha256=a.digest(image.tobytes()))

    def test_png_metadata_leak_rejected(self):
        image = Image.new("RGB", (256, 256)); meta = PngImagePlugin.PngInfo(); meta.add_text("source_seed", "SYNTHETIC-private")
        stream = io.BytesIO(); image.save(stream, format="PNG", pnginfo=meta)
        with self.assertRaises((PermissionError, ValueError)):
            a.native_png(stream.getvalue(), expected_sha256=a.digest(stream.getvalue()), expected_decoded_sha256=a.digest(image.tobytes()))

    def test_temporary_synthetic_export_has_private_permissions(self):
        packages, mapping, images = self.prepared()
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-blind-") as directory:
            base = Path(directory); public, private = base / "public", base / "private"
            result = a._publish(packages, mapping, images, public_output=public, private_output=private,
                                provenance={"purpose": "SYNTHETIC"}, purpose="SYNTHETIC")
            self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o700)
            for path in private.iterdir(): self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertFalse((public / "private-map.json").exists())
            self.assertEqual(json.loads(Path(result["path"]).read_text())["purpose"], "SYNTHETIC")
            for number in (1, 2):
                pkg = json.loads((public / f"annotator_{number}" / "manifest.json").read_text())
                a.validate_public_package(pkg)
                for row in pkg["records"]:
                    self.assertEqual((public / f"annotator_{number}" / row["native_RGB"]).read_bytes(), images[row["opaque_id"]])

    def test_private_inside_public_rejected_before_publication(self):
        packages, mapping, images = self.prepared()
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-blind-") as directory:
            base = Path(directory); public = base / "public"
            with self.assertRaises(PermissionError):
                a._publish(packages, mapping, images, public_output=public, private_output=public / "private",
                           provenance={"purpose": "SYNTHETIC"}, purpose="SYNTHETIC")
            self.assertFalse(public.exists())

    def test_output_overwrite_rejected(self):
        packages, mapping, images = self.prepared()
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-blind-") as directory:
            base = Path(directory); (base / "public").mkdir()
            with self.assertRaises(PermissionError):
                a._publish(packages, mapping, images, public_output=base / "public", private_output=base / "private",
                           provenance={"purpose": "SYNTHETIC"}, purpose="SYNTHETIC")
            self.assertFalse((base / "private").exists())

    def test_missing_prevalidated_image_rejected_before_publication(self):
        packages, mapping, images = self.prepared(); images.pop(next(iter(images)))
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-blind-") as directory:
            base = Path(directory)
            with self.assertRaises(PermissionError):
                a._publish(packages, mapping, images, public_output=base / "public", private_output=base / "private",
                           provenance={"purpose": "SYNTHETIC"}, purpose="SYNTHETIC")
            self.assertFalse((base / "private").exists())

    def test_ledger_observation_seal_missing_blocks_before_read(self):
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Missing barrier must block I/O")):
            with self.assertRaises(PermissionError): a._read_observation_inputs(a.ROOT / a.OBSERVATION_SEAL, {"state": {}})

    def test_ledger_outcome_descriptor_blocks_before_read(self):
        permit = {"state": {"final_seal": {"stage1_validation": {"path": "sealed_outcomes/manifest.json", "sha256": "a" * 64}}}}
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Outcome must not be read")):
            with self.assertRaises(PermissionError): a._read_observation_inputs(a.ROOT / a.OBSERVATION_SEAL, permit)

    def test_seal_hash_mismatch_fails_without_reading_outcomes(self):
        permit = {"state": {"final_seal": {"stage1_validation": {"path": a.OBSERVATION_SEAL, "sha256": "f" * 64},
                                                    "outcome_seal": {"path": "must-not-read/outcomes.json"}}}}
        with patch.object(Path, "read_bytes", return_value=b'{"purpose":"SYNTHETIC"}') as reader:
            with self.assertRaises(PermissionError): a._read_observation_inputs(a.ROOT / a.OBSERVATION_SEAL, permit)
        self.assertEqual(reader.call_count, 1)

    def static_seal_fixture(self, *, seal_change=None, audit_change=None):
        # Static population/descriptor checking only: no scientific images,
        # physical labels, states or real paths are constructed or read.
        rows = [{"record_id": f"SYNTHETIC-metadata-{seed}-{boundary}-{assignment}", "source_seed": seed,
                 "split": "final_test", "boundary": boundary, "assignment": assignment,
                 "generation_status": "BOUNDARY_UNREACHED", "synthetic_fixture": True}
                for seed in range(14131, 14181) for boundary in (3, 5) for assignment in ("sham", "disturbance")]
        manifest = {"schema": "mise.D.boundary.records.v1", "purpose": "SCIENTIFIC", "partition": "final_test",
                    "test_fixture_purpose": "SYNTHETIC", "protocol_sha256": AUTHORITY,
                    "assigned_source_seeds": list(range(14131, 14181)), "assigned_slot_count": 200,
                    "sealed_outcomes_read": False, "model_inference_calls": 0, "records": rows}
        encoded = {a.OBSERVATION_MANIFEST: a.json_bytes(manifest)}
        def descriptor(path):
            return {"path": path, "sha256": a.digest(encoded[path]), "bytes": len(encoded[path])}
        audit = {"schema": "mise.D.data-seal.audit.v1", "purpose": "SCIENTIFIC", "stage": "final_test",
                 "status": "PASS_FIXED_ASSIGNMENT_INTEGRITY", "protocol_sha256": AUTHORITY,
                 "test_fixture_purpose": "SYNTHETIC", "all_assigned_slots_accounted": True,
                 "sealed_outcomes_read": False, "model_imports_or_inference": False,
                 "manifest": descriptor(a.OBSERVATION_MANIFEST)}
        audit.update(audit_change or {})
        encoded[a.OBSERVATION_AUDIT] = a.json_bytes(audit)
        seal = {"schema": "mise.D.stage1.population-validation.v1", "purpose": "SCIENTIFIC", "stage": "final_test",
                "status": "PASS", "authority_sha256": AUTHORITY, "protocol_sha256": AUTHORITY,
                "test_fixture_purpose": "SYNTHETIC", "review_protocol_sha256": REVIEW,
                "continuation_outcomes_read": False, "models_or_simulators_loaded": False, "scientific_effect_analysis": False,
                "manifest": descriptor(a.OBSERVATION_MANIFEST), "observation_audit": descriptor(a.OBSERVATION_AUDIT)}
        seal.update(seal_change or {})
        encoded[a.OBSERVATION_SEAL] = a.json_bytes(seal)
        permit = {"authority_sha256": AUTHORITY, "review_protocol_sha256": REVIEW,
                  "state": {"final_seal": {"stage1_validation": descriptor(a.OBSERVATION_SEAL),
                            "outcome_seal": {"path": "must-never-open/outcomes.json", "sha256": "f" * 64}}}}
        return encoded, permit

    def read_static_fixture(self, encoded, permit):
        opened = []
        def read(path):
            relative = str(path.relative_to(a.ROOT)); opened.append(relative)
            if relative not in encoded: raise AssertionError("Unapproved fixture read: " + relative)
            return encoded[relative]
        with patch.object(Path, "read_bytes", read):
            result = a._read_observation_inputs(a.ROOT / a.OBSERVATION_SEAL, permit)
        return result, opened

    def test_positive_sealed_observation_reads_exact_three_metadata_inputs(self):
        encoded, permit = self.static_seal_fixture()
        (records, provenance), opened = self.read_static_fixture(encoded, permit)
        self.assertEqual(len(records), 200)
        self.assertEqual(opened, [a.OBSERVATION_SEAL, a.OBSERVATION_AUDIT, a.OBSERVATION_MANIFEST])
        self.assertFalse(provenance["continuation_outcome_seal_read_or_hashed"])

    def test_observation_seal_cannot_claim_analysis_or_outcome_use(self):
        for flag in ("continuation_outcomes_read", "models_or_simulators_loaded", "scientific_effect_analysis"):
            encoded, permit = self.static_seal_fixture(seal_change={flag: True})
            with self.subTest(flag=flag), self.assertRaises(PermissionError): self.read_static_fixture(encoded, permit)

    def test_observation_audit_must_bind_same_manifest(self):
        encoded, permit = self.static_seal_fixture(audit_change={"manifest": {"path": "outcomes.json", "sha256": "f" * 64}})
        with self.assertRaises(PermissionError): self.read_static_fixture(encoded, permit)

    def test_seal_outcome_reference_is_rejected_before_following(self):
        encoded, permit = self.static_seal_fixture(seal_change={"outcome_seal": {"path": "must-never-open/outcomes.json"}})
        with self.assertRaises(PermissionError): self.read_static_fixture(encoded, permit)

    def test_nonfinal_or_unsealed_observation_audit_rejected(self):
        for change in ({"stage": "train_validation"}, {"status": "ASSIGNED"}, {"authority_sha256": "f" * 64}):
            encoded, permit = self.static_seal_fixture(seal_change=change)
            with self.subTest(change=change), self.assertRaises(PermissionError): self.read_static_fixture(encoded, permit)

    def test_blind_export_permission_works_while_analysis_false(self):
        # Permission/dispatch test only: all file reading and publication mocked;
        # no scientific artifact or observation is constructed.
        calls = []
        def authorize(operation, authority_path, *, output):
            calls.append(operation)
            self.assertEqual(operation, "BLIND_ANNOTATION_EXPORT")
            return {"purpose": "SCIENTIFIC", "authority_sha256": AUTHORITY, "review_protocol_sha256": REVIEW,
                    "document": {"scientific_analysis_authorized": False}}
        module = types.ModuleType("mise.reviewer_round2_d_stage1_authority"); module.authorize_operation = authorize
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-permission-") as directory:
            root = Path(directory)
            with patch.object(a, "ROOT", root), patch.dict(sys.modules, {module.__name__: module}), \
                 patch.object(a, "_read_observation_inputs", return_value=([], {"observation_inputs": []})), \
                 patch.object(a, "_publish", return_value={"path": str(root / a.PRIVATE_OUTPUT / "export_provenance.json"), "sha256": "f" * 64}):
                a.export_annotations(authority_path="SYNTHETIC-mocked-authority", observation_seal=a.OBSERVATION_SEAL,
                                     public_output=a.PUBLIC_OUTPUT, private_output=a.PRIVATE_OUTPUT)
        self.assertEqual(calls, ["BLIND_ANNOTATION_EXPORT"])

    def test_export_permission_cannot_request_analysis(self):
        source = Path(a.__file__).read_text(); tree = ast.parse(source)
        names = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                 and node.func.id == "authorize_operation"]
        self.assertEqual(len(names), 1)
        self.assertEqual(ast.literal_eval(names[0].args[0]), "BLIND_ANNOTATION_EXPORT")
        self.assertNotIn('authorize("analysis"', source)

    def test_runtime_module_has_no_scientific_model_or_simulator_import(self):
        tree = ast.parse(Path(a.__file__).read_text())
        modules = {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        modules |= {name.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for name in node.names}
        self.assertFalse(modules & {"torch", "torchvision", "mujoco", "numpy", "pickle", "gzip"})


if __name__ == "__main__":
    unittest.main()
