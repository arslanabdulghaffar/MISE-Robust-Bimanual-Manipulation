"""Local human-entry persistence over the two *public* frozen RGB packages.

This module has no scientific data inputs. The only frozen function invoked for
responses is the unchanged v2 form validator. It never compares raters' answers,
infers labels, or asserts that configured identities prove physical attendance.
Private drafts are not scientific response documents; only Finish constructs a
completed v2 form after the human's explicit identity and independence attestation.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import stat
import struct
import tempfile
import threading
import zlib

from . import reviewer_round2_d_stage1_annotations_v2 as frozen

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data/reviewer_round2_experiment_d_v1/annotations/public"
DEFAULT_WORKSPACE = ROOT / "data/reviewer_round2_experiment_d_v1/annotations/human_responses_local"
ROLE_PACKAGES = {"A": "annotator_1", "B": "annotator_2"}
FIELDS = tuple(frozen.RESPONSE_FIELDS)
COUNT = 200
# Covers 200 × 4000-character rationales even with JSON-escaped astral Unicode.
MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_PNG_BYTES = 4 * 1024 * 1024
MAX_RATIONALE = 4000
PBKDF2_ROUNDS = 600000


class AnnotationError(ValueError):
    """Invalid human request; safe to display without filesystem details."""


class ConflictError(AnnotationError):
    """Stale revision or locked completed submission; reload is required."""


class IntegrityError(AnnotationError):
    """Input or saved-state integrity failed; stop instead of guessing."""


def _require(condition, message, error=IntegrityError):
    if not condition:
        raise error(message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _valid_text(value):
    return isinstance(value, str) and not any(0xd800 <= ord(char) <= 0xdfff for char in value)


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON keys are forbidden.")
        result[key] = value
    return result


def _parse(raw):
    try:
        return json.loads(raw, object_pairs_hook=_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise IntegrityError("Invalid saved or package JSON; nothing was overwritten.") from exc


def _path(path):
    """Reject symlinks in *every* component, before opening any bytes."""
    value = Path(os.path.abspath(os.fspath(path)))
    for item in reversed((value, *value.parents)):
        if item.is_symlink():
            raise IntegrityError("Symlink paths are not permitted.")
    return value


def _workspace_path(workspace):
    path = _path(workspace)
    _require(path != Path(path.anchor) and path != Path.home(),
             "Choose a dedicated private response directory.")
    if path.is_relative_to(ROOT):
        _require(path == DEFAULT_WORKSPACE or path.is_relative_to(DEFAULT_WORKSPACE),
                 "In-repository responses must use the dedicated human_responses_local workspace.")
    _require(not ROOT.is_relative_to(path), "Response workspace cannot contain the repository.")
    return path


def _public_path(public_root):
    path = _path(public_root)
    temporary = Path(tempfile.gettempdir()).resolve()
    external_fixture = (path != temporary and path.is_relative_to(temporary)
                        and not path.is_relative_to(ROOT) and not ROOT.is_relative_to(path))
    _require(path == PUBLIC_ROOT or external_fixture,
             "Only the frozen public packages or external temporary fixtures are accepted.")
    _require(path.is_dir(), "The public package directory is unavailable.")
    return path


def _read(path, *, private=False, limit=MAX_JSON_BYTES):
    path = _path(path)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            info = os.fstat(stream.fileno())
            if private and stat.S_ISREG(info.st_mode) and info.st_nlink == 2:
                _recover_publication_link(path, info)
                info = os.fstat(stream.fileno())
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                     "Only ordinary, non-hardlinked files are accepted.")
            if private:
                _require(stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.getuid(),
                         "Private files must be owner-only (0600).")
            _require(info.st_size <= limit, "File exceeds the safe size limit.")
            raw = stream.read(limit + 1)
            _require(len(raw) <= limit, "File exceeds the safe size limit.")
            return raw
    except OSError as exc:
        raise IntegrityError("A required file cannot be read safely.") from exc


def _recover_publication_link(path, info):
    """Recover process death between exclusive link publication and temp unlink.

