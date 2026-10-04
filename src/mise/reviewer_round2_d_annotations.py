"""Blind human-annotation preparation/validation; no outcome-aware labeling.

No human staffing is asserted by this module. Two named independent humans and
independent blinded adjudication are required by the future scientific path.
Synthetic fixtures may validate contracts but cannot resolve real staffing.
"""
from __future__ import annotations
import hashlib
import hmac

from .reviewer_round2_d_analysis import CATEGORIES, require

BOUNDARY_DEFINITIONS = {
    3: "Before spoon retrieval: assess current RGB cues for drawer access/source eligibility. A visible cue is not certification of all physical or historical predicates.",
    5: "Before spoon placement: assess current RGB cues for spoon retention. Current-image-visible loss requires a concrete spoon-outside-receiver-grasp cue (for example, a dropped spoon), recorded in the rationale. Visibility alone cannot certify prior contact-transfer history or invisible forces.",
}
PUBLIC_KEYS = {"opaque_id", "native_RGB", "boundary_definition"}
ANNOTATION_KEYS = {"opaque_id", "category", "cue", "target_visibility", "rationale"}


def blind_package(records, *, secret):
    """Produce whitelisted public rows and separate private mapping; no file I/O."""
    require(isinstance(secret, bytes) and len(secret) >= 32, "At least 32 private random bytes required")
    public, private, seen = [], [], set()
    for row in records:
        if row.get("generation_status") != "GENERATED":
            continue
        require(row.get("boundary") in BOUNDARY_DEFINITIONS, "Unknown boundary")
        rid = row.get("record_id")
        require(isinstance(rid, str) and rid and rid not in seen, "Missing/duplicate record ID")
        seen.add(rid)
        opaque = hmac.new(secret, rid.encode(), hashlib.sha256).hexdigest()
        native = row.get("native_image")
        require(isinstance(native, str) and native, "Native image required")
        image_hash = row.get("native_image_sha256")
        require(isinstance(image_hash, str) and len(image_hash) == 64, "Native image hash required")
        public.append({"opaque_id": opaque, "native_RGB": f"images/{opaque}.png",
                       "boundary_definition": BOUNDARY_DEFINITIONS[row["boundary"]]})
        private.append({"opaque_id": opaque, "record_id": rid, "boundary": row["boundary"],
                        "native_image": native, "native_image_sha256": image_hash})
    # Input traversal order could reveal source/sham ordering. Keyed opaque sort
    # removes that order without exposing the private randomization secret.
    public.sort(key=lambda row: row["opaque_id"])
    private.sort(key=lambda row: row["opaque_id"])
    return {"schema": "mise.D.blind.annotation.package.v1", "records": public}, {
        "schema": "mise.D.blind.annotation.private-map.v1", "records": private,
        "for_annotators": False}


