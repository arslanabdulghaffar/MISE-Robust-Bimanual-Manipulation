"""Prospective Experiment B analysis; no policy, simulator, or inference calls.

Only the completed frozen 480-cell study is accepted. All five checkpoints are
reported individually, then summarized descriptively as a fixed panel. The ten
predeclared contrast-vs-clean exact tests form one complete Holm family.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

import run_vla_five_checkpoint_contrast as runner
from analyze_vla_closed_loop_50 import describe, validate_episode, wilson95
from paired_binary_uncertainty import PairedTable, holm_adjust, paired_binary_summary
from vla_five_checkpoint_contrast_visual_audit import validate_visualization


MODELS = runner.MODELS
CONDITIONS = runner.CONDITIONS
SEEDS = tuple(range(12001, 12031))
REASONS = ("eligible_phase", "completed_phase_progress", "rejected")
DISPOSITIONS = ("COMPLETED", "REJECTED_BEFORE_EXECUTION", "AUTHORIZED_NOT_COMPLETED",
                "EXECUTION_STARTED_NOT_COMPLETED", "UNOBSERVED")
LATENCY_SCOPE = ("Actual CUDA-synchronized predict calls including preprocessing and first calls; "
                 "excluding camera rendering, contrast transform, model loading, and JSON persistence. "
                 "Condition-specific reached-decision populations are descriptive, not independent trials or speedups.")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _finite_nonnegative(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid {name}")


def _isolation_pair(first, second):
    """Recompute the frozen runner's logged common-prefix comparison, read-only."""
    differences = [key for key in ("initial_qpos_sha256", "randomization") if first[key] != second[key]]
    left, right = first["isolation"]["controller_render_trace"], second["isolation"]["controller_render_trace"]
    common = min(len(left), len(right))
    trace_mismatch = [index for index in range(common) if left[index] != right[index]]
    first_by_phase = {decision["expected_phase"]: decision for decision in first["decisions"]}
    boundaries, mismatches = [], []
    for decision in second["decisions"]:
        phase = decision["expected_phase"]
        if phase not in first_by_phase:
            continue
        baseline = first_by_phase[phase]
        boundaries.append(phase)
        fields = [key for key in ("control_step_index", "simulation_seconds", "controller_prefix", "execution_prefix")
                  if baseline[key] != decision[key]]
        if baseline["image_transform"]["raw_rgb_sha256"] != decision["image_transform"]["raw_rgb_sha256"]:
            fields.append("raw_rgb_sha256")
        if fields:
            mismatches.append({"expected_phase": phase, "fields": fields})
    return {"initial_environment_mismatches": differences, "common_controller_render_count": common,
            "controller_trace_mismatch_indices": trace_mismatch, "common_gate_phases": boundaries,
            "gate_boundary_mismatches": mismatches, "controller_trace_lengths": [len(left), len(right)],
            "passed": not differences and not trace_mismatch and not mismatches}


