"""Additive annotation ingestion; no inference, answer editing, or freeze writes.

``validate_pair`` is pure and accepts independently confirmed identities supplied
by its caller. ``read_completed_workspace`` reads an existing completed UI store
without constructing AnnotationStore or invoking its recovery paths. Its return
value is PRIVATE: it contains original answers and identity records, but never
credential bytes, password hashes, or salts. Do not print the returned bundle.

Human attendance and actual blinding cannot be established by these checks.
An annotation-complete reconciliation is not physical eligibility, an immutable
scientific freeze, or permission to run predictions or scientific effects.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import os
from pathlib import Path
import stat

from . import annotation_ui_store as ui
from . import reviewer_round2_d_annotations as reconciliation
from . import reviewer_round2_d_stage1_annotations_v2 as forms


ROLES = ("A", "B")
COUNT = 200
AGREEMENT_FIELDS = ("category", "cue", "target_visibility")
ADJUDICATION_SCHEMA = "mise.D.blind-disagreement-adjudication.v1"


class IngestionError(ValueError):
    """Invalid inputs; no input is repaired or rewritten."""


def _require(condition, message):
    if not condition:
        raise IngestionError(message)


def _role_mapping(value, name):
    _require(isinstance(value, dict) and set(value) == set(ROLES),
             name + " must contain exactly A and B.")


def _identity(value):
    _require(ui._valid_text(value) and value == value.strip()
             and 1 <= len(value) <= 200 and not any(ord(char) < 32 for char in value),
             "A nonempty confirmed human identity is required.")
    return value.casefold()


def _descriptor(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def _levels():
    rubric = forms.rubric_document()
    return {"category": list(rubric["categories"]), "cue": list(rubric["cue"]),
            "target_visibility": list(rubric["target_visibility"])}


def _images(binding, ids):
    _require(isinstance(binding, dict) and set(binding) == ids,
             "Image bindings must cover every assigned opaque ID exactly once.")
    for descriptor in binding.values():
        _require(isinstance(descriptor, dict) and set(descriptor) == {"sha256", "bytes"},
                 "Image descriptors require exactly sha256 and bytes.")
        value = descriptor["sha256"]
        _require(isinstance(value, str) and len(value) == 64
                 and all(char in "0123456789abcdef" for char in value)
                 and type(descriptor["bytes"]) is int and descriptor["bytes"] > 0,
                 "Image hash or byte count is invalid.")


def _agreement(indexed, ids):
    levels = _levels()
    fields = {}
    for field in AGREEMENT_FIELDS:
        matrix = {left: {right: 0 for right in levels[field]} for left in levels[field]}
        for opaque in ids:
            matrix[indexed["A"][opaque][field]][indexed["B"][opaque][field]] += 1
        agrees = sum(matrix[label][label] for label in levels[field])
        fields[field] = {"levels": levels[field], "denominator": COUNT,
                         "agree_count": agrees, "disagree_count": COUNT - agrees,
                         "agreement_fraction": agrees / COUNT,
                         "confusion_counts": matrix}
    disagreements = sorted(opaque for opaque in ids if any(
        indexed["A"][opaque][field] != indexed["B"][opaque][field]
        for field in AGREEMENT_FIELDS))
    uncertainty = {}
    for role in ROLES:
        rows = list(indexed[role].values())
        uncertainty[role] = {
            "category_undetermined": sum(row["category"] == "OBSERVABILITY_UNDETERMINED" for row in rows),
            "cue_uncertain": sum(row["cue"] == "uncertain" for row in rows),
            "target_visibility_uncertain": sum(row["target_visibility"] == "uncertain" for row in rows),
            "any_uncertainty": sum(row["category"] == "OBSERVABILITY_UNDETERMINED"
                                   or row["cue"] == "uncertain"
                                   or row["target_visibility"] == "uncertain" for row in rows),
        }
    return {"schema": "mise.D.pre-adjudication-agreement.v1",
            "basis": "INDEPENDENT_PRE_ADJUDICATION_RESPONSES",
            "pairing": "opaque_id", "assigned_count": COUNT,
            "paired_complete_count": COUNT, "fields": fields,
            "all_fields_agree_count": COUNT - len(disagreements),
            "all_fields_agreement_fraction": (COUNT - len(disagreements)) / COUNT,
            "disagreement_count": len(disagreements), "disagreement_ids": disagreements,
            "uncertainty_counts": uncertainty,
            "rationale_text_compared": False,
            "chance_corrected_statistics_computed": False,
            "agreement_threshold_applied": False}


def _validate_adjudication(document, adjudicator_id, expected_rater_ids, disagreements):
    """Accept only a complete independent decision on the exact disputed IDs."""
    identity = _identity(adjudicator_id)
    _require(identity not in {_identity(value) for value in expected_rater_ids.values()},
             "The adjudicator must be a distinct confirmed third human.")
    _require(bool(disagreements), "No disputed IDs require adjudication.")
    fields = {"schema", "annotation_status", "rater_id", "rater_kind",
              "independent_blinded", "records"}
    _require(isinstance(document, dict) and set(document) == fields,
             "Adjudication must use the exact versioned disagreement form.")
    _require(document["schema"] == ADJUDICATION_SCHEMA
             and document["annotation_status"] == forms.COMPLETED
             and document["rater_id"] == adjudicator_id
             and document["rater_kind"] == "HUMAN"
             and document["independent_blinded"] is True,
             "Completed adjudication requires the confirmed blinded third human.")
    _require(isinstance(document["records"], list), "Adjudication records must be a list.")
    levels, seen = _levels(), set()
    for row in document["records"]:
        _require(isinstance(row, dict) and set(row) == reconciliation.ANNOTATION_KEYS,
                 "Adjudication row contains missing or forbidden fields.")
        opaque = row["opaque_id"]
        _require(isinstance(opaque, str) and opaque in disagreements and opaque not in seen,
                 "Adjudication contains an agreed, unassigned or duplicate ID.")
        seen.add(opaque)
        for field in AGREEMENT_FIELDS:
            _require(isinstance(row[field], str) and row[field] in levels[field],
                     "Adjudication contains an invalid categorical response.")
        _require(ui._valid_text(row["rationale"]) and bool(row["rationale"].strip()),
                 "Adjudication requires a nonempty human rationale.")
    _require(seen == disagreements,
             "Completed adjudication must account for exactly every disputed ID.")


def validate_pair(packages, responses, expected_rater_ids, image_bindings,
                  adjudication=None, adjudicator_id=None):
    """Validate original forms and calculate descriptive pre-adjudication agreement.

    Every role retains its own original package hash/order. Image bindings must
    describe bytes independently checked by the caller (the workspace reader
    below performs that check). ``expected_rater_ids`` represents the caller's
    independently confirmed staffing; it is not evidence of physical attendance.

    Optional adjudication uses ADJUDICATION_SCHEMA with exactly schema,
    annotation_status=COMPLETED, rater_id, rater_kind=HUMAN,
    independent_blinded=True and records. It must cover exactly the disputed IDs;
    a partial third-human form remains a draft outside this ingestion interface.
    """
    for value, name in ((packages, "Packages"), (responses, "Responses"),
                        (expected_rater_ids, "Expected identities"), (image_bindings, "Image bindings")):
        _role_mapping(value, name)
    _require(len({_identity(expected_rater_ids[role]) for role in ROLES}) == 2,
             "Two distinct independently confirmed human identities are required.")
    indexed, public_index, bindings = {}, {}, {}
    for role in ROLES:
        package = packages[role]
        _require(isinstance(package, dict) and isinstance(package.get("records"), list)
                 and len(package["records"]) == COUNT,
                 "Each frozen public package must assign exactly 200 images.")
        result = forms.validate_template_or_response(
            responses[role], package, expected_rater_id=expected_rater_ids[role])
        _require(result["annotation_status"] == forms.COMPLETED
                 and result["human_response_provided"] is True and result["record_count"] == COUNT,
                 "Both originals must be fully completed human responses.")
        indexed[role] = {row["opaque_id"]: row for row in responses[role]["records"]}
        public_index[role] = {row["opaque_id"]: row for row in package["records"]}
        _images(image_bindings[role], set(public_index[role]))
        bindings[role] = {"public_package_sha256": responses[role]["public_package_sha256"],
                          "canonical_response_sha256": forms.digest(forms.json_bytes(responses[role]))}
    _require(public_index["A"] == public_index["B"],
             "The two packages must bind identical per-ID public image and boundary rows.")
    _require(image_bindings["A"] == image_bindings["B"],
             "The two packages must bind identical native image bytes by opaque ID.")
    ids = set(public_index["A"])
    agreement = _agreement(indexed, ids)
    if adjudication is None:
        _require(adjudicator_id is None, "An adjudicator identity cannot stand in for a submitted decision.")
    else:
        _validate_adjudication(adjudication, adjudicator_id, expected_rater_ids,
                               set(agreement["disagreement_ids"]))
    staffing = {"confirmed": True, "annotator_ids": [expected_rater_ids[role] for role in ROLES],
                "adjudicator_id": adjudicator_id}
    # Copies prevent downstream consumers from modifying the original forms
    # through the legacy reconciler's original_annotations references.
    resolved = reconciliation.validate_human_annotations(
        deepcopy(packages["A"]), deepcopy(responses["A"]), deepcopy(responses["B"]),
        deepcopy(adjudication), staffing=staffing)
    return {"schema": "mise.D.annotation-ingestion.v1", "status": "PASS", "record_count": COUNT,
            "original_response_bindings": bindings, "agreement": agreement,
            "reconciliation": resolved,
            "scientific_annotation_complete": resolved["annotation_complete"],
            "physical_human_attendance_verified": False,
            "staffing_confirmation_basis": "caller-supplied independently confirmed identities and human attestations",
            "annotation_freeze_created": False, "scientific_effect_eligibility_derived": False,
            "inference_authorized": False}


def _existing_private_directory(path):
    path = ui._path(path)
    info = path.stat()
    _require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
             and info.st_uid == os.getuid(), "An existing owner-only private directory is required.")
    return path


def _stat_identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def safe_read(path, *, limit=ui.MAX_JSON_BYTES):
    """Read an existing private file without repairing links, creating, or listing."""
    path = ui._path(path)
    _existing_private_directory(path.parent)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and stat.S_IMODE(before.st_mode) == 0o600 and before.st_uid == os.getuid()
                 and before.st_size <= limit,
                 "Private input must be an ordinary single-link owner-only file within the size limit.")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        _require(len(raw) == before.st_size and len(raw) <= limit
                 and _stat_identity(before) == _stat_identity(after)
                 and _stat_identity(path.lstat()) == _stat_identity(after),
                 "Private input changed during the read.")
    return raw


def _validate_completion(role, original, packages, binding, rater_id):
    """Reproduce existing completion checks without invoking recovery or fsync."""
    package = packages[role]
    draft = ui._parse(original[f"annotator_{role}/draft-state.json"])
    raw = original[f"annotator_{role}/completed-response.json"]
    response = ui._parse(raw)
    receipt = ui._parse(original[f"annotator_{role}/completion-receipt.json"])
    expected_draft = {"schema", "status", "role", "revision", "public_package_sha256", "records"}
    _require(isinstance(draft, dict) and set(draft) == expected_draft
             and draft["schema"] == "mise.annotation-ui.private-draft.v1"
             and draft["status"] == "DRAFT_NOT_SUBMITTED" and draft["role"] == role
             and type(draft["revision"]) is int and draft["revision"] >= 0
             and draft["public_package_sha256"] == package["template"]["public_package_sha256"]
             and isinstance(draft["records"], list), "Existing draft metadata is invalid.")
    _require(all(isinstance(row, dict) and set(row) == {"opaque_id", *ui.FIELDS}
                 for row in draft["records"])
             and [row["opaque_id"] for row in draft["records"]] == package["order"],
             "Existing draft does not retain the original assignment and order.")
    checker = object.__new__(ui.AnnotationStore)
    for row in draft["records"]:
        checker._validate_fields({field: row[field] for field in ui.FIELDS}, complete=True)
    validation = forms.validate_template_or_response(response, package["manifest"], expected_rater_id=rater_id)
    _require(validation["annotation_status"] == forms.COMPLETED
             and validation["record_count"] == COUNT
             and response["records"] == draft["records"],
             "Completed response is missing or differs from its locked draft.")
    expected_receipt = {
        "schema": "mise.annotation-ui.completion-receipt.v1", "status": "COMPLETE",
        "role": role, "rater_id": rater_id, "filename": "completed-response.json",
        **_descriptor(raw), "record_count": COUNT, "revision": draft["revision"] + 1,
        "public_package_sha256": response["public_package_sha256"],
        "package_integrity_sha256": hashlib.sha256(ui._json_bytes(binding)).hexdigest(),
        "validator_status": "PASS", "independent_blinded": True,
        "identity_note": "Configured genuine human identity and explicit attestation; not independent proof of attendance.",
    }
    _require(isinstance(receipt, dict) and set(receipt) == {*expected_receipt, "saved_at_utc"}
             and isinstance(receipt["saved_at_utc"], str)
             and ui._json_bytes({key: receipt[key] for key in expected_receipt}) == ui._json_bytes(expected_receipt),
             "Existing receipt does not exactly bind the completed response, identity and original package.")
    return response, {"status": "PASS", "record_count": COUNT, "response_completed": True,
                      "locked_draft_verified": True, "existing_receipt_verified": True,
                      "configured_identity_matches": True, "independent_blinded_attested": True}


def read_completed_workspace(workspace=ui.DEFAULT_WORKSPACE, public_root=ui.PUBLIC_ROOT):
    """Read and verify an existing complete store, without recovery or any writes.

    Missing drafts, receipts or bindings fail closed. Exactly named private files
    are read; private directories are never enumerated. Config is validated in
    memory and omitted from original_files; only its descriptor and distilled
    identity record are returned. Configured identities/attestations still need
    the caller's independent human-staffing and actual-blinding confirmation.
    """
    workspace = _existing_private_directory(ui._workspace_path(workspace))
    public_root = ui._public_path(public_root)
    _require(not workspace.is_relative_to(public_root) and not public_root.is_relative_to(workspace),
             "Private responses and public packages must occupy separate directories.")
    for role in ROLES:
        _existing_private_directory(workspace / f"annotator_{role}")
    names = ["config.json", "package-integrity.json"] + [
        f"annotator_{role}/{name}" for role in ROLES
        for name in ("draft-state.json", "completed-response.json", "completion-receipt.json")]
    snapshot = {name: safe_read(workspace / name) for name in names}
    checker = object.__new__(ui.AnnotationStore)
    checker.config = ui._parse(snapshot["config.json"])
    checker._validate_config()
    _require(type(checker.config["iterations"]) is int, "Credential iteration metadata is invalid.")
    identities = {role: checker.config["roles"][role]["rater_id"] for role in ROLES}
    _require(len({_identity(value) for value in identities.values()}) == 2,
             "Configured identities must identify two distinct humans.")
    packages, binding = ui._load_packages(public_root)
    _require(ui._json_bytes(ui._parse(snapshot["package-integrity.json"])) == ui._json_bytes(binding),
             "Existing public-package integrity binding does not match the original inputs.")
    for role in ROLES:
        _require(binding["packages"][role]["documents"]["manifest.json"]["sha256"]
                 == packages[role]["template"]["public_package_sha256"],
                 "Original manifest bytes differ from the response's frozen package hash.")
    originals = {name: raw for name, raw in snapshot.items() if name != "config.json"}
    responses, reports = {}, {}
    for role in ROLES:
        responses[role], reports[role] = _validate_completion(role, originals, packages, binding, identities[role])
    public_packages = {role: packages[role]["manifest"] for role in ROLES}
    image_bindings = {role: packages[role]["images"] for role in ROLES}
    # Per-ID package equivalence is stronger than merely sharing image hashes.
    validate_pair(public_packages, responses, identities, image_bindings)
    _, binding_after = ui._load_packages(public_root)
    _require(ui._json_bytes(binding_after) == ui._json_bytes(binding),
             "Public package inputs changed during verification.")
    for name, before in snapshot.items():
        _require(safe_read(workspace / name) == before,
                 "Private input changed during verification; no snapshot is accepted.")
    return {"schema": "mise.D.completed-annotation-workspace.v1", "packages": public_packages,
            "responses": responses, "expected_rater_ids": identities, "image_bindings": image_bindings,
            "binding": binding, "original_files": originals,
            "original_descriptors": {name: _descriptor(raw) for name, raw in originals.items()},
            "configuration_descriptor": _descriptor(snapshot["config.json"]),
            "staffing_record": {"schema": "mise.D.annotation-staffing-evidence.v1",
                "annotator_ids_by_role": dict(identities), "rater_kind": "HUMAN",
                "independent_blinded_attestations": {role: True for role in ROLES},
                "identity_source": "existing private configuration and completed response attestations",
                "physical_human_attendance_verified": False,
                "caller_must_confirm_genuine_humans_and_actual_blinding": True},
            "validation_report": {"schema": "mise.D.completed-workspace-validation.v1", "status": "PASS",
                "roles": reports, "assigned_per_annotator": COUNT,
                "own_package_bindings_verified": True, "per_id_package_equivalence_verified": True,
                "public_binding_unchanged_during_read": True, "private_snapshot_unchanged_during_read": True,
                "missing_sidecars_repaired": False, "input_files_modified": False,
                "annotation_freeze_created": False, "inference_authorized": False,
                "human_staffing_independently_verified": False}}
