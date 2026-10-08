"""Public-input integrity and synthetic-only durable annotation store tests."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise import annotation_ui_store as ui
from mise import reviewer_round2_d_stage1_annotations_v2 as frozen
from annotation_ui_fixtures import complete_row, make_fixture, public_bytes, write_json


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-ui-")
        self.addCleanup(self.temporary.cleanup)
        self.fixture = make_fixture(Path(self.temporary.name))
        self.raters = {role: {"rater_id": self.fixture["rater_ids"][role],
                              "password": self.fixture["passwords"][role]}
                       for role in ("A", "B")}
        ui.configure(self.fixture["workspace"], self.raters)

    def store(self):
        return ui.AnnotationStore(self.fixture["public_root"], self.fixture["workspace"])

    def document(self, filename, role="A"):
        path = self.fixture["packages"][role] / filename
        return path, json.loads(path.read_bytes())

    def mutate_manifest(self, callback):
        path, manifest = self.document("manifest.json")
        callback(manifest)
        write_json(path, manifest)

    def save_row(self, store, state, index=0, role="A", complete=True, **overrides):
        row = complete_row(state["records"][index]["opaque_id"], **overrides)
        opaque = row.pop("opaque_id")
        return store.save(role, opaque, row, state["revision"], complete=complete)

    def fill(self, store, role="A", count=200):
        state = store.state(role)
        for index in range(count):
            state = self.save_row(store, state, index, role)
        return state


class PublicInputIntegrityTests(FixtureCase):
    def test_exactly_two_200_item_packages_and_independent_order_are_preserved(self):
        store = self.store()
        a, b = store.state("A"), store.state("B")
        orders = []
        for role, state in (("A", a), ("B", b)):
            _, manifest = self.document("manifest.json", role)
            expected = [row["opaque_id"] for row in manifest["records"]]
            actual = [row["opaque_id"] for row in state["records"]]
            self.assertEqual(expected, actual)
            self.assertEqual(len(set(actual)), 200)
            self.assertEqual(state["total"], 200)
            self.assertEqual(state["answered_count"], 0)
            orders.append(actual)
        self.assertNotEqual(*orders)
        self.assertEqual(set(orders[0]), set(orders[1]))

    def test_all_images_and_boundary_rows_match_exact_opaque_ids(self):
        for role in ("A", "B"):
            state = self.store().state(role)
            _, template = self.document("annotation-template.json", role)
            ids = {row["opaque_id"] for row in template["records"]}
            for row in state["records"]:
                self.assertIn(row["opaque_id"], ids)
                self.assertEqual(row["native_RGB"], f'images/{row["opaque_id"]}.png')
                self.assertTrue((self.fixture["packages"][role] / row["native_RGB"]).is_file())
                self.assertIn(row["boundary_definition"], frozen.frozen.BOUNDARY_DEFINITIONS.values())

    def test_duplicate_manifest_id_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"].__setitem__(1, copy.deepcopy(x["records"][0])))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_missing_manifest_id_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"].pop())
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_extra_manifest_id_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"].append(copy.deepcopy(x["records"][0])))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_duplicate_template_id_is_rejected(self):
        path, value = self.document("annotation-template.json")
        value["records"][1] = copy.deepcopy(value["records"][0])
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_missing_template_id_is_rejected(self):
        path, value = self.document("annotation-template.json")
        value["records"].pop()
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_unknown_template_id_is_rejected(self):
        path, value = self.document("annotation-template.json")
        value["records"][0]["opaque_id"] = "f" * 64
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_nonexistent_image_is_rejected(self):
        _, value = self.document("manifest.json")
        (self.fixture["packages"]["A"] / value["records"][0]["native_RGB"]).unlink()
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_wrong_image_extension_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"][0].__setitem__("native_RGB", "images/test.jpg"))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_image_path_traversal_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"][0].__setitem__("native_RGB", "../../private-map.json"))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_absolute_image_path_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"][0].__setitem__("native_RGB", "/etc/passwd"))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_image_symlink_escape_is_rejected(self):
        _, value = self.document("manifest.json")
        image = self.fixture["packages"]["A"] / value["records"][0]["native_RGB"]
        external = Path(self.temporary.name) / "synthetic-external.png"
        external.write_bytes(image.read_bytes())
        image.unlink()
        image.symlink_to(external)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_manifest_symlink_is_rejected(self):
        manifest = self.fixture["packages"]["A"] / "manifest.json"
        external = Path(self.temporary.name) / "synthetic-external-manifest.json"
        external.write_bytes(manifest.read_bytes())
        manifest.unlink()
        manifest.symlink_to(external)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_non_png_image_bytes_are_rejected(self):
        _, value = self.document("manifest.json")
        (self.fixture["packages"]["A"] / value["records"][0]["native_RGB"]).write_bytes(b"not a PNG")
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_privileged_extra_public_field_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"][0].__setitem__("synthetic_forbidden_truth", "test"))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_boundary_rewording_is_rejected(self):
        self.mutate_manifest(lambda x: x["records"][0].__setitem__("boundary_definition", "A changed instruction"))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_frozen_rubric_values_and_order_are_exact(self):
        state = self.store().state("A")
        self.assertEqual(state["rubric"], frozen.rubric_document())
        self.assertEqual(state["rubric"]["categories"], ["CURRENT_IMAGE_OBSERVABLE",
            "TEMPORAL_HISTORY_DEPENDENT", "PRIVILEGED_NOT_VISUALLY_OBSERVABLE", "OBSERVABILITY_UNDETERMINED"])
        self.assertEqual(state["rubric"]["cue"], ["present", "absent", "uncertain"])
        self.assertEqual(state["rubric"]["target_visibility"], ["visible", "partial", "occluded", "uncertain"])

    def test_modified_rubric_is_rejected(self):
        path, value = self.document("rubric.json")
        value["categories"].reverse()
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_source_template_cannot_contain_pseudo_answers(self):
        path, value = self.document("annotation-template.json")
        value["records"][0]["category"] = "OBSERVABILITY_UNDETERMINED"
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_package_hash_or_instruction_change_is_rejected(self):
        path, value = self.document("annotation-template.json")
        value["public_package_sha256"] = "0" * 64
        write_json(path, value)
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_workspace_cannot_be_public_source_directory(self):
        with self.assertRaises(ui.AnnotationError):
            ui.AnnotationStore(self.fixture["public_root"], self.fixture["packages"]["A"])

    def test_readonly_package_validation_creates_no_files(self):
        before = public_bytes(self.fixture)
        report = ui.validate_public_packages(self.fixture["public_root"])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["assigned_per_annotator"], 200)
        self.assertFalse(report["source_files_modified"])
        self.assertFalse(report["scientific_private_inputs_read"])
        self.assertEqual(public_bytes(self.fixture), before)

    def test_extra_unassigned_image_is_rejected(self):
        _, manifest = self.document("manifest.json")
        source = self.fixture["packages"]["A"] / manifest["records"][0]["native_RGB"]
        (source.parent / ("f" * 64 + ".png")).write_bytes(source.read_bytes())
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_changed_image_is_not_served_after_workspace_binding(self):
        store = self.store()
        state = store.state("A")
        first, second = state["records"][:2]
        first_path = self.fixture["packages"]["A"] / first["native_RGB"]
        second_path = self.fixture["packages"]["A"] / second["native_RGB"]
        original = first_path.read_bytes()
        self.assertEqual(store.image("A", first["opaque_id"]), original)
        first_path.write_bytes(second_path.read_bytes())
        with self.assertRaises(ui.AnnotationError): store.image("A", first["opaque_id"])

    def test_package_binding_persists_across_application_restarts(self):
        self.store()
        # Change both roles consistently: equality between A/B is insufficient.
        for role in ("A", "B"):
            path, manifest = self.document("manifest.json", role)
            manifest["records"] = list(reversed(manifest["records"]))
            write_json(path, manifest)
            write_json(self.fixture["packages"][role] / "annotation-template.json",
                       frozen.template_document(manifest, frozen.digest(frozen.json_bytes(manifest))))
        with self.assertRaises(ui.AnnotationError): self.store()

    def test_missing_integrity_binding_with_existing_draft_cannot_repin_inputs(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        draft_path = self.fixture["workspace"] / "annotator_A/draft-state.json"
        original_draft = draft_path.read_bytes()
        binding = self.fixture["workspace"] / "package-integrity.json"
        binding.unlink()
        with self.assertRaises(ui.AnnotationError): self.store()
        self.assertFalse(binding.exists())
        self.assertEqual(draft_path.read_bytes(), original_draft)


class AnnotationBehaviorTests(FixtureCase):
    def test_unanswered_fields_start_null_and_are_not_complete_uncertainty(self):
        state = self.store().state("A")
        self.assertEqual(state["answered_count"], 0)
        self.assertEqual(state["remaining"], 200)
        for row in state["records"]:
            for field in frozen.RESPONSE_FIELDS: self.assertIsNone(row[field])

    def test_save_next_rejects_each_blank_or_invalid_field(self):
        store = self.store()
        initial = store.state("A")
        for field, value in (("category", None), ("category", ""), ("category", "VALID"),
                             ("cue", None), ("cue", ""), ("cue", "no"),
                             ("target_visibility", None), ("target_visibility", ""),
                             ("target_visibility", "hidden"), ("rationale", None),
                             ("rationale", ""), ("rationale", " \n\t")):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ui.AnnotationError):
                    self.save_row(store, initial, **{field: value})
                self.assertEqual(store.state("A")["revision"], initial["revision"])
                self.assertEqual(store.state("A")["answered_count"], 0)

    def test_valid_save_and_restart_restore_exact_matching_response(self):
        store = self.store()
        initial = store.state("A")
        saved = self.save_row(store, initial)
        self.assertEqual(saved["answered_count"], 1)
        self.assertGreater(saved["revision"], initial["revision"])
        restored = self.store().state("A")
        self.assertEqual(restored["records"][0]["rationale"], complete_row("ignored")["rationale"])
        self.assertEqual(restored["records"][0]["opaque_id"], initial["records"][0]["opaque_id"])
        self.assertEqual(restored["answered_count"], 1)
        self.assertEqual(restored["current_index"], 1)

    def test_completed_undetermined_is_a_real_selection_not_unanswered(self):
        store = self.store()
        state = self.save_row(store, store.state("A"))
        self.assertEqual(state["records"][0]["category"], "OBSERVABILITY_UNDETERMINED")
        self.assertEqual(state["answered_count"], 1)
        self.assertIsNone(state["records"][1]["category"])

    def test_partial_draft_persists_without_counting_completed(self):
        store = self.store()
        initial = store.state("A")
        fields = {field: None for field in frozen.RESPONSE_FIELDS}
        fields["rationale"] = "SYNTHETIC partial text"
        state = store.save("A", initial["records"][0]["opaque_id"], fields,
                           initial["revision"], complete=False)
        self.assertEqual(state["answered_count"], 0)
        restored = self.store().state("A")
        self.assertEqual(restored["records"][0]["rationale"], fields["rationale"])
        self.assertIsNone(restored["records"][0]["category"])

    def test_returning_to_previous_answer_does_not_erase_later_answers(self):
        store = self.store()
        state = self.fill(store, count=2)
        second = copy.deepcopy(state["records"][1])
        state = self.save_row(store, state, 0, rationale="SYNTHETIC revised earlier row")
        self.assertEqual(state["records"][1], second)
        self.assertEqual(state["answered_count"], 2)

    def test_unknown_id_save_is_rejected(self):
        store = self.store()
        state = store.state("A")
        row = complete_row("f" * 64)
        opaque = row.pop("opaque_id")
        with self.assertRaises(ui.AnnotationError):
            store.save("A", opaque, row, state["revision"], complete=True)

    def test_extra_response_field_is_rejected(self):
        store = self.store()
        state = store.state("A")
        row = complete_row(state["records"][0]["opaque_id"])
        opaque = row.pop("opaque_id")
        row["physical_truth"] = "SYNTHETIC forbidden field"
        with self.assertRaises(ui.AnnotationError):
            store.save("A", opaque, row, state["revision"], complete=True)

    def test_stale_revision_cannot_overwrite_saved_answer(self):
        store = self.store()
        initial = store.state("A")
        saved = self.save_row(store, initial)
        with self.assertRaises(ui.ConflictError):
            self.save_row(store, initial, rationale="SYNTHETIC stale tab")
        self.assertEqual(store.state("A")["records"], saved["records"])

    def test_second_store_instance_cannot_overwrite_stale_revision(self):
        first, second = self.store(), self.store()
        stale = second.state("A")
        self.save_row(first, first.state("A"))
        with self.assertRaises(ui.ConflictError): self.save_row(second, stale)

    def test_role_workspaces_remain_distinct(self):
        store = self.store()
        b_before = copy.deepcopy(store.state("B"))
        self.save_row(store, store.state("A"))
        self.assertEqual(store.state("B"), b_before)

    def test_unknown_role_is_rejected(self):
        store = self.store()
        for role in ("annotator_A", "../A", "C", "", None):
            with self.subTest(role=role):
                with self.assertRaises(ui.AnnotationError): store.state(role)

    def test_199_of_200_cannot_finish(self):
        store = self.store()
        state = self.fill(store, count=199)
        self.assertEqual(state["answered_count"], 199)
        with self.assertRaises(ui.AnnotationError):
            store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        self.assertFalse((self.fixture["workspace"] / "annotator_A/completed-response.json").exists())

    def test_200_finish_passes_actual_v2_validator_and_preserves_source_bytes(self):
        before = public_bytes(self.fixture)
        store = self.store()
        state = self.fill(store)
        finished = store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        self.assertTrue(finished["completed"])
        raw, receipt = store.completed("A")
        response = json.loads(raw)
        _, manifest = self.document("manifest.json")
        _, template = self.document("annotation-template.json")
        validated = frozen.validate_template_or_response(response, manifest,
            expected_rater_id=self.fixture["rater_ids"]["A"])
        self.assertEqual(validated["status"], "PASS")
        self.assertEqual(validated["record_count"], 200)
        self.assertEqual(response["instructions"], template["instructions"])
        self.assertEqual(response["public_package_sha256"], template["public_package_sha256"])
        self.assertEqual([x["opaque_id"] for x in response["records"]],
                         [x["opaque_id"] for x in template["records"]])
        self.assertEqual(public_bytes(self.fixture), before)
        self.assertIn(hashlib.sha256(raw).hexdigest(), json.dumps(receipt))
        self.assertFalse(self.store().state("B")["completed"])

    def test_wrong_rater_and_missing_or_nonboolean_attestation_are_rejected(self):
        store = self.store()
        state = self.fill(store)
        for rater, attestation in (("SYNTHETIC-WRONG-IDENTITY", True),
                                  (self.fixture["rater_ids"]["A"], False),
                                  (self.fixture["rater_ids"]["A"], None),
                                  (self.fixture["rater_ids"]["A"], "true")):
            with self.subTest(rater=rater, attestation=attestation):
                with self.assertRaises(ui.AnnotationError):
                    store.finish("A", state["revision"], rater, attestation)

    def test_completed_submission_cannot_be_edited_or_overwritten(self):
        store = self.store()
        state = self.fill(store)
        completed = store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        original, _ = store.completed("A")
        with self.assertRaises(ui.AnnotationError):
            self.save_row(store, completed, rationale="SYNTHETIC prohibited edit")
        # Idempotent read-only finish is permitted; overwriting bytes is not.
        try:
            store.finish("A", completed["revision"], self.fixture["rater_ids"]["A"], True)
        except ui.AnnotationError:
            pass
        self.assertEqual(store.completed("A")[0], original)

    def test_atomic_replace_failure_returns_error_and_retains_previous_draft(self):
        store = self.store()
        state = self.save_row(store, store.state("A"))
        with patch.object(ui.os, "replace", side_effect=OSError("SYNTHETIC disk failure")):
            with self.assertRaises((ui.AnnotationError, OSError)):
                self.save_row(store, state, 1)
        restored = self.store().state("A")
        self.assertEqual(restored["records"], state["records"])
        self.assertEqual(restored["revision"], state["revision"])

    def test_file_fsync_failure_returns_error_without_saved_claim(self):
        store = self.store()
        state = store.state("A")
        with patch.object(ui.os, "fsync", side_effect=OSError("SYNTHETIC fsync failure")):
            with self.assertRaises((ui.AnnotationError, OSError)):
                self.save_row(store, state)
        self.assertEqual(self.store().state("A")["answered_count"], 0)

    def test_finish_rechecks_immutable_public_inputs(self):
        store = self.store()
        state = self.fill(store)
        path, template = self.document("annotation-template.json")
        template["instructions"] += " SYNTHETIC malicious replacement"
        write_json(path, template)
        with self.assertRaises(ui.AnnotationError):
            store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)

    def test_finish_publication_failure_does_not_claim_completed(self):
        store = self.store()
        state = self.fill(store)
        with patch.object(ui.os, "link", side_effect=OSError("SYNTHETIC publication failure")):
            with self.assertRaises((ui.AnnotationError, OSError)):
                store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        self.assertFalse(store.state("A")["completed"])
        self.assertEqual(store.state("A")["answered_count"], 200)
        self.assertFalse((self.fixture["workspace"] / "annotator_A/completed-response.json").exists())

    def test_receipt_failure_preserves_final_and_restart_completes_only_sidecar(self):
        store = self.store()
        state = self.fill(store)
        original = ui._atomic_write

        def fail_receipt(path, raw, **kwargs):
            if Path(path).name == "completion-receipt.json":
                raise OSError("SYNTHETIC receipt-only failure")
            return original(path, raw, **kwargs)

        with patch.object(ui, "_atomic_write", side_effect=fail_receipt):
            with self.assertRaises((ui.AnnotationError, OSError)):
                store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        final_path = self.fixture["workspace"] / "annotator_A/completed-response.json"
        original_response = final_path.read_bytes()
        restored = self.store()
        self.assertTrue(restored.state("A")["completed"])
        self.assertEqual(restored.completed("A")[0], original_response)

    def test_corrupted_saved_json_is_rejected_without_overwrite(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        draft = self.fixture["workspace"] / "annotator_A/draft-state.json"
        draft.write_bytes(b'{"incomplete":')
        with self.assertRaises(ui.AnnotationError): store.state("A")
        self.assertEqual(draft.read_bytes(), b'{"incomplete":')

    def test_saved_draft_duplicate_missing_unknown_and_reordered_ids_are_rejected(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        draft = self.fixture["workspace"] / "annotator_A/draft-state.json"
        original = json.loads(draft.read_bytes())
        for alteration in ("duplicate", "missing", "unknown", "reordered"):
            with self.subTest(alteration=alteration):
                value = copy.deepcopy(original)
                if alteration == "duplicate": value["records"][1] = value["records"][0]
                elif alteration == "missing": value["records"].pop()
                elif alteration == "unknown": value["records"][0]["opaque_id"] = "f" * 64
                else: value["records"].reverse()
                write_json(draft, value)
                before = draft.read_bytes()
                with self.assertRaises(ui.AnnotationError): store.state("A")
                self.assertEqual(draft.read_bytes(), before)

    def test_duplicate_json_keys_in_private_draft_are_rejected(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        draft = self.fixture["workspace"] / "annotator_A/draft-state.json"
        raw = draft.read_bytes()
        draft.write_bytes(raw.replace(b'"revision": 1', b'"revision": 1, "revision": 1'))
        with self.assertRaises(ui.AnnotationError): store.state("A")

    def test_symlinked_private_draft_is_rejected(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        draft = self.fixture["workspace"] / "annotator_A/draft-state.json"
        external = Path(self.temporary.name) / "synthetic-external-draft.json"
        external.write_bytes(draft.read_bytes())
        external.chmod(0o600)
        draft.unlink()
        draft.symlink_to(external)
        with self.assertRaises(ui.AnnotationError): store.state("A")

    def test_stale_finish_revision_is_rejected(self):
        store = self.store()
        state = self.fill(store)
        with self.assertRaises(ui.ConflictError):
            store.finish("A", state["revision"] - 1, self.fixture["rater_ids"]["A"], True)

    def test_completed_response_has_exact_frozen_top_level_and_row_fields(self):
        store = self.store()
        state = self.fill(store)
        store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        response = json.loads(store.completed("A")[0])
        self.assertEqual(set(response), frozen.DOCUMENT_FIELDS)
        self.assertEqual(response["annotation_status"], "COMPLETED")
        self.assertEqual(response["rater_kind"], "HUMAN")
        self.assertIs(response["independent_blinded"], True)
        for row in response["records"]:
            self.assertEqual(set(row), {"opaque_id", *frozen.RESPONSE_FIELDS})

    def test_crash_after_final_link_recovers_only_same_inode_pending_name(self):
        store = self.store()
        state = self.fill(store)
        store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        directory = self.fixture["workspace"] / "annotator_A"
        final_path = directory / "completed-response.json"
        raw = final_path.read_bytes()
        pending = directory / ".pending-SYNTHETIC-final-link"
        os.link(final_path, pending)
        unrelated = directory / ".pending-SYNTHETIC-unrelated"
        unrelated.write_bytes(b"SYNTHETIC unrelated private bytes")
        unrelated.chmod(0o600)
        restored = self.store()
        self.assertTrue(restored.state("A")["completed"])
        self.assertFalse(pending.exists())
        self.assertEqual(unrelated.read_bytes(), b"SYNTHETIC unrelated private bytes")
        self.assertEqual(final_path.read_bytes(), raw)

    def test_nonpending_hardlink_to_final_is_not_silently_recovered(self):
        store = self.store()
        state = self.fill(store)
        store.finish("A", state["revision"], self.fixture["rater_ids"]["A"], True)
        directory = self.fixture["workspace"] / "annotator_A"
        final_path = directory / "completed-response.json"
        other = directory / "SYNTHETIC-not-a-publication-temp.json"
        os.link(final_path, other)
        with self.assertRaises(ui.AnnotationError): self.store().state("A")
        self.assertTrue(other.exists())

    def test_lone_surrogate_rationale_is_rejected_before_persistence(self):
        store = self.store()
        initial = store.state("A")
        with self.assertRaises(ui.AnnotationError):
            self.save_row(store, initial, rationale="SYNTHETIC invalid Unicode \ud800")
        self.assertEqual(store.state("A")["revision"], initial["revision"])


class AuthenticationConfigurationTests(FixtureCase):
    def test_distinct_credentials_authenticate_only_their_role(self):
        store = self.store()
        for role in ("A", "B"):
            self.assertTrue(store.authenticate(role, self.fixture["passwords"][role]))
            self.assertFalse(store.authenticate(role, "SYNTHETIC invalid password"))
        self.assertFalse(store.authenticate("A", self.fixture["passwords"]["B"]))
        self.assertFalse(store.authenticate("B", self.fixture["passwords"]["A"]))

    def test_configuration_contains_hashes_not_plaintext_passwords(self):
        raw = self.fixture["config_path"].read_bytes()
        for password in self.fixture["passwords"].values():
            self.assertNotIn(password.encode(), raw)
        self.assertIn(b"salt", raw.lower())

    def test_private_permissions(self):
        store = self.store()
        self.save_row(store, store.state("A"))
        self.assertEqual(stat.S_IMODE(self.fixture["workspace"].stat().st_mode), 0o700)
        for path in self.fixture["workspace"].rglob("*"):
            expected = 0o700 if path.is_dir() else 0o600
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), expected, str(path))

    def test_configuration_cannot_be_accidentally_replaced(self):
        before = self.fixture["config_path"].read_bytes()
        with self.assertRaises(ui.AnnotationError):
            ui.configure(self.fixture["workspace"], self.raters)
        self.assertEqual(self.fixture["config_path"].read_bytes(), before)

    def test_distinct_rater_identities_are_required(self):
        raters = copy.deepcopy(self.raters)
        raters["B"]["rater_id"] = raters["A"]["rater_id"]
        with self.assertRaises(ui.AnnotationError):
            ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_distinct_passwords_are_required(self):
        raters = copy.deepcopy(self.raters)
        raters["B"]["password"] = raters["A"]["password"]
        with self.assertRaises(ui.AnnotationError):
            ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_blank_rater_identity_is_rejected(self):
        raters = copy.deepcopy(self.raters)
        raters["A"]["rater_id"] = "  "
        with self.assertRaises(ui.AnnotationError):
            ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_short_password_is_rejected(self):
        raters = copy.deepcopy(self.raters)
        raters["A"]["password"] = "1234"
        with self.assertRaises(ui.AnnotationError):
            ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_extra_or_missing_role_is_rejected(self):
        for raters in ({"A": self.raters["A"]}, {**self.raters, "C": self.raters["A"]}):
            with self.subTest(roles=list(raters)):
                with self.assertRaises(ui.AnnotationError):
                    ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_interrupted_config_publication_recovers_same_inode_pending_link(self):
        config = self.fixture["config_path"]
        before = config.read_bytes()
        pending = config.parent / ".pending-SYNTHETIC-config-link"
        os.link(config, pending)
        store = self.store()
        self.assertTrue(store.authenticate("A", self.fixture["passwords"]["A"]))
        self.assertFalse(pending.exists())
        self.assertEqual(config.read_bytes(), before)

    def test_lone_surrogate_identity_and_password_are_rejected_at_configuration(self):
        for field in ("rater_id", "password"):
            with self.subTest(field=field):
                raters = copy.deepcopy(self.raters)
                raters["A"][field] = "SYNTHETIC-invalid-unicode-\ud800"
                with self.assertRaises(ui.AnnotationError):
                    ui.configure(Path(self.temporary.name) / "other-workspace", raters)

    def test_lone_surrogate_password_authentication_returns_false(self):
        self.assertFalse(self.store().authenticate("A", "SYNTHETIC-invalid-\ud800"))

    def test_all_whitespace_password_is_rejected(self):
        raters = copy.deepcopy(self.raters)
        raters["A"]["password"] = " " * 24
        with self.assertRaises(ui.AnnotationError):
            ui.configure(Path(self.temporary.name) / "other-workspace", raters)


if __name__ == "__main__":
    unittest.main()
