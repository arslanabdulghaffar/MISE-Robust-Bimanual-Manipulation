"""Reconcile immutable physical evidence; no simulation, predictions or scoring.

The CLI writes new recovery-only manifests/seals. Technical missingness remains
explicit, and the original interrupted evidence is never modified. Diagnostic
pickles are hashed as opaque bytes, never deserialized or used to replay a seed.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import yaml

import analyze_useful_veto_study as original
import useful_veto_recovery_accounting as accounting
import useful_veto_recovery_common as common
from infer_useful_veto_recovered_study import normalize_recovered_records

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "artifacts/research/reviewer_useful_veto_v1"
NEW = ROOT / "artifacts/research/reviewer_useful_veto_recovery_v1"
PROTOCOL = ROOT / "eval/research/useful_veto_protocol_final.yaml"
AMENDMENT = ROOT / "eval/research/useful_veto_execution_recovery_amendment_v1.yaml"
PRESERVATION = NEW / "operations/preservation_manifest.json"
TERMINATION = OLD / "operations/termination_observation_001.json"
OUTPUT_NAMES = ("combined_annotations.json", "combined_manifest.json", "physical_collection_seal.json", "observability_seal.json")


def read(path):
    def invalid(value):
        raise ValueError(f"Non-finite JSON constant: {value}")
    result = json.loads(Path(path).read_text(), parse_constant=invalid)
    if not isinstance(result, dict):
        raise ValueError("An evidence JSON object is required")
    return result


def reference(path):
    path = Path(path)
    if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file():
        raise ValueError("Evidence must be a regular, non-symlinked repository file")
    return {"path": common.relative(path), "sha256": common.sha256(path)}


def verify_inventory(directory, files, *, extra_paths=()):
    directory = Path(directory).resolve()
    actual = {common.relative(path) for path in directory.rglob("*") if path.is_file()}
    if actual != set(files) | {common.relative(path) for path in extra_paths}:
        raise ValueError("Post-exit source inventory differs from its exact declared file set")
    for name, expected in files.items():
        path = ROOT / name
        if not path.resolve().is_relative_to(directory) or reference(path)["sha256"] != expected:
            raise ValueError("Post-exit source file escaped its directory or changed bytes")


def completed_source(directory, seed):
    """Validate completion without changing the worker's pre-exit inventory."""
    marker = directory / "completion.json"
    result = read(marker)
    if (result.get("seed") != seed or result.get("mode") != "study" or result.get("status") != "complete"
            or type(result.get("worker_exit_code")) is not int or result["worker_exit_code"] != 0 or result.get("worker_absent_after_wait") is not True
            or result.get("finalized_after_worker_exit") is not True or result.get("model_inference_calls") != 0
            or result.get("memory_validation", {}).get("passed") is not True):
        raise ValueError("Source lacks successful parent post-exit/lifecycle validation")
    verify_inventory(directory, result["files"], extra_paths=(marker,))
    candidate_path = directory / "candidate_manifest.json"
    if result["candidate_manifest"] != reference(candidate_path):
        raise ValueError("Parent completion does not bind the exact candidate manifest")
    candidate = read(candidate_path)
    if (candidate.get("seed") != seed or candidate.get("mode") != "study"
            or candidate.get("model_inference_calls") != 0 or candidate.get("assigned_state_slots") != 4):
        raise ValueError("Candidate identity or assigned population changed")
    expected = {**candidate["files"], common.relative(candidate_path): common.sha256(candidate_path)}
    if expected != result["files"]:
        raise ValueError("Parent and candidate child inventories disagree")
    source_path = directory / f"source_{seed}.json"
    if candidate.get("source_file") != reference(source_path):
        raise ValueError("Candidate source summary binding changed")
    source = read(source_path)
    if source.get("seed") != seed:
        raise ValueError("Source summary identity changed")
    by_boundary = {row["boundary"]: row for row in source["boundaries"]}
    if len(by_boundary) != len(source["boundaries"]) or set(by_boundary) - set(accounting.BOUNDARIES):
        raise ValueError("Source summary has duplicated or unregistered boundaries")
    indexed = {accounting.slot_key(row): row for row in candidate["records"]}
    if len(indexed) != 4 or len(candidate["records"]) != 4:
        raise ValueError("Candidate must contain four unique assigned rows")
    for boundary in accounting.BOUNDARIES:
        for assignment in accounting.ASSIGNMENTS:
            raw_path = directory / f"seed_{seed}_boundary_{boundary}_{assignment}_state.json"
            raw = read(raw_path)
            if accounting.slot_key(raw) != (seed, boundary, assignment) or raw["generation_status"] not in {"generated", "boundary_unreached"}:
                raise ValueError("Invalid completed-source physical row")
            merged = {**raw, "sealed_state": reference(raw_path)}
            if raw["generation_status"] == "generated":
                continuation = read(directory / f"seed_{seed}_boundary_{boundary}_{assignment}_continuation.json")
                if continuation.get("status") != "observed" or continuation.get("used_for_validity_label") is not False:
                    raise ValueError("Completed source is missing a valid recorded continuation")
                merged["schedule_only_continuation"] = continuation
                base = by_boundary[boundary]
                if any(raw[field] != base[other] for field, other in (("source_state", "state"), ("source_predicates", "predicates"), ("source_native_rgb", "native_rgb"))):
                    raise ValueError("Source and branch provenance disagree")
                if raw["source_snapshot_sha256"] != base["snapshot_sha256"] or base["diagnostic_snapshot"]["sha256"] != base["snapshot_sha256"]:
                    raise ValueError("Source snapshot fingerprint disagrees with branch")
            if indexed[(seed, boundary, assignment)] != merged:
                raise ValueError("Candidate is not the exact child-record projection")
    return candidate


