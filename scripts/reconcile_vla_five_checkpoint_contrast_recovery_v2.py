"""V2 operational reconciliation with immutable raw history and derived views.

Commissioning and study use the same per-cell provenance/comparison validator.
No model, renderer, simulator, execution retry, or scientific estimator is
implemented here. Complete eligible study data use the frozen numerical code.
"""

from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import subprocess

import vla_contrast_recovery_canonical as canonical

import reconcile_vla_five_checkpoint_contrast_recovery as legacy


ROOT = legacy.recovery.ROOT
NAMESPACE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v2"
AMENDMENT = "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v2.yaml"
PRESERVED = ((12001, "ungated"), (12001, "model_42_clean"))
PRESERVED_SHAS = ("7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d",
                  "a712f171b97e4de56525030a63fc48dcbf3dcd9d3556a2f3089f2bc44c44eb70")
STATUSES = legacy.STATUSES
COMPLETE, NATIVE_MISSING, OTHER_MISSING, UNSTARTED = STATUSES
WITHHELD = "Frozen complete-population analysis requires all480 assigned episodes and passing V2 canonical integrity validation; no available-case estimator is authorized."


def runner_module():
    import run_vla_five_checkpoint_contrast_recovery_v2
    return run_vla_five_checkpoint_contrast_recovery_v2


def require(condition, message):
    if not condition:
        raise ValueError(message)


def commission_keys():
    variants = list(legacy.frozen.runner.variants())
    return [(992001, variant) for variant in variants] + [(992002, variant) for variant in variants[:4]]


def assignment_registry(protocol, keys):
    result = []
    for index, (seed, variant) in enumerate(keys):
        require(type(seed) is int and variant in legacy.frozen.runner.variants(), "Invalid assignment identity")
        setting = legacy.frozen.runner.variants()[variant]
        model = setting["model_seed"]
        checkpoint = copy.deepcopy(protocol["models"]["checkpoints"][model]) if model is not None else None
        result.append({"assignment_index": index, "cell_id": f"seed_{seed}_{variant}", "seed": seed, "variant": variant,
                       "model_seed": model, "condition": setting["severity"], "severity": setting["severity"],
                       "checkpoint": checkpoint, "checkpoint_sha256": checkpoint["sha256"] if checkpoint else None})
    return result


def validate_queue(protocol, queue):
    assigned = legacy.assignment_registry(protocol)
    require(queue["assigned_total"] == 480 and queue["completed_count"] == 2 and queue["remaining_count"] == 478,
            "V2 must retain480 assignments, two completions, and478 eligible cells")
    require(queue["assigned_cells"] == assigned and queue["remaining_cells"] == queue["cells"] == assigned[2:],
            "V2 queue is not the exact ordered original478-cell suffix")
    require(len(queue["completed_cells"]) == 2, "Exactly two immutable retained results are required")
    for index, reference in enumerate(queue["completed_cells"]):
        require(all(reference[key] == value for key, value in assigned[index].items())
                and reference["result"]["sha256"] == PRESERVED_SHAS[index], "Retained scientific identity/hash changed")
    return assigned


def analysis_view(cells):
    """Only historical comparison metadata may change in a derived, labeled copy."""
    rows, projections = [], []
    for cell in cells:
        if cell["status"] != COMPLETE:
            continue
        raw = cell["result"]
        view = copy.deepcopy(raw)
        if (cell["seed"], cell["variant"]) == PRESERVED[1]:
            validation = cell["validation"]
            require(validation["passed"] is True, "Historical comparison projection requires passing derived validation")
            view["matched_isolation"] = copy.deepcopy(validation["derived_matched_isolation"])
            require({key: value for key, value in view.items() if key != "matched_isolation"}
                    == {key: value for key, value in raw.items() if key != "matched_isolation"},
                    "A scientific field changed in the comparison-only analysis view")
            projections.append({"cell_id": cell["cell_id"], "raw_result": cell["artifacts"]["result"],
                                "projected_field": "matched_isolation", "raw_value": copy.deepcopy(raw["matched_isolation"]),
                                "derived_validation_value": copy.deepcopy(view["matched_isolation"]),
                                "raw_record_modified": False, "scientific_fields_modified": False})
        rows.append(view)
    return rows, projections


