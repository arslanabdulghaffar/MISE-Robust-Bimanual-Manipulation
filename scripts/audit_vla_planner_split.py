"""Read-only, reproducible trajectory and exact-image leakage audit for VLA v1.

This script never rebuilds or changes the dataset. Image identity is the SHA-256
of the stored JPEG bytes; it does not claim to detect perceptual near-duplicates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPLITS = ("train", "validation", "test")
DATA = ROOT / "data/vla_planner_v1"
SOURCE = ROOT / "data/full_task_v1"
OUTPUT = ROOT / "artifacts/research/vla_split_audit.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sorted_counter(values) -> dict[str, int]:
    return {str(key): count for key, count in sorted(Counter(values).items())}


def pairwise_overlap(sets: dict[str, set]) -> dict[str, list]:
    return {
        f"{first}_vs_{second}": sorted(sets[first] & sets[second])
        for i, first in enumerate(SPLITS)
        for second in SPLITS[i + 1 :]
    }


def audit(data_dir: Path, source_dir: Path) -> dict:
    data_dir = data_dir.resolve()
    source_dir = source_dir.resolve()
    records_path = data_dir / "records.jsonl"
    metadata_path = data_dir / "metadata.json"
    manifest_path = source_dir / "manifest.json"
    source_summary_path = source_dir / "summary.json"
    metadata = json.loads(metadata_path.read_text())
    source_manifest = json.loads(manifest_path.read_text())
    source_summary = json.loads(source_summary_path.read_text())
    records = [json.loads(line) for line in records_path.read_text().splitlines() if line.strip()]

    source_by_seed = {}
    planned_ids = {split: set() for split in SPLITS}
    for episode in source_manifest["episodes"]:
        seed = int(episode["seed"])
        split = episode["split"]
        if split not in SPLITS or seed in source_by_seed:
            raise ValueError(f"invalid or repeated source trajectory seed {seed}")
        source_by_seed[seed] = episode
        planned_ids[split].add(episode["episode_id"])

    by_split = {split: [] for split in SPLITS}
    paths = {split: set() for split in SPLITS}
    seeds = {split: set() for split in SPLITS}
    trajectories = {split: set() for split in SPLITS}
    rows_by_image = defaultdict(list)
    for row in records:
        split = row["split"]
        seed = int(row["seed"])
        if split not in SPLITS or seed not in source_by_seed:
            raise ValueError(f"unrecognized split or trajectory seed: {split}/{seed}")
        source_episode = source_by_seed[seed]
        if source_episode["split"] != split:
            raise ValueError(f"trajectory {seed} crosses source-manifest splits")
        image = row["image"]
        expected_image = f"images/{split}_{seed}_{int(row['frame']):05d}.jpg"
        if image != expected_image:
            raise ValueError(f"record image/trajectory mismatch: {image}")
        image_path = (data_dir / image).resolve()
        if not image_path.is_relative_to(data_dir) or not image_path.is_file():
            raise ValueError(f"missing or out-of-dataset image: {image}")
        if not (0 <= int(row["label"]) <= 6):
            raise ValueError(f"invalid class for {image}")
        kind, phase, label = row["kind"], int(row["source_phase"]), int(row["label"])
        if kind in ("full_task", "matching_skill"):
            if label != phase or not (1 <= phase <= 6):
                raise ValueError(f"incorrect phase label for {image}")
        elif kind == "blocked_skill":
            if label != 0 or int(row["requested_phase"]) == phase:
                raise ValueError(f"incorrect blocked label for {image}")
        else:
            raise ValueError(f"unknown command kind {kind}")
        by_split[split].append(row)
        paths[split].add(image)
        seeds[split].add(seed)
        trajectories[split].add(source_episode["episode_id"])
        rows_by_image[image].append(row)

    # Hash each distinct stored image once, despite its three command records.
    image_hash = {image: sha256(data_dir / image) for image in sorted(rows_by_image)}
    hashes = {split: {image_hash[image] for image in paths[split]} for split in SPLITS}
    path_command = {
        split: {(row["image"], row["command"]) for row in by_split[split]}
        for split in SPLITS
    }
    hash_command = {
        split: {(image_hash[row["image"]], row["command"]) for row in by_split[split]}
        for split in SPLITS
    }
    hash_paths = {split: defaultdict(list) for split in SPLITS}
    for split in SPLITS:
        for image in sorted(paths[split]):
            hash_paths[split][image_hash[image]].append(image)

    source_success = {split: set() for split in SPLITS}
    for result in source_summary["results"]:
        if result["success"]:
            source_success[result["split"]].add(result["episode_id"])

    split_detail = {}
    for split in SPLITS:
        rows = by_split[split]
        examples_by_seed = Counter(int(row["seed"]) for row in rows)
        images_by_seed = defaultdict(set)
        classes_by_seed = defaultdict(Counter)
        kind_by_seed = defaultdict(Counter)
        for row in rows:
            seed = int(row["seed"])
            images_by_seed[seed].add(row["image"])
            classes_by_seed[seed][str(row["label"])] += 1
            kind_by_seed[seed][row["kind"]] += 1
        command_variants = {
            image: len({row["command"] for row in rows_by_image[image]})
            for image in paths[split]
        }
        duplicate_hash_groups = {
            digest: grouped_paths
            for digest, grouped_paths in sorted(hash_paths[split].items())
            if len(grouped_paths) > 1
        }
        split_detail[split] = {
            "planned_trajectory_ids": sorted(planned_ids[split]),
            "successful_source_trajectory_ids": sorted(source_success[split]),
            "represented_trajectory_ids": sorted(trajectories[split]),
            "represented_seed_ids": sorted(seeds[split]),
            "planned_trajectory_count": len(planned_ids[split]),
            "successful_source_trajectory_count": len(source_success[split]),
            "represented_trajectory_count": len(trajectories[split]),
            "example_count": len(rows),
            "unique_image_paths": len(paths[split]),
            "unique_image_sha256": len(hashes[split]),
            "class_counts": sorted_counter(str(row["label"]) for row in rows),
            "kind_counts": sorted_counter(row["kind"] for row in rows),
            "examples_per_trajectory": {
                str(seed): examples_by_seed[seed] for seed in sorted(seeds[split])
            },
            "images_per_trajectory": {
                str(seed): len(images_by_seed[seed]) for seed in sorted(seeds[split])
            },
            "class_counts_per_trajectory": {
                str(seed): dict(sorted(classes_by_seed[seed].items()))
                for seed in sorted(seeds[split])
            },
            "kind_counts_per_trajectory": {
                str(seed): dict(sorted(kind_by_seed[seed].items()))
                for seed in sorted(seeds[split])
            },
            "command_variants_per_image_histogram": sorted_counter(command_variants.values()),
            "duplicate_image_hash_group_count": len(duplicate_hash_groups),
            "duplicate_image_hash_extra_paths": sum(
                len(group) - 1 for group in duplicate_hash_groups.values()
            ),
            "duplicate_image_hash_groups": duplicate_hash_groups,
        }

    path_overlap = pairwise_overlap(paths)
    trajectory_overlap = pairwise_overlap(trajectories)
    seed_overlap = pairwise_overlap(seeds)
    hash_overlap = pairwise_overlap(hashes)
    path_command_overlap = pairwise_overlap(path_command)
    hash_command_overlap = pairwise_overlap(hash_command)

    # Convert paired tuples to explicit JSON records, avoiding opaque string keys.
    path_command_overlap = {
        pair: [{"image": path, "command": command} for path, command in entries]
        for pair, entries in path_command_overlap.items()
    }
    hash_command_overlap = {
        pair: [{"sha256": digest, "command": command} for digest, command in entries]
        for pair, entries in hash_command_overlap.items()
    }
    global_classes = sorted_counter(str(row["label"]) for row in records)
    global_kinds = sorted_counter(row["kind"] for row in records)
    metadata_classes = {str(key): int(value) for key, value in metadata["class_counts"].items()}
    metadata_kinds = {str(key): int(value) for key, value in metadata["kind_counts"].items()}
    return {
        "schema_version": "mise.research.vla-split-audit.v1",
        "method": "read-only stored-JPEG SHA256 and manifest/record comparison",
        "limitations": [
            "Exact JPEG hashes do not detect perceptually near-identical images from distinct trajectories.",
            "Three command variants of one image are dependent examples, not three independent trajectories.",
        ],
        "inputs": {
            "records": str(records_path.relative_to(ROOT)),
            "records_sha256": sha256(records_path),
            "metadata": str(metadata_path.relative_to(ROOT)),
            "metadata_sha256": sha256(metadata_path),
            "source_manifest": str(manifest_path.relative_to(ROOT)),
            "source_manifest_sha256": sha256(manifest_path),
            "source_summary": str(source_summary_path.relative_to(ROOT)),
            "source_summary_sha256": sha256(source_summary_path),
        },
        "total_examples": len(records),
        "total_image_paths": len(rows_by_image),
        "total_unique_image_sha256": len(set(image_hash.values())),
        "metadata_matches_records": {
            "record_count": metadata["record_count"] == len(records),
            "image_count": metadata["image_count"] == len(rows_by_image),
            "split_counts": metadata["split_counts"] == {
                split: len(by_split[split]) for split in SPLITS
            },
            "class_counts": metadata_classes == global_classes,
            "kind_counts": metadata_kinds == global_kinds,
        },
        "metadata_global_class_counts": metadata_classes,
        "train_only_class_counts": split_detail["train"]["class_counts"],
        "splits": split_detail,
        "overlap": {
            "trajectory_ids": trajectory_overlap,
            "seed_ids": seed_overlap,
            "exact_image_paths": path_overlap,
            "exact_image_sha256": hash_overlap,
            "image_path_command_pairs": path_command_overlap,
            "image_sha256_command_pairs": hash_command_overlap,
        },
        "integrity_flags": {
            "trajectory_disjoint": not any(trajectory_overlap.values()),
            "seed_disjoint": not any(seed_overlap.values()),
            "image_path_disjoint": not any(path_overlap.values()),
            "exact_image_sha256_disjoint": not any(hash_overlap.values()),
            "image_command_pair_disjoint": not any(hash_command_overlap.values()),
            "represented_source_trajectories_successful": all(
                trajectories[split] <= source_success[split] for split in SPLITS
            ),
            "every_stored_image_referenced_three_times": all(
                len(rows) == 3 for rows in rows_by_image.values()
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    report = audit(args.data, args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {args.output}")
    print(json.dumps({
        "examples": report["total_examples"],
        "images": report["total_image_paths"],
        "sha256_images": report["total_unique_image_sha256"],
        "trajectories": {
            split: report["splits"][split]["represented_trajectory_count"]
            for split in SPLITS
        },
        "integrity_flags": report["integrity_flags"],
    }, indent=2))


if __name__ == "__main__":
    main()