def validate_rows(protocol, rows):
    """Require every assigned cell; never drop an adverse or missing observation."""
    if (protocol["status"] != "FROZEN_READY_FOR_EXECUTION"
            or protocol["population"]["seeds"] != list(SEEDS)
            or protocol["models"]["training_seeds"] != list(MODELS)
            or protocol["variants"] != runner.variants()):
        raise ValueError("frozen design identity mismatch")
    required = set(runner.schedule())
    indexed = {}
    for row in rows:
        key = row["seed"], row["variant"]
        if key in indexed or key not in required:
            raise ValueError(f"duplicate or unexpected cell: {key}")
        indexed[key] = row
    if set(indexed) != required or len(rows) != 480:
        raise ValueError("analysis requires all 480 unique assigned episode cells")
    # The canonical command is a validation parameter only; no scientific value
    # or persisted protocol is rewritten for the inherited endpoint validator.
    validation_protocol = {**protocol, "population": {**protocol["population"], "command": "Set the table."}}
    for (seed, variant), row in indexed.items():
        runner.validate_row(row, seed, variant, protocol)
        validate_episode(row, variant, seed, validation_protocol)
        model = row["model_seed"]
        checkpoint = protocol["models"]["checkpoints"][model]["sha256"] if model is not None else None
        if row["study_id"] != protocol["study_id"] or row["checkpoint_sha256"] != checkpoint:
            raise ValueError("study or checkpoint binding mismatch")
        if row["execution_reached_mask"] != runner.execution_mask(row):
            raise ValueError("recorded execution mask contradicts reached decisions")
        if type(row["worker_process_id"]) is not int or row["worker_process_id"] < 1:
            raise ValueError("missing actual worker process identity")
        offset = row["model_call_start_index_in_worker"]
        if model is None:
            if offset is not None:
                raise ValueError("ungated row has a model call offset")
        elif type(offset) is not int or offset < 0:
            raise ValueError("invalid actual model call offset")
        if row["direct_object_write"] or row["runner_exception"] is not None:
            raise ValueError("retained integrity finding blocks completed scientific analysis; no exclusion")
        trace = row["isolation"]["controller_render_trace"]
        if row["isolation"]["controller_render_summary"] != {"count": len(trace), "trace_sha256": _digest(trace)}:
            raise ValueError("controller render trace summary mismatch")
        for flag in ("all_gate_raw_inputs_unchanged", "all_gate_inputs_disjoint"):
            if row["isolation"][flag] is not True:
                raise ValueError("gate-only isolation aggregate failed")
        for decision in row["decisions"]:
            call_index = offset + decision["decision_index"]
            if (type(decision["model_call_index_in_worker"]) is not int
                    or decision["model_call_index_in_worker"] != call_index
                    or type(decision["first_call_in_worker_for_model"]) is not bool
                    or decision["first_call_in_worker_for_model"] != (call_index == 0)):
                raise ValueError("actual worker first-call metadata inconsistent")
            if type(decision["accepted"]) is not bool:
                raise ValueError("non-boolean decision")
            if any(type(decision[key]) is not int for key in ("expected_phase", "predicted_phase", "decision_index")):
                raise ValueError("phase and decision identities must be literal integers")
            if decision["next_registered_execution_phase"] != decision["expected_phase"]:
                raise ValueError("executor successor metadata changed")
            if (decision["camera"], decision["image_shape"], decision["image_dtype"]) != ("top", [256, 256, 3], "uint8"):
                raise ValueError("native gate input metadata changed")
            transform = decision["image_transform"]
            if transform["severity"] != row["severity"]:
                raise ValueError("contrast severity mismatch")
            _finite_nonnegative(transform["transform_wall_ms"], "transform latency")
            prefix = decision["controller_prefix"]
            if type(prefix["count"]) is not int or not 0 <= prefix["count"] <= len(trace):
                raise ValueError("invalid controller prefix length")
            if prefix["trace_sha256"] != _digest(trace[:prefix["count"]]):
                raise ValueError("controller prefix digest mismatch")
        references = {"shared_ungated": indexed[seed, "ungated"]} if model is not None else {}
        if model is not None and row["severity"] != "clean":
            references["same_model_clean"] = indexed[seed, f"model_{model}_clean"]
        expected = {name: _isolation_pair(reference, row) for name, reference in references.items()}
        if model is not None and row["gate_rejection"] is None:
            fields = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps",
                      "recovery_attempts", "simulation_seconds", "success", "independent_full_task_success")
            mismatches = [key for key in fields if row[key] != indexed[seed, "ungated"][key]]
            expected["shared_ungated_complete_execution"] = {"passed": not mismatches, "mismatched_fields": mismatches}
        if row["matched_isolation"] != expected or any(not item["passed"] for item in expected.values()):
            raise ValueError("matched isolation evidence mismatch; retain all cells and stop")
    worker_offsets = {}
    for seed, variant in runner.schedule():
        row = indexed[seed, variant]
        if row["model_seed"] is None:
            continue
        key = seed, row["worker_process_id"], row["model_seed"]
        if row["model_call_start_index_in_worker"] != worker_offsets.get(key, 0):
            raise ValueError("worker model calls are not an exact observed sequential prefix")
        worker_offsets[key] = row["model_call_start_index_in_worker"] + len(row["decisions"])
    return indexed