def account_population(protocol, settings, cells, terminal):
    mode = settings["_mode"]
    require(mode in ("study", "commission"), "Unknown V2 reconciliation mode")
    keys = legacy.frozen.runner.schedule() if mode == "study" else commission_keys()
    assigned = assignment_registry(protocol, keys)
    require(len(cells) == len(assigned), "Every assigned cell must be represented")
    retained = 2 if mode == "study" else 0
    for index, (cell, assignment) in enumerate(zip(cells, assigned)):
        require((cell["cell_id"], cell["seed"], cell["variant"]) == (assignment["cell_id"], assignment["seed"], assignment["variant"])
                and type(cell["seed"]) is int and cell["status"] in STATUSES,
                "Duplicate, reordered, replaced, or invented assignment")
        if cell["status"] == COMPLETE:
            legacy._validate_complete_row(protocol, assignment, cell["result"])
            require(all(name in cell["artifacts"] for name in ("result", "claim", "completion"))
                    and isinstance(cell["validation"], dict), "Complete cell lacks provenance/derived V2 validation")
        else:
            require(cell["result"] is None and cell.get("validation") is None,
                    "Incomplete assignment must not acquire a scientific outcome or fabricated validation")
        if index < retained:
            require(cell["status"] == COMPLETE and cell["artifacts"]["result"]["sha256"] == PRESERVED_SHAS[index]
                    and cell["result"]["success"] is True, "Previously completed result was replaced or changed")
        elif cell["status"] != UNSTARTED:
            event = cell.get("worker_exit")
            require(isinstance(event, dict) and type(event.get("returncode")) is int
                    and "claim" in cell["artifacts"] and "worker_exit" in cell["artifacts"], "Attempted worker lacks claim/exit provenance")
            if cell["status"] != COMPLETE:
                require("missing" in cell["artifacts"] and bool(cell.get("technical_reason")), "Missingness lacks explicit evidence")
                require(cell["status"] == (NATIVE_MISSING if legacy.recovery.native_returncode(event["returncode"]) else OTHER_MISSING),
                        "Native/other technical missing classification changed")
        elif cell["artifacts"]:
            require(cell.get("preclaim_worker_attempt") is True and cell["worker_exit"]["claim_exists"] is False
                    and not (set(cell["artifacts"]) & {"claim", "completion", "result", "predictions", "missing"}),
                    "Unstarted cell contains scientific execution evidence")
    unstarted_seen = False
    for cell in cells[retained:]:
        if cell["status"] == UNSTARTED:
            unstarted_seen = True
        else:
            require(not unstarted_seen, "Attempted cells do not form the original ordered queue prefix")
    counts = {status: sum(cell["status"] == status for cell in cells) for status in STATUSES}
    native_events = sum(legacy.recovery.native_returncode(cell["worker_exit"]["returncode"])
                        for cell in cells[retained:] if cell.get("worker_exit") is not None)
    require(terminal["assigned_total"] == len(keys) and terminal["counts"] == counts
            and terminal["native_termination_count"] == native_events
            and terminal["status"] in ("QUEUE_EXHAUSTED", "PROSPECTIVE_STOP")
            and terminal["no_rerun_or_replacement"] is True and terminal["no_further_execution_authorized"] is True,
            "Terminal record disagrees with assigned-population accounting")
    require(terminal["status"] != "QUEUE_EXHAUSTED" or counts[UNSTARTED] == 0, "Queue exhaustion leaves unstarted cells")
    require(terminal["status"] != "PROSPECTIVE_STOP" or bool(terminal["reason"]), "Stop reason missing")
    raw_findings, canonical_findings = [], []
    for cell in cells:
        if cell["status"] != COMPLETE:
            continue
        for label, check in cell["result"]["matched_isolation"].items():
            if check["passed"] is False:
                raw_findings.append({"cell_id": cell["cell_id"], "comparison": label, "recorded_check": copy.deepcopy(check)})
        if cell["validation"]["passed"] is not True:
            canonical_findings.append({"cell_id": cell["cell_id"], "validation": cell["validation"]})
    observed = [cell["result"] for cell in cells if cell["status"] == COMPLETE]
    categories = Counter(row["failure_category"] for row in observed)
    variants = {}
    for variant in legacy.frozen.runner.variants():
        members = [cell for cell in cells if cell["variant"] == variant]
        complete = [cell["result"] for cell in members if cell["status"] == COMPLETE]
        variants[variant] = {"assigned": len(members), "completed_observed": len(complete),
                             "status_counts": {status: sum(c["status"] == status for c in members) for status in STATUSES},
                             "observed_successes": sum(row["success"] for row in complete),
                             "observed_gate_rejections": sum(row["gate_rejection"] is not None for row in complete),
                             "observed_physical_failures": sum(row["failure_category"] == "physical_controller_failure" for row in complete),
                             "observed_first_rejected_boundary_counts": {
                                 str(phase): sum(row["gate_rejection"] is not None and row["gate_rejection"]["expected_phase"] == phase for row in complete)
                                 for phase in range(1, 7)},
                             "success_rate": None, "wilson95": None}
    eligible = mode == "study" and counts[COMPLETE] == 480 and not canonical_findings
    return {"mode": mode, "assigned_total": len(keys), "retained_completed": retained,
            "resumed_completed": counts[COMPLETE] - retained, "status_counts": counts,
            "new_native_termination_events": native_events,
            "successes": categories["success"], "scientific_physical_failures": categories["physical_controller_failure"],
            "gate_rejections": categories["vla_gate_failure"], "mixed_other_failure_category_count": categories["mixed_other"],
            "raw_recorded_isolation_findings": raw_findings, "v2_canonical_integrity_findings": canonical_findings,
            "frozen_complete_analysis_eligible": eligible, "variants": variants,
            "cells": copy.deepcopy(cells), "terminal": copy.deepcopy(terminal), "no_further_execution_authorized": True}


def scientific_analysis(protocol, accounting, offline, provenance):
    require(accounting["mode"] == "study", "Commissioning must never invoke the480-cell numerical analysis")
    if accounting["frozen_complete_analysis_eligible"]:
        rows, projections = analysis_view(accounting["cells"])
        analysis, publication = legacy.frozen.analyze_rows(protocol, rows, offline, provenance)
        return analysis, publication, rows, projections
    analysis = {"schema_version": "mise.research.contrast-recovery-v2-counts-only.v1", "status": "FROZEN_ANALYSIS_WITHHELD",
                "study_id": protocol["study_id"], "assigned_total": 480, "status_counts": accounting["status_counts"],
                "variants": accounting["variants"], "provenance": provenance, "withheld_reason": WITHHELD,
                "primary_comparisons": [{"model_seed": model, "reference": "clean", "candidate": condition,
                                         "n_assigned_pairs": 30, "estimate": None, "confidence_interval": None,
                                         "exact_mcnemar_p": None, "holm_adjusted_p": None}
                                        for model in legacy.frozen.MODELS for condition in ("moderate", "strong")],
                "finite_panel_descriptive": None, "offline_strong_to_closed_loop_join": None,
                "available_case_estimator_performed": False, "technical_missing_outcomes_imputed": False}
    publication = {"schema_version": "mise.research.contrast-recovery-v2-counts-publication.v1",
                   "status": "FROZEN_ANALYSIS_WITHHELD", "provenance": provenance,
                   "variant_count_tables": accounting["variants"], "assigned_total": 480,
                   "assigned_cell_observations": [{
                       "cell_id": cell["cell_id"], "seed": cell["seed"], "variant": cell["variant"], "status": cell["status"],
                       "raw_result": cell["artifacts"].get("result"),
                       "observed_success": cell["result"]["success"] if cell["result"] is not None else None,
                       "observed_failure_category": cell["result"]["failure_category"] if cell["result"] is not None else None,
                       "first_rejection": {key: cell["result"]["gate_rejection"][key] for key in ("expected_phase", "predicted_phase", "legal_set")}
                           if cell["result"] is not None and cell["result"]["gate_rejection"] is not None else None,
                       "observed_authorizations": [{key: decision[key] for key in ("expected_phase", "predicted_phase", "legal_set", "accepted", "acceptance_reason", "rejection_reason")}
                                                   for decision in cell["result"]["decisions"]] if cell["result"] is not None else None,
                       "unreached_boundaries": "UNOBSERVED; no future prediction or failure is imputed"}
                       for cell in accounting["cells"]]}
    return analysis, publication, None, []


