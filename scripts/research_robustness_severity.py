"""Matched-seed robustness evaluation under increasing scene perturbation."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from runpy import run_path

import numpy as np
import yaml

from mise.evaluation import wilson_interval
from mise.full_task import (
    FullSceneRandomization,
    FullTaskController,
    FullTaskEvaluator,
)
from mise.manipulation import HOME
from mise.planner import RuleBasedPlanner
from mise.sim import BimanualTableEnv, ROOT
from mise.telemetry import atomic_json, utc_now


COMMAND = "Set the table."

SEVERITIES = (1.0, 2.0, 3.0, 4.0)

BASE_LIMITS = {
    "plate": 0.006,
    "mug": 0.006,
    "spoon": 0.003,
    "fork": 0.003,
}


def build_scene_once() -> Path:
    return run_path(
        str(ROOT / "scripts/build_full_scene.py")
    )["build_full_scene"]()


def create_scaled_env(
    seed: int,
    severity: float,
    scene_path: Path,
):
    env = BimanualTableEnv(
        seed=seed,
        scene_path=scene_path,
        randomize=False,
        initial_observation=False,
    )

    env.data.qpos[env._arm_qpos.ravel()] = HOME
    env.data.ctrl[env._arm_ctrl.ravel()] = HOME

    rng = np.random.default_rng(seed)

    offsets = {}

    for name, base_limit in BASE_LIMITS.items():
        limit = base_limit * severity

        offset = tuple(
            float(v)
            for v in rng.uniform(
                -limit,
                limit,
                size=2,
            )
        )

        offsets[name] = offset

    # Preserve the exact same random draw structure
    # as the original full-task environment.
    base_mass_scale = float(
        rng.uniform(0.97, 1.03)
    )

    base_friction_scale = float(
        rng.uniform(0.95, 1.05)
    )

    mass_scale = (
        1.0
        + severity
        * (base_mass_scale - 1.0)
    )

    friction_scale = (
        1.0
        + severity
        * (base_friction_scale - 1.0)
    )

    for name, offset in offsets.items():

        address = env.model.joint(
            f"{name}_free"
        ).qposadr[0]

        env.data.qpos[
            address:address + 2
        ] += offset

        body = env.model.body(name).id

        env.model.body_mass[
            body
        ] *= mass_scale

        env.model.body_inertia[
            body
        ] *= mass_scale

        env.model.geom_friction[
            env.model.geom_bodyid == body
        ] *= friction_scale

    env.last_randomization = FullSceneRandomization(
        object_offsets_m=offsets,
        mass_scale=mass_scale,
        friction_scale=friction_scale,
        suite=f"research_severity_{severity:.1f}x",
        feasibility_filter=(
            "Matched deterministic randomization "
            "scaled from the validated full-task envelope."
        ),
        limitations=(
            "Simulation-only perturbation.",
            "Primitive objects and fixed visual fiducials remain unchanged.",
            "Severity scaling does not establish real-world generalization.",
        ),
    )

    env._mj.mj_forward(
        env.model,
        env.data,
    )

    # Same settling budget as the original environment.
    for _ in range(300):
        env._mj.mj_step(
            env.model,
            env.data,
        )

    return env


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
        plan = RuleBasedPlanner().plan(
            COMMAND
        )

        controller = FullTaskController(
            env,
            plan,
            recovery_mode="adaptive",
            episode_id=(
                f"robustness-{severity}x-{seed}"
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

        failure = controller.failed_reason

        if not success and not failure:

            if direct_object_write:
                failure = (
                    "Controller modified "
                    "free-object state."
                )

            elif not controller.done:
                failure = (
                    "Controller did not finish "
                    "within evaluation budget."
                )

            elif evaluator.snapshot:

                snapshot = evaluator.snapshot

                unmet = [
                    f"placement:{name}"
                    for name, valid
                    in snapshot.objects_in_goal.items()
                    if not valid
                ]

                if not snapshot.drawer_open:
                    unmet.append(
                        "drawer_open"
                    )

                if not snapshot.handoff_complete:
                    unmet.append(
                        "physical_handoff"
                    )

                unmet.extend(
                    snapshot.violations
                )

                failure = (
                    "Independent evaluation failed: "
                    + ", ".join(
                        unmet or ["unknown"]
                    )
                )

            else:
                failure = (
                    "No independent "
                    "evaluation snapshot."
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
            "randomization": {
                "object_offsets_m":
                    env.last_randomization.object_offsets_m,
                "mass_scale":
                    env.last_randomization.mass_scale,
                "friction_scale":
                    env.last_randomization.friction_scale,
            },
        }

    finally:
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
            "robustness_severity_100.json"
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
            "mise.research.robustness.v1",
        "created_at": utc_now(),
        "command": COMMAND,
        "severities": list(SEVERITIES),
        "variants": {},
    }

    for severity in SEVERITIES:

        print()
        print("=" * 72)
        print(
            f"SEVERITY {severity:.1f}x"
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

            print(
                f"severity={severity:.1f}x "
                f"seed={seed} "
                f"success={result['success']} "
                f"recovery="
                f"{result['recovery_attempts']}",
                flush=True,
            )

        successes = sum(
            bool(r["success"])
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
            "results": results,
        }

        print(
            f"\n{key}: "
            f"{successes}/{len(results)} "
            f"({100*successes/len(results):.1f}%)"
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
