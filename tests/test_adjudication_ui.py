"""Standalone adjudication tests using only disposable synthetic packages.

No actual annotation, identity, private map, scientific image, or service is used.
HTTP requests run in-process through TestClient without binding a network port.
"""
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
from fastapi.testclient import TestClient
from mise import adjudication_ui_app as web
from mise import adjudication_ui_store as store_module
from mise import annotation_ui_store as common
from mise import reviewer_round2_d_adjudication_package_v1 as package_builder
from mise import reviewer_round2_d_stage1_annotations_v2 as forms
from annotation_ui_fixtures import complete_row, synthetic_png


def make_disputed_package(root, count=3):
    """Generate fixture images only; count=32 also supports the browser smoke test."""
    if type(count) is not int or not 1 <= count <= 200:
        raise ValueError("Synthetic fixture count must be between one and 200")
    opaque_ids = [hashlib.sha256(f"SYNTHETIC-ADJUDICATION-WEB-{i}".encode()).hexdigest()
                  for i in range(count)]
    package = {"schema": "mise.D.blind.annotation.package.v1", "records": [
        {"opaque_id": opaque, "native_RGB": f"images/{opaque}.png",
         "boundary_definition": forms.frozen.BOUNDARY_DEFINITIONS[3 if i % 2 == 0 else 5]}
        for i, opaque in enumerate(opaque_ids)]}
    images = {opaque: synthetic_png(1000 + i) for i, opaque in enumerate(opaque_ids)}
    package_dir = Path(root) / "synthetic-disputed-package"
    publication = package_builder.build_package(package_dir, package, forms.rubric_document(), images)
    report = {**publication, "status": "PUBLISHED_AND_HASH_VERIFIED_PENDING_GENUINE_HUMAN"}
    report_path = Path(root) / "synthetic-publication-report.json"
    report_path.write_bytes(forms.json_bytes(report))
    report_path.chmod(0o600)
    original_ids = {"A": "SYNTHETIC-NOT-A-HUMAN-ORIGINAL-A",
                    "B": "SYNTHETIC-NOT-A-HUMAN-ORIGINAL-B"}
    config = {"schema": "mise.adjudication-ui.runtime.v1",
              "package_root": str(package_dir), "publication_report": str(report_path),
              "publication_report_sha256": hashlib.sha256(report_path.read_bytes()).hexdigest(),
              "package_sha256": publication["package_sha256"], "expected_record_count": count,
              "workspace": str(Path(root) / "synthetic-private-responses"),
              "excluded_identity_sha256": [hashlib.sha256(identity.strip().casefold().encode()).hexdigest()
                                          for identity in original_ids.values()],
              "enrollment_armed": True}
    return {"package_dir": package_dir, "manifest": package, "images": images,
            "publication": publication, "workspace": Path(root) / "synthetic-private-responses",
            "report": report, "report_path": report_path, "config": config,
            "original_ids": original_ids,
            "third_id": "SYNTHETIC-NOT-A-HUMAN-THIRD",
            "password": "Synthetic-only-adjudicator-secret-6482"}


def file_snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes()
            for path in Path(root).rglob("*") if path.is_file()}


ATTESTATIONS = {"genuine_third_human": True,
                "did_not_annotate_original_assignments": True,
                "no_forbidden_materials_viewed": True}


class FixtureCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-adjudication-service-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fixture = make_disputed_package(self.root)
        self.config = self.fixture["config"]

    def store(self):
        return store_module.AdjudicationStore(self.config)

    def enrollment(self, **overrides):
        return {"rater_id": self.fixture["third_id"], "password": self.fixture["password"],
                "confirm_password": self.fixture["password"], "independent_blinded": True,
                **ATTESTATIONS, **overrides}

    def enroll(self, store=None, **overrides):
        store = store or self.store()
        store.enroll(**self.enrollment(**overrides))
        return store

    def save(self, store, state, index=0, *, complete=True, **overrides):
        row = complete_row(state["records"][index]["opaque_id"], **overrides)
        opaque = row.pop("opaque_id")
        return store.save(opaque, row, state["revision"], complete=complete)

    def fill(self, store):
        state = store.state()
        for index in range(state["total"]):
            state = self.save(store, state, index)
        return state

    def finish(self, store, state, **overrides):
        values = {"revision": state["revision"], "rater_id": self.fixture["third_id"],
                  "independent_blinded": True, "attestations": deepcopy(ATTESTATIONS), **overrides}
        return store.finish(**values)

    def rewrite_report(self, report):
        path = self.fixture["report_path"]
        path.write_bytes(forms.json_bytes(report))
        self.config["publication_report_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()


class BindingEnrollmentTests(FixtureCase):
    def test_new_profile_starts_with_exact_assigned_ids_and_no_prefilled_answers(self):
        store = self.store()
        self.assertTrue(store.enrollment_required())
        self.enroll(store)
        state = store.state()
        self.assertFalse(store.enrollment_required())
        self.assertEqual(state["total"], 3)
        self.assertEqual(state["answered_count"], 0)
        self.assertEqual(state["remaining"], 3)
        self.assertEqual(state["revision"], 0)
        self.assertEqual(state["package_sha256"], self.config["package_sha256"])
        self.assertEqual(state["rubric"], forms.rubric_document())
        self.assertEqual([row["opaque_id"] for row in state["records"]],
                         [row["opaque_id"] for row in self.fixture["manifest"]["records"]])
        for row in state["records"]:
            for field in ("category", "cue", "target_visibility"):
                self.assertIsNone(row[field])
            self.assertIn(row["rationale"], (None, ""))
        draft = self.fixture["workspace"] / "draft-state.json"
        self.assertTrue(draft.is_file(), "Initial unanswered state must be durably enrolled")
        self.assertEqual(stat.S_IMODE(draft.stat().st_mode), 0o600)
        persisted = json.loads(draft.read_bytes())
        self.assertEqual(persisted["revision"], 0)
        self.assertEqual(self.store().state()["records"], state["records"])

    def test_runtime_requires_exact_schema_and_valid_pinned_descriptors(self):
        for field, value in (("schema", "unexpected"), ("package_sha256", "bad"),
                             ("publication_report_sha256", "F" * 64),
                             ("expected_record_count", 0), ("expected_record_count", 201),
                             ("expected_record_count", True), ("enrollment_armed", 1),
                             ("excluded_identity_sha256", [])):
            with self.subTest(field=field):
                config = deepcopy(self.config)
                config[field] = value
                with self.assertRaises(ValueError):
                    store_module.validate_runtime_config(config)
        with self.assertRaises(ValueError):
            store_module.validate_runtime_config({**self.config, "extra": "forbidden"})

    def test_runtime_config_reader_requires_private_ordinary_strict_json(self):
        path = self.root / "synthetic-runtime.json"
        path.write_bytes(forms.json_bytes(self.config))
        path.chmod(0o600)
        self.assertEqual(store_module.read_runtime_config(path), self.config)
        path.chmod(0o644)
        with self.assertRaises(ValueError): store_module.read_runtime_config(path)
        path.chmod(0o600)
        alias = self.root / "synthetic-runtime-alias.json"
        alias.symlink_to(path)
        with self.assertRaises(ValueError): store_module.read_runtime_config(alias)
        path.write_bytes(b'{"schema":"one","schema":"two"}')
        with self.assertRaises(ValueError): store_module.read_runtime_config(path)

    def test_changed_report_package_hash_or_record_count_is_rejected(self):
        for field, value in (("publication_report_sha256", "0" * 64),
                             ("package_sha256", "0" * 64), ("expected_record_count", 2)):
            with self.subTest(field=field):
                config = {**self.config, field: value}
                with self.assertRaises(ValueError):
                    store_module.AdjudicationStore(config)

    def test_report_must_attest_verified_publication_at_exact_package_root(self):
        original = deepcopy(self.fixture["report"])
        for field, value in (("status", "PUBLISHED"), ("output_dir", str(self.root / "elsewhere")),
                             ("record_count", 2), ("package_sha256", "0" * 64)):
            with self.subTest(field=field):
                report = {**original, field: value}
                self.rewrite_report(report)
                with self.assertRaises(ValueError):
                    self.store()

    def test_changed_missing_extra_or_symlinked_package_images_are_rejected(self):
        first = self.fixture["manifest"]["records"][0]
        image = self.fixture["package_dir"] / first["native_RGB"]
        original = image.read_bytes()
        image.write_bytes(synthetic_png(9999))
        with self.assertRaises(ValueError): self.store()
        image.unlink()
        with self.assertRaises(ValueError): self.store()
        target = self.root / "synthetic-other.png"
        target.write_bytes(original)
        image.symlink_to(target)
        with self.assertRaises(ValueError): self.store()
        image.unlink()
        image.write_bytes(original)
        image.chmod(0o600)
        extra = image.parent / ("f" * 64 + ".png")
        extra.write_bytes(original)
        extra.chmod(0o600)
        with self.assertRaises(ValueError): self.store()

    def test_changed_manifest_or_rubric_cannot_repin_workspace(self):
        store = self.enroll()
        self.save(store, store.state())
        before = file_snapshot(self.fixture["workspace"])
        manifest = self.fixture["package_dir"] / "manifest.json"
        value = deepcopy(self.fixture["manifest"])
        value["records"].reverse()
        manifest.write_bytes(forms.json_bytes(value))
        with self.assertRaises(ValueError): self.store()
        self.assertEqual(file_snapshot(self.fixture["workspace"]), before)

    def test_original_human_identities_are_excluded_case_insensitively(self):
        store = self.store()
        for identity in self.fixture["original_ids"].values():
            for variant in (identity, identity.lower(), " " + identity.lower() + " "):
                with self.subTest(identity=variant):
                    with self.assertRaises(ValueError):
                        self.enroll(store, rater_id=variant)
                    self.assertTrue(store.enrollment_required())

    def test_enrollment_requires_password_confirmation_and_four_literal_true_checks(self):
        store = self.store()
        invalid = [{"password": "short", "confirm_password": "short"},
                   {"confirm_password": "Synthetic-mismatched-secret"}, {"rater_id": ""}]
        invalid.extend({field: value} for field in ("independent_blinded", *ATTESTATIONS)
                       for value in (False, 1))
        for values in invalid:
            with self.subTest(values=values):
                with self.assertRaises(ValueError): self.enroll(store, **values)
                self.assertTrue(store.enrollment_required())

    def test_enrollment_is_once_only_hashes_password_and_preserves_private_modes(self):
        store = self.enroll()
        snapshot = file_snapshot(self.fixture["workspace"])
        raw = b"\n".join(snapshot.values())
        self.assertNotIn(self.fixture["password"].encode(), raw)
        self.assertIn(b"password_hash", raw)
        self.assertIn(b"salt", raw)
        with self.assertRaises(ValueError):
            self.enroll(store, rater_id="SYNTHETIC-SECOND-PROFILE")
        self.assertEqual(file_snapshot(self.fixture["workspace"]), snapshot)
        for path in (self.fixture["workspace"], *self.fixture["workspace"].rglob("*")):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700 if path.is_dir() else 0o600)
        self.assertTrue(self.store().authenticate(self.fixture["password"]))
        self.assertFalse(self.store().authenticate("Synthetic-wrong-secret"))

    def test_enrollment_draft_write_failure_retains_account_and_fails_closed_on_restart(self):
        store = self.store()
        original_write = common._atomic_write

        def write(path, raw, **kwargs):
            if Path(path).name == "draft-state.json":
                raise OSError("SYNTHETIC initial draft publication failure")
            return original_write(path, raw, **kwargs)

        with patch.object(common, "_atomic_write", side_effect=write):
            with self.assertRaises(OSError): self.enroll(store)
        account = self.fixture["workspace"] / "config.json"
        draft = self.fixture["workspace"] / "draft-state.json"
        self.assertTrue(account.is_file())
        self.assertFalse(draft.exists())
        before = file_snapshot(self.fixture["workspace"])
        with self.assertRaises(ValueError): store.state()
        with self.assertRaises(ValueError): self.store()
        self.assertEqual(file_snapshot(self.fixture["workspace"]), before)
        self.assertFalse(draft.exists())

    def test_disarmed_enrollment_and_overlapping_package_workspace_are_denied(self):
        store = store_module.AdjudicationStore({**self.config, "enrollment_armed": False})
        with self.assertRaises(ValueError): self.enroll(store)
        for workspace in (self.fixture["package_dir"], self.fixture["package_dir"] / "responses"):
            with self.subTest(workspace=workspace):
                with self.assertRaises(ValueError):
                    store_module.AdjudicationStore({**self.config, "workspace": str(workspace)})