def _result_path(protocol, settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) == PRESERVED[0]:
        return legacy.frozen.runner.paths_for(protocol, seed, variant)[0]
    if settings["_mode"] == "study" and (seed, variant) == PRESERVED[1]:
        return ROOT / legacy.NAMESPACE / "episodes" / f"seed_{seed}_{variant}.json"
    return runner_module().paths_for(settings, seed, variant)["episodes"]


def _decode_raw_snapshot(snapshot):
    """Verify typed audit values without importing or executing recorded types."""
    name = snapshot["type"]
    if name == "builtins.dict":
        require(set(snapshot) == {"type", "items"} and all(type(key) is str for key, _ in snapshot["items"]), "Malformed typed mapping audit")
        keys = [key for key, _ in snapshot["items"]]
        require(len(set(keys)) == len(keys), "Duplicate typed mapping audit key")
        return {key: _decode_raw_snapshot(value) for key, value in snapshot["items"]}
    if name in ("builtins.list", "builtins.tuple"):
        require(set(snapshot) == {"type", "items"}, "Malformed typed sequence audit")
        values = [_decode_raw_snapshot(value) for value in snapshot["items"]]
        return tuple(values) if name == "builtins.tuple" else values
    scalar_types = {"builtins.bool": bool, "builtins.int": int, "builtins.float": float,
                    "builtins.str": str, "builtins.NoneType": type(None)}
    require(set(snapshot) == {"type", "value"}, "Malformed typed scalar audit")
    value = snapshot["value"]
    if name in scalar_types:
        require(type(value) is scalar_types[name], "Typed scalar audit changes JSON scalar type")
    else:
        # The frozen helper permits only numpy scalars with native JSON .item()
        # values. No class is imported or instantiated from the recorded name.
        require(name.startswith("numpy.") and type(value) in (bool, int, float, str, type(None)), "Unsupported recorded audit type")
    canonical.canonicalize(value)
    return value


def _has_runtime_tuple(snapshot):
    if snapshot["type"] == "builtins.tuple":
        return True
    if snapshot["type"] == "builtins.dict":
        return any(_has_runtime_tuple(value) for _, value in snapshot["items"])
    if snapshot["type"] == "builtins.list":
        return any(_has_runtime_tuple(value) for value in snapshot["items"])
    return False


def validate_recorded_metadata_audit(recorded, reference, row):
    left, right = runner_module().comparison_operands(reference, row)
    expected = canonical.compare_metadata(left, right)
    for key in ("passed", "canonical_left", "canonical_right", "normalization", "no_numeric_tolerance"):
        require(recorded[key] == expected[key], f"Canonical comparison audit changed: {key}")
    for side in ("left", "right"):
        decoded = _decode_raw_snapshot(recorded[f"raw_{side}"])
        require(canonical.canonical_json(canonical.canonicalize(decoded)) == recorded[f"canonical_{side}"],
                "Worker raw typed operand does not reproduce its archived canonical operand")
    return {"worker_raw_operands_preserved": True, "parent_canonical_operands_match": True,
            "runtime_tuple_observed_in_worker_right": _has_runtime_tuple(recorded["raw_right"]),
            "json_list_reference_observed_in_worker_left": not _has_runtime_tuple(recorded["raw_left"]),
            "comparison_passed": expected["passed"]}


