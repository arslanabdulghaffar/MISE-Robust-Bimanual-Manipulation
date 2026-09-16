"""Closed-loop evaluation of the learned MISE full-task ACT motor policy."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from mise.full_task import (
    FullTaskEvaluator,
    create_full_env,
)
from mise.learned_full_task_controller import (
    LearnedFullTaskController,
)
from mise.learning.full_task_data import (
    load_episode,
    read_records,
)
from mise.learning.full_task_runtime import (
    TorchFullTaskPolicy,
)


def derive_phase_budgets(
    data_directory: Path,
    records,
):
    """Median action duration of each execution phase from TRAIN only."""

    durations = {
        phase: []
        for phase in range(1, 7)
    }

    for record in records:

        if record["split"] != "train":
            continue

        episode = load_episode(
            record["path"]
        )

        steps = episode[
            "task.step_id"
        ].astype(int)

        action_indices = episode[
            "observation_action_indices"
        ].astype(int)

        total_actions = len(
            episode["action"]
        )

        for phase in range(1, 7):

            frames = np.flatnonzero(
                steps == phase
            )

            if len(frames) == 0:
                continue

            start = int(
                action_indices[
                    frames[0]
                ]
            )

            if phase < 6:

                next_frames = np.flatnonzero(
                    steps == phase + 1
                )

                if len(next_frames) == 0:
                    continue

                end = int(
                    action_indices[
                        next_frames[0]
                    ]
                )

            else:
                end = total_actions

            duration = end - start

            if duration > 0:
                durations[phase].append(
                    duration
                )

    budgets = {}

    for phase in range(1, 7):

        values = durations[phase]

        if not values:
            raise RuntimeError(
                f"No training duration for phase {phase}"
            )

        budgets[phase] = int(
            round(
                float(
                    np.median(values)
                )
            )
        )

    return budgets


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        type=Path,
        default=Path(
            "artifacts/models/full_task_act_v1/checkpoint.pt"
        ),
    )

    parser.add_argument(
        "--data",
        type=Path,
        default=Path(
            "data/full_task_v1"
        ),
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=63000,
    )

    parser.add_argument(
        "--device",
        default="cuda",
    )

    parser.add_argument(
        "--execution-steps",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/eval/full_task_smoke_63000.json"
        ),
    )

    args = parser.parse_args()

    _, records = read_records(
        args.data
    )

    budgets = derive_phase_budgets(
        args.data,
        records,
    )

    print(
        "Phase action budgets:",
        budgets,
        flush=True,
    )

    print(
        "Approximate task duration:",
        round(
            sum(budgets.values())
            / 30.0,
            1,
        ),
        "seconds",
        flush=True,
    )

    policy = TorchFullTaskPolicy(
        args.model,
        device=args.device,
    )

    env = create_full_env(
        args.seed
    )

    controller = (
        LearnedFullTaskController(
            env,
            policy,
            budgets,
            execution_steps=
                args.execution_steps,
        )
    )

    evaluator = FullTaskEvaluator(
        env
    )

    started = time.monotonic()

    try:

        max_actions = (
            sum(budgets.values())
            + 300
        )

        for _ in range(max_actions):

            action = controller.advance()

            if (
                controller.done
                or controller.failed_reason
            ):
                break

            env.step(
                action,
                observe=False,
            )

            evaluator.update(
                env.data
            )

        #
        # Let released objects settle before
        # the final independent evaluation.
        #

        if (
            controller.done
            and not controller.failed_reason
        ):

            for _ in range(30):

                env.step(
                    controller._action,
                    observe=False,
                )

                evaluator.update(
                    env.data
                )

        elapsed = (
            time.monotonic()
            - started
        )

        result = {
            "seed":
                args.seed,

            "controller_done":
                controller.done,

            "controller_failure":
                controller.failed_reason,

            "full_task_success":
                bool(
                    controller.done
                    and evaluator.success
                ),

            "phase":
                controller.phase_id,

            "total_actions":
                controller.total_actions,

            "simulation_seconds":
                float(
                    env.data.time
                ),

            "wall_seconds":
                elapsed,

            "phase_action_budgets":
                budgets,

            "physics_evidence":
                evaluator.evidence,

            "controller_evidence":
                controller.evidence,

            "events":
                controller.events,

            "inference": {
                "calls":
                    len(
                        controller.inference_ms
                    ),

                "p50_ms":
                    (
                        float(
                            np.percentile(
                                controller.inference_ms,
                                50,
                            )
                        )
                        if controller.inference_ms
                        else None
                    ),

                "p95_ms":
                    (
                        float(
                            np.percentile(
                                controller.inference_ms,
                                95,
                            )
                        )
                        if controller.inference_ms
                        else None
                    ),
            },
        }

        args.output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        args.output.write_text(
            json.dumps(
                result,
                indent=2,
            )
            + "\n"
        )

        print()
        print("==============================")
        print("LEARNED FULL-TASK SMOKE TEST")
        print("==============================")

        print(
            "Seed:",
            result["seed"],
        )

        print(
            "Controller completed:",
            result[
                "controller_done"
            ],
        )

        print(
            "Full task success:",
            result[
                "full_task_success"
            ],
        )

        print(
            "Failure:",
            result[
                "controller_failure"
            ],
        )

        print(
            "Simulation time:",
            round(
                result[
                    "simulation_seconds"
                ],
                1,
            ),
            "s",
        )

        print(
            "Wall time:",
            round(
                result[
                    "wall_seconds"
                ],
                1,
            ),
            "s",
        )

        print(
            "Inference p50:",
            result[
                "inference"
            ][
                "p50_ms"
            ],
            "ms",
        )

        print(
            "Inference p95:",
            result[
                "inference"
            ][
                "p95_ms"
            ],
            "ms",
        )

        print()
        print(
            "Saved:",
            args.output,
        )

    finally:
        env.close()


if __name__ == "__main__":
    main()