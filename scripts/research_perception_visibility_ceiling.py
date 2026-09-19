"""Diagnostic upper bound for utensil visibility failures.

Normal RGB localization is always used when it succeeds.

Privileged MuJoCo geometry is used ONLY when RGB utensil localization fails
specifically because the spoon/fork is not sufficiently visible.

This experiment is diagnostic only. It is NOT a deployable MISE policy and
must not be reported as normal sensor-based execution.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import yaml

import mise.full_task as full_task
from mise.contact_vision import Detection
from mise.evaluation import wilson_interval
from mise.full_task import FullTaskController, FullTaskEvaluator
from mise.planner import RuleBasedPlanner
from mise.telemetry import atomic_json, utc_now

from research_robustness_severity import (
    SEVERITIES,
    build_scene_once,
    create_scaled_env,
)


COMMAND = "Set the table."


def privileged_utensil_detection(env, name: str) -> Detection:
    """Exact pose of the colored utensil handle geometry."""

    geom_id = env.model.geom(name).id

    position = np.asarray(
        env.data.geom_xpos[geom_id],
        dtype=float,
    )

    rotation = np.asarray(
        env.data.geom_xmat[geom_id],
        dtype=float,
    ).reshape(3, 3)

    # Colored handle box has its long dimension on local Y.
    axis = rotation[:, 1]

    axis_error = float(
        np.rad2deg(
            np.arctan2(
                abs(axis[0]),
                abs(axis[1]),
            )
        )
    )

    # Match the heading convention used by the RGB PCA detector.
    heading = float(
        (
            np.arctan2(
                axis[0],
                axis[1],
            )
            + np.pi / 2
        )
        % np.pi
        - np.pi / 2
    )

    return Detection(
        xy=(
            float(position[0]),
            float(position[1]),
        ),
        pixels=0,
        centroid=(0.0, 0.0),
        axis_error_degrees=axis_error,
        heading_radians=heading,
    )


def classify_failure(
    controller,
    evaluator,
    direct_object_write,
):
    if controller.failed_reason:
        return controller.failed_reason

    if direct_object_write:
        return "Controller modified free-object state."

    if not controller.done:
        return (
            "Controller did not finish "
            "within evaluation budget."
        )

    if evaluator.snapshot:
        snapshot = evaluator.snapshot

        unmet = [
            f"placement:{name}"
            for name, valid
            in snapshot.objects_in_goal.items()
            if not valid
        ]

        if not snapshot.drawer_open:
            unmet.append("drawer_open")

        if not snapshot.handoff_complete:
            unmet.append("physical_handoff")

        unmet.extend(snapshot.violations)

        return (
            "Independent evaluation failed: "
            + ", ".join(unmet or ["unknown"])
        )

    return "No independent evaluation snapshot."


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

    original_locator = full_task.locate_utensil

    counts = {
        "rgb_success": 0,
        "oracle_fallback": 0,
        "oracle_spoon": 0,
        "oracle_fork": 0,
    }

    def fallback_locator(
        rgb,
        name: str,
        *,
        in_drawer: bool,
    ):
        try:
            detection = original_locator(
                rgb,
                name,
                in_drawer=in_drawer,
            )

            counts["rgb_success"] += 1

            return detection

        except ValueError as exc:
            message = str(exc)

            expected = (
                f"The {name} is not sufficiently "
                f"visible in RGB."
            )

            # Only visibility failures receive privileged help.
            # Any other perception/controller error remains untouched.
            if message != expected:
                raise

            counts["oracle_fallback"] += 1
            counts[f"oracle_{name}"] += 1

            return privileged_utensil_detection(
                env,
                name,
            )

    full_task.locate_utensil = fallback_locator

    try:
        plan = RuleBasedPlanner().plan(
            COMMAND
        )

        controller = FullTaskController(
            env,
            plan,
            recovery_mode="adaptive",
            episode_id=(
                f"visibility-ceiling-"
                f"{severity:.1f}x-{seed}"
            ),
            memory_write=False,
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
            "success": success,
            "failure": failure,
            "completed_steps":
                list(controller.completed_steps),
            "recovery_attempts":
                controller.recovery_attempts,
            "simulation_seconds":
                float(env.data.time),
            "wall_seconds":
                time.monotonic() - started,
            "direct_object_write":
                direct_object_write,
            "localization_counts":
                counts.copy(),
        }

    finally:
        full_task.locate_utensil = original_locator
        env.close()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seeds",
        type=Path,
        default=Path(
            "eval/research/robustness_100.yaml"
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/research/"
            "perception_visibility_ceiling_100.json"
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
            "mise.research.perception-visibility-ceiling.v1",

        "created_at":
            utc_now(),

        "diagnostic_only":
            True,

        "policy_claim_allowed":
            False,

        "intervention":
            (
                "Normal RGB utensil localization is retained. "
                "Exact simulator geometry is substituted only "
                "when RGB reports insufficient utensil visibility."
            ),

        "severities":
            list(SEVERITIES),

        "variants": {},
    }

    for severity in SEVERITIES:

        print()
        print("=" * 72)
        print(
            f"RGB + ORACLE VISIBILITY FALLBACK "
            f"{severity:.1f}x"
        )
        print("=" * 72)

        results = []

        for seed in seeds:

            result = evaluate(
                seed,
                severity,
                scene_path,
            )

            results.append(result)

            c = result[
                "localization_counts"
            ]

            print(
                f"severity={severity:.1f}x "
                f"seed={seed} "
                f"success={result['success']} "
                f"fallbacks={c['oracle_fallback']} "
                f"recovery={result['recovery_attempts']}",
                flush=True,
            )

        successes = sum(
            bool(r["success"])
            for r in results
        )

        fallback_episodes = sum(
            r["localization_counts"][
                "oracle_fallback"
            ] > 0
            for r in results
        )

        fallback_calls = sum(
            r["localization_counts"][
                "oracle_fallback"
            ]
            for r in results
        )

        key = f"{severity:.1f}x"

        report["variants"][key] = {
            "severity": severity,
            "successes": successes,
            "total": len(results),
            "success_rate":
                successes / len(results),
            "wilson95":
                wilson_interval(
                    successes,
                    len(results),
                ),
            "episodes_using_oracle_fallback":
                fallback_episodes,
            "oracle_fallback_calls":
                fallback_calls,
            "results":
                results,
        }

        print()
        print(
            f"{key}: "
            f"{successes}/{len(results)} "
            f"({100*successes/len(results):.1f}%)"
        )

        print(
            "Episodes requiring oracle fallback:",
            f"{fallback_episodes}/{len(results)}",
        )

        print(
            "Total oracle fallback calls:",
            fallback_calls,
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