def derive_validation(protocol, settings, row, inventory):
    """Derive new V2 checks while retaining every historical/raw comparison."""
    runner = runner_module()
    identity = {"path": str(legacy.frozen.runner.PROTOCOL.relative_to(ROOT)), "sha256": legacy.recovery.ORIGINAL_SHA}
    asserted = {**identity, "bytes": (ROOT / identity["path"]).stat().st_size}
    protocol_audit = canonical.compare_protocol_references(asserted, identity, root=ROOT)
    historical = settings["_mode"] == "study" and (row["seed"], row["variant"]) in PRESERVED
    recorded = row.get("v2_comparison_validation")
    if not historical:
        require(isinstance(recorded, dict) and recorded["historical_results_unchanged"] is True,
                "New cell lacks its worker V2 comparison evidence")
        observed_protocol = canonical.compare_protocol_references(recorded["protocol_identity"]["raw_left"],
                                                                  recorded["protocol_identity"]["raw_right"], root=ROOT)
        require(observed_protocol == recorded["protocol_identity"] and observed_protocol["passed"] is True,
                "Worker protocol identity/independent size audit changed")
        require(observed_protocol["left"]["identity"] == identity == observed_protocol["right"]["identity"]
                and observed_protocol["left"]["bytes_assertion_supplied"] is True
                and observed_protocol["right"]["bytes_assertion_supplied"] is False,
                "The exact bytes-present versus bytes-absent protocol boundary was not exercised")
    model = row["model_seed"]
    requested = {"shared_ungated": "ungated"} if model is not None else {}
    if model is not None and row["severity"] != "clean":
        requested["same_model_clean"] = f"model_{model}_clean"
    derived, audits, unavailable, references = {}, {}, [], {}
    for label, variant in requested.items():
        reference = runner.read_complete(protocol, settings, row["seed"], variant)
        if reference is None:
            status = runner.classify_cell(protocol, settings, row["seed"], variant)
            require(status in (NATIVE_MISSING, OTHER_MISSING), "Reference is neither completed nor explicitly technical missing")
            unavailable.append({"reference": label, "cell_id": f"seed_{row['seed']}_{variant}", "status": status})
            continue
        reference_ref = legacy._reference(ROOT, _result_path(protocol, settings, row["seed"], variant), inventory)
        references[label] = reference
        first, second = runner.isolation_view(reference), runner.isolation_view(row)
        check = legacy.frozen._isolation_pair(first, second)
        left, right = runner.comparison_operands(reference, row)
        audit = canonical.compare_metadata(left, right)
        require(check["passed"] == audit["passed"], "Canonical operand extraction diverges from frozen comparison fields")
        worker_audit = None
        if not historical:
            worker = recorded["matched_references"][label]
            require(canonical.protocol_identity(worker["reference"], root=ROOT)
                    == {key: reference_ref[key] for key in ("path", "sha256")}
                    and worker["isolation"] == check, "Worker reference hash or frozen isolation result changed")
            worker_audit = validate_recorded_metadata_audit(worker["comparison"], reference, row)
        derived[label] = check
        audits[label] = {"reference": reference_ref, "derived_comparison": audit, "isolation": check,
                         "worker_audit_validation": worker_audit,
                         "worker_comparison_preserved": copy.deepcopy(recorded["matched_references"][label]["comparison"]) if not historical else None}
    if model is not None and row["gate_rejection"] is None and "shared_ungated" in references:
        keys = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps", "recovery_attempts",
                "simulation_seconds", "success", "independent_full_task_success")
        mismatches = [key for key in keys if canonical.canonicalize(row[key]) != canonical.canonicalize(references["shared_ungated"][key])]
        derived["shared_ungated_complete_execution"] = {"passed": not mismatches, "mismatched_fields": mismatches}
        if not historical:
            first_values = {key: references["shared_ungated"][key] for key in keys}
            second_values = {key: row[key] for key in keys}
            expected = canonical.compare_metadata(first_values, second_values)
            saved = recorded["complete_execution"]
            for key in ("passed", "canonical_left", "canonical_right", "normalization", "no_numeric_tolerance"):
                require(saved[key] == expected[key], "Complete execution comparison audit changed")
            for side in ("left", "right"):
                require(canonical.canonical_json(canonical.canonicalize(_decode_raw_snapshot(saved[f"raw_{side}"])))
                        == saved[f"canonical_{side}"], "Complete execution typed operand changed")
    elif not historical:
        require("complete_execution" not in recorded, "Unexpected complete-execution audit without an eligible reference")
    if not historical:
        require(set(recorded["matched_references"]) == set(audits)
                and row["matched_isolation"] == derived and row["matched_reference_unavailable"] == unavailable,
                "New raw result omitted/changed canonical checks or unavailable-reference accounting")
    elif (row["seed"], row["variant"]) == PRESERVED[1]:
        require(row["matched_isolation"]["shared_ungated"]["passed"] is False
                and row["matched_isolation"]["shared_ungated"]["initial_environment_mismatches"] == ["randomization"],
                "Historical V1 failed isolation flag was changed")
    return {"schema_version": "mise.research.contrast-v2-parent-comparison-validation.v1",
            "cell_id": f"seed_{row['seed']}_{row['variant']}", "historical_raw_record": historical,
            "protocol_identity": protocol_audit, "matched_references": audits,
            "derived_matched_isolation": derived, "unavailable_references": unavailable,
            "raw_recorded_matched_isolation": copy.deepcopy(row["matched_isolation"]),
            "raw_record_modified": False,
            "passed": all(check["passed"] for check in derived.values())
                      and row["runner_exception"] is None and row["direct_object_write"] is False
                      and row["isolation"]["all_gate_raw_inputs_unchanged"] is True
                      and row["isolation"]["all_gate_inputs_disjoint"] is True}


