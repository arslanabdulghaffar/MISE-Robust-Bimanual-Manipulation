"""Synthetic ingestion tests; never use scientific images or human responses."""
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise import annotation_ui_store as ui
from mise import reviewer_round2_d_annotation_ingestion_v1 as ingestion
from mise import reviewer_round2_d_stage1_annotations_v2 as forms
from annotation_ui_fixtures import make_fixture, complete_row


class PairTests(unittest.TestCase):
    def setUp(self):
        rows = [{"opaque_id": hashlib.sha256(f"SYNTHETIC-{i}".encode()).hexdigest(),
                 "boundary_definition": forms.frozen.BOUNDARY_DEFINITIONS[3]}
                for i in range(200)]
        for row in rows:
            row["native_RGB"] = f"images/{row['opaque_id']}.png"
        self.packages = {role: {"schema": "mise.D.blind.annotation.package.v1",
                               "records": deepcopy(rows if role == "A" else list(reversed(rows)))}
                         for role in ("A", "B")}
        self.ids = {role: "SYNTHETIC-HUMAN-" + role for role in ("A", "B")}
        self.images = {role: {row["opaque_id"]: {"sha256": row["opaque_id"], "bytes": 100}
                              for row in rows} for role in ("A", "B")}
        self.responses = {}
        for role, package in self.packages.items():
            doc = forms.template_document(package, forms.digest(forms.json_bytes(package)))
            doc.update(annotation_status=forms.COMPLETED, rater_id=self.ids[role], independent_blinded=True)
            doc["records"] = [complete_row(row["opaque_id"], category="CURRENT_IMAGE_OBSERVABLE",
                                            cue="present", target_visibility="visible")
                              for row in package["records"]]
            self.responses[role] = doc

    def run_pair(self, **extra):
        return ingestion.validate_pair(self.packages, self.responses, self.ids, self.images, **extra)

    def disputed(self):
        self.responses["B"]["records"][0]["cue"] = "uncertain"
        return self.responses["B"]["records"][0]["opaque_id"]

    def adjudication(self, opaque, identity="SYNTHETIC-THIRD"):
        return {"schema": ingestion.ADJUDICATION_SCHEMA, "annotation_status": forms.COMPLETED,
                "rater_id": identity, "rater_kind": "HUMAN", "independent_blinded": True,
                "records": [complete_row(opaque, category="CURRENT_IMAGE_OBSERVABLE",
                                         cue="present", target_visibility="visible")]}

    def test_opposite_order_different_package_hashes_match_by_id_without_mutation(self):
        before = deepcopy((self.packages, self.responses, self.images))
        self.assertNotEqual(self.responses["A"]["public_package_sha256"],
                            self.responses["B"]["public_package_sha256"])
        result = self.run_pair()
        self.assertEqual(result["agreement"]["all_fields_agree_count"], 200)
        self.assertTrue(result["scientific_annotation_complete"])
        self.assertEqual(before, (self.packages, self.responses, self.images))
        result["reconciliation"]["records"][0]["original_annotations"][0]["rationale"] = "changed derived copy"
        self.assertEqual(before[1], self.responses)

    def test_disagreement_and_uncertainty_preserved_with_200_denominator(self):
        opaque = self.disputed()
        result = self.run_pair()
        agreement = result["agreement"]
        self.assertEqual(agreement["disagreement_ids"], [opaque])
        self.assertEqual(agreement["fields"]["cue"]["confusion_counts"]["present"]["uncertain"], 1)
        self.assertEqual(agreement["fields"]["cue"]["denominator"], 200)
        self.assertEqual(agreement["uncertainty_counts"]["B"]["cue_uncertain"], 1)
        self.assertFalse(result["scientific_annotation_complete"])
        self.assertFalse(agreement["chance_corrected_statistics_computed"])

    def test_rationale_difference_does_not_trigger_adjudication(self):
        self.responses["B"]["records"][0]["rationale"] = "DIFFERENT SYNTHETIC RATIONALE"
        self.assertEqual(self.run_pair()["agreement"]["disagreement_count"], 0)

    def test_agreed_undetermined_is_valid_form_but_scientifically_incomplete(self):
        opaque = self.responses["B"]["records"][0]["opaque_id"]
        for role in ("A", "B"):
            next(r for r in self.responses[role]["records"] if r["opaque_id"] == opaque)["category"] = "OBSERVABILITY_UNDETERMINED"
        result = self.run_pair()
        self.assertEqual(result["agreement"]["disagreement_count"], 0)
        self.assertFalse(result["scientific_annotation_complete"])
        with self.assertRaises(ingestion.IngestionError):
            self.run_pair(adjudication=self.adjudication(opaque), adjudicator_id="SYNTHETIC-THIRD")

    def test_distinct_human_adjudication_resolves_only_dispute(self):
        opaque = self.disputed()
        result = self.run_pair(adjudication=self.adjudication(opaque), adjudicator_id="SYNTHETIC-THIRD")
        self.assertTrue(result["scientific_annotation_complete"])
        self.assertEqual(result["agreement"]["disagreement_count"], 1)
        row = next(r for r in result["reconciliation"]["records"] if r["opaque_id"] == opaque)
        self.assertEqual(row["adjudicator_id"], "SYNTHETIC-THIRD")
        self.assertEqual(row["original_annotations"][1]["cue"], "uncertain")

    def test_original_rater_or_ai_cannot_adjudicate(self):
        opaque = self.disputed()
        for role in ("A", "B"):
            with self.assertRaises(ingestion.IngestionError):
                self.run_pair(adjudication=self.adjudication(opaque, self.ids[role]), adjudicator_id=self.ids[role])
        document = self.adjudication(opaque); document["rater_kind"] = "AI"
        with self.assertRaises(ingestion.IngestionError):
            self.run_pair(adjudication=document, adjudicator_id="SYNTHETIC-THIRD")

    def test_partial_extra_or_duplicate_adjudication_rejected(self):
        opaque = self.disputed()
        for replacement in ([], [self.adjudication(opaque)["records"][0]] * 2,
                            [complete_row(self.responses["A"]["records"][0]["opaque_id"])]):
            doc = self.adjudication(opaque); doc["records"] = replacement
            with self.assertRaises(ingestion.IngestionError):
                self.run_pair(adjudication=doc, adjudicator_id="SYNTHETIC-THIRD")

    def test_missing_duplicate_or_wrong_package_binding_rejected(self):
        original = deepcopy(self.responses)
        for mutation in (lambda d: d["records"].pop(),
                         lambda d: d["records"].__setitem__(0, deepcopy(d["records"][1])),
                         lambda d: d.__setitem__("public_package_sha256", self.responses["A"]["public_package_sha256"])):
            self.responses = deepcopy(original)
            mutation(self.responses["B"])
            with self.assertRaises((PermissionError, ValueError)):
                self.run_pair()

    def test_changed_image_or_boundary_binding_rejected(self):
        opaque = self.responses["B"]["records"][0]["opaque_id"]
        self.images["B"][opaque]["sha256"] = "f" * 64
        with self.assertRaises(ingestion.IngestionError): self.run_pair()
        self.images["B"] = deepcopy(self.images["A"])
        self.packages["B"]["records"][0]["boundary_definition"] = forms.frozen.BOUNDARY_DEFINITIONS[5]
        self.responses["B"]["public_package_sha256"] = forms.digest(forms.json_bytes(self.packages["B"]))
        with self.assertRaises(ingestion.IngestionError): self.run_pair()


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-ingestion-")
        self.addCleanup(self.temp.cleanup)
        self.fixture = make_fixture(Path(self.temp.name))
        f = self.fixture
        ui.configure(f["workspace"], {role: {"rater_id": f["rater_ids"][role],
                                             "password": f["passwords"][role]} for role in ("A", "B")})
        store = ui.AnnotationStore(f["public_root"], f["workspace"])
        for role in ("A", "B"):
            draft = store._draft(role, f["workspace"] / f"annotator_{role}")
            draft["records"] = [complete_row(r["opaque_id"]) for r in draft["records"]]
            ui._atomic_write(f["workspace"] / f"annotator_{role}/draft-state.json", ui._json_bytes(draft))
            store.finish(role, draft["revision"], f["rater_ids"][role], True)

    def read(self):
        with patch.object(ui.AnnotationStore, "__init__", side_effect=AssertionError("no constructor")), \
             patch.object(ui, "_atomic_write", side_effect=AssertionError("no writes")), \
             patch.object(ui, "_recover_publication_link", side_effect=AssertionError("no recovery")):
            return ingestion.read_completed_workspace(self.fixture["workspace"], self.fixture["public_root"])

    def test_existing_completion_verified_without_writes_or_credentials_in_output(self):
        before = {p: p.read_bytes() for p in self.fixture["workspace"].rglob("*") if p.is_file()}
        bundle = self.read()
        self.assertEqual(len(bundle["original_files"]), 7)
        self.assertNotIn("config.json", bundle["original_files"])
        self.assertNotIn("password_hash", repr(bundle))
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(bundle["expected_rater_ids"], self.fixture["rater_ids"])

    def test_missing_receipt_stops_without_recovery(self):
        receipt = self.fixture["workspace"] / "annotator_B/completion-receipt.json"
        receipt.unlink()
        with self.assertRaises(FileNotFoundError): self.read()
        self.assertFalse(receipt.exists())

    def test_receipt_tampering_rejected(self):
        receipt = self.fixture["workspace"] / "annotator_B/completion-receipt.json"
        value = ui._parse(receipt.read_bytes()); value["sha256"] = "f" * 64
        ui._atomic_write(receipt, ui._json_bytes(value))
        with self.assertRaises(ingestion.IngestionError): self.read()

    def test_hardlink_is_not_silently_recovered(self):
        import os
        receipt = self.fixture["workspace"] / "annotator_B/completion-receipt.json"
        duplicate = receipt.parent / ".pending-synthetic-link"
        os.link(receipt, duplicate)
        with self.assertRaises(ingestion.IngestionError): self.read()
        self.assertTrue(duplicate.exists())


if __name__ == "__main__":
    unittest.main()
