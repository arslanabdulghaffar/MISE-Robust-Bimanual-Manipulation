"""Pure metadata and temporary SYNTHETIC RGB fixtures; no study access."""
from __future__ import annotations

import ast
import copy
import io
import json
from pathlib import Path
import random
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise import reviewer_round2_d_stage1_annotations as historical
from mise import reviewer_round2_d_stage1_annotations_v2 as a

AUTHORITY = "a" * 64
REVIEW = "b" * 64
SEEDS = (2000001, 2000002)
SECRET = b"synthetic-v2-only-secret-key-32bytes"
HISTORICAL_SHA = "b7541faf5786fc2052b31b1c1e8b01328f7cc4059868ec39d6e3c902b60051ba"


def fixture_documents(root):
    """Write only explicit SYNTHETIC fixtures in a caller-owned temp directory."""
    root, seeds = a._synthetic_root(root, SEEDS)
    rows = []
    for index, (seed, boundary, assignment) in enumerate(
            (s, b, x) for s in seeds for b in (3, 5) for x in ("sham", "disturbance")):
        image = Image.new("RGB", (256, 256), (index * 23, index * 19, index * 11))
        stream = io.BytesIO()
        image.save(stream, format="PNG")
        raw = stream.getvalue()
        rid = f"SYNTHETIC-{seed}-{boundary}-{assignment}"
        relative = f"{a.COLLECTION}/sources/source_{seed}/{rid}.png"
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        rows.append({"record_id": rid, "source_seed": seed, "split": "final_test",
                     "boundary": boundary, "assignment": assignment,
                     "generation_status": "GENERATED", "synthetic_fixture": True,
                     "native_image": relative, "native_image_sha256": a.digest(raw),
                     "decoded_rgb_sha256": a.digest(image.tobytes()),
                     "physical_validity": "INVALID", "failed_predicates": ["SYNTHETIC-hidden"],
                     "source_trajectory": f"SYNTHETIC-source-{seed}",
                     "snapshot_identity": f"SYNTHETIC-snapshot-{seed}-{boundary}",
                     "descendant_identity": rid})
    manifest = {"schema": "mise.D.boundary.records.v1", "purpose": "SYNTHETIC",
                "partition": "final_test", "protocol_sha256": AUTHORITY,
                "assigned_source_seeds": list(seeds), "assigned_slot_count": 8,
                "sealed_outcomes_read": False, "model_inference_calls": 0, "records": rows}
    audit = {"schema": "mise.D.data-seal.audit.v1", "purpose": "SYNTHETIC",
             "stage": "final_test", "status": "PASS_FIXED_ASSIGNMENT_INTEGRITY",
             "protocol_sha256": AUTHORITY, "all_assigned_slots_accounted": True,
             "sealed_outcomes_read": False, "model_imports_or_inference": False}
    seal = {"schema": "mise.D.stage1.population-validation.v1", "purpose": "SYNTHETIC",
            "status": "PASS", "stage": "final_test", "authority_sha256": AUTHORITY,
            "protocol_sha256": AUTHORITY, "review_protocol_sha256": REVIEW,
            "continuation_outcomes_read": False, "models_or_simulators_loaded": False,
            "scientific_effect_analysis": False}
    return manifest, audit, seal


def seal_documents(root, manifest, audit, seal):
    def write(relative, document):
        raw = a.json_bytes(document)
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"path": relative, "sha256": a.digest(raw), "bytes": len(raw)}

    manifest_descriptor = write(a.OBSERVATION_MANIFEST, manifest)
    audit["manifest"] = manifest_descriptor
    audit_descriptor = write(a.OBSERVATION_AUDIT, audit)
    seal.update(manifest=manifest_descriptor, observation_audit=audit_descriptor)
    seal_descriptor = write(a.OBSERVATION_SEAL, seal)
    return {"purpose": "SYNTHETIC", "authority_sha256": AUTHORITY, "review_protocol_sha256": REVIEW,
            "state": {"final_seal": {"stage1_validation": seal_descriptor,
                "outcome_seal": {"path": "NEVER_READ/continuation_outcome_seal.json", "sha256": "e" * 64}}}}


