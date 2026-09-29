"""Audit a completed fresh VLA holdout against the untouched original dataset."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_fresh_holdout_protocol.yaml"
FRESH = ROOT / "data/vla_planner_fresh_holdout_v1"
SOURCE = ROOT / "data/full_task_vla_fresh_holdout_v1"
ORIGINAL = ROOT / "data/vla_planner_v1"
OUTPUT = ROOT / "artifacts/research/vla_fresh_holdout_audit.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_records(root: Path) -> list[dict]:
    return [json.loads(line) for line in (root / "records.jsonl").read_text().splitlines() if line.strip()]


def image_index(root: Path, records: list[dict]) -> dict[str, str]:
    paths = {row["image"] for row in records}
    index = {}
    for image in sorted(paths):
        path = (root / image).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f"missing or unsafe image path: {image}")
        index[image] = sha256(path)
    return index


def audit() -> dict:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "frozen_before_source_collection":
        raise ValueError("protocol status changed")
    source = json.loads((SOURCE / "summary.json").read_text())
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    if source["status"] != "complete" or source["planned_trajectories"] != 25 or len(source["results"]) != 25:
        raise ValueError("all 25 planned source trajectories must finish before audit")
    if source["protocol_sha256"] != sha256(PROTOCOL) or manifest["protocol_sha256"] != sha256(PROTOCOL):
        raise ValueError("source collection did not use frozen protocol")
    if [row["seed"] for row in source["results"]] != list(range(8001, 8026)):
        raise ValueError("source seed order or membership changed")
    source_ids = [row["episode_id"] for row in source["results"]]
    if len(source_ids) != len(set(source_ids)) or source_ids != [f"test-{seed}" for seed in range(8001, 8026)]:
        raise ValueError("source trajectory identifiers are not unique and frozen")
    if sha256(ORIGINAL / "records.jsonl") != protocol["transformation"]["original_records_sha256"]:
        raise ValueError("original VLA dataset changed")
    fresh = load_records(FRESH)
    old = load_records(ORIGINAL)
    metadata = json.loads((FRESH / "metadata.json").read_text())
    if any(row["split"] != "test" for row in fresh):
        raise ValueError("fresh examples must be kept in separate test-only dataset")
    if metadata["stride"] != 10 or metadata["record_count"] != len(fresh):
        raise ValueError("fresh builder metadata differs from frozen transformation")

    source_success = {row["seed"] for row in source["results"] if row["success"]}
    source_representable = {row["seed"] for row in source["results"]
                            if row["success"] and row["usable_frames_at_frozen_stride"] > 0}
    represented = {int(row["seed"]) for row in fresh}
    if represented != source_representable:
        raise ValueError("represented VLA trajectories disagree with successful usable source trajectories")
    fresh_index = image_index(FRESH, fresh)
    old_index = image_index(ORIGINAL, old)
    fresh_hashes = set(fresh_index.values())
    old_hashes = set(old_index.values())
    fresh_paths = set(fresh_index)
    old_paths = set(old_index)
    fresh_path_hashes = {hashlib.sha256(path.encode()).hexdigest() for path in fresh_paths}
    old_path_hashes = {hashlib.sha256(path.encode()).hexdigest() for path in old_paths}
    fresh_pairs = {(fresh_index[row["image"]], row["command"]) for row in fresh}
    old_pairs = {(old_index[row["image"]], row["command"]) for row in old}
    old_seeds = {int(row["seed"]) for row in old}
    overlap = {
        "trajectory_seed_ids": sorted(represented & old_seeds),
        "exact_image_paths": sorted(fresh_paths & old_paths),
        "exact_image_path_sha256": sorted(fresh_path_hashes & old_path_hashes),
        "exact_image_sha256": sorted(fresh_hashes & old_hashes),
        "image_sha256_command_pairs": [
            {"image_sha256": digest, "command": command}
            for digest, command in sorted(fresh_pairs & old_pairs)
        ],
    }
    rows_by_image = defaultdict(list)
    rows_by_seed = defaultdict(list)
    images_by_seed = defaultdict(set)
    hash_paths = defaultdict(list)
    for image, digest in fresh_index.items():
        hash_paths[digest].append(image)
    for row in fresh:
        image = row["image"]
        seed = int(row["seed"])
        if image != f"images/test_{seed}_{int(row['frame']):05d}.jpg":
            raise ValueError(f"fresh record/trajectory image mismatch: {image}")
        rows_by_image[image].append(row)
        rows_by_seed[seed].append(row)
        images_by_seed[seed].add(image)
    command_variants = Counter(len({row["command"] for row in rows}) for rows in rows_by_image.values())
    if any(len(rows) != 3 for rows in rows_by_image.values()) or command_variants != {3: len(rows_by_image)}:
        raise ValueError("fresh command variants differ from frozen three-per-image design")
    if any(len(images_by_seed[seed]) != next(row["usable_frames_at_frozen_stride"] for row in source["results"] if row["seed"] == seed)
           for seed in represented):
        raise ValueError("sampled fresh images differ from recorded usable-frame count")
    report = {
        "schema_version": "mise.research.vla-fresh-holdout-audit.v1",
        "protocol_sha256": sha256(PROTOCOL),
        "source_summary_sha256": sha256(SOURCE / "summary.json"),
        "fresh_records_sha256": sha256(FRESH / "records.jsonl"),
        "fresh_metadata_sha256": sha256(FRESH / "metadata.json"),
        "original_records_sha256": sha256(ORIGINAL / "records.jsonl"),
        "planned_trajectories": 25,
        "successful_source_trajectories": len(source_success),
        "failed_source_trajectories": 25 - len(source_success),
        "represented_holdout_trajectories": len(represented),
        "represented_seed_ids": sorted(represented),
        "source_outcomes": [{
            "seed": row["seed"], "trajectory_id": row["episode_id"],
            "success": row["success"], "failure": row["failure"],
            "recorded_observations": row["observations"],
            "usable_frames_at_frozen_stride": row["usable_frames_at_frozen_stride"],
            "represented_vla_examples": 3 * len(images_by_seed.get(row["seed"], set())),
            "source_wall_seconds": row["wall_seconds"],
        } for row in source["results"]],
        "fresh_examples": len(fresh),
        "fresh_unique_image_paths": len(fresh_index),
        "fresh_unique_image_sha256": len(fresh_hashes),
        "fresh_image_hash_manifest": [
            {"path": path, "path_sha256": hashlib.sha256(path.encode()).hexdigest(),
             "image_sha256": fresh_index[path]}
            for path in sorted(fresh_index)
        ],
        "fresh_duplicate_hash_groups": {digest: paths for digest, paths in sorted(hash_paths.items()) if len(paths) > 1},
        "fresh_class_counts": {str(k): v for k, v in sorted(Counter(row["label"] for row in fresh).items())},
        "fresh_kind_counts": dict(sorted(Counter(row["kind"] for row in fresh).items())),
        "fresh_command_variants_per_image_histogram": {str(k): v for k, v in sorted(command_variants.items())},
        "examples_per_trajectory": {str(seed): len(rows_by_seed[seed]) for seed in sorted(represented)},
        "images_per_trajectory": {str(seed): len(images_by_seed[seed]) for seed in sorted(represented)},
        "class_counts_per_trajectory": {
            str(seed): {str(k): v for k, v in sorted(Counter(row["label"] for row in rows_by_seed[seed]).items())}
            for seed in sorted(represented)
        },
        "original_examples": len(old),
        "original_unique_images": len(old_index),
        "overlap_with_original_all_splits": overlap,
        "exact_overlap_free": not any(overlap.values()),
        "limitation": "Exact JPEG hashes do not rule out perceptual near-duplicates from different trajectories.",
    }
    if not report["exact_overlap_free"]:
        raise ValueError("fresh holdout overlaps original data exactly; STOP before evaluation")
    return report


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUTPUT}")
    report = audit()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {OUTPUT}")
    print(json.dumps({key: report[key] for key in (
        "planned_trajectories", "successful_source_trajectories",
        "represented_holdout_trajectories", "fresh_examples",
        "fresh_unique_image_sha256", "exact_overlap_free",
    )}, indent=2))


if __name__ == "__main__":
    main()
