"""Operational Experiment B reconciliation; frozen scientific analysis is reused.

No simulator/model execution, missing-outcome imputation, replacement, or retry.
All 480 assignments survive every accounting outcome. A partly observed study
gets counts only, never an available-case substitute for the frozen estimand.
"""

from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import subprocess

import analyze_vla_five_checkpoint_contrast as frozen
import run_vla_five_checkpoint_contrast_recovery as recovery


NAMESPACE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v1"
AMENDMENT = "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v1.yaml"
PRESERVED_KEY = (12001, "ungated")
PRESERVED_RESULT_SHA256 = "7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d"
COMPLETE = "COMPLETE"
NATIVE_MISSING = "TECHNICAL_MISSING_NATIVE_RUNTIME"
OTHER_MISSING = "TECHNICAL_MISSING_OTHER"
UNSTARTED = "UNSTARTED"
STATUSES = (COMPLETE, NATIVE_MISSING, OTHER_MISSING, UNSTARTED)
WITHHELD_REASON = "Frozen complete480 analysis requires every assigned episode; no available-case estimator is authorized."


def require(condition, message):
    if not condition:
        raise ValueError(message)


def assignment_registry(protocol):
    """Mechanical representation of the original frozen schedule, not a new draw."""
    records = []
    for index, (seed, variant) in enumerate(frozen.runner.schedule()):
        settings = frozen.runner.variants()[variant]
        model = settings["model_seed"]
        checkpoint = copy.deepcopy(protocol["models"]["checkpoints"][model]) if model is not None else None
        records.append({"assignment_index": index, "cell_id": f"seed_{seed}_{variant}",
                        "seed": seed, "variant": variant, "model_seed": model,
                        "condition": settings["severity"], "severity": settings["severity"],
                        "checkpoint_sha256": checkpoint["sha256"] if checkpoint else None,
                        "checkpoint": checkpoint})
    return records


def validate_queue(protocol, queue):
    expected = assignment_registry(protocol)
    require(protocol["population"]["seeds"] == list(frozen.SEEDS)
            and protocol["models"]["training_seeds"] == list(frozen.MODELS)
            and protocol["variants"] == frozen.runner.variants(), "Original scientific assignment changed")
    require(queue["assigned_total"] == 480 and queue["completed_count"] == 1 and queue["remaining_count"] == 479,
            "Recovery queue changed assigned/completed/unstarted denominators")
    require(queue["assigned_cells"] == expected and queue["remaining_cells"] == expected[1:]
            and queue["cells"] == expected[1:], "Recovery queue differs from exact original479-cell suffix")
    require(len(queue["completed_cells"]) == 1, "Preserved control registry must contain exactly one cell")
    preserved = queue["completed_cells"][0]
    require(all(preserved[key] == value for key, value in expected[0].items()), "Preserved control identity changed")
    require(preserved["result"]["sha256"] == PRESERVED_RESULT_SHA256, "Preserved result hash changed")
    return expected


def _validate_complete_row(protocol, assignment, row):
    require(isinstance(row, dict), "Complete cell lacks a scientific result")
    frozen.runner.validate_row(row, assignment["seed"], assignment["variant"], protocol)
    parameter_view = {**protocol, "population": {**protocol["population"], "command": "Set the table."}}
    frozen.validate_episode(row, assignment["variant"], assignment["seed"], parameter_view)
    require(row["study_id"] == protocol["study_id"] and row["checkpoint_sha256"] == assignment["checkpoint_sha256"],
            "Scientific row study/checkpoint binding changed")
    require(row["execution_reached_mask"] == frozen.runner.execution_mask(row), "Reached execution mask changed")