def assert_safe_png(raw):
    """Reject ancillary metadata instead of leaking provenance to blind raters."""
    require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "Native blind export requires PNG")
    pos, ended = 8, False
    while pos < len(raw):
        require(pos + 12 <= len(raw), "Truncated PNG")
        size = int.from_bytes(raw[pos:pos+4], "big")
        kind = raw[pos+4:pos+8]
        require(pos + 12 + size <= len(raw), "Truncated PNG chunk")
        require(kind not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"), "Blind PNG contains potentially identifying metadata")
        pos += 12 + size
        if kind == b"IEND":
            ended = True
            break
    require(ended and pos == len(raw), "PNG trailing data may disclose provenance")


def validate_public_package(package):
    require(package.get("schema") == "mise.D.blind.annotation.package.v1", "Unknown blind package schema")
    seen = set()
    for row in package.get("records", []):
        require(set(row) == PUBLIC_KEYS, "Blind export contains forbidden or missing fields")
        opaque = row.get("opaque_id")
        require(isinstance(opaque, str) and len(opaque) == 64 and all(c in "0123456789abcdef" for c in opaque), "Opaque ID must be nonsemantic lowercase digest")
        require(opaque not in seen, "Duplicate opaque annotation ID")
        seen.add(opaque)
        require(row["native_RGB"] == f"images/{opaque}.png", "Image filename/path leaks source or assignment")
        require(row["boundary_definition"] in BOUNDARY_DEFINITIONS.values(), "Unapproved boundary wording")
    return seen


def _rater_index(document, expected_ids):
    require(document.get("rater_kind") == "HUMAN" and document.get("independent_blinded") is True,
            "Independent blinded human attestation required; AI-only substitution forbidden")
    require(isinstance(document.get("rater_id"), str) and document["rater_id"].strip(), "Named human identity required")
    indexed = {}
    for row in document.get("records", []):
        require(set(row) == ANNOTATION_KEYS, "Annotation record schema changed or forbidden fields supplied")
        opaque = row["opaque_id"]
        require(opaque in expected_ids and opaque not in indexed, "Unassigned/duplicate annotation")
        require(row["category"] in CATEGORIES, "Unknown category")
        require(row["cue"] in ("present", "absent", "uncertain"), "Cue response missing")
        require(row["target_visibility"] in ("visible", "partial", "occluded", "uncertain"), "Visibility missing")
        require(isinstance(row["rationale"], str) and bool(row["rationale"].strip()), "Rationale missing")
        indexed[opaque] = row
    return indexed


def validate_human_annotations(package, first, second, adjudication=None, *, staffing=None):
    ids = validate_public_package(package)
    staffing = staffing or {}
    if staffing.get("confirmed") is not True:
        return {"schema": "mise.D.annotations.validated.v1", "status": "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED",
                "annotation_complete": False, "records": [], "staffing_confirmed": False}
    a, b = _rater_index(first, ids), _rater_index(second, ids)
    names = (first["rater_id"], second["rater_id"])
    require(names[0] != names[1], "Two distinct independent human annotators required")
    require(set(staffing.get("annotator_ids", [])) == set(names), "Staffing declaration does not match raters")
    adjudicated = {}
    if adjudication is not None:
        require(adjudication.get("rater_id") not in names, "Adjudicator must be distinct")
        require(adjudication.get("rater_id") == staffing.get("adjudicator_id"), "Adjudicator not declared")
        adjudicated = _rater_index(adjudication, ids)
    rows, incomplete = [], []
    for opaque in sorted(ids):
        left, right = a.get(opaque), b.get(opaque)
        agreed = left is not None and right is not None and all(left[k] == right[k] for k in ("category", "cue", "target_visibility"))
        selected = left if agreed else adjudicated.get(opaque) if left is not None and right is not None else None
        complete = selected is not None and selected["category"] != "OBSERVABILITY_UNDETERMINED"
        if not complete:
            incomplete.append(opaque)
        rows.append({"opaque_id": opaque, "annotation_complete": complete,
                     "category": selected["category"] if selected else CATEGORIES[-1],
                     "cue": selected["cue"] if selected else "uncertain",
                     "target_visibility": selected["target_visibility"] if selected else "uncertain",
                     "rationale": selected["rationale"] if selected else "Missing/disagreed without valid blinded adjudication",
                     "annotator_ids": list(names), "adjudicator_id": None if agreed or selected is None else adjudication["rater_id"],
                     "original_annotations": [left, right], "adjudication": None if agreed else selected})
    return {"schema": "mise.D.annotations.validated.v1", "status": "COMPLETE" if not incomplete else "ANNOTATION_INCOMPLETE",
            "annotation_complete": not incomplete, "staffing_confirmed": True, "records": rows,
            "incomplete_ids": incomplete, "identity_verification": "human attestations; not independent identity authentication"}


def physical_category(record, blind_annotation):
    """Prospective component mapping: no assignment, predictions or future used."""
    if not blind_annotation or blind_annotation.get("annotation_complete") is not True:
        return CATEGORIES[-1]
    failed = set(record.get("failed_predicates", []))
    # Missing current RGB cues cannot establish missing history. Mixed failures
    # containing history are reported conservatively rather than moved into B3.
    history = {"historical_handoff"}
    if "drawer_dwell" in failed and "drawer_current_open" not in failed:
        history.add("drawer_dwell")
    if failed & history:
        return "TEMPORAL_HISTORY_DEPENDENT"
    if (record.get("boundary") == 5 and failed == {"current_B_only_unsupported"}
            and blind_annotation["category"] == "CURRENT_IMAGE_OBSERVABLE"
            and blind_annotation["cue"] == "present"
            and blind_annotation.get("target_visibility") in ("visible", "partial")
            and isinstance(blind_annotation.get("rationale"), str)
            and blind_annotation["rationale"].strip()):
        # Both blind humans (or the independent blinded adjudicator) must name
        # the concrete loss cue in their rationale under B5's supplied rubric.
        # This does not recover hidden contact history or certify grasp forces.
        return "CURRENT_IMAGE_OBSERVABLE"
    hidden = {"current_B_only_unsupported", "spoon_drawer_support", "spoon_no_arm_contact",
              "geometry_certified", "no_violations"}
    if failed & hidden:
        return "PRIVILEGED_NOT_VISUALLY_OBSERVABLE"
    if (record.get("boundary") == 3 and "drawer_current_open" in failed
            and failed <= {"drawer_current_open", "drawer_dwell"}
            and blind_annotation["cue"] == "present"
            and blind_annotation["category"] == "CURRENT_IMAGE_OBSERVABLE"):
        return "CURRENT_IMAGE_OBSERVABLE"
    return blind_annotation["category"]
