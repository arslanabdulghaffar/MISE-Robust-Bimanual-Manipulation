"""Stage-1 blinded observation export; no inference or scientific analysis.

Only the runtime entrypoint requests BLIND_ANNOTATION_EXPORT. Pure helpers are
usable with explicitly synthetic, temporary RGB fixtures. Public documents are
whitelists; their scientific identity/provenance mapping is always private.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import secrets
import stat

from .reviewer_round2_d_annotations import (
    ANNOTATION_KEYS, BOUNDARY_DEFINITIONS, CATEGORIES, PUBLIC_KEYS,
    assert_safe_png, blind_package, validate_public_package,
)

ROOT = Path(__file__).resolve().parents[2]
COLLECTION = "data/reviewer_round2_experiment_d_v1"
OBSERVATION_MANIFEST = COLLECTION + "/manifests/final_test/records.json"
OBSERVATION_AUDIT = COLLECTION + "/manifests/final_test/seal_audit.json"
OBSERVATION_SEAL = COLLECTION + "/manifests/final_test/stage1_audit.json"
PUBLIC_OUTPUT = COLLECTION + "/annotations/public"
PRIVATE_OUTPUT = COLLECTION + "/annotations/private"
STAFFING = "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"
FORBIDDEN_FIELDS = frozenset({
    "continuation", "schedule_only_continuation", "eventual_task_success", "future_outcome",
    "recovery_outcome", "outcomes", "outcome_seal", "continuation_outcomes", "independent_evaluator_result",
    "recovery_activated", "recovery_attempt_increment", "control_step_increment", "simulation_time_increment",
    "termination_reason", "decisions", "prediction", "predicted_phase", "predicted_validity", "model_predictions",
})
IDENTITY_FIELDS = ("source_seed", "source_trajectory", "snapshot_identity", "descendant_identity", "split")
TERMINAL = frozenset({"GENERATED", "BOUNDARY_UNREACHED", "TECHNICAL_MISSING"})


def require(condition, message):
    if not condition:
        raise PermissionError("STAGE1_BLIND_EXPORT_STOP: " + message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def reject_outcome_path(value):
    """Reject forbidden input identities before any file read or hash."""
    path = Path(value)
    require(not any(token in part.lower() for part in path.parts for token in
                    ("outcome", "continuation", "checkpoint", "prediction", "inference")),
            "Outcome/model inputs cannot enter blinded export")
    return path


def observation_only(document):
    """No outcome-bearing keys/references are accepted, even if never projected."""
    if isinstance(document, dict):
        require(not FORBIDDEN_FIELDS.intersection(document), "Observation contains outcome/model data")
        for key, value in document.items():
            if key in {"path", "native_image"} and isinstance(value, str):
                reject_outcome_path(value)
            observation_only(value)
    elif isinstance(document, list):
        for value in document:
            observation_only(value)


def validate_observation_manifest(document, *, purpose, authority_sha256, expected_seeds=None):
    require(purpose in {"SCIENTIFIC", "SYNTHETIC"}, "Invalid observation purpose")
    require(document.get("schema") == "mise.D.boundary.records.v1" and document.get("purpose") == purpose
            and document.get("partition") == "final_test", "A sealed final-test observation manifest is required")
    require(document.get("protocol_sha256") == authority_sha256, "Observation authority identity changed")
    require(document.get("sealed_outcomes_read") is False and document.get("model_inference_calls") == 0,
            "Observation seal must attest no outcomes or model calls")
    observation_only(document)
    records = document.get("records")
    require(isinstance(records, list), "Observation records missing")
    seen, slots, seeds = set(), set(), set()
    for row in records:
        require(isinstance(row, dict) and row.get("generation_status") in TERMINAL,
                "Unattempted/integrity-failed observation cannot be exported")
        rid, seed = row.get("record_id"), row.get("source_seed")
        require(isinstance(rid, str) and rid and rid not in seen and type(seed) is int,
                "Observation identity missing or duplicated")
        require(row.get("split") == "final_test" and row.get("boundary") in BOUNDARY_DEFINITIONS
                and row.get("assignment") in {"sham", "disturbance"}, "Observation branch identity mismatch")
        slot = seed, row["boundary"], row["assignment"]
        require(slot not in slots, "Duplicate source/boundary/assignment")
        slots.add(slot); seen.add(rid); seeds.add(seed)
        if row["generation_status"] == "GENERATED":
            require(isinstance(row.get("native_image"), str) and row["native_image"], "Generated observation lacks native RGB")
            reject_outcome_path(row["native_image"])
            for field in ("native_image_sha256", "decoded_rgb_sha256"):
                value = row.get(field)
                require(isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value),
                        "Generated observation lacks a valid native/decoded hash")
        if purpose == "SYNTHETIC":
            require(row.get("synthetic_fixture") is True, "Test observation must be explicitly synthetic")
            require(seed not in range(14001, 14201) and seed not in range(15001, 15051),
                    "Synthetic fixtures cannot use scientific environment identities")
    expected = set(expected_seeds) if expected_seeds is not None else seeds
    require(seeds == expected and slots == {(seed, b, a) for seed in expected
            for b in BOUNDARY_DEFINITIONS for a in ("sham", "disturbance")}, "Incomplete assigned observation slots")
    require(document.get("assigned_source_seeds") == sorted(expected)
            and document.get("assigned_slot_count") == 4 * len(expected), "Observation assignment accounting changed")
    return records


def native_png(raw, *, expected_sha256, expected_decoded_sha256):
    """Integrity decoding only; never transformation, inference or re-encoding."""
    require(digest(raw) == expected_sha256, "Native image byte hash mismatch")
    assert_safe_png(raw)
    # Native RGB export does not need ancillary chunks. Excluding all ancillary
    # chunks also rejects provenance hidden in an unknown/private PNG extension.
    offset = 8
    while offset < len(raw):
        size = int.from_bytes(raw[offset:offset + 4], "big")
        kind = raw[offset + 4:offset + 8]
        require(kind in {b"IHDR", b"IDAT", b"IEND"}, "Nonessential PNG metadata is forbidden")
        offset += 12 + size
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as image:
        require(image.format == "PNG" and image.mode == "RGB" and image.size == (256, 256),
                "Expected native 256x256 RGB PNG")
        decoded = image.tobytes()
    require(digest(decoded) == expected_decoded_sha256, "Decoded native RGB hash mismatch")
    return raw


def build_blind_packages(records, *, secret):
    """Pure blinding projection and independent keyed presentation orderings."""
    observation_only(records)
    public, private = blind_package(records, secret=secret)
    validate_public_package(public)
    index = {row["record_id"]: row for row in records}
    for row in private["records"]:
        source = index[row["record_id"]]
        row.update({key: source[key] for key in IDENTITY_FIELDS if key in source})
        row["decoded_rgb_sha256"] = source["decoded_rgb_sha256"]
    packages = {}
    for number in (1, 2):
        domain = f"mise-D-stage1-blind-order-{number}|".encode()
        rows = sorted(public["records"], key=lambda row: hmac.new(secret, domain + row["opaque_id"].encode(), hashlib.sha256).digest())
        packages[f"annotator_{number}"] = {"schema": public["schema"], "records": rows}
        validate_public_package(packages[f"annotator_{number}"])
    private.update(staffing_status=STAFFING, annotator_ids=[], adjudicator_id=None,
                   independent_ordering="two_domain_separated_HMAC_SHA256_orderings_no_global_RNG_consumption",
                   continuation_outcomes_consumed=False)
    return packages, private


def rubric_document():
    return {"schema": "mise.D.stage1.blind-rubric.v1", "categories": list(CATEGORIES),
            "boundary_definitions": list(BOUNDARY_DEFINITIONS.values()),
            "cue": ["present", "absent", "uncertain"], "target_visibility": ["visible", "partial", "occluded", "uncertain"],
            "instructions": "Assess only the supplied current image and boundary definition. Do not infer hidden contact history or forces. Use OBSERVABILITY_UNDETERMINED when evidence is insufficient. Work independently; do not consult another annotator's responses.",
            "annotation_fields": sorted(ANNOTATION_KEYS)}


def template_document(package, package_sha256):
    return {"public_package_sha256": package_sha256, "rater_id": None, "rater_kind": "HUMAN",
            "independent_blinded": False, "instructions": "Prepared blank template, not a human annotation. Add a real identity and attest independence only when a human actually completes the form.",
            "records": [{"opaque_id": row["opaque_id"], "category": "OBSERVABILITY_UNDETERMINED",
                         "cue": "uncertain", "target_visibility": "uncertain", "rationale": ""}
                        for row in package["records"]]}


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _write_exclusive(path, raw, *, private=False):
    mode = 0o600 if private else 0o644
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), mode)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    require(not private or stat.S_IMODE(path.stat().st_mode) == 0o600, "Private file permissions are not owner-only")
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(directory)
    finally: os.close(directory)
    return {"path": str(path), "sha256": digest(raw), "bytes": len(raw)}


def _publish(packages, mapping, image_bytes, *, public_output, private_output, provenance, purpose):
    """Internal append-only publication; caller must authorize or use temp SYNTHETIC fixtures."""
    public, private = Path(public_output), Path(private_output)
    require(purpose in {"SCIENTIFIC", "SYNTHETIC"}, "Publication purpose missing")
    require(not public.resolve().is_relative_to(private.resolve()) and not private.resolve().is_relative_to(public.resolve()),
            "Private map must be strictly outside every public package")
    require(not os.path.lexists(public) and not os.path.lexists(private), "Never overwrite an annotation package")
    require(set(packages) == {"annotator_1", "annotator_2"}, "Exactly two independent packages required")
    for package in packages.values():
        validate_public_package(package)
        require(set(package) == {"schema", "records"}, "Public package contains privileged top-level fields")
    ids = validate_public_package(packages["annotator_1"])
    require(validate_public_package(packages["annotator_2"]) == ids and set(image_bytes) == ids,
            "Both packages and validated image bytes must have identical opaque populations")
    observation_only(mapping)
    require({row["opaque_id"] for row in mapping["records"]} == ids, "Private identity map population changed")
    for row in mapping["records"]:
        require(digest(image_bytes[row["opaque_id"]]) == row["native_image_sha256"], "Prepared RGB bytes changed")
    # All reads/image validation happen before creating either destination.
    private.parent.mkdir(parents=True, exist_ok=True)
    private.mkdir(mode=0o700)
    require(stat.S_IMODE(private.stat().st_mode) == 0o700, "Private directory must be owner-only")
    _write_exclusive(private / "private-map.json", json_bytes({**mapping, "purpose": purpose}), private=True)
    public.mkdir(mode=0o755)
    published = []
    for name, package in packages.items():
        directory = public / name; directory.mkdir(mode=0o755)
        (directory / "images").mkdir(mode=0o755)
        for row in package["records"]:
            published.append(_write_exclusive(directory / row["native_RGB"], image_bytes[row["opaque_id"]]))
        manifest = _write_exclusive(directory / "manifest.json", json_bytes(package)); published.append(manifest)
        published.append(_write_exclusive(directory / "annotation-template.json", json_bytes(template_document(package, manifest["sha256"]))))
        published.append(_write_exclusive(directory / "rubric.json", json_bytes(rubric_document())))
    return _write_exclusive(private / "export_provenance.json", json_bytes({
        "schema": "mise.D.stage1.blind-export.provenance.v1", "status": "PASS_BLINDED_OBSERVATION_EXPORT",
        "purpose": purpose, "operation": "BLIND_ANNOTATION_EXPORT", "inputs": provenance,
        "public_files": published, "private_map": {"path": str(private / "private-map.json"),
            "sha256": digest((private / "private-map.json").read_bytes())},
        "staffing_status": STAFFING, "annotator_ids": [], "human_annotations_performed": False,
        "continuation_outcomes_consumed": False, "scientific_effect_analysis_performed": False,
        "model_inference_calls": 0, "private_directory_mode": "0700", "private_file_mode": "0600",
    }), private=True)


def _canonical(path, expected, root):
    candidate = reject_outcome_path(path)
    require(".." not in candidate.parts, "Traversal is not allowed")
    if not candidate.is_absolute(): candidate = root / candidate
    require(candidate.resolve() == root / expected, "Unexpected annotation input/output path")
    return candidate.resolve()


def export_annotations(*, authority_path, observation_seal, public_output, private_output):
    """Future live Stage-1 entrypoint. No generic analysis authority is called."""
    public = _canonical(public_output, PUBLIC_OUTPUT, ROOT)
    private = _canonical(private_output, PRIVATE_OUTPUT, ROOT)
    seal_path = _canonical(observation_seal, OBSERVATION_SEAL, ROOT)
    require(not os.path.lexists(public) and not os.path.lexists(private), "Annotation output already exists")
    from .reviewer_round2_d_stage1_authority import authorize_operation
    permit = authorize_operation("BLIND_ANNOTATION_EXPORT", authority_path, output=public)
    require(permit.get("purpose") == "SCIENTIFIC", "Live export requires scientific Stage-1 authority")
    # Concrete stage1 observation-seal validation is completed below only after
    # the operation-specific authority and durable predecessor barrier pass.
    inputs = _read_observation_inputs(seal_path, permit)
    records, provenance = inputs
    packages, mapping = build_blind_packages(records, secret=secrets.token_bytes(32))
    image_bytes = {}
    for item in mapping["records"]:
        relative = reject_outcome_path(item["native_image"])
        require(not relative.is_absolute() and ".." not in relative.parts, "Native RGB must be a repository-relative observation")
        path = (ROOT / relative).resolve()
        require(item.get("source_seed") in range(14131, 14181)
                and path.is_relative_to(ROOT / COLLECTION / "sources" / f"source_{item['source_seed']}")
                and path.suffix == ".png", "Native RGB escaped its assigned final-test source namespace")
        raw = path.read_bytes()
        image_bytes[item["opaque_id"]] = native_png(raw, expected_sha256=item["native_image_sha256"],
                                                   expected_decoded_sha256=item["decoded_rgb_sha256"])
    for descriptor in provenance["observation_inputs"]:
        require(digest((ROOT / descriptor["path"]).read_bytes()) == descriptor["sha256"],
                "Observation seal changed during export preparation")
    result = _publish(packages, mapping, image_bytes, public_output=public, private_output=private,
                      provenance=provenance, purpose="SCIENTIFIC")
    result["path"] = str(Path(result["path"]).relative_to(ROOT))
    return result


def _read_observation_inputs(seal_path, permit):
    """Read only the ledger-bound observation seal, audit and manifest."""
    state = permit.get("state") or {}
    expected = (state.get("final_seal") or {}).get("stage1_validation")
    require(isinstance(expected, dict), "Durable final-test observation-seal barrier missing")
    require(expected.get("path") == OBSERVATION_SEAL, "Ledger observation seal has an unexpected path")
    inputs = []

    def read(descriptor, canonical):
        require(isinstance(descriptor, dict) and descriptor.get("path") == canonical,
                "Unexpected observation descriptor; outcome seals are not accepted")
        path = _canonical(descriptor["path"], canonical, ROOT)
        raw = path.read_bytes()
        require(digest(raw) == descriptor.get("sha256") and
                ("bytes" not in descriptor or descriptor["bytes"] == len(raw)), "Observation descriptor hash/size mismatch")
        document = json.loads(raw)
        observation_only(document)
        inputs.append({"path": canonical, "sha256": digest(raw), "bytes": len(raw)})
        return document

    require(seal_path == ROOT / OBSERVATION_SEAL, "Observation seal escaped canonical location")
    seal = read(expected, OBSERVATION_SEAL)
    require(seal.get("schema") == "mise.D.stage1.population-validation.v1" and seal.get("purpose") == "SCIENTIFIC"
            and seal.get("status") == "PASS" and seal.get("stage") == "final_test", "Final observation seal did not pass")
    identity = permit["authority_sha256"]
    require(seal.get("authority_sha256") == identity and seal.get("protocol_sha256") == identity
            and seal.get("review_protocol_sha256") == permit["review_protocol_sha256"], "Observation seal authority mismatch")
    for flag in ("continuation_outcomes_read", "models_or_simulators_loaded", "scientific_effect_analysis"):
        require(seal.get(flag) is False, "Observation seal consumed forbidden input/operation")
    audit = read(seal.get("observation_audit"), OBSERVATION_AUDIT)
    require(audit.get("schema") == "mise.D.data-seal.audit.v1" and audit.get("purpose") == "SCIENTIFIC"
            and audit.get("stage") == "final_test" and audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY"
            and audit.get("protocol_sha256") == identity and audit.get("all_assigned_slots_accounted") is True
            and audit.get("sealed_outcomes_read") is False and audit.get("model_imports_or_inference") is False,
            "Observation integrity audit is incomplete or not isolated")
    manifest_descriptor = seal.get("manifest")
    require(audit.get("manifest") == manifest_descriptor, "Observation audits bind different manifests")
    manifest = read(manifest_descriptor, OBSERVATION_MANIFEST)
    records = validate_observation_manifest(manifest, purpose="SCIENTIFIC", authority_sha256=identity,
                                            expected_seeds=range(14131, 14181))
    return records, {"authority_sha256": identity, "review_protocol_sha256": permit["review_protocol_sha256"],
                     "observation_inputs": inputs, "continuation_outcome_seal_read_or_hashed": False,
                     "excluded_outcomes": "No outcome input accepted; only observation seal, observation audit, observation manifest and native PNG bytes read."}