def _validate_claim(assignment, settings, claim, launch, ready, refs):
    authority = runner_module()._authority(settings)
    require(all(claim[key] == assignment[key] for key in ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint"))
            and type(claim["seed"]) is int, "Claim identity/model/condition/checkpoint changed")
    require(claim["recovery_authority"] == authority and claim["parent_commit"] == authority["parent_commit"]
            and claim["protocol_sha256"] == legacy.recovery.ORIGINAL_SHA
            and claim["amendment_sha256"] == settings.get("_amendment_sha256")
            and bool(claim["start_timestamp"]), "Claim authority changed")
    require(type(claim["worker_pid"]) is int and claim["worker_pid"] > 0 and ready["worker_pid"] == claim["worker_pid"]
            and ready["cell_id"] == assignment["cell_id"]
            and ready["launch_sha256"] == refs["launch"]["sha256"] == claim["launch_sha256"], "READY/claim/launch provenance changed")


def _read_new_cell(protocol, settings, seed, variant, inventory):
    runner = runner_module()
    assignment = assignment_registry(protocol, [(seed, variant)])[0]
    paths = runner.paths_for(settings, seed, variant)
    status = runner.classify_cell(protocol, settings, seed, variant)
    labels = {"episodes": "result", "claims": "claim", "completed": "completion", "predictions": "predictions",
              "ready": "ready", "launches": "launch", "worker_exits": "worker_exit", "missing": "missing",
              "child_telemetry": "child_telemetry", "errors": "error", "log": "log", "comparison_failure": "comparison_failure"}
    refs, documents, parse_errors = {}, {}, {}
    for key, label in labels.items():
        if not paths[key].exists():
            continue
        refs[label] = legacy._reference(ROOT, paths[key], inventory)
        if label in ("predictions", "log"):
            continue
        try:
            documents[label] = json.loads(paths[key].read_text())
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            optional = label in ("error", "child_telemetry") or (label == "claim" and status == OTHER_MISSING) or (
                status != COMPLETE and label in ("result", "completion", "ready", "comparison_failure"))
            require(optional, "Malformed required V2 provenance JSON")
            parse_errors[label] = {"path": refs[label]["path"], "error_type": type(error).__name__,
                                   "status": "PRESERVED_UNPARSEABLE_PARTIAL_BYTES"}
    cell = {"cell_id": assignment["cell_id"], "seed": seed, "variant": variant, "status": status, "result": None,
            "artifacts": refs, "worker_exit": None, "validation": None, "technical_reason": None,
            "partial_json_parse_errors": parse_errors, "preclaim_worker_attempt": False}
    if not refs:
        require(status == UNSTARTED, "Claimed cell has no execution evidence")
        return cell
    require("worker_exit" in documents and "launch" in documents and "log" in refs, "Every launched worker needs durable exit/launch/log evidence")
    event, launch, claim = documents["worker_exit"], documents["launch"], documents.get("claim")
    authority = runner._authority(settings)
    require(launch["seed"] == seed and launch["variant"] == variant and launch["mode"] == settings["_mode"]
            and launch["parent_commit"] == authority["parent_commit"] and launch["outputs"] == settings["outputs"]
            and launch["amendment_path"] == settings.get("_amendment_path")
            and launch["manifest_path"] == settings.get("_manifest_path"), "Launch scope/authority/output routing changed")
    partial_claim = "claim" in parse_errors
    if claim is not None:
        require("ready" in documents, "Claim lacks READY evidence")
        _validate_claim(assignment, settings, claim, launch, documents["ready"], refs)
    elif partial_claim:
        cell["partial_claim_provenance"] = legacy._validate_partial_claim(assignment, event, status, documents, refs)
    else:
        require(status == UNSTARTED, "Claimed outcome lacks a durable claim")
    legacy._validate_exit(assignment, event, status, claim, documents, refs, partial_claim=partial_claim)
    cell.update(worker_exit=event, preclaim_worker_attempt="claim" not in refs)
    if status == COMPLETE:
        row = runner.read_complete(protocol, settings, seed, variant)
        legacy._validate_complete_row(protocol, assignment, row)
        payload, marker = documents["result"], documents["completion"]
        require(payload["classification"] == ("STUDY" if settings["_mode"] == "study" else "NON_STUDY_DIAGNOSTIC")
                and payload["recovery_authority"] == authority
                and payload["authority"]["execution_commit"] == authority["parent_commit"], "Result execution scope changed")
        require(marker["worker_pid"] == claim["worker_pid"] and marker["seed"] == seed and marker["variant"] == variant
                and marker["environment_closed_before_result_publication"] is True
                and "missing" not in documents and "comparison_failure" not in refs and event["completion_validation_error"] is None,
                "Completed lifecycle/validation mismatch")
        require(row["model_call_start_index_in_worker"] == (0 if row["model_seed"] is not None else None), "One-cell worker inherited earlier calls")
        require("predictions" in refs, "Complete worker lacks its durable prediction journal")
        cell["result"] = row
        cell["validation"] = derive_validation(protocol, settings, row, inventory)
    elif status in (NATIVE_MISSING, OTHER_MISSING):
        missing = documents["missing"]
        require(missing["scientific_success"] is None and missing["gate_rejection"] is None
                and missing["retained_partial_result"] == (refs["result"]["path"] if "result" in refs else None)
                and missing["prediction_journal"] == (refs["predictions"]["path"] if "predictions" in refs else None)
                and missing["prediction_journal_sha256"] == (refs["predictions"]["sha256"] if "predictions" in refs else None),
                "Missingness acquired an outcome or lost raw partial evidence")
        cell["technical_reason"] = f"{status}; returncode={event['returncode']}; cause not inferred"
    if "predictions" in refs:
        cell["journal_audit"] = legacy.journal_audit(paths["predictions"], cell["cell_id"], complete=status == COMPLETE)
        if status == COMPLETE:
            require([entry["decision"] for entry in cell["journal_audit"]["decoded_records"]] == cell["result"]["decisions"],
                    "Completed predictions differ from raw journal")
    return cell


def _parent_report(cell):
    return {"schema_version": "mise.research.vla-contrast-v2-parent-cell.v1", "cell_id": cell["cell_id"],
            "status": cell["status"], "passed": cell["validation"]["passed"] if cell["status"] == COMPLETE else True,
            "scientific_endpoint_available": cell["status"] == COMPLETE, "validation": cell["validation"],
            "artifacts": cell["artifacts"], "partial_json_parse_errors": cell.get("partial_json_parse_errors", {}),
            "partial_claim_provenance": cell.get("partial_claim_provenance"),
            "raw_evidence_retained": True, "no_rerun": True,
            "scope": "Same V2 provenance/comparison validation for commissioning and study; no endpoint inferred for missing/unstarted cells."}


def validate_parent_cell(protocol, settings, seed, variant):
    allowed = legacy.frozen.runner.schedule()[2:] if settings["_mode"] == "study" else commission_keys()
    require((seed, variant) in allowed, "Parent validation is outside the prospective new-cell population")
    inventory = {}
    cell = _read_new_cell(protocol, settings, seed, variant, inventory)
    require(bool(cell["artifacts"]), "Per-worker parent validation requires an actual operational launch record")
    for ref in inventory.values():
        require(legacy.recovery.sha(ROOT / ref["path"]) == ref["sha256"], "Input changed during parent validation")
    return _parent_report(cell)


def _read_retained_cell(protocol, settings, record, inventory):
    runner = runner_module()
    seed, variant = record["seed"], record["variant"]
    aliases = {"prediction_journal": "predictions"}
    provenance_labels = {"result", "claim", "completion", "launch", "prediction_journal", "worker_exit",
                         "child_telemetry", "log", "historical_terminal"}
    refs, documents = {}, {}
    for name, reference in record.items():
        # Checkpoint entries are immutable model dependencies, verified by the
        # runner's frozen-source guard, not JSON execution documents.
        if name not in provenance_labels:
            continue
        if not isinstance(reference, dict) or "path" not in reference or "sha256" not in reference:
            continue
        canonical.protocol_identity(reference, root=ROOT)
        ref = legacy._reference(ROOT, ROOT / reference["path"], inventory)
        label = aliases.get(name, name)
        refs[label] = ref
        if label not in ("predictions", "log"):
            documents[label] = json.loads((ROOT / reference["path"]).read_text())
    row = runner.read_complete(protocol, settings, seed, variant)
    assignment = assignment_registry(protocol, [(seed, variant)])[0]
    legacy._validate_complete_row(protocol, assignment, row)
    cell = {"cell_id": assignment["cell_id"], "seed": seed, "variant": variant, "status": COMPLETE,
            "result": row, "artifacts": refs, "worker_exit": documents.get("worker_exit"),
            "technical_reason": None, "retained_pre_v2": True,
            "validation": derive_validation(protocol, settings, row, inventory)}
    if (seed, variant) == PRESERVED[1]:
        require(row["matched_isolation"] == record["historical_matched_isolation"], "Historical failed comparison record changed")
        require("predictions" in refs and "worker_exit" in refs, "Retained V1 result lacks journal/telemetry provenance")
        journal = legacy.journal_audit(ROOT / refs["predictions"]["path"], cell["cell_id"], complete=True)
        require([entry["decision"] for entry in journal["decoded_records"]] == row["decisions"], "Retained V1 journal changed")
        cell["journal_audit"] = journal
    return cell


def _verify_execution_authority(settings, terminal):
    authority = terminal["recovery_authority"]
    expected = runner_module()._authority(settings)
    commit = authority["parent_commit"]
    require(isinstance(commit, str) and len(commit) == 40 and all(c in "0123456789abcdef" for c in commit), "Missing exact V2 execution commit")
    expected["parent_commit"] = commit
    require(authority == expected, "Terminal V2 execution authority changed")
    settings = copy.deepcopy(settings)
    settings["_authority"]["execution_commit"] = commit
    if settings["_mode"] == "study":
        subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=ROOT, check=True)
        refs = {**settings["implementation_sha256"], settings["_amendment_path"]: settings["_amendment_sha256"],
                settings["queue"]["path"]: settings["queue"]["sha256"],
                settings["prior_amendment"]["path"]: settings["prior_amendment"]["sha256"]}
        commission = settings["diagnostic_commissioning"]
        refs.update({commission[f"{label}_path"]: commission[f"{label}_sha256"]
                     for label in ("manifest", "summary", "parent_reconciliation")})
        for path, digest in refs.items():
            blob = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)
            require(hashlib.sha256(blob).hexdigest() == digest, "V2 execution commit lacks an exact prospective binding")
    return settings


