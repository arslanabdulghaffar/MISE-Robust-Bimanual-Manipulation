"""Read-only label/pixel audit for useful-veto commissioning; never loads a model.

The optional output pair is created exclusively, not overwritten. The mapping
uses the source trajectory's controller-phase annotation, NOT an independently
verified physical-validity label. No simulation or study-state input is accepted.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_KINDS = {"full_task", "matching_skill", "blocked_skill"}
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CANONICAL_TEXT = "Set the table."


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def group_records(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return one target per source-frame image and all semantic violations."""
    grouped = defaultdict(list)
    for number, record in enumerate(records, start=1):
        grouped[record["image"]].append((number, record))
    mapping, violations = [], []
    seed_splits = defaultdict(set)
    source_images = defaultdict(set)
    for image_path, entries in sorted(grouped.items()):
        rows = [entry[1] for entry in entries]
        phases = {int(row["source_phase"]) for row in rows}
        sources = {(row["split"], int(row["seed"]), int(row["frame"])) for row in rows}
        reasons = []
        if len(phases) != 1 or not phases <= set(range(1, 7)):
            reasons.append("same_image_conflicting_or_invalid_source_phases")
        if len(sources) != 1:
            reasons.append("same_image_multiple_source_frames")
        if len(rows) != 3 or {row["kind"] for row in rows} != EXPECTED_KINDS:
            reasons.append("not_one_each_original_triplet_kind")
        for row in rows:
            seed_splits[int(row["seed"])].add(row["split"])
            source_images[(row["split"], int(row["seed"]), int(row["frame"]))].add(image_path)
            expected = 0 if row["kind"] == "blocked_skill" else int(row["source_phase"])
            if int(row["label"]) != expected:
                reasons.append("multimodal_label_inconsistent_with_kind_and_phase")
            if row["kind"] == "blocked_skill" and int(row.get("requested_phase", -1)) not in (set(range(1, 7)) - {int(row["source_phase"])}):
                reasons.append("blocked_request_not_a_different_valid_phase")
        if reasons:
            violations.append({"image": image_path, "reasons": sorted(set(reasons))})
            continue
        split, seed, frame = next(iter(sources))
        phase = next(iter(phases))
        mapping.append({
            "unique_image": image_path,
            "source_trajectory": f"{split}-{seed}",
            "split": split,
            "source_seed": seed,
            "source_frame": frame,
            "physical_phase_label": phase,
            "physical_phase_semantics": "source_task.step_id_active_controller_phase_not_physical_validity",
            "all_original_command_variants": [row["command"] for row in rows],
            "all_original_multimodal_labels": [int(row["label"]) for row in rows],
            "all_original_kinds": [row["kind"] for row in rows],
            "original_record_line_numbers": [entry[0] for entry in entries],
            "chosen_image_only_target": phase,
        })
    for seed, splits in sorted(seed_splits.items()):
        if len(splits) != 1:
            violations.append({"seed": seed, "reasons": ["source_trajectory_split_leakage"], "splits": sorted(splits)})
    for source, images in sorted(source_images.items()):
        if len(images) != 1:
            violations.append({"source": source, "reasons": ["duplicate_source_frame_paths"], "images": sorted(images)})
    return mapping, violations


def pixel_identity_violations(mapping: list[dict], hash_key: str) -> tuple[list[dict], list[dict]]:
    """Identical pixels under different filenames are not independent images."""
    groups = defaultdict(list)
    for row in mapping:
        groups[row[hash_key]].append(row)
    repeated, violations = [], []
    for key, group in sorted(groups.items()):
        if len(group) < 2:
            continue
        entry = {"hash_kind": hash_key, "sha256": key,
                 "images": [row["unique_image"] for row in group],
                 "phases": sorted({row["chosen_image_only_target"] for row in group}),
                 "splits": sorted({row["split"] for row in group})}
        repeated.append(entry)
        if len(entry["phases"]) != 1:
            violations.append({**entry, "reasons": ["identical_pixels_conflicting_physical_phase_labels"]})
        if len(entry["splits"]) != 1:
            violations.append({**entry, "reasons": ["identical_pixels_across_splits"]})
    return repeated, violations


