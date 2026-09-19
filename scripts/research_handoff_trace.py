"""Diagnostic trace of physical spoon handoff failures.

No controller behavior is modified. The independent evaluator's handoff state
machine and physical contact evidence are recorded for previously observed
handoff-failure episodes.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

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

ROBUSTNESS_RESULT = Path(
    "artifacts/research/robustness_severity_100.json"
)


def failing_cases():
    data = json.loads(
        ROBUSTNESS_RESULT.read_text()
    )

    cases = {}

    for key in ("1.0x", "2.0x", "3.0x", "4.0x"):
        severity = float(key[:-1])

        seeds = [
            int(row["seed"])
            for row in data["variants"][key]["results"]
            if (
                not row["success"]
                and row["failure"]
                and "physical_handoff"
                in row["failure"]
            )
        ]

        cases[severity] = seeds

    return cases


def evaluate(seed, severity, scene_path):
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
                f"handoff-trace-"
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

        trace = []
        held_counter = Counter()
        visited_phases = set()

        previous_phase = None
        previous_held = None
        previous_supported = None
        previous_complete = False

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

            independent = evaluator.evaluator

            contacts = independent._contacts(
                env.data
            )

            spoon_held = tuple(
                sorted(
                    contacts["held"]["spoon"]
                )
            )

            spoon_supported = bool(
                contacts["supported"]["spoon"]
            )

            evaluator.update(
                env.data
            )

            phase = (
                evaluator.evaluator._handoff_phase
            )

            complete = bool(
                evaluator.evaluator._handoff_complete
            )

            visited_phases.add(phase)
            held_counter[str(spoon_held)] += 1

            changed = (
                phase != previous_phase
                or spoon_held != previous_held
                or spoon_supported != previous_supported
                or complete != previous_complete
            )

            if changed:
                trace.append({
                    "time_s":
                        float(env.data.time),

                    "controller_step":
                        (
                            None
                            if controller.active_step is None
                            else int(
                                controller.active_step.id
                            )
                        ),

                    "controller_phase":
                        controller.phase,

                    "evaluator_handoff_phase":
                        phase,

                    "spoon_held_by":
                        list(spoon_held),

                    "spoon_supported":
                        spoon_supported,

                    "handoff_complete":
                        complete,
                })

            previous_phase = phase
            previous_held = spoon_held
            previous_supported = spoon_supported
            previous_complete = complete

        snapshot = evaluator.snapshot

        return {
            "seed": int(seed),
            "severity": float(severity),

            "controller_done":
                bool(controller.done),

            "controller_failure":
                controller.failed_reason,

            "independent_success":
                bool(evaluator.success),

            "handoff_complete":
                bool(
                    snapshot.handoff_complete
                    if snapshot
                    else False
                ),

            "final_handoff_phase":
                (
                    snapshot.evidence[
                        "handoff_phase"
                    ]
                    if snapshot
                    else None
                ),

            "visited_handoff_phases":
                sorted(visited_phases),

            "held_pattern_frames":
                dict(held_counter),

            "trace":
                trace,

            "completed_steps":
                list(controller.completed_steps),

            "direct_object_write":
                direct_object_write,

            "wall_seconds":
                time.monotonic() - started,
        }

    finally:
        env.close()


def classify(row):
    phases = set(
        row["visited_handoff_phases"]
    )

    if row["handoff_complete"]:
        return "handoff_completed"

    if "A_holds" not in phases:
        return "A_never_secured_spoon"

    if "both_hold" not in phases:
        return "B_never_established_dual_grasp"

    if "B_retains" not in phases:
        return "B_never_retained_after_A_release"

    return "B_retention_seen_but_not_certified"


def main():
    cases = failing_cases()
    scene_path = build_scene_once()

    rows = []

    for severity, seeds in cases.items():

        print()
        print("=" * 72)
        print(
            f"HANDOFF TRACE "
            f"{severity:.1f}x "
            f"({len(seeds)} episodes)"
        )
        print("=" * 72)

        for seed in seeds:

            row = evaluate(
                seed,
                severity,
                scene_path,
            )

            row["classification"] = classify(
                row
            )

            rows.append(row)

            print(
                f"seed={seed} "
                f"class={row['classification']} "
                f"final="
                f"{row['final_handoff_phase']}",
                flush=True,
            )

    report = {
        "schema_version":
            "mise.research.handoff-trace.v1",

        "created_at":
            utc_now(),

        "diagnostic_only":
            True,

        "controller_modified":
            False,

        "source_cases":
            str(ROBUSTNESS_RESULT),

        "results":
            rows,
    }

    output = Path(
        "artifacts/research/"
        "handoff_trace.json"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    atomic_json(
        output,
        report,
    )

    print()
    print("Wrote:", output)


if __name__ == "__main__":
    main()