def interrupted_source(directory, seed):
    marker = directory / "technical_interruption.json"
    result = read(marker)
    if (result.get("seed") != seed or result.get("mode") != "study"
            or result.get("status") != accounting.TECHNICAL_MISSING
            or result.get("failure_kind") != "technical_worker_failure"
            or type(result.get("worker_exit_code")) is not int or result["worker_exit_code"] == 0 or result.get("worker_absent_after_wait") is not True
            or result.get("finalized_after_worker_exit") is not True or result.get("model_inference_calls") != 0):
        raise ValueError("Unresolved/integrity worker failure prevents physical collection sealing")
    verify_inventory(directory, result["files"], extra_paths=(marker,))
    return result


def native_capture(path, annotation_id, boundary):
    """Decode saved pixels for integrity only; never transform or infer from them."""
    from PIL import Image
    with Image.open(path) as image:
        if image.mode != "RGB" or image.size != (256, 256):
            raise ValueError("Native capture is not RGB256x256")
        pixels = hashlib.sha256(image.tobytes()).hexdigest()
    return {"annotation_id": annotation_id, "boundary": boundary,
        "image": {**reference(path), "pixel_sha256": pixels, "dimensions": [256, 256]}}


def capture_identity(seed, boundary, assignment):
    # Same pre-existing opaque-ID recipe, used only by non-blind reconciliation.
    return hashlib.sha256(f"mise-useful-veto-study-v1/{seed}/{boundary}/{assignment}".encode()).hexdigest()[:20]


def partial_captures(directory, seed):
    allowed = {capture_identity(seed, boundary, assignment): boundary
        for boundary in accounting.BOUNDARIES for assignment in ("source", *accounting.ASSIGNMENTS)}
    rows = []
    for path in sorted((directory / "native_rgb").glob("*.png")):
        if path.name.startswith("."):
            continue  # Unpublished temporary bytes remain in the forensic inventory.
        if path.stem not in allowed:
            raise ValueError("Unrecognized published capture in interrupted source")
        rows.append(native_capture(path, path.stem, allowed[path.stem]))
    return rows