Only one redundant, owner-private temporary *name for this same inode* may be
removed. Arbitrary hardlinks remain forbidden. No content is changed, replaced,
or read through the temporary name. Public scientific files never use this.
"""
    _private_directory(path.parent)
    _require(stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.getuid(),
             "Unsafe private publication link.")
    matches = []
    for entry in path.parent.iterdir():
        if not entry.name.startswith(".pending-") or entry.is_symlink():
            continue
        candidate = entry.lstat()
        if (candidate.st_ino, candidate.st_dev) == (info.st_ino, info.st_dev):
            matches.append(entry)
    _require(len(matches) == 1, "Unexpected hardlink in a private response file.")
    matches[0].unlink()
    _sync_directory(path.parent)


def _private_directory(path):
    path = _path(path)
    if not path.exists():
        path.mkdir(mode=0o700, parents=True, exist_ok=False)
    info = path.stat()
    _require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
             and info.st_uid == os.getuid(), "Private directories must be owner-only (0700).")
    return path


def _sync_directory(path):
    descriptor = os.open(_path(path), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _atomic_write(path, raw, *, exclusive=False):
    """Durable atomic replace for drafts, no-clobber atomic link for finals.

If fsync fails after publication the request still fails visibly; a subsequent
load validates the published bytes instead of silently overwriting them.
"""
    path = _path(path)
    parent = _private_directory(path.parent)
    _require(len(raw) <= MAX_JSON_BYTES, "Output exceeds the safe size limit.")
    if path.exists():
        if exclusive:
            raise ConflictError("This private file already exists; it was not overwritten.")
        _read(path, private=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".pending-", dir=parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if exclusive:
            try:
                os.link(temporary, path, follow_symlinks=False)
            except FileExistsError as exc:
                raise ConflictError("This submission already exists; it was not overwritten.") from exc
            temporary.unlink()
        else:
            os.replace(temporary, path)
        _sync_directory(parent)
    finally:
        if temporary.exists():
            temporary.unlink()


@contextmanager
def _file_lock(directory):
    directory = _private_directory(directory)
    lock_path = _path(directory / ".write.lock")
    descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(descriptor)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                 and stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.getuid(),
                 "The private lock file is unsafe.")
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def configure(workspace, raters):
    """Register two lead-confirmed identities; never overwrite existing config.

