"""Aggregate fresh VLA holdout results with model and trajectory units separate."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_fresh_holdout_protocol.yaml"
AUDIT = ROOT / "artifacts/research/vla_fresh_holdout_audit.json"
PER_SEED = ROOT / "artifacts/research/vla_fresh_holdout_per_seed"
OUTPUT = ROOT / "artifacts/research/vla_fresh_holdout_five_seed.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe(values: list[float], unit: str) -> dict:
    return {"mean": statistics.mean(values),
            "sample_standard_deviation": statistics.stdev(values) if len(values) > 1 else None,
            "minimum": min(values), "maximum": max(values), "n": len(values), "unit": unit}


def wilson95(successes: int, trials: int) -> dict:
    if trials < 1 or not 0 <= successes <= trials:
        raise ValueError("invalid Wilson denominator")
    z = 1.959963984540054
    p = successes / trials
    denom = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denom
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denom
    return {"successes": successes, "trials": trials, "proportion": p,
            "wilson_95_lower": 0.0 if successes == 0 else max(0.0, center - half),
            "wilson_95_upper": 1.0 if successes == trials else min(1.0, center + half)}


def analyze() -> dict:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    audit = json.loads(AUDIT.read_text())
    if audit["protocol_sha256"] != sha256(PROTOCOL) or not audit["exact_overlap_free"]:
        raise ValueError("fresh audit does not match frozen protocol")
    seeds = list(protocol["frozen_models"]["train_seed_checkpoint_sha256"])
    trajectories = [str(seed) for seed in audit["represented_seed_ids"]]
    rows = []
    for seed in seeds:
        row = json.loads((PER_SEED / f"seed_{seed}" / "result.json").read_text())
        checkpoint = ROOT / row["checkpoint"]
        if row["training_seed"] != seed or row["checkpoint_sha256"] != sha256(checkpoint):
            raise ValueError(f"seed {seed}: checkpoint provenance mismatch")
        if row["checkpoint_sha256"] != protocol["frozen_models"]["train_seed_checkpoint_sha256"][seed]:
            raise ValueError(f"seed {seed}: checkpoint not frozen")
        if row["audit_sha256"] != sha256(AUDIT) or row["fresh_records_sha256"] != audit["fresh_records_sha256"]:
            raise ValueError(f"seed {seed}: evaluated a different holdout")
        if sorted(row["per_trajectory"], key=int) != trajectories:
            raise ValueError(f"seed {seed}: trajectory population mismatch")
        if row["frame_command_metrics"]["examples"] != audit["fresh_examples"]:
            raise ValueError(f"seed {seed}: frame/command denominator mismatch")
        if row["causal"]["normal_test_accuracy"] != row["frame_command_metrics"]["accuracy"]:
            raise ValueError(f"seed {seed}: normal causal/metric disagreement")
        rows.append(row)

    getters = {
        "accuracy": lambda r: r["frame_command_metrics"]["accuracy"],
        "macro_recall": lambda r: r["frame_command_metrics"]["macro_recall"],
        "macro_f1": lambda r: r["frame_command_metrics"]["macro_f1"],
        "normal_full_task_accuracy": lambda r: r["causal"]["visual_test"]["normal_full_task_accuracy"],
        "different_phase_image_accuracy": lambda r: r["causal"]["visual_test"]["different_phase_image_accuracy"],
        "visual_causal_drop": lambda r: r["causal"]["visual_test"]["causal_drop"],
        "matching_command_accuracy": lambda r: r["causal"]["language_test"]["matching_command_accuracy"],
        "blocked_command_accuracy": lambda r: r["causal"]["language_test"]["blocked_command_accuracy"],
        "paired_command_switch_accuracy": lambda r: r["causal"]["language_test"]["paired_command_switch_accuracy"],
        "normal_evaluation_wall_seconds": lambda r: r["runtime"]["normal_evaluation_wall_seconds"],
        "causal_evaluation_wall_seconds": lambda r: r["runtime"]["causal_evaluation_wall_seconds"],
    }
    model_variation = {name: describe([float(getter(row)) for row in rows], "training_seed")
                       for name, getter in getters.items()}
    perfect_by_model = {str(row["training_seed"]): wilson95(
        sum(metric["all_examples_correct"] for metric in row["per_trajectory"].values()), len(trajectories))
        for row in rows}
    trajectory_mean_accuracy = {trajectory: statistics.mean(
        row["per_trajectory"][trajectory]["accuracy"] for row in rows) for trajectory in trajectories}
    trajectory_variation = {
        "model_mean_accuracy_by_trajectory": trajectory_mean_accuracy,
        "across_independent_trajectory_mean_accuracy": describe(list(trajectory_mean_accuracy.values()), "source_trajectory"),
        "per_model_trajectory_accuracy": {str(row["training_seed"]): describe(
            [row["per_trajectory"][trajectory]["accuracy"] for trajectory in trajectories], "source_trajectory")
            for row in rows},
        "perfect_trajectory_proportion_per_model": perfect_by_model,
        "perfect_for_all_five_models": wilson95(sum(
            all(row["per_trajectory"][trajectory]["all_examples_correct"] for row in rows)
            for trajectory in trajectories), len(trajectories)),
    }
    figure_data = {
        "panel_a_accuracy_heatmap": {"training_seeds": seeds, "source_trajectory_seeds": [int(t) for t in trajectories],
            "accuracy_rows": [[row["per_trajectory"][t]["accuracy"] for t in trajectories] for row in rows]},
        "panel_b_visual_intervention": [{"training_seed": row["training_seed"],
            "normal_full_task_accuracy": row["causal"]["visual_test"]["normal_full_task_accuracy"],
            "different_phase_image_accuracy": row["causal"]["visual_test"]["different_phase_image_accuracy"],
            "causal_drop": row["causal"]["visual_test"]["causal_drop"]} for row in rows],
        "panel_c_language_intervention": [{"training_seed": row["training_seed"],
            **{key: row["causal"]["language_test"][key] for key in (
                "matching_command_accuracy", "blocked_command_accuracy", "paired_command_switch_accuracy")}}
            for row in rows],
        "panel_d_per_class": [{"training_seed": row["training_seed"],
            "per_class": row["frame_command_metrics"]["per_class"],
            "confusion_matrix_true_rows_predicted_columns": row["frame_command_metrics"]["confusion_matrix_true_rows_predicted_columns"]}
            for row in rows],
    }
    source_outcomes = audit["source_outcomes"]
    return {
        "schema_version": "mise.research.vla-fresh-holdout-five-seed.v1",
        "protocol_sha256": sha256(PROTOCOL), "audit_sha256": sha256(AUDIT),
        "fresh_records_sha256": audit["fresh_records_sha256"],
        "planned_source_trajectories": audit["planned_trajectories"],
        "successful_source_trajectories": audit["successful_source_trajectories"],
        "failed_source_trajectories": audit["failed_source_trajectories"],
        "represented_holdout_trajectories": len(trajectories),
        "source_outcomes": source_outcomes,
        "source_collection_wall_seconds_sum": sum(row["source_wall_seconds"] for row in source_outcomes),
        "fresh_frame_command_examples": audit["fresh_examples"],
        "fresh_unique_images": audit["fresh_unique_image_paths"],
        "training_seeds": seeds,
        "per_model_seed": rows,
        "model_seed_variation": model_variation,
        "trajectory_variation": trajectory_variation,
        "figure_data": figure_data,
        "inference_warning": "Five model seeds and fresh source trajectories are distinct variation axes. Frames and three commands per image are dependent observations; no frame-level significance tests are used.",
    }


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUTPUT}")
    report = analyze()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {OUTPUT}")
    print(json.dumps({"represented": report["represented_holdout_trajectories"],
                      "accuracy": report["model_seed_variation"]["accuracy"],
                      "all_five_perfect": report["trajectory_variation"]["perfect_for_all_five_models"]}, indent=2))


if __name__ == "__main__":
    main()