def read_physical_row(path, seed, boundary, assignment, interruption=None):
    raw = read(path)
    if accounting.slot_key(raw) != (seed, boundary, assignment):
        raise ValueError("Physical state filename and saved identity disagree")
    row = deepcopy(raw)
    provenance = {"seed": seed, "boundary": boundary, "assignment": assignment, "state_artifact": reference(path)}
    if row["generation_status"] == "generated":
        if hashlib.sha256(common.json_bytes(row["state_at_authorization"])).hexdigest() != row["state_sha256"]:
            raise ValueError("Original physical state hash changed")
        provenance["physical_truth_sha256"] = hashlib.sha256(common.json_bytes(row["generation"]["after"])).hexdigest()
        for field in ("native_rgb", "source_native_rgb"):
            common.native_verify(row[field])
        continuation_path = path.with_name(path.name.replace("_state.json", "_continuation.json"))
        if continuation_path.exists():
            continuation = read(continuation_path)
            if (continuation.get("status") not in {"observed", "missing"}
                    or continuation.get("used_for_validity_label") is not False
                    or (continuation["status"] == "missing" and not continuation.get("reason"))):
                raise ValueError("Saved continuation provenance is invalid")
            row["schedule_only_continuation"] = continuation
            provenance["continuation_artifact"] = reference(continuation_path)
        elif interruption is not None:
            row["schedule_only_continuation"] = {"status": "missing", "attempted": None,
                "reason": "No durable continuation record after unrecoverable worker interruption; no replay or outcome imputation",
                "interruption_artifact": interruption, "used_for_validity_label": False}
        else:
            raise ValueError("Generated physical state lacks its recorded continuation")
    return row, provenance


