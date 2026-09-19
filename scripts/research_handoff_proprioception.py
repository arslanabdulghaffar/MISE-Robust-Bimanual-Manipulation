"""Development diagnostic for non-privileged handoff verification.

Records receiver-gripper proprioception during the physical spoon handoff.
Privileged contact state is recorded ONLY as an offline diagnostic label and
is never supplied to the controller.

Seeds 3001-3100 are development data, not final confirmatory evaluation.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import yaml

from mise.full_task import (
    FullTaskController,
    FullTaskEvaluator,
)
from mise.planner import RuleBasedPlanner
from mise.telemetry import atomic_json, utc_now

from research_robustness_severity import (
    build_scene_once,
    create_scaled_env,
)


COMMAND = "Set the table."

HANDOFF_PHASES = {
    "receiver_align",
    "receiver_grasp",
    "donor_release",
    "donor_retract",
    "donor_clear",
    "receiver_retention",
}


def phase_features(samples):
    result = {}

    for phase in HANDOFF_PHASES:
        rows = [
            r
            for r in samples
            if r["phase"] == phase
        ]

        if not rows:
            result[phase] = None
            continue

        tail = rows[-min(10, len(rows)):]

        actual = np.asarray(
            [
                r["actual_B_gripper"]
                for r in tail
            ],
            dtype=float,
        )

        commanded = np.asarray(
            [
                r["commanded_B_gripper"]
                for r in tail
            ],
            dtype=float,
        )

        residual = actual - commanded

        result[phase] = {
            "frames":
                len(rows),

            "end_actual_median":
                float(np.median(actual)),

            "end_actual_mean":
                float(np.mean(actual)),

            "end_actual_std":
                float(np.std(actual)),

            "end_command_median":
                float(np.median(commanded)),

            "end_residual_median":
                float(np.median(residual)),

            "end_abs_residual_median":
                float(
                    np.median(
                        np.abs(residual)
                    )
                ),
        }

    return result


def evaluate(
    seed: int,
    severity: float,
    scene_path: Path,
):
    started = time.monotonic()

    env = create_scaled_env(
        seed,
        severity,
        scene_path,
    )

    try:
        controller = FullTaskController(
            env,
            RuleBasedPlanner().plan(
                COMMAND
            ),
            recovery_mode="adaptive",
            episode_id=(
                f"handoff-proprio-"
                f"{severity:.1f}x-{seed}"
            ),
            memory_write=False,
        )

        evaluator = FullTaskEvaluator(env)

        samples = []

        dual_grasp_seen = False
        b_only_seen = False

        for _ in range(7500):

            action = controller.advance()

            if (
                controller.done
                or controller.failed_reason
            ):
                break

            phase = controller.phase

            env.step(
                action,
                observe=False,
            )

            contacts = (
                evaluator.evaluator._contacts(
                    env.data
                )
            )

            evaluator.update(
                env.data
            )

            held = set(
                contacts["held"]["spoon"]
            )

            dual_grasp_seen |= (
                held == {"A", "B"}
            )

            b_only_seen |= (
                held == {"B"}
            )

            if phase in HANDOFF_PHASES:
                joints = (
                    env.joint_positions()
                )

                samples.append({
                    "time_s":
                        float(env.data.time),

                    "phase":
                        phase,

                    # B gripper is the final element
                    # of the 12-D joint vector.
                    "actual_B_gripper":
                        float(joints[11]),

                    "commanded_B_gripper":
                        float(action[11]),

                    # Privileged labels below are
                    # diagnostic-only.
                    "held_by":
                        sorted(held),

                    "spoon_supported":
                        bool(
                            contacts[
                                "supported"
                            ]["spoon"]
                        ),

                    "evaluator_handoff_phase":
                        evaluator.evaluator.
                        _handoff_phase,
                })

        snapshot = evaluator.snapshot

        return {
            "seed":
                int(seed),

            "severity":
                float(severity),

            "controller_done":
                bool(controller.done),

            "controller_failure":
                controller.failed_reason,

            "reached_handoff":
                any(
                    r["phase"]
                    == "receiver_grasp"
                    for r in samples
                ),

            "handoff_complete":
                bool(
                    snapshot
                    and snapshot.handoff_complete
                ),

            "full_task_success":
                bool(
                    evaluator.success
                    and controller.done
                ),

            "dual_grasp_seen":
                bool(dual_grasp_seen),

            "B_only_seen":
                bool(b_only_seen),

            "phase_features":
                phase_features(samples),

            "samples":
                samples,

            "wall_seconds":
                time.monotonic()
                - started,
        }

    finally:
        env.close()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seeds",
        type=Path,
        default=Path(
            "eval/research/"
            "robustness_100.yaml"
        ),
    )

    parser.add_argument(
        "--severity",
        type=float,
        default=2.0,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/research/"
            "handoff_proprioception_dev_2x.json"
        ),
    )

    args = parser.parse_args()

    seeds = [
        int(seed)
        for seed in yaml.safe_load(
            args.seeds.read_text()
        )["required"]
    ]

    scene = build_scene_once()

    rows = []

    for seed in seeds:

        row = evaluate(
            seed,
            args.severity,
            scene,
        )

        rows.append(row)

        print(
            f"seed={seed} "
            f"reached={row['reached_handoff']} "
            f"handoff={row['handoff_complete']} "
            f"dual={row['dual_grasp_seen']} "
            f"B_only={row['B_only_seen']}",
            flush=True,
        )

    report = {
        "schema_version":
            "mise.research."
            "handoff-proprioception.v1",

        "created_at":
            utc_now(),

        "development_only":
            True,

        "controller_modified":
            False,

        "controller_features":
            [
                "actual B gripper joint",
                "commanded B gripper target",
            ],

        "privileged_offline_labels":
            [
                "physical spoon held-by contacts",
                "independent handoff certification",
            ],

        "severity":
            args.severity,

        "results":
            rows,
    }

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    atomic_json(
        args.output,
        report,
    )

    print(
        "\nWrote:",
        args.output,
    )


if __name__ == "__main__":
    main()
