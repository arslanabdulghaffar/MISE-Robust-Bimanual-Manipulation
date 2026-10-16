"""Synthetic read-only intake tests; never load actual human responses."""
from contextlib import ExitStack
from copy import deepcopy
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
from mise import adjudication_ui_store as ui
from mise import annotation_ui_store as base
from mise import reviewer_round2_d_adjudication_ingestion_v1 as intake
from annotation_ui_fixtures import complete_row
from test_adjudication_ui import ATTESTATIONS, file_snapshot, make_disputed_package


class ReadOnlyIntakeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-third-intake-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fixture = make_disputed_package(self.root)
        self.runtime = self.root / "synthetic-runtime.json"
        self.runtime.write_bytes(base._json_bytes(self.fixture["config"]))
        self.runtime.chmod(0o600)
        self.workspace = self.fixture["workspace"]
        store = ui.AdjudicationStore(self.fixture["config"])
        store.enroll(self.fixture["third_id"], self.fixture["password"], self.fixture["password"],
                     True, **ATTESTATIONS)
        state = store.state()
        for index in range(state["total"]):
            row = complete_row(state["records"][index]["opaque_id"])
            opaque = row.pop("opaque_id")
            state = store.save(opaque, row, state["revision"], complete=True)
        store.finish(state["revision"], self.fixture["third_id"], True, ATTESTATIONS)

    def read(self):
        with ExitStack() as stack:
            for name in ("__init__", "_completion", "state", "completed", "_account", "_draft", "_load_config"):
                stack.enter_context(patch.object(ui.AdjudicationStore, name,
                    side_effect=AssertionError("Store lifecycle or recovery method called: " + name)))
            for name in ("_atomic_write", "_recover_publication_link", "_read", "_sync_directory",
                         "_private_directory", "_file_lock"):
                stack.enter_context(patch.object(base, name,
                    side_effect=AssertionError("Write, repair or mutable read helper called: " + name)))
            return intake.read_completed_adjudication(self.runtime)

    def document(self, name):
        return json.loads((self.workspace / name).read_bytes())

    def rewrite(self, name, value):
        (self.workspace / name).write_bytes(base._json_bytes(value))

    def assert_rejected(self):
        before = file_snapshot(self.root)
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.read()
        self.assertEqual(file_snapshot(self.root), before)

    def test_completed_snapshot_is_readonly_without_any_store_or_repair_lifecycle(self):
        before = file_snapshot(self.root)
        result = self.read()
        self.assertEqual(file_snapshot(self.root), before)
        self.assertEqual(result["validation_report"]["status"], "PASS")
        self.assertEqual(result["validation_report"]["record_count"], 3)
        self.assertTrue(result["validation_report"]["source_snapshot_unchanged_during_read"])
        for field in ("missing_sidecars_repaired", "input_files_modified", "annotation_freeze_created",
                      "inference_authorized", "human_staffing_independently_verified"):
            self.assertIs(result["validation_report"][field], False)

    def test_original_bytes_and_descriptors_match_and_credentials_never_escape(self):
        result = self.read()
        names = {"runtime-config.json", "runtime-binding.json", "draft-state.json",
                 "completed-submission.json", "completion-receipt.json"}
        self.assertEqual(set(result["original_files"]), names)
        self.assertEqual(set(result["original_descriptors"]), names)
        for name, raw in result["original_files"].items():
            path = self.runtime if name == "runtime-config.json" else self.workspace / name
            self.assertEqual(raw, path.read_bytes())
            self.assertEqual(result["original_descriptors"][name], {
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
        account_raw = (self.workspace / "config.json").read_bytes()
        account = json.loads(account_raw)
        self.assertEqual(result["configuration_descriptor"], {
            "sha256": hashlib.sha256(account_raw).hexdigest(), "bytes": len(account_raw)})
        rendered = repr(result)
        for secret in (self.fixture["password"], account["salt"], account["password_hash"]):
            self.assertNotIn(secret, rendered)
        self.assertNotIn("password_hash", rendered)
        self.assertNotIn("password_algorithm", rendered)
        self.assertNotIn("config.json", result["original_files"])

    def test_returned_annotation_envelope_and_staffing_are_independent_copies(self):
        result = self.read()
        self.assertEqual(result["annotation"], result["envelope"]["annotation"])
        self.assertEqual(result["staffing_record"]["adjudicator_id"], self.fixture["third_id"])
        self.assertEqual(result["staffing_record"]["identity_status"], ui.IDENTITY_STATUS)
        self.assertFalse(result["staffing_record"]["physical_human_attendance_verified"])
        self.assertTrue(result["staffing_record"]["caller_must_confirm_genuine_third_human_and_actual_blinding"])
        before = file_snapshot(self.root)
        result["annotation"]["records"][0]["rationale"] = "SYNTHETIC DERIVED COPY"
        result["staffing_record"]["attestations"]["genuine_third_human"] = False
        self.assertNotEqual(result["annotation"], result["envelope"]["annotation"])
        self.assertTrue(result["envelope"]["attestations"]["genuine_third_human"])
        self.assertEqual(file_snapshot(self.root), before)

    def test_each_missing_required_private_file_fails_without_reconstruction(self):
        for name in intake.PRIVATE_NAMES:
            with self.subTest(name=name):
                path = self.workspace / name
                raw = path.read_bytes()
                path.unlink()
                self.assert_rejected()
                self.assertFalse(path.exists())
                path.write_bytes(raw)
                path.chmod(0o600)

    def test_wrong_runtime_hash_or_persisted_binding_is_rejected(self):
        original = self.runtime.read_bytes()
        for field in ("publication_report_sha256", "package_sha256"):
            with self.subTest(field=field):
                document = json.loads(original)
                document[field] = "0" * 64
                self.runtime.write_bytes(base._json_bytes(document))
                self.assert_rejected()
        self.runtime.write_bytes(original)
        binding = self.document("runtime-binding.json")
        binding["expected_record_count"] = float(binding["expected_record_count"])
        self.rewrite("runtime-binding.json", binding)
        self.assert_rejected()

    def test_reviewed_report_and_package_file_changes_are_rejected(self):
        paths = [self.fixture["report_path"], self.fixture["package_dir"] / "rubric.json",
                 self.fixture["package_dir"] / "README.txt",
                 self.fixture["package_dir"] / self.fixture["manifest"]["records"][0]["native_RGB"]]
        for path in paths:
            with self.subTest(name=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b"SYNTHETIC TAMPERING")
                self.assert_rejected()
                path.write_bytes(original)

    def test_credential_format_and_account_attestations_are_validated_internally(self):
        original = self.document("config.json")
        for field, value in (("password_algorithm", "plaintext"), ("iterations", 600000.0),
                             ("salt", "not a digest"), ("password_hash", "A" * 64),
                             ("runtime_binding_sha256", "0" * 64), ("independent_blinded", 1),
                             ("identity_status", "INDEPENDENTLY_VERIFIED"),
                             ("attestations", {**ATTESTATIONS, "genuine_third_human": 1})):
            with self.subTest(field=field):
                self.rewrite("config.json", {**original, field: value})
                self.assert_rejected()

    def test_original_identity_cannot_be_reused_even_with_consistent_forged_envelope(self):
        account = self.document("config.json")
        envelope = self.document("completed-submission.json")
        receipt = self.document("completion-receipt.json")
        for original in self.fixture["original_ids"].values():
            identity = original.lower()
            self.rewrite("config.json", {**account, "rater_id": identity})
            forged = deepcopy(envelope)
            forged["annotation"]["rater_id"] = identity
            raw = base._json_bytes(forged)
            self.rewrite("completed-submission.json", forged)
            self.rewrite("completion-receipt.json", {**receipt, "rater_id": identity,
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
            self.assert_rejected()

    def test_draft_revision_schema_order_exact_ids_and_fields_are_required(self):
        original = self.document("draft-state.json")
        mutations = (
            lambda doc: doc.__setitem__("revision", float(doc["revision"])),
            lambda doc: doc.__setitem__("revision", -1),
            lambda doc: doc.__setitem__("package_sha256", "0" * 64),
            lambda doc: doc["records"].reverse(),
            lambda doc: doc["records"].pop(),
            lambda doc: doc["records"].__setitem__(1, deepcopy(doc["records"][0])),
            lambda doc: doc["records"][0].__setitem__("category", None),
            lambda doc: doc["records"][0].__setitem__("rationale", " "),
            lambda doc: doc["records"][0].__setitem__("original_answer", "SYNTHETIC FORBIDDEN"),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                changed = deepcopy(original)
                mutation(changed)
                self.rewrite("draft-state.json", changed)
                self.assert_rejected()

    def test_final_identity_attestations_scope_and_locked_draft_must_match(self):
        original = self.document("completed-submission.json")
        mutations = (
            lambda doc: doc.__setitem__("package_sha256", "0" * 64),
            lambda doc: doc["attestations"].__setitem__("no_forbidden_materials_viewed", False),
            lambda doc: doc["attestations"].__setitem__("genuine_third_human", 1),
            lambda doc: doc["annotation"].__setitem__("annotation_status", "DRAFT"),
            lambda doc: doc["annotation"].__setitem__("independent_blinded", 1),
            lambda doc: doc["annotation"].__setitem__("rater_kind", "AI"),
            lambda doc: doc["annotation"].__setitem__("rater_id", "SYNTHETIC WRONG THIRD"),
            lambda doc: doc["annotation"]["records"].pop(),
            lambda doc: doc["annotation"]["records"][0].__setitem__("rationale", "SYNTHETIC DIFFERENT ANSWER"),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                changed = deepcopy(original)
                mutation(changed)
                self.rewrite("completed-submission.json", changed)
                self.assert_rejected()

    def test_receipt_requires_exact_hash_sizes_schema_and_literal_boolean_flags(self):
        original = self.document("completion-receipt.json")
        invalid = [("sha256", "0" * 64), ("bytes", original["bytes"] + 1),
                   ("bytes", float(original["bytes"])), ("revision", float(original["revision"])),
                   ("record_count", 3.0), ("inference_authorized", 0),
                   ("scientific_freeze_created", 0), ("validator_status", "FAIL"),
                   ("extra", "SYNTHETIC FORBIDDEN")]
        for field, value in invalid:
            with self.subTest(field=field):
                self.rewrite("completion-receipt.json", {**original, field: value})
                self.assert_rejected()

    def test_timestamps_must_be_valid_explicit_utc(self):
        for name, field in (("config.json", "enrolled_at_utc"),
                            ("completion-receipt.json", "saved_at_utc")):
            original = self.document(name)
            for value in ("not a timestamp", "2026-10-16T12:00:00", "2026-10-16T12:00:00+01:00",
                          "2026-02-30T12:00:00+00:00", "2026-10-16T12:00:00-00:00"):
                with self.subTest(name=name, timestamp=value):
                    self.rewrite(name, {**original, field: value})
                    self.assert_rejected()
            self.rewrite(name, original)

    def test_completion_timestamp_cannot_precede_enrollment(self):
        receipt = self.document("completion-receipt.json")
        receipt["saved_at_utc"] = "2000-01-01T00:00:00Z"
        self.rewrite("completion-receipt.json", receipt)
        self.assert_rejected()

    def test_utc_z_suffix_is_accepted_without_rewriting_original_timestamp(self):
        for name, field in (("config.json", "enrolled_at_utc"),
                            ("completion-receipt.json", "saved_at_utc")):
            document = self.document(name)
            document[field] = document[field].replace("+00:00", "Z")
            self.rewrite(name, document)
        before = file_snapshot(self.root)
        self.assertEqual(self.read()["validation_report"]["status"], "PASS")
        self.assertEqual(file_snapshot(self.root), before)

    def test_private_file_permissions_are_rejected_without_chmod(self):
        path = self.workspace / "completed-submission.json"
        path.chmod(0o644)
        self.assert_rejected()
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)

    def test_private_directory_permissions_are_rejected_without_chmod(self):
        self.workspace.chmod(0o755)
        self.assert_rejected()
        self.assertEqual(stat.S_IMODE(self.workspace.stat().st_mode), 0o755)

    def test_symlinks_and_hardlinks_are_never_followed_or_recovered(self):
        path = self.workspace / "completion-receipt.json"
        raw = path.read_bytes()
        alias = self.root / "synthetic-receipt-link.json"
        os.link(path, alias)
        self.assert_rejected()
        self.assertTrue(alias.exists())
        alias.unlink()
        path.unlink()
        alias.write_bytes(raw)
        alias.chmod(0o600)
        path.symlink_to(alias)
        self.assert_rejected()
        self.assertTrue(path.is_symlink())

    def test_input_content_changed_between_validation_and_final_snapshot_is_rejected(self):
        target = self.workspace / "draft-state.json"
        original = intake._read_snapshot
        reads = 0

        def read(path, **kwargs):
            nonlocal reads
            if Path(path) == target:
                reads += 1
                if reads == 2:
                    changed = self.document("draft-state.json")
                    changed["records"][0]["rationale"] = "SYNTHETIC CONCURRENT WRITE"
                    self.rewrite("draft-state.json", changed)
            return original(path, **kwargs)

        with patch.object(intake, "_read_snapshot", side_effect=read):
            with self.assertRaises(ValueError): self.read()
        self.assertEqual(reads, 2)
        self.assertEqual(self.document("draft-state.json")["records"][0]["rationale"],
                         "SYNTHETIC CONCURRENT WRITE")

    def test_same_bytes_rewritten_during_intake_are_detected_by_file_identity(self):
        target = self.workspace / "config.json"
        original = intake._read_snapshot
        reads = 0

        def read(path, **kwargs):
            nonlocal reads
            if Path(path) == target:
                reads += 1
                if reads == 2:
                    target.write_bytes(target.read_bytes())
            return original(path, **kwargs)

        with patch.object(intake, "_read_snapshot", side_effect=read):
            with self.assertRaises(ValueError): self.read()
        self.assertEqual(reads, 2)

    def test_changed_package_after_second_validation_is_rejected_before_return(self):
        original = ui.AdjudicationStore._load_package
        target = self.fixture["package_dir"] / "README.txt"
        calls = 0

        def load(checker):
            nonlocal calls
            result = original(checker)
            calls += 1
            if calls == 2:
                target.write_bytes(target.read_bytes() + b"SYNTHETIC CONCURRENT CHANGE")
            return result

        with patch.object(ui.AdjudicationStore, "_load_package", new=load):
            with self.assertRaises(ValueError): self.read()
        self.assertEqual(calls, 2)


if __name__ == "__main__":
    unittest.main()