def collect_evidence():
    """Read-only complete-population reconciliation; caller authorizes first."""
    preserved = read(PRESERVATION)
    common.verify_bindings(preserved["files"])
    actual_old = {common.relative(path) for path in OLD.rglob("*") if path.is_file()}
    if actual_old != set(preserved["files"]):
        raise ValueError("Original interrupted lineage changed its file set")
    original_rows, resumed_rows, missing, slots, sources, captures = [], [], [], [], [], []
    termination = reference(TERMINATION)
    for seed in accounting.ORIGINAL_SOURCES:
        source_path = OLD / "physical_states" / f"source_{seed}.json"
        sources.append({"seed": seed, "status": "completed" if seed < 11024 else "technical_interruption",
            "artifacts": [reference(source_path)] if seed < 11024 else [termination]})
        for boundary in accounting.BOUNDARIES:
            for assignment in accounting.ASSIGNMENTS:
                key = (seed, boundary, assignment)
                path = OLD / "physical_states" / f"seed_{seed}_boundary_{boundary}_{assignment}_state.json"
                if key in accounting.REQUIRED_TECHNICAL_KEYS:
                    if path.exists():
                        raise ValueError("An unrecoverable original slot unexpectedly has new physical evidence")
                    missing.append({"seed": seed, "boundary": boundary, "assignment": assignment,
                        "generation_status": accounting.TECHNICAL_MISSING,
                        "reason": "Original source11024 process interruption; complete in-memory source snapshot lost; no replay",
                        "interruption_artifact": termination})
                else:
                    row, provenance = read_physical_row(path, seed, boundary, assignment)
                    original_rows.append(row)
                    slots.append(provenance)
    if len(original_rows) != 93 or preserved.get("saved_states") != 93:
        raise ValueError("Original 93-record physical population changed")
    for number in range(1, 10):
        path = OLD / "observability_work" / f"manifest_batch_{number:03d}.json"
        captures.extend(read(path)["records"])
    if len(captures) != 140 or preserved.get("native_rgb") != 140:
        raise ValueError("Original140 native-capture population changed")
    technical_count = 0
    for seed in accounting.RESUMED_SOURCES:
        directory = NEW / "physical_states" / f"source_{seed}"
        complete = directory / "completion.json"
        interrupted = directory / "technical_interruption.json"
        if complete.exists() == interrupted.exists():
            raise ValueError("Each resumed source needs exactly one parent post-exit disposition")
        if complete.exists():
            candidate = completed_source(directory, seed)
            captures.extend(candidate["blinded_records"])
            interruption = None
            sources.append({"seed": seed, "status": "completed", "artifacts": [reference(complete)]})
        else:
            interrupted_source(directory, seed)
            technical_count += 1
            if technical_count > 1:
                raise ValueError("Multiple worker interruptions require a global author-reviewed STOP")
            interruption = reference(interrupted)
            captures.extend(partial_captures(directory, seed))
            sources.append({"seed": seed, "status": "technical_interruption", "artifacts": [interruption]})
        for boundary in accounting.BOUNDARIES:
            for assignment in accounting.ASSIGNMENTS:
                path = directory / f"seed_{seed}_boundary_{boundary}_{assignment}_state.json"
                if path.exists():
                    row, provenance = read_physical_row(path, seed, boundary, assignment, interruption)
                    resumed_rows.append(row)
                    slots.append(provenance)
                elif interruption is not None:
                    missing.append({"seed": seed, "boundary": boundary, "assignment": assignment,
                        "generation_status": accounting.TECHNICAL_MISSING,
                        "reason": "Unrecoverable fresh-worker interruption before durable physical record; no replay or physical-label imputation",
                        "interruption_artifact": interruption})
                else:
                    raise ValueError("Completed resumed source lacks an assigned record")
    population = accounting.reconcile_population(original_rows, resumed_rows, missing)
    if (population["accounting"]["harness_integrity_failure_slots"]
            or population["accounting"]["generated_harness_integrity_failure_truth"]):
        raise ValueError("Harness-integrity failures require a global STOP, not a recovered collection seal")
    indexed = {}
    allowed_ids = {capture_identity(seed, boundary, assignment): boundary
        for seed in accounting.SOURCES for boundary in accounting.BOUNDARIES
        for assignment in ("source", *accounting.ASSIGNMENTS)}
    for capture in captures:
        aid = capture["annotation_id"]
        if aid in indexed:
            raise ValueError("Duplicate available native capture identity")
        if allowed_ids.get(aid) != capture["boundary"] or Path(capture["image"]["path"]).stem != aid:
            raise ValueError("Opaque capture identity or boundary disagrees with the frozen collection recipe")
        common.native_verify(capture["image"])
        indexed[aid] = capture
    for row in population["records"]:
        if row["generation_status"] != "generated":
            continue
        for assignment, image in ((row["assignment"], row["native_rgb"]), ("source", row["source_native_rgb"])):
            aid = capture_identity(row["seed"], row["boundary"], assignment)
            if indexed.get(aid) != {"annotation_id": aid, "boundary": row["boundary"], "image": image}:
                raise ValueError("Physical/source image does not match the exact blinded capture record")
        if row["annotation_id"] != capture_identity(row["seed"], row["boundary"], row["assignment"]):
            raise ValueError("Matched-state opaque identity changed")
    expected_images = {common.relative(path) for directory in (OLD / "physical_states" / "native_rgb", NEW / "physical_states")
        for path in directory.rglob("*.png") if not path.name.startswith(".")}
    if expected_images != {capture["image"]["path"] for capture in captures}:
        raise ValueError("Blinded capture manifest does not cover every published native PNG exactly")
    return {"population": population, "slot_provenance": slots, "source_statuses": sources,
        "captures": [indexed[key] for key in sorted(indexed)], "preserved": preserved}