def canonical_text_control_decision(constant_phase: int, boundary: int, completed_ids: list[int]) -> bool:
    """The constant-text class enters the same two-route authorization rule.

    This pure algebraic fixture contains no fitted prediction. It demonstrates
    matched-state invariance, not efficacy or the class any model will predict.
    """
    if not 0 <= constant_phase <= 6:
        raise ValueError("Expected a frozen class in 0..6")
    if constant_phase == boundary:
        return True
    progress = max((value for value in completed_ids if value < 7), default=0)
    return progress > 0 and constant_phase == progress


def audit(dataset: Path, source: Path) -> tuple[dict, list[dict]]:
    records_path, metadata_path = dataset / "records.jsonl", dataset / "metadata.json"
    records_bytes = records_path.read_bytes()
    records = [json.loads(line) for line in records_bytes.decode().splitlines() if line]
    metadata = json.loads(metadata_path.read_text())
    manifest_path = source / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    mapping, violations = group_records(records)
    report = {
        "schema_version": "mise.useful-veto.comparator-label-audit.v1",
        "scope": "existing_training_dataset_only_no_model_inference_training_or_simulation",
        "status": "STOP_UNRESOLVED" if violations else "AUDITING",
        "training_authorized": False,
        "study_execution_authorized": False,
        "fit_seeds_proposed": list(FIT_SEEDS),
        "source_hashes": {
            "records.jsonl": digest(records_bytes),
            "metadata.json": digest(metadata_path.read_bytes()),
            "source_manifest.json": digest(manifest_bytes),
            "audit_script": digest(Path(__file__).read_bytes()),
        },
        "records": len(records), "unique_image_paths": len(mapping),
        "violations": violations,
    }
    if violations:
        return report, mapping
    by_episode = {spec["episode_id"]: spec for spec in manifest["episodes"]}
    trajectory_rows = defaultdict(list)
    for row in mapping:
        trajectory_rows[row["source_trajectory"]].append(row)
    episode_provenance = []
    for episode_id, group in sorted(trajectory_rows.items()):
        spec = by_episode[episode_id]
        path = source / "episodes" / f"{episode_id}.npz"
        meta_path = source / "episodes" / f"{episode_id}.json"
        meta_bytes = meta_path.read_bytes()
        episode_metadata = json.loads(meta_bytes)
        if episode_metadata["success"] is not True:
            violations.append({"episode": episode_id, "reasons": ["source_episode_not_successful"]})
        with zipfile.ZipFile(path) as archive:
            phase_bytes = archive.read("task.step_id.npy")
        phases = np.load(io.BytesIO(phase_bytes), allow_pickle=False)
        episode_provenance.append({
            "episode_id": episode_id,
            "source_npz": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "verified_member": "task.step_id.npy",
            "source_npz_member_sha256": digest(phase_bytes),
            "episode_metadata_sha256": digest(meta_bytes),
            "observations": len(phases), "sampled_images": len(group),
            "scope_note": "Member hash verifies labels; this is not a whole-archive byte hash or a source-RGB reconstruction audit.",
        })
        expected_frames = {frame for frame in range(0, len(phases), int(metadata["stride"])) if int(phases[frame]) in range(1, 7)}
        if {row["source_frame"] for row in group} != expected_frames:
            violations.append({"episode": episode_id, "reasons": ["sampled_frame_set_differs_from_original_builder"]})
        for row in group:
            if row["source_seed"] != spec["seed"] or row["split"] != spec["split"]:
                violations.append({"image": row["unique_image"], "reasons": ["source_manifest_split_or_seed_mismatch"]})
            phase = int(phases[row["source_frame"]])
            if row["chosen_image_only_target"] != phase:
                violations.append({"image": row["unique_image"], "reasons": ["source_array_phase_mismatch"], "source_array_phase": phase})
    if violations:
        report["status"] = "STOP_UNRESOLVED"
        report["episode_provenance"] = episode_provenance
        return report, mapping
    for row in mapping:
        path = dataset / row["unique_image"]
        if not path.resolve().is_relative_to(dataset.resolve()):
            raise ValueError("Image path escaped dataset")
        raw = path.read_bytes()
        with Image.open(io.BytesIO(raw)) as opened:
            rgb = opened.convert("RGB")
            pixels = rgb.tobytes()
            model_rgb = rgb.resize((128, 128), Image.Resampling.BILINEAR)
        row["image_file_sha256"] = digest(raw)
        row["decoded_rgb_sha256"] = digest(str(rgb.size).encode() + b"\0" + pixels)
        row["model_input_rgb128_sha256"] = digest(model_rgb.tobytes())
        row["image_width"], row["image_height"] = rgb.size
    duplicate_groups = {}
    for key in ("decoded_rgb_sha256", "model_input_rgb128_sha256"):
        repeated, problems = pixel_identity_violations(mapping, key)
        duplicate_groups[key] = repeated
        violations.extend(problems)
    split_counts, phase_counts, trajectory_counts = {}, {}, {}
    for split in ("train", "validation", "test"):
        subset = [row for row in mapping if row["split"] == split]
        split_counts[split] = len(subset)
        phase_counts[split] = dict(sorted(Counter(str(row["chosen_image_only_target"]) for row in subset).items()))
        trajectory_counts[split] = len({row["source_trajectory"] for row in subset})
    if len(mapping) != int(metadata["image_count"]) or len(records) != int(metadata["record_count"]):
        violations.append({"reasons": ["metadata_total_mismatch"]})
    report.update({
        "status": "PASS_ONE_PHASE_PER_IMAGE" if not violations else "STOP_UNRESOLVED",
        "split_unique_images": split_counts,
        "split_source_trajectories": trajectory_counts,
        "split_phase_counts": phase_counts,
        "original_command_count": len({row["command"] for row in records}),
        "original_multimodal_ambiguous_triplets": sum(len(set(row["all_original_multimodal_labels"])) > 1 for row in mapping),
        "chosen_physical_phase_conflicts": sum("conflicting" in reason or "source_array_phase_mismatch" == reason for item in violations for reason in item["reasons"]),
        "identical_pixel_groups": duplicate_groups,
        "unique_decoded_pixel_images": len({row["decoded_rgb_sha256"] for row in mapping}),
        "unique_model_input_pixel_images": len({row["model_input_rgb128_sha256"] for row in mapping}),
        "episode_provenance": episode_provenance,
        "target_meaning": "Controller active-phase annotation 1..6; not independent physical completion, future next-skill truth or binary continuation validity.",
        "WAIT_policy": "Drop only the text-induced WAIT target; retain the underlying image once under source task.step_id.",
        "text_only_choice": "B_constant_canonical_text_runtime_negative_control_no_training_now",
        "canonical_command": CANONICAL_TEXT,
        "remaining_training_gate": "Explicit recipe freeze, separate training authorization, and independently tested training implementation required before five image-only fits.",
    })
    return report, mapping