def account_assigned_population(protocol, queue, cells, terminal):
    """Pure normalization/accounting; all source documents must be hash-verified.

    ``cells`` contains exactly480 normalized records: cell_id, seed, variant,
    status, result (frozen row or None), artifacts (hash references), worker_exit
    (new parent observation or None), technical_reason. Partial result bytes
    may be referenced in artifacts but must not be promoted to ``result``.
    """
    assigned = validate_queue(protocol, queue)
    expected = {row["cell_id"]: row for row in assigned}
    require(len(cells) == 480, "Every one of480 assigned cells must be represented")
    indexed = {}
    for cell in cells:
        cid = cell["cell_id"]
        require(cid in expected and cid not in indexed, "Duplicate or invented cell identity")
        assignment = expected[cid]
        require(type(cell["seed"]) is int and (cell["seed"], cell["variant"]) == (assignment["seed"], assignment["variant"]),
                "Cell identity disagrees with original assignment")
        require(cell["status"] in STATUSES, "Unknown recovery status")
        status, row, artifacts = cell["status"], cell["result"], cell["artifacts"]
        if status == COMPLETE:
            _validate_complete_row(protocol, assignment, row)
            require("result" in artifacts and "claim" in artifacts and "completion" in artifacts,
                    "Complete cell lacks its claim/result/completion provenance")
        else:
            require(row is None, "Technical missing/unstarted cell must not acquire a scientific outcome")
        if status == UNSTARTED:
            require(not (set(artifacts) & {"claim", "completion", "result", "predictions", "missing"}),
                    "Unstarted cell contains claimed/scientific execution evidence")
            if artifacts:
                require(cell.get("preclaim_worker_attempt") is True and cell.get("worker_exit", {}).get("claim_exists") is False,
                        "Preclaim operational failure requires explicit parent accounting")
        elif (cell["seed"], cell["variant"]) != PRESERVED_KEY:
            require("claim" in artifacts and "worker_exit" in artifacts, "Attempted cell lacks claim/parent exit evidence")
            event = cell.get("worker_exit")
            require(isinstance(event, dict) and type(event.get("returncode")) is int, "Attempted worker lacks literal exit code")
            if status != COMPLETE:
                require(bool(cell.get("technical_reason")) and "missing" in artifacts,
                        "Technical missing cell lacks an explicit reason/status artifact")
                require(status == (NATIVE_MISSING if recovery.native_returncode(event["returncode"]) else OTHER_MISSING),
                        "Technical classification disagrees with recorded worker termination")
        indexed[cid] = cell
    require(set(indexed) == set(expected), "Missing assigned cells")
    ordered = [indexed[assignment["cell_id"]] for assignment in assigned]
    first = ordered[0]
    require(first["status"] == COMPLETE and first["result"]["success"] is True
            and first["artifacts"]["result"]["sha256"] == PRESERVED_RESULT_SHA256,
            "Original successful control must remain final and unchanged")
    unstarted_seen = False
    for cell in ordered[1:]:
        if cell["status"] == UNSTARTED:
            unstarted_seen = True
        else:
            require(not unstarted_seen, "Attempted cells do not preserve the preregistered queue order")
    counts = {status: sum(cell["status"] == status for cell in ordered) for status in STATUSES}
    require(terminal["status"] in ("QUEUE_EXHAUSTED", "PROSPECTIVE_STOP")
            and terminal["assigned_total"] == 480 and terminal["counts"] == counts,
            "Parent terminal record disagrees with final assigned-population accounting")
    require(bool(terminal["at"]) and terminal["no_further_execution_authorized"] is True
            and terminal["no_rerun_or_replacement"] is True,
            "Final reconciliation requires an explicit parent stop record; it grants no execution authority")
    if terminal["status"] == "QUEUE_EXHAUSTED":
        require(counts[UNSTARTED] == 0, "Queue exhaustion cannot leave unstarted cells")
    else:
        require(bool(terminal["reason"]), "Prospective stop requires an explicit reason")
    native_events = sum(recovery.native_returncode(cell.get("worker_exit", {}).get("returncode", 0))
                        for cell in ordered[1:] if cell.get("worker_exit") is not None)
    require(terminal["native_termination_count"] == native_events,
            "Parent native-event count must include completed cells with later native exit")
    completed = [cell["result"] for cell in ordered if cell["status"] == COMPLETE]
    scientific = Counter(row["failure_category"] for row in completed)
    variants = {}
    for variant, settings in frozen.runner.variants().items():
        members = [cell for cell in ordered if cell["variant"] == variant]
        observed = [cell["result"] for cell in members if cell["status"] == COMPLETE]
        rejected = [row["gate_rejection"] for row in observed if row["gate_rejection"] is not None]
        variants[variant] = {
            **settings, "assigned": 30, "completed_observed": len(observed),
            "status_counts": {status: sum(cell["status"] == status for cell in members) for status in STATUSES},
            "observed_successes": sum(row["success"] for row in observed),
            "observed_physical_failures": sum(row["failure_category"] == "physical_controller_failure" for row in observed),
            "observed_gate_rejections": len(rejected),
            "observed_other_scientific_or_integrity_findings": sum(row["failure_category"] == "mixed_other" for row in observed),
            "observed_first_rejected_boundary_counts": {str(phase): sum(decision["expected_phase"] == phase for decision in rejected) for phase in range(1, 7)},
            "success_rate": None, "wilson95": None,
            "scope": "Counts only; assigned30 and observed completed are distinct denominators. No available-case rate.",
        }
    return {
        "assigned_total": 480, "original_completed_preserved": 1,
        "resumed_cells_attempted": 479 - counts[UNSTARTED], "resumed_cells_completed": counts[COMPLETE] - 1,
        "resumed_worker_launch_attempts_including_preclaim": sum(bool(cell["artifacts"].get("launch")) for cell in ordered[1:]),
        "resumed_worker_processes_launched": sum(cell.get("worker_exit", {}).get("worker_launched") is True
                                                 for cell in ordered[1:] if cell.get("worker_exit") is not None),
        "status_counts": counts, "successes": scientific["success"],
        "scientific_physical_failures": scientific["physical_controller_failure"],
        "gate_rejections": scientific["vla_gate_failure"],
        "other_scientific_or_integrity_findings": scientific["mixed_other"],
        "resumed_native_termination_events": native_events,
        "completed_rows_available": len(completed), "frozen_complete_analysis_eligible": counts[COMPLETE] == 480,
        "variants": variants, "cells": copy.deepcopy(ordered), "terminal": copy.deepcopy(terminal),
        "no_rerun_or_replacement": True, "no_further_execution_authorized": True,
    }


