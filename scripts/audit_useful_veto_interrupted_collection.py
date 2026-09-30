"""Read-only post-interruption integrity audit; never a final collection seal.

No simulator, learning package, checkpoint loader, recovery, resume or write API
is imported. The command prints JSON to stdout; archival is a separate explicit
action. Annotation judgments and physical outcomes are not reinterpreted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "artifacts/research/reviewer_useful_veto_v1"
PROTOCOL = "eval/research/useful_veto_protocol_final.yaml"
CHECKPOINT = NAMESPACE + "/operations/collection_checkpoint_020.json"
STATUS = "POST_INTERRUPTION_INTEGRITY_AUDIT_NOT_FINAL_COLLECTION_SEAL"
SEEDS = tuple(range(11001, 11051))
BOUNDARIES = (3, 5)
ASSIGNMENTS = ("equal_duration_sham", "physical_disturbance")
FLAGS = ("model_prediction_visibility", "downstream_outcome_visibility",
         "privileged_truth_visibility", "assignment_visibility")
CATEGORIES = {"clearly_visible_invalidity", "partially_visible_or_occluded",
              "history_dependent_not_recoverable_from_one_image", "indeterminate"}
STATE_PATTERN = re.compile(r"seed_(\d+)_boundary_(\d+)_(equal_duration_sham|physical_disturbance)_state\.json")
CONTINUATION_PATTERN = re.compile(r"seed_(\d+)_boundary_(\d+)_(equal_duration_sham|physical_disturbance)_continuation\.json")
SOURCE_PATTERN = re.compile(r"source_(\d+)\.json")


class AuditError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise AuditError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sha256(path):
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def json_bytes(value):
    """Equivalent to frozen harness.json_bytes for already-canonical saved JSON.

    Saved state records contain only JSON types; ndarray/dataclass conversion
    occurred before archival. Do not import useful_veto_harness to recompute it.
    """
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def read_json(path):
    def reject_constant(value):
        raise AuditError(f"Non-finite JSON constant {value} in {path}")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object,
                      parse_constant=reject_constant)


def path_in(root, relative):
    require(isinstance(relative, str) and relative, "Nonempty relative path required")
    path = Path(relative)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == relative,
            f"Noncanonical repository path: {relative}")
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root), f"Path escapes audit root: {relative}")
    require((root / path).is_file(), f"Missing regular file: {relative}")
    return resolved


def verify_digest(path, expected):
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected) is not None,
            f"Invalid SHA256 declaration: {path}")
    actual = sha256(path)
    require(actual == expected, f"SHA256 mismatch: {path}")
    return actual


def inventory(root, directory):
    require(directory.is_dir(), f"Missing artifact directory: {directory}")
    result = {}
    for path in sorted(directory.rglob("*")):
        require(not path.is_symlink(), f"Symlink not accepted in interruption archive: {path}")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = sha256(path)
    return result


def assigned_key(seed, boundary, assignment):
    require(type(seed) is int and seed in SEEDS, f"Unassigned source: {seed}")
    require(type(boundary) is int and boundary in BOUNDARIES, f"Unassigned boundary: {boundary}")
    require(assignment in ASSIGNMENTS, f"Unassigned condition: {assignment}")
    return seed, boundary, assignment


def key_document(key):
    return dict(zip(("seed", "boundary", "assignment"), key))


def audit(root=ROOT, protocol=PROTOCOL, checkpoint=CHECKPOINT):
    """Return an integrity/accounting document, without touching any input bytes."""
    root = Path(root).resolve()
    namespace = root / NAMESPACE
    physical = namespace / "physical_states"
    working = namespace / "observability_work"
    forbidden = [physical / "physical_collection_seal.json", namespace / "inference",
                 namespace / "predictions.json", namespace / "analysis_input_manifest.json",
                 root / "artifacts/research/useful_veto_study.json"]
    for path in forbidden:
        require(not path.exists(), f"Refusing post-interruption audit after inference/final seal: {path}")
    initial_inventory = inventory(root, namespace)
    protocol_path = path_in(root, protocol)
    checkpoint_path = path_in(root, checkpoint)
    document = yaml.safe_load(protocol_path.read_text())
    require(document.get("schema_version") == "mise.research.useful-veto.v1", "Unexpected frozen protocol schema")
    require(document.get("status") == "FROZEN_READY_FOR_EXECUTION", "Protocol was not frozen for execution")
    require(document.get("source_seeds") == list(SEEDS) and all(type(s) is int for s in document["source_seeds"]),
            "Frozen source population differs from 11001–11050")
    protocol_sha = sha256(protocol_path)
    source_hashes, asset_hashes = {}, {}
    for field, target in (("source_sha256", source_hashes), ("asset_sha256", asset_hashes)):
        ledger = document.get(field, {})
        require(isinstance(ledger, dict) and (bool(ledger) or field == "asset_sha256"), f"Missing {field}")
        for relative, expected in sorted(ledger.items()):
            target[relative] = verify_digest(path_in(root, relative), expected)
    plan_path = physical / "collection_plan.json"
    plan = read_json(plan_path)
    require(plan.get("protocol_path") == protocol and plan.get("protocol_sha256") == protocol_sha,
            "Collection plan does not bind current frozen protocol")
    require(plan.get("source_seeds") == list(SEEDS) and plan.get("boundaries") == list(BOUNDARIES)
            and plan.get("assignments") == list(ASSIGNMENTS), "Collection plan population changed")
    require(plan.get("no_model_inference") is True, "Collection plan no-model-inference flag missing")
    collector_path = "scripts/collect_useful_veto_study.py"
    require(collector_path in source_hashes and plan.get("collector_sha256") == source_hashes[collector_path],
            "Collection plan collector/source-ledger binding mismatch")
    frozen = read_json(checkpoint_path)
    require(frozen.get("schema_version") == "mise.useful-veto.operational-checkpoint.v1", "Unexpected operation checkpoint schema")
    binding = frozen.get("frozen_protocol", {})
    require(binding.get("path") == protocol and binding.get("sha256") == protocol_sha,
            "Operation checkpoint frozen protocol mismatch")
    freeze = binding.get("preregistered_execution_commit")
    require(isinstance(freeze, str) and re.fullmatch(r"[0-9a-f]{40}", freeze) is not None
            and plan.get("freeze_commit") == freeze
            and plan.get("private_research_main_verified_before_construction") == freeze,
            "Recorded execution freeze identity mismatch")
    checkpoint_sources = frozen.get("completed_source_seeds_archived")
    require(checkpoint_sources == list(SEEDS[:20]) and all(type(s) is int for s in checkpoint_sources),
            "20-source operation checkpoint must bind 11001–11020")
    require(frozen.get("completed_assigned_state_slots_archived") == 80, "20-source checkpoint slot count is not 80")
    checkpoint_files = frozen.get("files")
    require(isinstance(checkpoint_files, dict) and checkpoint_files, "Operation checkpoint file ledger missing")
    for relative, expected in sorted(checkpoint_files.items()):
        verify_digest(path_in(root, relative), expected)

    states, continuations, sources, images, source_boundaries = {}, {}, {}, {}, {}
    def register_image(metadata, boundary, explicit_id=None):
        require(isinstance(metadata, dict) and metadata.get("dimensions") == [256, 256], "Native image dimensions metadata mismatch")
        path = path_in(root, metadata.get("path"))
        require(path.parent == (physical / "native_rgb").resolve() and path.suffix == ".png", "Image is not a native collection PNG")
        identifier = path.stem
        require(re.fullmatch(r"[0-9a-f]{20}", identifier) is not None, "Malformed opaque native image ID")
        require(explicit_id is None or explicit_id == identifier, "State annotation ID differs from native capture ID")
        record = {"annotation_id": identifier, "boundary": boundary, "image": metadata}
        if identifier in images:
            require(images[identifier] == record, "Conflicting metadata for repeated native image reference")
            return identifier
        verify_digest(path, metadata.get("sha256"))
        from PIL import Image
        with Image.open(path) as image:
            require(image.format == "PNG" and image.mode == "RGB" and image.size == (256, 256),
                    f"Not original native 256x256 RGB PNG: {path}")
            require(digest(image.tobytes()) == metadata.get("pixel_sha256"), f"Native RGB pixel hash mismatch: {path}")
        images[identifier] = record
        return identifier

    def register_source_boundary(seed, boundary, state, snapshot, image):
        require(type(boundary) is int and boundary in BOUNDARIES, "Unexpected source boundary")
        require(isinstance(snapshot, str) and re.fullmatch(r"[0-9a-f]{64}", snapshot) is not None,
                "Malformed source snapshot hash")
        entry = {"state": state, "snapshot_sha256": snapshot, "native_rgb": image}
        key = seed, boundary
        if key in source_boundaries:
            require(source_boundaries[key] == entry, f"Paired branches disagree on source boundary: {key}")
        else:
            source_boundaries[key] = entry
        register_image(image, boundary)

    permitted_other_json = {"collection_plan.json", "collection_failure.json", "generation_summary.json",
                            "blinded_observability_manifest.json"}
    for path in sorted(physical.glob("*.json")):
        value = read_json(path)
        state_match = STATE_PATTERN.fullmatch(path.name)
        continuation_match = CONTINUATION_PATTERN.fullmatch(path.name)
        source_match = SOURCE_PATTERN.fullmatch(path.name)
        if state_match:
            key = assigned_key(value.get("seed"), value.get("boundary"), value.get("assignment"))
            require(key == (int(state_match[1]), int(state_match[2]), state_match[3]), "State filename/identity mismatch")
            require(key not in states, f"Duplicate assigned state: {key}")
            states[key] = {"path": path.relative_to(root).as_posix(), "row": value}
            status = value.get("generation_status")
            require(status in {"generated", "boundary_unreached", "generation_failed", "harness_integrity_failure"},
                    "Unknown generation-accounting status")
            if status == "generated":
                require(digest(json_bytes(value["state_at_authorization"])) == value.get("state_sha256"),
                        f"Saved state digest mismatch: {path}")
                require(isinstance(value.get("annotation_id"), str), "Generated state annotation ID missing")
                register_image(value["native_rgb"], key[1], value.get("annotation_id"))
                register_source_boundary(key[0], key[1], value["source_state"],
                                         value["source_snapshot_sha256"], value["source_native_rgb"])
            else:
                require(isinstance(value.get("reason"), str) and value["reason"], "Unrecorded generation requires explicit reason")
        elif continuation_match:
            key = assigned_key(int(continuation_match[1]), int(continuation_match[2]), continuation_match[3])
            require(key not in continuations, "Duplicate continuation key")
            require(value.get("attempted") is True and value.get("used_for_validity_label") is False,
                    "Continuation attempt/validity-label isolation flags differ")
            require(value.get("status") in {"observed", "missing"}, "Unexpected continuation status")
            if value["status"] == "observed":
                require(value.get("run_status") in {"terminal", "budget"}, "Observed continuation is not terminal/budget")
                require(isinstance(value.get("outcome"), dict), "Observed continuation outcome missing")
                require(isinstance(value.get("trace_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", value["trace_sha256"]),
                        "Observed continuation trace digest missing")
            else:
                require(isinstance(value.get("reason"), str) and value["reason"], "Missing continuation reason absent")
            continuations[key] = {"path": path.relative_to(root).as_posix(), "row": value}
        elif source_match:
            seed = value.get("seed")
            require(type(seed) is int and seed in SEEDS and seed == int(source_match[1]) and seed not in sources,
                    "Invalid/duplicate source record")
            require(isinstance(value.get("outcome"), dict) or isinstance(value.get("error"), str),
                    "Completed source record lacks outcome/error accounting")
            require(isinstance(value.get("boundaries"), list), "Source boundary ledger missing")
            seen_boundaries = set()
            for boundary in value["boundaries"]:
                require(boundary["boundary"] not in seen_boundaries, "Duplicate source-boundary record")
                seen_boundaries.add(boundary["boundary"])
                register_source_boundary(seed, boundary["boundary"], boundary["state"],
                                         boundary["snapshot_sha256"], boundary["native_rgb"])
            sources[seed] = {"path": path.relative_to(root).as_posix(), "row": value,
                             "recorded_boundaries": seen_boundaries}
        else:
            require(path.name in permitted_other_json, f"Unrecognized physical JSON file: {path}")
    for path in physical.rglob("*"):
        if path.is_file():
            require((path.parent == physical and path.suffix == ".json")
                    or (path.parent == physical / "native_rgb" and path.suffix == ".png"),
                    f"Unexpected physical collection file: {path}")
    generated = {key for key, value in states.items() if value["row"]["generation_status"] == "generated"}
    require(set(continuations) == generated, "Generated-state and paired-continuation keys differ")
    actual_images = {path.relative_to(root).as_posix() for path in (physical / "native_rgb").glob("*") if path.is_file()}
    require(actual_images == {row["image"]["path"] for row in images.values()},
            "Native image set differs from referenced source/matched captures")
    for seed in sources:
        require({(seed, b, a) for b in BOUNDARIES for a in ASSIGNMENTS} <= set(states),
                f"Completed source lacks four assigned state slots: {seed}")
        require({key[1] for key in generated if key[0] == seed} <= sources[seed]["recorded_boundaries"],
                f"Completed source summary omits a referenced source boundary: {seed}")
    for seed in checkpoint_sources:
        require(seed in sources, f"Archived checkpoint source is now absent: {seed}")
        required = {sources[seed]["path"]} | {states[(seed, b, a)]["path"] for b in BOUNDARIES for a in ASSIGNMENTS}
        require(required <= set(checkpoint_files), f"Operation checkpoint omits source/state files: {seed}")

    manifest_paths = sorted(working.glob("manifest_batch_*.json"))
    annotation_paths = sorted(working.glob("annotations_batch_*.json"))
    require(manifest_paths and len(manifest_paths) == len(annotation_paths), "Annotation batch pairs are missing")
    expected_annotations = {path.with_name(path.name.replace("manifest_", "annotations_", 1)) for path in manifest_paths}
    require(expected_annotations == set(annotation_paths), "Annotation batch filenames do not match manifests")
    manifest_ids, annotation_ids, batches = set(), set(), []
    for manifest_path in manifest_paths:
        annotations_path = manifest_path.with_name(manifest_path.name.replace("manifest_", "annotations_", 1))
        manifest, annotations = read_json(manifest_path), read_json(annotations_path)
        for flag in FLAGS:
            require(annotations.get(flag) is False, f"Visibility flag is not literal false: {annotations_path}: {flag}")
        mrows, arows = manifest.get("records"), annotations.get("records")
        require(isinstance(mrows, list) and isinstance(arows, list), "Batch records must be lists")
        by_id = {}
        for row in mrows:
            identifier = row.get("annotation_id")
            require(identifier in images and identifier not in manifest_ids, "Unknown/duplicate working-manifest image ID")
            require(row.get("boundary") == images[identifier]["boundary"] and row.get("image") == images[identifier]["image"],
                    "Working manifest disagrees with native-capture metadata")
            manifest_ids.add(identifier); by_id[identifier] = row
        seen_batch = set()
        for row in arows:
            identifier = row.get("annotation_id")
            require(identifier in by_id and identifier not in annotation_ids, "Unknown/duplicate annotation ID")
            require(row.get("boundary") == by_id[identifier]["boundary"] and row.get("image") == by_id[identifier]["image"],
                    "Annotation identity/image metadata differs from blinded manifest")
            require(row.get("category") in CATEGORIES and row.get("visible_fault_cue") in {"present", "absent", "uncertain"},
                    "Missing or unknown observation category/cue")
            for field in ("target_structure_visibility", "image_grounded_rationale", "annotator_type"):
                require(isinstance(row.get(field), str) and row[field].strip(), f"Required annotation field missing: {field}")
            require("AI-assisted" in row["annotator_type"], "Annotation lacks AI-assisted disclosure")
            require(isinstance(row.get("hidden_predicate_flags"), (list, dict)), "Hidden-predicate flags missing")
            annotation_ids.add(identifier); seen_batch.add(identifier)
        require(seen_batch == set(by_id), "Annotation batch does not cover its exact manifest")
        batches.append({"manifest": manifest_path.relative_to(root).as_posix(),
                        "annotations": annotations_path.relative_to(root).as_posix(), "count": len(seen_batch)})
    require(manifest_ids == annotation_ids == set(images), "Full annotation/native-image union mismatch")

    expected = {(s, b, a) for s in SEEDS for b in BOUNDARIES for a in ASSIGNMENTS}
    completed = sorted(sources)
    require(completed == list(SEEDS[:len(completed)]), "Completed sources are not the sequential collection prefix")
    started = set(sources) | {key[0] for key in states}
    interrupted = sorted(started - set(sources))
    require(not interrupted or interrupted == [SEEDS[len(completed)]], "Unexpected nonsequential/multiple interrupted sources")
    unstarted = sorted(set(SEEDS) - started)
    missing = expected - set(states)
    missing_interrupted = sorted(key for key in missing if key[0] in interrupted)
    missing_unstarted = sorted(key for key in missing if key[0] in unstarted)
    require(len(missing) == len(missing_interrupted) + len(missing_unstarted), "Missing slot is not explained by interruption/unstarted source")
    final_inventory = inventory(root, namespace)
    require(initial_inventory == final_inventory, "Artifact files changed while auditing; do not interpret a live collection")
    require(sha256(protocol_path) == protocol_sha, "Frozen protocol changed while auditing")
    all_hashes = {**final_inventory, protocol: protocol_sha, **source_hashes, **asset_hashes}
    return {"schema_version": "mise.useful-veto.post-interruption-integrity-audit.v1", "status": STATUS,
        "passed": True, "read_only": True, "final_collection_seal_created": False, "resumption_authorized": False,
        "scientific_results_computed": False, "annotation_judgments_modified": False,
        "protocol": {"path": protocol, "sha256": protocol_sha, "recorded_execution_freeze": freeze},
        "operation_checkpoint": {"path": checkpoint, "sha256": sha256(checkpoint_path),
            "archived_completed_source_count": 20, "archived_state_slots": 80, "verified_file_count": len(checkpoint_files)},
        "verified_source_sha256": source_hashes, "verified_asset_sha256": asset_hashes,
        "counts": {"assigned_source_clusters": len(SEEDS), "assigned_state_slots": len(expected),
            "completed_source_records": len(completed), "started_incomplete_sources": len(interrupted),
            "never_started_sources": len(unstarted), "saved_state_records": len(states),
            "saved_continuations": len(continuations), "referenced_native_images": len(images),
            "blind_annotation_records": len(annotation_ids), "annotation_batches": len(batches),
            "unrecorded_state_slots": len(missing), "unrecorded_interrupted_source_slots": len(missing_interrupted),
            "unrecorded_never_started_source_slots": len(missing_unstarted)},
        "completed_source_ids": completed, "incomplete_started_source_ids": interrupted,
        "never_started_source_ids": unstarted,
        "missing_slots": {"interrupted_source": [key_document(k) for k in missing_interrupted],
                          "never_started_sources": [key_document(k) for k in missing_unstarted]},
        "saved_state_inventory": [{**key_document(key), "path": states[key]["path"],
            "continuation_path": continuations[key]["path"] if key in continuations else None,
            "continuation_status": continuations[key]["row"]["status"] if key in continuations else "not_applicable_non_generated_slot"}
            for key in sorted(states)],
        "annotation_batches": batches, "all_file_sha256": dict(sorted(all_hashes.items())),
        "audit_implementation": {"path": "scripts/audit_useful_veto_interrupted_collection.py", "sha256": sha256(Path(__file__))},
        "limits": ["Completed source means a saved source accounting record, not physical task success.",
            "No physical-validity, annotation-category or model-efficacy totals are computed.",
            "Recorded snapshot/trace digests are checked for internal agreement only; absent large payloads are not reconstructed.",
            "State SHA is recomputed from saved JSON using the frozen canonical compact sorted JSON encoding.",
            "Never-started classification follows the archived sequential source prefix; an unlogged constructor before any artifact cannot be detected when no interrupted source is recorded.",
            "No process-termination cause, restart permission, resumed result or final population completion is inferred.",
            "Existing annotation categories and heterogeneous coverage metadata remain untouched; exact identity/image union is authoritative."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--protocol", default=PROTOCOL)
    parser.add_argument("--checkpoint", default=CHECKPOINT)
    args = parser.parse_args(argv)
    try:
        report = audit(args.root, args.protocol, args.checkpoint)
    except Exception as exc:
        report = {"schema_version": "mise.useful-veto.post-interruption-integrity-audit.v1",
            "status": STATUS, "passed": False, "read_only": True, "final_collection_seal_created": False,
            "resumption_authorized": False, "error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
