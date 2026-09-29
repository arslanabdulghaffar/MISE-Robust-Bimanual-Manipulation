"""Frozen paired Phase 4 analysis; this script never loads a policy or simulator."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

import yaml
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_closed_loop_50_protocol.yaml"
RESULT = ROOT / "artifacts/research/vla_closed_loop_50.json"
OUTPUT = ROOT / "artifacts/research/vla_closed_loop_50_analysis.json"
VARIANTS = ("ungated", "oracle", "vla_42", "vla_123", "vla_2026", "vla_3407", "vla_7777")
LEARNED = VARIANTS[2:]
CATEGORIES = ("success", "vla_gate_failure", "physical_controller_failure", "mixed_other")
PHASES = {1: "drawer_mug", 2: "plate", 3: "spoon_retrieval", 4: "handoff", 5: "spoon_placement", 6: "fork_placement"}
REASONS = ("eligible_phase", "completed_phase_progress", "rejected")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson95(successes: int, total: int) -> list[float]:
    if total < 1 or not 0 <= successes <= total:
        raise ValueError("invalid binomial denominator")
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [0.0 if successes == 0 else max(0.0, center - half),
            1.0 if successes == total else min(1.0, center + half)]


def exact_mcnemar_p(control_only: int, learned_only: int) -> float:
    if min(control_only, learned_only) < 0:
        raise ValueError("negative transition count")
    discordant = control_only + learned_only
    tail = sum(math.comb(discordant, k) for k in range(min(control_only, learned_only) + 1))
    return min(1.0, 2 * tail / 2**discordant) if discordant else 1.0


def holm_adjust(p_values: dict[str, float]) -> dict[str, float]:
    ordered = sorted(p_values, key=lambda key: (p_values[key], key))
    adjusted, maximum = {}, 0.0
    for index, key in enumerate(ordered):
        maximum = max(maximum, (len(ordered) - index) * p_values[key])
        adjusted[key] = min(1.0, maximum)
    return adjusted


def percentile(values: list[float], q: float) -> float | None:
    """Equivalent to numpy.percentile(method='linear'), including endpoints."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q / 100
    left, right = math.floor(position), math.ceil(position)
    return ordered[left] + (ordered[right] - ordered[left]) * (position - left)


def describe(values: list[float], unit: str) -> dict:
    if any(not math.isfinite(value) for value in values):
        raise ValueError("non-finite summary data")
    return {"n": len(values), "unit": unit,
            "mean": statistics.mean(values) if values else None,
            "sample_standard_deviation": statistics.stdev(values) if len(values) > 1 else None,
            "minimum": min(values) if values else None, "maximum": max(values) if values else None,
            "p50": percentile(values, 50), "p95": percentile(values, 95)}


def require_hash(path: Path, expected: str) -> None:
    if sha256(path) != expected:
        raise ValueError(f"provenance hash mismatch: {path}")


