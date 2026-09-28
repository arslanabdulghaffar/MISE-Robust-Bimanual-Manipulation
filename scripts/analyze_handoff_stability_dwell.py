"""Audit and summarize the frozen 8C matched-seed development comparison.

This reads existing results only. It does not tune the dwell, threshold, seeds,
controller, or evaluator. A replay can be checked against the original run.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import Counter
from pathlib import Path


VARIANTS = ("baseline", "always_dwell", "gated_dwell")
REPLAY_FIELDS = (
    "seed",
    "reached_handoff",
    "handoff_complete",
    "full_task_success",
    "failure",
    "completed_steps",
    "recovery_attempts",
    "handoff_dwell_count",
    "direct_object_write",
)


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float]:
    if total == 0:
        raise ValueError("Wilson interval requires at least one observation")
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    half_width = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return [center - half_width, center + half_width]


def exact_mcnemar_p(rescues: int, losses: int) -> float:
    discordant = rescues + losses
    if discordant == 0:
        return 1.0
    tail = sum(math.comb(discordant, k) for k in range(min(rescues, losses) + 1))
    return min(1.0, 2 * tail / (2**discordant))


def indexed_rows(report: dict) -> dict[str, dict[int, dict]]:
    if report.get("schema_version") != "mise.research.handoff-stability-dwell.v1":
        raise ValueError("unexpected result schema")
    if tuple(sorted(report.get("variants", {}))) != tuple(sorted(VARIANTS)):
        raise ValueError("expected baseline, always_dwell, and gated_dwell")
    seeds = report.get("seeds", [])
    if len(seeds) != len(set(seeds)) or not seeds:
        raise ValueError("seed list is empty or contains duplicates")
    if report.get("threshold_reapplied_after_dwell") is not False:
        raise ValueError("threshold must only be applied to the original grasp")

    indexed = {}
    for variant in VARIANTS:
        rows = report["variants"][variant]["results"]
        by_seed = {row["seed"]: row for row in rows}
        if len(rows) != len(by_seed) or set(by_seed) != set(seeds):
            raise ValueError(f"{variant} has missing or duplicate matched seeds")
        if any(row["direct_object_write"] for row in rows):
            raise ValueError(f"{variant} has a direct object-state write")
        expected_dwell = 0 if variant == "baseline" else 1 if variant == "always_dwell" else None
        if expected_dwell is not None and any(
            row["handoff_dwell_count"] != expected_dwell for row in rows
        ):
            raise ValueError(f"{variant} violates its intervention schedule")
        if variant == "gated_dwell" and any(
            row["handoff_dwell_count"] != int(not row["initial_readiness"]["secure"])
            for row in rows
        ):
            raise ValueError("gated intervention disagrees with frozen readiness")
        indexed[variant] = by_seed
    return indexed


def analyze(report: dict, replay: dict | None = None) -> dict:
    rows = indexed_rows(report)
    seeds = report["seeds"]
    baseline = rows["baseline"]

    summary = {
        "source_schema_version": report["schema_version"],
        "source_created_at": report["created_at"],
        "development_only": True,
        "severity": report["severity"],
        "seeds": seeds,
        "frozen_threshold": report["frozen_threshold"],
        "readiness_window_frames": report["readiness_window_frames"],
        "dwell_seconds": report["stabilization_dwell_s"],
        "variants": {},
        "paired_vs_baseline": {},
    }

    for variant in VARIANTS:
        current = rows[variant]
        reached = [seed for seed in seeds if current[seed]["reached_handoff"]]
        certified = sum(current[seed]["handoff_complete"] for seed in reached)
        success = sum(current[seed]["full_task_success"] for seed in seeds)
        dwell_count = sum(current[seed]["handoff_dwell_count"] for seed in seeds)
        summary["variants"][variant] = {
            "episodes": len(seeds),
            "reached_handoff": len(reached),
            "certified_handoffs": certified,
            "handoff_rate_given_reached": certified / len(reached),
            "handoff_wilson95_given_reached": wilson(certified, len(reached)),
            "full_task_successes": success,
            "dwell_interventions": dwell_count,
            "nominal_inserted_dwell_seconds": dwell_count * report["stabilization_dwell_s"],
            "failure_reasons": dict(Counter(
                current[seed]["failure"] for seed in seeds if current[seed]["failure"]
            )),
            "mean_simulation_seconds": statistics.mean(
                current[seed]["simulation_seconds"] for seed in seeds
            ),
            "mean_wall_seconds": statistics.mean(
                current[seed]["wall_seconds"] for seed in seeds
            ),
        }

        if variant == "baseline":
            continue
        comparable = [
            seed for seed in seeds
            if baseline[seed]["reached_handoff"] and current[seed]["reached_handoff"]
        ]
        rescued = [
            seed for seed in comparable
            if not baseline[seed]["handoff_complete"] and current[seed]["handoff_complete"]
        ]
        lost = [
            seed for seed in comparable
            if baseline[seed]["handoff_complete"] and not current[seed]["handoff_complete"]
        ]
        untouched = [seed for seed in comparable if not current[seed]["handoff_dwell_count"]]
        summary["paired_vs_baseline"][variant] = {
            "seeds_reaching_handoff_in_both": len(comparable),
            "rescued_seeds": rescued,
            "lost_seeds": lost,
            "exact_mcnemar_two_sided_p": exact_mcnemar_p(len(rescued), len(lost)),
            "absolute_handoff_rate_difference": (len(rescued) - len(lost)) / len(comparable),
            "untreated_seeds": untouched,
            "untreated_outcomes_and_sim_time_match_baseline": all(
                current[seed]["handoff_complete"] == baseline[seed]["handoff_complete"]
                and current[seed]["full_task_success"] == baseline[seed]["full_task_success"]
                and current[seed]["simulation_seconds"] == baseline[seed]["simulation_seconds"]
                for seed in untouched
            ),
            "mean_total_simulation_time_delta_seconds": statistics.mean(
                current[seed]["simulation_seconds"] - baseline[seed]["simulation_seconds"]
                for seed in seeds
            ),
            "mean_wall_time_delta_seconds_descriptive_only": statistics.mean(
                current[seed]["wall_seconds"] - baseline[seed]["wall_seconds"]
                for seed in seeds
            ),
        }

    if replay is not None:
        replay_rows = indexed_rows(replay)
        mismatches = []
        for variant in VARIANTS:
            for seed in seeds:
                for field in REPLAY_FIELDS:
                    if rows[variant][seed][field] != replay_rows[variant][seed][field]:
                        mismatches.append({"variant": variant, "seed": seed, "field": field})
        summary["replay"] = {
            "created_at": replay["created_at"],
            "compared_rows": len(seeds) * len(VARIANTS),
            "core_field_mismatches": mismatches,
            "core_fields_identical": not mismatches,
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path(
        "artifacts/research/handoff_stability_dwell_dev_20.json"
    ))
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.loads(args.input.read_text())
    replay = json.loads(args.replay.read_text()) if args.replay else None
    summary = analyze(report, replay)
    rendered = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    print(rendered)


if __name__ == "__main__":
    main()