def validate_offline_strong(protocol, offline):
    """Bind the preexisting strong-contrast row to exactly the same five fits."""
    condition = offline["condition"]
    if (offline["status"] != "complete" or condition["id"] != "contrast_strong"
            or condition["visual_family"] != "contrast" or condition["visual_value"] != .25
            or offline["examples"] != 10080 or offline["independent_represented_trajectories"] != 24):
        raise ValueError("offline reference population/condition mismatch")
    by_model = {}
    for record in offline["per_seed"]:
        model = record["training_seed"]
        if model in by_model or model not in MODELS:
            raise ValueError("offline checkpoint panel incomplete/duplicated")
        if record["checkpoint_sha256"] != protocol["models"]["checkpoints"][model]["sha256"]:
            raise ValueError("offline and online checkpoint hashes differ")
        metrics = record["frame_command_metrics"]
        confusion = metrics["confusion_matrix_true_rows_predicted_columns"]
        if len(confusion) != 7 or any(len(row) != 7 for row in confusion):
            raise ValueError("offline confusion matrix shape mismatch")
        if any(type(count) is not int or count < 0 for row in confusion for count in row):
            raise ValueError("invalid offline confusion counts")
        denominator = sum(map(sum, confusion))
        correct = sum(confusion[index][index] for index in range(7))
        if (denominator != 10080 or metrics["examples"] != denominator
                or not math.isclose(metrics["accuracy"], correct / denominator, abs_tol=1e-14, rel_tol=0)):
            raise ValueError("offline accuracy and saved confusion counts disagree")
        by_model[model] = {"training_seed": model, "checkpoint_sha256": record["checkpoint_sha256"],
                           "offline_strong_accuracy": metrics["accuracy"], "offline_correct_records": correct,
                           "offline_records": denominator, "offline_represented_trajectories": 24}
    if set(by_model) != set(MODELS):
        raise ValueError("offline five-checkpoint panel missing")
    return by_model


def transition_table(reference, candidate):
    counts = dict.fromkeys(("both_success", "reference_only", "candidate_only", "neither_success"), 0)
    members = {name: [] for name in counts}
    for seed in SEEDS:
        first, second = reference[seed]["success"], candidate[seed]["success"]
        name = ("both_success" if first and second else "reference_only" if first
                else "candidate_only" if second else "neither_success")
        counts[name] += 1
        members[name].append(seed)
    return PairedTable(**counts), members


def _latencies(decisions):
    return {"all_actual_calls_ms": {"total": sum(d["inference_latency_ms"] for d in decisions),
                                    **describe([d["inference_latency_ms"] for d in decisions], "actual_reached_call")},
            "first_call_after_environment_model_load_ms": describe(
                [d["inference_latency_ms"] for d in decisions if d["first_call_in_worker_for_model"]], "actual_first_call"),
            "subsequent_calls_ms": describe(
                [d["inference_latency_ms"] for d in decisions if not d["first_call_in_worker_for_model"]], "actual_subsequent_call"),
            "transform_ms": describe([d["image_transform"]["transform_wall_ms"] for d in decisions], "actual_reached_call"),
            "scope": LATENCY_SCOPE}