class PersistenceTests(FixtureCase):
    def setUp(self):
        super().setUp()
        self.active = self.enroll()

    def test_partial_save_is_durable_but_not_counted_as_answered(self):
        initial = self.active.state()
        fields = {"category": "CURRENT_IMAGE_OBSERVABLE", "cue": None,
                  "target_visibility": None, "rationale": ""}
        saved = self.active.save(initial["records"][0]["opaque_id"], fields,
                                 initial["revision"], complete=False)
        self.assertEqual(saved["revision"], 1)
        self.assertEqual(saved["answered_count"], 0)
        restored = self.store().state()
        self.assertEqual(restored["records"], saved["records"])
        self.assertEqual(restored["revision"], 1)

    def test_completed_row_progress_and_position_survive_restart(self):
        saved = self.save(self.active, self.active.state())
        self.assertEqual(saved["answered_count"], 1)
        self.assertEqual(saved["remaining"], 2)
        self.assertEqual(saved["current_index"], 1)
        self.assertEqual(self.store().state()["records"], saved["records"])

    def test_stale_revision_cannot_overwrite_newer_draft(self):
        initial = self.active.state()
        saved = self.save(self.active, initial)
        with self.assertRaises(ValueError):
            self.save(self.active, initial, rationale="SYNTHETIC STALE REPLACEMENT")
        self.assertEqual(self.active.state()["records"], saved["records"])

    def test_save_rejects_unassigned_ids_extra_fields_and_incomplete_completed_rows(self):
        state = self.active.state()
        fields = complete_row(state["records"][0]["opaque_id"])
        opaque = fields.pop("opaque_id")
        for assigned, values in (("f" * 64, fields),
                                 (opaque, {**fields, "source_seed": 123}),
                                 (opaque, {**fields, "cue": None}),
                                 (opaque, {**fields, "rationale": "  "})):
            with self.subTest(assigned=assigned, fields=values):
                with self.assertRaises(ValueError):
                    self.active.save(assigned, values, state["revision"], complete=True)
                self.assertEqual(self.active.state()["revision"], state["revision"])

    def test_finish_requires_all_images_without_publishing_partial_form(self):
        state = self.save(self.active, self.active.state())
        with self.assertRaises(ValueError): self.finish(self.active, state)
        self.assertFalse((self.fixture["workspace"] / "completed-submission.json").exists())

    def test_finish_requires_registered_identity_and_all_four_true_attestations(self):
        state = self.fill(self.active)
        invalid = [{"rater_id": "SYNTHETIC OTHER"}, {"independent_blinded": False},
                   {"independent_blinded": 1}]
        invalid.extend({"attestations": {**ATTESTATIONS, key: value}}
                       for key in ATTESTATIONS for value in (False, 1))
        invalid.extend(({"attestations": {}}, {"attestations": {**ATTESTATIONS, "extra": True}}))
        for values in invalid:
            with self.subTest(values=values):
                with self.assertRaises(ValueError): self.finish(self.active, state, **values)
                self.assertFalse((self.fixture["workspace"] / "completed-submission.json").exists())

    def test_final_envelope_matches_offline_contract_and_receipt_binds_bytes(self):
        self.finish(self.active, self.fill(self.active))
        raw, receipt = self.active.completed()
        envelope = json.loads(raw)
        self.assertEqual(set(envelope), {"schema", "package_sha256", "annotation", "attestations"})
        annotation = package_builder.validate_submission(
            envelope, self.config["package_sha256"], self.fixture["third_id"],
            self.fixture["original_ids"], set(self.fixture["images"]))
        self.assertEqual(annotation["annotation_status"], "COMPLETED")
        self.assertEqual(receipt["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(receipt["bytes"], len(raw))
        self.assertTrue(self.active.state()["completed"])

    def test_completed_submission_cannot_be_edited_or_replaced(self):
        state = self.fill(self.active)
        self.finish(self.active, state)
        before = file_snapshot(self.fixture["workspace"])
        with self.assertRaises(ValueError):
            self.save(self.active, state, rationale="SYNTHETIC FORBIDDEN EDIT")
        try:
            self.finish(self.active, state)
        except ValueError:
            pass
        self.assertEqual(file_snapshot(self.fixture["workspace"]), before)

    def test_restart_returns_identical_completed_bytes_and_receipt(self):
        self.finish(self.active, self.fill(self.active))
        before = self.active.completed()
        restarted = self.store()
        self.assertTrue(restarted.state()["completed"])
        self.assertEqual(restarted.completed(), before)

    def test_missing_receipt_is_recovered_only_from_matching_final_and_saved_draft(self):
        self.finish(self.active, self.fill(self.active))
        before_raw, before_receipt = self.active.completed()
        receipt_path = self.fixture["workspace"] / "completion-receipt.json"
        receipt_path.unlink()
        restarted = self.store()
        raw, receipt = restarted.completed()
        self.assertEqual(raw, before_raw)
        self.assertEqual(receipt["sha256"], before_receipt["sha256"])
        self.assertTrue(receipt_path.exists())

    def test_missing_receipt_with_missing_draft_does_not_invent_recovery(self):
        self.finish(self.active, self.fill(self.active))
        receipt = self.fixture["workspace"] / "completion-receipt.json"
        receipt.unlink()
        (self.fixture["workspace"] / "draft-state.json").unlink()
        with self.assertRaises(ValueError): self.store().completed()
        self.assertFalse(receipt.exists())

    def test_tampered_final_or_receipt_is_rejected_without_repair(self):
        self.finish(self.active, self.fill(self.active))
        final = self.fixture["workspace"] / "completed-submission.json"
        original = final.read_bytes()
        changed = json.loads(original)
        changed["annotation"]["records"][0]["rationale"] = "SYNTHETIC TAMPER"
        final.write_bytes(forms.json_bytes(changed))
        with self.assertRaises(ValueError): self.store().completed()
        self.assertEqual(final.read_bytes(), forms.json_bytes(changed))
        final.write_bytes(original)
        receipt = self.fixture["workspace"] / "completion-receipt.json"
        original_receipt = json.loads(receipt.read_bytes())
        for field, value in (("sha256", "0" * 64), ("inference_authorized", 0),
                             ("scientific_freeze_created", 0), ("record_count", 3.0),
                             ("revision", float(original_receipt["revision"]))):
            with self.subTest(receipt_field=field, value=value):
                changed_receipt = {**original_receipt, field: value}
                raw = forms.json_bytes(changed_receipt)
                receipt.write_bytes(raw)
                with self.assertRaises(ValueError): self.store().completed()
                self.assertEqual(receipt.read_bytes(), raw)

    def test_failed_draft_write_does_not_acknowledge_or_advance_revision(self):
        state = self.active.state()
        with patch.object(common, "_atomic_write", side_effect=OSError("SYNTHETIC write failure")):
            with self.assertRaises(OSError): self.save(self.active, state)
        self.assertEqual(self.active.state()["revision"], state["revision"])
        self.assertEqual(self.active.state()["answered_count"], 0)

    def test_failed_receipt_write_recovers_existing_final_without_rewriting_it(self):
        state = self.fill(self.active)
        original_write = common._atomic_write

        def write(path, raw, **kwargs):
            if Path(path).name == "completion-receipt.json":
                raise OSError("SYNTHETIC receipt publication failure")
            return original_write(path, raw, **kwargs)

        with patch.object(common, "_atomic_write", side_effect=write):
            with self.assertRaises(OSError): self.finish(self.active, state)
        final = self.fixture["workspace"] / "completed-submission.json"
        before = final.read_bytes()
        self.assertFalse((self.fixture["workspace"] / "completion-receipt.json").exists())
        raw, receipt = self.store().completed()
        self.assertEqual(raw, before)
        self.assertEqual(final.read_bytes(), before)
        self.assertEqual(receipt["sha256"], hashlib.sha256(before).hexdigest())

    def test_missing_runtime_binding_never_repins_an_existing_account(self):
        self.save(self.active, self.active.state())
        binding = self.fixture["workspace"] / "runtime-binding.json"
        binding.unlink()
        before = file_snapshot(self.fixture["workspace"])
        with self.assertRaises(ValueError): self.store()
        self.assertFalse(binding.exists())
        self.assertEqual(file_snapshot(self.fixture["workspace"]), before)

    def test_deleted_draft_after_save_is_not_recreated_as_unanswered(self):
        self.save(self.active, self.active.state())
        draft = self.fixture["workspace"] / "draft-state.json"
        draft.unlink()
        before = file_snapshot(self.fixture["workspace"])
        with self.assertRaises(ValueError): self.active.state()
        with self.assertRaises(ValueError): self.store()
        self.assertFalse(draft.exists())
        self.assertEqual(file_snapshot(self.fixture["workspace"]), before)

    def test_invalid_revision_types_never_write(self):
        state = self.active.state()
        row = complete_row(state["records"][0]["opaque_id"])
        opaque = row.pop("opaque_id")
        for revision in (False, True, 0.0, -1, "0"):
            with self.subTest(revision=revision):
                with self.assertRaises(ValueError):
                    self.active.save(opaque, row, revision, complete=True)
                self.assertEqual(self.active.state()["revision"], 0)

    def test_image_change_after_start_is_never_served_and_package_remains_readonly(self):
        first = self.fixture["manifest"]["records"][0]
        self.assertEqual(self.active.image(first["opaque_id"]), self.fixture["images"][first["opaque_id"]])
        before = file_snapshot(self.fixture["package_dir"])
        self.save(self.active, self.active.state())
        self.assertEqual(file_snapshot(self.fixture["package_dir"]), before)
        (self.fixture["package_dir"] / first["native_RGB"]).write_bytes(synthetic_png(9999))
        with self.assertRaises(ValueError): self.active.image(first["opaque_id"])


class HttpTests(FixtureCase):
    def setUp(self):
        super().setUp()
        self.clock = [100.0]
        self.sessions = web.Sessions(clock=lambda: self.clock[0])
        self.app = web.create_app(self.config, sessions=self.sessions)
        self.client = self.new_client()
        self.csrf = None

    def new_client(self, app=None):
        client = TestClient(app or self.app, base_url="http://127.0.0.1:8766",
                            client=("127.0.0.1", 60000))
        self.addCleanup(client.close)
        return client

    def http_enroll(self):
        session = self.client.get("/api/session")
        self.assertEqual(session.status_code, 200, session.text)
        token = session.json()["enrollment_csrf_token"]
        result = self.client.post("/api/enroll", json=self.enrollment(),
                                  headers={"X-CSRF-Token": token})
        self.assertEqual(result.status_code, 200, result.text)
        self.csrf = result.json()["csrf_token"]
        return result.json()["state"]

    def login(self, client=None):
        client = client or self.client
        result = client.post("/api/login", json={"password": self.fixture["password"]})
        self.assertEqual(result.status_code, 200, result.text)
        self.csrf = result.json()["csrf_token"]
        return result.json()["state"]

    def save_body(self, state, index=0, **overrides):
        row = complete_row(state["records"][index]["opaque_id"])
        opaque = row.pop("opaque_id")
        return {"opaque_id": opaque, "fields": row, "revision": state["revision"],
                "complete": True, **overrides}

    def http_save(self, state, index=0, **overrides):
        return self.client.post("/api/save", json=self.save_body(state, index, **overrides),
                                headers={"X-CSRF-Token": self.csrf})

    def test_unauthenticated_private_routes_and_mutations_are_denied(self):
        for path in ("/api/state", "/api/completed", "/api/images/" + "0" * 64):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)
        row = complete_row(next(iter(self.fixture["images"])))
        opaque = row.pop("opaque_id")
        bodies = {"/api/save": {"opaque_id": opaque, "fields": row, "revision": 0, "complete": True},
                  "/api/finish": {"revision": 0, "rater_id": self.fixture["third_id"],
                                  "independent_blinded": True, "attestations": ATTESTATIONS},
                  "/api/logout": {}}
        for path, body in bodies.items():
            self.assertEqual(self.client.post(path, json=body).status_code, 401)

    def test_unenrolled_session_and_homepage_expose_no_private_identity_or_binding(self):
        response = self.client.get("/api/session")
        value = response.json()
        self.assertFalse(value["authenticated"])
        self.assertTrue(value["enrollment_required"])
        self.assertIsInstance(value["enrollment_csrf_token"], str)
        self.assertGreaterEqual(len(value["enrollment_csrf_token"]), 32)
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200, home.text)
        text = home.text + response.text
        for secret in (*self.fixture["original_ids"].values(), self.fixture["third_id"],
                       self.fixture["password"], str(self.fixture["workspace"]),
                       *self.config["excluded_identity_sha256"]):
            self.assertNotIn(secret, text)
        self.assertNotIn("records", value)

    def test_enrollment_requires_csrf_and_rejects_original_identity(self):
        for token in (None, "wrong"):
            headers = {} if token is None else {"X-CSRF-Token": token}
            self.assertEqual(self.client.post("/api/enroll", json=self.enrollment(),
                                              headers=headers).status_code, 403)
        token = self.client.get("/api/session").json()["enrollment_csrf_token"]
        response = self.client.post("/api/enroll", json=self.enrollment(
            rater_id=self.fixture["original_ids"]["A"].lower()), headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 400)
        self.assertFalse((self.fixture["workspace"] / "config.json").exists())

    def test_successful_enrollment_creates_one_authenticated_profile(self):
        state = self.http_enroll()
        self.assertEqual(state["rater_id"], self.fixture["third_id"])
        self.assertEqual(state["answered_count"], 0)
        self.assertNotIn("role", state)
        self.assertEqual(self.client.get("/api/state").status_code, 200)
        other = self.new_client()
        session = other.get("/api/session").json()
        self.assertFalse(session["enrollment_required"])
        self.assertNotIn("enrollment_csrf_token", session)
        self.assertEqual(self.login(other)["rater_id"], self.fixture["third_id"])

    def test_password_failures_are_throttled_and_expire(self):
        self.http_enroll()
        other = self.new_client()
        for _ in range(5):
            self.assertEqual(other.post("/api/login", json={"password": "wrong"}).status_code, 401)
        self.assertEqual(other.post("/api/login", json={"password": "wrong"}).status_code, 429)
        self.clock[0] += 61
        self.login(other)

    def test_session_cookie_is_distinct_from_original_annotation_cookie(self):
        from mise.annotation_ui_app import COOKIE as original_cookie
        self.assertNotEqual(web.COOKIE, original_cookie)
        self.assertEqual(web.COOKIE, "mise_adjudication_session")
        self.http_enroll()
        token = self.client.cookies.get(web.COOKIE)
        other = self.new_client()
        other.cookies.set(original_cookie, token)
        self.assertEqual(other.get("/api/state").status_code, 401)
        other.cookies.set(web.COOKIE, "SYNTHETIC-FORGED-SESSION")
        self.assertEqual(other.get("/api/state").status_code, 401)

    def test_second_login_invalidates_previous_session_and_stale_csrf(self):
        initial = self.http_enroll()
        old_token = self.client.cookies.get(web.COOKIE)
        old_csrf = self.csrf
        other = self.new_client()
        self.login(other)
        self.assertNotEqual(other.cookies.get(web.COOKIE), old_token)
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(other.post("/api/save", json=self.save_body(initial),
                                    headers={"X-CSRF-Token": old_csrf}).status_code, 403)

    def test_authenticated_mutations_require_csrf(self):
        state = self.http_enroll()
        for token in (None, "wrong"):
            headers = {} if token is None else {"X-CSRF-Token": token}
            self.assertEqual(self.client.post("/api/save", json=self.save_body(state),
                                              headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/state").json()["revision"], 0)

    def test_logout_invalidates_copied_token(self):
        self.http_enroll()
        token = self.client.cookies.get(web.COOKIE)
        response = self.client.post("/api/logout", json={}, headers={"X-CSRF-Token": self.csrf})
        self.assertEqual(response.status_code, 200)
        self.assertIn("storage", response.headers.get("clear-site-data", ""))
        self.client.cookies.set(web.COOKIE, token)
        self.assertEqual(self.client.get("/api/state").status_code, 401)

    def test_idle_expiry_preserves_saved_work(self):
        state = self.http_enroll()
        self.assertEqual(self.http_save(state).status_code, 200)
        self.clock[0] += 1801
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(self.login()["answered_count"], 1)

    def test_absolute_expiry_cannot_be_extended_by_activity(self):
        self.http_enroll()
        for _ in range(44):
            self.clock[0] += 1000
            response = self.client.get("/api/state")
        self.assertEqual(response.status_code, 401)

    def test_cookie_security_and_no_store_headers_cover_success_and_errors(self):
        self.http_enroll()
        response = self.client.post("/api/login", json={"password": self.fixture["password"]})
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        for path in ("/", "/api/state", "/does-not-exist"):
            result = self.client.get(path)
            self.assertIn("no-store", result.headers["cache-control"])
            self.assertEqual(result.headers["x-frame-options"], "DENY")
            self.assertIn("frame-ancestors 'none'", result.headers["content-security-policy"])

    def test_host_origin_cross_site_and_nonloopback_peer_are_denied(self):
        self.assertEqual(self.client.get("/", headers={"Host": "attacker.invalid"}).status_code, 403)
        self.assertEqual(self.client.post("/api/login", json={"password": "unused"},
            headers={"Origin": "https://attacker.invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)
        with TestClient(self.app, base_url="http://127.0.0.1:8766", client=("192.0.2.1", 60000)) as remote:
            self.assertEqual(remote.get("/").status_code, 403)

    def test_json_request_shape_size_and_query_parameters_are_restricted(self):
        self.assertEqual(self.client.post("/api/login", content="password=x").status_code, 415)
        self.assertEqual(self.client.post("/api/login", content="x" * 70000,
            headers={"Content-Type": "application/json"}).status_code, 413)
        self.assertEqual(self.client.post("/api/login", content='{"password":"a","password":"b"}',
            headers={"Content-Type": "application/json"}).status_code, 400)
        self.assertEqual(self.client.post("/api/login", json={"password": "x", "role": "A"}).status_code, 400)
        self.assertEqual(self.client.get("/api/session?role=A").status_code, 400)

    def test_authenticated_images_are_exact_and_unassigned_ids_are_denied(self):
        state = self.http_enroll()
        for row in state["records"]:
            response = self.client.get("/api/images/" + row["opaque_id"])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, self.fixture["images"][row["opaque_id"]])
        self.assertIn(self.client.get("/api/images/" + "f" * 64).status_code, (400, 404))
        first = state["records"][0]
        (self.fixture["package_dir"] / first["native_RGB"]).write_bytes(synthetic_png(9999))
        self.assertEqual(self.client.get("/api/images/" + first["opaque_id"]).status_code, 503)

    def test_private_server_files_and_traversal_have_no_routes(self):
        self.http_enroll()
        for path in ("/config.json", "/draft-state.json", "/completed-submission.json",
                     "/completion-receipt.json", "/runtime-binding.json", "/manifest.json",
                     "/synthetic-publication-report.json", "/docs", "/openapi.json",
                     "/assets/../config.json", "/api/images/../../config.json",
                     "/api/images/%2e%2e%2fconfig.json", "/api/annotator_A/responses"):
            with self.subTest(path=path):
                self.assertIn(self.client.get(path).status_code, (400, 404))

    def test_http_stale_revision_cannot_replace_saved_response(self):
        state = self.http_enroll()
        self.assertEqual(self.http_save(state).status_code, 200)
        self.assertEqual(self.http_save(state).status_code, 409)
        self.assertEqual(self.client.get("/api/state").json()["revision"], 1)

    def test_application_restart_requires_login_and_restores_draft(self):
        state = self.http_enroll()
        saved = self.http_save(state)
        self.assertEqual(saved.status_code, 200)
        old_token = self.client.cookies.get(web.COOKIE)
        restarted = self.new_client(web.create_app(self.config))
        restarted.cookies.set(web.COOKIE, old_token)
        self.assertEqual(restarted.get("/api/state").status_code, 401)
        restored = self.login(restarted)
        self.assertEqual(restored["records"], saved.json()["records"])
        self.assertEqual(restored["revision"], 1)

    def test_http_completion_requires_all_answers_then_downloads_exact_envelope(self):
        state = self.http_enroll()
        body = {"revision": state["revision"], "rater_id": state["rater_id"],
                "independent_blinded": True, "attestations": deepcopy(ATTESTATIONS)}
        self.assertEqual(self.client.post("/api/finish", json=body,
            headers={"X-CSRF-Token": self.csrf}).status_code, 400)
        for index in range(state["total"]):
            result = self.http_save(state, index)
            self.assertEqual(result.status_code, 200, result.text)
            state = result.json()
        body["revision"] = state["revision"]
        finished = self.client.post("/api/finish", json=body, headers={"X-CSRF-Token": self.csrf})
        self.assertEqual(finished.status_code, 200, finished.text)
        self.assertTrue(finished.json()["completed"])
        download = self.client.get("/api/completed")
        self.assertEqual(download.status_code, 200)
        self.assertIn("attachment", download.headers.get("content-disposition", ""))
        package_builder.validate_submission(download.json(), self.config["package_sha256"],
            self.fixture["third_id"], self.fixture["original_ids"], set(self.fixture["images"]))
        self.assertEqual(self.http_save(state).status_code, 409)

    def test_write_failure_is_sanitized_service_error_and_never_false_success(self):
        state = self.http_enroll()
        with patch.object(common, "_atomic_write", side_effect=OSError(str(self.fixture["workspace"]))):
            response = self.http_save(state)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(str(self.fixture["workspace"]), response.text)
        self.assertEqual(self.client.get("/api/state").json()["revision"], 0)


if __name__ == "__main__":
    unittest.main()
