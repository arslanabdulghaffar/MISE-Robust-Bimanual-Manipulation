"""Aggregate the frozen Phase 3B conditions without running model inference.

The clean condition is read from the canonical Phase 3A aggregate. New condition
metrics are independently checked against their saved predictions before any
output is written. Model-seed and trajectory summaries remain separate.
"""

from __future__ import annotations

import itertools
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from evaluate_vla_planner_test import classification_metrics
from vla_ood_common import PROTOCOL, ROOT, command_for, conditions, example_id, load_inputs, sha256


PER_CONDITION = ROOT / "artifacts/research/vla_ood_per_condition"
OUTPUT = ROOT / "artifacts/research/vla_ood_five_seed.json"
FAILURES = ROOT / "artifacts/research/vla_ood_failure_examples.json"
PRIMARY_METRICS = ("accuracy", "macro_recall", "macro_f1")
CLASS_METRICS = ("precision", "recall", "f1")
CONFUSION = "confusion_matrix_true_rows_predicted_columns"
CLASS_NAMES = {
    "0": "WAIT_OR_BLOCKED", "1": "drawer_and_mug_parallel",
    "2": "plate_center", "3": "retrieve_spoon", "4": "spoon_handoff",
    "5": "spoon_right", "6": "fork_left",
}


def describe(values: list[float], unit: str) -> dict:
    if not values or any(not math.isfinite(value) for value in values):
        raise ValueError("finite nonempty summary values required")
    return {
        "mean": statistics.mean(values),
        "sample_standard_deviation": statistics.stdev(values) if len(values) > 1 else None,
        "minimum": min(values), "maximum": max(values), "n": len(values), "unit": unit,
    }


