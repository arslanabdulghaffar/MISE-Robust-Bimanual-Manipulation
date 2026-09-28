"""Aggregate the frozen five-seed VLA study without treating frames as trials."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_reproducibility_five_seed_protocol.yaml"
MODELS = ROOT / "artifacts/models/vla_planner_multiseed"
OUTPUT = ROOT / "artifacts/research/vla_five_seed_reproducibility.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe(values: list[float]) -> dict:
    return {
        "mean": statistics.mean(values),
        "sample_standard_deviation": statistics.stdev(values),
        "minimum": min(values),
        "maximum": max(values),
        "n_training_seeds": len(values),
    }


def analyze(models_dir: Path) -> dict:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "ready_frozen_before_five_seed_outcomes":
        raise ValueError("five-seed protocol was not frozen ready")
    seeds = protocol["training"]["seeds"]
    rows = []
    for seed in seeds:
        directory = models_dir / f"seed_{seed}"
        checkpoint = directory / "checkpoint.pt"
        train = json.loads((directory / "training_provenance.json").read_text())["provenance"]
        test = json.loads((directory / "test_metrics.json").read_text())
        causal = json.loads((directory / "causal_test_results.json").read_text())
        timing = json.loads((directory / "evaluation_runtime.json").read_text())
        if train["seed"] != seed or train["epochs"] != 12 or train["batch_size"] != 128:
            raise ValueError(f"seed {seed}: training condition mismatch")
        if train["train_only_class_counts"] != protocol["training"]["frozen_train_class_counts"]:
            raise ValueError(f"seed {seed}: train-only class counts differ")
        if train["training_script_sha256"] != protocol["training"]["corrected_script_sha256"]:
            raise ValueError(f"seed {seed}: training implementation changed")
        if train["records_sha256"] != protocol["dataset"]["records_sha256"]:
            raise ValueError(f"seed {seed}: dataset changed")
        if train["dataset_metadata_sha256_provenance_only"] != protocol["dataset"]["metadata_sha256"]:
            raise ValueError(f"seed {seed}: metadata changed")
        if train["checkpoint_sha256"] != sha256(checkpoint) or test["checkpoint_sha256"] != sha256(checkpoint):
            raise ValueError(f"seed {seed}: checkpoint hash mismatch")
        if test["independent_test_trajectories"] != 4 or test["frame_command_metrics"]["examples"] != 1665:
            raise ValueError(f"seed {seed}: represented test population mismatch")
        if causal["split"] != "test" or causal["visual_test"]["samples"] != 555 or causal["language_test"]["same_image_pairs"] != 555:
            raise ValueError(f"seed {seed}: causal evaluation population mismatch")
        if causal["normal_test_accuracy"] != test["frame_command_metrics"]["accuracy"]:
            raise ValueError(f"seed {seed}: normal test evaluators disagree")
        if timing["seed"] != seed:
            raise ValueError(f"seed {seed}: evaluation timing mismatch")
        rows.append({
            "seed": seed,
            "checkpoint_path": str(checkpoint.relative_to(ROOT)),
            "checkpoint_sha256": sha256(checkpoint),
            "training_provenance": train,
            "test": test,
            "causal": causal,
            "evaluation_wall_seconds": timing,
        })

    extract = {
        "best_validation_macro_recall": lambda r: r["training_provenance"]["best_validation_macro_recall"],
        "final_validation_macro_recall": lambda r: r["training_provenance"]["final_epoch_validation_macro_recall"],
        "test_accuracy": lambda r: r["test"]["frame_command_metrics"]["accuracy"],
        "test_macro_recall": lambda r: r["test"]["frame_command_metrics"]["macro_recall"],
        "test_macro_f1": lambda r: r["test"]["frame_command_metrics"]["macro_f1"],
        "normal_full_task_accuracy": lambda r: r["causal"]["visual_test"]["normal_full_task_accuracy"],
        "different_phase_image_accuracy": lambda r: r["causal"]["visual_test"]["different_phase_image_accuracy"],
        "visual_causal_drop": lambda r: r["causal"]["visual_test"]["causal_drop"],
        "matching_command_accuracy": lambda r: r["causal"]["language_test"]["matching_command_accuracy"],
        "blocked_command_accuracy": lambda r: r["causal"]["language_test"]["blocked_command_accuracy"],
        "paired_command_switch_accuracy": lambda r: r["causal"]["language_test"]["paired_command_switch_accuracy"],
        "training_wall_seconds": lambda r: r["training_provenance"]["training_wall_seconds"],
        "test_evaluation_wall_seconds": lambda r: r["evaluation_wall_seconds"]["test_wall_seconds"],
        "causal_evaluation_wall_seconds": lambda r: r["evaluation_wall_seconds"]["causal_wall_seconds"],
    }
    return {
        "schema_version": "mise.research.vla-five-seed-reproducibility.v1",
        "protocol": str(PROTOCOL.relative_to(ROOT)),
        "protocol_sha256": sha256(PROTOCOL),
        "test_split_previously_inspected": True,
        "independent_train_trajectories": 20,
        "independent_validation_trajectories": 5,
        "independent_represented_test_trajectories": 4,
        "frame_command_test_examples": 1665,
        "model_seeds": seeds,
        "per_seed": rows,
        "across_model_seed": {name: describe([float(get(row)) for row in rows]) for name, get in extract.items()},
        "inference_warning": "Model seeds and correlated frame/command examples are not independent task trajectories.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", type=Path, default=MODELS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    report = analyze(args.models.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {args.output}")
    print(json.dumps(report["across_model_seed"], indent=2))


if __name__ == "__main__":
    main()