def frozen_analysis_or_withhold(protocol, accounting, offline_strong, provenance=None):
    """Delegate the unchanged complete-population estimator, or withhold it all."""
    if accounting["frozen_complete_analysis_eligible"]:
        rows = [cell["result"] for cell in accounting["cells"]]
        return frozen.analyze_rows(protocol, rows, offline_strong, provenance)
    comparisons = [{"comparison_id": f"model_{model}_{condition}_minus_clean", "model_seed": model,
                    "reference": "clean", "candidate": condition, "n_assigned_pairs": 30,
                    "estimate": None, "estimate_percentage_points": None, "confidence_interval": None,
                    "exact_mcnemar_p": None, "holm_adjusted_p": None, "withheld_reason": WITHHELD_REASON}
                   for model in frozen.MODELS for condition in ("moderate", "strong")]
    analysis = {
        "schema_version": "mise.research.five-checkpoint-contrast-recovery-incomplete-analysis.v1",
        "status": "PRIMARY_WITHHELD_INCOMPLETE_ASSIGNED_POPULATION", "study_id": protocol["study_id"],
        "provenance": provenance or {}, "assigned_total": 480,
        "status_counts": accounting["status_counts"], "variants": accounting["variants"],
        "primary_comparisons": comparisons, "finite_panel_descriptive": None,
        "shared_ungated_diagnostics": None, "offline_strong_to_closed_loop_join": None,
        "withheld_reason": WITHHELD_REASON, "available_case_estimator_performed": False,
        "technical_missing_outcomes_imputed": False, "no_further_execution_authorized": True,
    }
    publication = {"schema_version": "mise.research.five-checkpoint-contrast-recovery-counts.v1",
                   "status": analysis["status"], "study_id": protocol["study_id"],
                   "provenance": provenance or {}, "assigned_total": 480, "variant_count_tables": accounting["variants"],
                   "assigned_cells": [{"cell_id": cell["cell_id"], "seed": cell["seed"], "variant": cell["variant"],
                                       "status": cell["status"], "observed_success": cell["result"]["success"] if cell["result"] is not None else None,
                                       "technical_reason": cell.get("technical_reason")} for cell in accounting["cells"]],
                   "withheld_reason": WITHHELD_REASON}
    return analysis, publication


def validate_stop_policy(cells, terminal, maximum_native=2):
    """Check the prospective operational rule; never grant continuation authority."""
    native_count, reason = 0, None
    for cell in cells[1:]:
        event = cell.get("worker_exit")
        if event is None:
            continue
        require(reason is None, "Worker execution occurred after the prospective systemic stop")
        native_count += int(event["native_termination"])
        reason = recovery.stop_reason(event, cell["result"], native_count, maximum_native)
    require(terminal["native_termination_count"] == native_count, "Terminal native-event count changed")
    if reason is not None:
        require(terminal["status"] == "PROSPECTIVE_STOP" and terminal["reason"] == reason,
                "Prospective stop trigger and parent terminal record disagree")
    else:
        require(terminal["status"] == "QUEUE_EXHAUSTED", "Parent stop lacks a recorded prospective trigger")


def _path(root, relative):
    require(isinstance(relative, str) and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            "Artifact reference must be a repository-relative path")
    path = root / relative
    require(path.resolve().is_relative_to(root.resolve()) and not path.is_symlink(), "Artifact reference escapes repository")
    return path


