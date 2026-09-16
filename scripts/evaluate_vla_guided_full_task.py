"""Evaluate VLA-selected high-level skills with validated MISE motor execution."""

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
from mise.learning.vla_runtime import (
    TorchVLAPlanner,
)
from mise.planner import RuleBasedPlanner


COMMAND = "Set the table."


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        type=Path,
        default=Path(
            "artifacts/models/"
            "vla_planner_v1/"
            "checkpoint.pt"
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
        "--output",
        type=Path,
        default=Path(
            "artifacts/eval/"
            "vla_guided_smoke_63000.json"
        ),
    )

    args = parser.parse_args()

    #
    # Load Torch/torchvision model BEFORE creating
    # the MuJoCo OSMesa rendering context.
    #
    policy = TorchVLAPlanner(
        args.model,
        device=args.device,
    )

    env = create_full_env(
        args.seed
    )

    decisions = []

    def authorize(step):

        top = env.render("top")

        result = policy.predict(
            top,
            COMMAND,
        )

        result = {
            **result,
            "expected_phase":
                int(step.id),
        }

        decisions.append(
            result
        )

        print(
            f"VLA decision: "
            f"expected={step.id} "
            f"predicted={result['phase']} "
            f"confidence={result['confidence']:.4f} "
            f"latency={result['latency_ms']:.2f} ms",
            flush=True,
        )

        return result

    plan = RuleBasedPlanner().plan(
        COMMAND
    )

    controller = FullTaskController(
        env,
        plan,
        recovery_mode="adaptive",
        episode_id=f"vla-guided-{args.seed}",
        memory_write=False,
        step_authorizer=authorize,
    )

    evaluator = FullTaskEvaluator(
        env
    )

    started = time.monotonic()

    try:

        for _ in range(7500):

            before = env.data.qpos.copy()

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

        success = bool(
            controller.done
            and evaluator.success
        )

        result = {
            "seed":
                args.seed,

            "command":
                COMMAND,

            "success":
                success,

            "controller_done":
                controller.done,

            "failure":
                controller.failed_reason,

            "completed_steps":
                controller.completed_steps,

            "recovery_attempts":
                controller.recovery_attempts,

            "simulation_seconds":
                float(
                    env.data.time
                ),

            "wall_seconds":
                time.monotonic()
                - started,

            "vla_decisions":
                decisions,

            "evaluation":
                (
                    evaluator.snapshot.to_dict()
                    if evaluator.snapshot
                    else None
                ),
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
        print("VLA-GUIDED FULL TASK")
        print("==============================")

        print(
            "Success:",
            result["success"],
        )

        print(
            "Completed steps:",
            result["completed_steps"],
        )

        print(
            "Failure:",
            result["failure"],
        )

        print(
            "VLA decisions:",
            len(decisions),
        )

        print(
            "Wall time:",
            round(
                result["wall_seconds"],
                1,
            ),
            "s",
        )

        print(
            "Saved:",
            args.output,
        )

    finally:
        env.close()


if __name__ == "__main__":
    main()