def assert_equal(actual: Any, expected: Any, context: str) -> None:
    """Require every expected field; permit provenance fields in saved metrics."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or not expected.keys() <= actual.keys():
            raise ValueError(f"{context}: missing expected mapping fields")
        for key, value in expected.items():
            assert_equal(actual[key], value, f"{context}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"{context}: sequence length mismatch")
        for index, value in enumerate(expected):
            assert_equal(actual[index], value, f"{context}[{index}]")
    elif isinstance(expected, float):
        if not isinstance(actual, (float, int)) or not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError(f"{context}: {actual!r} != {expected!r}")
    elif actual != expected:
        raise ValueError(f"{context}: {actual!r} != {expected!r}")


def metric_drop(clean: dict, shifted: dict) -> dict:
    return {
        **{metric: clean[metric] - shifted[metric] for metric in PRIMARY_METRICS},
        "per_class": {
            label: {metric: clean["per_class"][label][metric] - shifted["per_class"][label][metric]
                    for metric in CLASS_METRICS}
            for label in CLASS_NAMES
        },
    }


def verify_metrics(row: dict, labels: list[int], indices: dict[str, list[int]], context: str) -> None:
    predictions = row["predictions"]
    if len(predictions) != len(labels) or any(type(value) is not int or value not in range(7) for value in predictions):
        raise ValueError(f"{context}: predictions do not match frozen population or label range")
    assert_equal(row["frame_command_metrics"], classification_metrics(predictions, labels, 7), context)
    if set(row["per_trajectory"]) != set(indices):
        raise ValueError(f"{context}: trajectory population mismatch")
    for trajectory, selected in indices.items():
        predicted = [predictions[index] for index in selected]
        truth = [labels[index] for index in selected]
        expected = classification_metrics(predicted, truth, 7)
        expected["all_examples_correct"] = all(p == y for p, y in zip(predicted, truth))
        expected["trajectory_id"] = f"test-{trajectory}"
        expected["record_count"] = len(selected)
        expected["failures_by_true_class"] = {
            label: sum(y == int(label) and p != y for p, y in zip(predicted, truth))
            for label in CLASS_NAMES
        }
        assert_equal(row["per_trajectory"][trajectory], expected, f"{context}.trajectory.{trajectory}")
    runtime = row["runtime_seconds"]
    if not isinstance(runtime, (int, float)) or not math.isfinite(runtime) or runtime < 0:
        raise ValueError(f"{context}: invalid runtime")


def check_clean_population(row: dict, labels: list[int], indices: dict[str, list[int]], seed: int) -> None:
    """Check denominators in canonical metrics; never synthesize clean predictions."""
    if set(row["per_trajectory"]) != set(indices):
        raise ValueError(f"clean seed {seed}: trajectory population mismatch")
    metrics = [(row["frame_command_metrics"], labels)] + [
        (row["per_trajectory"][trajectory], [labels[index] for index in selected])
        for trajectory, selected in indices.items()
    ]
    for metric, truth in metrics:
        if metric["examples"] != len(truth):
            raise ValueError(f"clean seed {seed}: examples mismatch")
        for label in CLASS_NAMES:
            support = truth.count(int(label))
            if metric["per_class"][label]["support"] != support or sum(metric[CONFUSION][int(label)]) != support:
                raise ValueError(f"clean seed {seed}: class support mismatch")


def aggregate_condition(condition: dict, rows: list[dict], clean: dict[int, dict], trajectories: list[str], thresholds: list[float]) -> dict:
    per_model = []
    for row in rows:
        seed = row["training_seed"]
        # Predictions remain in the checksummed per-condition source artifact.
        reduced = {key: value for key, value in row.items() if key != "predictions"}
        reduced["clean_minus_condition"] = metric_drop(clean[seed]["frame_command_metrics"], row["frame_command_metrics"])
        reduced["per_trajectory_clean_minus_condition"] = {
            trajectory: metric_drop(clean[seed]["per_trajectory"][trajectory], row["per_trajectory"][trajectory])
            for trajectory in trajectories
        }
        per_model.append(reduced)
    model_variation = {
        metric: describe([row["frame_command_metrics"][metric] for row in rows], "training_seed")
        for metric in PRIMARY_METRICS
    }
    drop_variation = {
        metric: describe([row["clean_minus_condition"][metric] for row in per_model], "training_seed")
        for metric in PRIMARY_METRICS
    }
    per_class = {
        label: {
            "class_name": name, "support_per_model": rows[0]["frame_command_metrics"]["per_class"][label]["support"],
            **{metric: describe([row["frame_command_metrics"]["per_class"][label][metric] for row in rows], "training_seed")
               for metric in CLASS_METRICS},
            "clean_minus_condition": {
                metric: describe([row["clean_minus_condition"]["per_class"][label][metric] for row in per_model], "training_seed")
                for metric in CLASS_METRICS
            },
        }
        for label, name in CLASS_NAMES.items()
    }
    trajectory_means = {
        trajectory: {
            **{metric: statistics.mean(row["per_trajectory"][trajectory][metric] for row in rows) for metric in PRIMARY_METRICS},
            "clean_minus_condition": {
                metric: statistics.mean(row["per_trajectory_clean_minus_condition"][trajectory][metric] for row in per_model)
                for metric in PRIMARY_METRICS
            },
            "model_seed_variation": {
                metric: describe([row["per_trajectory"][trajectory][metric] for row in rows], "training_seed")
                for metric in PRIMARY_METRICS
            },
        }
        for trajectory in trajectories
    }
    def below(values: list[float], threshold: float) -> dict:
        count = sum(value < threshold for value in values)
        return {"count": count, "trajectories": len(values), "proportion": count / len(values)}

    return {
        "condition": condition, "per_model_seed": per_model,
        "model_seed_variation": model_variation, "clean_minus_condition": drop_variation,
        "per_class": per_class,
        "mean_confusion_matrix_true_rows_predicted_columns": [
            [statistics.mean(row["frame_command_metrics"][CONFUSION][actual][predicted] for row in rows)
             for predicted in range(7)] for actual in range(7)
        ],
        "trajectory_variation": {
            "five_model_mean_by_trajectory": trajectory_means,
            "across_trajectory_five_model_mean": {
                metric: describe([trajectory_means[trajectory][metric] for trajectory in trajectories], "source_trajectory")
                for metric in PRIMARY_METRICS
            },
            "across_trajectory_five_model_mean_drop": {
                metric: describe([trajectory_means[trajectory]["clean_minus_condition"][metric] for trajectory in trajectories], "source_trajectory")
                for metric in PRIMARY_METRICS
            },
            "per_model_seed": {
                str(row["training_seed"]): {
                    "metrics": {metric: describe([row["per_trajectory"][trajectory][metric] for trajectory in trajectories], "source_trajectory") for metric in PRIMARY_METRICS},
                    "clean_minus_condition": {metric: describe([row["per_trajectory_clean_minus_condition"][trajectory][metric] for trajectory in trajectories], "source_trajectory") for metric in PRIMARY_METRICS},
                }
                for row in per_model
            },
            "strictly_below_accuracy_threshold": {
                str(threshold): {
                    "per_model_seed": {str(row["training_seed"]): below([row["per_trajectory"][trajectory]["accuracy"] for trajectory in trajectories], threshold) for row in rows},
                    "five_model_trajectory_mean": below([trajectory_means[trajectory]["accuracy"] for trajectory in trajectories], threshold),
                }
                for threshold in thresholds
            },
            "fragility_ranking": [
                {"trajectory_seed": int(trajectory), "five_model_mean_accuracy": trajectory_means[trajectory]["accuracy"],
                 "clean_minus_condition_accuracy": trajectory_means[trajectory]["clean_minus_condition"]["accuracy"]}
                for trajectory in sorted(trajectories, key=lambda key: (trajectory_means[key]["accuracy"], int(key)))
            ],
        },
    }


def json_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def check_condition_provenance(payload: dict, condition: dict, protocol: dict, records: list[dict], paraphrases: dict) -> None:
    expected = {
        "schema_version": "mise.research.vla-ood-condition.v1", "status": "complete",
        "condition": condition, "protocol_sha256": sha256(PROTOCOL),
        "records_sha256": protocol["population"]["fresh_records_sha256"],
        "examples": len(records), "unique_images": protocol["population"]["unique_images"],
        "independent_represented_trajectories": len(protocol["population"]["represented_seeds"]),
        "ordered_example_ids_sha256": json_digest([example_id(record) for record in records]),
        "commands_sha256": json_digest([command_for(record, condition["language_set"], paraphrases) for record in records]),
        "provenance": {
            "evaluator_sha256": sha256(ROOT / "scripts/evaluate_vla_ood.py"),
            "common_implementation_sha256": sha256(ROOT / "scripts/vla_ood_common.py"),
        },
        "canonical_checks": {"canonical_image_preprocess_exactly_equal": True, "clean_model_inference_performed": False},
    }
    assert_equal(payload, expected, f"{condition['id']}.provenance")
    digest = payload.get("image_cache_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError(f"{condition['id']}: missing or invalid image-cache hash")


def shared_errors(condition: dict, rows: list[dict], records: list[dict], paraphrases: dict) -> dict:
    errors = {
        row["training_seed"]: {index for index, (prediction, record) in enumerate(zip(row["predictions"], records)) if prediction != record["label"]}
        for row in rows
    }
    shared = set.intersection(*errors.values())
    union = set.union(*errors.values())
    pairs = []
    for left, right in itertools.combinations(errors, 2):
        pair_union = errors[left] | errors[right]
        pairs.append({"training_seeds": [left, right], "intersection_errors": len(errors[left] & errors[right]),
                      "union_errors": len(pair_union), "jaccard": len(errors[left] & errors[right]) / len(pair_union) if pair_union else 1.0})
    examples = {}
    for label in CLASS_NAMES:
        candidates = sorted(index for index in shared if records[index]["label"] == int(label))
        selection = "all_five_models_wrong"
        if not candidates:
            candidates = sorted(index for index in union if records[index]["label"] == int(label))
            selection = "at_least_one_model_wrong"
        examples[label] = {"selection": selection, "candidate_count": len(candidates), "examples": []}
        for index in candidates[:5]:
            record = records[index]
            examples[label]["examples"].append({
                "record_index": index,
                "example_id": example_id(record),
                "trajectory_seed": record["seed"], "frame": record["frame"], "kind": record["kind"],
                "true_label": record["label"], "source_phase": record["source_phase"],
                "requested_phase": record.get("requested_phase"),
                "original_command": record["command"], "ood_command": command_for(record, condition.get("language_set"), paraphrases),
                "image_path": record["image"],
                "predictions_by_training_seed": {str(row["training_seed"]): row["predictions"][index] for row in rows},
            })
    return {
        "condition": condition, "examples": len(records),
        "error_count_per_model": {str(seed): len(indices) for seed, indices in errors.items()},
        "all_five_error_count": len(shared), "union_error_count": len(union),
        "all_five_error_proportion": len(shared) / len(records), "union_error_proportion": len(union) / len(records),
        "pairwise_error_jaccard": pairs,
        "pairwise_jaccard_summary": describe([pair["jaccard"] for pair in pairs], "model_seed_pair_descriptive_only"),
        "empty_union_jaccard_convention": 1.0,
        "examples_by_true_class": examples,
    }


def wait_vs_execution(condition: dict) -> dict:
    values = []
    for row in condition["per_model_seed"]:
        per_class = row["frame_command_metrics"]["per_class"]
        support = sum(per_class[str(label)]["support"] for label in range(1, 7))
        execution_recall = sum(per_class[str(label)]["recall"] * per_class[str(label)]["support"] for label in range(1, 7)) / support
        wait_recall = per_class["0"]["recall"]
        values.append({"training_seed": row["training_seed"], "wait_recall": wait_recall,
                       "support_weighted_execution_recall": execution_recall,
                       "wait_minus_execution_recall": wait_recall - execution_recall,
                       "wait_support": per_class["0"]["support"], "execution_support": support})
    return {"per_model_seed": values, **{
        metric: describe([row[metric] for row in values], "training_seed")
        for metric in ("wait_recall", "support_weighted_execution_recall", "wait_minus_execution_recall")
    }}


def first_degradation(by_id: dict[str, dict], protocol: dict) -> dict:
    severities = protocol["conditions"]["visual_severities"]
    result = {}
    for family in [*protocol["conditions"]["visual_families"], "combined"]:
        classes = {}
        for label in CLASS_NAMES:
            curve = [{"severity": severity, "mean_recall_drop": by_id[f"{family}_{severity}"]["per_class"][label]["clean_minus_condition"]["recall"]["mean"]} for severity in severities]
            first = next((point for point in curve if point["mean_recall_drop"] >= 0.10), None)
            classes[label] = {"class_name": CLASS_NAMES[label], "first_severity": first["severity"] if first else None,
                              "mean_recall_drop_at_first": first["mean_recall_drop"] if first else None, "curve": curve}
        result[family] = {"threshold_mean_recall_drop": 0.10, "severity_order": severities, "per_class": classes,
                          "classes_first_crossing_by_severity": {severity: [label for label in CLASS_NAMES if classes[label]["first_severity"] == severity] for severity in severities}}
    return result


def matched_attribution(by_id: dict[str, dict], severities: list[str]) -> dict:
    result = {}
    language_rows = {row["training_seed"]: row for row in by_id["language_2"]["per_model_seed"]}
    for severity in severities:
        visual_rows = {row["training_seed"]: row for row in by_id[f"brightness_{severity}"]["per_model_seed"]}
        combined_rows = {row["training_seed"]: row for row in by_id[f"combined_{severity}"]["per_model_seed"]}
        values = []
        for seed in language_rows:
            row = {"training_seed": seed}
            for metric in PRIMARY_METRICS:
                language = language_rows[seed]["clean_minus_condition"][metric]
                visual = visual_rows[seed]["clean_minus_condition"][metric]
                combined = combined_rows[seed]["clean_minus_condition"][metric]
                row[metric] = {"language2_drop": language, "brightness_drop": visual, "combined_drop": combined,
                               "additional_combined_drop_over_language2": combined - language,
                               "additional_combined_drop_over_brightness": combined - visual,
                               "combined_minus_sum_of_individual_drops": combined - language - visual}
            values.append(row)
        result[severity] = {"per_model_seed": values, "model_seed_variation": {
            metric: {name: describe([row[metric][name] for row in values], "training_seed") for name in values[0][metric]}
            for metric in PRIMARY_METRICS
        }}
    return {"interpretation": "Descriptive matched comparisons on identical records; residuals are not causal identification or significance tests.", "per_severity": result}


def figure_data(aggregates: list[dict], protocol: dict, degradation: dict) -> dict:
    by_id = {row["condition"]["id"]: row for row in aggregates}
    trajectories = [str(seed) for seed in protocol["population"]["represented_seeds"]]
    def point(condition_id: str) -> dict:
        row = by_id[condition_id]
        return {"condition": row["condition"], "metrics": row["model_seed_variation"], "clean_minus_condition": row["clean_minus_condition"]}
    return {
        "units": "Accuracy/recall/F1/drop use fractions; standard deviations summarize five model seeds.",
        "panel_a_clean_and_language": [point(name) for name in ["clean", *protocol["conditions"]["language"]]],
        "panel_b_visual_severity_curves": {
            family: [point("clean"), *[point(f"{family}_{severity}") for severity in protocol["conditions"]["visual_severities"]]]
            for family in protocol["conditions"]["visual_families"]
        },
        "panel_c_matched_combined": {severity: [point("clean"), point("language_2"), point(f"brightness_{severity}"), point(f"combined_{severity}")] for severity in protocol["conditions"]["visual_severities"]},
        "panel_d_trajectory_accuracy_heatmap": {
            "condition_ids": list(by_id), "trajectory_seeds": [int(seed) for seed in trajectories],
            "five_model_mean_accuracy_rows": [[row["trajectory_variation"]["five_model_mean_by_trajectory"][seed]["accuracy"] for seed in trajectories] for row in aggregates],
            "five_model_mean_clean_minus_condition_rows": [[row["trajectory_variation"]["five_model_mean_by_trajectory"][seed]["clean_minus_condition"]["accuracy"] for seed in trajectories] for row in aggregates],
        },
        "panel_e_class_degradation": {
            "class_names": CLASS_NAMES, "condition_ids": list(by_id),
            "mean_recall_rows": [[row["per_class"][label]["recall"]["mean"] for label in CLASS_NAMES] for row in aggregates],
            "mean_clean_minus_condition_recall_rows": [[row["per_class"][label]["clean_minus_condition"]["recall"]["mean"] for label in CLASS_NAMES] for row in aggregates],
            "first_degradation_by_family": degradation,
        },
    }


def analyze() -> tuple[dict, dict]:
    protocol, records, baseline = load_inputs()
    protocol_hash = sha256(PROTOCOL)
    record_hash = protocol["population"]["fresh_records_sha256"]
    seeds = list(protocol["models"]["checkpoint_sha256"])
    trajectories = [str(seed) for seed in protocol["population"]["represented_seeds"]]
    labels = [record["label"] for record in records]
    indices: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(records):
        indices[str(record["seed"])].append(index)
    if len(records) != protocol["population"]["examples"] or sorted(indices, key=int) != trajectories:
        raise ValueError("record population does not match frozen protocol")
    clean_rows = baseline["per_model_seed"]
    clean = {row["training_seed"]: row for row in clean_rows}
    if len(clean_rows) != len(seeds) or set(clean) != set(seeds):
        raise ValueError("clean model-seed population mismatch")
    for seed in seeds:
        if clean[seed]["checkpoint_sha256"] != protocol["models"]["checkpoint_sha256"][seed] or clean[seed]["fresh_records_sha256"] != record_hash:
            raise ValueError(f"clean seed {seed}: provenance mismatch")
        check_clean_population(clean[seed], labels, indices, seed)
    thresholds = protocol["metrics"]["trajectory_accuracy_thresholds"]
    clean_condition = {"id": "clean", "family": "clean", "severity": None, "language_set": None, "visual_family": None, "visual_value": None}
    # Keep only normal metrics from Phase 3A; causal metrics are unrelated here.
    reused_rows = [{key: clean[seed][key] for key in ("training_seed", "checkpoint_sha256", "frame_command_metrics", "per_trajectory")} for seed in seeds]
    aggregates = [aggregate_condition(clean_condition, reused_rows, clean, trajectories, thresholds)]
    aggregates[0]["provenance"] = {"reused_without_inference": True, "artifact": protocol["population"]["clean_baseline"], "sha256": protocol["population"]["clean_baseline_sha256"]}
    paraphrases = json.loads((ROOT / protocol["language"]["companion"]).read_text())
    failure_conditions = []
    prediction_provenance = []
    image_hashes = {}
    transform_seconds = 0.0
    inference_seconds = 0.0
    expected_conditions = conditions(protocol)
    if len(expected_conditions) != protocol["conditions"]["newly_evaluated_conditions"]:
        raise ValueError("condition specification count mismatch")
    expected_paths = {f"{condition['id']}.json" for condition in expected_conditions}
    actual_paths = {path.name for path in PER_CONDITION.glob("*.json")}
    if actual_paths != expected_paths:
        raise ValueError(f"condition artifacts mismatch: missing={sorted(expected_paths - actual_paths)}, unexpected={sorted(actual_paths - expected_paths)}")
    for condition in expected_conditions:
        path = PER_CONDITION / f"{condition['id']}.json"
        payload = json.loads(path.read_text())
        check_condition_provenance(payload, condition, protocol, records, paraphrases)
        image_hashes[condition["id"]] = payload["image_cache_sha256"]
        rows_by_seed = {row["training_seed"]: row for row in payload["per_seed"]}
        if len(payload["per_seed"]) != len(seeds) or set(rows_by_seed) != set(seeds):
            raise ValueError(f"{path}: model-seed population mismatch")
        rows = [rows_by_seed[seed] for seed in seeds]
        for row in rows:
            seed = row["training_seed"]
            if row["checkpoint_sha256"] != protocol["models"]["checkpoint_sha256"][seed]:
                raise ValueError(f"{path}: checkpoint mismatch for seed {seed}")
            verify_metrics(row, labels, indices, f"{condition['id']}.seed_{seed}")
            inference_seconds += row["runtime_seconds"]
        transform_runtime = payload["image_transform_wall_seconds"]
        if not isinstance(transform_runtime, (float, int)) or not math.isfinite(transform_runtime) or transform_runtime < 0:
            raise ValueError(f"{path}: invalid transform runtime")
        transform_seconds += transform_runtime
        aggregated = aggregate_condition(condition, rows, clean, trajectories, thresholds)
        provenance = {
            "artifact": str(path.relative_to(ROOT)), "sha256": sha256(path),
            "ordered_prediction_examples_per_model": len(records),
            **{key: payload[key] for key in ("image_cache_sha256", "commands_sha256", "ordered_example_ids_sha256")},
            "implementation": {key: payload["provenance"][key] for key in ("evaluator_sha256", "common_implementation_sha256")},
        }
        aggregated["provenance"] = provenance
        aggregated["image_transform_wall_seconds"] = transform_runtime
        aggregates.append(aggregated)
        prediction_provenance.append(provenance)
        if condition.get("language_set") is not None or condition.get("severity") == "strong":
            failure_conditions.append(shared_errors(condition, rows, records, paraphrases))
    if len(aggregates) != protocol["conditions"]["total_including_reused_clean"]:
        raise ValueError("aggregate condition count mismatch")
    if len({image_hashes[condition_id] for condition_id in protocol["conditions"]["language"]}) != 1:
        raise ValueError("language-only conditions used different image caches")
    for severity in protocol["conditions"]["visual_severities"]:
        if image_hashes[f"brightness_{severity}"] != image_hashes[f"combined_{severity}"]:
            raise ValueError(f"matched brightness/combined image-cache mismatch: {severity}")
    by_id = {row["condition"]["id"]: row for row in aggregates}
    degradation = first_degradation(by_id, protocol)
    wait_execution = {condition_id: wait_vs_execution(row) for condition_id, row in by_id.items()}
    attribution = matched_attribution(by_id, protocol["conditions"]["visual_severities"])
    common = {
        "protocol_sha256": protocol_hash, "records_sha256": record_hash,
        "clean_baseline_sha256": protocol["population"]["clean_baseline_sha256"],
        "training_seeds": seeds, "represented_trajectory_seeds": [int(seed) for seed in trajectories],
        "examples_per_condition_per_model": len(records), "class_names": CLASS_NAMES,
    }
    failure_report = {
        "schema_version": "mise.research.vla-ood-failure-examples.v1", **common,
        "selection_policy": protocol["failure_analysis"],
        "image_dataset": protocol["population"]["dataset"], "condition_results": failure_conditions,
        "source_prediction_artifacts": prediction_provenance,
        "clean_error_overlap": "Unavailable: clean predictions were not saved and clean inference was not repeated.",
    }
    aggregate = {
        "schema_version": "mise.research.vla-ood-five-seed.v1", **common,
        "planned_source_trajectories": protocol["population"]["planned_source_trajectories"],
        "represented_holdout_trajectories": len(trajectories),
        "excluded_failed_source_seed": protocol["population"]["excluded_failed_source_seed"],
        "unique_images": protocol["population"]["unique_images"],
        "new_model_condition_evaluations": len(expected_conditions) * len(seeds),
        "provenance_checks": {"saved_metrics_recomputed_from_all_ordered_predictions": True,
                              "language_only_image_cache_hashes_match": True,
                              "matched_brightness_and_combined_image_cache_hashes_match": True,
                              "image_transformations_repeated_during_aggregation": False},
        "conditions": aggregates,
        "failure_analysis": {
            "shared_errors": [{key: value for key, value in row.items() if key != "examples_by_true_class"} for row in failure_conditions],
            "first_class_degradation": degradation, "wait_vs_execution": wait_execution,
            "matched_combined_attribution": attribution,
            "failure_examples_artifact": str(FAILURES.relative_to(ROOT)),
        },
        "figure_data": figure_data(aggregates, protocol, degradation),
        "runtime": {"image_transform_wall_seconds_sum": transform_seconds, "new_inference_wall_seconds_sum": inference_seconds,
                    "clean_inference_repeated": False, "new_condition_inference_and_transform_seconds_sum": inference_seconds + transform_seconds},
        "interpretation": protocol["interpretation"],
        "uncertainty_units": "Model-seed SD uses five fixed models; trajectory variation uses 24 source trajectories. Correlated frames/commands do not form independent replicates. No frame-based significance tests.",
    }
    return aggregate, failure_report


def main() -> None:
    for path in (OUTPUT, FAILURES):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite {path}")
    aggregate, failures = analyze()
    # Exclusive creation prevents an intervening process from being overwritten.
    FAILURES.parent.mkdir(parents=True, exist_ok=True)
    with FAILURES.open("x") as handle:
        handle.write(json.dumps(failures, indent=2, sort_keys=True, allow_nan=False) + "\n")
    aggregate["failure_analysis"]["failure_examples_sha256"] = sha256(FAILURES)
    with OUTPUT.open("x") as handle:
        handle.write(json.dumps(aggregate, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print("condition | accuracy % (model SD pp) | clean drop pp | trajectory mean min/max % | mean-trajectory <90%")
    for row in aggregate["conditions"]:
        accuracy = row["model_seed_variation"]["accuracy"]
        trajectory = row["trajectory_variation"]["across_trajectory_five_model_mean"]["accuracy"]
        below90 = row["trajectory_variation"]["strictly_below_accuracy_threshold"]["0.9"]["five_model_trajectory_mean"]["count"]
        print(f"{row['condition']['id']} | {100*accuracy['mean']:.3f} ({100*accuracy['sample_standard_deviation']:.3f}) | "
              f"{100*row['clean_minus_condition']['accuracy']['mean']:.3f} | "
              f"{100*trajectory['minimum']:.3f}/{100*trajectory['maximum']:.3f} | {below90}/24")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} and {FAILURES.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
