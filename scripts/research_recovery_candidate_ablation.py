"""Research ablation: isolate visual localization from recovery candidate selection."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import yaml

from mise.evaluation import wilson_interval
from mise.full_task import (
    FullTaskController,
    FullTaskEvaluator,
    create_full_env,
)
from mise.planner import RuleBasedPlanner
from mise.supervisor import RecoveryCandidate
from mise.telemetry import atomic_json, utc_now
from mise.types import RecoverabilityVerdict


DIRECT = RecoveryCandidate(
    "arm_B_direct_table_regrasp",
    RecoverabilityVerdict.RETRY,
    "B",
    .95,
    14.0,
    True,
    True,
    True,
    True,
    1,
)

CAUTIOUS = RecoveryCandidate(
    "arm_B_cautious_table_regrasp",
    RecoverabilityVerdict.RETRY,
    "B",
    .90,
    16.5,
    True,
    True,
    True,
    True,
    1,
    extra_cost=.5,
)


VARIANTS = {
    "direct_only": (DIRECT,),
    "cautious_only": (CAUTIOUS,),
}


def evaluate(seed: int, candidates: tuple[RecoveryCandidate, ...]) -> dict:
    started = time.monotonic()

    env = create_full_env(seed)

    try:
        plan = RuleBasedPlanner().plan("Set the table.")

        controller = FullTaskController(
            env,
            plan,
            recovery_mode="adaptive",
            recovery_candidates=candidates,
            episode_id=f"research-candidate-{seed}",
            memory_write=False,
        )

        evaluator = FullTaskEvaluator(env)

        object_addresses = []

        for name in ("plate", "fork", "spoon", "mug"):
            start = env.model.joint(f"{name}_free").qposadr[0]
            object_addresses.extend(range(start, start + 7))

        direct_object_write = False

        for _ in range(7500):
            before = env.data.qpos[object_addresses].copy()

            action = controller.advance()

            if not np.array_equal(
                before,
                env.data.qpos[object_addresses],
            ):
                direct_object_write = True
                break

            if controller.done or controller.failed_reason:
                break

            env.step(action, observe=False)
            evaluator.update(env.data)

        success = bool(
            controller.done
            and evaluator.success
            and not direct_object_write
        )

        failure = controller.failed_reason

        if not success and not failure:

            if direct_object_write:
                failure = "Controller modified free-object state."

            elif not controller.done:
                failure = "Controller did not finish within evaluation budget."

            elif evaluator.snapshot:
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

                failure = (
                    "Independent evaluation failed: "
                    + ", ".join(unmet or ["unknown"])
                )

            else:
                failure = "No independent evaluation snapshot."

        return {
            "seed": seed,
            "success": success,
            "failure": failure,
            "completed_steps": list(controller.completed_steps),
            "recovery_attempts": controller.recovery_attempts,
            "simulation_seconds": float(env.data.time),
            "wall_seconds": time.monotonic() - started,
            "direct_object_write": direct_object_write,
        }

    finally:
        env.close()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seeds",
        type=Path,
        default=Path("eval/research/baseline_100.yaml"),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/research/recovery_candidate_ablation_100.json"
        ),
    )

    args = parser.parse_args()

    seeds = [
        int(seed)
        for seed in yaml.safe_load(
            args.seeds.read_text()
        )["required"]
    ]

    report = {
        "schema_version":
            "mise.research.recovery-candidate-ablation.v1",

        "created_at": utc_now(),

        "description":
            "Matched-seed recovery candidate ablation.",

        "variants": {},
    }

    for name, candidates in VARIANTS.items():

        print("\n" + "=" * 70)
        print(name.upper())
        print("=" * 70)

        results = []

        for seed in seeds:

            result = evaluate(seed, candidates)

            results.append(result)

            print(
                f"variant={name} "
                f"seed={seed} "
                f"success={result['success']} "
                f"recovery={result['recovery_attempts']}",
                flush=True,
            )

        successes = sum(
            bool(result["success"])
            for result in results
        )

        report["variants"][name] = {
            "successes": successes,
            "total": len(results),
            "success_rate": successes / len(results),
            "wilson95": wilson_interval(
                successes,
                len(results),
            ),
            "results": results,
        }

        print(
            f"\n{name}: "
            f"{successes}/{len(results)} "
            f"({100 * successes / len(results):.1f}%)"
        )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    atomic_json(args.output, report)

    print("\nWrote:", args.output)


if __name__ == "__main__":
    main()
