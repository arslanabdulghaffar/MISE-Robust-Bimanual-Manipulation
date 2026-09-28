"""Run the pre-registered 8C confirmation with the frozen 8C evaluator.

Only orchestration and checkpointing live here. Each physical episode is run by
the committed `research_handoff_stability_dwell.evaluate` implementation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml

from mise.telemetry import atomic_json, utc_now
from research_handoff_stability_dwell import (
    DWELL_SECONDS,
    THRESHOLD_PATH,
    VARIANTS,
    build_scene_once,
    evaluate,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "eval/research/handoff_dwell_confirm_protocol.yaml"
OUTPUT_PATH = ROOT / "artifacts/research/handoff_dwell_confirm_100.json"
EXPERIMENT_SOURCE = ROOT / "scripts/research_handoff_stability_dwell.py"
EXPECTED_SOURCE_SHA256 = "7a9579e7bb0d81ffc73fbfa2939ccb078d04b717d58cb6286dd2906a0050c8a7"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_frozen_protocol() -> tuple[dict, list[int], float, int]:
    protocol = yaml.safe_load(PROTOCOL_PATH.read_text())
    if protocol.get("schema_version") != "mise.research.handoff-dwell-confirmatory-protocol.v1":
        raise ValueError("unexpected confirmatory protocol schema")
    if protocol.get("status") != "frozen_before_confirmatory_outcomes":
        raise ValueError("confirmatory protocol is not frozen")
    population = protocol["population"]
    seed_file = ROOT / population["seed_file"]
    seeds = [int(seed) for seed in yaml.safe_load(seed_file.read_text())["required"]]
    if seeds != list(range(7001, 7101)) or len(seeds) != population["episodes_per_variant"]:
        raise ValueError("confirmatory seed block differs from the frozen 7001-7100 block")
    if tuple(protocol["variants"]) != VARIANTS:
        raise ValueError("confirmatory variants differ from the committed 8C evaluator")
    if float(protocol["intervention"]["stabilization_dwell_seconds"]) != DWELL_SECONDS:
        raise ValueError("dwell duration differs from the committed 8C evaluator")
    if protocol["primary_analysis"]["comparison"] != ["baseline", "gated_dwell"]:
        raise ValueError("primary comparison differs from the frozen protocol")
    if sha256(EXPERIMENT_SOURCE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("committed 8C episode evaluator source has changed")

    readiness = yaml.safe_load((ROOT / protocol["readiness"]["source"]).read_text())
    threshold = float(readiness["threshold"])
    window = int(readiness["window_frames"])
    if threshold != float(protocol["readiness"]["secure_if_std_lte"]):
        raise ValueError("readiness threshold differs from frozen protocol")
    if window != int(protocol["readiness"]["window_frames"]):
        raise ValueError("readiness window differs from frozen protocol")
    if float(population["severity"]) != 2.0 or int(population["control_step_budget"]) != 7500:
        raise ValueError("severity or control budget differs from frozen protocol")
    return protocol, seeds, threshold, window


def summarize(rows: list[dict]) -> dict:
    reached = sum(bool(row["reached_handoff"]) for row in rows)
    certified = sum(bool(row["handoff_complete"]) for row in rows if row["reached_handoff"])
    successes = sum(bool(row["full_task_success"]) for row in rows)
    return {
        "episodes": len(rows),
        "reached_handoff": reached,
        "certified_handoffs": certified,
        "handoff_rate_given_reached": certified / reached if reached else None,
        "full_task_successes": successes,
        "full_task_success_rate": successes / len(rows) if rows else None,
        "dwell_episodes": sum(bool(row["handoff_dwell_count"]) for row in rows),
        "results": rows,
    }


def make_report(protocol: dict, seeds: list[int], threshold: float, window: int) -> dict:
    return {
        "schema_version": "mise.research.handoff-stability-dwell.v1",
        "study_type": "confirmatory",
        "development_only": False,
        "status": "running",
        "created_at": utc_now(),
        "completed_at": None,
        "protocol_file": str(PROTOCOL_PATH.relative_to(ROOT)),
        "protocol_sha256": sha256(PROTOCOL_PATH),
        "episode_evaluator_source_sha256": sha256(EXPERIMENT_SOURCE),
        "severity": float(protocol["population"]["severity"]),
        "seeds": seeds,
        "frozen_threshold": threshold,
        "readiness_window_frames": window,
        "stabilization_dwell_s": DWELL_SECONDS,
        "threshold_reapplied_after_dwell": False,
        "runtime_policy_inputs": ["robot_joint_positions", "commanded action history"],
        "privileged_policy_input": False,
        "variants": {variant: summarize([]) for variant in VARIANTS},
    }


def validate_checkpoint(report: dict, protocol: dict, seeds: list[int]) -> None:
    if report.get("status") != "running" or report.get("study_type") != "confirmatory":
        raise ValueError("only an incomplete confirmatory checkpoint can be resumed")
    if report.get("protocol_sha256") != sha256(PROTOCOL_PATH):
        raise ValueError("checkpoint protocol hash mismatch")
    if report.get("episode_evaluator_source_sha256") != sha256(EXPERIMENT_SOURCE):
        raise ValueError("checkpoint evaluator source hash mismatch")
    if report.get("seeds") != seeds or set(report.get("variants", {})) != set(VARIANTS):
        raise ValueError("checkpoint seeds or variant order mismatch")
    for variant in VARIANTS:
        rows = report["variants"][variant]["results"]
        expected_prefix = seeds[: len(rows)]
        if [row["seed"] for row in rows] != expected_prefix:
            raise ValueError(f"{variant} checkpoint is not a seed-ordered prefix")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    protocol, seeds, threshold, window = load_frozen_protocol()
    if args.validate_only:
        print(f"Frozen confirmation protocol valid: {len(seeds)} seeds, {len(VARIANTS)} variants")
        return

    if OUTPUT_PATH.exists():
        if not args.resume:
            raise FileExistsError(f"{OUTPUT_PATH} exists; use --resume only for an incomplete checkpoint")
        report = json.loads(OUTPUT_PATH.read_text())
        validate_checkpoint(report, protocol, seeds)
    elif args.resume:
        raise FileNotFoundError(f"no checkpoint exists at {OUTPUT_PATH}")
    else:
        report = make_report(protocol, seeds, threshold, window)
        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(OUTPUT_PATH, report)

    scene_path = build_scene_once()
    severity = float(protocol["population"]["severity"])
    for variant in VARIANTS:
        rows = report["variants"][variant]["results"]
        for seed in seeds[len(rows) :]:
            result = evaluate(seed, severity, scene_path, variant, threshold, window)
            rows.append(result)
            report["variants"][variant] = summarize(rows)
            atomic_json(OUTPUT_PATH, report)
            print(f"completed {variant} seed {seed} ({len(rows)}/{len(seeds)})", flush=True)

    report["status"] = "complete"
    report["completed_at"] = utc_now()
    atomic_json(OUTPUT_PATH, report)
    print(f"Completed {len(seeds) * len(VARIANTS)} confirmatory episodes: {OUTPUT_PATH}")
    for variant in VARIANTS:
        result = report["variants"][variant]
        print(
            f"{variant}: handoff={result['certified_handoffs']}/{result['reached_handoff']}, "
            f"full_task={result['full_task_successes']}/{result['episodes']}, "
            f"dwell={result['dwell_episodes']}"
        )


if __name__ == "__main__":
    main()
