"""Development experiment: readiness-triggered receiver stabilization dwell.

The frozen readiness feature is evaluated exactly once at the end of the
original receiver_grasp phase.

Variants:
    baseline:
        Original MISE handoff.

    always_dwell:
        Add a fixed 1-second closed-gripper dwell before donor release.

    gated_dwell:
        Add the same dwell only when the frozen pre-release readiness test
        classifies the receiver grasp as insecure.

The threshold is never re-estimated or re-applied after the intervention.
No privileged contact state is supplied to the controller.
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

from research_perception_visibility_ceiling import (
    classify_failure,
)
from research_robustness_severity import (
    build_scene_once,
    create_scaled_env,
)


COMMAND = "Set the table."

THRESHOLD_PATH = Path(
    "eval/research/"
    "handoff_readiness_threshold.yaml"
)

VARIANTS = (
    "baseline",
    "always_dwell",
    "gated_dwell",
)

DWELL_SECONDS = 1.0


class StabilizationDwellController(
    FullTaskController
):
    def __init__(
        self,
        *args,
        handoff_variant: str,
        readiness_threshold: float,
        readiness_window: int,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        if handoff_variant not in {
            "always_dwell",
            "gated_dwell",
        }:
            raise ValueError(
                "Invalid stabilization-dwell variant."
            )

        self.handoff_variant = handoff_variant

        self.readiness_threshold = float(
            readiness_threshold
        )

        self.readiness_window = int(
            readiness_window
        )

        self._receiver_grasp_samples = []
        self._gate_processed = False
        self._dwell_scheduled = False

        self.handoff_dwell_count = 0
        self.initial_readiness = None

    def _capture_previous_frame(self):
        if (
            self.active_step is None
            or self.active_step.skill != "handoff"
        ):
            return

        if self.phase == "receiver_grasp":
            self._receiver_grasp_samples.append(
                float(
                    self.env.joint_positions()[11]
                )
            )

    def _measure_initial_readiness(self):
        if (
            len(self._receiver_grasp_samples)
            < self.readiness_window
        ):
            raise ValueError(
                "Insufficient receiver-gripper "
                "samples for frozen readiness test."
            )

        values = np.asarray(
            self._receiver_grasp_samples[
                -self.readiness_window:
            ],
            dtype=float,
        )

        std = float(
            np.std(values)
        )

        secure = bool(
            std <= self.readiness_threshold
        )

        record = {
            "feature":
                "B_gripper_joint_std",

            "stage":
                "initial_receiver_grasp",

            "window_frames":
                self.readiness_window,

            "std":
                std,

            "threshold":
                self.readiness_threshold,

            "secure":
                secure,

            "policy_input":
                "robot_joint_positions",
        }

        self.initial_readiness = record

        self.evidence.setdefault(
            "handoff_readiness",
            [],
        ).append(record)

        self.events.append({
            "type":
                "handoff_readiness_check",
            **record,
        })

        return secure

    def _schedule_dwell(self):
        """Hold both arms and B's closed gripper at their executed state."""

        if self._dwell_scheduled:
            raise ValueError(
                "Only one handoff stabilization dwell "
                "is permitted."
            )

        remaining = list(
            self._segments[
                self._segment_index:
            ]
        )

        # Synchronize the motion composer with actual executed joints.
        actual = self.env.joint_positions()

        m = self._motion
        m.action = actual.copy()
        m.seed("A", actual[:6])
        m.seed("B", actual[6:])

        # No Cartesian move and no gripper reopening.
        # Arm A remains at its current spoon-presentation posture.
        dwell = [
            m.move(
                "B",
                "receiver_stability_dwell",
                grip=-.174,
                seconds=DWELL_SECONDS,
            ),
        ]

        self._segments = (
            dwell + remaining
        )

        self._segment_index = 0
        self._tick = 0

        self._dwell_scheduled = True
        self.handoff_dwell_count += 1

        self.events.append({
            "type":
                "receiver_stability_dwell_started",

            "duration_s":
                DWELL_SECONDS,

            "policy":
                self.handoff_variant,

            "uses_privileged_state":
                False,
        })

    def advance(self):
        if self.done or self.failed_reason:
            return self._motion.action.copy()

        # Physical state produced by the previous returned action.
        self._capture_previous_frame()

        if (
            self.active_step is not None
            and self.active_step.skill == "handoff"
            and self.phase == "receiver_grasp"
            and not self._gate_processed
            and self._segment_index < len(self._segments)
            and self._segments[
                self._segment_index
            ][0] == "donor_release"
        ):
            secure = (
                self._measure_initial_readiness()
            )

            self._gate_processed = True

            add_dwell = (
                self.handoff_variant
                == "always_dwell"
                or (
                    self.handoff_variant
                    == "gated_dwell"
                    and not secure
                )
            )

            if add_dwell:
                self._schedule_dwell()
            else:
                self.events.append({
                    "type":
                        "handoff_stabilization_skipped",

                    "reason":
                        "frozen_readiness_secure",
                })

        return super().advance()