def _variant_summary(rows, decisions):
    successes = sum(row["success"] for row in rows)
    rejections = [row["gate_rejection"] for row in rows if row["gate_rejection"] is not None]
    phases = {}
    confusion = [[0]*7 for _ in range(7)]
    for decision in decisions:
        confusion[decision["expected_phase"]][decision["predicted_phase"]] += 1
    for phase in range(1, 7):
        reached = [decision for decision in decisions if decision["expected_phase"] == phase]
        reason_counts = Counter(d["acceptance_reason"] if d["accepted"] else "rejected" for d in reached)
        phases[str(phase)] = {
            "observed_decisions": len(reached), "episodes_without_observed_decision": 30 - len(reached),
            "decision_counts": {reason: reason_counts[reason] for reason in REASONS},
            "rejection_rate_given_observed_boundary": reason_counts["rejected"] / len(reached) if reached else None,
            "predicted_class_counts": {str(label): sum(d["predicted_phase"] == label for d in reached) for label in range(7)},
            "execution_disposition_counts": {state: sum(row["execution_reached_mask"][str(phase)] == state for row in rows) for state in DISPOSITIONS},
            "confidence": describe([d["confidence"] for d in reached], "observed_decision"),
            "latency": _latencies(reached),
        }
    reasons = Counter(row["failure"] for row in rows if not row["success"])
    return {
        "episodes": 30, "successes": successes, "success_rate": successes / 30,
        "wilson95": wilson95(successes, 30),
        "success_seeds": [row["seed"] for row in rows if row["success"]],
        "failure_seeds": [row["seed"] for row in rows if not row["success"]],
        "failure_category_counts": dict(Counter(row["failure_category"] for row in rows)),
        "failure_reasons": [{"recorded_reason": reason, "count": count} for reason, count in reasons.items()],
        "episode_gate_rejections": len(rejections), "episode_gate_rejection_rate": len(rejections) / 30,
        "first_rejected_boundary_counts": {**{str(phase): sum(d["expected_phase"] == phase for d in rejections) for phase in range(1, 7)}, "none": 30 - len(rejections)},
        "rejection_reason_counts": dict(Counter(d["rejection_reason"] for d in rejections)),
        "recovery_attempts": {"total": sum(row["recovery_attempts"] for row in rows), **describe([row["recovery_attempts"] for row in rows], "episode")},
        "episodes_with_recovery": sum(row["recovery_attempts"] > 0 for row in rows),
        "control_steps": describe([row["control_steps"] for row in rows], "episode"),
        "wall_seconds": {"total": sum(row["wall_seconds"] for row in rows), **describe([row["wall_seconds"] for row in rows], "episode")},
        "simulation_seconds": describe([row["simulation_seconds"] for row in rows], "episode"),
        "decision_count": len(decisions), "prediction_applicable": rows[0]["model_seed"] is not None, "phases": phases,
        "confusion_expected_rows_predicted_columns": confusion,
        "confusion_labels": {"rows": list(range(7)), "columns": list(range(7)), "row_zero_unused": True},
        "latency": _latencies(decisions),
    }


