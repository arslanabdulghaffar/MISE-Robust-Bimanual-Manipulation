"""Sealed Experiment-A records -> frozen monitoring statistics and figure data.

No simulator, Torch, checkpoint loader, or model runtime is imported. This new
adapter does not amend useful_veto_analysis.py. The command line fixes the
registered 50-source population and 10,000-draw procedure; smaller populations
and draw counts are exposed only through the pure API for synthetic tests.
"""

from __future__ import annotations

import argparse
from array import array
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import useful_veto_analysis as frozen


FIT_SEEDS = (42, 123, 2026, 3407, 7777)
STUDY_SOURCES = tuple(range(11001, 11051))
MULTIMODAL = tuple(f"vla_{seed}" for seed in FIT_SEEDS)
IMAGE_ONLY = tuple(f"image_only_{seed}" for seed in FIT_SEEDS)
TEXT_CONTROL = "canonical_text_constant_control"
MODELS = MULTIMODAL + IMAGE_ONLY + (TEXT_CONTROL, "always_continue", "deterministic_drawer")
PANELS = {"multimodal": MULTIMODAL, "image_only": IMAGE_ONLY}
RATE_FIELDS = ("valid_state_acceptance_rate", "false_veto_rate",
               "invalid_state_rejection_rate", "inappropriate_continuation_rate",
               "balanced_monitoring_accuracy")
COUNT_FIELDS = ("true_accept_valid", "false_veto_valid", "correct_rejection_invalid",
                "inappropriate_continuation_invalid", "missing_valid_decision", "missing_invalid_decision")
GENERATION_STATUSES = {"generated", "boundary_unreached", "generation_failed", "harness_integrity_failure"}
SCHEMA = "mise.useful-veto.analysis-input.v1"


class ContractConflict(ValueError):
    """Preserve raw evidence and stop; never silently relabel to pass validation."""


def sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def _hash(value: Any, context: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{context}: lowercase SHA256 required")
    return value


def _finite(value: Any, context: str, *, low: float = 0, high: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{context}: finite numeric value required")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{context}: numeric value outside contract")
    return float(value)


def validate_manifest(manifest: Mapping[str, Any], *, expected_sources=STUDY_SOURCES) -> frozen.Design:
    """Bind identities, not just a panel size; never select available/best models."""
    if manifest.get("schema_version") != SCHEMA:
        raise ValueError("Unexpected analysis-input manifest schema")
    sources = manifest.get("source_seeds")
    if not isinstance(sources, list) or any(type(value) is not int for value in sources) or tuple(sources) != tuple(expected_sources):
        raise ValueError("Manifest must preserve the exact ordered assigned source population")
    panels = manifest.get("model_panels")
    if panels != {name: list(ids) for name, ids in PANELS.items()}:
        raise ValueError("Both exact ordered five-checkpoint panels are required")
    models = manifest.get("models", {})
    if not isinstance(models, Mapping) or set(models) != set(MODELS):
        raise ValueError("The registry must contain exactly the 13 registered comparators")
    for kind, ids in PANELS.items():
        for seed, model in zip(FIT_SEEDS, ids):
            entry = models[model]
            if not isinstance(entry, Mapping) or entry.get("kind") != kind or type(entry.get("fit_seed")) is not int or entry["fit_seed"] != seed:
                raise ValueError(f"Incorrect checkpoint identity for {model}")
            if not isinstance(entry.get("checkpoint_path"), str) or not entry["checkpoint_path"]:
                raise ValueError(f"Missing checkpoint path for {model}")
            _hash(entry.get("checkpoint_sha256"), model)
    for model in MODELS[-3:]:
        if not isinstance(models[model], Mapping) or models[model].get("kind") != model:
            raise ValueError(f"Incorrect control identity for {model}")
    protocol = manifest.get("protocol", {})
    if not isinstance(protocol.get("path"), str) or not protocol["path"]:
        raise ValueError("A frozen protocol path is required")
    _hash(protocol.get("sha256"), "protocol")
    return frozen.Design(tuple(sources), MODELS)


def _annotation_index(document: Mapping[str, Any]) -> dict:
    rows = document.get("records")
    if not isinstance(rows, list):
        raise ValueError("Observability records must be a list")
    indexed = {}
    for row in rows:
        aid = row.get("annotation_id")
        if not isinstance(aid, str) or not aid or aid in indexed:
            raise ValueError("Missing/duplicate opaque annotation ID")
        if type(row.get("boundary")) is not int or row["boundary"] not in frozen.BOUNDARIES:
            raise ValueError("Annotation boundary outside contract")
        # not_applicable is only for accounting rows without an image, not a
        # privileged-truth-driven replacement for a blinded image annotation.
        if row.get("category") not in frozen.VISIBILITY_VALUES - {"not_applicable"}:
            raise ValueError("Unknown blinded image observability category")
        indexed[aid] = row
    return indexed


def _saved_context(raw: Mapping[str, Any]) -> tuple[int, list[int]]:
    boundary = raw["boundary"]
    ids = raw.get("state_at_authorization", {}).get("completed_steps")
    if not isinstance(ids, list) or any(type(value) is not int or value < 1 for value in ids) or len(ids) != len(set(ids)):
        raise ContractConflict("Missing or malformed saved completed execution IDs")
    completed = [value for value in ids if value <= 6]
    latest = max(completed) if completed else None
    if latest != boundary - 1:
        raise ContractConflict("Saved controller state does not match intended boundary legal set")
    return latest, sorted({boundary, latest})


def _decision(decision: Mapping[str, Any], model: str, raw: Mapping[str, Any], registry: Mapping[str, Any]) -> dict:
    if not isinstance(decision, Mapping):
        raise ValueError("Each raw comparator decision must be a mapping")
    status = decision.get("status")
    boundary = raw["boundary"]
    if status in {"missing", "not_applicable"}:
        if not isinstance(decision.get("reason"), str) or not decision["reason"] or "accepted" in decision:
            raise ValueError("Unavailable decisions need a reason and no acceptance value")
        if status == "not_applicable" and frozen.applicable(model, boundary):
            raise ValueError("Only camera boundary 5 is not applicable")
        if not frozen.applicable(model, boundary) and status != "not_applicable":
            raise ValueError("Camera boundary 5 is unavailable by design, not a missing deployed prediction")
        return dict(decision)
    if status != "observed" or type(decision.get("accepted")) is not bool:
        raise ValueError("Observed decisions require a Boolean acceptance")
    if not frozen.applicable(model, boundary):
        raise ContractConflict("Camera boundary 5 cannot produce a deployable observed decision")
    if model == "deterministic_drawer":
        if any(decision.get(field) is not None for field in ("phase", "confidence", "logits")):
            raise ValueError("Camera control must not fabricate learned outputs")
        if decision.get("reason") == "unavailable_visual_verification" and decision["accepted"]:
            raise ContractConflict("The registered camera localization exception must reject")
        return dict(decision)
    latest, legal = _saved_context(raw)
    if decision.get("eligible_phase") != boundary or type(decision.get("eligible_phase")) is not int:
        raise ContractConflict("Prediction eligible phase disagrees with sealed boundary")
    supplied_legal = decision.get("legal_set")
    if (type(decision.get("latest_completed_phase")) is not int or decision["latest_completed_phase"] != latest
            or not isinstance(supplied_legal, list) or any(type(value) is not int for value in supplied_legal) or supplied_legal != legal):
        raise ContractConflict("Prediction legal context disagrees with sealed controller bookkeeping")
    phase = decision.get("phase")
    if type(phase) is not int or not 0 <= phase <= 6:
        raise ValueError("Predicted phase must be an integer class 0..6")
    if model in IMAGE_ONLY and phase == 0:
        raise ContractConflict("Six-class image-only reference has no WAIT head")
    if model == TEXT_CONTROL and phase != 6:
        raise ContractConflict("Canonical-text constant must remain phase 6")
    if model == "always_continue" and phase != boundary:
        raise ContractConflict("Schedule control must output the eligible phase")
    accepted = phase in legal
    route = "eligible_phase" if phase == boundary else "latest_completed_phase" if phase == latest else None
    if decision["accepted"] != accepted or decision.get("route") != route:
        raise ContractConflict("Decision changed the unchanged two-route authorization rule")
    if model in MULTIMODAL + IMAGE_ONLY:
        if decision.get("checkpoint_sha256") != registry[model]["checkpoint_sha256"]:
            raise ContractConflict("Prediction checkpoint hash disagrees with frozen registry")
        _finite(decision.get("confidence"), "confidence", high=1)
        _finite(decision.get("latency_ms"), "latency_ms")
    elif any(decision.get(field) is not None for field in ("confidence", "logits")):
        raise ValueError("Non-fitted constants must not fabricate confidence or logits")
    if "image_sha256" in decision and decision["image_sha256"] != raw["native_rgb"]["sha256"]:
        raise ContractConflict("Prediction RGB hash disagrees with sealed image")
    return dict(decision)


def normalize_records(study: Mapping[str, Any], annotations: Mapping[str, Any], predictions: Mapping[str, Any],
                      manifest: Mapping[str, Any], *, expected_sources=STUDY_SOURCES) -> tuple[frozen.Design, list, dict]:
    """Project sealed evidence without changing physical truth or blind categories.

    Raw predictions on non-evaluable physical truth remain archived but are not
    observed classifier decisions in the frozen metric projection.
    """
    design = validate_manifest(manifest, expected_sources=expected_sources)
    annotation_by_id = _annotation_index(annotations)
    predicted = predictions.get("records")
    if not isinstance(predicted, Mapping):
        raise ValueError("Predictions records must map annotation IDs to comparator decisions")
    raw_records = study.get("records")
    if not isinstance(raw_records, list):
        raise ValueError("Study records must be a list of assigned matched-state rows")
    records, used_ids, keys, failures = [], set(), set(), Counter()
    generated, excluded_raw_predictions = 0, 0
    for raw in raw_records:
        key = (raw.get("seed"), raw.get("boundary"), raw.get("assignment"))
        if (type(key[0]) is not int or key[0] not in design.source_seeds or type(key[1]) is not int
                or key[1] not in design.boundaries or key[2] not in design.conditions or key in keys):
            raise ValueError(f"Duplicate or unassigned raw state: {key!r}")
        keys.add(key)
        status = raw.get("generation_status")
        if status not in GENERATION_STATUSES:
            raise ValueError("Explicit registered generation_status is required")
        row = {"source_seed": key[0], "boundary": key[1], "condition": key[2], "decisions": {}}
        if status != "generated":
            if not isinstance(raw.get("reason"), str) or not raw["reason"]:
                raise ValueError("Non-generated assigned slots require an explicit reason")
            row.update(ground_truth="indeterminate" if status == "generation_failed" else status,
                       observability="indeterminate", reason=raw["reason"])
            failures[status] += 1
            records.append(row)
            continue
        generated += 1
        truth = raw.get("generation", {}).get("after", {}).get("status")
        if truth not in frozen.TRUTH_VALUES or truth == "boundary_unreached":
            raise ContractConflict("Generated state lacks a registered independent physical truth")
        aid = raw.get("annotation_id")
        if not isinstance(aid, str) or not aid or aid in used_ids or aid not in annotation_by_id:
            raise ContractConflict("Missing/duplicate matched-state annotation or unsealed observability")
        used_ids.add(aid)
        annotation = annotation_by_id[aid]
        if annotation["boundary"] != key[1]:
            raise ContractConflict("Blind annotation and physical boundary disagree")
        visibility = annotation["category"]
        if truth == "history_only_invalid" and visibility == "clearly_visible_invalidity":
            raise ContractConflict("History-only truth / clearly-visible annotation conflict: preserve both raw records; no recoding or exclusion")
        rgb = raw.get("native_rgb", {})
        if rgb.get("dimensions") != [256, 256] or not isinstance(rgb.get("path"), str) or not rgb["path"]:
            raise ContractConflict("A sealed native 256x256 RGB artifact is required")
        _hash(rgb.get("sha256"), "native RGB file")
        _hash(rgb.get("pixel_sha256"), "native RGB pixels")
        _hash(raw.get("source_snapshot_sha256"), "source snapshot")
        state = raw.get("state_at_authorization", {})
        _hash(state.get("integration_sha256"), "matched integration state")
        _saved_context(raw)
        if "image" in annotation and annotation["image"].get("sha256") != rgb["sha256"]:
            raise ContractConflict("Blind annotation references different RGB bytes")
        decisions = predicted.get(aid, {})
        if not isinstance(decisions, Mapping) or set(decisions) - set(MODELS):
            raise ValueError("Unknown comparator in raw prediction panel")
        row.update(ground_truth=truth, observability=visibility)
        if truth in frozen.NON_EVALUABLE:
            reason = raw.get("generation", {}).get("after", {}).get("reason") or raw.get("reason")
            if not isinstance(reason, str) or not reason:
                raise ValueError("Non-evaluable generated truth requires its original reason")
            row["reason"] = reason
        for model in MODELS:
            default = {"status": "not_applicable", "reason": "no deployed retention monitor"} if not frozen.applicable(model, key[1]) else {"status": "missing", "reason": "no recorded comparator prediction"}
            decision = _decision(decisions.get(model, default), model, raw, manifest["models"])
            if truth in frozen.NON_EVALUABLE and decision["status"] == "observed":
                excluded_raw_predictions += 1
                decision = {"status": "missing", "reason": "raw prediction archived; physical truth is non-evaluable"}
            row["decisions"][model] = decision
        records.append(row)
    if set(predicted) - used_ids:
        raise ContractConflict("Predictions refer to an unknown, source-only, or non-generated matched state")
    frozen.validate_records(records, design)
    records.sort(key=lambda row: (row["source_seed"], row["boundary"], design.conditions.index(row["condition"])))
    return design, records, {"generated_physical_states": generated,
        "generation_status_counts": {"generated": generated, **dict(sorted(failures.items()))},
        "source_captures_are_not_matched_states": True,
        "raw_observed_predictions_excluded_from_metrics_for_non_evaluable_truth": excluded_raw_predictions,
        "unused_observability_records": len(annotation_by_id.keys() - used_ids),
        "physical_truth_and_blinded_annotations_changed": False}


def _groups() -> list[tuple[str, int, str, str]]:
    strata = [("all", "all")]
    strata += [("ground_truth", value) for value in sorted(frozen.TRUTH_VALUES)]
    strata += [("observability", value) for value in sorted(frozen.VISIBILITY_VALUES)]
    strata += [("condition", value) for value in frozen.CONDITIONS]
    return [(model, boundary, field, value) for model in MODELS for boundary in frozen.BOUNDARIES
            if frozen.applicable(model, boundary) for field, value in strata]


def _group_key(group: tuple) -> str:
    model, boundary, field, value = group
    prefix = f"{model}/boundary_{boundary}"
    return prefix if field == "all" else f"{prefix}/strata/{field}/{value}"


def _source_counts(records: Sequence[Mapping[str, Any]], design: frozen.Design, groups: list):
    # NumPy is numerical bookkeeping only. No model/simulator dependency exists.
    import numpy as np
    counts = np.zeros((len(design.source_seeds), len(groups), 6), dtype=np.int64)
    si = {seed: index for index, seed in enumerate(design.source_seeds)}
    gi = {group: index for index, group in enumerate(groups)}
    for row in records:
        truth = row["ground_truth"]
        if truth in frozen.NON_EVALUABLE:
            continue
        for model in design.model_ids:
            if not frozen.applicable(model, row["boundary"]):
                continue
            accepted = frozen.decision_value(row, model)
            cell = (4 if truth == "valid" else 5) if accepted is None else (0 if accepted else 1) if truth == "valid" else (3 if accepted else 2)
            for field, value in (("all", "all"), ("ground_truth", truth), ("observability", row["observability"]), ("condition", row["condition"])):
                counts[si[row["source_seed"]], gi[(model, row["boundary"], field, value)], cell] += 1
    return counts


def _feature_vectors(counts, groups: list) -> dict:
    """Vectorized frozen strict ratios; synthetic parity tests guard the adapter.

    NaN is an internal undefined sentinel only and is converted to explicit
    undefined counts/null before serialization. It is never an observed value.
    """
    import numpy as np
    if counts.ndim == 2:
        counts = counts[None, ...]
    nv = counts[:, :, 0] + counts[:, :, 1]
    ni = counts[:, :, 2] + counts[:, :, 3]
    accept = np.divide(counts[:, :, 0], nv, out=np.full(nv.shape, np.nan), where=(nv > 0) & (counts[:, :, 4] == 0))
    reject = np.divide(counts[:, :, 2], ni, out=np.full(ni.shape, np.nan), where=(ni > 0) & (counts[:, :, 5] == 0))
    rates = (accept, 1 - accept, reject, 1 - reject, (accept + reject) / 2)
    features = {f"{_group_key(group)}/{field}": rates[index][:, column]
                for column, group in enumerate(groups) for index, field in enumerate(RATE_FIELDS)}
    for model in MODELS:
        if model == "deterministic_drawer":
            continue
        values = [features[f"{model}/boundary_{boundary}/balanced_monitoring_accuracy"] for boundary in frozen.BOUNDARIES]
        features[f"{model}/macro"] = (values[0] + values[1]) / 2
    for panel, models in PANELS.items():
        for boundary in frozen.BOUNDARIES:
            strata = [(field, value) for model, b, field, value in groups if model == models[0] and b == boundary]
            for stratum_field, value in strata:
                suffix = "" if stratum_field == "all" else f"/strata/{stratum_field}/{value}"
                for field in RATE_FIELDS:
                    features[f"panel/{panel}/boundary_{boundary}{suffix}/{field}"] = np.mean([features[f"{model}/boundary_{boundary}{suffix}/{field}"] for model in models], axis=0)
        # Preserve the registered model-macro -> finite-five mean order.
        features[f"panel/{panel}/macro"] = np.mean([features[f"{model}/macro"] for model in models], axis=0)
    for boundary in frozen.BOUNDARIES:
        suffix = f"boundary_{boundary}/balanced_monitoring_accuracy"
        for model in MODELS:
            if model != "always_continue" and frozen.applicable(model, boundary):
                features[f"contrast/{model}_minus_always_continue/boundary_{boundary}"] = features[f"{model}/{suffix}"] - features[f"always_continue/{suffix}"]
        for panel in PANELS:
            features[f"contrast/{panel}_minus_always_continue/boundary_{boundary}"] = features[f"panel/{panel}/{suffix}"] - features[f"always_continue/{suffix}"]
        features[f"contrast/multimodal_minus_image_only/boundary_{boundary}"] = features[f"panel/multimodal/{suffix}"] - features[f"panel/image_only/{suffix}"]
    for model in MODELS:
        if model not in ("always_continue", "deterministic_drawer"):
            features[f"contrast/{model}_minus_always_continue/macro"] = features[f"{model}/macro"] - features["always_continue/macro"]
    for panel in PANELS:
        features[f"contrast/{panel}_minus_always_continue/macro"] = features[f"panel/{panel}/macro"] - features["always_continue/macro"]
        features[f"contrast/{panel}_minus_camera/boundary_3"] = features[f"panel/{panel}/boundary_3/balanced_monitoring_accuracy"] - features["deterministic_drawer/boundary_3/balanced_monitoring_accuracy"]
    features["contrast/multimodal_minus_image_only/macro"] = features["panel/multimodal/macro"] - features["panel/image_only/macro"]
    return features


def _as_point(features: Mapping[str, Any]) -> dict:
    return {key: float(value[0]) if math.isfinite(value[0]) else None for key, value in features.items()}


def joint_uncertainty(records: Sequence[Mapping[str, Any]], design: frozen.Design,
                      *, replicates=frozen.DEFAULT_BOOTSTRAP_REPLICATES, seed=frozen.DEFAULT_BOOTSTRAP_SEED) -> tuple[dict, dict]:
    """One joint assigned-source draw stream for all models, panels and strata."""
    import numpy as np
    if type(replicates) is not int or replicates < 1:
        raise ValueError("Positive integer bootstrap replicate count required")
    if design.model_ids != MODELS:
        raise ValueError("Joint analysis requires the complete registered comparator panel")
    frozen.validate_records(records, design)
    groups = _groups()
    source_counts = _source_counts(records, design, groups)
    points = _as_point(_feature_vectors(source_counts.sum(axis=0), groups))
    missing = frozen.accounting(records, design)["missing_record_count"]
    if missing or len(design.source_seeds) < 2:
        return points, {"status": "blocked_missing_state_records" if missing else "blocked_fewer_than_two_source_clusters",
                        "intervals": {}, "reason": "preserve frozen assigned-source accounting policy"}
    samples: dict[str, array] = {key: array("d") for key in points}
    undefined = Counter()
    source_indices = {source: index for index, source in enumerate(design.source_seeds)}
    weights = []
    # Batch integer sufficient statistics preserve multiplicities and the exact
    # draws from the frozen sampler, including wholly unreached sources.
    def consume(batch):
        totals = np.asarray(batch, dtype=np.int64) @ source_counts.reshape(len(design.source_seeds), -1)
        totals = totals.reshape(len(batch), len(groups), 6)
        for key, values in _feature_vectors(totals, groups).items():
            if np.isinf(values).any():
                raise ValueError("Non-finite arithmetic beyond explicit undefined values")
            mask = np.isfinite(values)
            samples[key].extend(values[mask])
            undefined[key] += int((~mask).sum())
    for draws, _ in frozen.cluster_resamples(records, design, replicates, seed):
        vector = [0] * len(design.source_seeds)
        for source in draws:
            vector[source_indices[source]] += 1
        weights.append(vector)
        if len(weights) == 100:
            consume(weights)
            weights = []
    if weights:
        consume(weights)
    intervals = {key: frozen.percentile_interval(list(values) + [None] * undefined[key]) for key, values in samples.items()}
    return points, {"status": "computed", "resampling_unit": "assigned_source_seed",
        "assigned_source_clusters": len(design.source_seeds), "replicates": replicates, "rng_seed": seed,
        "confidence": frozen.DEFAULT_CONFIDENCE, "percentile_interpolation": "linear",
        "joint_preservation": ["both_boundaries", "both_assignments", "physical_truth", "observability", "all_13_comparators"],
        "strata_filtering": "after sampling the full assigned-source population",
        "resample_fitted_models": False, "intervals": intervals}


def downstream_summary(study: Mapping[str, Any], design: frozen.Design) -> dict:
    groups = {}
    details = []
    for raw in study["records"]:
        if raw["generation_status"] != "generated":
            continue
        boundary, condition = raw["boundary"], raw["assignment"]
        truth = raw["generation"]["after"]["status"]
        row = {"source_seed": raw["seed"], "boundary": boundary, "condition": condition,
               "annotation_id": raw["annotation_id"], "physical_truth_before_continuation": truth}
        continuation = raw.get("schedule_only_continuation", {"status": "missing", "reason": "no continuation record"})
        status = continuation.get("status")
        attempted = continuation.get("attempted")
        if attempted is not None and type(attempted) is not bool:
            raise ValueError("Continuation attempted must be Boolean or absent")
        if status == "missing":
            if not continuation.get("reason"):
                raise ValueError("Missing continuation requires a reason")
            row.update(status="missing", reason=continuation["reason"], attempted=attempted)
        elif status == "observed":
            if attempted is False:
                raise ContractConflict("An observed continuation cannot be marked unattempted")
            if continuation.get("run_status") not in {"terminal", "budget"}:
                raise ValueError("Observed continuation must end at terminal state or frozen budget")
            outcome = continuation.get("outcome", {})
            for field in ("independent_success", "success", "done"):
                if type(outcome.get(field)) is not bool:
                    raise ValueError(f"Observed continuation lacks Boolean {field}")
            before = raw["state_at_authorization"].get("recovery_attempts")
            after = outcome.get("recovery_attempts")
            if type(before) is not int or type(after) is not int or before < 0 or after < before:
                raise ContractConflict("Recovery counter missing, reset, or decreased across continuation")
            if continuation.get("used_for_validity_label") is not False:
                raise ContractConflict("Continuation must not define the earlier physical truth")
            if outcome["success"] and (not outcome["done"] or not outcome["independent_success"] or outcome.get("failure")):
                raise ContractConflict("Reported task success contradicts controller/physical outcome")
            row.update(status="observed", attempted=True, run_status=continuation["run_status"],
                independent_physical_success=outcome["independent_success"], task_success=outcome["success"],
                controller_done=outcome["done"], controller_failure=outcome.get("failure"),
                recovery_attempts_before=before, recovery_attempts_after=after,
                new_recovery_attempts=after-before, recovery_activated_after_matched_state=after > before,
                evaluation=outcome.get("evaluation"),
                failure_mechanism_recorded=continuation.get("failure_mechanism", outcome.get("failure")),
                failure_mechanism_causally_established=False)
        else:
            raise ValueError("Continuation status must be observed or missing")
        details.append(row)
        for key in (f"boundary_{boundary}", f"boundary_{boundary}/assignment/{condition}",
                    f"boundary_{boundary}/truth/{truth}"):
            count = groups.setdefault(key, Counter({field: 0 for field in (
                "generated_states", "observed_continuations", "missing_continuations", "known_attempted", "known_unattempted", "attempt_status_unknown", "terminal", "budget",
                "independent_physical_success", "independent_physical_non_success_within_budget",
                "task_success", "task_non_success_within_budget", "new_recovery_activated")}))
            count["generated_states"] += 1
            count["known_attempted" if row["attempted"] is True else "known_unattempted" if row["attempted"] is False else "attempt_status_unknown"] += 1
            if status == "missing":
                count["missing_continuations"] += 1
            else:
                count["observed_continuations"] += 1
                count[row["run_status"]] += 1
                count["independent_physical_success" if row["independent_physical_success"] else "independent_physical_non_success_within_budget"] += 1
                count["task_success" if row["task_success"] else "task_non_success_within_budget"] += 1
                count["new_recovery_activated"] += row["recovery_activated_after_matched_state"]
    return {"assigned_source_clusters": len(design.source_seeds), "assigned_slots": len(design.source_seeds) * 4,
        "generated_states": len(details), "observed_continuations": sum(row["status"] == "observed" for row in details),
        "missing_continuations": sum(row["status"] == "missing" for row in details),
        "known_attempted_continuations": sum(row["attempted"] is True for row in details),
        "known_unattempted_continuations": sum(row["attempted"] is False for row in details),
        "attempt_status_unknown": sum(row["attempted"] is None for row in details),
        "groups": {key: dict(value) for key, value in sorted(groups.items())}, "records": details,
        "scope": "one schedule-only continuation per generated state; no learned-gate branch outcome imputation or causal recovery-effect estimate",
        "denominator_policy": "observed success/non-success counts use observed continuations; missing remains separate; all assigned slots also disclosed"}


def publication_data(records: Sequence[Mapping[str, Any]], study: Mapping[str, Any], design: frozen.Design,
                     points: Mapping[str, Any], uncertainty: Mapping[str, Any], downstream: Mapping[str, Any]) -> dict:
    counts, heatmap, images = [], [], []
    for model, boundary, field, value in _groups():
        selected = records if field == "all" else [row for row in records if row[field] == value]
        result = frozen.boundary_metrics(selected, model, boundary)
        c = result["confusion"]
        nv = c["true_accept_valid"] + c["false_veto_valid"] + c["missing_valid_decision"]
        ni = c["correct_rejection_invalid"] + c["inappropriate_continuation_invalid"] + c["missing_invalid_decision"]
        counts.append({"model_id": model, "boundary": boundary, "stratum_field": field, "stratum_value": value,
            "confusion": c, "known_valid_states": nv, "known_invalid_states": ni,
            "source_cluster_support": result["source_cluster_support"],
            "rates": {name: result[name] for name in RATE_FIELDS},
            "rate_count_pairs": {
                "valid_state_acceptance_rate": {"numerator": c["true_accept_valid"], "denominator": nv, "missing_decisions": c["missing_valid_decision"]},
                "false_veto_rate": {"numerator": c["false_veto_valid"], "denominator": nv, "missing_decisions": c["missing_valid_decision"]},
                "invalid_state_rejection_rate": {"numerator": c["correct_rejection_invalid"], "denominator": ni, "missing_decisions": c["missing_invalid_decision"]},
                "inappropriate_continuation_rate": {"numerator": c["inappropriate_continuation_invalid"], "denominator": ni, "missing_decisions": c["missing_invalid_decision"]}},
            "rate_policy": "strict rate is null if any class decision is missing; count pair is not an available-case estimate"})
    raw_index = {(row["seed"], row["boundary"], row["assignment"]): row for row in study["records"]}
    for row in records:
        raw = raw_index[(row["source_seed"], row["boundary"], row["condition"])]
        for model in MODELS:
            decision = row.get("decisions", {}).get(model, {"status": "not_applicable" if not frozen.applicable(model, row["boundary"]) else "missing"})
            heatmap.append({"source_seed": row["source_seed"], "boundary": row["boundary"], "condition": row["condition"],
                "annotation_id": raw.get("annotation_id"), "model_id": model, "ground_truth": row["ground_truth"],
                "observability": row["observability"], "decision_status": decision["status"],
                "accepted": decision.get("accepted"), "phase": decision.get("phase"), "reason": decision.get("reason")})
        if raw["generation_status"] == "generated":
            images.append({"source_seed": row["source_seed"], "boundary": row["boundary"], "condition": row["condition"],
                "annotation_id": raw["annotation_id"], "native_rgb": raw["native_rgb"],
                "ground_truth": row["ground_truth"], "observability": row["observability"],
                "source_snapshot_sha256": raw["source_snapshot_sha256"],
                "integration_sha256": raw["state_at_authorization"]["integration_sha256"]})
    return {"schema_version": "mise.useful-veto.publication-data.v1", "boundary_order": [3, 5],
        "comparator_order": list(MODELS), "confusion_and_rates": counts, "state_model_heatmap": heatmap,
        "image_manifest_all_states_no_outcome_selection": images, "point_metrics": dict(points),
        "uncertainty": uncertainty, "downstream_continuations": downstream,
        "panel_interpretation": "finite checkpoint means, not pooled predictions or independently sampled environments",
        "camera_boundary5": "not_available", "final_publication_figures_created": False}


def analyze(study: Mapping[str, Any], annotations: Mapping[str, Any], predictions: Mapping[str, Any],
            manifest: Mapping[str, Any], *, expected_sources=STUDY_SOURCES,
            replicates=frozen.DEFAULT_BOOTSTRAP_REPLICATES) -> tuple[dict, dict, dict]:
    design, records, normalization = normalize_records(study, annotations, predictions, manifest, expected_sources=expected_sources)
    primary = frozen.score_dataset(records, design, MULTIMODAL)
    reference = frozen.score_dataset(records, design, IMAGE_ONLY)
    points, uncertainty = joint_uncertainty(records, design, replicates=replicates)
    # The optimized sufficient-statistic computation must agree with the frozen
    # reference at the observed point; no new scoring method is substituted.
    if not primary["accounting"]["missing_record_count"]:
        for model, data in primary["per_model"].items():
            for boundary in frozen.BOUNDARIES:
                if frozen.applicable(model, boundary):
                    for field in RATE_FIELDS:
                        expected = data["per_boundary"][str(boundary)][field]
                        actual = points[f"{model}/boundary_{boundary}/{field}"]
                        if (actual is None) != (expected is None) or (actual is not None and not math.isclose(actual, expected, rel_tol=1e-13, abs_tol=1e-13)):
                            raise ContractConflict("Vectorized statistics disagree with frozen reference")
        expected = primary["primary_paired_difference_vs_control"]
        actual = points["contrast/multimodal_minus_always_continue/macro"]
        if (actual is None) != (expected is None) or (actual is not None and not math.isclose(actual, expected, abs_tol=1e-13)):
            raise ContractConflict("Primary panel contrast differs from frozen scoring")
    else:
        # Partial-state per-boundary counts are diagnostics only. No macro or
        # contrast is allowed to bypass the frozen missing-record gate.
        for key in points:
            if key.endswith("/macro") or key.startswith("contrast/"):
                points[key] = None
    downstream = downstream_summary(study, design)
    result = {"schema_version": "mise.useful-veto.study-analysis.v1", "boundary_report_order": [3, 5],
        "normalization": normalization, "multimodal_primary": primary, "image_only_reference_exploratory": reference,
        "point_metrics": points, "downstream": downstream,
        "primary_metric_key": "contrast/multimodal_minus_always_continue/macro",
        "other_contrasts": "exploratory; no multiplicity-unadjusted confirmatory claims",
        "practical_utility": "descriptive monitoring discrimination; no approved false-veto cost/tolerance or safety/deployment claim",
        "image_only_interpretation": "task-aligned six-class progress reference, not identical-objective modality ablation",
        "model_registry": manifest["models"], "protocol": manifest["protocol"],
        "normalized_records": records}
    return result, uncertainty, publication_data(records, study, design, points, uncertainty, downstream)


def _load(path: Path) -> dict:
    with path.open() as handle:
        value = json.load(handle, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Non-finite JSON constant {value}")))
    if not isinstance(value, dict):
        raise ValueError("Top-level JSON object required")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "observability", "predictions", "manifest", "analysis-output", "uncertainty-output", "publication-output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    outputs = [args.analysis_output, args.uncertainty_output, args.publication_output]
    if len({path.resolve() for path in outputs}) != 3 or any(path.exists() for path in outputs):
        raise FileExistsError("Three distinct new output paths required; existing artifacts are immutable")
    manifest = _load(args.manifest)
    inputs = {name: getattr(args, name) for name in ("study", "observability", "predictions")}
    if set(manifest.get("input_artifacts", {})) != set(inputs):
        raise ValueError("Manifest must bind study, observability and predictions artifacts")
    provenance = {}
    for name, path in inputs.items():
        bound = manifest["input_artifacts"][name]
        if Path(bound["path"]).resolve() != path.resolve() or sha256(path) != _hash(bound["sha256"], name):
            raise ContractConflict(f"Sealed input mismatch: {name}")
        provenance[name] = {"path": str(path), "sha256": bound["sha256"]}
    protocol = manifest["protocol"]
    if sha256(Path(protocol["path"])) != _hash(protocol["sha256"], "protocol"):
        raise ContractConflict("Frozen protocol bytes changed")
    loaded = {name: _load(path) for name, path in inputs.items()}
    results = analyze(loaded["study"], loaded["observability"], loaded["predictions"], manifest)
    provenance.update(manifest={"path": str(args.manifest), "sha256": sha256(args.manifest)},
        implementation={"adapter_sha256": sha256(Path(__file__)), "frozen_statistics_sha256": sha256(Path(frozen.__file__))},
        checkpoint_validation_scope="registered hashes bound to prediction records; checkpoint payload loading/revalidation belongs to sealed inference stage")
    serialized = []
    for value in results:
        value["provenance"] = provenance
        serialized.append(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    # Exclusive creation: preserve any partial outputs on I/O failure, never
    # delete old evidence or overwrite an earlier result on a retry.
    for path, content in zip(outputs, serialized):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x") as handle:
            handle.write(content)
    print(json.dumps({"outputs": [str(path) for path in outputs],
        "assigned_sources": len(STUDY_SOURCES), "bootstrap_draws": frozen.DEFAULT_BOOTSTRAP_REPLICATES,
        "uncertainty_status": results[1]["status"]}))


if __name__ == "__main__":
    main()
