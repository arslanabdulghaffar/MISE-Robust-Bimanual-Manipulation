"""Run fixed normal-test and causal evaluators for one frozen model seed."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_reproducibility_five_seed_protocol.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "ready_frozen_before_five_seed_outcomes":
        raise ValueError("five-seed protocol not frozen ready")
    if args.seed not in protocol["training"]["seeds"]:
        raise ValueError("seed outside frozen five-seed study")
    causal_script = ROOT / protocol["causal_evaluation"]["evaluator"]
    if sha256(causal_script) != protocol["causal_evaluation"]["evaluator_sha256_at_freeze"]:
        raise ValueError("frozen causal evaluator changed")
    directory = ROOT / "artifacts/models/vla_planner_multiseed" / f"seed_{args.seed}"
    checkpoint = directory / "checkpoint.pt"
    training = json.loads((directory / "training_provenance.json").read_text())["provenance"]
    if training["seed"] != args.seed or training["checkpoint_sha256"] != sha256(checkpoint):
        raise ValueError("wrong or changed validation-selected checkpoint")
    for name in ("test_metrics.json", "causal_test_results.json", "evaluation_runtime.json"):
        if (directory / name).exists():
            raise FileExistsError(f"refusing to overwrite {directory / name}")

    test_script = ROOT / "scripts/evaluate_vla_planner_test.py"
    if sha256(test_script) != protocol["training"]["test_evaluator_sha256"]:
        raise ValueError("frozen test evaluator changed")
    command_common = ["--data", str(ROOT / protocol["dataset"]["directory"]),
                      "--model", str(checkpoint), "--device", args.device]
    started = time.monotonic()
    subprocess.run([sys.executable, str(test_script), *command_common], cwd=ROOT, check=True)
    test_wall = time.monotonic() - started
    started = time.monotonic()
    subprocess.run([sys.executable, str(causal_script), *command_common], cwd=ROOT, check=True)
    causal_wall = time.monotonic() - started
    output = {
        "seed": args.seed,
        "checkpoint_sha256": sha256(checkpoint),
        "test_evaluator_sha256": sha256(test_script),
        "causal_evaluator_sha256": sha256(causal_script),
        "test_wall_seconds": test_wall,
        "causal_wall_seconds": causal_wall,
    }
    (directory / "evaluation_runtime.json").write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