def _reference(root, path, inventory):
    path = Path(path)
    relative = str(path.relative_to(root))
    _path(root, relative)
    require(path.is_file(), f"Required artifact missing: {relative}")
    result = {"path": relative, "sha256": recovery.sha(path), "bytes": path.stat().st_size}
    if relative in inventory:
        require(inventory[relative] == result, f"Artifact changed during reconciliation: {relative}")
    inventory[relative] = result
    return result


def _document(root, path, inventory):
    ref = _reference(root, path, inventory)
    return json.loads(Path(path).read_text()), ref


def _bound_document(root, reference, inventory):
    document, observed = _document(root, _path(root, reference["path"]), inventory)
    require(observed["sha256"] == reference["sha256"], "Bound artifact digest mismatch")
    return document, observed


def journal_audit(path, identity, *, complete):
    """Preserve every decodable record; a partial final write is explicit, unscored."""
    payload = Path(path).read_bytes()
    lines = payload.splitlines(keepends=True)
    records, malformed_tail = [], None
    for index, line in enumerate(lines):
        try:
            record = json.loads(line)
        except (json.JSONDecodeError, UnicodeDecodeError):
            require(not complete and index == len(lines) - 1,
                    "A complete journal or an interior prediction record is malformed")
            malformed_tail = {"line_index": index, "bytes": len(line), "sha256": hashlib.sha256(line).hexdigest()}
            continue
        require(record["cell_id"] == identity and record["decision"]["decision_index"] == index
                and bool(record["recorded_at"]), "Prediction journal identity/order/timestamp mismatch")
        records.append(record)
    return {"decoded_records": records, "decoded_record_count": len(records),
            "malformed_final_record": malformed_tail,
            "unterminated_final_line": bool(lines and not lines[-1].endswith(b"\n")),
            "scientific_endpoint_available": complete,
            "scope": "Raw observed decisions retained; partial-journal records do not supply a missing episode endpoint."}


def _validate_authority(authority, amendment):
    require(authority["original_protocol_sha256"] == recovery.ORIGINAL_SHA
            and authority["amendment_sha256"] == amendment["_amendment_sha256"]
            and authority["diagnostic_manifest_sha256"] is None and authority["mode"] == "study",
            "Study recovery authority does not match the operational amendment")
    commit = authority["parent_commit"]
    require(isinstance(commit, str) and len(commit) == 40 and all(c in "0123456789abcdef" for c in commit),
            "Missing exact parent execution commit")


def _verify_committed_authority(root, authority, amendment):
    """Analysis HEAD may be a descendant; execution-bound bytes must still match."""
    commit = authority["parent_commit"]
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=root, check=True)
    sources = {**amendment["implementation_sha256"], amendment["_amendment_path"]: amendment["_amendment_sha256"],
               amendment["queue"]["path"]: amendment["queue"]["sha256"]}
    commission = amendment["diagnostic_commissioning"]
    for label in ("manifest", "summary"):
        sources[commission[f"{label}_path"]] = commission[f"{label}_sha256"]
    for relative, expected in sources.items():
        blob = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=root)
        require(hashlib.sha256(blob).hexdigest() == expected, "Execution commit lacks exact pre-execution operational bindings")


def _validate_claim(assignment, claim, authority, launch, ready, refs):
    require(claim["cell_id"] == assignment["cell_id"]
            and type(claim["seed"]) is int and claim["seed"] == assignment["seed"]
            and claim["variant"] == assignment["variant"]
            and claim["model_seed"] == assignment["model_seed"]
            and claim["condition"] == assignment["condition"]
            and claim["checkpoint"] == assignment["checkpoint"], "Claim changes seed/model/condition/checkpoint assignment")
    require(claim["recovery_authority"] == authority and claim["parent_commit"] == authority["parent_commit"]
            and claim["protocol_sha256"] == recovery.ORIGINAL_SHA
            and claim["amendment_sha256"] == authority["amendment_sha256"]
            and bool(claim["start_timestamp"]), "Claim execution authority changed")
    require(type(claim["worker_pid"]) is int and claim["worker_pid"] > 0
            and ready["worker_pid"] == claim["worker_pid"] and ready["cell_id"] == assignment["cell_id"]
            and ready["launch_sha256"] == refs["launch"]["sha256"] == claim["launch_sha256"], "Ready/claim/launch PID or hash mismatch")
    require(launch["seed"] == assignment["seed"] and launch["variant"] == assignment["variant"]
            and launch["parent_commit"] == authority["parent_commit"] and launch["mode"] == "study",
            "Launch differs from claimed assignment")