def mapping_csv(mapping: list[dict]) -> str:
    output = io.StringIO(newline="")
    if not mapping:
        return ""
    writer = csv.DictWriter(output, fieldnames=list(mapping[0]))
    writer.writeheader()
    for row in mapping:
        writer.writerow({key: json.dumps(value, ensure_ascii=False, separators=(",", ":")) if isinstance(value, list) else value for key, value in row.items()})
    return output.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/vla_planner_v1")
    parser.add_argument("--source", type=Path, default=ROOT / "data/full_task_v1")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--mapping", type=Path)
    args = parser.parse_args()
    if (args.report is None) != (args.mapping is None):
        parser.error("Supply both --report and --mapping, or neither")
    for output in (args.report, args.mapping):
        if output is not None and output.exists():
            raise FileExistsError(f"Refusing to overwrite: {output}")
    report, mapping = audit(args.dataset, args.source)
    if report["status"] != "PASS_ONE_PHASE_PER_IMAGE":
        print(json.dumps(report, indent=2, allow_nan=False))
        return 2
    csv_text = mapping_csv(mapping)
    report["mapping_csv_sha256"] = digest(csv_text.encode())
    report["mapping_rows"] = len(mapping)
    if args.report is not None:
        for output in (args.report, args.mapping):
            output.parent.mkdir(parents=True, exist_ok=True)
        with args.mapping.open("x", newline="", encoding="utf-8") as handle:
            handle.write(csv_text)
        with args.report.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "episode_provenance"}, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
