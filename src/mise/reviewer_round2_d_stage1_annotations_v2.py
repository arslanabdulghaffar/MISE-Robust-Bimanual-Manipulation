"""Additive null-response Stage-1 annotation interface; no scientific execution.

NULL means that no human response exists. OBSERVABILITY_UNDETERMINED and
``uncertain`` remain substantive, completed human choices under the unchanged
rubric. Validation of one completed response is not annotation adjudication or
an assertion that an observation belongs to the primary analysis population.

The historical publisher's code object is reused with an isolated globals copy
whose only changed binding is ``template_document``. No historical module is
patched, and no publication, permission, ordering, image, or provenance logic
is rewritten. Its v1 provenance schema still hash-binds the actual v2 templates.
Only the live entrypoint requests the new final-test operation-specific permit.
Synthetic export requires an explicit external temporary root and fixture IDs.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import tempfile
import types

from . import reviewer_round2_d_stage1_annotations as frozen

ROOT = frozen.ROOT
COLLECTION = frozen.COLLECTION
OBSERVATION_MANIFEST = frozen.OBSERVATION_MANIFEST
OBSERVATION_AUDIT = frozen.OBSERVATION_AUDIT
OBSERVATION_SEAL = frozen.OBSERVATION_SEAL
PUBLIC_OUTPUT = frozen.PUBLIC_OUTPUT
PRIVATE_OUTPUT = frozen.PRIVATE_OUTPUT
STAFFING = frozen.STAFFING
TEMPLATE_SCHEMA = "mise.D.stage1.blind-annotation-response.v2"
UNANSWERED = "UNANSWERED_TEMPLATE"
COMPLETED = "COMPLETED"
RESPONSE_FIELDS = ("category", "cue", "target_visibility", "rationale")
INSTRUCTIONS = (
    "Prepared unanswered template, not a human annotation. Null means no human "
    "response; OBSERVABILITY_UNDETERMINED and uncertain are completed human "
    "judgments, never unanswered defaults. Set COMPLETED, add the confirmed real "
    "human identity and attest independence only after every item is answered. "
    "Apply the accompanying unchanged rubric."
)
DOCUMENT_FIELDS = frozenset({
    "schema", "annotation_status", "public_package_sha256", "rater_id",
    "rater_kind", "independent_blinded", "instructions", "records",
})

require = frozen.require
digest = frozen.digest
json_bytes = frozen.json_bytes
rubric_document = frozen.rubric_document


def observation_only(document):
    """Retain frozen isolation and reject literal outcome aliases as well."""
    frozen.observation_only(document)
    forbidden = {"outcome", "success", "task_success", "termination_outcome",
                 "recovery_result", "evaluation", "independent_success", "controller_done"}

    def visit(value):
        if isinstance(value, dict):
            require(not forbidden.intersection(value), "Observation contains raw outcome data")
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(document)


def template_document(package, package_sha256):
    """Prepare unassigned null responses, without inventing human judgments."""
    frozen.validate_public_package(package)
    require(set(package) == {"schema", "records"}, "Public package top-level fields changed")
    require(package_sha256 == digest(json_bytes(package)), "Template package hash mismatch")
    return {
        "schema": TEMPLATE_SCHEMA, "annotation_status": UNANSWERED,
        "public_package_sha256": package_sha256, "rater_id": None,
        "rater_kind": "HUMAN", "independent_blinded": False,
        "instructions": INSTRUCTIONS,
        "records": [{"opaque_id": row["opaque_id"], **dict.fromkeys(RESPONSE_FIELDS)}
                    for row in package["records"]],
    }


def validate_template_or_response(document, package, *, package_sha256=None,
                                  expected_rater_id=None):
    """Validate unanswered state or a future independently confirmed human form.