def _validate_stop(cells, terminal, settings):
    retained = 2 if settings["_mode"] == "study" else 0
    native_count, reason = 0, None
    for cell in cells[retained:]:
        event = cell.get("worker_exit")
        if event is None:
            continue
        require(reason is None, "Worker launched after a prospective V2 systemic stop")
        native_count += int(event["native_termination"])
        reason = legacy.recovery.stop_reason(event, cell["result"], native_count, settings["systemic_stop"]["maximum_native_missing"])
        if cell.get("saved_parent_validation", {}).get("passed") is False:
            reason = reason or "v2_parent_reconciliation_mismatch"
    require(terminal["native_termination_count"] == native_count, "V2 native-event count includes earlier history or omits a new event")
    if reason:
        require(terminal["status"] == "PROSPECTIVE_STOP" and terminal["reason"] == reason, "V2 stop trigger/terminal mismatch")
    else:
        require(terminal["status"] == "QUEUE_EXHAUSTED", "V2 stop lacks its prospective recorded trigger")


def load_population(protocol, settings):
    """Identical final parent traversal for commissioning and study populations."""
    runner = runner_module()
    inventory = {}
    namespace = ROOT / settings["outputs"]["namespace"]
    terminal, terminal_ref = legacy._document(ROOT, namespace / "terminal.json", inventory)
    settings = _verify_execution_authority(settings, terminal)
    mode = settings["_mode"]
    identity = {"path": str(legacy.frozen.runner.PROTOCOL.relative_to(ROOT)), "sha256": legacy.recovery.ORIGINAL_SHA}
    protocol_audits = [canonical.compare_protocol_references(settings["original_protocol"], identity, root=ROOT)]
    queue, queue_ref = None, None
    if mode == "study":
        queue, queue_ref = legacy._bound_document(ROOT, settings["queue"], inventory)
        assigned = validate_queue(protocol, queue)
        protocol_audits.append(canonical.compare_protocol_references(queue["original_protocol"], settings["original_protocol"], root=ROOT))
    else:
        keys = [(row["seed"], row["variant"]) for row in settings["commission_cells"]]
        require(keys == commission_keys(), "Commissioning is not exact992001/full16 and992002/first4")
        assigned = assignment_registry(protocol, keys)
    require(all(audit["passed"] for audit in protocol_audits), "Canonical protocol identity differs")
    retained = 2 if mode == "study" else 0
    new_assignments = assigned[retained:]
    first_paths = runner.paths_for(settings, assigned[0]["seed"], assigned[0]["variant"])
    for kind, template in first_paths.items():
        allowed = {runner.paths_for(settings, row["seed"], row["variant"])[kind] for row in new_assignments}
        if template.parent.exists():
            for path in template.parent.iterdir():
                require(path.is_file() and not path.is_symlink() and path in allowed, "Unassigned/duplicate/preserved-cell artifact in V2 namespace")
    cells = []
    for index, assignment in enumerate(assigned):
        seed, variant = assignment["seed"], assignment["variant"]
        if index < retained:
            cell = _read_retained_cell(protocol, settings, queue["completed_cells"][index], inventory)
        else:
            if mode == "study":
                require(not any(path.exists() for path in legacy.frozen.runner.paths_for(protocol, seed, variant)), "New cell executed in original immutable namespace")
                for directory in ("episodes", "claims", "completed"):
                    require(not (ROOT / legacy.NAMESPACE / directory / f"seed_{seed}_{variant}.json").exists(), "New cell executed in immutable V1 namespace")
            cell = _read_new_cell(protocol, settings, seed, variant, inventory)
            parent_path = runner.paths_for(settings, seed, variant)["parent_validation"]
            if cell["artifacts"]:
                require(parent_path.is_file(), "Launched V2 worker lacks its durable same-path parent validation")
                saved, parent_ref = legacy._document(ROOT, parent_path, inventory)
                if "traceback" in saved:
                    require(saved["passed"] is False and saved["cell_id"] == cell["cell_id"]
                            and saved["raw_evidence_retained"] is True and saved["no_rerun"] is True,
                            "Invalid parent validation-error record")
                else:
                    require(saved == _parent_report(cell), "Durable parent validation differs from final same-path validation")
                cell["saved_parent_validation"] = saved
                cell["parent_validation_reference"] = parent_ref
            else:
                require(not parent_path.exists(), "Unstarted/unlaunched cell has a fabricated parent validation")
        cells.append(cell)
    accounting = account_population(protocol, settings, cells, terminal)
    _validate_stop(cells, terminal, settings)
    if any(cell.get("saved_parent_validation", {}).get("passed") is False for cell in cells[retained:]):
        accounting["frozen_complete_analysis_eligible"] = False
    visual_root = ROOT / settings["outputs"]["visualization"]
    if visual_root.exists():
        for path in sorted(visual_root.rglob("*")):
            require(not path.is_symlink(), "Symlink in V2 native image evidence")
            if path.is_file():
                legacy._reference(ROOT, path, inventory)
    for ref in inventory.values():
        require(legacy.recovery.sha(ROOT / ref["path"]) == ref["sha256"], "Input changed during V2 reconciliation")
    provenance = {"original_protocol": settings["original_protocol"], "protocol_identity_audits": protocol_audits,
                  "queue": queue_ref, "terminal": terminal_ref, "recovery_authority": terminal["recovery_authority"],
                  "operational_authority": {"path": settings.get("_amendment_path", settings.get("_manifest_path")),
                                            "sha256": settings.get("_amendment_sha256", settings.get("_manifest_sha256"))},
                  "implementation_sha256": settings["implementation_sha256"], "input_inventory": list(inventory.values()),
                  "historical_raw_records_modified": False, "numerical_analysis_functions_modified": False,
                  "native_crash_root_cause": "UNKNOWN; representation corrections do not explain the earlier SIGSEGV",
                  "resource_timing_scope": "operational one-cell lifecycle only, not deployment-performance comparison"}
    return settings, accounting, provenance


