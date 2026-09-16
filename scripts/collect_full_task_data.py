"""Collect reproducible full-task demonstrations for learned VLA training."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from mise.full_task import (
    FullTaskController,
    FullTaskEvaluator,
    create_full_env,
)
from mise.planner import RuleBasedPlanner


COMMAND = "Set the table."
CAMERAS = ("top", "wrist_a", "wrist_b")


def build_episode_plan():
    episodes = []

    for split, start, count in (
        ("train", 60000, 20),
        ("validation", 61000, 5),
        ("test", 62000, 5),
    ):
        for offset in range(count):
            seed = start + offset
            episodes.append(
                {
                    "seed": seed,
                    "split": split,
                    "episode_id": f"{split}-{seed}",
                }
            )

    return episodes


def collect_episode(
    spec: dict,
    output: Path,
    record_hz: int,
) -> dict:

    seed = spec["seed"]
    split = spec["split"]
    episode_id = spec["episode_id"]

    print(f"\nCollecting {episode_id}...")

    env = create_full_env(seed)

    plan = RuleBasedPlanner().plan(COMMAND)

    controller = FullTaskController(
        env,
        plan,
        recovery_mode="adaptive",
        episode_id=f"full-vla-{seed}",
        memory_write=False,
    )

    evaluator = FullTaskEvaluator(env)

    images = {camera: [] for camera in CAMERAS}

    states = []
    actions = []

    observation_action_indices = []
    observation_times = []
    action_times = []

    step_ids = []
    phases = []

    record_every = env.control_hz // record_hz
    origin = float(env.data.time)

    failure = None
    started = time.monotonic()

    try:

        for action_index in range(7500):

            action = np.asarray(
                controller.advance(),
                dtype=np.float32,
            )

            if controller.done or controller.failed_reason:
                failure = controller.failed_reason
                break

            elapsed = float(env.data.time) - origin

            if action_index % record_every == 0:

                observation = env.observe()

                for camera in CAMERAS:
                    images[camera].append(
                        np.asarray(
                            getattr(observation, camera),
                            dtype=np.uint8,
                        )
                    )

                states.append(
                    np.asarray(
                        observation.joint_positions,
                        dtype=np.float32,
                    )
                )

                observation_action_indices.append(
                    action_index
                )

                observation_times.append(
                    elapsed
                )

                step_ids.append(
                    controller.active_step.id
                    if controller.active_step is not None
                    else -1
                )

                phases.append(
                    controller.phase
                )

            actions.append(action)

            action_times.append(
                elapsed
            )

            env.step(
                action,
                observe=False,
            )

            evaluator.update(
                env.data
            )

        success = bool(
            controller.done
            and evaluator.success
            and controller.failed_reason is None
        )

        if not success and failure is None:
            failure = "Full task was not independently verified."

        episode_dir = output / "episodes"

        npz_path = episode_dir / f"{episode_id}.npz"

        arrays = {}

        for camera in CAMERAS:
            arrays[f"observation.images.{camera}"] = (
                np.stack(images[camera])
                if images[camera]
                else np.empty(
                    (0, 256, 256, 3),
                    dtype=np.uint8,
                )
            )

        arrays.update(
            {
                "observation.state":
                    np.asarray(
                        states,
                        dtype=np.float32,
                    ).reshape(-1, 12),

                "action":
                    np.asarray(
                        actions,
                        dtype=np.float32,
                    ).reshape(-1, 12),

                "observation_action_indices":
                    np.asarray(
                        observation_action_indices,
                        dtype=np.int64,
                    ),

                "observation.timestamp":
                    np.asarray(
                        observation_times,
                        dtype=np.float64,
                    ),

                "action.timestamp":
                    np.asarray(
                        action_times,
                        dtype=np.float64,
                    ),

                "task.step_id":
                    np.asarray(
                        step_ids,
                        dtype=np.int32,
                    ),

                "task.phase":
                    np.asarray(phases),
            }
        )

        np.savez_compressed(
            npz_path,
            **arrays,
        )

        result = {
            "episode_id": episode_id,
            "split": split,
            "seed": seed,
            "command": COMMAND,
            "success": success,
            "failure": failure,
            "completed_steps":
                list(controller.completed_steps),
            "recovery_attempts":
                controller.recovery_attempts,
            "simulation_seconds":
                float(env.data.time) - origin,
            "wall_seconds":
                time.monotonic() - started,
            "observations":
                len(states),
            "actions":
                len(actions),
            "record_hz":
                record_hz,
            "control_hz":
                env.control_hz,
            "cameras":
                list(CAMERAS),
            "episode_file":
                str(npz_path),
        }

        with (
            episode_dir / f"{episode_id}.json"
        ).open("w") as stream:
            json.dump(
                result,
                stream,
                indent=2,
            )

        print(
            f"{episode_id} "
            f"success={success} "
            f"observations={len(states)} "
            f"actions={len(actions)}"
        )

        return result

    finally:
        env.close()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/full_task_v1"),
    )

    parser.add_argument(
        "--record-hz",
        type=int,
        choices=(5, 10, 15, 30),
        default=10,
    )

    args = parser.parse_args()

    if 30 % args.record_hz != 0:
        raise ValueError(
            "record-hz must divide the 30 Hz controller rate"
        )

    output = args.output

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    episode_dir = output / "episodes"

    episode_dir.mkdir(
        exist_ok=True
    )

    plan = build_episode_plan()

    manifest_path = output / "manifest.json"

    manifest = {
        "schema_version":
            "mise.full-task-demonstrations.v1",

        "command":
            COMMAND,

        "cameras":
            list(CAMERAS),

        "record_hz":
            args.record_hz,

        "control_hz":
            30,

        "splits": {
            "train": 20,
            "validation": 5,
            "test": 5,
        },

        "episodes":
            plan,

        "split_policy":
            "Whole episodes are assigned before collection.",

        "failure_policy":
            "Failed demonstrations are retained and never silently replaced.",
    }

    if not manifest_path.exists():

        with manifest_path.open("w") as stream:
            json.dump(
                manifest,
                stream,
                indent=2,
            )

    results = []

    for spec in plan:

        metadata_path = (
            episode_dir
            / f"{spec['episode_id']}.json"
        )

        # Resume safely.
        if metadata_path.exists():

            existing = json.loads(
                metadata_path.read_text()
            )

            print(
                f"Skipping existing "
                f"{spec['episode_id']} "
                f"success={existing['success']}"
            )

            results.append(existing)

            continue

        result = collect_episode(
            spec,
            output,
            args.record_hz,
        )

        results.append(result)

        summary = {
            "episodes_completed":
                len(results),

            "successes":
                sum(
                    r["success"]
                    for r in results
                ),

            "results":
                results,
        }

        with (
            output / "summary.json"
        ).open("w") as stream:
            json.dump(
                summary,
                stream,
                indent=2,
            )

    split_summary = {}

    for split in (
        "train",
        "validation",
        "test",
    ):

        rows = [
            r for r in results
            if r["split"] == split
        ]

        split_summary[split] = {
            "episodes": len(rows),
            "successes":
                sum(r["success"] for r in rows),
        }

    final_summary = {
        "total":
            len(results),

        "successes":
            sum(
                r["success"]
                for r in results
            ),

        "splits":
            split_summary,

        "results":
            results,
    }

    with (
        output / "summary.json"
    ).open("w") as stream:

        json.dump(
            final_summary,
            stream,
            indent=2,
        )

    print("\n==============================")
    print("COLLECTION COMPLETE")
    print("==============================")

    print(
        f"Total: "
        f"{final_summary['successes']}/"
        f"{final_summary['total']}"
    )

    for split, row in split_summary.items():

        print(
            f"{split}: "
            f"{row['successes']}/"
            f"{row['episodes']}"
        )


if __name__ == "__main__":
    main()