def _validate_partial_claim(assignment, event, status, documents, refs):
    """Bind unreadable claim bytes without inventing the unpersisted fields."""
    require(status == OTHER_MISSING and "claim" in refs and "claim" not in documents
            and "ready" in documents and event["claim_exists"] is True
            and event["valid_completion"] is False and event["go_sent"] is False
            and event["worker_launched"] is True
            and isinstance(event.get("parent_error"), dict) and event["parent_error"].get("stage") == "write_claim",
            "Partial CLAIM is allowed only for an explicitly bound parent write_claim failure before GO")
    require(not (set(refs) & {"result", "completion", "predictions", "child_telemetry"}),
            "A partial pre-GO CLAIM cannot support scientific or native execution evidence")
    ready = documents["ready"]
    require(ready["cell_id"] == assignment["cell_id"] and ready["worker_pid"] == event["worker_pid"]
            and ready["launch_sha256"] == refs["launch"]["sha256"],
            "Partial CLAIM lacks matching READY/launch/PID provenance")
    require(type(event["parent_pid"]) is int and event["parent_pid"] > 0,
            "Partial CLAIM lacks explicit parent process identity")
    return {"status": "PRESERVED_UNPARSEABLE_CLAIM_BYTES", "claim": refs["claim"],
            "claim_fields_validated": False, "scientific_outcome_inferred": False,
            "identity_authority_sources": ["frozen_assignment", "launch", "ready", "parent_worker_exit", "terminal_recovery_authority"],
            "scope": "Raw claim digest is bound by the technical-missing marker; unpersisted claim fields are not reconstructed."}


def _validate_exit(assignment, event, status, claim, documents, refs, *, partial_claim=False):
    require(event["cell_id"] == assignment["cell_id"] and event["seed"] == assignment["seed"]
            and event["variant"] == assignment["variant"],
            "Worker exit identity/code mismatch")
    code, pid = event["returncode"], event["worker_pid"]
    require(type(event["worker_launched"]) is bool and type(event["go_sent"]) is bool,
            "Worker launch/GO observations must be literal booleans")
    if not event["worker_launched"]:
        require(status == UNSTARTED and claim is None and code is None and pid is None
                and event["go_sent"] is False and bool(event["parent_error"]),
                "Null PID/code is allowed only for an explicitly failed preclaim process launch")
    else:
        require(type(code) is int and type(pid) is int and pid > 0,
                "A launched worker needs a literal exit code and positive PID")
    require(not event["go_sent"] or claim is not None, "GO cannot precede a durable claim")
    require(status != COMPLETE or event["go_sent"] or (
        claim is not None and isinstance(event.get("parent_error"), dict)
        and event["parent_error"].get("stage") == "send_go"),
        "Unconfirmed GO on COMPLETE requires an explicit send_go parent error and verified claim/completion")
    require(type(event["native_termination"]) is bool
            and event["native_termination"] == recovery.native_returncode(code)
            and event["signal"] == (-code if type(code) is int and code < 0 else None),
            "Native termination telemetry disagrees with actual return code")
    require(event["claim_exists"] is (claim is not None or partial_claim)
            and event["valid_completion"] is (status == COMPLETE), "Parent completion/claim validation flags disagree")
    if claim is not None:
        require(event["worker_pid"] == claim["worker_pid"] and event["parent_pid"] == claim["parent_pid"],
                "Parent/child PID does not bind the claim")
    require(event["log"] == refs["log"]["path"] and event["log_sha256"] == refs["log"]["sha256"], "Worker log hash mismatch")
    frozen._finite_nonnegative(event["wall_seconds"], "operational worker wall time")
    frozen._finite_nonnegative(event["peak_observed_rss_bytes"], "peak observed RSS")
    for key in ("parent_started_at", "finished_at", "starting_process", "last_alive_process", "ending_process_after_exit",
                "resource_before", "resource_after", "process_cleanup_verified"):
        require(key in event, f"Missing operational telemetry field: {key}")
    require(type(event["process_cleanup_verified"]) is bool, "Cleanup telemetry must be explicit")
    require(isinstance(event["parent_errors"], list)
            and event["parent_error"] == (event["parent_errors"][0] if event["parent_errors"] else None),
            "Parent orchestration errors were omitted or changed")
    for error in event["parent_errors"]:
        require(isinstance(error, dict) and bool(error.get("stage")) and bool(error.get("traceback")),
                "Parent error lacks its recorded stage/traceback")
    require(event["resource_health_findings"] == recovery.resource_health_findings(
        event["resource_before"], event["resource_after"], pid), "Resource-health warnings do not match recorded snapshots")
    if "child_telemetry" in refs:
        require(event["child_telemetry"] == refs["child_telemetry"]["path"]
                and event["child_telemetry_sha256"] == refs["child_telemetry"]["sha256"], "Child telemetry hash mismatch")
        child = documents.get("child_telemetry")
        if child is None:
            require(event["returncode"] != 0 or status != COMPLETE,
                    "Clean completed worker has malformed ending telemetry")
            return
        require(child["cell_id"] == assignment["cell_id"] and child["start"]["pid"] == event["worker_pid"]
                and child["end"]["pid"] == event["worker_pid"]
                and child["end"]["environment_closed"] is True and child["end"]["exactly_one_evaluation_call"] is True,
                "Child lifecycle/one-cell telemetry mismatch")
    else:
        require(event["child_telemetry"] is None and event["child_telemetry_sha256"] is None,
                "Referenced child telemetry is missing")
        require(event["returncode"] != 0 or status != COMPLETE,
                "Clean completed worker lacks its required ending telemetry")


