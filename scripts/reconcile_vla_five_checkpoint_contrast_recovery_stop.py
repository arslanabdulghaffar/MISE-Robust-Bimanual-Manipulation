"""Post-stop counts-only reporting, never an execution or scientific repair.

The frozen queue stores an additional protocol byte count. Validate it against
the actual immutable bytes, then give the frozen reader a deep-copied identity
reference with only path/SHA. No queue, result, comparison, or frozen source is
rewritten. This adapter refuses any population other than the recorded stop.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from unittest import mock

import yaml
import reconcile_vla_five_checkpoint_contrast_recovery as frozen


ROOT = frozen.recovery.ROOT
QUEUE_PATH = "artifacts/research/vla_five_checkpoint_contrast_recovery_queue.json"
QUEUE_SHA = "a8a5d2e43fc42dc36c5586fca5cd304a5b7c98091da3646f5966871794e4124e"
PROTOCOL_PATH = "eval/research/vla_five_checkpoint_contrast_protocol_final.yaml"
PROTOCOL_SHA = "f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2"
COUNTS = {"COMPLETE": 2, "TECHNICAL_MISSING_NATIVE_RUNTIME": 0, "TECHNICAL_MISSING_OTHER": 0, "UNSTARTED": 478}
ADAPTER_PATH = "scripts/reconcile_vla_five_checkpoint_contrast_recovery_stop.py"
TEST_PATH = "tests/test_vla_contrast_recovery_stop_reporting.py"
FROZEN_RECONCILER_PATH = "scripts/reconcile_vla_five_checkpoint_contrast_recovery.py"
FROZEN_RECONCILER_SHA = "2cad1389bb6f3e0e4f39e67862bf888df573891b273c3ed34e824bfa561594af"
_FROZEN_LOAD = frozen.load_recovery_inputs
_FROZEN_BOUND = frozen._bound_document


def require(condition, message):
    if not condition:
        raise ValueError(message)


def project_protocol_reference(queue, amendment_reference, protocol_bytes):
    """Pure copied metadata projection after actual identity/length validation."""
    raw = queue["original_protocol"]
    required = {"path", "sha256"}
    require(set(raw) in (required, required | {"bytes"}) and set(amendment_reference) == required,
            "Only the documented optional protocol byte count may differ")
    expected = {"path": PROTOCOL_PATH, "sha256": PROTOCOL_SHA}
    require({key: raw[key] for key in required} == amendment_reference == expected,
            "Protocol path/SHA identity mismatch; projection is not a provenance bypass")
    require(hashlib.sha256(protocol_bytes).hexdigest() == PROTOCOL_SHA, "Actual frozen protocol SHA mismatch")
    if "bytes" in raw:
        require(type(raw["bytes"]) is int and raw["bytes"] == len(protocol_bytes), "Protocol byte count mismatch")
    projected = copy.deepcopy(queue)
    projected["original_protocol"] = copy.deepcopy(amendment_reference)
    return projected, {"raw_original_protocol_reference": copy.deepcopy(raw),
                       "frozen_reader_reference_view": copy.deepcopy(amendment_reference),
                       "actual_protocol_bytes": len(protocol_bytes), "actual_protocol_sha256": PROTOCOL_SHA,
                       "transformation": "Deep-copied path/SHA identity view only, after optional byte-count verification.",
                       "raw_queue_modified": False, "scientific_record_modified": False}


def validate_terminal(terminal):
    require(terminal["status"] == "PROSPECTIVE_STOP" and terminal["reason"] == "scientific_integrity_failure"
            and terminal["assigned_total"] == 480 and terminal["counts"] == COUNTS
            and terminal["native_termination_count"] == 0
            and terminal["no_further_execution_authorized"] is True and terminal["no_rerun_or_replacement"] is True,
            "This reporting adapter is restricted to the recorded2-complete/478-unstarted scientific-integrity STOP")


def validate_stopped_accounting(accounting):
    """Keep completion, physical success, and isolation integrity distinct."""
    validate_terminal(accounting["terminal"])
    require(accounting["assigned_total"] == 480 and accounting["status_counts"] == COUNTS
            and accounting["frozen_complete_analysis_eligible"] is False
            and accounting["resumed_cells_attempted"] == accounting["resumed_cells_completed"] == 1
            and accounting["resumed_native_termination_events"] == 0,
            "Post-stop accounting cannot authorize a different population or complete analysis")
    cells = accounting["cells"]
    require(len(cells) == 480 and [(cell["seed"], cell["variant"]) for cell in cells[:2]] == [(12001, "ungated"), (12001, "model_42_clean")]
            and all(cell["status"] == "COMPLETE" for cell in cells[:2])
            and all(cell["status"] == "UNSTARTED" and cell["result"] is None for cell in cells[2:]),
            "Stopped cell identities/completion accounting changed")
    require(all(cell["result"]["success"] is True and cell["result"]["failure_category"] == "success" for cell in cells[:2])
            and accounting["successes"] == 2 and accounting["other_scientific_or_integrity_findings"] == 0,
            "Physical outcome or recorded legacy failure-category count changed")
    event = cells[1]["worker_exit"]
    require(event["returncode"] == 2 and event["native_termination"] is False and event["valid_completion"] is True,
            "Recorded integrity exit/completion changed")
    findings = [{"cell_id": cell["cell_id"], "comparison": label, "recorded_comparison": copy.deepcopy(check)}
                for cell in cells[:2] for label, check in cell["result"]["matched_isolation"].items() if check["passed"] is False]
    require(len(findings) == 1 and findings[0]["cell_id"] == "seed_12001_model_42_clean"
            and findings[0]["comparison"] == "shared_ungated"
            and findings[0]["recorded_comparison"]["initial_environment_mismatches"] == ["randomization"],
            "The single recorded isolation-integrity finding must remain explicit and unchanged")
    return findings


def _source_provenance():
    sources = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
               for path in (ADAPTER_PATH, TEST_PATH, FROZEN_RECONCILER_PATH)}
    require(sources[FROZEN_RECONCILER_PATH] == FROZEN_RECONCILER_SHA, "Frozen reconciliation source changed")
    return sources


def load_stopped_inputs(amendment_path=None):
    """Read-only validation. No simulator/model import or result normalization."""
    amendment_path = Path(amendment_path or ROOT / frozen.AMENDMENT)
    require(amendment_path.resolve() == (ROOT / frozen.AMENDMENT).resolve(), "Only the frozen recovery amendment is permitted")
    amendment_bytes = amendment_path.read_bytes()
    preliminary = yaml.safe_load(amendment_bytes)
    require(preliminary["queue"]["path"] == QUEUE_PATH and preliminary["queue"]["sha256"] == QUEUE_SHA,
            "Only the exact frozen queue is permitted")
    terminal_path = ROOT / frozen.NAMESPACE / "terminal.json"
    terminal_bytes = terminal_path.read_bytes()
    validate_terminal(json.loads(terminal_bytes))  # Before any complete-population reader branch.
    protocol_bytes = (ROOT / PROTOCOL_PATH).read_bytes()
    projection_audits = []

    def bound_document(root, reference, inventory):
        document, observed = _FROZEN_BOUND(root, reference, inventory)
        if reference["path"] != QUEUE_PATH:
            return document, observed
        require(reference["sha256"] == observed["sha256"] == QUEUE_SHA, "Raw queue SHA changed")
        projected, audit = project_protocol_reference(document, preliminary["original_protocol"], protocol_bytes)
        projection_audits.append(audit)
        return projected, observed  # Inventory/reference still identify the unchanged raw queue bytes.

    with mock.patch.object(frozen, "_bound_document", side_effect=bound_document):
        protocol, amendment, accounting, offline, provenance = _FROZEN_LOAD(amendment_path)
    require(len(projection_audits) == 1, "Exactly one hash-bound queue identity projection is required")
    require(amendment["_amendment_sha256"] == hashlib.sha256(amendment_bytes).hexdigest()
            and provenance["terminal"]["sha256"] == hashlib.sha256(terminal_bytes).hexdigest(),
            "Amendment or terminal changed across preliminary and frozen validation")
    require(offline is None, "Post-stop report must not enter the complete-population offline analysis branch")
    findings = validate_stopped_accounting(accounting)
    accounting = copy.deepcopy(accounting)
    accounting["recorded_isolation_integrity_findings"] = findings
    accounting["completed_cells_with_recorded_isolation_integrity_finding"] = 1
    accounting["legacy_other_scientific_or_integrity_findings_interpretation"] = (
        "The frozen field counts failure_category=mixed_other only. Its zero does not mean no isolation-integrity finding.")
    provenance = copy.deepcopy(provenance)
    provenance["post_stop_reporting_adapter"] = {
        "source_sha256": _source_provenance(), "scope": "Post-stop counts-only metadata compatibility; no execution or scientific correction.",
        "queue_reference_projection": projection_audits[0], "raw_queue": provenance["queue"],
        "required_status_counts": COUNTS, "recorded_isolation_integrity_findings": findings,
        "legacy_mixed_other_count": 0, "isolation_integrity_finding_count": 1,
        "frozen_numerical_functions_modified": False, "full_population_analysis_authorized": False,
        "execution_authorized": False, "recorded_comparisons_modified": False}
    return protocol, amendment, accounting, offline, provenance


def reconcile_stopped(amendment_path=None):
    """Use the unchanged frozen exclusive writer after the stopped-state gate."""
    with mock.patch.object(frozen, "load_recovery_inputs", side_effect=load_stopped_inputs):
        return frozen.reconcile(amendment_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--validate-only", action="store_true")
    modes.add_argument("--reconcile", action="store_true")
    parser.add_argument("--amendment", type=Path)
    args = parser.parse_args()
    if args.validate_only:
        _, _, accounting, _, _ = load_stopped_inputs(args.amendment)
        print(json.dumps({"status": "VALIDATED_COUNTS_ONLY_NO_OUTPUTS_WRITTEN", "status_counts": accounting["status_counts"],
                          "isolation_integrity_findings": 1, "execution_authorized": False}))
    else:
        audit = reconcile_stopped(args.amendment)
        print(json.dumps({"scientific_analysis": audit["scientific_analysis"], "status_counts": audit["status_counts"],
                          "isolation_integrity_findings": 1, "execution_authorized": False}))


if __name__ == "__main__":
    main()
