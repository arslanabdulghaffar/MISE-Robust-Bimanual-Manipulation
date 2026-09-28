"""Apply the pre-registered paired analysis to Experiment 8C confirmation.

The analysis population, primary endpoint, and test are specified in
eval/research/handoff_dwell_confirm_protocol.yaml. No control policy is loaded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "eval/research/handoff_dwell_confirm_protocol.yaml"
RESULT_PATH = ROOT / "artifacts/research/handoff_dwell_confirm_100.json"
ANALYSIS_PATH = ROOT / "artifacts/research/handoff_dwell_confirm_100_analysis.json"
VARIANTS = ("baseline", "always_dwell", "gated_dwell")
PAIRS = (("baseline", "gated_dwell"), ("baseline", "always_dwell"),
         ("gated_dwell", "always_dwell"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson(successes: int, total: int) -> list[float] | None:
    if total == 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    half_width = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [center - half_width, center + half_width]


def exact_mcnemar_p(first_only: int, second_only: int) -> float:
    discordant = first_only + second_only
    if discordant == 0:
        return 1.0
    tail = sum(math.comb(discordant, k) for k in range(min(first_only, second_only) + 1))
    return min(1.0, 2 * tail / (2**discordant))


def load_and_validate(result_path: Path) -> tuple[dict, dict, list[int], dict[str, dict[int, dict]]]:
    report = json.loads(result_path.read_text())
    protocol = yaml.safe_load(PROTOCOL_PATH.read_text())
    seeds = list(range(7001, 7101))
    if report.get("schema_version") != "mise.research.handoff-stability-dwell.v1":
        raise ValueError("unexpected result schema")
    if report.get("study_type") != "confirmatory" or report.get("development_only") is not False:
        raise ValueError("result is not marked as confirmatory")
    if report.get("status") != "complete" or not report.get("completed_at"):
        raise ValueError("all confirmatory episodes must finish before analysis")
    if report.get("protocol_sha256") != sha256(PROTOCOL_PATH):
        raise ValueError("result was not run under the frozen protocol hash")
    if report.get("seeds") != seeds or tuple(protocol["variants"]) != VARIANTS:
        raise ValueError("seeds or variants differ from the frozen protocol")
    if report.get("frozen_threshold") != protocol["readiness"]["secure_if_std_lte"]:
        raise ValueError("readiness threshold differs from the frozen protocol")
    if report.get("stabilization_dwell_s") != protocol["intervention"]["stabilization_dwell_seconds"]:
        raise ValueError("dwell duration differs from the frozen protocol")
    if report.get("readiness_window_frames") != protocol["readiness"]["window_frames"]:
        raise ValueError("readiness window differs from the frozen protocol")
    if report.get("threshold_reapplied_after_dwell") is not False:
        raise ValueError("frozen readiness threshold was reapplied")
    if set(report.get("variants", {})) != set(VARIANTS):
        raise ValueError("missing confirmatory variant")

    indexed = {}
    for variant in VARIANTS:
        rows = report["variants"][variant]["results"]
        by_seed = {int(row["seed"]): row for row in rows}
        if len(rows) != len(seeds) or len(by_seed) != len(seeds) or set(by_seed) != set(seeds):
            raise ValueError(f"{variant} has missing or duplicated seeds")
        for seed, row in by_seed.items():
            if row["variant"] != variant or row["severity"] != protocol["population"]["severity"]:
                raise ValueError(f"{variant} seed {seed} has wrong condition metadata")
            if row["handoff_complete"] and not row["reached_handoff"]:
                raise ValueError(f"{variant} seed {seed} certified handoff without reaching it")
            if variant == "baseline" and row["handoff_dwell_count"] != 0:
                raise ValueError(f"baseline seed {seed} received a dwell")
            if variant == "always_dwell":
                expected = int(row["initial_readiness"] is not None)
                if row["handoff_dwell_count"] != expected:
                    raise ValueError(f"always-dwell seed {seed} has an incorrect intervention count")
            if variant == "gated_dwell":
                readiness = row["initial_readiness"]
                expected = int(bool(readiness) and not readiness["secure"])
                if row["handoff_dwell_count"] != expected:
                    raise ValueError(f"gated-dwell seed {seed} disagrees with frozen readiness")
        indexed[variant] = by_seed
    return report, protocol, seeds, indexed


def summarize_variant(rows: dict[int, dict], seeds: list[int], dwell_seconds: float) -> dict:
    reached = [seed for seed in seeds if rows[seed]["reached_handoff"]]
    certified = sum(bool(rows[seed]["handoff_complete"]) for seed in reached)
    task_success = sum(bool(rows[seed]["full_task_success"]) for seed in seeds)
    interventions = sum(int(rows[seed]["handoff_dwell_count"]) for seed in seeds)
    return {
        "episodes": len(seeds),
        "reached_handoff": len(reached),
        "certified_handoffs": certified,
        "handoff_rate_given_reached": certified / len(reached) if reached else None,
        "handoff_wilson95_given_reached": wilson(certified, len(reached)),
        "full_task_successes": task_success,
        "full_task_success_rate": task_success / len(seeds),
        "full_task_wilson95": wilson(task_success, len(seeds)),
        "dwell_interventions": interventions,
        "nominal_inserted_dwell_simulation_seconds": interventions * dwell_seconds,
        "recovery_attempts_total": sum(int(rows[seed]["recovery_attempts"]) for seed in seeds),
        "recovery_attempts_mean": statistics.mean(rows[seed]["recovery_attempts"] for seed in seeds),
        "direct_object_write_seeds": [seed for seed in seeds if rows[seed]["direct_object_write"]],
        "failure_taxonomy": dict(Counter(
            rows[seed]["failure"] for seed in seeds if rows[seed]["failure"]
        )),
        "mean_total_simulation_seconds": statistics.mean(rows[seed]["simulation_seconds"] for seed in seeds),
        "mean_wall_seconds_descriptive_only": statistics.mean(rows[seed]["wall_seconds"] for seed in seeds),
    }


def paired_table(first: dict[int, dict], second: dict[int, dict], seeds: list[int], field: str) -> dict:
    both = [seed for seed in seeds if first[seed][field] and second[seed][field]]
    first_only = [seed for seed in seeds if first[seed][field] and not second[seed][field]]
    second_only = [seed for seed in seeds if not first[seed][field] and second[seed][field]]
    neither = [seed for seed in seeds if not first[seed][field] and not second[seed][field]]
    first_success = len(both) + len(first_only)
    second_success = len(both) + len(second_only)
    n = len(seeds)
    return {
        "n": n,
        "first_successes": first_success,
        "second_successes": second_success,
        "first_rate": first_success / n if n else None,
        "second_rate": second_success / n if n else None,
        "first_wilson95": wilson(first_success, n),
        "second_wilson95": wilson(second_success, n),
        "absolute_percentage_point_difference_second_minus_first": (
            100 * (second_success - first_success) / n if n else None
        ),
        "both_success_seeds": both,
        "first_only_seeds": first_only,
        "second_only_seeds": second_only,
        "both_fail_seeds": neither,
        "both_success": len(both),
        "first_only": len(first_only),
        "second_only": len(second_only),
        "both_fail": len(neither),
        "exact_two_sided_mcnemar_p": exact_mcnemar_p(len(first_only), len(second_only)),
    }


def paired_timings(first: dict[int, dict], second: dict[int, dict], seeds: list[int]) -> dict:
    return {
        "mean_total_simulation_seconds_delta_second_minus_first": statistics.mean(
            second[seed]["simulation_seconds"] - first[seed]["simulation_seconds"] for seed in seeds
        ),
        "median_total_simulation_seconds_delta_second_minus_first": statistics.median(
            second[seed]["simulation_seconds"] - first[seed]["simulation_seconds"] for seed in seeds
        ),
        "mean_wall_seconds_delta_second_minus_first_descriptive_only": statistics.mean(
            second[seed]["wall_seconds"] - first[seed]["wall_seconds"] for seed in seeds
        ),
        "median_wall_seconds_delta_second_minus_first_descriptive_only": statistics.median(
            second[seed]["wall_seconds"] - first[seed]["wall_seconds"] for seed in seeds
        ),
    }


def analyze(result_path: Path) -> dict:
    report, protocol, seeds, rows = load_and_validate(result_path)
    summary = {
        "schema_version": "mise.research.handoff-dwell-confirmatory-analysis.v1",
        "source_result": str(result_path.relative_to(ROOT)),
        "source_result_sha256": sha256(result_path),
        "protocol": str(PROTOCOL_PATH.relative_to(ROOT)),
        "protocol_sha256": sha256(PROTOCOL_PATH),
        "confirmatory": True,
        "seeds": seeds,
        "severity": report["severity"],
        "primary_comparison": "baseline_vs_gated_dwell",
        "variants": {
            variant: summarize_variant(rows[variant], seeds, report["stabilization_dwell_s"])
            for variant in VARIANTS
        },
        "paired_comparisons": {},
        "per_seed": [],
    }

    for first_name, second_name in PAIRS:
        first, second = rows[first_name], rows[second_name]
        mismatches = [seed for seed in seeds if first[seed]["reached_handoff"] != second[seed]["reached_handoff"]]
        common_reached = [seed for seed in seeds if first[seed]["reached_handoff"] and second[seed]["reached_handoff"]]
        key = f"{first_name}_vs_{second_name}"
        summary["paired_comparisons"][key] = {
            "first_variant": first_name,
            "second_variant": second_name,
            "reach_handoff_mismatch_seeds": mismatches,
            "reach_handoff_status_identical": not mismatches,
            "handoff_population": "common_reached_seeds" if mismatches else "all_matched_reached_seeds",
            "handoff": paired_table(first, second, common_reached, "handoff_complete"),
            "full_task_all_100": paired_table(first, second, seeds, "full_task_success"),
            "timing_all_100": paired_timings(first, second, seeds),
            "dwell_intervention_difference_second_minus_first": sum(
                second[seed]["handoff_dwell_count"] - first[seed]["handoff_dwell_count"]
                for seed in seeds
            ),
        }

    primary = summary["paired_comparisons"]["baseline_vs_gated_dwell"]["handoff"]
    summary["primary_inferential_result"] = {
        "effect_percentage_points": primary["absolute_percentage_point_difference_second_minus_first"],
        "exact_two_sided_mcnemar_p": primary["exact_two_sided_mcnemar_p"],
        "pre_registered_significance_pass": (
            primary["n"] > 0
            and primary["absolute_percentage_point_difference_second_minus_first"] > 0
            and primary["exact_two_sided_mcnemar_p"] < 0.05
        ),
        "reach_mismatch_requires_qualification": bool(
            summary["paired_comparisons"]["baseline_vs_gated_dwell"]["reach_handoff_mismatch_seeds"]
        ),
    }

    for seed in seeds:
        summary["per_seed"].append({
            "seed": seed,
            "variants": {
                variant: {
                    field: rows[variant][seed][field]
                    for field in (
                        "reached_handoff", "handoff_complete", "full_task_success",
                        "handoff_dwell_count", "recovery_attempts", "direct_object_write",
                        "failure", "simulation_seconds", "wall_seconds",
                    )
                }
                for variant in VARIANTS
            },
        })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=RESULT_PATH)
    parser.add_argument("--output", type=Path, default=ANALYSIS_PATH)
    args = parser.parse_args()
    summary = analyze(args.input.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"Wrote confirmatory matched analysis: {args.output}")
    print(json.dumps(summary["primary_inferential_result"], indent=2))


if __name__ == "__main__":
    main()