``expected_rater_id`` is a future caller's independently confirmed staffing
identity, not identity authentication performed by this function. A completed
undetermined answer remains COMPLETED; this function does not derive eligibility.
No response files are produced or modified by validation.
    """
    ids = frozen.validate_public_package(package)
    require(set(package) == {"schema", "records"}, "Unexpected public package fields")
    expected_hash = digest(json_bytes(package))
    require(package_sha256 is None or package_sha256 == expected_hash,
            "Expected package descriptor mismatch")
    require(isinstance(document, dict) and set(document) == DOCUMENT_FIELDS,
            "Versioned response schema contains missing or forbidden fields")
    require(document.get("schema") == TEMPLATE_SCHEMA
            and document.get("public_package_sha256") == expected_hash,
            "Response schema or public package binding mismatch")
    require(document.get("instructions") == INSTRUCTIONS, "Template instructions changed")
    status = document.get("annotation_status")
    require(status in {UNANSWERED, COMPLETED}, "Unknown response state")
    require(document.get("rater_kind") == "HUMAN", "Only human responses are supported")
    if status == UNANSWERED:
        require(document.get("rater_id") is None and document.get("independent_blinded") is False,
                "Unanswered template cannot assert human identity or independence")
    else:
        require(isinstance(expected_rater_id, str) and bool(expected_rater_id.strip()),
                "Completed form requires an independently confirmed human identity")
        require(isinstance(document.get("rater_id"), str)
                and document["rater_id"] == expected_rater_id
                and bool(document["rater_id"].strip())
                and document.get("independent_blinded") is True,
                "Completed response needs the confirmed human and blinded-independence attestation")
    rows = document.get("records")
    require(isinstance(rows, list), "Response records must be a list")
    seen = set()
    rubric = rubric_document()
    for row in rows:
        require(isinstance(row, dict) and set(row) == frozen.ANNOTATION_KEYS,
                "Response record contains missing or privileged fields")
        opaque = row.get("opaque_id")
        require(isinstance(opaque, str) and opaque in ids and opaque not in seen,
                "Unassigned or duplicate response ID")
        seen.add(opaque)
        if status == UNANSWERED:
            require(all(row[field] is None for field in RESPONSE_FIELDS),
                    "Unanswered fields must all be null, not uncertainty placeholders")
        else:
            require(row["category"] in rubric["categories"], "Completed category missing or invalid")
            require(row["cue"] in rubric["cue"], "Completed cue missing or invalid")
            require(row["target_visibility"] in rubric["target_visibility"],
                    "Completed visibility missing or invalid")
            require(isinstance(row["rationale"], str) and bool(row["rationale"].strip()),
                    "Completed human rationale must be nonempty under the frozen rubric")
    require(seen == ids, "Response must account for every assigned opaque ID")
    return {"schema": "mise.D.stage1.blind-response-validation.v2", "status": "PASS",
            "annotation_status": status, "record_count": len(rows),
            "human_response_provided": status == COMPLETED,
            "scientific_eligibility_derived": False,
            "identity_verification": "caller-confirmed human identity and attestation; not independent authentication"}


def _private_publisher():
    """Reuse the entire frozen publisher unchanged; isolate the template binding."""
    namespace = dict(frozen._publish.__globals__)
    namespace["template_document"] = template_document
    return types.FunctionType(frozen._publish.__code__, namespace,
                              frozen._publish.__name__, frozen._publish.__defaults__,
                              frozen._publish.__closure__)


def _synthetic_root(root, expected_seeds):
    require(root is not None, "Synthetic fixtures require an explicit temporary root")
    root = Path(root).resolve()
    temporary = Path(tempfile.gettempdir()).resolve()
    require(root.is_dir() and root != temporary and root.is_relative_to(temporary)
            and not root.is_relative_to(ROOT) and not ROOT.is_relative_to(root),
            "Synthetic export must stay in an external temporary fixture directory")
    seeds = tuple(expected_seeds)
    require(bool(seeds) and len(set(seeds)) == len(seeds)
            and all(type(seed) is int and seed >= 2000000 for seed in seeds),
            "Synthetic source identities must be explicit and outside scientific seed ranges")
    return root, seeds


def _read_observation_inputs(seal_path, permit, *, root=ROOT, purpose="SCIENTIFIC", expected_seeds=None):
    """Read exactly three observation documents; never access outcome seal bytes.

    This retains the frozen observation-reader contract with explicit root,