def load_recovery_inputs(amendment_path=None):
    """Read-only final provenance reconciliation; only called on explicit request."""
    root = recovery.ROOT
    amendment = recovery.read_amendment(amendment_path or root / AMENDMENT, require_remote=True)
    require(amendment["outputs"]["namespace"] == NAMESPACE, "Unexpected resumed output namespace")
    protocol = frozen.runner.read_protocol(check_files=False)  # read_amendment already rehashed every frozen source/weight.
    inventory = {}
    queue, queue_ref = _bound_document(root, amendment["queue"], inventory)
    assigned = validate_queue(protocol, queue)
    namespace = root / NAMESPACE
    terminal, terminal_ref = _document(root, namespace / "terminal.json", inventory)
    authority = terminal["recovery_authority"]
    _validate_authority(authority, amendment)
    _verify_committed_authority(root, authority, amendment)
    require(queue["original_protocol"] == amendment["original_protocol"]
            and queue["execution_freeze_commit"] == recovery.FREEZE
            and queue["interruption_commit"].startswith(recovery.INTERRUPTION), "Queue original provenance changed")
    directory_keys = {"episodes": "result", "claims": "claim", "completed": "completion", "predictions": "predictions",
                      "ready": "ready", "launches": "launch", "worker_exits": "worker_exit", "missing": "missing",
                      "child_telemetry": "child_telemetry", "errors": "error", "log": "log"}
    allowed = {key: {str(recovery.paths_for(amendment, row["seed"], row["variant"])[key]) for row in assigned[1:]}
               for key in directory_keys}
    # Known per-cell directories admit no replacement seeds, duplicate attempts,
    # extra stems, or recovered copy of the already completed control.
    for key in directory_keys:
        directory = recovery.paths_for(amendment, *PRESERVED_KEY)[key].parent
        if directory.exists():
            for path in directory.iterdir():
                require(path.is_file() and not path.is_symlink() and str(path) in allowed[key],
                        "Extra/repeated/nonassigned cell artifact in recovery namespace")
    cells, journal_summaries = [], {}
    for assignment in assigned:
        seed, variant, cid = assignment["seed"], assignment["variant"], assignment["cell_id"]
        if (seed, variant) == PRESERVED_KEY:
            refs = {}
            for label in ("result", "claim", "completion", "launch"):
                _, ref = _bound_document(root, queue["completed_cells"][0][label], inventory)
                refs[label] = ref
            row = recovery.read_complete(protocol, amendment, seed, variant)
            cells.append({"cell_id": cid, "seed": seed, "variant": variant, "status": COMPLETE,
                          "result": row, "artifacts": refs, "worker_exit": None, "technical_reason": None})
            continue
        require(not any(path.exists() for path in frozen.runner.paths_for(protocol, seed, variant)),
                "An originally unstarted cell acquired execution evidence in the old namespace")
        paths = recovery.paths_for(amendment, seed, variant)
        status = recovery.classify_cell(protocol, amendment, seed, variant)
        refs, documents, parse_errors = {}, {}, {}
        for key, label in directory_keys.items():
            if paths[key].exists():
                if label in ("predictions", "log"):
                    refs[label] = _reference(root, paths[key], inventory)
                else:
                    refs[label] = _reference(root, paths[key], inventory)
                    try:
                        documents[label] = json.loads(paths[key].read_text())
                    except (json.JSONDecodeError, UnicodeDecodeError) as error:
                        optional_partial = label in ("child_telemetry", "error") or (label == "claim" and status == OTHER_MISSING) or (
                            status != COMPLETE and label in ("result", "completion", "ready"))
                        require(optional_partial, f"Required provenance JSON is malformed: {label}")
                        parse_errors[label] = {"path": refs[label]["path"], "error_type": type(error).__name__,
                                               "status": "PRESERVED_UNPARSEABLE_PARTIAL_BYTES"}
        if not refs:
            require(status == UNSTARTED, "Missing execution artifacts for a claimed status")
            cells.append({"cell_id": cid, "seed": seed, "variant": variant, "status": status,
                          "result": None, "artifacts": {}, "worker_exit": None, "technical_reason": None})
            continue
        require("worker_exit" in documents and "launch" in documents and "log" in refs,
                "Final reconciliation needs a durable parent exit for every launched worker")
        launch = documents["launch"]
        require(launch["seed"] == seed and launch["variant"] == variant and launch["mode"] == "study"
                and launch["parent_commit"] == authority["parent_commit"]
                and launch["outputs"] == amendment["outputs"] and launch["amendment_path"] == amendment["_amendment_path"]
                and launch["manifest_path"] is None, "Launch identity/authority/output route changed")
        claim = documents.get("claim")
        event = documents["worker_exit"]
        partial_claim = "claim" in parse_errors
        partial_claim_audit = None
        if claim is not None:
            require("ready" in documents, "Claim lacks pre-native worker readiness")
            _validate_claim(assignment, claim, authority, documents["launch"], documents["ready"], refs)
        elif partial_claim:
            partial_claim_audit = _validate_partial_claim(assignment, event, status, documents, refs)
        else:
            require(status == UNSTARTED, "Claimed outcome without a durable claim")
        _validate_exit(assignment, event, status, claim, documents, refs, partial_claim=partial_claim)
        row = recovery.read_complete(protocol, amendment, seed, variant) if status == COMPLETE else None
        if status == COMPLETE:
            payload, marker = documents["result"], documents["completion"]
            require(payload["classification"] == "STUDY" and payload["recovery_authority"] == authority
                    and payload["schema_version"] == "mise.research.five-checkpoint-contrast-episode.v1"
                    and payload["authority"]["execution_commit"] == authority["parent_commit"], "Scientific result belongs to wrong execution scope")
            require(marker["worker_pid"] == claim["worker_pid"] and marker["seed"] == seed and marker["variant"] == variant
                    and marker["environment_closed_before_result_publication"] is True, "Completion lifecycle metadata mismatch")
            require("missing" not in documents and event["completion_validation_error"] is None,
                    "Valid complete cell also labelled missing/invalid")
            require(row["model_call_start_index_in_worker"] == (0 if assignment["model_seed"] is not None else None),
                    "One-cell worker must not inherit any earlier model calls")
        elif status in (NATIVE_MISSING, OTHER_MISSING):
            missing = documents["missing"]
            require(missing["scientific_success"] is None and missing["gate_rejection"] is None,
                    "Technical missingness was converted to a scientific outcome")
            require(missing["retained_partial_result"] == (refs["result"]["path"] if "result" in refs else None),
                    "Partial result provenance omitted/changed")
            require(missing["prediction_journal"] == (refs["predictions"]["path"] if "predictions" in refs else None)
                    and missing["prediction_journal_sha256"] == (refs["predictions"]["sha256"] if "predictions" in refs else None),
                    "Technical missing journal provenance omitted/changed")
        if "predictions" in refs:
            journal = journal_audit(paths["predictions"], cid, complete=status == COMPLETE)
            if status == COMPLETE:
                require([entry["decision"] for entry in journal["decoded_records"]] == row["decisions"],
                        "Completed scientific predictions differ from their durable journal")
            journal_summaries[cid] = journal
        else:
            require(status != COMPLETE, "Complete one-cell worker lacks its prediction journal")
        cells.append({"cell_id": cid, "seed": seed, "variant": variant, "status": status,
                      "result": row, "artifacts": refs, "worker_exit": event,
                      "preclaim_worker_attempt": "claim" not in refs,
                      "partial_claim_provenance": partial_claim_audit,
                      "partial_json_parse_errors": parse_errors,
                      "technical_reason": f"{status}; recorded worker returncode={event['returncode']}; cause not inferred" if status in (NATIVE_MISSING, OTHER_MISSING) else None})
    accounting = account_assigned_population(protocol, queue, cells, terminal)
    validate_stop_policy(accounting["cells"], terminal, amendment["systemic_stop"]["maximum_native_missing"])
    offline = None
    if accounting["frozen_complete_analysis_eligible"]:
        offline, _ = _bound_document(root, protocol["offline_strong_reference"], inventory)
    # Partial native PNGs are preserved by byte-level inventory even when the
    # complete480 visual validator cannot run; no missing frame is fabricated.
    visual_root = _path(root, amendment["outputs"]["visualization"])
    if visual_root.exists():
        for path in sorted(visual_root.rglob("*")):
            require(not path.is_symlink(), "Symlink in recovered visualization evidence")
            if path.is_file():
                _reference(root, path, inventory)
    for entry in list(inventory.values()):
        require(recovery.sha(_path(root, entry["path"])) == entry["sha256"], "Input changed during final reconciliation")
    provenance = {"original_protocol": amendment["original_protocol"],
                  "operational_amendment": {"path": amendment["_amendment_path"], "sha256": amendment["_amendment_sha256"]},
                  "queue": queue_ref, "terminal": terminal_ref, "recovery_authority": authority,
                  "execution_freeze_commit": recovery.FREEZE, "interruption_commit": amendment["interruption_commit"],
                  "implementation_sha256": amendment["implementation_sha256"],
                  "input_inventory": list(inventory.values()), "prediction_journal_audits": journal_summaries,
                  "native_failure_cause": "UNKNOWN unless independently established in the separate non-study diagnosis",
                  "timing_scope": "Operational one-cell-worker resource telemetry; not a deployment-performance comparison."}
    return protocol, amendment, accounting, offline, provenance


