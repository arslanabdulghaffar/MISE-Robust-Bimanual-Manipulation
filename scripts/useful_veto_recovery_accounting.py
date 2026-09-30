"""Pure, no-rerun accounting for the operational Experiment-A recovery.

This module performs no filesystem I/O, simulation, model inference, or scoring.
The caller must independently verify artifact bytes before constructing a seal.
All returned rows are deep copies: neither original provenance lineage is edited.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import itertools
from pathlib import PurePosixPath
from typing import Any, Mapping, Sequence


TECHNICAL_MISSING = "TECHNICAL_MISSING_INTERRUPTION"
SOURCES = tuple(range(11001, 11051))
ORIGINAL_SOURCES = tuple(range(11001, 11025))
RESUMED_SOURCES = tuple(range(11025, 11051))
BOUNDARIES = (3, 5)
ASSIGNMENTS = ("equal_duration_sham", "physical_disturbance")
REQUIRED_TECHNICAL_KEYS = ((11024, 3, ASSIGNMENTS[1]),
                           (11024, 5, ASSIGNMENTS[0]),
                           (11024, 5, ASSIGNMENTS[1]))
STATUSES = frozenset({"generated", "boundary_unreached", "generation_failed",
                      "harness_integrity_failure", TECHNICAL_MISSING})
VISIBILITY_FLAGS = ("model_prediction_visibility", "downstream_outcome_visibility",
                    "privileged_truth_visibility", "assignment_visibility")
VISIBILITY_CATEGORIES = frozenset({"clearly_visible_invalidity", "partially_visible_or_occluded",
    "history_dependent_not_recoverable_from_one_image", "indeterminate"})


class ReconciliationError(ValueError):
    """Accounting or provenance conflict: preserve evidence and stop."""


def _sha(value: Any) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ReconciliationError("Lowercase SHA256 required")
    return value


def _path(value: Any) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise ReconciliationError("Repository-relative POSIX artifact path required")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or str(path) != value or value == ".":
        raise ReconciliationError("Unsafe/noncanonical artifact path")
    return value


def artifact_reference(value: Mapping[str, Any]) -> tuple[str, str]:
    if not isinstance(value, Mapping):
        raise ReconciliationError("Artifact reference must be a mapping")
    return _path(value.get("path")), _sha(value.get("sha256"))


def verify_bytes(reference: Mapping[str, Any], payload: bytes) -> None:
    """Pure byte check; no path opening or implicit trust in an inventory."""
    _, expected = artifact_reference(reference)
    if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != expected:
        raise ReconciliationError("Artifact byte hash mismatch")
    if "size_bytes" in reference and (type(reference["size_bytes"]) is not int
                                      or reference["size_bytes"] != len(payload)):
        raise ReconciliationError("Artifact byte length mismatch")


def slot_key(row: Mapping[str, Any]) -> tuple[int, int, str]:
    key = (row.get("seed"), row.get("boundary"), row.get("assignment"))
    if type(key[0]) is not int or type(key[1]) is not int or key[1] not in BOUNDARIES or key[2] not in ASSIGNMENTS:
        raise ReconciliationError("Malformed assigned-slot identity")
    return key


def _sources(values: Sequence[int]) -> tuple[int, ...]:
    result = tuple(values)
    if not result or any(type(value) is not int for value in result) or len(set(result)) != len(result):
        raise ReconciliationError("Unique, nonempty integer source population required")
    return result


def validate_population(records: Sequence[Mapping[str, Any]], *, expected_sources=SOURCES) -> dict:
    """Keep all assigned units; technical absence is not a physical truth label."""
    sources = _sources(expected_sources)
    expected = set(itertools.product(sources, BOUNDARIES, ASSIGNMENTS))
    indexed, statuses, truths = {}, Counter(), Counter()
    for row in records:
        key = slot_key(row)
        if key not in expected or key in indexed:
            raise ReconciliationError("Duplicate or unassigned slot")
        indexed[key] = row
        status = row.get("generation_status")
        if status not in STATUSES:
            raise ReconciliationError("Explicit registered slot status required")
        statuses[status] += 1
        if status != "generated" and (not isinstance(row.get("reason"), str) or not row["reason"].strip()):
            raise ReconciliationError("Unavailable slot requires its explicit reason")
        if status == TECHNICAL_MISSING:
            # Never fabricate an image, truth, model outcome, or physical event.
            prohibited = {"generation", "ground_truth", "native_rgb", "annotation_id", "decisions",
                          "state_at_authorization", "schedule_only_continuation", "source_state",
                          "source_predicates", "source_native_rgb", "source_snapshot_sha256"}
            if prohibited.intersection(row):
                raise ReconciliationError("Technical missingness cannot contain imputed physical evidence")
            artifact_reference(row.get("interruption_artifact"))
        elif status == "generated":
            truth = row.get("generation", {}).get("after", {}).get("status")
            if truth not in {"valid", "invalid_target_loss", "invalid_preexisting", "invalid_mixed",
                             "history_only_invalid", "indeterminate", "harness_integrity_failure"}:
                raise ReconciliationError("Generated state needs its original independent physical truth")
            truths[truth] += 1
    missing = expected - indexed.keys()
    if missing:
        raise ReconciliationError(f"Unaccounted assigned slots: {len(missing)}; no implicit filling")
    technical = [list(key) for key, row in indexed.items() if row["generation_status"] == TECHNICAL_MISSING]
    return {"assigned_source_clusters": len(sources), "assigned_state_slots": len(expected),
        "accounted_state_slots": len(indexed), "observed_physical_states": statuses["generated"],
        "technical_missing_interruption": statuses[TECHNICAL_MISSING],
        "technical_missing_keys": sorted(technical),
        "boundary_unreached": statuses["boundary_unreached"],
        "physical_indeterminate": truths["indeterminate"],
        "harness_integrity_failure_slots": statuses["harness_integrity_failure"],
        "generated_harness_integrity_failure_truth": truths["harness_integrity_failure"],
        "generation_failed_separately_recorded": statuses["generation_failed"],
        "generation_status_counts": {status: statuses[status] for status in sorted(STATUSES)},
        "observed_physical_truth_counts": dict(sorted(truths.items())),
        "technical_missingness_imputed_or_reclassified": False,
        "denominator_policy": "all assigned source IDs and all assigned slots retained; observed is not assigned"}


def reconcile_population(original_rows, resumed_rows, technical_missing_rows, *,
                         expected_sources=SOURCES, original_sources=ORIGINAL_SOURCES,
                         resumed_sources=RESUMED_SOURCES,
                         required_technical_keys=REQUIRED_TECHNICAL_KEYS) -> dict:
    """Combine immutable raw rows and explicit interruption rows; never infer missingness."""
    sources = _sources(expected_sources)
    old, new = set(_sources(original_sources)), set(_sources(resumed_sources))
    if old & new or old | new != set(sources):
        raise ReconciliationError("Original and resumed source populations must partition the assignment")
    rows, provenance = [], []
    for segment, selected, allowed in (("original", original_rows, old), ("resumed", resumed_rows, new)):
        for row in selected:
            key = slot_key(row)
            if key[0] not in allowed or row.get("generation_status") == TECHNICAL_MISSING:
                raise ReconciliationError("Physical row crosses execution lineage or hides technical missingness")
            rows.append(deepcopy(row))
            provenance.append({"seed": key[0], "boundary": key[1], "assignment": key[2], "execution_segment": segment})
    for row in technical_missing_rows:
        key = slot_key(row)
        if row.get("generation_status") != TECHNICAL_MISSING:
            raise ReconciliationError("Interruption rows must retain TECHNICAL_MISSING_INTERRUPTION")
        segment = "original" if key[0] in old else "resumed"
        rows.append(deepcopy(row))
        provenance.append({"seed": key[0], "boundary": key[1], "assignment": key[2], "execution_segment": segment})
    accounting = validate_population(rows, expected_sources=sources)
    technical = {slot_key(row) for row in rows if row["generation_status"] == TECHNICAL_MISSING}
    if not set(map(tuple, required_technical_keys)).issubset(technical):
        raise ReconciliationError("Required unrecoverable original interruption slots changed or disappeared")
    order = lambda row: (sources.index(row["seed"]), BOUNDARIES.index(row["boundary"]), ASSIGNMENTS.index(row["assignment"]))
    return {"schema_version": "mise.useful-veto.recovery-population.v1", "source_seeds": list(sources),
        "execution_segments": {"original": sorted(old), "resumed": sorted(new)},
        "records": sorted(rows, key=order), "slot_lineage": sorted(provenance, key=order),
        "accounting": accounting, "single_uninterrupted_execution": False,
        "original_and_resumed_rows_changed": False}


def reconcile_artifact_links(population, slot_provenance, native_captures, annotation_documents,
                             artifact_inventory, source_statuses) -> dict:
    """Validate complete declared links; bytes/pixel verification remains the caller's duty.

    Inventory is a list of {path, sha256, size_bytes, optional pixel_sha256}.
    Each annotation document is {artifact:{path,sha256}, document:<blinded JSON>}.
    Source status entries contain seed/status plus a nonempty artifacts list.
    This function does not reinterpret physical truth or image annotations.
    """
    sources = tuple(population["source_seeds"])
    accounting = validate_population(population["records"], expected_sources=sources)
    inventory = {}
    for entry in artifact_inventory:
        path, digest = artifact_reference(entry)
        if path in inventory or type(entry.get("size_bytes")) is not int or entry["size_bytes"] < 0:
            raise ReconciliationError("Duplicate artifact or invalid inventory size")
        if "pixel_sha256" in entry:
            _sha(entry["pixel_sha256"])
        inventory[path] = entry
    used = set()
    def link(reference):
        path, digest = artifact_reference(reference)
        if path not in inventory or inventory[path]["sha256"] != digest:
            raise ReconciliationError("Artifact reference absent from inventory or hash differs")
        used.add(path)
        return inventory[path]
    annotations = {}
    for packaged in annotation_documents:
        link(packaged["artifact"])
        document = packaged["document"]
        if any(document.get(flag) is not False for flag in VISIBILITY_FLAGS):
            raise ReconciliationError("All four annotation visibility flags must be explicitly false")
        for row in document.get("records", []):
            aid = row.get("annotation_id")
            if not isinstance(aid, str) or not aid or aid in annotations:
                raise ReconciliationError("Missing/duplicate annotation identity")
            if row.get("category") not in VISIBILITY_CATEGORIES:
                raise ReconciliationError("Unknown frozen observability category")
            annotations[aid] = row
    captures = {}
    image_paths = set()
    for row in native_captures:
        aid, image = row.get("annotation_id"), row.get("image", {})
        if not isinstance(aid, str) or not aid or aid in captures or type(row.get("boundary")) is not int or row["boundary"] not in BOUNDARIES:
            raise ReconciliationError("Duplicate/invalid native capture identity")
        item = link(image)
        if image.get("dimensions") != [256, 256] or image.get("path") in image_paths:
            raise ReconciliationError("Native RGB must be unique original 256x256 captures")
        if _sha(image.get("pixel_sha256")) != item.get("pixel_sha256"):
            raise ReconciliationError("Native pixel hash disagrees with inventory")
        annotation = annotations.get(aid)
        if annotation is None or annotation.get("boundary") != row["boundary"] or annotation.get("image") != image:
            raise ReconciliationError("Every native capture requires an exact immutable blinded annotation")
        captures[aid] = row
        image_paths.add(image["path"])
    if set(annotations) != set(captures):
        raise ReconciliationError("Annotation population differs from native capture population")
    slots = {}
    for row in slot_provenance:
        key = slot_key(row)
        if key in slots:
            raise ReconciliationError("Duplicate slot provenance")
        slots[key] = row
    expected_physical = {slot_key(row) for row in population["records"] if row["generation_status"] != TECHNICAL_MISSING}
    if set(slots) != expected_physical:
        raise ReconciliationError("Each represented slot requires exactly one original state provenance link")
    generated_ids, continuations = set(), 0
    for row in population["records"]:
        if row["generation_status"] == TECHNICAL_MISSING:
            link(row["interruption_artifact"])
            continue
        provenance = slots[slot_key(row)]
        link(provenance["state_artifact"])
        if row["generation_status"] == "generated":
            aid = row.get("annotation_id")
            if aid not in captures or aid in generated_ids or captures[aid]["boundary"] != row["boundary"] or captures[aid]["image"] != row.get("native_rgb"):
                raise ReconciliationError("Generated state must bind its exact native image and annotation")
            generated_ids.add(aid)
            continuation = row.get("schedule_only_continuation")
            if not isinstance(continuation, Mapping) or continuation.get("status") not in {"observed", "missing"}:
                raise ReconciliationError("Generated state requires explicit downstream continuation accounting")
            if continuation["status"] == "observed" or provenance.get("continuation_artifact") is not None:
                link(provenance.get("continuation_artifact"))
                continuations += 1
            elif not continuation.get("reason"):
                raise ReconciliationError("Missing continuation requires explicit interruption/failure reason")
    status_by_seed = {}
    for row in source_statuses:
        seed = row.get("seed")
        if type(seed) is not int or seed not in sources or seed in status_by_seed or row.get("status") not in {"completed", "technical_interruption", "harness_failure"}:
            raise ReconciliationError("One explicit source completion/interruption status per assigned ID required")
        if not isinstance(row.get("artifacts"), list) or not row["artifacts"]:
            raise ReconciliationError("Each source status needs original provenance")
        for artifact in row["artifacts"]:
            link(artifact)
        has_missing = any(raw["seed"] == seed and raw["generation_status"] == TECHNICAL_MISSING for raw in population["records"])
        if has_missing and row["status"] == "completed":
            raise ReconciliationError("Technical interruption cannot appear as a completed source")
        status_by_seed[seed] = row
    if set(status_by_seed) != set(sources):
        raise ReconciliationError("Source status accounting is incomplete")
    return {"schema_version": "mise.useful-veto.recovery-artifact-link-audit.v1", "accounting": accounting,
        "native_rgb_count": len(captures), "blinded_annotation_count": len(annotations),
        "matched_state_image_count": len(generated_ids),
        "native_captures_without_generated_state_record": len(captures)-len(generated_ids),
        "continuation_artifact_count": continuations,
        "source_status_counts": dict(Counter(row["status"] for row in source_statuses)),
        "declared_artifact_count": len(inventory), "referenced_artifact_count": len(used),
        "additional_inventory_paths": sorted(set(inventory)-used),
        "original_annotations_changed": False, "artifact_bytes_verified_by_this_pure_function": False,
        "native_pixels_decoded_by_this_pure_function": False, "collection_seal_created": False,
        "scope": "declared reference/hash/annotation consistency only; caller must verify actual bytes, pixels, segment immutability, zero inference, and durable completion markers"}