def validate_episode(row: dict, variant: str, seed: int, protocol: dict) -> None:
    context = f"{variant}/{seed}"
    model_seed = protocol["variants"][variant]["model_seed"]
    if row["variant"] != variant or row["seed"] != seed or row["model_seed"] != model_seed:
        raise ValueError(f"{context}: episode identity mismatch")
    if row["command"] != protocol["population"]["command"]:
        raise ValueError(f"{context}: canonical command changed")
    for key in ("success", "controller_done", "independent_full_task_success", "direct_object_write"):
        if type(row[key]) is not bool:
            raise ValueError(f"{context}: non-boolean {key}")
    for key in ("recovery_attempts", "control_steps", "decision_count", "vla_decision_count"):
        if type(row[key]) is not int or row[key] < 0:
            raise ValueError(f"{context}: invalid {key}")
    for key in ("simulation_seconds", "wall_seconds"):
        if not isinstance(row[key], (float, int)) or not math.isfinite(row[key]) or row[key] < 0:
            raise ValueError(f"{context}: invalid {key}")
    audit = row["object_write_audit"]
    if type(audit["checks"]) is not int or audit["checks"] < row["control_steps"] or not isinstance(audit["violations"], list):
        raise ValueError(f"{context}: malformed direct-object-write audit")
    if row["direct_object_write"] != bool(audit["violations"]):
        raise ValueError(f"{context}: direct-object-write flags disagree")
    primary = bool(row["controller_done"] and row["independent_full_task_success"] and
                   not row["controller_failure"] and not row["direct_object_write"] and not row.get("runner_exception"))
    if row["success"] != primary:
        raise ValueError(f"{context}: primary endpoint inconsistent")
    decisions = row["decisions"]
    if row["decision_count"] != len(decisions) or row["vla_decision_count"] != (len(decisions) if model_seed is not None else 0):
        raise ValueError(f"{context}: decision denominator mismatch")
    if variant == "ungated" and decisions:
        raise ValueError(f"{context}: ungated episode has authorizations")
    if variant != "ungated":
        if [decision["expected_phase"] for decision in decisions] != list(range(1, len(decisions) + 1)) or len(decisions) > 6:
            raise ValueError(f"{context}: authorization phases are not a canonical prefix of 1 through 6")
        if (row["success"] or row["controller_done"]) and len(decisions) != 6:
            raise ValueError(f"{context}: completed gated episode lacks all six authorization decisions")
    rejected = []
    for index, decision in enumerate(decisions):
        expected, predicted, latest = (decision[key] for key in ("expected_phase", "predicted_phase", "latest_completed_phase"))
        if decision["decision_index"] != index or expected not in range(1, 7) or predicted not in range(7) or latest not in (None, 1, 2, 3, 4, 5, 6):
            raise ValueError(f"{context}: invalid decision identity or phase")
        if decision["active_step"]["id"] != expected or decision["command"] != protocol["population"]["command"]:
            raise ValueError(f"{context}: decision step/command mismatch")
        if latest != (None if expected == 1 else expected - 1):
            raise ValueError(f"{context}: latest completed phase contradicts canonical execution progress")
        reason = "eligible_phase" if predicted == expected else "completed_phase_progress" if latest is not None and predicted == latest else None
        if decision["accepted"] != (reason is not None) or decision["acceptance_reason"] != reason:
            raise ValueError(f"{context}: frozen authorization semantics violated")
        if reason is None:
            rejected.append(decision)
            if decision["rejection_reason"] != ("class_zero_wait" if predicted == 0 else "illegal_phase"):
                raise ValueError(f"{context}: rejection reason does not match frozen semantics")
        elif decision["rejection_reason"] is not None:
            raise ValueError(f"{context}: accepted decision has rejection reason")
        if variant == "oracle" and (predicted != expected or reason != "eligible_phase"):
            raise ValueError(f"{context}: structural gate is not the eligible-phase control")
        latency, confidence = decision["inference_latency_ms"], decision["confidence"]
        if model_seed is not None:
            if not isinstance(latency, (float, int)) or not math.isfinite(latency) or latency < 0:
                raise ValueError(f"{context}: invalid actual VLA latency")
            if not isinstance(confidence, (float, int)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
                raise ValueError(f"{context}: invalid confidence")
        elif latency is not None:
            raise ValueError(f"{context}: structural gate has VLA latency")
    if len(rejected) > 1 or (rejected and rejected[0] != decisions[-1]) or row["gate_rejection"] != (rejected[0] if rejected else None):
        raise ValueError(f"{context}: fail-closed rejection log mismatch or retry")
    if rejected:
        rejection = rejected[0]
        expected_failure = (f"VLA progress gate predicted phase {rejection['predicted_phase']}; "
                            f"eligible phase is {rejection['expected_phase']}, latest completed visual "
                            f"phase is {rejection['latest_completed_phase']}.")
        if row["success"] or row["controller_done"]:
            raise ValueError(f"{context}: rejected authorization cannot complete the controller or primary endpoint")
        if row["controller_failure"] != expected_failure or row["gate_failure_reason"] != expected_failure:
            raise ValueError(f"{context}: controller failure does not record the fail-closed rejection")
    category = ("mixed_other" if row["direct_object_write"] or row.get("runner_exception") else
                "vla_gate_failure" if rejected else "success" if primary else "physical_controller_failure")
    if row["failure_category"] != category:
        raise ValueError(f"{context}: failure attribution inconsistent")
    if category == "physical_controller_failure" and not row["physical_failure_reason"]:
        raise ValueError(f"{context}: physical failure lacks reason")
    if rejected and not row["gate_failure_reason"]:
        raise ValueError(f"{context}: gate failure lacks reason")


def load_and_validate(result_path: Path) -> tuple[dict, dict, list[int], dict[str, dict[int, dict]]]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    report = json.loads(result_path.read_text())
    seeds = list(range(9001, 9051))
    if protocol["status"] != "frozen_before_study_outcomes" or protocol["population"]["seeds"] != seeds or set(protocol["variants"]) != set(VARIANTS):
        raise ValueError("frozen protocol population changed")
    if report["schema_version"] != "mise.research.vla-closed-loop-50.v1" or report["status"] != "complete" or not report["completed_at"]:
        raise ValueError("analysis requires the completed 350-episode study")
    if report["protocol_sha256"] != sha256(PROTOCOL) or report["seeds"] != seeds or set(report["variants"]) != set(VARIANTS):
        raise ValueError("result population or protocol mismatch")
    require_hash(ROOT / "scripts/run_vla_closed_loop_50.py", report["runner_sha256"])
    require_hash(ROOT / "scripts/vla_closed_loop_support.py", report["support_sha256"])
    if report["source_sha256"] != protocol["integrity"]["frozen_source_sha256"]:
        raise ValueError("source implementation fingerprint mismatch")
    for path, digest in report["source_sha256"].items():
        require_hash(ROOT / path, digest)
    for seed, digest in protocol["models"]["checkpoint_sha256"].items():
        require_hash(ROOT / protocol["models"]["directory_pattern"].format(seed=seed), digest)
    indexed = {}
    for variant in VARIANTS:
        entry = report["variants"][variant]
        model_seed = protocol["variants"][variant]["model_seed"]
        expected_checkpoint = protocol["models"]["checkpoint_sha256"].get(model_seed)
        if entry["model_seed"] != model_seed or entry["checkpoint_sha256"] != expected_checkpoint:
            raise ValueError(f"{variant}: model/checkpoint mismatch")
        rows = entry["results"]
        by_seed = {row["seed"]: row for row in rows}
        if len(rows) != 50 or set(by_seed) != set(seeds):
            raise ValueError(f"{variant}: missing or duplicate environment seed")
        for seed, row in by_seed.items():
            validate_episode(row, variant, seed, protocol)
        indexed[variant] = by_seed
    fingerprint = {key: report[key] for key in ("protocol_sha256", "runner_sha256", "support_sha256", "source_sha256")}
    if len(report["episode_files"]) != 350:
        raise ValueError("episode file count differs from 350")
    seen = set()
    for entry in report["episode_files"]:
        path = ROOT / entry["path"]
        require_hash(path, entry["sha256"])
        payload = json.loads(path.read_text())
        identity = payload["variant"], payload["seed"]
        if identity in seen or identity[0] not in indexed or identity[1] not in indexed[identity[0]]:
            raise ValueError(f"duplicate or unexpected episode file: {path}")
        seen.add(identity)
        if payload["schema_version"] != "mise.research.vla-closed-loop-episode.v1" or payload["fingerprint"] != fingerprint or payload["result"] != indexed[identity[0]][identity[1]]:
            raise ValueError(f"aggregate differs from immutable episode artifact: {path}")
    return report, protocol, seeds, indexed


def decision_summary(rows: dict[int, dict], seeds: list[int]) -> dict:
    decisions = [(seed, decision) for seed in seeds for decision in rows[seed]["decisions"]]
    counts = Counter(decision["acceptance_reason"] if decision["accepted"] else "rejected" for _, decision in decisions)
    confusion = [[0] * 7 for _ in range(7)]
    rejections, phases = [], {}
    for phase, name in PHASES.items():
        relevant = [(seed, decision) for seed, decision in decisions if decision["expected_phase"] == phase]
        phase_counts = Counter(decision["acceptance_reason"] if decision["accepted"] else "rejected" for _, decision in relevant)
        phases[str(phase)] = {"name": name, "decisions": len(relevant),
                              "counts": {reason: phase_counts[reason] for reason in REASONS},
                              "rejection_fraction_given_phase_decision": phase_counts["rejected"] / len(relevant) if relevant else None}
    for seed, decision in decisions:
        if not decision["accepted"]:
            confusion[decision["expected_phase"]][decision["predicted_phase"]] += 1
            rejections.append({"environment_seed": seed, **decision})
    latencies = [decision["inference_latency_ms"] for _, decision in decisions if decision["inference_latency_ms"] is not None]
    return {"total_authorization_decisions": len(decisions),
            "counts": {reason: counts[reason] for reason in REASONS},
            "fractions": {reason: counts[reason] / len(decisions) if decisions else None for reason in REASONS},
            "mean_authorization_decisions_per_episode": len(decisions) / len(seeds),
            "mean_VLA_decisions_per_episode": statistics.mean(rows[seed]["vla_decision_count"] for seed in seeds),
            "expected_phase_breakdown": phases,
            "rejection_confusion_expected_rows_predicted_columns": confusion,
            "rejection_phase_labels": list(range(7)),
            "predicted_to_expected_rejection_counts": [{"predicted_phase": predicted, "expected_phase": expected, "count": confusion[expected][predicted]}
                                                       for predicted in range(7) for expected in range(7) if confusion[expected][predicted]],
            "class_zero_rejections": sum(decision["predicted_phase"] == 0 for _, decision in decisions if not decision["accepted"]),
            "rejection_records": rejections,
            "inference_latency_ms": describe(latencies, "actual_VLA_authorization_decision_descriptive_only"),
            "latency_scope": "All actual synchronized prediction calls including preprocessing and first calls; camera rendering and model loading excluded."}


def failure_location(row: dict) -> str:
    if row["success"]:
        return "success"
    if row["gate_rejection"]:
        return PHASES.get(row["gate_rejection"]["expected_phase"], "unknown")
    if row.get("failure_step") is not None:
        return PHASES.get(int(row["failure_step"]["id"]), "unknown")
    if row["controller_done"] and not row["independent_full_task_success"]:
        return "final_independent_evaluation"
    return "unknown"


def summarize_variant(rows: dict[int, dict], seeds: list[int]) -> dict:
    successes = sum(rows[seed]["success"] for seed in seeds)
    rejection_seeds = [seed for seed in seeds if rows[seed]["gate_rejection"] is not None]
    categories = Counter(rows[seed]["failure_category"] for seed in seeds)
    return {
        "episodes": len(seeds), "full_task_successes": successes, "full_task_success_rate": successes / len(seeds),
        "full_task_wilson95": wilson95(successes, len(seeds)),
        "gate_rejection_episodes": len(rejection_seeds), "gate_rejection_rate": len(rejection_seeds) / len(seeds),
        "gate_rejection_seeds": rejection_seeds,
        "failure_taxonomy": {category: {"count": categories[category], "seeds": [seed for seed in seeds if rows[seed]["failure_category"] == category]} for category in CATEGORIES},
        "physical_failure_reasons": dict(Counter(rows[seed]["physical_failure_reason"] for seed in seeds if rows[seed]["physical_failure_reason"])),
        "gate_failure_reasons": dict(Counter(rows[seed]["gate_failure_reason"] for seed in seeds if rows[seed]["gate_failure_reason"])),
        "failure_location_by_category": {category: dict(Counter(failure_location(rows[seed]) for seed in seeds if rows[seed]["failure_category"] == category)) for category in CATEGORIES if category != "success"},
        "completed_symbolic_steps": {"count_distribution": dict(sorted(Counter(len(rows[seed]["completed_steps"]) for seed in seeds).items())),
                                     "count_summary": describe([len(rows[seed]["completed_steps"]) for seed in seeds], "environment_seed")},
        "recovery_attempts": {"total": sum(rows[seed]["recovery_attempts"] for seed in seeds),
                              "episodes_with_recovery": sum(rows[seed]["recovery_attempts"] > 0 for seed in seeds),
                              **describe([rows[seed]["recovery_attempts"] for seed in seeds], "environment_seed")},
        "simulation_seconds": describe([rows[seed]["simulation_seconds"] for seed in seeds], "environment_seed"),
        "wall_seconds": {"total": sum(rows[seed]["wall_seconds"] for seed in seeds), **describe([rows[seed]["wall_seconds"] for seed in seeds], "environment_seed_descriptive_timing")},
        "direct_object_write_audit": {"checks": sum(rows[seed]["object_write_audit"]["checks"] for seed in seeds),
                                      "violations": sum(len(rows[seed]["object_write_audit"]["violations"]) for seed in seeds),
                                      "episode_seeds_with_violation": [seed for seed in seeds if rows[seed]["direct_object_write"]]},
        "decisions": decision_summary(rows, seeds),
    }


def paired_table(control: dict[int, dict], learned: dict[int, dict], seeds: list[int]) -> dict:
    bins = {"both_succeed": [], "control_only_succeeds": [], "VLA_only_succeeds": [], "both_fail": []}
    for seed in seeds:
        first, second = control[seed]["success"], learned[seed]["success"]
        key = "both_succeed" if first and second else "control_only_succeeds" if first else "VLA_only_succeeds" if second else "both_fail"
        bins[key].append(seed)
    control_success = len(bins["both_succeed"]) + len(bins["control_only_succeeds"])
    learned_success = len(bins["both_succeed"]) + len(bins["VLA_only_succeeds"])
    return {"matched_environment_seeds": len(seeds), "transition_counts": {key: len(value) for key, value in bins.items()},
            "transition_seeds": bins, "control_successes": control_success, "VLA_successes": learned_success,
            "effect_percentage_points_VLA_minus_control": 100 * (learned_success - control_success) / len(seeds),
            "discordant_pairs": len(bins["control_only_succeeds"]) + len(bins["VLA_only_succeeds"]),
            "exact_two_sided_mcnemar_p": exact_mcnemar_p(len(bins["control_only_succeeds"]), len(bins["VLA_only_succeeds"]))}


def structural_integrity(rows: dict[str, dict[int, dict]], seeds: list[int]) -> dict:
    fields = ("success", "controller_done", "independent_full_task_success", "completed_steps", "failure",
              "controller_failure", "physical_failure_reason", "recovery_attempts", "simulation_seconds", "control_steps",
              "direct_object_write", "action_sha256", "physics_qpos_sha256", "initial_qpos_sha256", "randomization")
    mismatches = []
    matched_environment_mismatches = []
    for seed in seeds:
        control, oracle = rows["ungated"][seed], rows["oracle"][seed]
        differences = {field: {"ungated": control[field], "oracle": oracle[field]} for field in fields if control[field] != oracle[field]}
        if differences:
            mismatches.append({"seed": seed, "fields": differences})
        for variant in VARIANTS[1:]:
            differences = {field: {"ungated": control[field], variant: rows[variant][seed][field]}
                           for field in ("initial_qpos_sha256", "randomization") if control[field] != rows[variant][seed][field]}
            if differences:
                matched_environment_mismatches.append({"seed": seed, "variant": variant, "fields": differences})
    return {"structural_control_exact_match": not mismatches, "matched_fields": list(fields),
            "structural_control_mismatches": mismatches, "all_seven_variants_same_initial_environment": not matched_environment_mismatches,
            "initial_environment_mismatches": matched_environment_mismatches,
            "mismatch_policy": "Retained and reported; no episodes excluded or modified."}


def outcome_matrix(rows: dict[str, dict[int, dict]], seeds: list[int]) -> tuple[list[dict], dict]:
    matrix = []
    for seed in seeds:
        count = sum(rows[variant][seed]["success"] for variant in LEARNED)
        matrix.append({"environment_seed": seed,
                       "outcomes": {variant: rows[variant][seed]["success"] for variant in VARIANTS},
                       "failure_categories": {variant: rows[variant][seed]["failure_category"] for variant in VARIANTS},
                       "failure_locations": {variant: failure_location(rows[variant][seed]) for variant in VARIANTS},
                       "completed_steps": {variant: rows[variant][seed]["completed_steps"] for variant in VARIANTS},
                       "recovery_attempts": {variant: rows[variant][seed]["recovery_attempts"] for variant in VARIANTS},
                       "VLA_models_succeeding": count, "all_five_VLA_models_agree": count in (0, 5),
                       "outcome_differs_across_model_training_seeds": 0 < count < 5,
                       "physical_failure_all_seven_variants": all(rows[variant][seed]["failure_category"] == "physical_controller_failure" for variant in VARIANTS),
                       "both_controls_physical_failure": all(rows[variant][seed]["failure_category"] == "physical_controller_failure" for variant in VARIANTS[:2]),
                       "baseline_succeeds_and_at_least_one_VLA_rejects": rows["ungated"][seed]["success"] and any(rows[variant][seed]["gate_rejection"] is not None for variant in LEARNED),
                       "VLA_gate_rejection_variants": [variant for variant in LEARNED if rows[variant][seed]["gate_rejection"] is not None]})
    flags = ("all_five_VLA_models_agree", "outcome_differs_across_model_training_seeds", "physical_failure_all_seven_variants",
             "both_controls_physical_failure", "baseline_succeeds_and_at_least_one_VLA_rejects")
    patterns = {flag: {"count": sum(row[flag] for row in matrix), "seeds": [row["environment_seed"] for row in matrix if row[flag]]} for flag in flags}
    patterns["VLA_success_count_distribution"] = {str(count): {"count": sum(row["VLA_models_succeeding"] == count for row in matrix),
                                                             "seeds": [row["environment_seed"] for row in matrix if row["VLA_models_succeeding"] == count]} for count in range(6)}
    return matrix, patterns


def validate_visualization(report: dict, protocol: dict, rows: dict[str, dict[int, dict]]) -> dict:
    selected = rows["vla_2026"][9001]
    manifest_path = ROOT / report["visualization_manifest"]
    if manifest_path != ROOT / protocol["outputs"]["visualization"] / "manifest.json":
        raise ValueError("visualization stream differs from preregistered selection")
    require_hash(manifest_path, report["visualization_manifest_sha256"])
    manifest = json.loads(manifest_path.read_text())
    frames = manifest["frames"]
    if manifest["schema_version"] != "mise.research.vla-closed-loop-boundary-frames.v1" or manifest["episode_failure"] != selected["failure"] or frames != selected["visualization_frames"]:
        raise ValueError("visualization manifest and selected episode disagree")
    if not frames or frames[0]["label"] != "initial" or frames[-1]["label"] != "terminal":
        raise ValueError("visualization lacks initial or terminal evidence")
    if [frame["decision"] for frame in frames if frame["decision"] is not None] != selected["decisions"]:
        raise ValueError("visualization decision metadata mismatch")
    if len({frame["label"] for frame in frames}) != len(frames):
        raise ValueError("duplicate visualization boundary labels")
    image_paths = []
    for index, frame in enumerate(frames):
        if frame["index"] != index or frame["episode_failure"] != selected["failure"]:
            raise ValueError("visualization frame ordering or outcome mismatch")
        snapshot = np.asarray(frame["snapshot_qpos_values"], dtype=frame["snapshot_qpos_dtype"])
        if not np.isfinite(snapshot).all() or hashlib.sha256(snapshot.tobytes()).hexdigest() != frame["snapshot_qpos_sha256"]:
            raise ValueError("visualization snapshot checksum mismatch")
        path = ROOT / frame["path"]
        require_hash(path, frame["sha256"])
        if frame["sha256"] != frame["high_quality_frame_sha256"] or frame["high_quality_dimensions"] != [768, 768]:
            raise ValueError("visualization high-quality metadata mismatch")
        with Image.open(path) as image:
            if image.mode != "RGB" or image.size != (768, 768) or hashlib.sha256(image.tobytes()).hexdigest() != frame["high_quality_rgb_pixels_sha256"]:
                raise ValueError("visualization high-quality pixel mismatch")
        image_paths.append(str(path.relative_to(ROOT)))
        if frame["native_path"] is not None:
            native = ROOT / frame["native_path"]
            require_hash(native, frame["native_sha256"])
            if frame["native_sha256"] != frame["gate_observation_frame_sha256"]:
                raise ValueError("native gate frame checksum alias mismatch")
            with Image.open(native) as image:
                if image.mode != "RGB" or image.size != (256, 256) or hashlib.sha256(image.tobytes()).hexdigest() != frame["gate_rgb_pixels_sha256"]:
                    raise ValueError("native gate observation pixels mismatch")
            image_paths.append(str(native.relative_to(ROOT)))
        elif frame["decision"] is not None:
            raise ValueError("visualized VLA decision lacks its actual observation")
    for variant in VARIANTS:
        for seed, episode in rows[variant].items():
            if (variant, seed) != ("vla_2026", 9001) and episode["visualization_frames"]:
                raise ValueError("unregistered episode visualization detected")
    return {"manifest": str(manifest_path.relative_to(ROOT)), "manifest_sha256": sha256(manifest_path),
            "fixed_environment_seed": 9001, "fixed_model_seed": 2026,
            "episode_success": selected["success"], "episode_failure": selected["failure"],
            "frame_count": len(frames), "verified_image_paths": image_paths,
            "all_saved_frames_and_native_observations_hash_verified": True,
            "manifest_contents": manifest}


def analyze(result_path: Path) -> dict:
    report, protocol, seeds, rows = load_and_validate(result_path)
    summaries = {variant: summarize_variant(rows[variant], seeds) for variant in VARIANTS}
    comparisons = {}
    for variant in LEARNED:
        for control in VARIANTS[:2]:
            comparisons[f"{variant}_vs_{control}"] = {"VLA_variant": variant, "control_variant": control,
                                                       **paired_table(rows[control], rows[variant], seeds)}
    adjusted = holm_adjust({key: value["exact_two_sided_mcnemar_p"] for key, value in comparisons.items()})
    for key, value in comparisons.items():
        value["Holm_adjusted_p_across_ten_VLA_vs_control_tests"] = adjusted[key]
    model_metrics = {}
    for variant in LEARNED:
        summary = summaries[variant]
        latencies = summary["decisions"]["inference_latency_ms"]
        model_metrics[variant] = {"model_training_seed": protocol["variants"][variant]["model_seed"],
                                  "success_rate": summary["full_task_success_rate"], "gate_rejection_rate": summary["gate_rejection_rate"],
                                  "mean_decisions_per_episode": summary["decisions"]["mean_VLA_decisions_per_episode"],
                                  "mean_latency_ms": latencies["mean"], "p50_latency_ms": latencies["p50"], "p95_latency_ms": latencies["p95"],
                                  "mean_recovery_attempts_per_episode": summary["recovery_attempts"]["mean"]}
    model_variation = {}
    for metric in protocol["statistics"]["model_seed_metrics"]:
        present = [model_metrics[variant][metric] for variant in LEARNED if model_metrics[variant][metric] is not None]
        model_variation[metric] = {**describe(present, "model_training_seed"),
                                   "missing_model_variants": [variant for variant in LEARNED if model_metrics[variant][metric] is None]}
    matrix, patterns = outcome_matrix(rows, seeds)
    diagnostic = paired_table(rows["ungated"], rows["oracle"], seeds)
    for key in ("transition_counts", "transition_seeds"):
        diagnostic[key]["oracle_only_succeeds"] = diagnostic[key].pop("VLA_only_succeeds")
    diagnostic["oracle_successes"] = diagnostic.pop("VLA_successes")
    diagnostic["effect_percentage_points_oracle_minus_ungated"] = diagnostic.pop("effect_percentage_points_VLA_minus_control")
    visualization = validate_visualization(report, protocol, rows)
    return {
        "schema_version": "mise.research.vla-closed-loop-50-analysis.v1", "source_result": str(result_path.relative_to(ROOT)),
        "source_result_sha256": sha256(result_path), "protocol_sha256": sha256(PROTOCOL),
        "analysis_implementation_sha256": sha256(Path(__file__)), "seeds": seeds, "variant_order": list(VARIANTS),
        "independent_environment_seeds": 50, "model_training_seeds": [protocol["variants"][variant]["model_seed"] for variant in LEARNED],
        "episodes_verified": 350, "variants": summaries, "paired_comparisons": comparisons,
        "structural_control_diagnostic": {"ungated_vs_oracle": diagnostic, **structural_integrity(rows, seeds)},
        "per_model_seed_metrics": model_metrics, "model_seed_variation": model_variation,
        "environment_seed_outcome_matrix": matrix, "matched_seed_patterns": patterns,
        "direct_object_write_audit": {"checks": sum(summary["direct_object_write_audit"]["checks"] for summary in summaries.values()),
                                      "violations": sum(summary["direct_object_write_audit"]["violations"] for summary in summaries.values()),
                                      "all_episodes_clear": all(not row["direct_object_write"] for variant in VARIANTS for row in rows[variant].values())},
        "total_episode_wall_seconds": sum(summary["wall_seconds"]["total"] for summary in summaries.values()),
        "visualization": visualization,
        "figure_data": {"outcome_matrix": {"environment_seeds": seeds, "variant_order": list(VARIANTS),
                                             "success_rows": [[int(rows[variant][seed]["success"]) for variant in VARIANTS] for seed in seeds],
                                             "failure_category_rows": [[rows[variant][seed]["failure_category"] for variant in VARIANTS] for seed in seeds]},
                        "success_and_Wilson95": [{"variant": variant, "rate": summaries[variant]["full_task_success_rate"], "Wilson95": summaries[variant]["full_task_wilson95"]} for variant in VARIANTS]},
        "statistics": protocol["statistics"],
        "interpretation_limits": ["Learned component is only task-specific progress/skill authorization; execution remains deterministic.",
                                  "Five models share the same 50 environment seeds; 250 VLA episodes are not 250 independent environment trials.",
                                  "McNemar p-values do not establish equivalence or noninferiority; no margin was preregistered.",
                                  "Gate rejection identifies the observed stop mechanism, not counterfactual proof that manipulation would otherwise succeed.",
                                  "Clean bounded-domain results do not establish OOD or end-to-end learned control reliability."],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RESULT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    report = analyze(args.input.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    for variant, summary in report["variants"].items():
        print(json.dumps({"variant": variant, "successes": summary["full_task_successes"], "trials": 50,
                          "Wilson95": summary["full_task_wilson95"], "gate_rejections": summary["gate_rejection_episodes"],
                          "recoveries": summary["recovery_attempts"]["total"], "latency_ms": summary["decisions"]["inference_latency_ms"]}))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