def reconcile(amendment_path=None):
    """Explicit final read-only analysis followed by exclusive new output creation."""
    root = recovery.ROOT
    # Check prospective canonical destinations before any potentially large reads.
    protocol_view = frozen.runner.read_protocol(check_files=False)
    destinations = [root / protocol_view["outputs"][key] for key in ("study", "analysis", "publication_data")]
    destinations.append(root / NAMESPACE / "reconciliation_audit.json")
    require(len(set(destinations)) == 4, "Final output paths must be distinct")
    if any(path.exists() for path in destinations):
        raise FileExistsError("Never overwrite a canonical or operational recovery output")
    protocol, amendment, accounting, offline, provenance = load_recovery_inputs(amendment_path)
    analysis, publication = frozen_analysis_or_withhold(protocol, accounting, offline, provenance)
    if accounting["frozen_complete_analysis_eligible"]:
        operational_view = copy.deepcopy(protocol)
        operational_view["outputs"]["visualization"] = amendment["outputs"]["visualization"]
        visual = frozen.validate_visualization(operational_view, [cell["result"] for cell in accounting["cells"]], root)
        analysis["visualization"] = publication["visualization"] = visual
    else:
        analysis["visualization"] = {"status": "COMPLETE_POPULATION_VALIDATION_WITHHELD",
                                     "available_native_files_hash_bound_in_recovery_provenance": True,
                                     "future_boundary_images_imputed": False}
    analysis["operational_recovery_accounting"] = {key: value for key, value in accounting.items() if key not in ("cells", "variants")}
    study = {"schema_version": "mise.research.five-checkpoint-contrast-recovered-study.v1",
             "status": "COMPLETE" if accounting["frozen_complete_analysis_eligible"] else "INCOMPLETE_ASSIGNED_POPULATION",
             "study_id": protocol["study_id"], "population": protocol["population"], "variants": protocol["variants"],
             "provenance": provenance, "accounting": {key: value for key, value in accounting.items() if key != "cells"},
             "cells": [{key: value for key, value in cell.items() if key not in ("result", "worker_exit")} for cell in accounting["cells"]],
             "no_further_execution_authorized": True}
    audit = {"schema_version": "mise.research.five-checkpoint-contrast-reconciliation.v1",
             "assigned_total": 480, "status_counts": accounting["status_counts"],
             "scientific_analysis": "UNCHANGED_FROZEN_ANALYSIS" if accounting["frozen_complete_analysis_eligible"] else "WITHHELD_COUNTS_ONLY",
             "provenance": provenance, "terminal": accounting["terminal"], "no_further_execution_authorized": True}
    for value in (study, analysis, publication, audit):
        json.dumps(value, allow_nan=False)
    for path, value in zip(destinations, (study, analysis, publication, audit)):
        recovery.dump_new(path, value)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconcile", action="store_true", required=True)
    parser.add_argument("--amendment", type=Path)
    args = parser.parse_args()
    audit = reconcile(args.amendment)
    print(json.dumps({"assigned_total": 480, "status_counts": audit["status_counts"], "scientific_analysis": audit["scientific_analysis"]}))


if __name__ == "__main__":
    main()
