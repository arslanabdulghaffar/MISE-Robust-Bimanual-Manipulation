"""Diagnostic trace of fork-recovery exhaustion under robustness stress.

No controller behavior is changed. The existing fork handler is wrapped only
to record why a recovery was scheduled or rejected.
"""

from __future__ import annotations

import json
from pathlib import Path

from mise.full_task import FullTaskController
from mise.telemetry import atomic_json, utc_now

from research_perception_visibility_ceiling import evaluate
from research_robustness_severity import build_scene_once


CASES = {
    2.0: [
        3013,
    ],
    3.0: [
        3007, 3011, 3012, 3027, 3035, 3044, 3050,
        3054, 3073, 3076, 3087, 3094, 3098,
    ],
    4.0: [
        3011, 3020, 3035, 3039, 3045, 3046, 3050,
        3054, 3063, 3071, 3073, 3076, 3080, 3084,
        3086, 3087, 3089, 3094, 3095, 3096, 3099,
        3100,
    ],
}


TRACE = []

ORIGINAL_HANDLE_FORK_FAILURE = (
    FullTaskController._handle_fork_failure
)


def traced_handle_fork_failure(self, detection):
    step = self.active_step

    now = float(self.env.data.time)
    step_elapsed = now - float(self._step_started)

    arm_a = tuple(
        candidate
        for candidate in self._recovery_candidates
        if candidate.arm == "A"
    )

    untried = tuple(
        candidate
        for candidate in arm_a
        if (
            candidate.name,
            candidate.arm,
        ) not in self._attempted_recoveries
    )

    within_step_timeout = tuple(
        candidate
        for candidate in untried
        if (
            step_elapsed
            + candidate.duration_s
            <= step.timeout_s
        )
    )

    supervisor_step_attempts = int(
        self._supervisor.attempts.get(
            step.id,
            0,
        )
    )

    if supervisor_step_attempts >= self._supervisor.max_attempts:
        preclassification = (
            "per_skill_recovery_budget_exhausted"
        )
    elif not untried:
        preclassification = (
            "fork_candidate_already_attempted"
        )
    elif not within_step_timeout:
        preclassification = (
            "fork_step_timeout_filter"
        )
    elif (
        now
        + min(c.duration_s for c in within_step_timeout)
        > self._supervisor.episode_budget_s
    ):
        preclassification = (
            "episode_budget_filter"
        )
    else:
        preclassification = (
            "candidate_available"
        )

    row = {
        "episode_id": self.episode_id,
        "step_id": int(step.id),
        "sim_time_s": now,
        "step_elapsed_s": step_elapsed,
        "step_timeout_s": float(step.timeout_s),

        "global_recovery_attempts_before":
            int(self.recovery_attempts),

        "fork_step_recovery_attempts_before":
            supervisor_step_attempts,

        "attempted_recoveries_before": [
            list(item)
            for item in sorted(
                self._attempted_recoveries
            )
        ],

        "fork_candidates": [
            candidate.name
            for candidate in arm_a
        ],

        "untried_fork_candidates": [
            candidate.name
            for candidate in untried
        ],

        "within_step_timeout": [
            candidate.name
            for candidate in within_step_timeout
        ],

        "preclassification":
            preclassification,

        "detection_xy": [
            float(v)
            for v in detection.xy
        ],

        "heading_radians":
            (
                None
                if detection.heading_radians is None
                else float(
                    detection.heading_radians
                )
            ),
    }

    try:
        result = ORIGINAL_HANDLE_FORK_FAILURE(
            self,
            detection,
        )

        row["handler_outcome"] = (
            "recovery_scheduled"
        )

        row[
            "global_recovery_attempts_after"
        ] = int(self.recovery_attempts)

        row[
            "fork_step_recovery_attempts_after"
        ] = int(
            self._supervisor.attempts.get(
                step.id,
                0,
            )
        )

        row["selected_candidate"] = (
            None
            if self._pending_recovery is None
            else self._pending_recovery[0].name
        )

        return result

    except ValueError as exc:
        row["handler_outcome"] = (
            "recovery_rejected"
        )

        row["error"] = str(exc)

        row[
            "global_recovery_attempts_after"
        ] = int(self.recovery_attempts)

        row[
            "fork_step_recovery_attempts_after"
        ] = int(
            self._supervisor.attempts.get(
                step.id,
                0,
            )
        )

        raise

    finally:
        TRACE.append(row)


def main():
    FullTaskController._handle_fork_failure = (
        traced_handle_fork_failure
    )

    scene_path = build_scene_once()

    results = {}

    try:
        for severity, seeds in CASES.items():
            key = f"{severity:.1f}x"
            results[key] = []

            print()
            print("=" * 76)
            print(f"FORK TRACE {key}")
            print("=" * 76)

            for seed in seeds:
                result = evaluate(
                    seed,
                    severity,
                    scene_path,
                )

                results[key].append(result)

                episode_id = (
                    f"visibility-ceiling-"
                    f"{severity:.1f}x-{seed}"
                )

                episode_trace = [
                    row
                    for row in TRACE
                    if row["episode_id"]
                    == episode_id
                ]

                print(
                    f"seed={seed} "
                    f"success={result['success']} "
                    f"fork_calls={len(episode_trace)} "
                    f"trace="
                    + ",".join(
                        row["preclassification"]
                        for row in episode_trace
                    ),
                    flush=True,
                )

    finally:
        FullTaskController._handle_fork_failure = (
            ORIGINAL_HANDLE_FORK_FAILURE
        )

    report = {
        "schema_version":
            "mise.research.fork-recovery-trace.v1",

        "created_at":
            utc_now(),

        "diagnostic_only":
            True,

        "controller_modified":
            False,

        "cases":
            CASES,

        "results":
            results,

        "fork_trace":
            TRACE,
    }

    output = Path(
        "artifacts/research/"
        "fork_recovery_trace.json"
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