The launcher obtains the explicit project-lead confirmation. Synthetic tests
use external temporary workspaces and clearly synthetic identities only.
"""
    _require(isinstance(raters, dict) and set(raters) == set(ROLE_PACKAGES),
             "Configure exactly Annotator A and Annotator B.", AnnotationError)
    identities, passwords, entries = [], [], {}
    for role in ROLE_PACKAGES:
        entry = raters[role]
        _require(isinstance(entry, dict) and set(entry) == {"rater_id", "password"},
                 "Each rater requires an ID and password.", AnnotationError)
        identity, password = entry["rater_id"], entry["password"]
        _require(_valid_text(identity) and identity == identity.strip()
                 and 1 <= len(identity) <= 200 and not any(ord(c) < 32 for c in identity),
                 "Enter each genuine human rater ID (1–200 characters).", AnnotationError)
        _require(_valid_text(password) and 12 <= len(password) <= 1024 and bool(password.strip()),
                 "Use a separate password of at least 12 characters for each rater.", AnnotationError)
        identities.append(identity.casefold())
        passwords.append(password)
        salt = secrets.token_bytes(32)
        hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
        entries[role] = {"rater_id": identity, "salt": salt.hex(), "password_hash": hashed.hex()}
    _require(len(set(identities)) == 2 and len(set(passwords)) == 2,
             "The two genuine human IDs and passwords must be distinct.", AnnotationError)
    target = _private_directory(_workspace_path(workspace))
    config = {"schema": "mise.annotation-ui.private-config.v1", "roles": entries,
              "password_algorithm": "pbkdf2_hmac_sha256", "iterations": PBKDF2_ROUNDS,
              "identities_configured_by_project_lead": True,
              "identity_note": "Project-lead registration and human attestations, not independent proof of physical attendance."}
    with _file_lock(target):
        _atomic_write(target / "config.json", _json_bytes(config), exclusive=True)
    return target / "config.json"


def _check_png(raw):
    _require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "Expected native PNG bytes.")
    offset, kinds, compressed = 8, [], bytearray()
    while offset < len(raw):
        _require(offset + 12 <= len(raw), "Truncated native PNG.")
        size = int.from_bytes(raw[offset:offset + 4], "big")
        kind = raw[offset + 4:offset + 8]
        end = offset + 12 + size
        _require(end <= len(raw) and kind in {b"IHDR", b"IDAT", b"IEND"},
                 "PNG contains invalid chunks or nonessential metadata.")
        payload = raw[offset + 8:end - 4]
        _require(zlib.crc32(kind + payload) & 0xffffffff == int.from_bytes(raw[end - 4:end], "big"),
                 "PNG checksum failed.")
        if kind == b"IHDR":
            _require(not kinds and size == 13
                     and struct.unpack(">IIBBBBB", payload) == (256, 256, 8, 2, 0, 0, 0),
                     "Expected unchanged native 256×256 RGB PNG.")
        elif kind == b"IDAT":
            _require(bool(kinds) and kinds[-1] in {b"IHDR", b"IDAT"}, "Invalid PNG chunk order.")
            compressed.extend(payload)
        else:
            _require(size == 0 and bool(kinds) and kinds[-1] == b"IDAT" and end == len(raw),
                     "Invalid PNG ending.")
        kinds.append(kind)
        offset = end
    _require(kinds and kinds[-1] == b"IEND", "Incomplete native PNG.")
    decoder = zlib.decompressobj()
    expected = 256 * (1 + 256 * 3)
    try:
        pixels = decoder.decompress(bytes(compressed), expected + 1)
    except zlib.error as exc:
        raise IntegrityError("Invalid native PNG data.") from exc
    _require(len(pixels) == expected and decoder.eof and not decoder.unused_data
             and not decoder.unconsumed_tail and all(pixels[i] <= 4 for i in range(0, expected, 769)),
             "Invalid or oversized native PNG pixel stream.")


def _load_packages(public_root):
    root = _public_path(public_root)
    packages, bindings = {}, {}
    for role, name in ROLE_PACKAGES.items():
        directory = _path(root / name)
        raw_documents = {name: _read(directory / name) for name in
                         ("manifest.json", "annotation-template.json", "rubric.json")}
        manifest, template, rubric = (_parse(raw_documents[name]) for name in
                                      ("manifest.json", "annotation-template.json", "rubric.json"))
        _require(isinstance(manifest, dict) and set(manifest) == {"schema", "records"}
                 and isinstance(manifest["records"], list) and len(manifest["records"]) == COUNT,
                 "Each public package must contain exactly 200 records.")
        try:
            frozen.validate_template_or_response(template, manifest)
        except (PermissionError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise IntegrityError("The public manifest/template violates the frozen v2 contract.") from exc
        _require(template["annotation_status"] == frozen.UNANSWERED,
                 "Only untouched, unanswered source templates are allowed.")
        _require(rubric == frozen.rubric_document(), "The frozen public rubric has changed.")
        order = [row["opaque_id"] for row in manifest["records"]]
        _require([row["opaque_id"] for row in template["records"]] == order,
                 "Template and manifest assignment order must match exactly.")
        image_hashes = {}
        for row in manifest["records"]:
            # Frozen validation already enforces exactly images/<opaque_id>.png.
            image = _path(directory / row["native_RGB"])
            _require(image.is_relative_to(directory / "images"), "Image path escaped its public package.")
            raw = _read(image, limit=MAX_PNG_BYTES)
            _check_png(raw)
            image_hashes[row["opaque_id"]] = {"sha256": _sha(raw), "bytes": len(raw)}
        image_directory = _path(directory / "images")
        _require({p.name for p in image_directory.iterdir()} == {f"{item}.png" for item in order},
                 "The image directory does not exactly match its assigned IDs.")
        bindings[role] = {"documents": {name: {"sha256": _sha(raw), "bytes": len(raw)}
                                       for name, raw in raw_documents.items()}, "images": image_hashes}
        packages[role] = {"directory": directory, "manifest": manifest, "template": template,
                          "rubric": rubric, "order": order, "images": image_hashes}
    _require(set(packages["A"]["order"]) == set(packages["B"]["order"])
             and bindings["A"]["images"] == bindings["B"]["images"],
             "The two original packages must bind the same native image population.")
    return packages, {"schema": "mise.annotation-ui.public-integrity.v1", "packages": bindings}


def validate_public_packages(public_root=PUBLIC_ROOT):
    """Read-only check; creates no credentials, drafts, or other files."""
    packages, binding = _load_packages(public_root)
    return {"status": "PASS", "assigned_per_annotator": COUNT,
            "roles": {role: {"package": ROLE_PACKAGES[role], "record_count": len(item["order"]),
                             "public_package_sha256": item["template"]["public_package_sha256"],
                             "native_image_count": len(item["images"])}
                      for role, item in packages.items()},
            "integrity_sha256": _sha(_json_bytes(binding)),
            "source_files_modified": False, "scientific_private_inputs_read": False}


class AnnotationStore:
    """Persistence boundary; HTTP must derive role from its authenticated session."""

    def __init__(self, public_root, workspace):
        self.public_root = _public_path(public_root)
        self.workspace = _workspace_path(workspace)
        _require(not self.workspace.is_relative_to(self.public_root)
                 and not self.public_root.is_relative_to(self.workspace),
                 "Private responses must be outside public package directories.")
        _private_directory(self.workspace)
        self.config = _parse(_read(self.workspace / "config.json", private=True))
        self._validate_config()
        self.packages, self.binding = _load_packages(self.public_root)
        with _file_lock(self.workspace):
            binding_path = _path(self.workspace / "package-integrity.json")
            if binding_path.exists():
                _require(_parse(_read(binding_path, private=True)) == self.binding,
                         "Public package bytes changed since this workspace was initialized.")
            else:
                _require(not any(_path(self.workspace / f"annotator_{role}" / name).exists()
                                 for role in ROLE_PACKAGES for name in
                                 ("draft-state.json", "completed-response.json", "completion-receipt.json")),
                         "Package integrity binding is missing from an existing response workspace.")
                _atomic_write(binding_path, _json_bytes(self.binding), exclusive=True)
        self.locks = {role: threading.RLock() for role in ROLE_PACKAGES}
        for role in ROLE_PACKAGES:
            _private_directory(self.workspace / f"annotator_{role}")

    def _validate_config(self):
        config = self.config
        _require(isinstance(config, dict)
                 and config.get("schema") == "mise.annotation-ui.private-config.v1"
                 and config.get("password_algorithm") == "pbkdf2_hmac_sha256"
                 and config.get("iterations") == PBKDF2_ROUNDS
                 and config.get("identities_configured_by_project_lead") is True
                 and isinstance(config.get("roles"), dict) and set(config["roles"]) == set(ROLE_PACKAGES),
                 "Invalid private authentication configuration.")
        identities = []
        for entry in config["roles"].values():
            _require(isinstance(entry, dict) and set(entry) == {"rater_id", "salt", "password_hash"}
                     and _valid_text(entry["rater_id"]) and entry["rater_id"].strip(),
                     "Invalid registered human identity.")
            identities.append(entry["rater_id"].casefold())
            for key in ("salt", "password_hash"):
                _require(isinstance(entry[key], str) and len(entry[key]) == 64
                         and all(c in "0123456789abcdef" for c in entry[key]),
                         "Invalid private credential hash.")
        _require(len(set(identities)) == 2, "Two distinct genuine human identities are required.")

    def _role(self, role):
        _require(isinstance(role, str) and role in ROLE_PACKAGES,
                 "Unknown annotator role.", AnnotationError)
        return role

    def authenticate(self, role, password):
        if not _valid_text(password) or not 1 <= len(password) <= 1024:
            return False
        entry = self.config["roles"].get(role) if isinstance(role, str) else None
        salt = bytes.fromhex(entry["salt"]) if entry else bytes(32)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
        expected = bytes.fromhex(entry["password_hash"]) if entry else bytes(32)
        return hmac.compare_digest(actual, expected) and entry is not None

    @contextmanager
    def _locked(self, role):
        role = self._role(role)
        with self.locks[role], _file_lock(self.workspace / f"annotator_{role}"):
            yield self.workspace / f"annotator_{role}"

    def _validate_fields(self, fields, *, complete):
        _require(isinstance(fields, dict) and set(fields) == set(FIELDS),
                 "Supply exactly category, cue, target visibility, and rationale.", AnnotationError)
        rubric = frozen.rubric_document()
        for field, options in (("category", rubric["categories"]), ("cue", rubric["cue"]),
                               ("target_visibility", rubric["target_visibility"])):
            value = fields[field]
            _require(value is None and not complete or isinstance(value, str) and value in options,
                     f"Choose a valid {field.replace('_', ' ')}.", AnnotationError)
        rationale = fields["rationale"]
        _require(rationale is None and not complete or _valid_text(rationale)
                 and len(rationale) <= MAX_RATIONALE and (not complete or bool(rationale.strip())),
                 f"Write a rationale (maximum {MAX_RATIONALE} characters).", AnnotationError)

    def _answered(self, row):
        return all(row[field] is not None for field in FIELDS) and bool(row["rationale"].strip())

    def _draft(self, role, directory):
        package = self.packages[role]
        path = _path(directory / "draft-state.json")
        if not path.exists():
            return {"schema": "mise.annotation-ui.private-draft.v1", "status": "DRAFT_NOT_SUBMITTED",
                    "role": role, "revision": 0, "public_package_sha256": package["template"]["public_package_sha256"],
                    "records": deepcopy(package["template"]["records"])}
        draft = _parse(_read(path, private=True))
        _require(isinstance(draft, dict)
                 and set(draft) == {"schema", "status", "role", "revision", "public_package_sha256", "records"}
                 and draft["schema"] == "mise.annotation-ui.private-draft.v1"
                 and draft["status"] == "DRAFT_NOT_SUBMITTED" and draft["role"] == role
                 and type(draft["revision"]) is int and draft["revision"] >= 0
                 and draft["public_package_sha256"] == package["template"]["public_package_sha256"]
                 and isinstance(draft["records"], list), "Saved draft metadata failed validation.")
        _require(all(isinstance(row, dict) and set(row) == {"opaque_id", *FIELDS} for row in draft["records"])
                 and [row["opaque_id"] for row in draft["records"]] == package["order"],
                 "Saved draft assignment or ordering changed.")
        for row in draft["records"]:
            self._validate_fields({field: row[field] for field in FIELDS}, complete=False)
        return draft

    def _completion(self, role, directory, draft):
        final_path = _path(directory / "completed-response.json")
        receipt_path = _path(directory / "completion-receipt.json")
        if not final_path.exists():
            _require(not receipt_path.exists(), "Completion receipt exists without its response; stop for review.")
            return None
        raw = _read(final_path, private=True)
        document = _parse(raw)
        try:
            frozen.validate_template_or_response(document, self.packages[role]["manifest"],
                expected_rater_id=self.config["roles"][role]["rater_id"])
        except (PermissionError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise IntegrityError("The existing completed response failed frozen validation.") from exc
        _require(document["annotation_status"] == frozen.COMPLETED
                 and document["records"] == draft["records"],
                 "The existing completed response differs from its locked draft.")
        descriptor = {"schema": "mise.annotation-ui.completion-receipt.v1", "status": "COMPLETE",
                      "role": role, "rater_id": self.config["roles"][role]["rater_id"],
                      "filename": "completed-response.json", "sha256": _sha(raw), "bytes": len(raw),
                      "record_count": COUNT, "revision": draft["revision"] + 1,
                      "public_package_sha256": document["public_package_sha256"],
                      "package_integrity_sha256": _sha(_json_bytes(self.binding)),
                      "validator_status": "PASS", "independent_blinded": True,
                      "identity_note": "Configured genuine human identity and explicit attestation; not independent proof of attendance."}
        if receipt_path.exists():
            receipt = _parse(_read(receipt_path, private=True))
            _require(isinstance(receipt, dict) and set(receipt) == {*descriptor, "saved_at_utc"}
                     and isinstance(receipt["saved_at_utc"], str)
                     and {key: receipt[key] for key in descriptor} == descriptor,
                     "Completion receipt does not match its immutable response.")
        else:
            # Crash after durable final publication: validate the exact response
            # against its locked draft, then finish only the missing sidecar.
            receipt = {**descriptor, "saved_at_utc": datetime.now(timezone.utc).isoformat()}
            _atomic_write(receipt_path, _json_bytes(receipt), exclusive=True)
        _sync_directory(directory)
        return raw, receipt

    def _view(self, role, draft, completed=None):
        records = [{**source, **answer} for source, answer in
                   zip(self.packages[role]["manifest"]["records"], draft["records"], strict=True)]
        answered = sum(self._answered(row) for row in draft["records"])
        return {"role": role, "rater_id": self.config["roles"][role]["rater_id"],
                "revision": completed[1]["revision"] if completed else draft["revision"],
                "total": COUNT, "answered_count": answered, "remaining": COUNT - answered,
                "percent": round(100 * answered / COUNT, 1),
                "current_index": next((i for i, row in enumerate(draft["records"]) if not self._answered(row)), COUNT - 1),
                "records": records, "rubric": deepcopy(self.packages[role]["rubric"]),
                "completed": completed is not None, "receipt": deepcopy(completed[1]) if completed else None}

    def state(self, role):
        with self._locked(role) as directory:
            draft = self._draft(role, directory)
            return self._view(role, draft, self._completion(role, directory, draft))

    def image(self, role, opaque_id):
        role = self._role(role)
        _require(isinstance(opaque_id, str) and opaque_id in self.packages[role]["images"],
                 "Unknown image for this assignment.", AnnotationError)
        raw = _read(self.packages[role]["directory"] / "images" / f"{opaque_id}.png", limit=MAX_PNG_BYTES)
        descriptor = self.packages[role]["images"][opaque_id]
        _require(_sha(raw) == descriptor["sha256"] and len(raw) == descriptor["bytes"],
                 "Native image bytes changed; annotation is blocked.")
        return raw

    def save(self, role, opaque_id, fields, revision, complete=False):
        self._validate_fields(fields, complete=complete)
        _require(type(complete) is bool, "Invalid save mode.", AnnotationError)
        with self._locked(role) as directory:
            draft = self._draft(role, directory)
            _require(self._completion(role, directory, draft) is None,
                     "This submission is complete and locked.", ConflictError)
            _require(type(revision) is int and revision == draft["revision"],
                     "This draft changed in another tab. Reload before saving.", ConflictError)
            _require(isinstance(opaque_id, str) and opaque_id in self.packages[role]["images"],
                     "Unknown image for this assignment.", AnnotationError)
            index = self.packages[role]["order"].index(opaque_id)
            draft["records"][index] = {"opaque_id": opaque_id, **deepcopy(fields)}
            draft["revision"] += 1
            _atomic_write(directory / "draft-state.json", _json_bytes(draft))
            return self._view(role, draft)

    def finish(self, role, revision, rater_id, independent_blinded):
        with self._locked(role) as directory:
            draft = self._draft(role, directory)
            _require(self._completion(role, directory, draft) is None,
                     "This submission is already complete and cannot be overwritten.", ConflictError)
            _require(type(revision) is int and revision == draft["revision"],
                     "This draft changed in another tab. Reload before finishing.", ConflictError)
            _require(rater_id == self.config["roles"][role]["rater_id"],
                     "Confirm the exact configured genuine human rater ID.", AnnotationError)
            _require(independent_blinded is True,
                     "Independent, blinded human annotation must be explicitly confirmed.", AnnotationError)
            for row in draft["records"]:
                self._validate_fields({field: row[field] for field in FIELDS}, complete=True)
            _, current_binding = _load_packages(self.public_root)
            _require(current_binding == self.binding, "Original public package bytes changed; Finish is blocked.")
            _require(_parse(_read(self.workspace / "package-integrity.json", private=True)) == self.binding,
                     "Persisted public package integrity binding changed.")
            document = deepcopy(self.packages[role]["template"])
            document.update(annotation_status=frozen.COMPLETED, rater_id=rater_id,
                            independent_blinded=True, records=deepcopy(draft["records"]))
            frozen.validate_template_or_response(document, self.packages[role]["manifest"],
                                                  expected_rater_id=rater_id)
            _atomic_write(directory / "completed-response.json", _json_bytes(document), exclusive=True)
            completed = self._completion(role, directory, draft)
            return self._view(role, draft, completed)

    def completed(self, role):
        with self._locked(role) as directory:
            draft = self._draft(role, directory)
            result = self._completion(role, directory, draft)
            _require(result is not None, "This annotator has not finished yet.", ConflictError)
            return result
