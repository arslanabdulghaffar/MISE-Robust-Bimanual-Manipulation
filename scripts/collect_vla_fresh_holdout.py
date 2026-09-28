"""Collect the preregistered 25 fresh source episodes with the original collector.

Only orchestration, integrity checks, and resumable summaries live here. Each
physical episode is recorded by collect_full_task_data.collect_episode.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml

from collect_full_task_data import CAMERAS, COMMAND, collect_episode
from mise.telemetry import atomic_json, utc_now


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_fresh_holdout_protocol.yaml"
COLLECTOR = ROOT / "scripts/collect_full_task_data.py"
CONTROLLER = ROOT / "src/mise/full_task.py"
OUTPUT = ROOT / "data/full_task_vla_fresh_holdout_v1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_frozen() -> tuple[dict, list[dict]]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "frozen_before_source_collection":
        raise ValueError("fresh holdout protocol was not frozen")
    if sha256(COLLECTOR) != protocol["source_collection"]["collector_sha256"]:
        raise ValueError("original source collector changed")
    if sha256(CONTROLLER) != protocol["source_collection"]["controller_sha256"]:
        raise ValueError("frozen full-task controller changed")
    if protocol["source_collection"]["command"] != COMMAND or protocol["source_collection"]["cameras"] != list(CAMERAS):
        raise ValueError("collector command or cameras changed")
    population = protocol["population"]
    seeds = list(range(population["planned_seed_first"], population["planned_seed_last"] + 1))
    if seeds != list(range(8001, 8026)) or len(seeds) != population["planned_seed_count"]:
        raise ValueError("planned seed block changed")
    return protocol, [{"seed": seed, "split": "test", "episode_id": f"test-{seed}"} for seed in seeds]


def usable_frames(path: Path, stride: int) -> int:
    with np.load(path, allow_pickle=False) as bundle:
        phases = bundle["task.step_id"].astype(int)
    return int(np.count_nonzero(np.isin(phases[::stride], [1, 2, 3, 4, 5, 6])))


def make_summary(plan: list[dict], results: list[dict], started_at: str) -> dict:
    return {
        "schema_version": "mise.research.vla-fresh-source-collection.v1",
        "protocol_sha256": sha256(PROTOCOL),
        "status": "complete" if len(results) == len(plan) else "running",
        "started_at": started_at,
        "updated_at": utc_now(),
        "planned_trajectories": len(plan),
        "completed_trajectories": len(results),
        "successful_source_trajectories": sum(bool(row["success"]) for row in results),
        "failed_source_trajectories": sum(not row["success"] for row in results),
        "splits": {"test": {
            "episodes": len(results),
            "successes": sum(bool(row["success"]) for row in results),
        }},
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--max-new-episodes", type=int, default=None,
                        help="Bound this process invocation; does not alter the planned 25 seeds.")
    args = parser.parse_args()
    protocol, plan = load_frozen()
    if args.max_new_episodes is not None and args.max_new_episodes < 1:
        raise ValueError("--max-new-episodes must be positive")
    if args.validate_only:
        print("Frozen fresh holdout valid: 25 planned trajectories, no data collected")
        return

    output = ROOT / protocol["source_collection"]["source_output"]
    if output.resolve() != OUTPUT:
        raise ValueError("source output differs from frozen protocol")
    manifest_path = output / "manifest.json"
    summary_path = output / "summary.json"
    episode_dir = output / "episodes"
    if output.exists() and not args.resume:
        raise FileExistsError(f"{output} exists; use --resume only after checking its manifest")
    if not output.exists() and args.resume:
        raise FileNotFoundError(f"no source checkpoint at {output}")
    episode_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "schema_version": "mise.full-task-demonstrations.v1",
        "protocol_sha256": sha256(PROTOCOL),
        "command": COMMAND,
        "cameras": list(CAMERAS),
        "record_hz": protocol["source_collection"]["record_hz"],
        "control_hz": protocol["source_collection"]["control_hz"],
        "splits": {"train": 0, "validation": 0, "test": len(plan)},
        "episodes": plan,
        "split_policy": "Whole preregistered episodes assigned before collection.",
        "failure_policy": "Failed demonstrations retained; no seed replacement.",
    }
    if manifest_path.exists():
        if json.loads(manifest_path.read_text()) != manifest:
            raise ValueError("source manifest differs from frozen plan")
    else:
        atomic_json(manifest_path, manifest)

    prior = json.loads(summary_path.read_text()) if summary_path.exists() else None
    started_at = prior["started_at"] if prior else utc_now()
    results = []
    for spec in plan:
        metadata_path = episode_dir / f"{spec['episode_id']}.json"
        if not metadata_path.exists():
            break
        row = json.loads(metadata_path.read_text())
        if row["seed"] != spec["seed"] or row["split"] != "test" or row["episode_id"] != spec["episode_id"]:
            raise ValueError(f"existing source metadata mismatch for {spec['episode_id']}")
        if not (episode_dir / f"{spec['episode_id']}.npz").is_file():
            raise ValueError(f"existing source episode archive missing for {spec['episode_id']}")
        if "usable_frames_at_frozen_stride" not in row:
            row["usable_frames_at_frozen_stride"] = usable_frames(
                episode_dir / f"{spec['episode_id']}.npz",
                int(protocol["transformation"]["stride_recorded_observations"]),
            )
            atomic_json(metadata_path, row)
        results.append(row)
    if any((episode_dir / f"{spec['episode_id']}.json").exists() for spec in plan[len(results):]):
        raise ValueError("source checkpoint is not a seed-ordered prefix")
    atomic_json(summary_path, make_summary(plan, results, started_at))

    new_count = 0
    for spec in plan[len(results):]:
        if args.max_new_episodes is not None and new_count >= args.max_new_episodes:
            break
        npz_path = episode_dir / f"{spec['episode_id']}.npz"
        if npz_path.exists():
            raise FileExistsError(f"unpaired archive requires inspection before retry: {npz_path}")
        row = collect_episode(spec, output, int(protocol["source_collection"]["record_hz"]))
        row["usable_frames_at_frozen_stride"] = usable_frames(
            npz_path, int(protocol["transformation"]["stride_recorded_observations"])
        )
        atomic_json(episode_dir / f"{spec['episode_id']}.json", row)
        results.append(row)
        new_count += 1
        atomic_json(summary_path, make_summary(plan, results, started_at))
        print(f"Fresh source progress {len(results)}/{len(plan)}: {spec['episode_id']} "
              f"success={row['success']} usable_frames={row['usable_frames_at_frozen_stride']}", flush=True)
    print(f"Fresh source status: {len(results)}/{len(plan)}; summary={summary_path}")


if __name__ == "__main__":
    main()