purpose and seed parameters for isolated synthetic fixtures, and additionally
rejects literal raw-outcome aliases. Scientific values are fixed below.
    """
    root = Path(root).resolve()
    if purpose == "SYNTHETIC":
        root, expected_seeds = _synthetic_root(root, expected_seeds or ())
    else:
        require(purpose == "SCIENTIFIC" and root == ROOT, "Invalid live observation root/purpose")
        require(expected_seeds is None or tuple(expected_seeds) == tuple(range(14131, 14181)),
                "Scientific assigned source population changed")
        expected_seeds = range(14131, 14181)
    state = permit.get("state") or {}
    expected = (state.get("final_seal") or {}).get("stage1_validation")
    require(isinstance(expected, dict), "Durable final-test observation-seal barrier missing")
    require(expected.get("path") == OBSERVATION_SEAL, "Unexpected ledger observation seal path")
    inputs = []

    def read(descriptor, canonical):
        require(isinstance(descriptor, dict) and descriptor.get("path") == canonical,
                "Unexpected observation descriptor; outcome seals are not accepted")
        path = frozen._canonical(descriptor["path"], canonical, root)
        raw = path.read_bytes()
        require(digest(raw) == descriptor.get("sha256")
                and ("bytes" not in descriptor or descriptor["bytes"] == len(raw)),
                "Observation descriptor hash/size mismatch")
        document = json.loads(raw)
        observation_only(document)
        inputs.append({"path": canonical, "sha256": digest(raw), "bytes": len(raw)})
        return document

    require(seal_path == root / OBSERVATION_SEAL, "Observation seal escaped canonical location")
    seal = read(expected, OBSERVATION_SEAL)
    require(seal.get("schema") == "mise.D.stage1.population-validation.v1"
            and seal.get("purpose") == purpose and seal.get("status") == "PASS"
            and seal.get("stage") == "final_test", "Final observation seal did not pass")
    identity = permit["authority_sha256"]
    require(seal.get("authority_sha256") == identity and seal.get("protocol_sha256") == identity
            and seal.get("review_protocol_sha256") == permit["review_protocol_sha256"],
            "Observation seal authority mismatch")
    for flag in ("continuation_outcomes_read", "models_or_simulators_loaded", "scientific_effect_analysis"):
        require(seal.get(flag) is False, "Observation seal consumed forbidden input/operation")
    audit = read(seal.get("observation_audit"), OBSERVATION_AUDIT)
    require(audit.get("schema") == "mise.D.data-seal.audit.v1" and audit.get("purpose") == purpose
            and audit.get("stage") == "final_test" and audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY"
            and audit.get("protocol_sha256") == identity and audit.get("all_assigned_slots_accounted") is True
            and audit.get("sealed_outcomes_read") is False and audit.get("model_imports_or_inference") is False,
            "Observation integrity audit is incomplete or not isolated")
    manifest_descriptor = seal.get("manifest")
    require(audit.get("manifest") == manifest_descriptor, "Observation audits bind different manifests")
    manifest = read(manifest_descriptor, OBSERVATION_MANIFEST)
    records = frozen.validate_observation_manifest(manifest, purpose=purpose, authority_sha256=identity,
                                                   expected_seeds=expected_seeds)
    return records, {"authority_sha256": identity, "review_protocol_sha256": permit["review_protocol_sha256"],
                     "observation_inputs": inputs, "continuation_outcome_seal_read_or_hashed": False,
                     "excluded_outcomes": "No outcome input accepted; only observation seal, observation audit, observation manifest and native PNG bytes read."}


def _prepare_and_publish(permit, *, root, purpose, expected_seeds, secret):
    public = frozen._canonical(PUBLIC_OUTPUT, PUBLIC_OUTPUT, root)
    private = frozen._canonical(PRIVATE_OUTPUT, PRIVATE_OUTPUT, root)
    require(not os.path.lexists(public) and not os.path.lexists(private), "Annotation output already exists")
    records, provenance = _read_observation_inputs(root / OBSERVATION_SEAL, permit,
        root=root, purpose=purpose, expected_seeds=expected_seeds)
    packages, mapping = frozen.build_blind_packages(records, secret=secret)
    image_bytes = {}
    for item in mapping["records"]:
        relative = frozen.reject_outcome_path(item["native_image"])
        require(not relative.is_absolute() and ".." not in relative.parts,
                "Native RGB must be a relative observation path")
        path = (root / relative).resolve()
        require(item.get("source_seed") in expected_seeds
                and path.is_relative_to(root / COLLECTION / "sources" / f"source_{item['source_seed']}")
                and path.suffix == ".png", "Native RGB escaped its assigned source namespace")
        image_bytes[item["opaque_id"]] = frozen.native_png(path.read_bytes(),
            expected_sha256=item["native_image_sha256"], expected_decoded_sha256=item["decoded_rgb_sha256"])
    for descriptor in provenance["observation_inputs"]:
        require(digest((root / descriptor["path"]).read_bytes()) == descriptor["sha256"],
                "Observation seal changed during export preparation")
    # Validate the exact new template contract before any publication starts.
    for package in packages.values():
        validate_template_or_response(template_document(package, digest(json_bytes(package))), package)
    result = _private_publisher()(packages, mapping, image_bytes, public_output=public,
        private_output=private, provenance=provenance, purpose=purpose)
    result["path"] = str(Path(result["path"]).relative_to(root))
    return result


def export_annotations(*, authority_path, observation_seal, public_output, private_output):
    """Future live export; the new runtime must authorize it before any data read."""
    public = frozen._canonical(public_output, PUBLIC_OUTPUT, ROOT)
    frozen._canonical(private_output, PRIVATE_OUTPUT, ROOT)
    frozen._canonical(observation_seal, OBSERVATION_SEAL, ROOT)
    from .reviewer_round2_d_stage1_final_test_runtime import authorize_operation
    permit = authorize_operation("BLIND_ANNOTATION_EXPORT", authority_path, output=public)
    require(permit.get("purpose") == "SCIENTIFIC", "Live export requires final-test authority")
    return _prepare_and_publish(permit, root=ROOT, purpose="SCIENTIFIC",
                               expected_seeds=range(14131, 14181), secret=secrets.token_bytes(32))


def export_synthetic_annotations(*, root, permit, expected_seeds, secret):
    """Only explicit temporary SYNTHETIC fixtures; never a scientific override."""
    root, seeds = _synthetic_root(root, expected_seeds)
    require(permit.get("purpose") == "SYNTHETIC", "Synthetic fixture permit is required")
    return _prepare_and_publish(permit, root=root, purpose="SYNTHETIC",
                               expected_seeds=seeds, secret=secret)
