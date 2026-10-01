#!/usr/bin/env python3
"""Saved-data-only, exclusive-write reviewer A3 uncertainty supplement.

No environment, policy, image transformation, or learned-model imports. Scientific
inputs must equal their committed bytes at BASE; all original results are read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = "f5f244702b76d17f03cc5ec73e8b7bd7543b8942"
OUTPUT = "artifacts/research/reviewer_a3_uncertainty.json"
MODELS = [42, 123, 2026, 3407, 7777]
TRAJECTORIES = [x for x in range(8001, 8026) if x != 8024]
CONDITIONS = ["clean", "brightness_strong", "contrast_strong",
              "gaussian_blur_strong", "combined_strong", "language_3"]
REPLICATES, RNG_SEED = 10000, 271828
MATRIX = "confusion_matrix_true_rows_predicted_columns"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_sha(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False).encode())


class FrozenInputs:
    def __init__(self, root=ROOT, base=BASE):
        self.root, self.base, self.ledger = Path(root), base, {}

    def read(self, path, selectors):
        require(not Path(path).is_absolute() and ".." not in Path(path).parts,
                "Only explicit repository-relative inputs are allowed")
        data = (self.root / path).read_bytes()
        frozen = subprocess.run(["git", "show", f"{self.base}:{path}"],
                                cwd=self.root, check=True, capture_output=True).stdout
        require(data == frozen, f"Frozen input drift: {path}")
        self.ledger[path] = {"sha256": sha(data), "selectors": selectors,
                             "frozen_commit": self.base}
        return data

    def json(self, path, selectors):
        return json.loads(self.read(path, selectors))

    def recheck(self):
        for path, item in self.ledger.items():
            require(sha((self.root / path).read_bytes()) == item["sha256"],
                    f"Input changed during analysis: {path}")


def checked_matrix(metric):
    raw = metric[MATRIX]
    require(isinstance(raw, list) and len(raw) == 7 and
            all(isinstance(row, list) and len(row) == 7 for row in raw),
            "Confusion matrix must be 7 by 7")
    require(all(type(x) is int and x >= 0 for row in raw for x in row),
            "Confusion counts must be nonnegative integers")
    matrix = np.asarray(raw, dtype=np.int64)
    n, correct = int(matrix.sum()), int(np.trace(matrix))
    require(n > 0 and type(metric["examples"]) is int and metric["examples"] == n,
            "Confusion/denominator mismatch")
    require(math.isclose(metric["accuracy"], correct / n, abs_tol=1e-12, rel_tol=0),
            "Saved accuracy differs from exact counts")
    if "record_count" in metric:
        require(metric["record_count"] == n, "Record count mismatch")
    if "all_examples_correct" in metric:
        require(metric["all_examples_correct"] is (correct == n), "Perfect flag mismatch")
    return matrix


def prediction_matrix(labels, predictions):
    require(len(labels) == len(predictions), "Prediction population mismatch")
    require(all(type(x) is int and 0 <= x <= 6 for x in predictions),
            "Invalid prediction class")
    require(all(type(x) is int and 0 <= x <= 6 for x in labels), "Invalid true class")
    return np.bincount(np.asarray(labels) * 7 + np.asarray(predictions),
                       minlength=49).reshape(7, 7)


def indexed_models(rows):
    require(len(rows) == len(MODELS), "Five fixed models required")
    result = {x["training_seed"]: x for x in rows}
    require(set(result) == set(MODELS), "Missing or duplicate model identity")
    return result


def extract_counts(rows, records, denominators, checkpoints, predictions=False):
    models = indexed_models(rows)
    labels = [r["label"] for r in records]
    masks = {s: [i for i, r in enumerate(records) if r["seed"] == s]
             for s in TRAJECTORIES}
    counts = np.zeros((len(MODELS), len(TRAJECTORIES)), dtype=np.int64)
    for mi, seed in enumerate(MODELS):
        row = models[seed]
        require(row["checkpoint_sha256"] == checkpoints[seed], "Checkpoint identity drift")
        require(set(row["per_trajectory"]) == set(map(str, TRAJECTORIES)),
                "Trajectory population mismatch")
        overall = checked_matrix(row["frame_command_metrics"])
        summed = np.zeros((7, 7), dtype=np.int64)
        if predictions:
            require(np.array_equal(prediction_matrix(labels, row["predictions"]), overall),
                    "Predictions differ from aggregate confusion")
        for ti, trajectory in enumerate(TRAJECTORIES):
            matrix = checked_matrix(row["per_trajectory"][str(trajectory)])
            require(int(matrix.sum()) == int(denominators[ti]), "Trajectory denominator drift")
            true_counts = np.bincount([labels[i] for i in masks[trajectory]], minlength=7)
            require(np.array_equal(matrix.sum(axis=1), true_counts), "Class support drift")
            if predictions:
                observed = prediction_matrix([labels[i] for i in masks[trajectory]],
                                             [row["predictions"][i] for i in masks[trajectory]])
                require(np.array_equal(matrix, observed), "Trajectory prediction confusion mismatch")
            counts[mi, ti] = np.trace(matrix)
            summed += matrix
        require(np.array_equal(summed, overall), "Per-trajectory sum differs from aggregate")
    return counts


def offline_inputs(reader):
    clean_path = "artifacts/research/vla_fresh_holdout_five_seed.json"
    clean = reader.json(clean_path, ["per_model_seed[*].{training_seed,checkpoint_sha256,frame_command_metrics,per_trajectory}",
                                     "model_seed_variation.accuracy", "source_outcomes", "fresh_records_sha256"])
    audit_path = "artifacts/research/vla_fresh_holdout_audit.json"
    audit = reader.json(audit_path, ["examples_per_trajectory", "represented_seed_ids", "fresh_records_sha256"])
    records_path = "data/vla_planner_fresh_holdout_v1/records.jsonl"
    records = [json.loads(line) for line in reader.read(records_path, ["all rows: seed,frame,kind,label,image,split"]).splitlines()]
    protocol_path = "eval/research/vla_ood_protocol.yaml"
    protocol_hash = sha(reader.read(protocol_path, ["population", "conditions", "models"]))
    aggregate = reader.json("artifacts/research/vla_ood_five_seed.json",
                            ["conditions[*].{condition,model_seed_variation,per_model_seed}", "records_sha256", "clean_baseline_sha256"])
    require(clean["training_seeds"] == MODELS and aggregate["training_seeds"] == MODELS, "Model registry mismatch")
    require(clean["audit_sha256"] == reader.ledger[audit_path]["sha256"], "Audit binding mismatch")
    records_hash = reader.ledger[records_path]["sha256"]
    require(records_hash == clean["fresh_records_sha256"] == audit["fresh_records_sha256"] == aggregate["records_sha256"], "Record hash mismatch")
    require(aggregate["clean_baseline_sha256"] == reader.ledger[clean_path]["sha256"], "Clean aggregate binding mismatch")
    require(aggregate["protocol_sha256"] == protocol_hash, "OOD protocol binding mismatch")
    require(len(records) == clean["fresh_frame_command_examples"] == 10080, "Record population mismatch")
    require(len(set(r["image"] for r in records)) == 3360, "Unique image population mismatch")
    require(all(r["split"] == "test" for r in records), "Unexpected record split")
    require(sorted(set(r["seed"] for r in records)) == audit["represented_seed_ids"] == TRAJECTORIES,
            "Represented trajectory mismatch")
    require(clean["planned_source_trajectories"] == 25 and clean["failed_source_trajectories"] == 1,
            "Attempted/failed population mismatch")
    require([x["seed"] for x in clean["source_outcomes"] if not x["success"]] == [8024], "Failed source mismatch")
    denominators = np.array([sum(r["seed"] == s for r in records) for s in TRAJECTORIES], dtype=np.int64)
    require(audit["examples_per_trajectory"] == {str(s): int(n) for s, n in zip(TRAJECTORIES, denominators)}, "Audit counts mismatch")
    checkpoints = {s: r["checkpoint_sha256"] for s, r in indexed_models(clean["per_model_seed"]).items()}
    counts = [extract_counts(clean["per_model_seed"], records, denominators, checkpoints)]
    all_conditions = {c["condition"]["id"]: c for c in aggregate["conditions"]}
    require(len(all_conditions) == len(aggregate["conditions"]) == 25, "Condition registry mismatch")
    metadata = [all_conditions["clean"]["condition"]]
    ids = [f"test-{r['seed']}/frame-{r['frame']:05d}/{r['kind']}" for r in records]
    require(len(ids) == len(set(ids)), "Duplicate record identity")
    for condition in CONDITIONS[1:]:
        path = f"artifacts/research/vla_ood_per_condition/{condition}.json"
        raw = reader.json(path, ["condition", "protocol_sha256", "records_sha256", "ordered_example_ids_sha256",
                                 "per_seed[*].{training_seed,checkpoint_sha256,predictions,frame_command_metrics,per_trajectory}"])
        require(raw["schema_version"] == "mise.research.vla-ood-condition.v1" and raw["status"] == "complete", "Incomplete OOD artifact")
        require(raw["condition"] == all_conditions[condition]["condition"], "Condition metadata mismatch")
        require(raw["protocol_sha256"] == protocol_hash and raw["records_sha256"] == records_hash,
                "OOD source binding mismatch")
        require(raw["ordered_example_ids_sha256"] == json_sha(ids), "Ordered prediction identity mismatch")
        require(raw["examples"] == 10080 and raw["independent_represented_trajectories"] == 24
                and raw["unique_images"] == 3360, "OOD population mismatch")
        counts.append(extract_counts(raw["per_seed"], records, denominators, checkpoints, predictions=True))
        metadata.append(raw["condition"])
    counts = np.stack(counts)
    for ci, condition in enumerate(CONDITIONS):
        recovered = counts[ci].sum(axis=1) / denominators.sum()
        saved_models = indexed_models(all_conditions[condition]["per_model_seed"])
        for mi, seed in enumerate(MODELS):
            require(math.isclose(float(recovered[mi]), saved_models[seed]["frame_command_metrics"]["accuracy"], abs_tol=1e-12, rel_tol=0), "Saved model point changed")
        require(math.isclose(float(recovered.mean()), all_conditions[condition]["model_seed_variation"]["accuracy"]["mean"], abs_tol=1e-12, rel_tol=0), "Saved panel point changed")
    return counts, denominators, metadata, checkpoints


def distribution(values):
    x = np.asarray(values, dtype=float)
    q1, median, q3 = np.quantile(x, [0.25, 0.5, 0.75], method="linear")
    return {"n_trajectories": len(x), "minimum": float(x.min()), "q1": float(q1),
            "median": float(median), "q3": float(q3), "iqr": float(q3 - q1),
            "maximum": float(x.max()), "imperfect_trajectories": int((x < 1).sum())}


def cluster_bootstrap(correct, denominators, *, replicates=REPLICATES, seed=RNG_SEED):
    """C x M x T counts; T whole clusters, M fixed fitted models, C paired conditions."""
    correct, denominators = np.asarray(correct), np.asarray(denominators)
    require(correct.ndim == 3 and denominators.ndim == 1 and correct.shape[2] == len(denominators), "Count dimensions invalid")
    require(np.issubdtype(correct.dtype, np.integer) and np.issubdtype(denominators.dtype, np.integer), "Counts must be integer")
    require(bool(np.all(denominators > 0) and np.all(correct >= 0) and np.all(correct <= denominators)), "Invalid correct/total counts")
    require(type(replicates) is int and replicates > 1, "Invalid replicate count")
    trajectories = len(denominators)
    rng = np.random.Generator(np.random.PCG64(seed))
    draws = rng.integers(0, trajectories, size=(replicates, trajectories), dtype=np.int64)
    weights = np.zeros((replicates, trajectories), dtype=np.int64)
    np.add.at(weights, (np.arange(replicates)[:, None], draws), 1)
    sampled_n = weights @ denominators
    model_accuracy = np.einsum("rt,cmt->rcm", weights, correct) / sampled_n[:, None, None]
    panel_accuracy = model_accuracy.mean(axis=2)
    point_models = correct.sum(axis=2) / denominators.sum()
    point_panel = point_models.mean(axis=1)
    results = []
    for ci in range(correct.shape[0]):
        trajectory_accuracy = correct[ci] / denominators
        delta = panel_accuracy[:, 0] - panel_accuracy[:, ci]
        results.append({
            "point_estimate": float(point_panel[ci]),
            "confidence_interval": np.quantile(panel_accuracy[:, ci], [.025, .975], method="linear").tolist(),
            "per_model_point_estimates": point_models[ci].tolist(),
            "per_model_confidence_intervals": np.quantile(model_accuracy[:, ci, :], [.025, .975], axis=0, method="linear").T.tolist(),
            "fitted_model_sample_sd": float(np.std(point_models[ci], ddof=1)) if correct.shape[1] > 1 else None,
            "paired_clean_minus_condition": {"point_estimate": float(point_panel[0] - point_panel[ci]),
                "confidence_interval": np.quantile(delta, [.025, .975], method="linear").tolist()},
            "trajectory_five_model_mean_distribution": distribution(trajectory_accuracy.mean(axis=0)),
            "per_model_trajectory_distributions": [distribution(a) for a in trajectory_accuracy],
            "trajectory_mean_accuracies": trajectory_accuracy.mean(axis=0).tolist(),
            "per_model_trajectory_accuracies": trajectory_accuracy.tolist(),
            "trajectories_with_error_in_any_model": int(np.any(correct[ci] < denominators, axis=0).sum()),
            "trajectories_with_error_in_all_models": int(np.all(correct[ci] < denominators, axis=0).sum()),
            "exact_correct_counts_model_by_trajectory": correct[ci].tolist(),
        })
    return {"conditions": results, "draw_multiplicity_sha256": sha(weights.astype("<i8").tobytes(order="C")),
            "draw_multiplicity_encoding": "C-order little-endian signed int64, replicates x trajectories",
            "replicates": replicates, "rng_seed": seed, "bit_generator": "PCG64"}


def outcome_map(rows, seeds, endpoint):
    require(len(rows) == len(seeds), "Wrong paired population length")
    result = {}
    for row in rows:
        require(type(row["seed"]) is int and row["seed"] not in result, "Duplicate/invalid episode seed")
        require(type(row[endpoint]) is bool, "Binary endpoint must be a literal boolean")
        require(row.get("direct_object_write", False) is False, "Direct object write in paired source")
        result[row["seed"]] = row[endpoint]
    require(set(result) == set(seeds), "Missing or unexpected paired environment")
    return result


def paired_record(reference, candidate, *, identifier, reference_name, candidate_name, endpoint, scope):
    from paired_binary_uncertainty import PairedTable, paired_binary_summary
    require(set(reference) == set(candidate) and len(reference) > 0, "Unmatched paired identities")
    bins = {"both_success": [], "reference_only": [], "candidate_only": [], "neither_success": []}
    for seed in sorted(reference):
        r, c = reference[seed], candidate[seed]
        require(type(r) is bool and type(c) is bool, "Nonboolean paired endpoint")
        key = "both_success" if r and c else "reference_only" if r else "candidate_only" if c else "neither_success"
        bins[key].append(seed)
    summary = paired_binary_summary(PairedTable(**{k: len(v) for k, v in bins.items()}))
    return {"id": identifier, "reference": reference_name, "candidate": candidate_name,
            "endpoint": endpoint, "scope": scope, "paired_seed_ids": sorted(reference),
            "transition_seed_ids": bins, "reference_successes": sum(reference.values()),
            "candidate_successes": sum(candidate.values()), **summary}


def paired_inputs(reader):
    results = []
    def load(name, selector):
        return reader.json(f"artifacts/research/{name}.json", selector)
    def add(ref, cand, identifier, refname, candname, endpoint, scope):
        results.append(paired_record(ref, cand, identifier=identifier, reference_name=refname,
                                    candidate_name=candname, endpoint=endpoint, scope=scope))
    recovery = load("recovery_comparison_100", ["variants.*.results[*].{seed,success,direct_object_write}", "variants.*.{successes,total}"])
    ablation = load("recovery_candidate_ablation_100", ["variants.*.results[*].{seed,success,direct_object_write}", "variants.*.{successes,total}"])
    recovery_maps = {}
    for name, variant in {**recovery["variants"], **ablation["variants"]}.items():
        values = outcome_map(variant["results"], list(range(2001, 2101)), "success")
        require(sum(values.values()) == variant["successes"] and variant["total"] == 100, "Saved recovery point mismatch")
        recovery_maps[name] = values
    for name in ("none", "blind_retry", "direct_only", "cautious_only"):
        add(recovery_maps[name], recovery_maps["adaptive"], f"adaptive_minus_{name}", name, "adaptive", "full_task_success",
            "100 matched saved environments; historical run-HEAD provenance limited; candidate ablations alter registry, not isolated ranking")
    dwell = load("handoff_dwell_confirm_100", ["variants.{baseline,gated_dwell}.results[*].{seed,full_task_success,handoff_complete,reached_handoff}", "variants.{baseline,gated_dwell}.{full_task_successes,certified_handoffs,reached_handoff}"])
    require(dwell["status"] == "complete" and dwell["seeds"] == list(range(7001, 7101)), "Incomplete dwell population")
    dm = {}
    for name in ("baseline", "gated_dwell"):
        v = dwell["variants"][name]
        full = outcome_map(v["results"], dwell["seeds"], "full_task_success")
        reached = outcome_map(v["results"], dwell["seeds"], "reached_handoff")
        handoff = outcome_map(v["results"], dwell["seeds"], "handoff_complete")
        require(sum(full.values()) == v["full_task_successes"] and sum(handoff.values()) == v["certified_handoffs"]
                and sum(reached.values()) == v["reached_handoff"] == 93, "Saved dwell point mismatch")
        require(all(not handoff[s] or reached[s] for s in reached), "Certified handoff without reaching")
        dm[name] = (full, {s: handoff[s] for s in handoff if reached[s]}, reached)
    require(dm["baseline"][2] == dm["gated_dwell"][2], "Handoff reaching populations differ")
    add(dm["baseline"][0], dm["gated_dwell"][0], "gated_dwell_minus_baseline_full_task", "baseline", "gated_dwell", "full_task_success", "100 assigned matched environments; all seven unreached retained")
    add(dm["baseline"][1], dm["gated_dwell"][1], "gated_dwell_minus_baseline_handoff", "baseline", "gated_dwell", "certified_handoff_given_common_reached", "93 exact common reached environments; conditional handoff endpoint, not all 100")
    for name, seeds, contrasts in [
        ("vla_closed_loop_contrast", list(range(9101, 9131)), [("vla_clean", "vla_strong")]),
        ("vla_closed_loop_50", list(range(9001, 9051)), [(control, f"vla_{m}") for m in MODELS for control in ("ungated", "oracle")])]:
        data = load(name, ["seeds", "variants.*.{model_seed,checkpoint_sha256}", "variants.*.results[*].{seed,success,direct_object_write}"])
        require(data["status"] == "complete" and data["seeds"] == seeds, "Incomplete closed-loop population")
        maps = {k: outcome_map(v["results"], seeds, "success") for k, v in data["variants"].items()}
        for ref, cand in contrasts:
            scope = ("30 matched environments; one frozen checkpoint 2026; strong gate-only contrast factor 0.25" if name.endswith("contrast") else
                     "50 shared environments; one fixed checkpoint per comparison; oracle means structural expected-phase gate, not physical oracle")
            add(maps[ref], maps[cand], f"{name}:{cand}_minus_{ref}", ref, cand, "full_task_success", scope)
    require(len(results) == 17, "Comparison inventory changed")
    return results


def preserved_experiment_a(reader):
    analysis = reader.json("artifacts/research/useful_veto_analysis.json",
                           ["recovery_accounting", "multimodal_primary.primary_paired_difference_vs_control"])
    uncertainty = reader.json("artifacts/research/useful_veto_uncertainty.json",
                              ["status", "intervals", "recovery_accounting.bootstrap_executed"])
    accounting = analysis["recovery_accounting"]
    population = accounting["assigned_population"]
    require(population["assigned_state_slots"] == 200 and population["observed_physical_states"] == 197
            and population["technical_missing_interruption"] == 3, "Experiment A accounting changed")
    require(accounting["bootstrap_executed"] is False and accounting["primary_withheld_for_technical_missingness"] is True,
            "Experiment A blocked status changed")
    require(analysis["multimodal_primary"]["primary_paired_difference_vs_control"] is None
            and uncertainty["status"] == "blocked_missing_state_records" and uncertainty["intervals"] == {},
            "Experiment A primary/intervals changed")
    return {"status": "preserved_blocked_missing_state_records", "assigned_slots": 200,
            "observed_states": 197, "technical_missing_slots": population["technical_missing_keys"],
            "primary_withheld": True, "bootstrap_executed": False, "optional_bounds_computed": False,
            "reason": "No imputation, changed estimator, or resampling of the technically incomplete assigned population"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=OUTPUT)
    args = parser.parse_args(argv)
    output = ROOT / args.output
    require(output.resolve().parent == (ROOT / "artifacts/research").resolve(), "Output must remain in artifacts/research")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    reader = FrozenInputs()
    correct, totals, metadata, checkpoints = offline_inputs(reader)
    paired = paired_inputs(reader)
    preserved = preserved_experiment_a(reader)
    bootstrap = cluster_bootstrap(correct, totals)
    for metadata_row, result in zip(metadata, bootstrap["conditions"]):
        result["condition"] = metadata_row
    report = {
        "schema_version": "mise.reviewer-a3.saved-data-uncertainty.v1", "status": "complete",
        "frozen_scientific_base": BASE, "analysis_scope": "retrospective saved-data supplement, not original-study preregistration",
        "new_episodes": 0, "new_model_calls": 0, "new_corruptions": 0,
        "offline": {"attempted_source_trajectories": 25, "represented_trajectory_ids": TRAJECTORIES,
            "excluded_failed_source": {"seed": 8024, "reason": "no saved classifier evaluation records; not imputed"},
            "record_denominators": totals.tolist(), "frame_command_records_per_model_condition": int(totals.sum()),
            "unique_images_per_condition": 3360, "fixed_model_seeds": MODELS,
            "checkpoint_sha256": {str(k): v for k, v in checkpoints.items()},
            "model_resampling": False, "record_resampling": False, "paired_conditions": CONDITIONS,
            "estimator": "record-weighted accuracy per model, equally averaged over five fixed fitted models",
            "interval_method": "whole-trajectory percentile bootstrap; same multiplicities across all models and conditions",
            "confidence_level": .95, "interval_is_exact": False, "intervals_are_simultaneous": False,
            "quantile_method": "linear", "accuracy_units": "proportion; multiply by 100 for percent",
            "drop_direction": "clean_minus_condition", "drop_units": "proportion; multiply by 100 for percentage points",
            "clean_prediction_availability": "per-trajectory confusion counts only; no reconstructed per-record predictions",
            **bootstrap},
        "paired_binary": {"comparisons": paired, "n_comparisons": len(paired),
            "interval_scope": "retrospective nominal marginal 95%; no new confirmatory family or multiplicity claim",
            "environment_pooling_across_models": False, "zero_discordance_is_equivalence": False},
        "experiment_a": preserved,
        "limits": ["Twenty-four represented source clusters, not 10080 independent command records or 120 independent model-trajectory units",
            "Five fitted checkpoints are a fixed panel; fitted-model SD is not environment/trajectory uncertainty",
            "Conditional on successful source collection and represented trajectories; failed 8024 and new tasks/views remain outside this interval",
            "Percentile intervals are approximate, pointwise and model-dependent; small selected clusters do not guarantee nominal population coverage",
            "Paired-score intervals are not exact, simultaneous, equivalence or noninferiority intervals",
            "Historical recovery comparisons retain their original execution-provenance limitations and differing candidate registries"],
        "sources": reader.ledger,
        "implementation": {"script_path": str(Path(__file__).relative_to(ROOT)), "script_sha256": sha(Path(__file__).read_bytes()),
            "paired_utility_path": "scripts/paired_binary_uncertainty.py",
            "paired_utility_sha256": sha((ROOT / "scripts/paired_binary_uncertainty.py").read_bytes()),
            "python": platform.python_version(), "numpy": np.__version__},
    }
    reader.recheck()
    payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    with output.open("x", encoding="utf-8") as stream:
        stream.write(payload)
    for item in bootstrap["conditions"]:
        print(item["condition"]["id"], item["point_estimate"], item["confidence_interval"])
    print(f"Wrote {output.relative_to(ROOT)}; {len(paired)} paired comparisons; no new experiments")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