def evaluate(
    seed: int,
    severity: float,
    scene_path: Path,
    variant: str,
    threshold: float,
    window: int,
):
    started = time.monotonic()

    env = create_scaled_env(
        seed,
        severity,
        scene_path,
    )

    try:
        plan = RuleBasedPlanner().plan(
            COMMAND
        )

        if variant == "baseline":
            controller = FullTaskController(
                env,
                plan,
                recovery_mode="adaptive",
                episode_id=(
                    f"handoff-dwell-{variant}-"
                    f"{severity:.1f}x-{seed}"
                ),
                memory_write=False,
            )
        else:
            controller = (
                StabilizationDwellController(
                    env,
                    plan,
                    recovery_mode="adaptive",
                    episode_id=(
                        f"handoff-dwell-{variant}-"
                        f"{severity:.1f}x-{seed}"
                    ),
                    memory_write=False,
                    handoff_variant=variant,
                    readiness_threshold=threshold,
                    readiness_window=window,
                )
            )

        evaluator = FullTaskEvaluator(env)

        object_addresses = []

        for name in (
            "plate",
            "fork",
            "spoon",
            "mug",
        ):
            start = env.model.joint(
                f"{name}_free"
            ).qposadr[0]

            object_addresses.extend(
                range(start, start + 7)
            )

        direct_object_write = False
        reached_handoff = False

        for _ in range(7500):
            before = env.data.qpos[
                object_addresses
            ].copy()

            action = controller.advance()

            if (
                controller.active_step is not None
                and controller.active_step.skill
                == "handoff"
            ):
                reached_handoff = True

            if not np.array_equal(
                before,
                env.data.qpos[
                    object_addresses
                ],
            ):
                direct_object_write = True
                break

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

        snapshot = evaluator.snapshot

        handoff_complete = bool(
            snapshot
            and snapshot.handoff_complete
        )

        full_success = bool(
            controller.done
            and evaluator.success
            and not direct_object_write
        )

        failure = (
            None
            if full_success
            else classify_failure(
                controller,
                evaluator,
                direct_object_write,
            )
        )

        return {
            "seed":
                int(seed),

            "severity":
                float(severity),

            "variant":
                variant,

            "reached_handoff":
                bool(reached_handoff),

            "handoff_complete":
                handoff_complete,

            "full_task_success":
                full_success,

            "failure":
                failure,

            "completed_steps":
                list(
                    controller.completed_steps
                ),

            "recovery_attempts":
                int(
                    controller.recovery_attempts
                ),

            "handoff_dwell_count":
                int(
                    getattr(
                        controller,
                        "handoff_dwell_count",
                        0,
                    )
                ),

            "initial_readiness":
                getattr(
                    controller,
                    "initial_readiness",
                    None,
                ),

            "direct_object_write":
                direct_object_write,

            "simulation_seconds":
                float(env.data.time),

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
            "handoff_gate_dev_20.yaml"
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
            "handoff_stability_dwell_dev_20.json"
        ),
    )

    args = parser.parse_args()

    config = yaml.safe_load(
        THRESHOLD_PATH.read_text()
    )

    threshold = float(
        config["threshold"]
    )

    window = int(
        config["window_frames"]
    )

    seeds = [
        int(seed)
        for seed in yaml.safe_load(
            args.seeds.read_text()
        )["required"]
    ]

    scene_path = build_scene_once()

    report = {
        "schema_version":
            "mise.research."
            "handoff-stability-dwell.v1",

        "created_at":
            utc_now(),

        "development_only":
            True,

        "severity":
            args.severity,

        "seeds":
            seeds,

        "frozen_threshold":
            threshold,

        "readiness_window_frames":
            window,

        "stabilization_dwell_s":
            DWELL_SECONDS,

        "threshold_reapplied_after_dwell":
            False,

        "runtime_policy_inputs": [
            "robot_joint_positions",
            "commanded action history",
        ],

        "privileged_policy_input":
            False,

        "variants":
            {},
    }

    for variant in VARIANTS:
        print()
        print("=" * 78)
        print(
            f"{variant.upper()} "
            f"{args.severity:.1f}x"
        )
        print("=" * 78)

        rows = []

        for seed in seeds:
            result = evaluate(
                seed,
                args.severity,
                scene_path,
                variant,
                threshold,
                window,
            )

            rows.append(result)

            print(
                f"seed={seed} "
                f"handoff="
                f"{result['handoff_complete']} "
                f"task="
                f"{result['full_task_success']} "
                f"dwell="
                f"{result['handoff_dwell_count']}",
                flush=True,
            )

        reached = sum(
            r["reached_handoff"]
            for r in rows
        )

        handoffs = sum(
            r["handoff_complete"]
            for r in rows
            if r["reached_handoff"]
        )

        successes = sum(
            r["full_task_success"]
            for r in rows
        )

        report["variants"][variant] = {
            "episodes":
                len(rows),

            "reached_handoff":
                reached,

            "certified_handoffs":
                handoffs,

            "handoff_rate_given_reached":
                (
                    handoffs / reached
                    if reached
                    else None
                ),

            "full_task_successes":
                successes,

            "full_task_success_rate":
                successes / len(rows),

            "dwell_episodes":
                sum(
                    r["handoff_dwell_count"] > 0
                    for r in rows
                ),

            "results":
                rows,
        }

        print()
        print(
            f"{variant}: "
            f"handoff={handoffs}/{reached}, "
            f"full_task={successes}/{len(rows)}, "
            f"dwell="
            f"{report['variants'][variant]['dwell_episodes']}"
        )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    atomic_json(
        args.output,
        report,
    )

    print()
    print("Wrote:", args.output)


if __name__ == "__main__":
    main()