def analyze_rows(protocol, rows, offline_strong, provenance=None):
    """Pure complete-study transformation, callable with synthetic fixtures only."""
    indexed = validate_rows(protocol, rows)
    offline = validate_offline_strong(protocol, offline_strong)
    variants = runner.variants()
    by_variant = {variant: {seed: indexed[seed, variant] for seed in SEEDS} for variant in variants}
    decision_rows, episode_matrix = [], []
    observed_model_environment_blocks = set()
    for seed, variant in runner.schedule():
        row = indexed[seed, variant]
        model = row["model_seed"]
        for decision in row["decisions"]:
            observed_model_environment_blocks.add((seed, model))
            decision_rows.append({**decision, "seed": seed, "variant": variant, "model_seed": model,
                                  "condition": row["severity"], "worker_process_id": row["worker_process_id"]})
        by_phase = {decision["expected_phase"]: decision for decision in row["decisions"]}
        episode_matrix.append({
            "seed": seed, "variant": variant, "model_seed": model, "condition": row["severity"],
            "success": row["success"], "failure_category": row["failure_category"],
            "failure": row["failure"], "physical_failure_reason": row["physical_failure_reason"],
            "independent_full_task_success": row["independent_full_task_success"],
            "controller_done": row["controller_done"], "completed_steps": row["completed_steps"],
            "recovery_attempts": row["recovery_attempts"], "control_steps": row["control_steps"],
            "wall_seconds": row["wall_seconds"], "simulation_seconds": row["simulation_seconds"],
            "independent_evaluator_at_actual_termination": row["evaluation"],
            "first_rejected_boundary": row["gate_rejection"]["expected_phase"] if row["gate_rejection"] else None,
            "execution_reached_mask": row["execution_reached_mask"],
            "predicted_phase_by_boundary": {str(phase): (by_phase[phase]["predicted_phase"] if phase in by_phase else "UNOBSERVED") for phase in range(1, 7)},
            "prediction_applicable": model is not None,
        })
    summaries = {variant: _variant_summary(list(by_variant[variant].values()),
                                           [d for d in decision_rows if d["variant"] == variant]) for variant in variants}
    primary = []
    for model in MODELS:
        clean = by_variant[f"model_{model}_clean"]
        for condition in ("moderate", "strong"):
            table, members = transition_table(clean, by_variant[f"model_{model}_{condition}"])
            primary.append({"comparison_id": f"model_{model}_{condition}_minus_clean", "model_seed": model,
                            "reference": "clean", "candidate": condition, **paired_binary_summary(table),
                            "transition_seeds": members})
    for record, adjusted in zip(primary, holm_adjust([p["exact_mcnemar_p"] for p in primary])):
        record["holm_adjusted_p"] = adjusted
        record["holm_family_size"] = 10
    ungated = []
    for model in MODELS:
        for condition in CONDITIONS:
            table, members = transition_table(by_variant["ungated"], by_variant[f"model_{model}_{condition}"])
            ungated.append({"model_seed": model, "candidate": condition, "reference": "shared_ungated",
                            "n_pairs": table.n_pairs, "paired_table": {name: len(value) for name, value in members.items()},
                            "transition_seeds": members, "candidate_minus_reference_percentage_points": 100*table.estimate,
                            "inference": "descriptive_only_no_additional_test_family"})
    panel = {
        "interpretation": "Equal-weight finite panel of five frozen fits; not 150 independent environments; no population-of-models inference.",
        "success_rates": {condition: describe([summaries[f"model_{m}_{condition}"]["success_rate"] for m in MODELS], "frozen_checkpoint") for condition in CONDITIONS},
        "effects_percentage_points": {condition: describe([record["estimate_percentage_points"] for record in primary if record["candidate"] == condition], "frozen_checkpoint") for condition in ("moderate", "strong")},
        "bootstrap_performed": False, "correlation_test_performed": False,
    }
    offline_join = []
    for model in MODELS:
        strong = summaries[f"model_{model}_strong"]
        clean = summaries[f"model_{model}_clean"]
        offline_join.append({**offline[model], "clean_successes": clean["successes"],
                             "strong_successes": strong["successes"], "closed_loop_environment_pairs": 30,
                             "strong_minus_clean_percentage_points": 100*(strong["success_rate"] - clean["success_rate"]),
                             "strong_episode_rejections": strong["episode_gate_rejections"],
                             "strong_first_rejected_boundary_counts": strong["first_rejected_boundary_counts"]})
    audit = {
        "assigned_episodes": 480, "completed_episodes": len(indexed), "environment_clusters": 30,
        "fixed_checkpoints": list(MODELS), "factorial_episodes": 450, "shared_ungated_episodes": 30,
        "primary_comparisons": len(primary), "all_hash_and_pairing_checks_required": True,
        "all_matched_isolation_checks_passed": True, "actual_learned_calls": len(decision_rows),
        "expected_model_environment_blocks": 150,
        "model_environment_blocks_with_observed_calls": len(observed_model_environment_blocks),
        "actual_first_calls_after_worker_model_load": sum(d["first_call_in_worker_for_model"] for d in decision_rows),
        "first_call_accounting": "Explicit logged worker call indices; a valid between-cell resume may add first calls in moderate/strong. No assumed150 first-call denominator.",
        "model_environment_blocks_without_observed_call": [
            {"seed": seed, "model_seed": model} for seed in SEEDS for model in MODELS if (seed, model) not in observed_model_environment_blocks],
        "first_call_condition_counts": dict(Counter(d["condition"] for d in decision_rows if d["first_call_in_worker_for_model"])),
    }
    analysis = {
        "schema_version": "mise.research.five-checkpoint-contrast-analysis.v1", "status": "COMPLETE",
        "study_id": protocol["study_id"], "provenance": provenance or {}, "completeness": audit,
        "total_episode_wall_seconds": sum(row["wall_seconds"] for row in rows),
        "variants": summaries, "primary_comparisons": primary, "shared_ungated_diagnostics": ungated,
        "finite_panel_descriptive": panel, "offline_strong_to_closed_loop_join": offline_join,
        "offline_join_scope": "Same five checkpoint hashes, different offline/closed-loop populations; descriptive only, no n=5 correlation significance or causal prediction.",
        "latency_all_actual_calls": _latencies(decision_rows),
        "per_model_runtime_descriptive": {
            str(model): {"episode_wall_seconds_total": sum(row["wall_seconds"] for row in rows if row["model_seed"] == model),
                         "episodes": 90, "latency": _latencies([d for d in decision_rows if d["model_seed"] == model]),
                         "model_loading_seconds": None, "model_loading_note": "Not separately measured; excluded from episode/predict scopes."}
            for model in MODELS},
        "statistical_scope": {
            "independent_unit": "30_matched_environment_seed_blocks",
            "primary_family": "all10_within_model_moderate_or_strong_minus_clean_exact_McNemar_Holm",
            "effect_intervals": "nominal95_Tango1998_paired_score_not_exact_not_multiplicity_adjusted",
            "equivalence_or_noninferiority_tested": False,
            "post_rejection": "Later decisions/physical transitions UNOBSERVED; task-level failure retained; never imputed boundary failure.",
        },
    }
    publication = {"schema_version": "mise.research.five-checkpoint-contrast-publication-data.v1",
                   "study_id": protocol["study_id"], "provenance": provenance or {},
                   "episode_matrix": episode_matrix, "reached_decisions": decision_rows,
                   "primary_comparisons": primary, "variant_summaries": summaries,
                   "finite_panel_descriptive": panel, "offline_strong_to_closed_loop_join": offline_join,
                   "scope": "Machine-readable observed data only; no reconstructed post-stop predictions or high-resolution images."}
    return analysis, publication


