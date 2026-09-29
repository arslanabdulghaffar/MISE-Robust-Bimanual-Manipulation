"""Evaluate five frozen VLA checkpoints on the audited fresh test-only holdout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import torch
import yaml

from evaluate_vla_planner_causal import predict
from evaluate_vla_planner_test import classification_metrics
from mise.learning.vla_planner import VLAPlanner, VLAPlannerConfig


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_fresh_holdout_protocol.yaml"
DATA = ROOT / "data/vla_planner_fresh_holdout_v1"
AUDIT = ROOT / "artifacts/research/vla_fresh_holdout_audit.json"
CAUSAL_SCRIPT = ROOT / "scripts/evaluate_vla_planner_causal.py"
OUTPUT = ROOT / "artifacts/research/vla_fresh_holdout_per_seed"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs() -> tuple[dict, dict, list[dict]]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    audit = json.loads(AUDIT.read_text())
    if protocol["status"] != "frozen_before_source_collection":
        raise ValueError("fresh protocol not frozen")
    if audit["protocol_sha256"] != sha256(PROTOCOL) or not audit["exact_overlap_free"]:
        raise ValueError("fresh dataset has not passed the frozen exact-overlap audit")
    if audit["fresh_records_sha256"] != sha256(DATA / "records.jsonl"):
        raise ValueError("fresh holdout records changed after audit")
    if audit["fresh_metadata_sha256"] != sha256(DATA / "metadata.json"):
        raise ValueError("fresh holdout metadata changed after audit")
    if sha256(CAUSAL_SCRIPT) != protocol["outcomes"]["causal_evaluator_sha256"]:
        raise ValueError("frozen causal evaluator changed")
    records = [json.loads(line) for line in (DATA / "records.jsonl").read_text().splitlines() if line]
    represented = sorted({int(row["seed"]) for row in records})
    if not records or len(records) != audit["fresh_examples"] or represented != audit["represented_seed_ids"]:
        raise ValueError("audited fresh test population changed")
    if any(row["split"] != "test" for row in records):
        raise ValueError("fresh holdout contains non-test records")
    return protocol, audit, records


def evaluate_seed(seed: int, protocol: dict, audit: dict, records: list[dict], device: str) -> dict:
    checkpoint = ROOT / protocol["frozen_models"]["directory_pattern"].format(seed=seed)
    digest = sha256(checkpoint)
    if digest != protocol["frozen_models"]["train_seed_checkpoint_sha256"][seed]:
        raise ValueError(f"seed {seed}: frozen checkpoint hash mismatch")
    directory = OUTPUT / f"seed_{seed}"
    if directory.exists():
        raise FileExistsError(f"refusing to overwrite {directory}")

    start = time.monotonic()
    payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
    config = VLAPlannerConfig(**payload["config"])
    if config.classes != 7:
        raise ValueError("frozen seven-label design changed")
    model = VLAPlanner(config, pretrained_backbone=False)
    model.load_state_dict(payload["model"])
    model.to(device).eval()
    predictions, labels = predict(model, DATA, records, config, device)
    normal_wall = time.monotonic() - start
    by_seed = defaultdict(list)
    for index, row in enumerate(records):
        by_seed[int(row["seed"])].append(index)
    per_trajectory = {}
    for trajectory, indices in sorted(by_seed.items()):
        metrics = classification_metrics([predictions[i] for i in indices], [labels[i] for i in indices], 7)
        failures = Counter(labels[i] for i in indices if predictions[i] != labels[i])
        metrics.update({
            "trajectory_id": f"test-{trajectory}",
            "record_count": len(indices),
            "all_examples_correct": not failures,
            "failures_by_true_class": {str(label): failures[label] for label in range(7)},
        })
        per_trajectory[str(trajectory)] = metrics
    frame_metrics = classification_metrics(predictions, labels, 7)
    del model
    if device.startswith("cuda"):
        torch.cuda.empty_cache()

    # The original causal evaluator writes beside --model. A temporary hardlink
    # preserves its exact intervention code without touching old model reports.
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"mise-vla-fresh-{seed}-", dir=OUTPUT.parent) as temporary:
        linked = Path(temporary) / "checkpoint.pt"
        os.link(checkpoint, linked)
        subprocess.run(
            [sys.executable, str(CAUSAL_SCRIPT), "--data", str(DATA),
             "--model", str(linked), "--device", device],
            cwd=ROOT, check=True, stdout=subprocess.DEVNULL,
        )
        causal = json.loads((Path(temporary) / "causal_test_results.json").read_text())
    causal_wall = time.monotonic() - start
    if causal["normal_test_accuracy"] != frame_metrics["accuracy"]:
        raise ValueError(f"seed {seed}: normal and causal evaluations disagree")
    if causal["visual_test"]["samples"] != audit["fresh_unique_image_paths"]:
        raise ValueError(f"seed {seed}: visual causal population mismatch")
    if causal["language_test"]["same_image_pairs"] != audit["fresh_unique_image_paths"]:
        raise ValueError(f"seed {seed}: language causal population mismatch")
    if sha256(checkpoint) != digest:
        raise ValueError(f"seed {seed}: checkpoint changed during evaluation")
    result = {
        "schema_version": "mise.research.vla-fresh-holdout-seed.v1",
        "training_seed": seed,
        "checkpoint": str(checkpoint.relative_to(ROOT)),
        "checkpoint_sha256": digest,
        "checkpoint_epoch": payload["epoch"],
        "protocol_sha256": sha256(PROTOCOL),
        "audit_sha256": sha256(AUDIT),
        "fresh_records_sha256": audit["fresh_records_sha256"],
        "split": "test",
        "independent_represented_trajectories": len(by_seed),
        "frame_command_metrics": frame_metrics,
        "per_trajectory": per_trajectory,
        "causal": causal,
        "runtime": {"normal_evaluation_wall_seconds": normal_wall,
                    "causal_evaluation_wall_seconds": causal_wall,
                    "device": device},
    }
    directory.mkdir(parents=True)
    (directory / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    protocol, audit, records = check_inputs()
    seeds = list(protocol["frozen_models"]["train_seed_checkpoint_sha256"])
    if args.seed is not None:
        if args.seed not in seeds:
            raise ValueError("seed outside frozen checkpoint set")
        seeds = [args.seed]
    for seed in seeds:
        result = evaluate_seed(seed, protocol, audit, records, args.device)
        print(json.dumps({"seed": seed, "accuracy": result["frame_command_metrics"]["accuracy"],
                          "perfect_trajectories": sum(row["all_examples_correct"] for row in result["per_trajectory"].values()),
                          "represented_trajectories": result["independent_represented_trajectories"],
                          "runtime": result["runtime"]}), flush=True)


if __name__ == "__main__":
    main()
