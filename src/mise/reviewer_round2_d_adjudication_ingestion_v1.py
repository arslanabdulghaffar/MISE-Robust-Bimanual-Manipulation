"""Read an already completed third-human adjudication without recovery or writes.

The returned bundle is PRIVATE: it contains original human decisions and the
declared identity. Credential material is validated internally and never
returned. Successful intake confirms stored evidence, not physical attendance,
actual blinding, a scientific annotation freeze, or permission for inference.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta
import hashlib
from pathlib import Path
import re

from . import adjudication_ui_store as adjudication
from . import annotation_ui_store as base
from . import reviewer_round2_d_annotation_ingestion_v1 as original_ingestion


PRIVATE_NAMES = ("runtime-binding.json", "config.json", "draft-state.json",
                 "completed-submission.json", "completion-receipt.json")


class AdjudicationIngestionError(ValueError):
    """Existing evidence failed validation; no input is repaired or rewritten."""


def _require(condition, message):
    if not condition:
        raise AdjudicationIngestionError(message)


def _descriptor(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def _utc(value):
    _require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)", value),
        "Existing timestamps must explicitly identify valid UTC instants.")
    try:
        result = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as error:
        raise AdjudicationIngestionError("An existing UTC timestamp is invalid.") from error
    _require(result.tzinfo is not None and result.utcoffset() == timedelta(0),
             "Existing timestamps must be UTC.")
    return result


def _read_snapshot(path, *, limit=base.MAX_JSON_BYTES):
    """Capture bytes and filesystem identity without publication-link repair."""
    path = base._path(path)
    before = original_ingestion._stat_identity(path.lstat())
    raw = original_ingestion.safe_read(path, limit=limit)
    after = original_ingestion._stat_identity(path.lstat())
    _require(before == after, "An input changed while its snapshot was captured.")
    return raw, after


def _validate_account(document, binding_sha256, runtime):
    expected = {"schema", "rater_id", "identity_status", "password_algorithm", "iterations", "salt",
                "password_hash", "runtime_binding_sha256", "independent_blinded", "attestations",
                "enrolled_at_utc"}
    _require(isinstance(document, dict) and set(document) == expected
             and document["schema"] == "mise.adjudication-ui.account.v1"
             and document["identity_status"] == adjudication.IDENTITY_STATUS
             and document["password_algorithm"] == "pbkdf2_hmac_sha256"
             and type(document["iterations"]) is int and document["iterations"] == base.PBKDF2_ROUNDS
             and adjudication._digest(document["salt"]) and adjudication._digest(document["password_hash"])
             and document["runtime_binding_sha256"] == binding_sha256
             and document["independent_blinded"] is True,
             "The existing account schema, credentials or runtime binding is invalid.")
    adjudication._attestations(document["attestations"])
    identity = adjudication.identity_sha256(document["rater_id"])
    _require(identity not in runtime["excluded_identity_sha256"],
             "The declared adjudicator is one of the excluded original raters.")
    return _utc(document["enrolled_at_utc"])


def _validate_rows(rows, order):
    _require(isinstance(rows, list)
             and all(isinstance(row, dict) and set(row) == {"opaque_id", *adjudication.FIELDS}
                     for row in rows)
             and [row["opaque_id"] for row in rows] == order,
             "Completed evidence must cover exactly the assigned disputed IDs in their original order.")
    for row in rows:
        adjudication._fields({field: row[field] for field in adjudication.FIELDS}, complete=True)


def read_completed_adjudication(runtime_path):
    """Validate a fixed existing snapshot; never start or recover the UI store.

    Required files are the runtime configuration, persisted binding, enrolled
    account, saved draft, completed envelope and existing completion receipt.
    The reviewed package/report are checked twice and every captured file is
    checked again for identical bytes and filesystem identity before return.
    ``original_files`` retains the five noncredential control/response inputs;
    ``runtime-config.json`` is its stable logical name, regardless of the input
    runtime filename. Source descriptors retain their actual absolute paths.
    Missing inputs fail closed. No private response directory is enumerated.
    """
    paths, limits, snapshots, identities = {}, {}, {}, {}

    def capture(name, path, limit=base.MAX_JSON_BYTES):
        path = base._path(path)
        raw, identity = _read_snapshot(path, limit=limit)
        paths[name], limits[name] = path, limit
        snapshots[name], identities[name] = raw, identity
        return raw

    runtime = adjudication.validate_runtime_config(base._parse(capture("runtime-config.json", runtime_path)))
    workspace = original_ingestion._existing_private_directory(runtime["workspace"])
    package_root = original_ingestion._existing_private_directory(runtime["package_root"])
    original_ingestion._existing_private_directory(package_root / "images")
    for name in PRIVATE_NAMES:
        capture(name, workspace / name)
    capture("publication-report.json", runtime["publication_report"])

    # This method only reads descriptor-bound public package files. Deliberately
    # bypass __init__, _account, _draft, _completion, locks and recovery helpers.
    checker = object.__new__(adjudication.AdjudicationStore)
    checker.runtime, checker.package_root = runtime, package_root
    package, rubric, package_files = checker._load_package()
    for name, expected in package_files.items():
        raw = capture("package/" + name, package_root / name,
                      base.MAX_PNG_BYTES if name.endswith(".png") else base.MAX_JSON_BYTES)
        _require(_descriptor(raw) == expected, "A reviewed package file changed during intake.")
    _require(hashlib.sha256(snapshots["publication-report.json"]).hexdigest()
             == runtime["publication_report_sha256"], "The original report snapshot is not the pinned report.")

    binding = {key: deepcopy(value) for key, value in runtime.items() if key != "enrollment_armed"}
    _require(base._json_bytes(base._parse(snapshots["runtime-binding.json"])) == base._json_bytes(binding),
             "The persisted binding differs from the reviewed runtime.")
    binding_sha256 = hashlib.sha256(base._json_bytes(binding)).hexdigest()
    account = base._parse(snapshots["config.json"])
    enrolled_at = _validate_account(account, binding_sha256, runtime)
    order = [row["opaque_id"] for row in package["records"]]
    draft = base._parse(snapshots["draft-state.json"])
    _require(isinstance(draft, dict)
             and set(draft) == {"schema", "status", "revision", "package_sha256", "runtime_binding_sha256", "records"}
             and draft["schema"] == "mise.adjudication-ui.draft.v1"
             and draft["status"] == "DRAFT_NOT_SUBMITTED"
             and type(draft["revision"]) is int and draft["revision"] >= 0
             and draft["package_sha256"] == runtime["package_sha256"]
             and draft["runtime_binding_sha256"] == binding_sha256,
             "The existing saved-draft schema or binding is invalid.")
    _validate_rows(draft["records"], order)
    final_raw = snapshots["completed-submission.json"]
    envelope = base._parse(final_raw)
    _require(isinstance(envelope, dict)
             and set(envelope) == {"schema", "package_sha256", "annotation", "attestations"}
             and envelope["schema"] == adjudication.SUBMISSION_SCHEMA
             and envelope["package_sha256"] == runtime["package_sha256"],
             "The existing completed envelope has invalid schema or package binding.")
    adjudication._attestations(envelope["attestations"])
    annotation = envelope["annotation"]
    _require(isinstance(annotation, dict)
             and set(annotation) == {"schema", "annotation_status", "rater_id", "rater_kind", "independent_blinded", "records"}
             and annotation["schema"] == adjudication.ADJUDICATION_SCHEMA
             and annotation["annotation_status"] == "COMPLETED"
             and annotation["rater_kind"] == "HUMAN"
             and annotation["independent_blinded"] is True
             and annotation["rater_id"] == account["rater_id"],
             "The completed submission must retain its enrolled independent human identity.")
    _validate_rows(annotation["records"], order)
    _require(base._json_bytes(annotation["records"]) == base._json_bytes(draft["records"]),
             "The completed submission differs from the existing locked draft.")
    expected_receipt = {
        "schema": "mise.adjudication-ui.completion-receipt.v1", "status": "COMPLETE",
        "validator_status": "PASS", "rater_id": account["rater_id"],
        "identity_status": adjudication.IDENTITY_STATUS, "filename": "completed-submission.json",
        **_descriptor(final_raw), "record_count": len(order), "revision": draft["revision"] + 1,
        "package_sha256": runtime["package_sha256"], "runtime_binding_sha256": binding_sha256,
        "scientific_freeze_created": False, "inference_authorized": False,
    }
    receipt = base._parse(snapshots["completion-receipt.json"])
    _require(isinstance(receipt, dict) and set(receipt) == {*expected_receipt, "saved_at_utc"}
             and base._json_bytes({key: receipt[key] for key in expected_receipt})
             == base._json_bytes(expected_receipt),
             "The existing completion receipt does not exactly bind the original submission.")
    _require(_utc(receipt["saved_at_utc"]) >= enrolled_at,
             "Completion cannot precede enrollment.")

    package_after, rubric_after, files_after = checker._load_package()
    _require(base._json_bytes((package_after, rubric_after, files_after))
             == base._json_bytes((package, rubric, package_files)),
             "The reviewed package changed during intake.")
    for name, before in snapshots.items():
        after, identity = _read_snapshot(paths[name], limit=limits[name])
        _require(after == before and identity == identities[name],
                 "An input changed during verification; no snapshot is accepted.")

    retained_names = ("runtime-config.json", "runtime-binding.json", "draft-state.json",
                      "completed-submission.json", "completion-receipt.json")
    originals = {name: snapshots[name] for name in retained_names}
    return {
        "schema": "mise.D.completed-adjudication-workspace.v1",
        "envelope": deepcopy(envelope), "annotation": deepcopy(annotation), "receipt": deepcopy(receipt),
        "staffing_record": {
            "schema": "mise.D.adjudication-staffing-evidence.v1", "adjudicator_id": account["rater_id"],
            "identity_status": adjudication.IDENTITY_STATUS, "rater_kind": "HUMAN",
            "independent_blinded_attested": True, "attestations": deepcopy(account["attestations"]),
            "enrolled_at_utc": account["enrolled_at_utc"], "original_identity_exclusion_verified": True,
            "physical_human_attendance_verified": False,
            "caller_must_confirm_genuine_third_human_and_actual_blinding": True,
        },
        "original_files": originals,
        "original_descriptors": {name: _descriptor(raw) for name, raw in originals.items()},
        "configuration_descriptor": _descriptor(snapshots["config.json"]),
        "source_descriptors": {name: {"path": str(paths[name]), **_descriptor(raw)}
                               for name, raw in snapshots.items()},
        "validation_report": {
            "schema": "mise.D.completed-adjudication-validation.v1", "status": "PASS",
            "record_count": len(order), "existing_receipt_verified": True,
            "locked_draft_verified": True, "package_bindings_verified": True,
            "original_identity_exclusion_verified": True, "source_snapshot_unchanged_during_read": True,
            "credential_material_exported": False, "missing_sidecars_repaired": False,
            "input_files_modified": False, "annotation_freeze_created": False,
            "inference_authorized": False, "human_staffing_independently_verified": False,
        },
    }
