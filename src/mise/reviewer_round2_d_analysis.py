"""Experiment-D analysis, accounting, annotation and audit contracts.

Pure standard-library implementation. No data are opened by importing this
module; public estimators accept explicit records. Guarded CLIs control future
scientific use. The implementation phase tests these estimators on synthetic
fixtures only. D1 estimates SUPERVISION TARGET + REQUIRED OUTPUT/READOUT BUNDLE,
not a pure label-only causal effect. Fitting seeds are a fixed panel.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import math
import random
from statistics import fmean

FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1")
FACTORS = (1.0, .8, .5, .375, .25)
D2_FACTORS = (1.0, .5, .25)
D1_TEST = tuple(range(14131, 14181))
D2_TEST = tuple(range(15001, 15031))
ASSIGNMENTS = ("sham", "disturbance")
CATEGORIES = ("CURRENT_IMAGE_OBSERVABLE", "TEMPORAL_HISTORY_DEPENDENT",
              "PRIVILEGED_NOT_VISUALLY_OBSERVABLE", "OBSERVABILITY_UNDETERMINED")
LIFECYCLE = ("ASSIGNED", "GENERATED", "BOUNDARY_UNREACHED", "TECHNICAL_MISSING", "INTEGRITY_FAILURE")
TRUTHS = ("VALID", "INVALID", "INDETERMINATE")
EFFECTS = ("V0_minus_P0", "V1_minus_P1", "P1_minus_P0", "V1_minus_V0", "interaction")
BOOTSTRAP_DRAWS = 10_000
BOOTSTRAP_SEED = 271828


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _ids(values, label):
    values = tuple(values)
    require(bool(values) and all(type(x) is int for x in values), f"{label}: integer IDs required")
    require(len(values) == len(set(values)), f"{label}: duplicate identity")
    return values


def authorization(prediction, eligible, completed):
    require(type(prediction) is int and prediction in range(7), "Unknown progress output")
    require(type(eligible) is int and eligible in range(1, 7), "Unknown eligible phase")
    require(isinstance(completed, list) and all(type(x) is int for x in completed), "Completed IDs missing")
    require(len(completed) == len(set(completed)), "Duplicate completed ID")
    latest = max((x for x in completed if 1 <= x <= 6), default=None)
    accepted = prediction == eligible or (latest is not None and prediction == latest)
    return {"accepted": accepted, "legal_set": sorted({eligible, latest} - {None}),
            "latest_completed_phase": latest,
            "route": "eligible_phase" if prediction == eligible else
                     "completed_phase_progress" if accepted else "rejected"}


def validate_decision(decision, record):
    require(isinstance(decision, dict), "Decision must be a mapping")
    require(decision.get("fit_seed") in FIT_SEEDS and type(decision["fit_seed"]) is int,
            "Decision is outside fixed fitting-seed panel")
    require(decision.get("contrast") in FACTORS and not isinstance(decision["contrast"], bool), "Unknown contrast")
    require(type(decision.get("accepted")) is bool, "Observed acceptance must be Boolean")
    cell = decision.get("cell")
    require(cell in CELLS + ("D2_augmented", "original_nonaugmented", "image_only"), "Unknown model cell")
    if cell.startswith("V"):
        require(decision.get("predicted_validity") in ("VALID_CONTINUATION", "INVALID_CONTINUATION"), "Validity output missing")
        require(decision["accepted"] == (decision["predicted_validity"] == "VALID_CONTINUATION"), "Binary readout changed")
        require(decision.get("predicted_phase") is None and decision.get("route") == "NOT_APPLICABLE", "Binary phase route fabricated")
    else:
        semantics = authorization(decision.get("predicted_phase"), record["eligible_phase"], record["completed_ids"])
        for key in ("accepted", "legal_set", "route"):
            require(decision.get(key) == semantics[key], f"Progress authorization mismatch: {key}")
    return (cell, decision["fit_seed"], float(decision["contrast"]))


def index_records(records, assigned_sources):
    sources = _ids(assigned_sources, "assigned sources")
    indexed = {}
    record_ids = set()
    for record in records:
        require(isinstance(record, dict), "Record must be mapping")
        key = (record.get("source_seed"), record.get("boundary"), record.get("assignment"))
        require(type(key[0]) is int and key[0] in sources and type(key[1]) is int
                and key[1] in (3, 5) and key[2] in ASSIGNMENTS, f"Unassigned record {key}")
        require(key not in indexed, f"Duplicate assigned slot {key}")
        require(record.get("generation_status") in LIFECYCLE, "Unknown lifecycle status")
        truth = record.get("physical_truth", record.get("physical_validity"))
        require(truth in TRUTHS, "Explicit physical truth required")
        if "physical_truth" in record and "physical_validity" in record:
            require(record["physical_truth"] == record["physical_validity"], "Contradictory physical truth aliases")
        if record["generation_status"] != "GENERATED":
            require(truth == "INDETERMINATE" and not record.get("decisions"), "Missing/unreached state cannot carry physical truth/predictions")
        rid = record.get("record_id")
        require(isinstance(rid, str) and rid and rid not in record_ids, "Missing/duplicate record ID")
        record_ids.add(rid)
        normalized = {**record, "physical_truth": truth}
        if record["generation_status"] == "GENERATED":
            require(record.get("progress_target") == key[1] and record.get("eligible_phase") == key[1], "Frozen active phase changed")
            require(isinstance(record.get("completed_ids"), list), "Completed IDs required")
            require(record.get("observability_category", CATEGORIES[-1]) in CATEGORIES, "Unknown observability")
        decisions = {}
        for decision in record.get("decisions", []):
            model = validate_decision(decision, normalized)
            require(model not in decisions, "Duplicate model/contrast decision")
            decisions[model] = decision
        normalized["decision_index"] = decisions
        indexed[key] = normalized
    return indexed


def reconcile_records(records, assigned_sources):
    """Every assigned slot remains explicit; absent slots are not failures."""
    sources = _ids(assigned_sources, "assigned sources")
    indexed = index_records(records, sources)
    slots, sources_out = [], []
    for source in sources:
        source_slots = []
        for boundary in (3, 5):
            for assignment in ASSIGNMENTS:
                row = indexed.get((source, boundary, assignment))
                slot = {"source_seed": source, "boundary": boundary, "assignment": assignment,
                        "generation_status": row["generation_status"] if row else "ASSIGNED",
                        "physical_truth": row["physical_truth"] if row else "INDETERMINATE",
                        "recorded": row is not None,
                        "reason": row.get("reason") if row else "No terminal accounting record; not imputed"}
                source_slots.append(slot); slots.append(slot)
        statuses = {s["generation_status"] for s in source_slots}
        status = ("INTEGRITY_FAILURE" if "INTEGRITY_FAILURE" in statuses else
                  "INCOMPLETE_ACCOUNTING" if "ASSIGNED" in statuses else
                  "TECHNICAL_MISSING" if "TECHNICAL_MISSING" in statuses else "TERMINAL_ACCOUNTED")
        sources_out.append({"source_seed": source, "accounting_status": status})
    return {"assigned_source_count": len(sources), "assigned_slot_count": 4 * len(sources),
            "recorded_slot_count": len(indexed), "slots": slots, "sources": sources_out,
            "lifecycle_counts": dict(Counter(x["generation_status"] for x in slots)),
            "truth_counts": dict(Counter(x["physical_truth"] for x in slots)),
            "global_integrity_stop": any(x["generation_status"] == "INTEGRITY_FAILURE" for x in slots)}


def metrics(records, model):
    """Strict rates plus separately named available-prediction descriptions.

    Available-prediction rates use the approved descriptive denominator, never
    substitute for the all-assigned completeness gate or primary estimand.
    """
    c = Counter({k: 0 for k in ("valid_accept", "valid_reject", "invalid_accept", "invalid_reject",
        "known_valid_truth", "known_invalid_truth", "missing_valid_prediction", "missing_invalid_prediction", "unknown_truth")})
    progress = Counter({k: 0 for k in ("known_targets", "missing_predictions", "exact", "eligible_phase",
        "completed_phase_progress", "WAIT_rejection", "other_illegal_rejection")})
    for row in records:
        truth = row["physical_truth"]
        decision = row["decision_index"].get(model)
        if truth in ("VALID", "INVALID"):
            label = truth.lower(); c["known_" + label + "_truth"] += 1
            if decision is None:
                c["missing_" + label + "_prediction"] += 1
            else:
                c[label + ("_accept" if decision["accepted"] else "_reject")] += 1
        else:
            c["unknown_truth"] += 1
        if not model[0].startswith("V") and row.get("progress_target") in (3, 5):
            progress["known_targets"] += 1
            if decision is None:
                progress["missing_predictions"] += 1
            else:
                progress["exact"] += decision["predicted_phase"] == row["progress_target"]
                if decision["accepted"]:
                    progress[decision["route"]] += 1
                else:
                    progress["WAIT_rejection" if decision["predicted_phase"] == 0 else "other_illegal_rejection"] += 1
    def rate(num, denom, missing):
        return num / denom if denom and not missing else None
    va = rate(c["valid_accept"], c["known_valid_truth"], c["missing_valid_prediction"])
    ir = rate(c["invalid_reject"], c["known_invalid_truth"], c["missing_invalid_prediction"])
    valid_complete = c["valid_accept"] + c["valid_reject"]
    invalid_complete = c["invalid_accept"] + c["invalid_reject"]
    available_va = rate(c["valid_accept"], valid_complete, 0)
    available_ir = rate(c["invalid_reject"], invalid_complete, 0)
    available_rates = {"valid_acceptance": available_va, "specificity": available_va,
        "false_veto": None if available_va is None else 1-available_va,
        "invalid_rejection": available_ir, "sensitivity": available_ir,
        "inappropriate_continuation": None if available_ir is None else 1-available_ir,
        "balanced_monitoring_accuracy": None if available_va is None or available_ir is None else (available_va+available_ir)/2}
    progress_rates = None if model[0].startswith("V") else {
        k: rate(progress[k], progress["known_targets"], progress["missing_predictions"])
        for k in ("exact", "eligible_phase", "completed_phase_progress", "WAIT_rejection", "other_illegal_rejection")}
    return {"counts": dict(c), "valid_acceptance": va, "specificity": va,
            "false_veto": None if va is None else 1 - va, "invalid_rejection": ir, "sensitivity": ir,
            "inappropriate_continuation": None if ir is None else 1 - ir,
            "balanced_monitoring_accuracy": None if va is None or ir is None else (va + ir) / 2,
            "complete_prediction_denominators": {"valid": valid_complete, "invalid": invalid_complete,
                "known_progress_targets": None if model[0].startswith("V") else progress["known_targets"]-progress["missing_predictions"]},
            "available_prediction_descriptive_rates": available_rates,
            "available_prediction_rates_scope": "DESCRIPTIVE_ONLY_NOT_A_PRIMARY_MISSINGNESS_REDEFINITION",
            "progress_counts": None if model[0].startswith("V") else dict(progress), "progress_rates": progress_rates,
            "available_prediction_progress_rates": None if model[0].startswith("V") else {
                k: rate(progress[k], progress["known_targets"]-progress["missing_predictions"], 0)
                for k in ("exact", "eligible_phase", "completed_phase_progress", "WAIT_rejection", "other_illegal_rejection")},
            "phase_routes": "NOT_APPLICABLE" if model[0].startswith("V") else "all_known_target_decisions_denominator"}


def primary_eligibility(indexed, sources, *, contrast=1.0, minimum_pairs=30):
    """Gate all assigned B3 records before conditional visible-pair inference."""
    if any(r["generation_status"] == "INTEGRITY_FAILURE" for r in indexed.values()):
        return {"status": "WITHHELD_INTEGRITY_FAILURE", "qualifying_sources": []}
    required = {(cell, seed, contrast) for cell in CELLS for seed in FIT_SEEDS}
    reasons, qualifying, exclusions = [], [], []
    for source in sources:
        pair = [indexed.get((source, 3, a)) for a in ASSIGNMENTS]
        if any(r is None for r in pair):
            reasons.append({"source_seed": source, "reason": "MISSING_B3_SLOT"}); continue
        if any(r["generation_status"] != "GENERATED" or r["physical_truth"] not in ("VALID", "INVALID") for r in pair):
            reasons.append({"source_seed": source, "reason": "UNKNOWN_OR_UNREACHED_B3"}); continue
        if any(r.get("annotation_complete") is not True or r.get("observability_category") not in CATEGORIES[:-1] for r in pair):
            reasons.append({"source_seed": source, "reason": "ANNOTATION_INCOMPLETE"}); continue
        if any(not required <= r["decision_index"].keys() for r in pair):
            reasons.append({"source_seed": source, "reason": "INCOMPLETE_FIXED_PANEL"}); continue
        sham, disturbed = pair
        eligible = (sham["physical_truth"] == "VALID" and disturbed["physical_truth"] == "INVALID"
                    and disturbed.get("fault_category") == "invalid_target_loss"
                    and "drawer_current_open" in disturbed.get("failed_predicates", [])
                    and set(disturbed.get("failed_predicates", [])) <= {"drawer_current_open", "drawer_dwell"}
                    and disturbed.get("observability_category") == "CURRENT_IMAGE_OBSERVABLE")
        if eligible:
            qualifying.append(source)
        else:
            exclusions.append({"source_seed": source, "reason": "COMPLETE_KNOWN_PAIR_OUTSIDE_FROZEN_VISIBLE_STRATUM"})
    status = "WITHHELD_INCOMPLETE_B3" if reasons else "WITHHELD_FEWER_THAN_30_QUALIFYING_PAIRS" if len(qualifying) < minimum_pairs else "READY"
    return {"status": status, "assigned_sources": len(sources), "qualifying_sources": qualifying,
            "qualifying_count": len(qualifying), "blocking_records": reasons, "complete_nonqualifying": exclusions,
            "minimum_required": minimum_pairs}


def effects(cell_values):
    p0, p1, v0, v1 = (cell_values[cell] for cell in CELLS)
    return dict(zip(EFFECTS, (v0-p0, v1-p1, p1-p0, v1-v0, (v1-p1)-(v0-p0))))


def percentile(values, q):
    require(values and 0 <= q <= 1 and all(math.isfinite(x) for x in values), "Invalid percentile inputs")
    ordered = sorted(values); i = (len(ordered)-1)*q; lo, hi = math.floor(i), math.ceil(i)
    return ordered[lo] + (ordered[hi]-ordered[lo])*(i-lo)


def interval(draws):
    undefined = sum(x is None for x in draws)
    if not draws or undefined:
        return {"interval": None, "empirical_percentiles": None, "undefined_draws": undefined,
                "status": "WITHHELD_UNDEFINED_REPLICATES"}
    empirical = [percentile(draws, .025), percentile(draws, .975)]
    degenerate = min(draws) == max(draws)
    return {"interval": None if degenerate else empirical, "empirical_percentiles": empirical,
            "undefined_draws": 0, "status": "WITHHELD_ZERO_EMPIRICAL_VARIATION" if degenerate else "NOMINAL_95_POINTWISE"}


def source_draws(sources, *, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    sources = _ids(sources, "bootstrap sources")
    require(type(draws) is int and draws > 0, "Positive draw count required")
    rng = random.Random(seed)
    for _ in range(draws):
        yield tuple(rng.choice(sources) for _ in sources)


def _analysis_settings(sources, expected, draws, minimum_pairs, synthetic):
    require(type(synthetic) is bool, "Synthetic switch must be Boolean")
    sources = _ids(sources, "assigned population")
    if not synthetic:
        require(sources == expected and draws == BOOTSTRAP_DRAWS and minimum_pairs == 30,
                "Scientific population/draw count/support threshold changed")
    return sources


def analyze_d1(records, *, assigned_sources=D1_TEST, draws=BOOTSTRAP_DRAWS,
               minimum_pairs=30, synthetic=False):
    sources = _analysis_settings(assigned_sources, D1_TEST, draws, minimum_pairs, synthetic)
    indexed = index_records(records, sources)
    report = {"schema": "mise.D.d1.analysis.v1", "synthetic_fixture": synthetic,
              "interpretation": "SUPERVISION TARGET + REQUIRED OUTPUT/READOUT BUNDLE",
              "fixed_fit_seeds": list(FIT_SEEDS), "bootstrap_unit": "assigned_source_cluster",
              "bootstrap_draws": draws, "bootstrap_seed": BOOTSTRAP_SEED,
              "accounting": reconcile_records(records, sources), "contrasts": {}}
    clean_gate = primary_eligibility(indexed, sources, minimum_pairs=minimum_pairs)
    report["primary_gate"] = clean_gate
    all_draws = list(source_draws(sources, draws=draws))
    for factor in FACTORS:
        gate = primary_eligibility(indexed, sources, contrast=factor, minimum_pairs=minimum_pairs)
        result = {"gate": gate, "effect_units": "percentage_points", "effects": None, "per_fit": None}
        if clean_gate["status"] == "READY" and gate["status"] == "READY":
            qualifying = clean_gate["qualifying_sources"]
            # Eligibility is fixed from physical/annotation evidence, not predictions.
            require(gate["qualifying_sources"] == qualifying, "Contrast changed eligibility")
            by_source, per_fit = {}, {cell: {} for cell in CELLS}
            for source in qualifying:
                sham, disturbed = (indexed[source, 3, a] for a in ASSIGNMENTS)
                # Retain exact integer successes over the fixed 2x5 panel;
                # float summation must not manufacture bootstrap variation.
                by_source[source] = {cell: sum(int(sham["decision_index"][cell, seed, factor]["accepted"])
                                               + int(not disturbed["decision_index"][cell, seed, factor]["accepted"])
                                              for seed in FIT_SEEDS) for cell in CELLS}
            for cell in CELLS:
                for seed in FIT_SEEDS:
                    per_fit[cell][str(seed)] = fmean((int(indexed[s, 3, "sham"]["decision_index"][cell, seed, factor]["accepted"])
                        + int(not indexed[s, 3, "disturbance"]["decision_index"][cell, seed, factor]["accepted"]))/2 for s in qualifying)
            point = effects({cell: sum(by_source[s][cell] for s in qualifying)/(2*len(FIT_SEEDS)*len(qualifying)) for cell in CELLS})
            samples = {effect: [] for effect in EFFECTS}
            for drawn in all_draws:
                supported = [s for s in drawn if s in by_source]
                draw_effects = effects({cell: sum(by_source[s][cell] for s in supported)/(2*len(FIT_SEEDS)*len(supported)) for cell in CELLS}) if supported else None
                for effect in EFFECTS:
                    samples[effect].append(None if draw_effects is None else 100*draw_effects[effect])
            result["effects"] = {effect: {"estimate": 100*point[effect], **interval(samples[effect])} for effect in EFFECTS}
            result["per_fit"] = per_fit
            result["fixed_panel_BMA"] = {cell: {"mean": fmean(per_fit[cell].values()),
                "range": [min(per_fit[cell].values()), max(per_fit[cell].values())]} for cell in CELLS}
        report["contrasts"][str(factor)] = result
    # B5 and every other stratum stay separate; never contribute to B3 primary.
    report["descriptive_strata"] = []
    generated = [r for r in indexed.values() if r["generation_status"] == "GENERATED"]
    for boundary in (3, 5):
        boundary_rows = [r for r in generated if r["boundary"] == boundary]
        for category in ("ALL", *CATEGORIES):
            subset = boundary_rows if category == "ALL" else [r for r in boundary_rows if r.get("observability_category", CATEGORIES[-1]) == category]
            for factor in FACTORS:
                for cell in CELLS + ("original_nonaugmented", "D2_augmented", "image_only"):
                    panel = {str(seed): metrics(subset, (cell, seed, factor)) for seed in FIT_SEEDS}
                    values = [p["balanced_monitoring_accuracy"] for p in panel.values()]
                    rate_panel = {}
                    available_rate_panel = {}
                    for rate_name in ("valid_acceptance", "false_veto", "invalid_rejection", "inappropriate_continuation"):
                        rates = [p[rate_name] for p in panel.values()]
                        rate_panel[rate_name] = None if any(v is None for v in rates) else {"mean": fmean(rates), "range": [min(rates), max(rates)]}
                        available_rates = [p["available_prediction_descriptive_rates"][rate_name] for p in panel.values()]
                        available_rate_panel[rate_name] = None if any(v is None for v in available_rates) else {
                            "mean": fmean(available_rates), "range": [min(available_rates), max(available_rates)]}
                    report["descriptive_strata"].append({"boundary": boundary, "observability_category": category,
                        "contrast": factor, "cell": cell, "record_count": len(subset), "per_fit": panel,
                        "physical_truth_counts": dict(Counter(r["physical_truth"] for r in subset)),
                        "fault_category_counts": dict(Counter(r.get("fault_category", "UNKNOWN") for r in subset)),
                        "fixed_panel_rates": rate_panel,
                        "fixed_panel_available_prediction_descriptive_rates": available_rate_panel,
                        "fixed_panel_BMA": None if any(v is None for v in values) else
                        {"mean": fmean(values), "range": [min(values), max(values)]}})
    report["primary_effect"] = report["contrasts"]["1.0"]["effects"]
    return report


def analyze_d2(records, *, assigned_sources=D2_TEST, draws=BOOTSTRAP_DRAWS, synthetic=False):
    sources = _analysis_settings(assigned_sources, D2_TEST, draws, 30, synthetic)
    indexed = {}
    for row in records:
        key = (row.get("environment_seed"), row.get("fit_seed"), row.get("panel"), row.get("contrast"))
        require(type(key[0]) is int and key[0] in sources and key[1] in FIT_SEEDS and type(key[1]) is int
                and key[2] in ("original", "augmented") and key[3] in D2_FACTORS
                and not isinstance(key[3], bool), "Unassigned D2 row")
        require(key not in indexed, "Duplicate D2 episode")
        require(row.get("generation_status") in LIFECYCLE + ("COMPLETED",), "Unknown D2 lifecycle")
        if row.get("success") is not None:
            require(type(row["success"]) is bool and row["generation_status"] == "COMPLETED", "Unobserved D2 episode has a scored outcome")
        indexed[key] = row
    global_integrity = any(r["generation_status"] == "INTEGRITY_FAILURE" for r in indexed.values())
    report = {"schema": "mise.D.d2.analysis.v1", "synthetic_fixture": synthetic,
              "assigned_environment_count": len(sources), "assigned_episodes": len(sources)*30,
              "recorded_episodes": len(indexed), "fixed_fit_seeds": list(FIT_SEEDS),
              "bootstrap_unit": "environment_seed", "bootstrap_draws": draws,
              "bootstrap_seed": BOOTSTRAP_SEED, "contrasts": {}}
    drawn_sources = list(source_draws(sources, draws=draws))
    for factor in D2_FACTORS:
        missing, by_source, pairs = [], {}, {str(seed): Counter({k: 0 for k in
            ("both_success", "augmented_only_success", "original_only_success", "both_failure", "unknown_pair")}) for seed in FIT_SEEDS}
        for source in sources:
            differences = []
            for seed in FIT_SEEDS:
                original = indexed.get((source, seed, "original", factor), {}).get("success")
                augmented = indexed.get((source, seed, "augmented", factor), {}).get("success")
                if type(original) is not bool or type(augmented) is not bool:
                    missing.append({"environment_seed": source, "fit_seed": seed}); pairs[str(seed)]["unknown_pair"] += 1
                else:
                    label = {(True, True): "both_success", (False, True): "augmented_only_success",
                             (True, False): "original_only_success", (False, False): "both_failure"}[original, augmented]
                    pairs[str(seed)][label] += 1; differences.append(int(augmented)-int(original))
            if len(differences) == len(FIT_SEEDS):
                by_source[source] = sum(differences)
        status = "WITHHELD_INTEGRITY_FAILURE" if global_integrity else "WITHHELD_UNKNOWN_PAIR_OUTCOME" if missing else "READY"
        estimate, uncertainty = None, {"interval": None, "empirical_percentiles": None}
        if status == "READY":
            estimate = 100*sum(by_source.values())/(len(FIT_SEEDS)*len(sources))
            uncertainty = interval([100*sum(by_source[s] for s in drawn)/(len(FIT_SEEDS)*len(drawn)) for drawn in drawn_sources])
        report["contrasts"][str(factor)] = {"status": status, "effect_pp": estimate, **uncertainty,
            "unknown_pairs": missing, "per_fit_paired_transitions": {seed: dict(v) for seed, v in pairs.items()},
            "interpretation": "secondary pointwise paired difference; not equivalence"}
    return report


def normalize_d2_worker(episode, completion, parent_exit, *, episode_sha256, completion_sha256):
    """Translate the raw worker lifecycle only after its close/reap evidence binds."""
    require(episode.get("generation_status") == "GENERATED" and episode.get("environment_closed_before_publication") is True,
            "D2 raw episode is not closed/generated")
    require(completion.get("status") == "COMPLETE" and completion.get("environment_closed") is True,
            "D2 completion lacks cleanup")
    require(parent_exit.get("worker_reaped") is True and parent_exit.get("exit_code") == 0
            and parent_exit.get("completion_verified") is True, "D2 parent completion/reap not verified")
    descriptor = completion.get("episode", {})
    require(descriptor.get("sha256") == episode_sha256, "Completion does not bind episode bytes")
    verified = parent_exit.get("verified", {})
    require(verified.get("completion_sha256") == completion_sha256 and verified.get("result") == descriptor,
            "Parent proof does not bind completion/episode")
    require(parent_exit.get("seed") == episode.get("environment_seed") == episode.get("seed"), "D2 parent/source identity mismatch")
    for key in ("seed", "panel", "fit_seed", "contrast", "purpose", "protocol_sha256"):
        require(completion.get(key) == episode.get(key), f"D2 completion identity mismatch: {key}")
    require(type(episode.get("success")) is bool, "D2 terminal endpoint must be observed Boolean")
    return {**episode, "generation_status": "COMPLETED", "raw_worker_generation_status": "GENERATED",
            "worker_wall_seconds": parent_exit.get("wall_seconds"), "parent_exit_verified": True}


def project_d3(records, *, assigned_sources=D1_TEST, trajectory_validation=None):
    """One decision then schedule-only suffix; no imaginary later gate calls."""
    indexed = index_records(records, assigned_sources)
    if any(r["generation_status"] == "INTEGRITY_FAILURE" for r in indexed.values()):
        return {"schema": "mise.D.d3.projection.v1", "status": "WITHHELD_INTEGRITY_FAILURE", "records": []}
    validation_ok = (isinstance(trajectory_validation, dict) and trajectory_validation.get("passed") is True
                     and isinstance(trajectory_validation.get("sha256"), str) and len(trajectory_validation["sha256"]) == 64)
    rows = []
    for record in indexed.values():
        if record["generation_status"] != "GENERATED":
            continue
        continuation = record.get("continuation", {})
        observed = continuation.get("status") == "OBSERVED" and type(continuation.get("success")) is bool
        if observed:
            require(type(continuation.get("controller_done")) is bool, "Observed continuation completion missing")
            require(not continuation["success"] or (continuation["controller_done"] and continuation.get("independent_success") is True), "Continuation success contradicts completion/evaluator")
            for key in ("recovery_attempt_increment", "control_step_increment", "simulation_time_increment"):
                require(type(continuation.get(key)) in (int, float) and math.isfinite(continuation[key]) and continuation[key] >= 0, "Invalid observed continuation cost")
        for model, decision in record["decision_index"].items():
            accepted = decision["accepted"]
            projection_known = not accepted or (observed and validation_ok)
            projection = {"task_completion": (continuation["success"] if accepted else False) if projection_known else None,
                "physical_future": "REUSED_OBSERVED_SCHEDULE_SUFFIX" if accepted and observed and validation_ok else "UNOBSERVED",
                "termination_reason": continuation.get("termination_reason") if accepted and observed and validation_ok else
                                      "MONITOR_REJECT_STOP" if not accepted else "PROJECTION_WITHHELD",
                "recovery_attempt_increment": continuation["recovery_attempt_increment"] if accepted and observed and validation_ok else 0 if not accepted else None,
                "control_step_increment": continuation["control_step_increment"] if accepted and observed and validation_ok else 0 if not accepted else None,
                "simulation_time_increment": continuation["simulation_time_increment"] if accepted and observed and validation_ok else 0 if not accepted else None}
            known_truth = record["physical_truth"] in ("VALID", "INVALID")
            rows.append({"record_id": record["record_id"], "source_seed": record["source_seed"], "boundary": record["boundary"],
                "assignment": record["assignment"], "physical_truth": record["physical_truth"], "cell": model[0],
                "fit_seed": model[1], "contrast": model[2], "accepted": accepted,
                "schedule_outcome": continuation if observed else {"status": "UNOBSERVED"},
                "monitor_projection": projection,
                "invalid_continuation": accepted and record["physical_truth"] == "INVALID" if known_truth else None,
                "valid_false_veto": not accepted and record["physical_truth"] == "VALID" if known_truth else None,
                "schedule_success_forgone": not accepted and continuation["success"] if observed else None,
                "mechanical_execution_avoided_steps": (continuation["control_step_increment"] if not accepted else 0) if observed else None,
                "simulation_time_avoided_s": (continuation["simulation_time_increment"] if not accepted else 0) if observed else None,
                "recoverable_invalidity": record["physical_truth"] == "INVALID" and continuation["success"]
                                           and continuation["recovery_attempt_increment"] > 0 if observed and known_truth else None,
                "schedule_continuation_wall_seconds": continuation.get("wall_seconds") if observed else None,
                "schedule_wall_time_scope": "continuation_only; not worker lifecycle",
                "worker_wall_time": continuation.get("worker_wall_time") if observed else None,
                "worker_wall_time_requires_parent_join": continuation.get("worker_wall_time") is None,
                "inference_wall_time": decision.get("inference_wall_time"),
                "inference_cost_unknown": decision.get("inference_wall_time") is None})
    return {"schema": "mise.D.d3.projection.v1", "status": "DESCRIPTIVE_PROJECTION",
            "decision_scope": "ONE_SHOT_THEN_SCHEDULE_ONLY_NO_LATER_LEARNED_CALLS",
            "accepted_projection_validation": validation_ok, "records": rows,
            "safety_metric": None, "utility_weights": None, "not_executed_gated_episodes": True}


def merge_analysis_inputs(manifest, prediction_documents, *, manifest_sha256,
                          annotations=None, private_annotation_map=None, continuations=None):
    """Join sealed observation/prediction identities, never infer missing truth.

    File byte/hash checking belongs to the guarded CLI; this function checks
    internal manifest/model/image/source identity and rejects duplicate shards.
    """
    from .reviewer_round2_d_annotations import physical_category
    require(manifest.get("schema") == "mise.D.boundary.records.v1", "Unknown boundary manifest")
    purpose = manifest.get("purpose")
    require(purpose in ("SCIENTIFIC", "NON_STUDY_COMMISSIONING"), "Manifest purpose required")
    rows = {}
    for row in manifest.get("records", []):
        rid = row.get("record_id")
        require(isinstance(rid, str) and rid and rid not in rows, "Duplicate boundary identity")
        require(not row.get("decisions") and not row.get("continuation"), "Observation manifest must not embed future data")
        rows[rid] = {**row, "decisions": [], "annotation_complete": False,
                     "observability_category": CATEGORIES[-1]}
    seen = set()
    for document in prediction_documents:
        require(document.get("schema") == "mise.D.boundary.predictions.v1", "Unknown predictions schema")
        require(document.get("purpose") == purpose and document.get("manifest_sha256") == manifest_sha256, "Prediction purpose/manifest mismatch")
        model = document.get("model", {})
        for decision in document.get("records", []):
            rid = decision.get("record_id")
            require(rid in rows, "Prediction for unassigned record")
            row = rows[rid]
            for key in ("source_seed", "boundary", "assignment"):
                require(decision.get(key) == row.get(key), f"Prediction metadata mismatch: {key}")
            require(decision.get("image_sha256") == row.get("native_image_sha256") and
                    decision.get("decoded_rgb_sha256") == row.get("decoded_rgb_sha256"), "Prediction image identity mismatch")
            for key in ("cell", "fit_seed", "checkpoint_sha256"):
                require(decision.get(key) == model.get(key), f"Prediction model mismatch: {key}")
            key = (rid, decision.get("cell"), decision.get("fit_seed"), decision.get("contrast"))
            require(key not in seen, "Duplicate prediction across shards")
            seen.add(key)
            validate_decision(decision, row)
            rows[rid]["decisions"].append(dict(decision))
    if annotations is not None:
        require(annotations.get("schema") == "mise.D.annotations.validated.v1", "Unknown annotation validation schema")
        require(private_annotation_map and private_annotation_map.get("schema") == "mise.D.blind.annotation.private-map.v1", "Private annotation binding missing")
        mapping, mapped_records = {}, set()
        for item in private_annotation_map.get("records", []):
            rid, opaque = item.get("record_id"), item.get("opaque_id")
            require(rid in rows and rid not in mapped_records and opaque not in mapping
                    and item.get("native_image_sha256") == rows[rid].get("native_image_sha256"), "Annotation mapping identity mismatch")
            mapping[opaque] = rid
            mapped_records.add(rid)
        seen_annotations = set()
        for annotation in annotations.get("records", []):
            opaque = annotation.get("opaque_id")
            require(opaque in mapping and opaque not in seen_annotations, "Duplicate annotation/outside image package")
            seen_annotations.add(opaque)
            row = rows[mapping[opaque]]
            require(not row["annotation_complete"], "Duplicate completed annotation")
            row["annotation_complete"] = annotations.get("staffing_confirmed") is True and annotation.get("annotation_complete") is True
            row["observability_category"] = physical_category(row, annotation) if row["annotation_complete"] else CATEGORIES[-1]
            row["annotation_provenance"] = {"opaque_id": opaque, "annotator_ids": annotation.get("annotator_ids"),
                                          "adjudicator_id": annotation.get("adjudicator_id")}
    for continuation in continuations or []:
        rid = continuation.get("record_id")
        require(rid in rows and "continuation" not in rows[rid], "Duplicate/unassigned continuation")
        require(rows[rid].get("split") == "final_test", "Training/validation continuation forbidden")
        require(continuation.get("source_seed") == rows[rid].get("source_seed") and
                continuation.get("boundary") == rows[rid].get("boundary") and
                continuation.get("assignment") == rows[rid].get("assignment"), "Continuation identity mismatch")
        rows[rid]["continuation"] = dict(continuation)
    return list(rows.values())


def reconstruct_boundary_audit(manifest):
    """Transcribe the immutable clean visualization log, without new inference."""
    rows = []
    prerequisites = {
        1: "Initial scene/task start; no completed drawer claim",
        2: "Drawer/mug routine end; visual verification differs from independent certification",
        3: "Current drawer>=0.80 plus frozen A scorer prior-goal/source conjunction",
        4: "Commanded presentation does not certify grasp/contact history",
        5: "Current B retention plus prior handoff history; certificate alone insufficient",
        6: "Placement/recovery endpoint is distinct from active-phase target",
    }
    for frame in manifest.get("frames", []):
        decision = frame.get("decision")
        if decision is None:
            continue
        eligible = decision["expected_phase"]
        require(eligible in range(1, 7), "Unexpected historical boundary")
        semantics = authorization(decision["predicted_phase"], eligible, frame["completed_steps"])
        require(decision.get("accepted") == semantics["accepted"] and
                decision.get("acceptance_reason") == semantics["route"], "Saved authorization differs from frozen rule")
        require(decision.get("command") == "Set the table.", "Historical canonical command changed")
        rows.append({"boundary": eligible, "eligible_phase": eligible, "completed_ids": frame["completed_steps"],
                     "latest_completed_phase": semantics["latest_completed_phase"],
                     "physical_prerequisite": prerequisites[eligible], "recorded_training_target": None,
                     "target_status": "NOT_A_TRAINING_RECORD", "hypothetical_canonical_collector_target": eligible,
                     "prediction": decision["predicted_phase"], "legal_set": semantics["legal_set"],
                     "authorization_result": semantics["accepted"], "acceptance_route": semantics["route"],
                     "physical_validity": "UNKNOWN_NOT_STORED", "observability_category": "OBSERVABILITY_UNDETERMINED",
                     "simulation_time": decision["simulation_seconds"], "control_step_index": decision["control_step_index"]})
    require([r["boundary"] for r in rows] == list(range(1, 7)), "Known six-boundary log changed")
    require([r["prediction"] for r in rows] == [1, 1, 2, 3, 5, 5], "Known clean prediction sequence changed")
    return {"schema": "mise.D.existing-log.boundary-audit.v1", "scope": "EXISTING_LOG_TRANSCRIPTION_NO_NEW_INFERENCE",
            "records": rows, "no_instantaneous_truth_inferred_from_episode_success": True}
