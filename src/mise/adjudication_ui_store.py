"""Private human-only adjudication persistence, separate from both original raters.

Only a descriptor-bound blinded package is accepted. Original identities enter
as exclusion hashes, never as responses or raw IDs. A self-enrolled identity is
pending independent lead confirmation; completing this form creates no freeze.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import stat
import threading

from . import annotation_ui_store as base
from . import reviewer_round2_d_stage1_annotations_v2 as forms
from .reviewer_round2_d_annotations import validate_public_package
from .reviewer_round2_d_adjudication_package_v1 import SUBMISSION_SCHEMA, ADJUDICATION_SCHEMA, ATTESTATION_FIELDS

AnnotationError = base.AnnotationError
ConflictError = base.ConflictError
IntegrityError = base.IntegrityError
IDENTITY_STATUS = "SELF_DECLARED_PENDING_LEAD_CONFIRMATION"
RUNTIME_SCHEMA = "mise.adjudication-ui.runtime.v1"
FIELDS = base.FIELDS
_require = base._require


def _digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _identity(value):
    _require(base._valid_text(value) and value == value.strip() and 1 <= len(value) <= 200
             and not any(ord(c) < 32 or ord(c) == 127 for c in value),
             "Enter your genuine researcher ID (1–200 characters).", AnnotationError)
    return value.casefold()


def identity_sha256(value):
    return hashlib.sha256(_identity(value).encode("utf-8")).hexdigest()


def _read_existing(path, *, limit=base.MAX_JSON_BYTES):
    """Read private single-link bytes without repairing or changing sealed inputs."""
    path = base._path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                 and stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.getuid()
                 and info.st_size <= limit, "A bound private file is unsafe.")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        _require(len(raw) == info.st_size and len(raw) <= limit
                 and (info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                 == (after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                 "A bound private file changed during reading.")
        return raw


def validate_runtime_config(config):
    fields = {"schema", "package_root", "publication_report", "publication_report_sha256",
              "package_sha256", "expected_record_count", "workspace", "excluded_identity_sha256",
              "enrollment_armed"}
    _require(isinstance(config, dict) and set(config) == fields and config["schema"] == RUNTIME_SCHEMA,
             "The reviewed runtime configuration is required.")
    result = deepcopy(config)
    for field in ("package_root", "publication_report", "workspace"):
        value = config[field]
        _require(isinstance(value, str) and Path(value).is_absolute(), "Runtime paths must be absolute.")
        result[field] = str(base._path(value))
    _require(_digest(config["publication_report_sha256"]) and _digest(config["package_sha256"]),
             "The exact package and report hashes are required.")
    _require(type(config["expected_record_count"]) is int and 1 <= config["expected_record_count"] <= 200,
             "The exact disputed record count is required.")
    exclusions = config["excluded_identity_sha256"]
    _require(isinstance(exclusions, list) and len(exclusions) == 2
             and all(_digest(value) for value in exclusions) and len(set(exclusions)) == 2,
             "Both original identity exclusion hashes are required.")
    _require(type(config["enrollment_armed"]) is bool, "Enrollment arming must be explicit.")
    workspace, package = Path(result["workspace"]), Path(result["package_root"])
    report = Path(result["publication_report"])
    _require(workspace != Path(workspace.anchor) and workspace != Path.home()
             and not workspace.is_relative_to(base.ROOT) and not base.ROOT.is_relative_to(workspace),
             "Use a dedicated adjudication workspace outside the repository.")
    _require(not workspace.is_relative_to(package) and not package.is_relative_to(workspace)
             and not report.is_relative_to(workspace),
             "The response workspace must be separate from the sealed package and report.")
    _require(workspace.parent.is_dir(), "The private workspace parent must already exist.")
    return result


def read_runtime_config(path):
    return validate_runtime_config(base._parse(_read_existing(path)))


def _private_existing_directory(path):
    path = base._path(path)
    info = path.stat()
    _require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
             and stat.S_IMODE(info.st_mode) == 0o700, "Bound package directories must remain private.")


def _fields(fields, *, complete):
    _require(isinstance(fields, dict) and set(fields) == set(FIELDS),
             "Supply exactly category, cue, target visibility, and rationale.", AnnotationError)
    rubric = forms.rubric_document()
    for field, options in (("category", rubric["categories"]), ("cue", rubric["cue"]),
                           ("target_visibility", rubric["target_visibility"])):
        value = fields[field]
        _require(value is None and not complete or isinstance(value, str) and value in options,
                 f"Choose a valid {field.replace('_', ' ')}.", AnnotationError)
    value = fields["rationale"]
    _require(base._valid_text(value) and len(value) <= base.MAX_RATIONALE
             and (not complete or bool(value.strip())),
             "Write a rationale (maximum 4000 characters).", AnnotationError)


def _answered(row):
    return all(row[field] is not None for field in FIELDS) and bool(row["rationale"].strip())


def _attestations(values):
    _require(isinstance(values, dict) and set(values) == set(ATTESTATION_FIELDS)
             and all(values[field] is True for field in ATTESTATION_FIELDS),
             "Personally confirm all three third-human and non-exposure statements.", AnnotationError)


class AdjudicationStore:
    def __init__(self, config):
        self.runtime = validate_runtime_config(config)
        self.workspace = Path(self.runtime["workspace"])
        self.package_root = Path(self.runtime["package_root"])
        self.lock = threading.RLock()
        self.binding = {key: deepcopy(value) for key, value in self.runtime.items() if key != "enrollment_armed"}
        self.binding_sha256 = base._sha(base._json_bytes(self.binding))
        self.package, self.rubric, self.files = self._load_package()
        self.order = [row["opaque_id"] for row in self.package["records"]]
        self.ids = set(self.order)
        self.config = None
        base._private_directory(self.workspace)
        with self._locked():
            binding_path = self.workspace / "runtime-binding.json"
            if not binding_path.exists():
                _require(not any((self.workspace / name).exists() for name in
                                 ("config.json", "draft-state.json", "completed-submission.json", "completion-receipt.json")),
                         "Existing response state has no matching runtime binding.")
                base._atomic_write(binding_path, base._json_bytes(self.binding), exclusive=True)
            self._check_binding()
            self.config = self._load_config()
            if self.config is None:
                _require(not any((self.workspace / name).exists() for name in
                                 ("draft-state.json", "completed-submission.json", "completion-receipt.json")),
                         "Response state exists without its enrolled account.")
            else:
                draft = self._draft()
                self._completion(draft)

    @contextmanager
    def _locked(self):
        with self.lock, base._file_lock(self.workspace):
            yield

    def _load_package(self):
        report_raw = _read_existing(self.runtime["publication_report"])
        _require(base._sha(report_raw) == self.runtime["publication_report_sha256"],
                 "The sealed publication report changed.")
        report = base._parse(report_raw)
        _require(isinstance(report, dict)
                 and report.get("status") == "PUBLISHED_AND_HASH_VERIFIED_PENDING_GENUINE_HUMAN"
                 and report.get("output_dir") == str(self.package_root)
                 and type(report.get("record_count")) is int
                 and report["record_count"] == self.runtime["expected_record_count"]
                 and report.get("package_sha256") == self.runtime["package_sha256"]
                 and isinstance(report.get("files"), dict), "The sealed package report does not match this runtime.")
        _private_existing_directory(self.package_root)
        _private_existing_directory(self.package_root / "images")
        manifest_raw = _read_existing(self.package_root / "manifest.json")
        _require(base._sha(manifest_raw) == self.runtime["package_sha256"], "The blinded manifest hash changed.")
        package = base._parse(manifest_raw)
        _require(isinstance(package, dict) and set(package) == {"schema", "records"}
                 and isinstance(package["records"], list)
                 and len(package["records"]) == self.runtime["expected_record_count"],
                 "The exact disputed public manifest is required.")
        try:
            ids = validate_public_package(package)
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise IntegrityError("The blinded package schema is invalid.") from error
        expected = {"manifest.json", "rubric.json", "index.html", "README.txt"}
        expected.update(f"images/{opaque}.png" for opaque in ids)
        _require(set(report["files"]) == expected
                 and set(os.listdir(self.package_root)) == {"manifest.json", "rubric.json", "index.html", "README.txt", "images"}
                 and set(os.listdir(self.package_root / "images")) == {f"{opaque}.png" for opaque in ids},
                 "The package contains missing or unreviewed files.")
        rubric = None
        for name in sorted(expected):
            descriptor = report["files"][name]
            _require(isinstance(descriptor, dict) and set(descriptor) == {"sha256", "bytes"}
                     and _digest(descriptor["sha256"]) and type(descriptor["bytes"]) is int
                     and descriptor["bytes"] >= 0, "The package descriptor is invalid.")
            raw = _read_existing(self.package_root / name,
                                 limit=base.MAX_PNG_BYTES if name.endswith(".png") else base.MAX_JSON_BYTES)
            _require(len(raw) == descriptor["bytes"] and base._sha(raw) == descriptor["sha256"],
                     "A reviewed package file changed.")
            if name.endswith(".png"):
                base._check_png(raw)
            if name == "rubric.json":
                rubric = base._parse(raw)
        _require(rubric == forms.rubric_document()
                 and forms.json_bytes(rubric) == forms.json_bytes(forms.rubric_document()),
                 "The exact unchanged rubric is required.")
        return package, rubric, deepcopy(report["files"])

    def _check_binding(self):
        current = base._parse(base._read(self.workspace / "runtime-binding.json", private=True))
        _require(base._json_bytes(current) == base._json_bytes(self.binding),
                 "The persisted runtime binding changed.")

    def _load_config(self):
        path = base._path(self.workspace / "config.json")
        if not path.exists():
            return None
        document = base._parse(base._read(path, private=True))
        expected = {"schema", "rater_id", "identity_status", "password_algorithm", "iterations", "salt",
                    "password_hash", "runtime_binding_sha256", "independent_blinded", "attestations", "enrolled_at_utc"}
        _require(isinstance(document, dict) and set(document) == expected
                 and document["schema"] == "mise.adjudication-ui.account.v1"
                 and document["identity_status"] == IDENTITY_STATUS
                 and document["password_algorithm"] == "pbkdf2_hmac_sha256"
                 and type(document["iterations"]) is int and document["iterations"] == base.PBKDF2_ROUNDS
                 and _digest(document["salt"]) and _digest(document["password_hash"])
                 and document["runtime_binding_sha256"] == self.binding_sha256
                 and document["independent_blinded"] is True
                 and isinstance(document["enrolled_at_utc"], str), "The enrolled account failed validation.")
        try:
            _attestations(document["attestations"])
            self._check_identity(document["rater_id"])
        except AnnotationError as error:
            raise IntegrityError("The enrolled identity or attestations failed validation.") from error
        return document

    def _check_identity(self, rater_id):
        candidate = identity_sha256(rater_id)
        _require(not any(hmac.compare_digest(candidate, original)
                         for original in self.runtime["excluded_identity_sha256"]),
                 "This assignment requires the distinct third researcher.", AnnotationError)

    def _account(self):
        self._check_binding()
        current = self._load_config()
        _require(current is not None, "The third researcher must enroll first.", ConflictError)
        _require(self.config is None or current == self.config, "The enrolled account changed during this session.")
        self.config = current
        return current

    def enrollment_required(self):
        with self._locked():
            self._check_binding()
            current = self._load_config()
            _require(self.config is None or current == self.config, "The enrolled account changed.")
            return current is None and self.runtime["enrollment_armed"]

    def enroll(self, rater_id, password, confirm_password, independent_blinded,
               genuine_third_human, did_not_annotate_original_assignments, no_forbidden_materials_viewed):
        self._check_identity(rater_id)
        _require(base._valid_text(password) and 12 <= len(password) <= 1024 and bool(password.strip())
                 and isinstance(confirm_password, str) and password == confirm_password,
                 "Use a private password of at least 12 characters and repeat it exactly.", AnnotationError)
        _require(independent_blinded is True, "Confirm your independent blinded participation.", AnnotationError)
        attestations = {"genuine_third_human": genuine_third_human,
                        "did_not_annotate_original_assignments": did_not_annotate_original_assignments,
                        "no_forbidden_materials_viewed": no_forbidden_materials_viewed}
        _attestations(attestations)
        salt = secrets.token_bytes(32)
        password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, base.PBKDF2_ROUNDS).hex()
        with self._locked():
            self._check_binding()
            _require(self.runtime["enrollment_armed"] and self.config is None and self._load_config() is None,
                     "Enrollment is closed; sign in with your existing password.", ConflictError)
            _require(not any((self.workspace / name).exists() for name in
                             ("draft-state.json", "completed-submission.json", "completion-receipt.json")),
                     "Unexpected response state exists before enrollment.")
            document = {"schema": "mise.adjudication-ui.account.v1", "rater_id": rater_id,
                        "identity_status": IDENTITY_STATUS, "password_algorithm": "pbkdf2_hmac_sha256",
                        "iterations": base.PBKDF2_ROUNDS, "salt": salt.hex(), "password_hash": password_hash,
                        "runtime_binding_sha256": self.binding_sha256, "independent_blinded": True,
                        "attestations": attestations, "enrolled_at_utc": datetime.now(timezone.utc).isoformat()}
            base._atomic_write(self.workspace / "config.json", base._json_bytes(document), exclusive=True)
            self.config = document
            # Both durable writes must succeed before enrollment is acknowledged.
            # If the process stops after the account write, a missing draft is an
            # integrity failure on restart, never an invitation to reset work.
            draft = self._new_blank_draft()
            base._atomic_write(self.workspace / "draft-state.json", base._json_bytes(draft), exclusive=True)
            return self._view(draft)

    def authenticate(self, password):
        if not base._valid_text(password) or not 1 <= len(password) <= 1024:
            return False
        with self._locked():
            self._check_binding()
            current = self._load_config()
            _require(self.config is None or current == self.config, "The enrolled account changed.")
            salt = bytes.fromhex(current["salt"]) if current else bytes(32)
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, base.PBKDF2_ROUNDS)
            expected = bytes.fromhex(current["password_hash"]) if current else bytes(32)
            matched = hmac.compare_digest(actual, expected)
            if current:
                self.config = current
            return current is not None and matched

    def _new_blank_draft(self):
        return {"schema": "mise.adjudication-ui.draft.v1", "status": "DRAFT_NOT_SUBMITTED", "revision": 0,
                "package_sha256": self.runtime["package_sha256"], "runtime_binding_sha256": self.binding_sha256,
                "records": [{"opaque_id": opaque, "category": None, "cue": None,
                             "target_visibility": None, "rationale": ""} for opaque in self.order]}

    def _draft(self):
        path = base._path(self.workspace / "draft-state.json")
        _require(path.exists(), "The enrolled account's saved draft is missing. Stop for review; no reset was performed.")
        document = base._parse(base._read(path, private=True))
        _require(isinstance(document, dict)
                 and set(document) == {"schema", "status", "revision", "package_sha256", "runtime_binding_sha256", "records"}
                 and document["schema"] == "mise.adjudication-ui.draft.v1" and document["status"] == "DRAFT_NOT_SUBMITTED"
                 and type(document["revision"]) is int and document["revision"] >= 0
                 and document["package_sha256"] == self.runtime["package_sha256"]
                 and document["runtime_binding_sha256"] == self.binding_sha256
                 and isinstance(document["records"], list), "The saved draft metadata changed.")
        rows = document["records"]
        _require(all(isinstance(row, dict) and set(row) == {"opaque_id", *FIELDS} for row in rows)
                 and [row["opaque_id"] for row in rows] == self.order, "The draft's assigned IDs or order changed.")
        try:
            for row in rows:
                _fields({field: row[field] for field in FIELDS}, complete=False)
        except AnnotationError as error:
            raise IntegrityError("The saved draft contains invalid fields.") from error
        return document

    def _validate_envelope(self, document):
        _require(isinstance(document, dict) and set(document) == {"schema", "package_sha256", "annotation", "attestations"}
                 and document["schema"] == SUBMISSION_SCHEMA and document["package_sha256"] == self.runtime["package_sha256"],
                 "The completed submission envelope failed validation.")
        _attestations(document["attestations"])
        annotation = document["annotation"]
        _require(isinstance(annotation, dict) and set(annotation) == {"schema", "annotation_status", "rater_id", "rater_kind", "independent_blinded", "records"}
                 and annotation["schema"] == ADJUDICATION_SCHEMA and annotation["annotation_status"] == forms.COMPLETED
                 and annotation["rater_kind"] == "HUMAN" and annotation["independent_blinded"] is True
                 and annotation["rater_id"] == self.config["rater_id"] and isinstance(annotation["records"], list),
                 "The completed human identity or schema failed validation.")
        self._check_identity(annotation["rater_id"])
        rows = annotation["records"]
        _require(all(isinstance(row, dict) and set(row) == {"opaque_id", *FIELDS} for row in rows)
                 and [row["opaque_id"] for row in rows] == self.order,
                 "The completed submission must cover exactly the assigned disputed IDs.")
        for row in rows:
            _fields({field: row[field] for field in FIELDS}, complete=True)

    def _completion(self, draft):
        final = base._path(self.workspace / "completed-submission.json")
        receipt_path = base._path(self.workspace / "completion-receipt.json")
        if not final.exists():
            _require(not receipt_path.exists(), "A receipt exists without its completed submission.")
            return None
        _require((self.workspace / "draft-state.json").exists(), "A final submission has no saved draft.")
        raw = base._read(final, private=True)
        document = base._parse(raw)
        try:
            self._validate_envelope(document)
        except AnnotationError as error:
            raise IntegrityError("The saved completed submission failed validation.") from error
        _require(document["annotation"]["records"] == draft["records"], "Completed submission differs from the locked draft.")
        descriptor = {"schema": "mise.adjudication-ui.completion-receipt.v1", "status": "COMPLETE",
                      "validator_status": "PASS", "rater_id": self.config["rater_id"],
                      "identity_status": IDENTITY_STATUS, "filename": "completed-submission.json",
                      "sha256": base._sha(raw), "bytes": len(raw), "record_count": len(self.order),
                      "revision": draft["revision"] + 1, "package_sha256": self.runtime["package_sha256"],
                      "runtime_binding_sha256": self.binding_sha256,
                      "scientific_freeze_created": False, "inference_authorized": False}
        if receipt_path.exists():
            receipt = base._parse(base._read(receipt_path, private=True))
            _require(isinstance(receipt, dict) and set(receipt) == {*descriptor, "saved_at_utc"}
                     and isinstance(receipt["saved_at_utc"], str)
                     and base._json_bytes({key: receipt[key] for key in descriptor}) == base._json_bytes(descriptor),
                     "The completion receipt does not match the immutable submission.")
        else:
            # A crash may leave a durable final without its sidecar. Only after
            # exact envelope/draft/binding validation may this missing receipt be added.
            self._load_package()
            receipt = {**descriptor, "saved_at_utc": datetime.now(timezone.utc).isoformat()}
            base._atomic_write(receipt_path, base._json_bytes(receipt), exclusive=True)
        base._sync_directory(self.workspace)
        return raw, receipt

    def _view(self, draft, completed=None):
        rows = [{**public, **answer} for public, answer in zip(self.package["records"], draft["records"], strict=True)]
        answered = sum(_answered(row) for row in draft["records"])
        return {"rater_id": self.config["rater_id"], "identity_status": IDENTITY_STATUS,
                "revision": completed[1]["revision"] if completed else draft["revision"],
                "total": len(self.order), "answered_count": answered, "remaining": len(self.order) - answered,
                "percent": round(100 * answered / len(self.order), 1),
                "current_index": next((i for i, row in enumerate(draft["records"]) if not _answered(row)), 0),
                "records": rows, "rubric": deepcopy(self.rubric), "completed": completed is not None,
                "receipt": deepcopy(completed[1]) if completed else None, "package_sha256": self.runtime["package_sha256"]}

    def state(self):
        with self._locked():
            self._account()
            draft = self._draft()
            return self._view(draft, self._completion(draft))

    def image(self, opaque_id):
        _require(isinstance(opaque_id, str) and opaque_id in self.ids, "Unknown assigned image.", AnnotationError)
        with self._locked():
            self._account()
            name = f"images/{opaque_id}.png"
            raw = _read_existing(self.package_root / name, limit=base.MAX_PNG_BYTES)
            descriptor = self.files[name]
            _require(base._sha(raw) == descriptor["sha256"] and len(raw) == descriptor["bytes"],
                     "The native image changed; adjudication is blocked.")
            return raw

    def save(self, opaque_id, fields, revision, complete=False):
        _require(type(complete) is bool, "Invalid save mode.", AnnotationError)
        _fields(fields, complete=complete)
        with self._locked():
            self._account()
            draft = self._draft()
            _require(self._completion(draft) is None, "This submission is complete and locked.", ConflictError)
            _require(type(revision) is int and revision == draft["revision"],
                     "This draft changed in another tab. Reload before saving.", ConflictError)
            _require(isinstance(opaque_id, str) and opaque_id in self.ids, "Unknown assigned image.", AnnotationError)
            draft["records"][self.order.index(opaque_id)] = {"opaque_id": opaque_id, **deepcopy(fields)}
            draft["revision"] += 1
            base._atomic_write(self.workspace / "draft-state.json", base._json_bytes(draft))
            return self._view(draft)

    def finish(self, revision, rater_id, independent_blinded, attestations):
        _attestations(attestations)
        _require(independent_blinded is True, "Confirm independent blinded adjudication.", AnnotationError)
        with self._locked():
            self._account()
            draft = self._draft()
            _require(self._completion(draft) is None, "This submission is already complete and locked.", ConflictError)
            _require(type(revision) is int and revision == draft["revision"],
                     "This draft changed in another tab. Reload before finishing.", ConflictError)
            _require(rater_id == self.config["rater_id"], "Confirm your exact enrolled researcher ID.", AnnotationError)
            for row in draft["records"]:
                _fields({field: row[field] for field in FIELDS}, complete=True)
            self._load_package()
            document = {"schema": SUBMISSION_SCHEMA, "package_sha256": self.runtime["package_sha256"],
                        "annotation": {"schema": ADJUDICATION_SCHEMA, "annotation_status": forms.COMPLETED,
                                       "rater_id": rater_id, "rater_kind": "HUMAN", "independent_blinded": True,
                                       "records": deepcopy(draft["records"])}, "attestations": deepcopy(attestations)}
            self._validate_envelope(document)
            base._atomic_write(self.workspace / "completed-submission.json", base._json_bytes(document), exclusive=True)
            return self._view(draft, self._completion(draft))

    def completed(self):
        with self._locked():
            self._account()
            result = self._completion(self._draft())
            _require(result is not None, "This submission is not completed yet.", ConflictError)
            return result