class NullTemplateTests(unittest.TestCase):
    def setUp(self):
        self.package = {"schema": "mise.D.blind.annotation.package.v1", "records": [
            {"opaque_id": "a" * 64, "native_RGB": "images/" + "a" * 64 + ".png",
             "boundary_definition": historical.BOUNDARY_DEFINITIONS[3]},
            {"opaque_id": "b" * 64, "native_RGB": "images/" + "b" * 64 + ".png",
             "boundary_definition": historical.BOUNDARY_DEFINITIONS[5]}]}
        self.package_hash = a.digest(a.json_bytes(self.package))
        self.template = a.template_document(self.package, self.package_hash)

    def completed_fixture(self):
        document = copy.deepcopy(self.template)
        document.update(annotation_status=a.COMPLETED, rater_id="SYNTHETIC-HUMAN-IDENTITY",
                        independent_blinded=True)
        for row in document["records"]:
            row.update(category="OBSERVABILITY_UNDETERMINED", cue="uncertain",
                       target_visibility="uncertain", rationale="SYNTHETIC validation of a future human form.")
        return document

    def test_all_response_fields_are_literal_null(self):
        for row in self.template["records"]:
            self.assertEqual(set(row), historical.ANNOTATION_KEYS)
            for field in a.RESPONSE_FIELDS:
                self.assertIsNone(row[field])

    def test_no_human_identity_or_independence_fabricated(self):
        self.assertIsNone(self.template["rater_id"])
        self.assertIs(self.template["independent_blinded"], False)
        self.assertEqual(self.template["annotation_status"], a.UNANSWERED)

    def test_unanswered_validation_does_not_derive_human_judgment(self):
        report = a.validate_template_or_response(self.template, self.package,
                                                 package_sha256=self.package_hash)
        self.assertEqual(report["annotation_status"], "UNANSWERED_TEMPLATE")
        self.assertFalse(report["human_response_provided"])
        self.assertFalse(report["scientific_eligibility_derived"])

    def test_completed_undetermined_and_uncertainty_are_valid_future_judgments(self):
        report = a.validate_template_or_response(self.completed_fixture(), self.package,
                                                 expected_rater_id="SYNTHETIC-HUMAN-IDENTITY")
        self.assertEqual(report["annotation_status"], "COMPLETED")
        self.assertTrue(report["human_response_provided"])
        self.assertFalse(report["scientific_eligibility_derived"])

    def test_uncertainty_placeholders_cannot_masquerade_as_unanswered(self):
        for field, value in (("category", "OBSERVABILITY_UNDETERMINED"), ("cue", "uncertain"),
                             ("target_visibility", "uncertain"), ("rationale", "")):
            with self.subTest(field=field):
                document = copy.deepcopy(self.template)
                document["records"][0][field] = value
                with self.assertRaises(PermissionError):
                    a.validate_template_or_response(document, self.package)

    def test_unanswered_cannot_assert_rater_or_independence(self):
        for key, value in (("rater_id", "SYNTHETIC-person"), ("independent_blinded", True)):
            document = copy.deepcopy(self.template)
            document[key] = value
            with self.assertRaises(PermissionError): a.validate_template_or_response(document, self.package)

    def test_completed_requires_confirmed_identity(self):
        with self.assertRaises(PermissionError):
            a.validate_template_or_response(self.completed_fixture(), self.package)
        with self.assertRaises(PermissionError):
            a.validate_template_or_response(self.completed_fixture(), self.package, expected_rater_id="OTHER")

    def test_completed_requires_human_blinded_attestation(self):
        for key, value in (("rater_kind", "AI"), ("rater_id", None), ("independent_blinded", False)):
            document = self.completed_fixture()
            document[key] = value
            with self.assertRaises(PermissionError):
                a.validate_template_or_response(document, self.package, expected_rater_id="SYNTHETIC-HUMAN-IDENTITY")

    def test_completed_requires_nonnull_frozen_choices_and_rationale(self):
        for field in a.RESPONSE_FIELDS:
            for value in (None, "", "NOT_A_CHOICE" if field != "rationale" else " "):
                with self.subTest(field=field, value=value):
                    document = self.completed_fixture()
                    document["records"][0][field] = value
                    with self.assertRaises(PermissionError):
                        a.validate_template_or_response(document, self.package,
                            expected_rater_id="SYNTHETIC-HUMAN-IDENTITY")

    def test_all_frozen_categories_remain_valid_completed_answers(self):
        for category in historical.CATEGORIES:
            document = self.completed_fixture()
            document["records"][0]["category"] = category
            a.validate_template_or_response(document, self.package, expected_rater_id="SYNTHETIC-HUMAN-IDENTITY")

    def test_missing_duplicate_or_unassigned_id_rejected(self):
        for mutation in ("missing", "duplicate", "foreign"):
            document = copy.deepcopy(self.template)
            if mutation == "missing": document["records"].pop()
            elif mutation == "duplicate": document["records"].append(document["records"][0])
            else: document["records"][0]["opaque_id"] = "f" * 64
            with self.assertRaises(PermissionError): a.validate_template_or_response(document, self.package)

    def test_privileged_response_fields_rejected(self):
        for key in ("source_seed", "assignment", "physical_validity", "outcome", "model_prediction"):
            document = copy.deepcopy(self.template)
            document["records"][0][key] = "forbidden"
            with self.assertRaises(PermissionError): a.validate_template_or_response(document, self.package)

    def test_unknown_status_and_schema_fail_closed(self):
        for key, value in (("annotation_status", "PARTIAL"), ("schema", "v1"), ("instructions", "changed")):
            document = copy.deepcopy(self.template)
            document[key] = value
            with self.assertRaises(PermissionError): a.validate_template_or_response(document, self.package)

    def test_wrong_public_hash_rejected(self):
        with self.assertRaises(PermissionError): a.template_document(self.package, "f" * 64)
        with self.assertRaises(PermissionError):
            a.validate_template_or_response(self.template, self.package, package_sha256="f" * 64)

    def test_frozen_rubric_is_unchanged(self):
        self.assertIs(a.rubric_document, historical.rubric_document)
        self.assertEqual(a.json_bytes(a.rubric_document()), historical.json_bytes(historical.rubric_document()))

    def test_historical_exporter_bytes_unchanged(self):
        self.assertEqual(a.digest(Path(historical.__file__).read_bytes()), HISTORICAL_SHA)

    def test_historical_template_still_uses_original_defaults(self):
        original = historical.template_document(self.package, self.package_hash)
        self.assertEqual(original["records"][0]["category"], "OBSERVABILITY_UNDETERMINED")
        self.assertEqual(original["records"][0]["cue"], "uncertain")
        self.assertEqual(original["records"][0]["rationale"], "")

    def test_private_publisher_reuses_exact_code_with_only_template_binding_changed(self):
        publisher = a._private_publisher()
        self.assertIs(publisher.__code__, historical._publish.__code__)
        original = historical._publish.__globals__
        self.assertEqual(set(publisher.__globals__), set(original))
        differences = {key for key in original if publisher.__globals__[key] is not original[key]}
        self.assertEqual(differences, {"template_document"})
        self.assertIs(publisher.__globals__["template_document"], a.template_document)
        self.assertIs(original["template_document"], historical.template_document)


class SyntheticExportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="mise-synthetic-null-v2-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.manifest, self.audit, self.seal = fixture_documents(self.root)
        self.permit = seal_documents(self.root, self.manifest, self.audit, self.seal)

    def export(self):
        return a.export_synthetic_annotations(root=self.root, permit=self.permit,
                                              expected_seeds=SEEDS, secret=SECRET)

    def read_inputs(self):
        return a._read_observation_inputs(self.root / a.OBSERVATION_SEAL, self.permit,
            root=self.root, purpose="SYNTHETIC", expected_seeds=SEEDS)

    def test_full_temporary_export_null_templates_unchanged_rubric_native_bytes(self):
        result = self.export()
        provenance = json.loads((self.root / result["path"]).read_bytes())
        self.assertEqual(provenance["schema"], "mise.D.stage1.blind-export.provenance.v1")
        self.assertEqual(provenance["purpose"], "SYNTHETIC")
        self.assertEqual(provenance["staffing_status"], a.STAFFING)
        self.assertEqual(provenance["annotator_ids"], [])
        self.assertFalse(provenance["human_annotations_performed"])
        self.assertFalse(provenance["continuation_outcomes_consumed"])
        mapping = json.loads((self.root / a.PRIVATE_OUTPUT / "private-map.json").read_bytes())
        native = {row["opaque_id"]: (self.root / row["native_image"]).read_bytes() for row in mapping["records"]}
        for number in (1, 2):
            directory = self.root / a.PUBLIC_OUTPUT / f"annotator_{number}"
            package = json.loads((directory / "manifest.json").read_bytes())
            template = json.loads((directory / "annotation-template.json").read_bytes())
            a.validate_template_or_response(template, package)
            self.assertEqual((directory / "rubric.json").read_bytes(), historical.json_bytes(historical.rubric_document()))
            for row in package["records"]:
                self.assertEqual((directory / row["native_RGB"]).read_bytes(), native[row["opaque_id"]])

    def test_public_private_permissions_and_isolation(self):
        self.export()
        private = self.root / a.PRIVATE_OUTPUT
        public = self.root / a.PUBLIC_OUTPUT
        self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o700)
        for path in private.iterdir(): self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertFalse((public / "private-map.json").exists())
        for path in public.rglob("*.json"):
            text = path.read_text()
            for forbidden in ("2000001", "2000002", "SYNTHETIC-hidden", "physical_validity", "source_seed", "disturbance", "sham"):
                self.assertNotIn(forbidden, text)

    def test_two_orders_same_population_and_no_global_random_state_change(self):
        before = random.getstate()
        self.export()
        self.assertEqual(random.getstate(), before)
        orders = []
        for number in (1, 2):
            package = json.loads((self.root / a.PUBLIC_OUTPUT / f"annotator_{number}" / "manifest.json").read_bytes())
            orders.append([row["opaque_id"] for row in package["records"]])
        self.assertEqual(set(orders[0]), set(orders[1]))
        self.assertNotEqual(orders[0], orders[1])

    def test_export_never_reads_or_hashes_outcome_seal_or_model_paths(self):
        original = Path.read_bytes
        reads = []

        def guarded(path):
            self.assertNotIn("outcome", str(path).lower())
            self.assertNotIn("checkpoint", str(path).lower())
            reads.append(path)
            return original(path)

        with patch.object(Path, "read_bytes", guarded): self.export()
        self.assertTrue(reads)

    def test_reader_opens_exactly_three_observation_documents(self):
        original = Path.read_bytes
        reads = []

        def guarded(path):
            reads.append(path)
            return original(path)

        with patch.object(Path, "read_bytes", guarded): self.read_inputs()
        self.assertEqual(reads, [self.root / relative for relative in
                                (a.OBSERVATION_SEAL, a.OBSERVATION_AUDIT, a.OBSERVATION_MANIFEST)])

    def test_outcome_descriptor_in_state_is_never_consumed_even_if_absent(self):
        self.permit["state"]["final_seal"]["outcome_seal"] = {"path": "/NEVER_OPEN/outcome.json", "sha256": "invalid"}
        self.export()

    def test_raw_outcome_keys_fail_before_publication(self):
        for key in ("outcome", "success", "task_success", "recovery_result", "outcome_seal"):
            with self.subTest(key=key):
                manifest = copy.deepcopy(self.manifest)
                manifest["records"][0][key] = {"value": "FORBIDDEN"}
                self.permit = seal_documents(self.root, manifest, self.audit, self.seal)
                with self.assertRaises(PermissionError): self.export()
                self.assertFalse((self.root / a.PUBLIC_OUTPUT).exists())

    def test_outcome_reference_fails_before_read(self):
        self.permit["state"]["final_seal"]["stage1_validation"]["path"] = "NEVER_READ/outcome_seal.json"
        with patch.object(Path, "read_bytes", side_effect=AssertionError("No file read permitted")):
            with self.assertRaises(PermissionError): self.read_inputs()

    def test_false_isolation_flags_fail(self):
        for key in ("continuation_outcomes_read", "models_or_simulators_loaded", "scientific_effect_analysis"):
            seal = copy.deepcopy(self.seal)
            seal[key] = True
            self.permit = seal_documents(self.root, self.manifest, self.audit, seal)
            with self.assertRaises(PermissionError): self.read_inputs()

    def test_missing_or_changed_observation_binding_fails(self):
        self.permit["state"]["final_seal"]["stage1_validation"]["sha256"] = "f" * 64
        with self.assertRaises(PermissionError): self.read_inputs()

    def test_missing_accounted_source_slot_fails(self):
        self.manifest["records"].pop()
        self.permit = seal_documents(self.root, self.manifest, self.audit, self.seal)
        with self.assertRaises(PermissionError): self.read_inputs()

    def test_synthetic_root_cannot_be_repository_or_nonexistent(self):
        for root in (a.ROOT, self.root / "does-not-exist", None):
            with self.assertRaises(PermissionError):
                a.export_synthetic_annotations(root=root, permit=self.permit, expected_seeds=SEEDS, secret=SECRET)

    def test_synthetic_namespace_rejects_reserved_scientific_seed_arguments(self):
        with self.assertRaises(PermissionError):
            a.export_synthetic_annotations(root=self.root, permit=self.permit,
                                           expected_seeds=(14131,), secret=SECRET)

    def test_synthetic_path_cannot_use_scientific_purpose(self):
        self.permit["purpose"] = "SCIENTIFIC"
        with self.assertRaises(PermissionError): self.export()

    def test_live_reader_cannot_use_temporary_root(self):
        with self.assertRaises(PermissionError):
            a._read_observation_inputs(self.root / a.OBSERVATION_SEAL, self.permit,
                                       root=self.root, purpose="SCIENTIFIC")

    def test_overwrite_is_forbidden(self):
        self.export()
        with self.assertRaises(PermissionError): self.export()

    def test_image_path_cannot_escape_source_namespace(self):
        self.manifest["records"][0]["native_image"] = "../../outside.png"
        self.permit = seal_documents(self.root, self.manifest, self.audit, self.seal)
        with self.assertRaises(PermissionError): self.export()

    def test_live_entrypoint_uses_versioned_authorizer_and_denies_before_data_read(self):
        runtime = types.ModuleType("mise.reviewer_round2_d_stage1_final_test_runtime")
        seen = []

        def deny(operation, authority_path, *, output):
            seen.append((operation, authority_path, output))
            raise PermissionError("Implementation-only phase: no live export")

        runtime.authorize_operation = deny
        with patch.dict(sys.modules, {runtime.__name__: runtime}):
            with patch.object(Path, "read_bytes", side_effect=AssertionError("No scientific data may be opened")):
                with self.assertRaises(PermissionError):
                    a.export_annotations(authority_path="SYNTHETIC-no-live-authority", observation_seal=a.OBSERVATION_SEAL,
                        public_output=a.PUBLIC_OUTPUT, private_output=a.PRIVATE_OUTPUT)
        self.assertEqual(seen[0][0], "BLIND_ANNOTATION_EXPORT")

    def test_module_has_no_model_or_simulation_imports(self):
        tree = ast.parse(Path(a.__file__).read_text())
        modules = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): modules.extend(alias.name for alias in node.names)
            if isinstance(node, ast.ImportFrom): modules.append(node.module or "")
        for module in modules:
            self.assertFalse(any(token in module for token in ("torch", "mujoco", "numpy", "pickle", "training", "models")))


if __name__ == "__main__":
    unittest.main()
