"""Development experiment: proprioceptive receiver-readiness-gated handoff.

The validated FullTaskController is not modified.

Policy-visible readiness signal:
    standard deviation of the final 10 Arm-B gripper joint positions
    during receiver grasp.

The threshold was frozen before this experiment:
    secure iff std <= 0.003489705660270892

Privileged contacts are used only by the independent evaluator to score
physical handoff completion; they are never provided to the controller.
"""

from __future__ import annotations

import argparse
import json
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
    "always_regrasp",
    "gated_regrasp",
)

HANDOFF_PHASES = {
    "receiver_staging",
    "receiver_approach",
    "receiver_align",
    "receiver_grasp",
    "receiver_regrasp_open",
    "receiver_regrasp_retreat",
    "receiver_regrasp_realign",
    "receiver_regrasp_close",
    "donor_release",
    "donor_retract",
    "donor_clear",
    "receiver_retention",
}


class ResearchHandoffController(
    FullTaskController
):
    """Research-only dynamic intervention before donor release."""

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
            "always_regrasp",
            "gated_regrasp",
        }:
            raise ValueError(
                "Invalid research handoff variant."
            )

        self.handoff_variant = (
            handoff_variant
        )

        self.readiness_threshold = float(
            readiness_threshold
        )

        self.readiness_window = int(
            readiness_window
        )

        self._receiver_grasp_samples = []
        self._receiver_regrasp_samples = []

        self._initial_gate_processed = False
        self._second_gate_processed = False
        self._regrasp_scheduled = False

        self.handoff_regrasp_count = 0
        self.handoff_gate_stop = False

    def _capture_previous_frame(self):
        """Capture state after the action returned on the prior call."""

        if (
            self.active_step is None
            or self.active_step.skill != "handoff"
        ):
            return

        actual_b_gripper = float(
            self.env.joint_positions()[11]
        )

        if self.phase == "receiver_grasp":
            self._receiver_grasp_samples.append(
                actual_b_gripper
            )

        elif self.phase == "receiver_regrasp_close":
            self._receiver_regrasp_samples.append(
                actual_b_gripper
            )

    def _readiness(
        self,
        samples,
        *,
        stage: str,
    ):
        if len(samples) < self.readiness_window:
            raise ValueError(
                f"Only {len(samples)} receiver-gripper "
                f"samples available; "
                f"{self.readiness_window} required."
            )

        window = np.asarray(
            samples[-self.readiness_window:],
            dtype=float,
        )

        std = float(
            np.std(window)
        )

        secure = bool(
            std <= self.readiness_threshold
        )

        record = {
            "stage":
                stage,

            "feature":
                "B_gripper_joint_std",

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

        self.evidence.setdefault(
            "handoff_readiness",
            [],
        ).append(record)

        self.events.append({
            "type":
                "handoff_readiness_check",
            **record,
        })

        return secure, std

    def _stop_insecure_handoff(
        self,
        std: float,
    ):
        self.handoff_gate_stop = True

        self.failed_reason = (
            "Receiver grasp remained "
            "proprioceptively insecure after "
            "one bounded regrasp."
        )

        self.phase = "failed"

        self.events.append({
            "type":
                "handoff_readiness_stop",

            "std":
                float(std),

            "threshold":
                self.readiness_threshold,

            "reason":
                self.failed_reason,
        })

        return self._motion.action.copy()

    def _schedule_regrasp(self):
        """Insert one fixed B re-seat/regrasp while A keeps holding."""

        if self._regrasp_scheduled:
            raise ValueError(
                "Only one receiver regrasp is permitted."
            )

        # Save the already-generated original trajectory beginning with
        # donor_release. The intervention will return B to the original
        # receiver alignment before those segments resume.
        remaining = list(
            self._segments[
                self._segment_index:
            ]
        )

        # Synchronize the motion composer with the physically executed
        # robot state rather than its previously precomputed endpoint.
        actual = self.env.joint_positions()

        m = self._motion

        m.action = actual.copy()
        m.seed("A", actual[:6])
        m.seed("B", actual[6:])
        m.use_tcp("B", narrow=True)

        # Fixed development intervention:
        # open -> small retreat/lift -> return to the registered receiver
        # alignment -> close again.
        #
        # The displacement is deliberately fixed for all seeds and uses no
        # privileged spoon pose or contact information.
        regrasp = [
            m.move(
                "B",
                "receiver_regrasp_open",
                grip=.22,
                seconds=.6,
            ),

            m.move(
                "B",
                "receiver_regrasp_retreat",
                [.10, .105, .895],
                grip=.22,
                seconds=1.0,
                yaw=np.pi,
            ),

            m.move(
                "B",
                "receiver_regrasp_realign",
                [.10, .12, .883],
                grip=.22,
                seconds=1.0,
                yaw=np.pi,
            ),

            m.move(
                "B",
                "receiver_regrasp_close",
                grip=-.174,
                seconds=1.5,
            ),
        ]

        self._segments = (
            regrasp + remaining
        )

        self._segment_index = 0
        self._tick = 0

        self._receiver_regrasp_samples = []

        self._regrasp_scheduled = True
        self.handoff_regrasp_count += 1

        self.events.append({
            "type":
                "receiver_regrasp_started",

            "policy":
                self.handoff_variant,

            "uses_privileged_state":
                False,

            "attempt":
                self.handoff_regrasp_count,
        })

    def advance(self):
        if self.done or self.failed_reason:
            return self._motion.action.copy()

        # At entry, MuJoCo has already executed the action returned by the
        # previous call. Therefore this reads the corresponding physical
        # joint state.
        self._capture_previous_frame()

        if (
            self.active_step is not None
            and self.active_step.skill == "handoff"
        ):
            # The final receiver_grasp frame has executed and the next
            # precomputed segment would be donor_release.
            if (
                self.phase == "receiver_grasp"
                and not self._initial_gate_processed
                and self._segment_index
                    < len(self._segments)
                and self._segments[
                    self._segment_index
                ][0] == "donor_release"
            ):
                secure, std = self._readiness(
                    self._receiver_grasp_samples,
                    stage="initial_receiver_grasp",
                )

                self._initial_gate_processed = True

                if self.handoff_variant == "always_regrasp":
                    self._schedule_regrasp()

                elif not secure:
                    self._schedule_regrasp()

                else:
                    self.events.append({
                        "type":
                            "handoff_release_authorized",

                        "stage":
                            "initial_receiver_grasp",

                        "std":
                            std,

                        "threshold":
                            self.readiness_threshold,
                    })

            # After the bounded regrasp, gated_regrasp must pass the same
            # frozen readiness test before A is allowed to release.
            elif (
                self.phase
                    == "receiver_regrasp_close"
                and self._regrasp_scheduled
                and not self._second_gate_processed
                and self._segment_index
                    < len(self._segments)
                and self._segments[
                    self._segment_index
                ][0] == "donor_release"
            ):
                secure, std = self._readiness(
                    self._receiver_regrasp_samples,
                    stage="post_regrasp",
                )

                self._second_gate_processed = True

                if (
                    self.handoff_variant
                    == "gated_regrasp"
                    and not secure
                ):
                    return self._stop_insecure_handoff(
                        std
                    )

                self.events.append({
                    "type":
                        "handoff_release_authorized",

                    "stage":
                        "post_regrasp",

                    "std":
                        std,

                    "threshold":
                        self.readiness_threshold,

                    "policy":
                        self.handoff_variant,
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
                    f"handoff-gate-{variant}-"
                    f"{severity:.1f}x-{seed}"
                ),
                memory_write=False,
            )
        else:
            controller = ResearchHandoffController(
                env,
                plan,
                recovery_mode="adaptive",
                episode_id=(
                    f"handoff-gate-{variant}-"
                    f"{severity:.1f}x-{seed}"
                ),
                memory_write=False,
                handoff_variant=variant,
                readiness_threshold=threshold,
                readiness_window=window,
            )

        evaluator = FullTaskEvaluator(
            env
        )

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

            if controller.phase in HANDOFF_PHASES:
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

        success = bool(
            controller.done
            and evaluator.success
            and not direct_object_write
        )

        failure = (
            None
            if success
            else classify_failure(
                controller,
                evaluator,
                direct_object_write,
            )
        )

        readiness = (
            controller.evidence.get(
                "handoff_readiness",
                [],
            )
            if isinstance(
                controller,
                ResearchHandoffController,
            )
            else []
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
                success,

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

            "handoff_regrasp_count":
                int(
                    getattr(
                        controller,
                        "handoff_regrasp_count",
                        0,
                    )
                ),

            "handoff_gate_stop":
                bool(
                    getattr(
                        controller,
                        "handoff_gate_stop",
                        False,
                    )
                ),

            "readiness":
                readiness,

            "direct_object_write":
                direct_object_write,

            "simulation_seconds":
                float(env.data.time),

            "wall_seconds":
                time.monotonic() - started,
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
            "handoff_gate_dev_20.json"
        ),
    )

    args = parser.parse_args()

    threshold_cfg = yaml.safe_load(
        THRESHOLD_PATH.read_text()
    )

    threshold = float(
        threshold_cfg["threshold"]
    )

    window = int(
        threshold_cfg["window_frames"]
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
            "mise.research.handoff-readiness-gate.v1",

        "created_at":
            utc_now(),

        "development_only":
            True,

        "severity":
            args.severity,

        "seeds":
            seeds,

        "readiness_feature":
            "B_gripper_joint_std",

        "readiness_window_frames":
            window,

        "frozen_threshold":
            threshold,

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
                f"regrasp="
                f"{result['handoff_regrasp_count']} "
                f"gate_stop="
                f"{result['handoff_gate_stop']}",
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

            "regrasp_episodes":
                sum(
                    r["handoff_regrasp_count"] > 0
                    for r in rows
                ),

            "gate_stop_episodes":
                sum(
                    r["handoff_gate_stop"]
                    for r in rows
                ),

            "results":
                rows,
        }

        print()
        print(
            f"{variant}: "
            f"handoff={handoffs}/{reached}, "
            f"full_task={successes}/{len(rows)}"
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
    print(
        "Wrote:",
        args.output,
    )


if __name__ == "__main__":
    main()
