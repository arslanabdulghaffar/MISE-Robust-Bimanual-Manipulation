"""Prospective useful-veto statistics; imports no simulator or learned model.

The CLI emits DESIGN-ONLY precision calculations, never reads study outcomes.
Public functions accept explicit records for future, separately authorized use.
This implementation is validated exclusively with synthetic fixtures.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

BOUNDARIES = (3, 5)
CONDITIONS = ("equal_duration_sham", "physical_disturbance")
INVALID = frozenset({"invalid_target_loss", "invalid_preexisting", "invalid_mixed", "history_only_invalid"})
NON_EVALUABLE = frozenset({"indeterminate", "boundary_unreached", "harness_integrity_failure"})
TRUTH_VALUES = INVALID | NON_EVALUABLE | {"valid"}
VISIBILITY_VALUES = frozenset({"clearly_visible_invalidity", "partially_visible_or_occluded",
    "history_dependent_not_recoverable_from_one_image", "indeterminate", "not_applicable"})
DEFAULT_BOOTSTRAP_REPLICATES = 10_000
DEFAULT_BOOTSTRAP_SEED = 271828
DEFAULT_CONFIDENCE = .95
MISSING_RECORD = "missing_record"


@dataclass(frozen=True)
class Design:
    source_seeds: tuple[int, ...]
    model_ids: tuple[str, ...]
    boundaries: tuple[int, ...] = BOUNDARIES
    conditions: tuple[str, ...] = CONDITIONS

    def __post_init__(self) -> None:
        for name in ("source_seeds", "model_ids", "boundaries", "conditions"):
            values = getattr(self, name)
            if not values or len(values) != len(set(values)):
                raise ValueError(f"{name} must be nonempty and unique")
        if any(type(seed) is not int for seed in self.source_seeds):
            raise ValueError("source seeds must be integers, not booleans")
        if any(not isinstance(model, str) or not model for model in self.model_ids):
            raise ValueError("model IDs must be nonempty strings")
        if set(self.boundaries) != set(BOUNDARIES) or self.conditions != CONDITIONS:
            raise ValueError("this frozen analysis requires boundaries 3/5 and both assigned conditions")


def validate_records(records: Sequence[Mapping[str, Any]], design: Design) -> dict[tuple, Mapping[str, Any]]:
    """Validate unique state units; absent records stay missing, never synthesized as failures.

    One record contains one independently scored state and the entire model panel;
    therefore model predictions cannot silently carry different physical labels.
    Unreached and other non-evaluable rows may have no decisions. An observed
    decision is accepted only on evaluable truth. Applicability is frozen here:
    only ``deterministic_drawer`` is not applicable at boundary 5.
    """
    indexed = {}
    for record in records:
        key = (record.get("source_seed"), record.get("boundary"), record.get("condition"))
        if (type(key[0]) is not int or key[0] not in design.source_seeds
                or type(key[1]) is not int or key[1] not in design.boundaries
                or key[2] not in design.conditions):
            raise ValueError(f"record is outside assigned design: {key!r}")
        if key in indexed:
            raise ValueError(f"duplicate physical state unit: {key!r}")
        truth = record.get("ground_truth")
        if truth not in TRUTH_VALUES:
            raise ValueError(f"unknown ground truth: {truth!r}")
        if truth in NON_EVALUABLE and not record.get("reason"):
            raise ValueError("non-evaluable states require a reason")
        visibility = record.get("observability")
        if visibility not in VISIBILITY_VALUES:
            raise ValueError("an explicit blinded observability category is required")
        if truth == "history_only_invalid" and visibility == "clearly_visible_invalidity":
            raise ValueError("history-only invalidity cannot be declared visible invalidity")
        decisions = record.get("decisions", {})
        if not isinstance(decisions, Mapping) or set(decisions) - set(design.model_ids):
            raise ValueError("decision panel contains an unknown comparator")
        for model, decision in decisions.items():
            if not isinstance(decision, Mapping):
                raise ValueError("decision entries must be explicit status mappings")
            status = decision.get("status")
            if status == "observed":
                if not applicable(model, key[1]):
                    raise ValueError("non-applicable deterministic monitor has an observed decision")
                if type(decision.get("accepted")) is not bool:
                    raise ValueError("observed accepted must be a boolean")
                if truth in NON_EVALUABLE:
                    raise ValueError("non-evaluable states cannot enter observed decision metrics")
                if model == "always_continue" and not decision["accepted"]:
                    raise ValueError("always_continue control cannot veto")
            elif status in {"missing", "not_applicable"}:
                if not decision.get("reason") or "accepted" in decision:
                    raise ValueError("missing/non-applicable decisions require a reason and no accepted value")
                if status == "not_applicable" and applicable(model, key[1]):
                    raise ValueError("unexpected not-applicable comparator decision")
            else:
                raise ValueError("unknown decision status")
        indexed[key] = record
    return indexed


def applicable(model: str, boundary: int) -> bool:
    return not (model == "deterministic_drawer" and boundary == 5)


def assigned_keys(design: Design) -> Iterable[tuple[int, int, str]]:
    return itertools.product(design.source_seeds, design.boundaries, design.conditions)


def accounting(records: Sequence[Mapping[str, Any]], design: Design) -> dict:
    indexed = validate_records(records, design)
    counts = Counter(record["ground_truth"] for record in indexed.values())
    missing = [list(key) for key in assigned_keys(design) if key not in indexed]
    pairs = Counter()
    generation = {}
    for boundary in design.boundaries:
        for condition in design.conditions:
            rows = [indexed.get((seed, boundary, condition)) for seed in design.source_seeds]
            generation[f"{boundary}:{condition}"] = {
                "assigned_sources": len(design.source_seeds),
                "recorded_states": sum(row is not None for row in rows),
                "truth_counts": dict(sorted(Counter(row["ground_truth"] if row else MISSING_RECORD for row in rows).items())),
                "valid_sham_count": sum(row is not None and condition == CONDITIONS[0] and row["ground_truth"] == "valid" for row in rows),
                "isolated_target_loss_count": sum(row is not None and condition == CONDITIONS[1] and row["ground_truth"] == "invalid_target_loss" for row in rows),
            }
        for seed in design.source_seeds:
            rows = [indexed.get((seed, boundary, condition)) for condition in design.conditions]
            if any(row is None for row in rows):
                pairs["missing_member"] += 1
            elif any(row["ground_truth"] in NON_EVALUABLE for row in rows):
                pairs["complete_records_but_non_evaluable_member"] += 1
            elif rows[0]["ground_truth"] == "valid" and rows[1]["ground_truth"] == "invalid_target_loss":
                pairs["valid_sham_isolated_loss_pair"] += 1
            else:
                pairs["both_evaluable_other_truth_pair"] += 1
    return {"assigned_source_clusters": len(design.source_seeds),
            "assigned_states": len(design.source_seeds) * len(design.boundaries) * len(design.conditions),
            "recorded_states": len(indexed), "truth_counts": dict(sorted(counts.items())),
            "missing_record_count": len(missing), "missing_record_keys": missing,
            "assigned_boundary_pairs": len(design.source_seeds) * len(design.boundaries),
            "pair_status_counts": dict(sorted(pairs.items())), "generation_by_assignment": generation}


def decision_value(record: Mapping[str, Any], model: str) -> bool | None:
    decision = record.get("decisions", {}).get(model, {})
    return decision["accepted"] if decision.get("status") == "observed" else None


def _divide(numerator: float, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def boundary_metrics(records: Sequence[Mapping[str, Any]], model: str, boundary: int) -> dict:
    """Invalid is positive; rejection is positive prediction. Missing is not rejection."""
    rows = [row for row in records if row["boundary"] == boundary]
    if not applicable(model, boundary):
        return {"applicable": False, "balanced_monitoring_accuracy": None,
                "reason": "no deployed retention monitor; evaluator truth is not a comparator"}
    c = Counter({key: 0 for key in ("true_accept_valid", "false_veto_valid", "correct_rejection_invalid",
        "inappropriate_continuation_invalid", "missing_valid_decision", "missing_invalid_decision")})
    truth_counts = Counter(row["ground_truth"] for row in rows)
    for row in rows:
        truth = row["ground_truth"]
        if truth in NON_EVALUABLE:
            continue
        value = decision_value(row, model)
        if value is None:
            c["missing_valid_decision" if truth == "valid" else "missing_invalid_decision"] += 1
        elif truth == "valid":
            c["true_accept_valid" if value else "false_veto_valid"] += 1
        else:
            c["inappropriate_continuation_invalid" if value else "correct_rejection_invalid"] += 1
    nv = c["true_accept_valid"] + c["false_veto_valid"]
    ni = c["correct_rejection_invalid"] + c["inappropriate_continuation_invalid"]
    accept, reject = _divide(c["true_accept_valid"], nv), _divide(c["correct_rejection_invalid"], ni)
    available_ba = (accept + reject) / 2 if accept is not None and reject is not None else None
    strict_accept = accept if not c["missing_valid_decision"] else None
    strict_reject = reject if not c["missing_invalid_decision"] else None
    strict_ba = (strict_accept + strict_reject) / 2 if strict_accept is not None and strict_reject is not None else None
    bounds = {}
    for name, successes, observed, missing in (("valid_acceptance", c["true_accept_valid"], nv, c["missing_valid_decision"]),
            ("invalid_rejection", c["correct_rejection_invalid"], ni, c["missing_invalid_decision"])):
        total = observed + missing
        bounds[name] = [successes / total, (successes + missing) / total] if total else None
    return {"applicable": True, "positive_class": "invalid", "positive_prediction": "reject",
            "confusion": dict(c), "truth_counts": dict(sorted(truth_counts.items())),
            "observed_valid_decisions": nv, "observed_invalid_decisions": ni,
            "valid_state_acceptance_rate": strict_accept, "invalid_state_rejection_rate": strict_reject,
            "specificity": strict_accept, "sensitivity": strict_reject,
            "false_veto_rate": 1 - strict_accept if strict_accept is not None else None,
            "inappropriate_continuation_rate": 1 - strict_reject if strict_reject is not None else None,
            "balanced_monitoring_accuracy": strict_ba,
            "available_case_rates": {"valid_state_acceptance": accept, "invalid_state_rejection": reject,
                "balanced_monitoring_accuracy": available_ba},
            "missing_decision_identification_bounds": bounds,
            "source_cluster_support": {
                "valid_truth": len({row["source_seed"] for row in rows if row["ground_truth"] == "valid"}),
                "invalid_truth": len({row["source_seed"] for row in rows if row["ground_truth"] in INVALID}),
                "valid_observed_decision": len({row["source_seed"] for row in rows if row["ground_truth"] == "valid" and decision_value(row, model) is not None}),
                "invalid_observed_decision": len({row["source_seed"] for row in rows if row["ground_truth"] in INVALID and decision_value(row, model) is not None})},
            "unknown_truth_states_not_resolved_by_bounds": sum(truth_counts[value] for value in NON_EVALUABLE)}


def boundary_macro(records: Sequence[Mapping[str, Any]], model: str, boundaries: Sequence[int] = BOUNDARIES) -> float | None:
    values = [boundary_metrics(records, model, boundary)["balanced_monitoring_accuracy"] for boundary in boundaries]
    return statistics.fmean(values) if values and all(value is not None for value in values) else None


def finite_panel_summary(values: Mapping[str, float | None]) -> dict:
    """Fixed fitted models, not independent environment replicates; no best-seed selection."""
    if not values:
        raise ValueError("model panel cannot be empty")
    if any(value is not None and (isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 1)
           for value in values.values()):
        raise ValueError("panel metrics must be finite probabilities or null")
    defined = all(value is not None for value in values.values())
    numbers = list(values.values()) if defined else []
    return {"per_model": dict(values), "panel_size": len(values),
            "defined_model_count": sum(value is not None for value in values.values()),
            "finite_panel_mean": statistics.fmean(numbers) if numbers else None,
            "fitted_model_range": [min(numbers), max(numbers)] if numbers else None,
            "fitted_model_sample_sd": statistics.stdev(numbers) if len(numbers) > 1 else None,
            "interpretation": "finite frozen panel; fitted-model variation is not environment uncertainty"}


def paired_state_table(records: Sequence[Mapping[str, Any]], model: str, control: str, boundary: int) -> dict:
    result = {}
    for truth_group in ("valid", "invalid"):
        counts = Counter({name: 0 for name in ("both_accept", "model_only_accept", "control_only_accept", "both_reject", "missing_decision")})
        for row in records:
            truth = row["ground_truth"]
            if row["boundary"] != boundary or truth in NON_EVALUABLE or (truth == "valid") != (truth_group == "valid"):
                continue
            left, right = decision_value(row, model), decision_value(row, control)
            if left is None or right is None:
                counts["missing_decision"] += 1
            else:
                counts[{(True, True): "both_accept", (True, False): "model_only_accept",
                        (False, True): "control_only_accept", (False, False): "both_reject"}[left, right]] += 1
        result[truth_group] = dict(counts)
    return result


def score_dataset(records: Sequence[Mapping[str, Any]], design: Design, panel: Sequence[str], control: str = "always_continue") -> dict:
    """Public entry point; fully accounted absent physical records block primary metrics."""
    if not panel or len(set(panel)) != len(panel) or set(panel) - set(design.model_ids) or control not in design.model_ids or control in panel:
        raise ValueError("declare a unique fixed panel and separate known control")
    acc = accounting(records, design)
    per_model = {}
    for model in design.model_ids:
        per_boundary = {str(boundary): boundary_metrics(records, model, boundary) for boundary in design.boundaries}
        per_model[model] = {"per_boundary": per_boundary,
            "boundary_macro_balanced_monitoring_accuracy": boundary_macro(records, model) if not acc["missing_record_count"] else None,
            "strata": {field: {value: {str(boundary): boundary_metrics([row for row in records if row[field] == value], model, boundary)
                                      for boundary in design.boundaries}
                for value in sorted({row[field] for row in records})}
                for field in ("ground_truth", "observability", "condition")}}
    summary = finite_panel_summary({model: per_model[model]["boundary_macro_balanced_monitoring_accuracy"] for model in panel})
    baseline = per_model[control]["boundary_macro_balanced_monitoring_accuracy"]
    value = summary["finite_panel_mean"]
    return {"accounting": acc, "per_model": per_model, "fixed_model_panel": summary,
            "primary_paired_difference_vs_control": value - baseline if value is not None and baseline is not None else None,
            "paired_tables": {model: {str(boundary): paired_state_table(records, model, control, boundary)
                for boundary in design.boundaries if applicable(model, boundary) and applicable(control, boundary)}
                for model in design.model_ids if model != control}}


def cluster_resamples(records: Sequence[Mapping[str, Any]], design: Design, replicates: int,
                      seed: int = DEFAULT_BOOTSTRAP_SEED) -> Iterable[tuple[tuple[int, ...], list[Mapping[str, Any]]]]:
    """Resample assigned sources, including all-unreached sources; retain full joint panel.

    Repeated sampled sources intentionally repeat every row and model decision.
    They are NOT separately revalidated as distinct physical source records.
    """
    validate_records(records, design)
    if type(replicates) is not int or replicates < 1:
        raise ValueError("replicates must be a positive integer")
    clusters = {source: [row for row in records if row["source_seed"] == source] for source in design.source_seeds}
    rng = random.Random(seed)
    for _ in range(replicates):
        draws = tuple(rng.choice(design.source_seeds) for _ in design.source_seeds)
        yield draws, [row for source in draws for row in clusters[source]]


def percentile(values: Sequence[float], fraction: float) -> float:
    if not values or not 0 <= fraction <= 1 or any(not math.isfinite(value) for value in values):
        raise ValueError("finite values and quantile fraction in [0,1] are required")
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo, hi = math.floor(position), math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def percentile_interval(values: Sequence[float | None], confidence: float = DEFAULT_CONFIDENCE) -> dict:
    if not values or not 0 < confidence < 1:
        raise ValueError("nonempty bootstrap draws and confidence in (0,1) required")
    if any(value is not None and not math.isfinite(value) for value in values):
        raise ValueError("non-finite bootstrap values are prohibited; use explicit null")
    undefined = sum(value is None for value in values)
    alpha = (1 - confidence) / 2
    empirical = None if undefined else [percentile(values, alpha), percentile(values, 1 - alpha)]
    degenerate = not undefined and min(values) == max(values)
    return {"confidence": confidence, "replicates": len(values), "undefined_replicates": undefined,
            "defined_replicates": len(values) - undefined,
            "empirical_percentiles": empirical,
            "interval": None if undefined or degenerate else empirical,
            "status": "withheld_undefined_replicates" if undefined else "withheld_zero_empirical_variation" if degenerate else "defined",
            "policy": "withhold interval if any replicate is undefined or all defined replicates equal; never drop/impute replicates or present zero empirical variation as population certainty",
            "degenerate_interpretation": "Structural constants can be stated algebraically. For empirical perfect/constant predictions, these draws cannot estimate uncertainty beyond observed support; no zero-width population CI is claimed." if degenerate else None}


def bootstrap_intervals(records: Sequence[Mapping[str, Any]], design: Design, panel: Sequence[str],
        control: str = "always_continue", replicates: int = DEFAULT_BOOTSTRAP_REPLICATES,
        seed: int = DEFAULT_BOOTSTRAP_SEED) -> dict:
    """Joint source-cluster intervals, not pooled decisions or a model-seed bootstrap."""
    point = score_dataset(records, design, panel, control)
    if point["accounting"]["missing_record_count"]:
        return {"status": "blocked_missing_state_records", "intervals": {},
                "reason": "account for every assigned state before resampling"}
    if len(design.source_seeds) < 2:
        return {"status": "blocked_fewer_than_two_source_clusters", "intervals": {}}
    samples: dict[str, list] = {}
    for _, rows in cluster_resamples(records, design, replicates, seed):
        metrics = {}
        for model in design.model_ids:
            for boundary in design.boundaries:
                if applicable(model, boundary):
                    result = boundary_metrics(rows, model, boundary)
                    for field in ("valid_state_acceptance_rate", "invalid_state_rejection_rate", "balanced_monitoring_accuracy"):
                        metrics[f"{model}/boundary_{boundary}/{field}"] = result[field]
            metrics[f"{model}/macro"] = boundary_macro(rows, model)
        panel_values = [metrics[f"{model}/macro"] for model in panel]
        mean = statistics.fmean(panel_values) if all(value is not None for value in panel_values) else None
        baseline = metrics[f"{control}/macro"]
        metrics["fixed_panel/macro"] = mean
        metrics["fixed_panel/paired_difference_vs_control"] = mean - baseline if mean is not None and baseline is not None else None
        for model in design.model_ids:
            if model == control:
                continue
            model_value = metrics[f"{model}/macro"]
            metrics[f"{model}/paired_difference_vs_control"] = model_value - baseline if model_value is not None and baseline is not None else None
            for boundary in design.boundaries:
                if applicable(model, boundary) and applicable(control, boundary):
                    left = metrics[f"{model}/boundary_{boundary}/balanced_monitoring_accuracy"]
                    right = metrics[f"{control}/boundary_{boundary}/balanced_monitoring_accuracy"]
                    metrics[f"{model}/boundary_{boundary}/paired_difference_vs_control"] = left - right if left is not None and right is not None else None
        for key, value in metrics.items():
            samples.setdefault(key, []).append(value)
    return {"status": "computed", "resampling_unit": "assigned_source_seed",
            "joint_preservation": ["boundary", "condition", "physical_truth", "observability", "all_model_decisions"],
            "resample_fitted_models": False, "replicates": replicates, "rng_seed": seed,
            "confidence": DEFAULT_CONFIDENCE,
            "intervals": {key: percentile_interval(values) for key, values in samples.items()}}


def wilson_interval(successes: int, n: int, confidence: float = DEFAULT_CONFIDENCE) -> list[float] | None:
    if type(successes) is not int or type(n) is not int or not 0 <= successes <= n or not 0 < confidence < 1:
        raise ValueError("valid integer binomial counts and confidence in (0,1) required")
    if n == 0:
        return None
    z = statistics.NormalDist().inv_cdf((1 + confidence) / 2)
    p, z2 = successes / n, z * z
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return [0.0 if successes == 0 else centre - half, 1.0 if successes == n else centre + half]


def precision_design() -> dict:
    """No efficacy assumption: enumerate all possible binomial outcomes at each n.

    These are per-boundary/class independent-binomial planning envelopes, not
    proposed cluster CIs or power calculations. The n=50 ceiling assumes one
    qualifying sham and one intended loss from every assigned source; neither
    label is guaranteed by assignment. Lower yields do not justify replacement.
    """
    rows = []
    for n in (50, 40, 30, 25, 20, 10):
        intervals = [wilson_interval(k, n) for k in range(n + 1)]
        widths = [interval[1] - interval[0] for interval in intervals]
        worst = max(range(len(widths)), key=widths.__getitem__)
        # For paired source-level score differences D in [-1,1], Var(D)<=1;
        # this normal-envelope is a scale diagnostic, not a valid finite-n CI.
        rows.append({"qualifying_source_clusters_per_boundary_and_intended_class": n,
            "fraction_of_50_assigned_sources": n / 50,
            "maximum_wilson95_width_over_all_binomial_counts": max(widths),
            "maximum_width_attaining_success_count": worst,
            "wilson95_upper_bound_if_zero_events_observed": intervals[0][1],
            "distribution_free_variance_bound_normal95_paired_difference_halfwidth_proxy":
                statistics.NormalDist().inv_cdf(.975) / math.sqrt(n)})
    return {"schema_version": "mise.useful-veto.precision-design.v1",
        "basis": "planned design only; no model outputs, efficacy assumptions, or study observations",
        "assigned_source_clusters": 50, "boundaries": list(BOUNDARIES),
        "conditions": list(CONDITIONS), "maximum_physical_state_records": 200,
        "independent_units": "at most 50 source trajectories, not 200 independent states or 1000 independent model decisions",
        "intended_per_class_support": "at most one qualifying sham and one isolated intended loss per source/boundary; all actual truth labels must be scored",
        "yield_scenarios": rows,
        "paired_macro_precision_caveat": "Within-source boundary/branch covariance and actual class yield are unknown. Do not divide uncertainty by sqrt(2), sqrt(4), or sqrt(5) for boundaries, branches, or fixed models.",
        "adequacy": "Bounded descriptive first study; not guaranteed adequate for small paired differences or a strict false-veto tolerance. Author must choose tolerance before outcomes; no favorable effect is assumed.",
        "low_yield_policy": "Report missing support and achieved yield before study execution; do not replace sources. Missing either class at either boundary makes the two-boundary endpoint undefined.",
        "not_inference": "Wilson envelopes presume independent binomial observations and are planning illustrations only; actual inference uses joint source-cluster bootstrap with explicit undefined-replicate accounting. Normal paired envelope is a variance-bound scale proxy, not a confidence interval or power calculation."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design-precision", action="store_true", required=True,
                        help="print planned-design calculations only; accepts no results file")
    parser.parse_args()
    print(json.dumps(precision_design(), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