def validate_commissioning(protocol, settings, cells):
    require(settings["_mode"] == "commission" and list(cells) == commission_keys(), "Wrong non-study commissioning population")
    _, accounting, provenance = load_population(protocol, settings)
    records = accounting["cells"]
    clean = sum(cell["status"] == COMPLETE and cell["worker_exit"]["returncode"] == 0
                and cell["worker_exit"]["process_cleanup_verified"] for cell in records)
    worker_audits = [audit["worker_audit_validation"] for cell in records if cell["validation"] is not None
                    for audit in cell["validation"]["matched_references"].values()]
    exact_boundaries = sum(audit["runtime_tuple_observed_in_worker_right"] and audit["json_list_reference_observed_in_worker_left"]
                           and audit["parent_canonical_operands_match"] for audit in worker_audits)
    passed = clean == 20 and accounting["status_counts"][COMPLETE] == 20 and not accounting["v2_canonical_integrity_findings"]
    passed = passed and exact_boundaries == 30 and accounting["terminal"]["status"] == "QUEUE_EXHAUSTED"
    passed = passed and all(cell.get("saved_parent_validation", {}).get("passed") is True for cell in records)
    return {"schema_version": "mise.research.contrast-v2-full-path-commissioning.v1", "classification": "NON_STUDY_DIAGNOSTIC",
            "passed": passed, "assigned_workers": 20, "clean_worker_exits": clean, "status_counts": accounting["status_counts"],
            "recovery_authority": accounting["terminal"]["recovery_authority"],
            "manifest_sha256": settings["_manifest_sha256"], "output_namespace": settings["outputs"]["namespace"],
            "registered_cells": [{"seed": seed, "variant": variant} for seed, variant in commission_keys()],
            "exact_json_list_vs_runtime_tuple_comparisons_verified": exact_boundaries,
            "protocol_bytes_present_vs_absent_audits_verified": sum(cell["validation"] is not None for cell in records),
            "same_parent_cell_validator_as_study": True, "same_final_population_loader_as_study": True,
            "scientific_outcome_or_class_accuracy_required": False, "numerical_study_analysis_performed": False,
            "provenance": provenance,
            "parent_validation_records": [cell.get("parent_validation_reference") for cell in records if cell.get("parent_validation_reference")],
            "no_study_execution_authorized_by_this_report": True}