def load_inputs(protocol):
    """Read/hash the existing completed study and immutable per-cell records."""
    study_path = runner.ROOT / protocol["outputs"]["study"]
    study = json.loads(study_path.read_text())
    fingerprint = runner.fingerprint(protocol)
    if (study["schema_version"] != "mise.research.five-checkpoint-contrast-study.v1"
            or study["status"] != "COMPLETE" or study["study_id"] != protocol["study_id"]
            or study["fingerprint"] != fingerprint or study["launch"]["fingerprint"] != fingerprint
            or study["population"] != protocol["population"] or study["variants"] != runner.variants()
            or not study["completed_at"]):
        raise ValueError("completed aggregate/frozen design mismatch")
    if [(entry["seed"], entry["variant"]) for entry in study["episodes"]] != runner.schedule():
        raise ValueError("aggregate episode population/order mismatch")
    rows = []
    for entry in study["episodes"]:
        path = runner.paths_for(protocol, entry["seed"], entry["variant"])[0]
        if entry["path"] != str(path.relative_to(runner.ROOT)) or runner.sha(path) != entry["sha256"]:
            raise ValueError("immutable episode path/hash mismatch")
        payload = json.loads(path.read_text())
        if (payload["schema_version"] != "mise.research.five-checkpoint-contrast-episode.v1"
                or payload["fingerprint"] != fingerprint or not payload["completed_at"]
                or payload["authority"] != study["launch"]["authority"]):
            raise ValueError("episode execution authority differs from study launch")
        row = runner.read_complete(protocol, entry["seed"], entry["variant"])
        if row is None or payload["result"] != row:
            raise ValueError("missing completed cell or payload mismatch")
        rows.append(row)
    offline_ref = protocol["offline_strong_reference"]
    offline_path = runner.ROOT / offline_ref["path"]
    if runner.sha(offline_path) != offline_ref["sha256"]:
        raise ValueError("frozen offline strong-contrast artifact changed")
    offline = json.loads(offline_path.read_text())
    return rows, offline, {"study": {"path": str(study_path.relative_to(runner.ROOT)), "sha256": runner.sha(study_path)},
                           "protocol_sha256": fingerprint["protocol_sha256"], "source_sha256": protocol["source_sha256"],
                           "execution_authority": study["launch"]["authority"], "offline_strong_reference": offline_ref,
                           "episode_hashes": study["episodes"]}


def analyze():
    protocol = runner.read_protocol()
    outputs = [runner.ROOT / protocol["outputs"][key] for key in ("analysis", "publication_data")]
    if len(set(outputs)) != 2 or any(path.exists() for path in outputs):
        raise FileExistsError("analysis and publication outputs must be distinct new files")
    runner.require_pushed(protocol)
    rows, offline, provenance = load_inputs(protocol)
    result, publication = analyze_rows(protocol, rows, offline, provenance)
    visual_audit = validate_visualization(protocol, rows, runner.ROOT)
    result["visualization"] = visual_audit
    publication["visualization"] = visual_audit
    # Preflight JSON encoding of both products before exclusively creating either.
    for value in (result, publication):
        json.dumps(value, allow_nan=False)
    for path, value in zip(outputs, (result, publication)):
        runner.dump_new(path, value)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analyze", action="store_true", required=True,
                        help="requires the complete frozen study; never executes an episode")
    parser.parse_args()
    result = analyze()
    print(json.dumps({"status": result["status"], "episodes": result["completeness"]["completed_episodes"],
                      "primary_comparisons": len(result["primary_comparisons"])}))


if __name__ == "__main__":
    main()
