"""Publish byte-identical opaque-path views, never source identities or truth.

Only resolved post-exit source directories are eligible. The private mapping is
not supplied to annotators. No image is decoded for interpretation, transformed,
resampled, or overwritten; pixel decoding only verifies the frozen native RGB.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import reconcile_useful_veto_recovery as reconcile
import useful_veto_recovery_common as common

ROOT = Path(__file__).resolve().parents[1]
NEW = ROOT / "artifacts/research/reviewer_useful_veto_recovery_v1"
AMENDMENT = ROOT / "eval/research/useful_veto_execution_recovery_amendment_v1.yaml"
PROTOCOL = ROOT / "eval/research/useful_veto_protocol_final.yaml"


def resolved_captures(seed):
    directory = NEW / "physical_states" / f"source_{seed}"
    complete, interrupted = directory / "completion.json", directory / "technical_interruption.json"
    if complete.exists() == interrupted.exists():
        raise ValueError("Exactly one resolved parent post-exit disposition is required")
    if interrupted.exists():
        reconcile.interrupted_source(directory, seed)
        return reconcile.partial_captures(directory, seed), reconcile.reference(interrupted)
    # Inspect only lifecycle/candidate capture metadata; never parse state or
    # continuation children, and never expose candidate records to annotators.
    marker = reconcile.read(complete)
    if (marker.get("seed") != seed or marker.get("mode") != "study" or marker.get("status") != "complete"
            or type(marker.get("worker_exit_code")) is not int or marker["worker_exit_code"] != 0 or marker.get("worker_absent_after_wait") is not True
            or marker.get("finalized_after_worker_exit") is not True or marker.get("model_inference_calls") != 0
            or marker.get("memory_validation", {}).get("passed") is not True):
        raise ValueError("Invalid completed-source lifecycle provenance")
    candidate_path = directory / "candidate_manifest.json"
    reference = reconcile.reference(candidate_path)
    if marker.get("candidate_manifest") != reference or marker.get("files", {}).get(reference["path"]) != reference["sha256"]:
        raise ValueError("Candidate manifest differs from its parent post-exit binding")
    candidate = reconcile.read(candidate_path)
    if candidate.get("seed") != seed or candidate.get("mode") != "study" or candidate.get("model_inference_calls") != 0:
        raise ValueError("Candidate identity or zero-inference contract changed")
    captures = deepcopy(candidate["blinded_records"])
    for capture in captures:
        if (marker["files"].get(capture["image"]["path"]) != capture["image"]["sha256"]
                or candidate["files"].get(capture["image"]["path"]) != capture["image"]["sha256"]):
            raise ValueError("Native capture is not bound by the completed candidate")
    return captures, reference


def prepare(seeds, batch, amendment=AMENDMENT, protocol=PROTOCOL, *, acknowledged=False):
    seeds = list(seeds)
    if (not seeds or any(type(seed) is not int or seed not in reconcile.accounting.RESUMED_SOURCES for seed in seeds)
            or len(seeds) != len(set(seeds)) or type(batch) is not int or not 1 <= batch <= 999):
        raise ValueError("Unique explicit resumed sources and an integer batch001..999 are required")
    manifest_path = NEW / "observability_work" / f"manifest_batch_{batch:03d}.json"
    mapping_path = NEW / "operations" / f"blind_mapping_batch_{batch:03d}.json"
    if any(path.exists() or path.is_symlink() for path in (manifest_path, mapping_path)):
        raise FileExistsError("Blind batch IDs are exclusive; no overwrite or retry")
    guard = common.validate_authority(amendment, protocol, mode="study", seed=seeds[0], acknowledged=acknowledged)
    for previous in sorted((NEW / "operations").glob("blind_mapping_batch_*.json")):
        if set(reconcile.read(previous).get("source_seeds", [])) & set(seeds):
            raise FileExistsError("A resolved source was already assigned to a blind batch")
    captures, sources, seen = [], [], set()
    for seed in seeds:
        rows, provenance = resolved_captures(seed)
        sources.append({"seed": seed, "post_exit_evidence": provenance})
        allowed = {reconcile.capture_identity(seed, boundary, assignment): boundary
            for boundary in reconcile.accounting.BOUNDARIES for assignment in ("source", *reconcile.accounting.ASSIGNMENTS)}
        for row in rows:
            aid = row["annotation_id"]
            source = ROOT / row["image"]["path"]
            expected = NEW / "physical_states" / f"source_{seed}" / "native_rgb" / f"{aid}.png"
            if aid in seen or allowed.get(aid) != row["boundary"] or source != expected:
                raise ValueError("Duplicate or changed opaque capture identity/boundary/path")
            seen.add(aid)
            common.native_verify(row["image"])
            presented_path = NEW / "observability_work" / "native_rgb" / f"{aid}.png"
            if presented_path.exists() or presented_path.is_symlink():
                raise FileExistsError("Native capture already has a published blind view; do not duplicate annotations")
            captures.append((row, presented_path))
    records, mappings = [], []
    # All collisions and source bindings have been checked before any output.
    for row, presented_path in captures:
        payload = (ROOT / row["image"]["path"]).read_bytes()
        if hashlib.sha256(payload).hexdigest() != row["image"]["sha256"]:
            raise ValueError("Original native image changed before opaque-path publication")
        common.atomic_write(presented_path, payload)
        presented = {**row["image"], "path": common.relative(presented_path)}
        common.native_verify(presented)
        records.append({"annotation_id": row["annotation_id"], "boundary": row["boundary"], "image": presented})
        mappings.append({"annotation_id": row["annotation_id"], "boundary": row["boundary"],
            "original_image": row["image"], "presented_image": presented})
    common.verify_no_predictions()
    manifest = {"schema_version": "mise.useful-veto.blinded-observability.v1",
        "blinding": "Opaque ID, boundary and native RGB only; paths contain no source IDs, assignments, truth, predictions or downstream outcomes",
        "records": sorted(records, key=lambda row: row["annotation_id"])}
    manifest_ref = {"path": common.relative(manifest_path), "sha256": hashlib.sha256(common.json_bytes(manifest) + b"\n").hexdigest()}
    common.verify_bindings({guard["provenance"]["amendment"]["path"]: guard["provenance"]["amendment"]["sha256"],
        common.relative(protocol): guard["provenance"]["protocol_sha256"]})
    common.atomic_write(mapping_path, {"schema_version": "mise.useful-veto.blind-image-aliases.v1", "private_not_for_annotators": True,
        "batch": batch, "source_seeds": seeds, "source_provenance": sources,
        "manifest": manifest_ref, "records": sorted(mappings, key=lambda row: row["annotation_id"]),
        "image_operations": "byte-identical file copy only; no resizing, cropping, re-encoding or pixel changes",
        "guard_provenance": guard["provenance"], "model_inference_calls": 0})
    common.atomic_write(manifest_path, manifest)  # Public batch only after durable private mapping.
    return {"blinded_manifest": manifest_ref, "native_capture_count": len(records)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--amendment", type=Path, default=AMENDMENT)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--acknowledge-authorized-blind-preparation", action="store_true")
    args = parser.parse_args(argv)
    print(json.dumps(prepare(args.seeds, args.batch, args.amendment, args.protocol,
        acknowledged=args.acknowledge_authorized_blind_preparation), sort_keys=True))


if __name__ == "__main__":
    main()