def annotation_documents():
    paths = [OLD / "observability_work" / f"annotations_batch_{number:03d}.json" for number in range(1, 10)]
    paths += sorted((NEW / "observability_work").glob("annotations_batch_*.json"))
    result = []
    for path in paths:
        document = read(path)
        source_document = reference(path)
        if any(document.get(flag) is not False for flag in accounting.VISIBILITY_FLAGS):
            raise ValueError("All annotation visibility flags must remain literal false")
        for row in document["records"]:
            for field in ("visible_fault_cue", "target_structure_visibility", "image_grounded_rationale", "hidden_predicate_flags", "annotator_type"):
                if field not in row:
                    raise ValueError("Frozen annotation field missing")
        if path.is_relative_to(NEW):
            number = path.stem.removeprefix("annotations_batch_")
            if len(number) != 3 or not number.isdigit():
                raise ValueError("New annotation batches must match an explicit opaque-view mapping")
            mapping_path = NEW / "operations" / f"blind_mapping_batch_{number}.json"
            mapping = read(mapping_path)
            manifest_path = NEW / "observability_work" / f"manifest_batch_{number}.json"
            if (mapping.get("schema_version") != "mise.useful-veto.blind-image-aliases.v1"
                    or mapping.get("private_not_for_annotators") is not True
                    or mapping.get("model_inference_calls") != 0
                    or mapping.get("manifest") != reference(manifest_path)):
                raise ValueError("Opaque-view mapping is not bound to the supplied blinded batch")
            mapped = {row["annotation_id"]: row for row in mapping["records"]}
            presented = {row["annotation_id"]: row for row in read(manifest_path)["records"]}
            aids = [row["annotation_id"] for row in document["records"]]
            if (len(mapped) != len(mapping["records"]) or len(presented) != len(read(manifest_path)["records"])
                    or len(set(aids)) != len(aids) or set(aids) != set(mapped) or set(aids) != set(presented)):
                raise ValueError("Annotation population does not exactly match its opaque-view batch")
            projected = deepcopy(document)
            for row in projected["records"]:
                alias = mapped[row["annotation_id"]]
                image, original_image = alias["presented_image"], alias["original_image"]
                if (row["boundary"] != alias["boundary"] or row["image"] != image
                        or presented[row["annotation_id"]] != {"annotation_id": row["annotation_id"], "boundary": row["boundary"], "image": image}
                        or {key: value for key, value in image.items() if key != "path"} != {key: value for key, value in original_image.items() if key != "path"}
                        or image["path"] != common.relative(NEW / "observability_work/native_rgb" / f"{row['annotation_id']}.png")):
                    raise ValueError("Blind-view projection may change only an exact byte/pixel-identical image path")
                common.native_verify(image)
                common.native_verify(original_image)
                row["presented_image"] = deepcopy(image)
                row["image"] = deepcopy(original_image)
                row["metadata_projection"] = {"kind": "byte_identical_opaque_path_alias", "mapping": reference(mapping_path),
                    "original_annotation_document": source_document, "judgments_changed": False}
            document = projected
        result.append({"artifact": source_document, "document": document})
    if sum(len(item["document"]["records"]) for item in result[:9]) != 140:
        raise ValueError("Original140 blinded annotations changed population")
    return result


def evidence_inventory(captures):
    paths = {path for path in OLD.rglob("*") if path.is_file()}
    for directory in (NEW / "physical_states", NEW / "observability_work"):
        paths.update(path for path in directory.rglob("*") if path.is_file())
    paths.update((NEW / "operations").glob("blind_mapping_batch_*.json"))
    paths.add(PRESERVATION)
    pixels = {row["image"]["path"]: row["image"]["pixel_sha256"] for row in captures}
    inventory = []
    for path in sorted(paths):
        entry = {**reference(path), "size_bytes": path.stat().st_size}
        if entry["path"] in pixels:
            entry["pixel_sha256"] = pixels[entry["path"]]
        inventory.append(entry)
    return inventory


