"""Development experiment for fork recovery diversity.

This script evaluates a theoretically motivated second fork recovery based on
the pi-equivalent orientation of a parallel-jaw grasp.

Development seeds are separate from the previously inspected robustness seeds.
The alternate strategy is experimental and is not yet part of the validated
MISE controller.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from mise.full_task import (
    FullTaskController,
    FullTaskEvaluator,
)
from mise.planner import RuleBasedPlanner
from mise.supervisor import RecoveryCandidate
from mise.telemetry import atomic_json, utc_now
from mise.types import RecoverabilityVerdict

from research_perception_visibility_ceiling import classify_failure
from research_robustness_severity import (
    build_scene_once,
    create_scaled_env,
)


COMMAND = "Set the table."

SEVERITIES = (3.0, 4.0)

CURRENT_KEY = (
    "arm_A_oriented_fork_regrasp",
    "A",
)

ALT_KEY = (
    "research_arm_A_pi_equivalent_fork_regrasp",
    "A",
)

# Trace object only. It is deliberately NOT registered as a validated
# supervisor candidate and carries no empirical success estimate.
ALT_TRACE_CANDIDATE = RecoveryCandidate(
    name=ALT_KEY[0],
    verdict=RecoverabilityVerdict.RETRY,
    arm="A",
    success_rate=0.0,
    duration_s=18.0,
    registered=False,
    feasible=False,
    preserves_constraints=False,
    preserves_completed_goals=False,
    evidence_count=0,
)


def make_plan(fork_timeout_s: float):
    plan = RuleBasedPlanner().plan(COMMAND)

    plan.steps = [
        replace(
            step,
            timeout_s=fork_timeout_s,
        )
        if (
            step.object == "fork"
            and step.skill == "pick_place"
        )
        else step
        for step in plan.steps
    ]

    return plan


class ResearchForkController(FullTaskController):
    """Controller wrapper used only for the fork-recovery development study."""

    def __init__(
        self,
        *args,
        fork_strategy: str,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        if fork_strategy not in {
            "alternate_only",
            "dual",
        }:
            raise ValueError(
                "Unknown research fork strategy."
            )

        self.fork_strategy = fork_strategy

    def _schedule_alternate_fork_recovery(
        self,
        detection,
    ):
        if self._pending_recovery is not None:
            self._finish_pending_recovery(
                "failure"
            )

        if ALT_KEY in self._attempted_recoveries:
            raise ValueError(
                "Experimental alternate fork "
                "recovery already attempted."
            )

        step = self.active_step
        now = float(self.env.data.time)

        duration_s = 18.0

        step_elapsed = (
            now
            - float(self._step_started)
        )

        if (
            step_elapsed + duration_s
            > step.timeout_s
        ):
            raise ValueError(
                "Experimental alternate fork "
                "recovery does not fit the "
                "fork step timeout."
            )

        used = int(
            self._supervisor.attempts.get(
                step.id,
                0,
            )
        )

        if used >= self._supervisor.max_attempts:
            raise ValueError(
                "Per-skill recovery budget "
                "exhausted before alternate "
                "fork recovery."
            )

        if (
            now + duration_s
            > self._supervisor.episode_budget_s
        ):
            raise ValueError(
                "Episode budget exhausted before "
                "alternate fork recovery."
            )

        xy = np.asarray(
            detection.xy,
            dtype=float,
        )

        heading = detection.heading_radians

        if heading is None:
            raise ValueError(
                "A visible fork axis is required "
                "for alternate oriented recovery."
            )

        # Existing recovery deliberately chooses the pi-shifted branch:
        #
        #   heading + pi  or  heading - pi
        #
        # Parallel-jaw grasp geometry is axis-symmetric, so heading itself is
        # the other kinematically distinct pi-equivalent wrist orientation.
        alternate_yaw = float(heading)

        context = self._recovery_context(xy)

        m = self._motion
        m.use_tcp("A", narrow=True)

        self._segments = [
            m.move(
                "A",
                "research_alt_fork_hover",
                [*xy, .91],
                grip=.22,
                seconds=2,
                yaw=alternate_yaw,
            ),
            m.move(
                "A",
                "research_alt_fork_descend",
                [*xy, .805],
                grip=.22,
                seconds=1.5,
                yaw=alternate_yaw,
            ),
            m.move(
                "A",
                "research_alt_fork_grasp",
                grip=-.17,
                seconds=1,
            ),
            m.move(
                "A",
                "research_alt_fork_lift",
                [*xy, .91],
                grip=-.17,
                seconds=1.5,
                yaw=alternate_yaw,
            ),
            m.move(
                "A",
                "research_alt_fork_stage",
                [0, .20, .94],
                grip=-.17,
                seconds=2,
                yaw=np.pi / 2,
            ),
            m.move(
                "A",
                "research_alt_fork_rotate",
                [0, .10, .93],
                grip=-.17,
                seconds=2,
                yaw=0,
            ),
            m.move(
                "A",
                "research_alt_fork_carry",
                [-.15, .035, .91],
                grip=-.17,
                seconds=3,
                yaw=0,
            ),
            m.move(
                "A",
                "research_alt_fork_lower",
                [-.15, .035, .82],
                grip=-.17,
                seconds=1.5,
                yaw=0,
            ),
            m.move(
                "A",
                "research_alt_fork_release",
                grip=.22,
                seconds=1,
            ),
            m.move(
                "A",
                "research_alt_fork_retract",
                [-.15, .035, .91],
                grip=.22,
                seconds=1,
                yaw=0,
            ),
            m.home(
                "A",
                "research_alt_fork_park",
                seconds=1.5,
            ),
        ]

        self._segment_index = 0
        self._tick = 0

        self.recovery_attempts += 1

        self._supervisor.attempts[
            step.id
        ] = used + 1

        self._attempted_recoveries.add(
            ALT_KEY
        )

        self._pending_recovery = (
            ALT_TRACE_CANDIDATE,
            now,
            context,
        )

        self.events.append({
            "type":
                "research_fork_recovery_selected",

            "candidate":
                ALT_KEY[0],

            "selection":
                (
                    "fixed development intervention; "
                    "not supervisor cost-ranked"
                ),

            "yaw_radians":
                alternate_yaw,

            "attempt":
                self.recovery_attempts,
        })

        self.evidence.setdefault(
            "recoveries",
            [],
        ).append({
            "step":
                step.id,

            "failure_kind":
                "fork_outside_goal",

            "action":
                ALT_KEY[0],

            "attempt":
                self.recovery_attempts,

            "reset_used":
                False,

            "outcome":
                "pending",

            "research_intervention":
                True,
        })

        return False

    def _handle_fork_failure(
        self,
        detection,
    ):
        if self.fork_strategy == "alternate_only":
            return self._schedule_alternate_fork_recovery(
                detection
            )

        # Dual strategy keeps the validated original recovery as attempt 1.
        if CURRENT_KEY not in self._attempted_recoveries:
            return super()._handle_fork_failure(
                detection
            )

        # Only after the original correction fails do we use the
        # pi-equivalent orientation.
        return self._schedule_alternate_fork_recovery(
            detection
        )


VARIANTS = {
    "current_55": {
        "strategy": "current",
        "fork_timeout_s": 55.0,
    },
    "current_75": {
        "strategy": "current",
        "fork_timeout_s": 75.0,
    },
    "alternate_55": {
        "strategy": "alternate_only",
        "fork_timeout_s": 55.0,
    },
    "dual_75": {
        "strategy": "dual",
        "fork_timeout_s": 75.0,
    },
}


def evaluate(
    seed: int,
    severity: float,
    scene_path: Path,
    variant: str,
):
    started = time.monotonic()

    specification = VARIANTS[variant]

    env = create_scaled_env(
        seed,
        severity,
        scene_path,
    )

    try:
        plan = make_plan(
            specification[
                "fork_timeout_s"
            ]
        )

        if specification["strategy"] == "current":
            controller = FullTaskController(
                env,
                plan,
                recovery_mode="adaptive",
                episode_id=(
                    f"fork-dev-{variant}-"
                    f"{severity:.1f}x-{seed}"
                ),
                memory_write=False,
            )
        else:
            controller = ResearchForkController(
                env,
                plan,
                recovery_mode="adaptive",
                episode_id=(
                    f"fork-dev-{variant}-"
                    f"{severity:.1f}x-{seed}"
                ),
                memory_write=False,
                fork_strategy=
                    specification["strategy"],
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

        for _ in range(7500):
            before = env.data.qpos[
                object_addresses
            ].copy()

            action = controller.advance()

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

        return {
            "seed": seed,
            "severity": severity,
            "variant": variant,
            "success": success,
            "failure": failure,
            "completed_steps":
                list(controller.completed_steps),
            "recovery_attempts":
                int(controller.recovery_attempts),
            "current_fork_attempted":
                CURRENT_KEY
                in controller._attempted_recoveries,
            "alternate_fork_attempted":
                ALT_KEY
                in controller._attempted_recoveries,
            "simulation_seconds":
                float(env.data.time),
            "wall_seconds":
                time.monotonic() - started,
            "direct_object_write":
                direct_object_write,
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
            "fork_recovery_dev_10.yaml"
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/research/"
            "fork_recovery_dev_10.json"
        ),
    )

    args = parser.parse_args()

    seeds = [
        int(seed)
        for seed in yaml.safe_load(
            args.seeds.read_text()
        )["required"]
    ]

    scene_path = build_scene_once()

    report = {
        "schema_version":
            "mise.research.fork-recovery-dev.v1",

        "created_at":
            utc_now(),

        "development_only":
            True,

        "seeds":
            seeds,

        "severities":
            list(SEVERITIES),

        "variants":
            {},
    }

    for variant in VARIANTS:
        report["variants"][variant] = {}

        for severity in SEVERITIES:
            print()
            print("=" * 74)
            print(
                f"{variant.upper()} "
                f"{severity:.1f}x"
            )
            print("=" * 74)

            rows = []

            for seed in seeds:
                result = evaluate(
                    seed,
                    severity,
                    scene_path,
                    variant,
                )

                rows.append(result)

                print(
                    f"seed={seed} "
                    f"success={result['success']} "
                    f"current="
                    f"{result['current_fork_attempted']} "
                    f"alternate="
                    f"{result['alternate_fork_attempted']} "
                    f"recovery="
                    f"{result['recovery_attempts']}",
                    flush=True,
                )

            successes = sum(
                r["success"]
                for r in rows
            )

            key = f"{severity:.1f}x"

            report["variants"][
                variant
            ][key] = {
                "successes": successes,
                "total": len(rows),
                "success_rate":
                    successes / len(rows),
                "results": rows,
            }

            print(
                f"\n{variant} {key}: "
                f"{successes}/{len(rows)} "
                f"({100*successes/len(rows):.1f}%)"
            )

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
