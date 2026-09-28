"""Fixed held-out test metrics, with trajectory rather than frame independence."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import torch

from evaluate_vla_planner_causal import predict
from mise.learning.vla_planner import VLAPlanner, VLAPlannerConfig


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classification_metrics(predictions: list[int], labels: list[int], classes: int) -> dict:
    if not labels or len(predictions) != len(labels):
        raise ValueError("nonempty equal-length predictions and labels required")
    confusion = [[0 for _ in range(classes)] for _ in range(classes)]
    for prediction, label in zip(predictions, labels):
        if not (0 <= prediction < classes and 0 <= label < classes):
            raise ValueError("prediction or label outside frozen class range")
        confusion[label][prediction] += 1
    per_class = {}
    for label in range(classes):
        tp = confusion[label][label]
        support = sum(confusion[label])
        predicted = sum(confusion[actual][label] for actual in range(classes))
        precision = tp / predicted if predicted else 0.0
        recall = tp / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[str(label)] = {
            "support": support,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    return {
        "examples": len(labels),
        "accuracy": sum(prediction == label for prediction, label in zip(predictions, labels)) / len(labels),
        "macro_recall": sum(row["recall"] for row in per_class.values()) / classes,
        "macro_f1": sum(row["f1"] for row in per_class.values()) / classes,
        "per_class": per_class,
        "confusion_matrix_true_rows_predicted_columns": confusion,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/vla_planner_v1"))
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()
    output = args.model.parent / "test_metrics.json"
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")

    records = [json.loads(line) for line in (args.data / "records.jsonl").read_text().splitlines() if line]
    test = [row for row in records if row["split"] == "test"]
    if len(test) != 1665 or sorted({row["seed"] for row in test}) != [62000, 62002, 62003, 62004]:
        raise ValueError("fixed represented test split changed")
    payload = torch.load(args.model, map_location="cpu", weights_only=True)
    config = VLAPlannerConfig(**payload["config"])
    model = VLAPlanner(config, pretrained_backbone=False)
    model.load_state_dict(payload["model"])
    model.to(args.device).eval()
    predictions, labels = predict(model, args.data, test, config, args.device)
    per_trajectory_indices = defaultdict(list)
    for index, row in enumerate(test):
        per_trajectory_indices[int(row["seed"])].append(index)
    result = {
        "schema_version": "mise.research.vla-test-metrics.v1",
        "checkpoint": str(args.model),
        "checkpoint_sha256": sha256(args.model),
        "checkpoint_epoch": payload["epoch"],
        "records_sha256": sha256(args.data / "records.jsonl"),
        "split": "test",
        "independent_test_trajectories": len(per_trajectory_indices),
        "frame_command_metrics": classification_metrics(predictions, labels, config.classes),
        "per_trajectory": {
            str(seed): classification_metrics(
                [predictions[i] for i in indices],
                [labels[i] for i in indices],
                config.classes,
            )
            for seed, indices in sorted(per_trajectory_indices.items())
        },
    }
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {output}")
    print(json.dumps({
        "accuracy": result["frame_command_metrics"]["accuracy"],
        "macro_recall": result["frame_command_metrics"]["macro_recall"],
        "macro_f1": result["frame_command_metrics"]["macro_f1"],
        "independent_test_trajectories": result["independent_test_trajectories"],
    }, indent=2))


if __name__ == "__main__":
    main()