def reconcile(amendment_path=None, *, validate_only=False):
    runner = runner_module()
    settings = runner.read_amendment(amendment_path or ROOT / AMENDMENT, require_remote=True)
    require(settings["outputs"]["namespace"] == NAMESPACE, "Unexpected final V2 namespace")
    output_keys = ("study", "analysis", "publication_data", "reconciliation", "canonical_validation_records", "analysis_view")
    destinations = {key: legacy._path(ROOT, settings["outputs"][key]) for key in output_keys}
    require(len(set(destinations.values())) == len(destinations)
            and all(path.is_relative_to(ROOT / NAMESPACE) for path in destinations.values()),
            "V2 publication paths must be distinct new files within the versioned namespace")
    if not validate_only and any(path.exists() for path in destinations.values()):
        raise FileExistsError("Never overwrite a V1 or V2 publication artifact")
    protocol = legacy.frozen.runner.read_protocol(check_files=False)
    settings, accounting, provenance = load_population(protocol, settings)
    if validate_only:
        return {"status": "V2_ACCOUNTING_VALIDATED_NO_OUTPUTS_WRITTEN", "assigned_total": 480,
                "status_counts": accounting["status_counts"], "frozen_complete_analysis_eligible": accounting["frozen_complete_analysis_eligible"]}
    offline = None
    if accounting["frozen_complete_analysis_eligible"]:
        offline_inventory = {}
        offline, ref = legacy._bound_document(ROOT, protocol["offline_strong_reference"], offline_inventory)
        provenance["offline_reference"] = ref
        provenance["input_inventory"].extend(offline_inventory.values())
    analysis, publication, rows, projections = scientific_analysis(protocol, accounting, offline, provenance)
    if accounting["frozen_complete_analysis_eligible"]:
        from vla_contrast_recovery_v2_visual_audit import validate_mixed_visualization
        roots = {variant: settings["outputs"]["visualization"] for variant in legacy.frozen.runner.variants() if variant != "ungated"}
        roots["model_42_clean"] = f"{legacy.NAMESPACE}/visualization/seed_12001"
        visual = validate_mixed_visualization(protocol, rows, ROOT, roots)
        analysis["visualization"] = publication["visualization"] = visual
    else:
        analysis["visualization"] = {"status": "COMPLETE_POPULATION_VALIDATION_WITHHELD", "future_boundary_images_imputed": False}
    compact_accounting = {key: value for key, value in accounting.items() if key != "cells"}
    analysis["v2_operational_accounting"] = compact_accounting
    view = {"schema_version": "mise.research.contrast-v2-derived-analysis-view.v1",
            "status": "USED_BY_UNCHANGED_FROZEN_ANALYSIS" if rows is not None else "WITHHELD",
            "raw_result_references": [cell["artifacts"]["result"] for cell in accounting["cells"] if cell["status"] == COMPLETE],
            "comparison_metadata_projections": projections, "all_other_fields_exactly_unchanged": True,
            "reconstruction": "Load raw rows in assigned order; apply only the explicitly listed matched_isolation substitutions to independent copies.",
            "analysis_view_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest() if rows is not None else None,
            "raw_historical_flags_rewritten": False, "provenance": provenance}
    validations = {"schema_version": "mise.research.contrast-v2-canonical-validation-index.v1", "provenance": provenance,
                   "retained_derived_validations": [{"raw_result": cell["artifacts"]["result"], "validation": cell["validation"]} for cell in accounting["cells"][:2]],
                   "new_parent_validation_records": [cell["parent_validation_reference"] for cell in accounting["cells"][2:] if "parent_validation_reference" in cell],
                   "raw_historical_flags_preserved": True, "canonical_integrity_findings": accounting["v2_canonical_integrity_findings"]}
    study = {"schema_version": "mise.research.contrast-recovered-study.v2", "study_id": protocol["study_id"],
             "population": protocol["population"], "variants": protocol["variants"], "accounting": compact_accounting,
             "provenance": provenance, "no_further_execution_authorized": True,
             "cells": [{key: value for key, value in cell.items() if key not in ("result", "validation", "saved_parent_validation", "journal_audit", "worker_exit")}
                       for cell in accounting["cells"]]}
    audit = {"schema_version": "mise.research.contrast-v2-reconciliation.v1", "assigned_total": 480,
             "status_counts": accounting["status_counts"], "terminal": accounting["terminal"],
             "scientific_analysis": "UNCHANGED_FROZEN_NUMERICAL_ANALYSIS_ON_DOCUMENTED_COMPARISON_VIEW" if rows is not None else "WITHHELD_COUNTS_ONLY",
             "historical_raw_isolation_findings": accounting["raw_recorded_isolation_findings"],
             "v2_canonical_integrity_findings": accounting["v2_canonical_integrity_findings"],
             "analysis_view_projection_count": len(projections), "provenance": provenance, "no_further_execution_authorized": True}
    values = {"study": study, "analysis": analysis, "publication_data": publication, "reconciliation": audit,
              "canonical_validation_records": validations, "analysis_view": view}
    for value in values.values():
        json.dumps(value, allow_nan=False)
    for key in output_keys:
        runner.dump_new(destinations[key], values[key])
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--validate-only", action="store_true")
    modes.add_argument("--reconcile", action="store_true")
    parser.add_argument("--amendment", type=Path)
    args = parser.parse_args()
    result = reconcile(args.amendment, validate_only=args.validate_only)
    print(json.dumps({key: result[key] for key in ("assigned_total", "status_counts") if key in result}
                     | {"scientific_analysis": result.get("scientific_analysis"), "no_execution_performed": True}))


if __name__ == "__main__":
    main()