def diagnostic_payloads(files):
    entries = []
    for seed in accounting.RESUMED_SOURCES:
        directory = NEW / "physical_states" / f"source_{seed}"
        for boundary in accounting.BOUNDARIES:
            path = directory / f"source_boundary_{boundary}.snapshot.pkl.gz"
            if not path.exists():
                continue
            metadata_path = directory / f"source_boundary_{boundary}.snapshot.json"
            metadata = read(metadata_path)
            expected = {**reference(path), "bytes": path.stat().st_size}
            if (any(metadata.get(key) != value for key, value in expected.items())
                    or metadata.get("purpose") != "diagnostic_provenance_only"
                    or metadata.get("replay_authorized") is not False or metadata.get("payload_git_archival") is not False
                    or metadata.get("durable_before_branches") is not True
                    or files.get(common.relative(path)) != expected["sha256"]
                    or files.get(common.relative(metadata_path)) != common.sha256(metadata_path)):
                raise ValueError("Diagnostic local-only snapshot declaration is not exactly supported")
            entries.append(expected)
    return entries


def run(operation, amendment=AMENDMENT, protocol=PROTOCOL, *, acknowledged=False):
    if operation not in {"prepare-blind", "seal"}:
        raise ValueError("Unknown reconciliation operation")
    targets = [NEW / "blinded_observability_manifest.json"] if operation == "prepare-blind" else [NEW / name for name in OUTPUT_NAMES]
    if any(path.exists() or path.is_symlink() for path in targets):
        raise FileExistsError("Reconciliation outputs must be new; no overwrite or implicit retry")
    guard = common.validate_authority(amendment, protocol, mode="study", seed=11025, acknowledged=acknowledged)
    amendment_ref, protocol_ref = reference(amendment), reference(protocol)
    if (amendment_ref != guard["provenance"]["amendment"]
            or protocol_ref["sha256"] != guard["provenance"]["protocol_sha256"]):
        raise ValueError("Authority document changed after the pre-read guard")
    bundle = collect_evidence()
    blind = {"schema_version": "mise.useful-veto.blinded-observability.v1",
        "purpose": "Canonical original-image references for reconciliation/inference only; this manifest was not supplied to annotators",
        "actual_blinded_review_inputs": "observability_work/manifest_batch_*.json use byte-identical opaque-path views with private mappings",
        "records": bundle["captures"]}
    blind_path = NEW / "blinded_observability_manifest.json"
    if operation == "prepare-blind":
        common.verify_bindings({item["path"]: item["sha256"] for item in (amendment_ref, protocol_ref)})
        common.verify_no_predictions()
        common.atomic_write(blind_path, blind)
        return {"output": reference(blind_path), "native_rgb_count": len(blind["records"])}
    if read(blind_path) != blind:
        raise ValueError("Prepared blinded manifest differs from reconciled immutable captures")
    packaged = annotation_documents()
    records = [deepcopy(row) for item in packaged for row in item["document"]["records"]]
    combined_annotations = {"schema_version": "mise.useful-veto.recovered-blinded-observability.v1",
        **{flag: False for flag in accounting.VISIBILITY_FLAGS},
        "annotator_limitation": "AI-assisted blinded visual inspection; not independent human ratings",
        "original_annotations_changed": False, "records": sorted(records, key=lambda row: row["annotation_id"]),
        "new_annotation_projection": "Only new opaque-view image paths are projected to canonical original-image references; presented_image and mapping/source-document provenance are retained. All original annotation files and all judgments remain unchanged. The original140 records are copied without projection.",
        "source_documents": [item["artifact"] for item in packaged]}
    inventory = evidence_inventory(bundle["captures"])
    links = accounting.reconcile_artifact_links(bundle["population"], bundle["slot_provenance"], bundle["captures"],
        packaged, inventory, bundle["source_statuses"])
    protocol_document = yaml.safe_load(Path(protocol).read_text())
    manifest = {"schema_version": original.SCHEMA, "source_seeds": list(accounting.SOURCES),
        "model_panels": {name: list(ids) for name, ids in original.PANELS.items()},
        "models": protocol_document["model_registry"], "protocol": protocol_ref}
    # Only frozen validation, with empty predictions; no scoring/bootstrap/inference.
    _, _, normalization = normalize_recovered_records(bundle["population"], combined_annotations, {"records": {}}, manifest)
    annotation_by_id = {row["annotation_id"]: item["artifact"]
        for item in packaged for row in item["document"]["records"]}
    slot_annotations = []
    for row in bundle["population"]["records"]:
        item = {key: row[key] for key in ("seed", "boundary", "assignment")}
        if row["generation_status"] == "generated":
            item.update(status="observed_blinded_annotation", annotation_id=row["annotation_id"],
                annotation_document=annotation_by_id[row["annotation_id"]])
        else:
            item.update(status="not_available_technical_interruption" if row["generation_status"] == accounting.TECHNICAL_MISSING
                else "not_applicable_no_generated_image", generation_status=row["generation_status"])
        slot_annotations.append(item)
    population = {**bundle["population"], "source_statuses": bundle["source_statuses"],
        "slot_provenance": bundle["slot_provenance"], "artifact_link_audit": links,
        "normalization_without_predictions": normalization, "model_inference_calls": 0,
        "continuations_joined_only_in_combined_copy": True,
        "blinded_observability": {"status": "complete", "native_capture_annotation_count": len(records),
            "source_documents": [item["artifact"] for item in packaged], "assigned_slot_statuses": slot_annotations},
        "operational_amendment": amendment_ref, "original_protocol": protocol_ref,
        "preservation_manifest": reference(PRESERVATION), "guard_provenance": guard["provenance"]}
    files = {entry["path"]: entry["sha256"] for entry in inventory}
    files[common.relative(blind_path)] = common.sha256(blind_path)
    local_payloads = diagnostic_payloads(files)
    # Recheck existing evidence immediately before new publication.
    common.verify_bindings(files)
    common.verify_bindings({item["path"]: item["sha256"] for item in (amendment_ref, protocol_ref)})
    common.verify_no_predictions()
    annotations_path = NEW / "combined_annotations.json"
    population_path = NEW / "combined_manifest.json"
    common.atomic_write(annotations_path, combined_annotations)
    common.atomic_write(population_path, population)
    files.update({common.relative(path): common.sha256(path) for path in (annotations_path, population_path)})
    seal_path = NEW / "physical_collection_seal.json"
    seal = {"schema_version": "mise.useful-veto.recovered-physical-collection-seal.v1", "status": "sealed_before_model_inference",
        "protocol_sha256": protocol_ref["sha256"], "amendment": amendment_ref,
        "source_clusters": 50, "assigned_state_slots": 200, "model_inference_calls": 0,
        "study": reference(population_path), "blind_manifest": reference(blind_path),
        "annotations": reference(annotations_path), "accounting": population["accounting"],
        "native_rgb_count": len(bundle["captures"]), "files": dict(sorted(files.items())),
        "local_only_diagnostic_payloads": local_payloads,
        "local_snapshot_archive_limitation": "Declared opaque diagnostic snapshot bytes are durable local evidence and hash-bound here, but excluded from Git payload archival. Git alone cannot reconstruct those snapshots. All metadata, RGB, truth/state and continuation records must be committed before inference; replay is not authorized.",
        "single_uninterrupted_execution": False, "commit_and_push_required_before_learned_inference": True}
    common.atomic_write(seal_path, seal)
    observed = {"status": "sealed_before_model_inference", "physical_collection_seal_sha256": common.sha256(seal_path),
        "annotations": reference(annotations_path), "annotation_count": len(records),
        "protocol_sha256": protocol_ref["sha256"], "amendment": amendment_ref,
        "annotator_limitation": "AI-assisted blinded visual inspection; not an independent human inter-rater study"}
    common.atomic_write(NEW / "observability_seal.json", observed)
    return {"physical_collection_seal": reference(seal_path), "accounting": population["accounting"],
        "annotation_count": len(records), "model_inference_calls": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare-blind", "seal"))
    parser.add_argument("--amendment", type=Path, default=AMENDMENT)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--acknowledge-authorized-reconciliation", action="store_true")
    args = parser.parse_args(argv)
    print(json.dumps(run(args.operation, args.amendment, args.protocol, acknowledged=args.acknowledge_authorized_reconciliation), sort_keys=True))


if __name__ == "__main__":
    main()
