#!/usr/bin/env python3
"""Outcome-blind structural reconciliation for the DRAFT V4 design.

No scientific estimator, model, simulator, runner, or result decoder is imported.
The repository entry point admits ONLY the pinned historical 208 completions.
It hashes raw evidence and reuses the pinned, committed prior integrity audit;
it does not re-read outcomes or prediction values to re-perform that audit.

Synthetic fixtures exercise prospective completeness rules, not production
admission. There is deliberately no future-result adapter or analysis command.
An independently approved, source/authority-bound integrity adapter is required
before future real completions can enter this design. A caller's ``passed:true``
or completion status is never sufficient production evidence.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys


ARCHIVE_COMMIT = "9f89e84aad97af243644e86243f7c69f169593dc"
ORPHAN_ID = "seed_12014_ungated"
ORPHAN_INDEX = 208
MODELS = (42, 123, 2026, 3407, 7777)
SEEDS = tuple(range(12001, 12031))
CONDITIONS = ("clean", "moderate", "strong")
CHECKPOINT_SHA256 = {
    42: "0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6",
    123: "8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347",
    2026: "6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98",
    3407: "aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5",
    7777: "1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22",
}
PREFIX = "artifacts/research/vla_five_checkpoint_contrast_"
V2_NAMESPACE = PREFIX + "recovery_v2"
PINNED = {
    "protocol": ("eval/research/vla_five_checkpoint_contrast_protocol_final.yaml",
                 "f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2"),
    "v1": ("eval/research/vla_five_checkpoint_contrast_recovery_amendment_v1.yaml",
           "81cf581479bda21446228c8e56fee23834a75883fd2b15b86c4c823ef9fbec31"),
    "v2": ("eval/research/vla_five_checkpoint_contrast_recovery_amendment_v2.yaml",
           "352d216effc42cc33ddeecd5a6e7065a382dc5c0f90906d7d4fcba0515bca121"),
    "v3": ("eval/research/vla_five_checkpoint_contrast_recovery_amendment_v3.yaml",
           "541aa3ddc566fa3240d1a62d8f6ef84664bbf5ab45d653a8e226e0b56bd24ed5"),
    "registry": (PREFIX + "recovery_v2_queue.json",
                 "effc64cfe6fbeadb41561bd8022a9e87cfd2be77e825e4fb596b3d587be8af83"),
    "manifest": (PREFIX + "interruption_2_completed_manifest.json",
                 "ef9e348a839c7396962772e0de6d3d2e9ab7c92404fc5d05aac9c7d20b47578d"),
    "queue": (PREFIX + "interruption_2_unstarted_queue.json",
              "a3f263793c33495771b073786cab810bfcfb9180695201c86e9277d3fc6ec89e"),
    "archive": (PREFIX + "interruption_2.json",
                "44576bc32e277a10538c916832e8e848e032a3b6cb2de0292864bda32ce1793b"),
    "inventory": (PREFIX + "interruption_2_evidence_inventory.json",
                  "aedd9a9cf70b1b351108d00b03e51b59a21faf5fee0cf607bc3d34e0e78887de"),
    "audit": (PREFIX + "interruption_2_integrity_audit.json",
              "11c93a27a8f51e49317795e6ae6c1b65854666cd80bac859ffc5b557f27c7b64"),
}
METHODS = {
    "independent_unit": "environment_seed_30_matched_clusters",
    "models": "fixed_panel_of5separately_fitted_models_not150independent_environments",
    "marginal_rates": "Wilson95_per_model_condition_denominator30",
    "planned_primary_family": "ten_clean_vs_moderate_or_strong_comparisons_two_per_model",
    "paired_effect_sign": "contrast_minus_clean_percentage_points",
    "test": "exact_two_sided_McNemar_twice_smaller_binomial_tail_capped_at1",
    "multiplicity": "Holm_adjustment_across_all10_primary_comparisons_report_raw_and_adjusted",
    "paired_effect_interval": "Tango1998_paired_score95_risk_difference_interval_by_test_inversion_NOT_exact_CI",
    "across_model_summary": "each_model_effect_and_equal_weight_mean_sample_SD_range_descriptive_no_best_model_selection",
    "gate_metrics": "descriptive_secondary_no_additional_unregistered_significance_family",
    "shared_ungated_comparisons": "matched_descriptive_diagnostic_report_full_transition_counts",
    "replication_reporting": "show_all5signed_strong_minus_clean_effects_and_rejection_locations_including_null_or_reversed_findings_no_vote_threshold_post_hoc",
    "offline_online_correlation": "not_computed; descriptive same-checkpoint join only",
    "primary_task_success": "controller_done_AND_independent_physical_success_AND_no_controller_failure_AND_no_direct_object_write_AND_no_runner_exception",
    "primary_effect": "within_model_condition_minus_clean_success_rate",
}
ANALYZER_SOURCE = {
    "path": "scripts/analyze_vla_five_checkpoint_contrast.py",
    "sha256": "430827bff79ce5508736d82fb27001d7c1b7b9a03b6e473256ee9353f29be4f6",
    "imported_or_executed": False,
}
INTERVAL_SOURCE = {
    "path": "scripts/paired_binary_uncertainty.py",
    "sha256": "0c11c33a03072ba0e2e7bce9e0b102a14551ceac8ba3498e6015e5812a6ee8b9",
    "imported_or_executed": False,
}
FUTURE_ADAPTER_REQUIREMENTS = (
    "separate explicit author approval and prospectively committed/pushed authority",
    "source hashes bound before any future execution; no mutable caller status proof",
    "exact untouched queue, immutable 208 completions, permanent orphan exclusion",
    "actual claim, READY, launch, result, completion marker, journal, exit and telemetry validation",
    "exclusive durable completion and raw hashes; clean exit alone is not completion",
    "frozen protocol, checkpoint, scene, source, command and assignment identities",
    "intrinsic gate-image/controller/object-write/initialization and journal integrity",
    "seed12014 initialization equality across all15 gated assignments, including all five clean models; no loss of cross-model matched initialization",
    "same-model clean comparisons for every contrast; never waived at seed12014",
    "available shared-ungated comparisons mandatory; only seed12014 unavailable",
    "full-execution comparison mandatory for nonrejected gated runs with available control",
    "actual applicability required for conditional checks, not guessed or outcome-selected",
    "fresh-worker isolation and unchanged systemic-stop/cleanup/resource requirements",
    "separately tested numerical integration preserving all ten registered 30-pair tests",
)
CHECK_KEYS = ("intrinsic", "same_model_clean", "shared_ungated", "full_execution")


class StructuralError(ValueError):
    """Invalid assignment, provenance, completeness or reference applicability."""


def require(condition, message):
    if not condition:
        raise StructuralError(message)


def assignments():
    """Original order and identities, independent of any observed outcomes."""
    rows = []
    for seed in SEEDS:
        for model, condition in [(None, "clean")] + [
            (model, condition) for model in MODELS for condition in CONDITIONS
        ]:
            variant = "ungated" if model is None else f"model_{model}_{condition}"
            sha = CHECKPOINT_SHA256.get(model)
            rows.append({
                "assignment_index": len(rows), "cell_id": f"seed_{seed}_{variant}",
                "seed": seed, "variant": variant, "model_seed": model,
                "severity": condition, "condition": condition, "checkpoint_sha256": sha,
                "checkpoint": None if model is None else {
                    "path": f"artifacts/models/vla_planner_multiseed/seed_{model}/checkpoint.pt",
                    "sha256": sha,
                },
            })
    return rows


def validate_identity(row, expected):
    for key, value in expected.items():
        # bool is not an integer identity even though Python equality allows it.
        require(type(row.get(key)) is type(value) and row[key] == value,
                f"assignment mismatch {expected['cell_id']}: {key}")


def validate_queue(queue):
    expected = assignments()[209:]
    require(len(queue) == 271, "future queue must contain exactly 271 cells")
    for row, assigned in zip(queue, expected):
        validate_identity(row, assigned)
    return True


def check(status="PASS", passed=True, applicability="REQUIRED"):
    return {"status": status, "passed": passed, "applicability": applicability}


def synthetic_complete_fixture():
    """Pure test data; cannot be supplied to the repository admission path."""
    rows = []
    for assigned in assignments():
        row = {**assigned, "evidence_kind": "SYNTHETIC_ONLY", "status": "COMPLETE",
               "result_sha256": hashlib.sha256(assigned["cell_id"].encode()).hexdigest(),
               "exit_present": True, "completion_present": True}
        if row["cell_id"] == ORPHAN_ID:
            row.update(status="CLAIMED_INCOMPLETE", result_sha256=None,
                       exit_present=False, completion_present=False,
                       termination_cause="unknown", orphan_claim_bound=True)
        elif row["model_seed"] is not None:
            checks = {name: check() for name in CHECK_KEYS}
            if row["condition"] == "clean":
                checks["same_model_clean"] = check("NOT_APPLICABLE", None, "SELF_REFERENCE")
            if row["seed"] == 12014:
                checks["shared_ungated"] = check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL")
                checks["full_execution"] = check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL_NONREJECTED")
            row["integrity"] = checks
        rows.append(row)
    return rows


def validate_integrity(row):
    """Return required failed checks; reject absent or silently waived checks."""
    checks = row.get("integrity")
    require(isinstance(checks, dict) and set(checks) == set(CHECK_KEYS),
            f"missing required integrity proof: {row['cell_id']}")
    failures = []
    for key in CHECK_KEYS:
        item = checks[key]
        require(isinstance(item, dict) and set(item) == {"status", "passed", "applicability"},
                f"malformed integrity proof {row['cell_id']}:{key}")
        if key == "same_model_clean" and row["condition"] == "clean":
            expected = check("NOT_APPLICABLE", None, "SELF_REFERENCE")
        elif key == "shared_ungated" and row["seed"] == 12014:
            expected = check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL")
        elif key == "full_execution" and item["applicability"] == "REJECTED_GATED_RUN":
            expected = check("NOT_APPLICABLE", None, "REJECTED_GATED_RUN")
        elif key == "full_execution" and row["seed"] == 12014:
            expected = check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL_NONREJECTED")
        elif key == "full_execution" and item["applicability"] == "PINNED_PRIOR_AUDIT_CONDITIONAL":
            # The pinned historical audit checked actual conditional applicability.
            # This is admitted only by load_current_structure, never by fixtures.
            require(row["evidence_kind"] == "PINNED_HISTORICAL_AUDIT", "untrusted conditional attestation")
            expected = check("PASS", True, "PINNED_PRIOR_AUDIT_CONDITIONAL")
        else:
            require(item["applicability"] == "REQUIRED", f"unjustified waiver {row['cell_id']}:{key}")
            require(item["status"] in ("PASS", "FAIL"), f"invalid required check {key}")
            require(item["passed"] is (item["status"] == "PASS"), f"invalid passed flag {key}")
            if item["status"] == "FAIL":
                failures.append(f"{row['cell_id']}:{key}")
            continue
        require(item == expected, f"invalid unavailable/not-applicable proof {row['cell_id']}:{key}")
    return failures


def validate_retained_hashes(rows, expected_hashes):
    by_id = {row["cell_id"]: row for row in rows}
    for cell_id, expected in expected_hashes.items():
        require(cell_id in by_id and by_id[cell_id].get("result_sha256") == expected,
                f"immutable completed hash changed: {cell_id}")


def _reconcile_validated_structure(rows, evidence_scope):
    """Internal structural engine; does not admit or authorize repository data."""
    registry = assignments()
    require(len(rows) == 480, "assigned registry must retain all 480 cells; no denominator reduction")
    ids = [row["cell_id"] for row in rows]
    require(len(set(ids)) == 480, "duplicate cell")
    by_id = {row["cell_id"]: row for row in rows}
    require(set(ids) == {row["cell_id"] for row in registry}, "unknown or replacement cell")
    failures = []
    for expected in registry:
        row = by_id[expected["cell_id"]]
        validate_identity(row, expected)
        require(row["evidence_kind"] == evidence_scope, "evidence scope mismatch")
        require(row["status"] in ("COMPLETE", "UNSTARTED", "CLAIMED_INCOMPLETE", "TECHNICAL_MISSING"),
                "unknown structural status")
        if row["cell_id"] == ORPHAN_ID:
            require(row["status"] == "CLAIMED_INCOMPLETE", "permanent orphan reclassified")
            require(row.get("orphan_claim_bound") is True and row.get("termination_cause") == "unknown",
                    "orphan identity/claim/cause not bound")
            require(row.get("exit_present") is False and row.get("completion_present") is False
                    and row.get("result_sha256") is None, "fabricated orphan exit/completion/result")
        else:
            require(row["status"] != "CLAIMED_INCOMPLETE", "permanent orphan under different cell ID")
            if row["status"] != "COMPLETE":
                require(row.get("completion_present") in (None, False) and row.get("result_sha256") is None,
                        "incomplete cell carries completed result/proof")
                if row["status"] == "UNSTARTED":
                    require(row.get("exit_present") in (None, False), "unstarted cell carries worker exit")
            if row["status"] == "COMPLETE":
                require(row.get("exit_present") is True and row.get("completion_present") is True,
                        "completion lacks validated provenance")
                require(isinstance(row.get("result_sha256"), str) and len(row["result_sha256"]) == 64,
                        "completion lacks result hash")
                if row["model_seed"] is not None:
                    failures.extend(validate_integrity(row))
                    if row["condition"] != "clean":
                        clean_id = f"seed_{row['seed']}_model_{row['model_seed']}_clean"
                        if by_id[clean_id]["status"] != "COMPLETE":
                            failures.append(f"{row['cell_id']}:same_model_clean_reference_incomplete")
                    if row["seed"] != 12014:
                        control_id = f"seed_{row['seed']}_ungated"
                        if by_id[control_id]["status"] != "COMPLETE":
                            failures.append(f"{row['cell_id']}:required_shared_reference_incomplete")
    gated = [row for row in rows if row["model_seed"] is not None]
    ungated = [row for row in rows if row["model_seed"] is None]
    gated_complete = sum(row["status"] == "COMPLETE" for row in gated)
    ungated_complete = sum(row["status"] == "COMPLETE" for row in ungated)
    eligible = gated_complete == 450 and not failures
    plans = []
    for model in MODELS:
        for condition in ("moderate", "strong"):
            pairs = [{"seed": seed,
                      "reference_cell_id": f"seed_{seed}_model_{model}_clean",
                      "candidate_cell_id": f"seed_{seed}_model_{model}_{condition}"}
                     for seed in SEEDS]
            plans.append({"comparison_id": f"model_{model}_{condition}_minus_clean",
                          "model_seed": model, "reference": "clean", "candidate": condition,
                          "assigned_pairs": 30, "matched_seeds": list(SEEDS), "pairs": pairs,
                          "numerical_analysis_performed": False})
    unavailable = [{"cell_id": row["cell_id"], "scope": "PROSPECTIVE_ASSIGNMENT_LEVEL_AVAILABILITY_NOT_AN_EXECUTED_CHECK",
                    "shared_ungated": check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL"),
                    "full_execution_rule": "UNAVAILABLE passed:null only if nonrejected; otherwise NOT_APPLICABLE passed:null"}
                   for row in registry if row["seed"] == 12014 and row["model_seed"] is not None]
    return {
        "schema_version": "mise.research.contrast-recovery-v4-structural.v1",
        "evidence_scope": evidence_scope, "status": "DRAFT_NOT_EXECUTION_READY",
        "execution_authorized": False, "scientific_analysis_authorized": False,
        "scientific_analysis_performed": False, "scientific_result_values_decoded": False,
        "assigned_total": 480, "gated_assigned": 450, "ungated_assigned": 30,
        "orphan_count": 1, "maximum_observable_completions": 479,
        "complete": gated_complete + ungated_complete, "gated_complete": gated_complete,
        "ungated_complete": ungated_complete, "status_counts": dict(Counter(row["status"] for row in rows)),
        "primary_structural_eligibility": eligible,
        "repository_primary_analysis_eligible": eligible and evidence_scope == "PINNED_HISTORICAL_AUDIT",
        "eligibility_is_not_execution_or_analysis_authority": True,
        "primary_rule": "all 450 gated cells COMPLETE AND all required frozen gated integrity checks pass",
        "required_integrity_failures": failures,
        "incomplete_gated_cell_ids": [row["cell_id"] for row in gated if row["status"] != "COMPLETE"],
        "primary_pairing_manifests": plans, "holm_family_size": 10,
        "registered_methods": deepcopy(METHODS), "frozen_analyzer_source": dict(ANALYZER_SOURCE),
        "frozen_interval_source": dict(INTERVAL_SOURCE),
        "paired_interval_scope": "nominal95 unadjusted interval; NOT exact and NOT multiplicity-adjusted",
        "paired_table_order": ["both_succeed", "clean_only_succeeds", "contrast_only_succeeds", "neither_succeeds"],
        "ungated_diagnostic": {
            "assigned": 30, "observed_completed": ungated_complete, "maximum_observed": 29,
            "permanent_missing": 1, "complete_population": False,
            "observed_denominator_label": f"{ungated_complete} observed / 30 assigned",
            "matched_control_tables": "WITHHELD_INCOMPLETE_REGISTERED_30_CONTROL_POPULATION",
            "inferential_available_case_comparison": "FORBIDDEN",
            "control_outcome_statistics_computed": False, "primary_conclusion_use": "NONE",
        },
        "orphan": {"cell_id": ORPHAN_ID, "status": "CLAIMED_INCOMPLETE", "termination_cause": "unknown",
                   "rerun": "FORBIDDEN", "replacement": "FORBIDDEN", "imputation": "FORBIDDEN"},
        "seed12014_unavailable_shared_reference_requirements": unavailable,
        "future_production_adapter": "NOT_IMPLEMENTED_NOT_APPROVED_FAIL_CLOSED",
        "future_integration_requirements": list(FUTURE_ADAPTER_REQUIREMENTS),
    }


def reconcile_synthetic(rows):
    """Only synthetic structural tests; never accepted by load_current_structure."""
    return _reconcile_validated_structure(deepcopy(rows), "SYNTHETIC_ONLY")


def verify_file(root, ref):
    """Hash bytes only, rejecting symlinks, escape paths and inconsistent sizes."""
    relative = Path(ref["path"])
    require(not relative.is_absolute() and ".." not in relative.parts, "unsafe evidence path")
    path = root / relative
    for parent in [path, *path.parents]:
        if parent == root:
            break
        require(not parent.is_symlink(), f"symlink evidence path: {relative}")
    require(path.is_file(), f"missing bound evidence: {relative}")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
            size += len(block)
    require(digest.hexdigest() == ref["sha256"], f"immutable SHA256 mismatch: {relative}")
    if "bytes" in ref:
        require(type(ref["bytes"]) is int and ref["bytes"] == size, f"byte length mismatch: {relative}")
    return {"path": relative.as_posix(), "sha256": digest.hexdigest(), "bytes": size}


def _load_pinned_metadata(root, name):
    path, sha = PINNED[name]
    verify_file(root, {"path": path, "sha256": sha})
    return json.loads((root / path).read_text())


def _no_unknown_execution_files(root, inventory):
    expected = {ref["path"] for ref in inventory["v2_namespace_files"]}
    actual = set()
    for path in (root / V2_NAMESPACE).rglob("*"):
        require(not path.is_symlink(), "symlink in frozen V2 namespace")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    require(actual == expected, "unknown or removed V2 output; prospective adapter required")
    # Any newly created recovery execution namespace is unapproved, not proof.
    allowed = {"vla_five_checkpoint_contrast_recovery_v1", "vla_five_checkpoint_contrast_recovery_v2",
               "vla_five_checkpoint_contrast_recovery_v2_commission"}
    for namespace in (root / "artifacts/research").glob("vla_five_checkpoint_contrast_recovery_v*"):
        require(not namespace.is_symlink(), "symlink recovery namespace")
        if namespace.is_dir() and namespace.name not in allowed:
            require(not any(namespace.rglob("*")), "unapproved future recovery output; adapter required")


def load_current_structure(repo_root):
    """Read-only admission of exactly the archived 208 historical completions.

    Evidence JSON decoded: identity manifests, archive, inventory, prior audit.
    Raw episode results, prediction journals, parent validations, and worker
    records are only byte-hashed. No caller-provided future proof is admitted.
    """
    root = Path(repo_root).resolve()
    bindings = {name: verify_file(root, {"path": path, "sha256": sha})
                for name, (path, sha) in PINNED.items()}
    protocol = (root / PINNED["protocol"][0]).read_text()
    for key, value in METHODS.items():
        require(f"  {key}: {value}" in protocol, f"frozen protocol method mismatch: {key}")
    registry_doc = _load_pinned_metadata(root, "registry")
    manifest = _load_pinned_metadata(root, "manifest")
    queue = _load_pinned_metadata(root, "queue")
    archive = _load_pinned_metadata(root, "archive")
    inventory = _load_pinned_metadata(root, "inventory")
    audit = _load_pinned_metadata(root, "audit")
    registry = assignments()
    require(registry_doc["assigned_cells"] == registry, "original 480 registry changed")
    require(manifest["completed"] == 208 and len(manifest["cells"]) == 208, "historical completion count changed")
    for row, assigned in zip(manifest["cells"], registry[:208]):
        validate_identity(row, assigned)
        require(row["status"] == "COMPLETE", "historical completion reclassified")
    validate_queue(queue["cells"])
    require(queue["cell_ids"] == [row["cell_id"] for row in registry[209:]], "queue IDs changed")
    require(audit["audit_status"] == "PASS_COUNTS_AND_INTEGRITY_ONLY", "prior integrity audit not PASS")
    require(audit["completed_cell_ids"] == [row["cell_id"] for row in registry[:208]], "audit population mismatch")
    require(audit["archive_crosscheck"]["all_208_completed_manifest_rows_match_original_assignments"] is True,
            "prior audit identity proof missing")
    require(all(archive["integrity"].values()), "prior archive integrity proof failed")
    require(audit["archive_crosscheck"]["archive_products"]["completed_manifest"]["sha256"] == PINNED["manifest"][1],
            "audit does not bind completed manifest")
    refs = {}
    def admit_ref(ref):
        old = refs.get(ref["path"])
        if old is not None:
            require(old["sha256"] == ref["sha256"], "conflicting bound evidence hashes")
        refs[ref["path"]] = verify_file(root, ref)
    for ref in inventory["v2_namespace_files"] + inventory["verified_input_files"]:
        admit_ref(ref)
    for row in manifest["cells"]:
        for ref in row["artifacts"].values():
            admit_ref(ref)
    orphan = archive["orphan"]
    validate_identity(orphan, registry[ORPHAN_INDEX])
    require(set(orphan["artifacts"]) == {"claim", "launch", "log", "ready"}, "unexpected orphan artifact")
    for ref in orphan["artifacts"].values():
        admit_ref(ref)
    require(orphan["status"] == "CLAIMED_INCOMPLETE" and orphan["termination_cause"] == "unknown",
            "orphan status/cause changed")
    require(orphan["worker_exit_record_present"] is False and orphan["completion_marker_present"] is False,
            "fabricated orphan completion/exit")
    _no_unknown_execution_files(root, inventory)
    # Queue cells cannot have appeared under an older execution namespace either.
    forbidden_ids = {row["cell_id"] for row in registry[208:]}
    allowed_orphan_paths = {ref["path"] for ref in orphan["artifacts"].values()}
    for relative in (PREFIX + "v1/operations", PREFIX + "v1_episodes", PREFIX + "recovery_v1", V2_NAMESPACE):
        for path in (root / relative).rglob("*"):
            if path.is_file() and path.stem in forbidden_ids:
                require(path.relative_to(root).as_posix() in allowed_orphan_paths,
                        "unknown future/orphan execution evidence; no production adapter")
    rows = []
    for assigned in registry:
        row = {**assigned, "evidence_kind": "PINNED_HISTORICAL_AUDIT", "status": "UNSTARTED"}
        if assigned["assignment_index"] < 208:
            prior = manifest["cells"][assigned["assignment_index"]]
            row.update(status="COMPLETE", result_sha256=prior["artifacts"]["result"]["sha256"],
                       exit_present=True, completion_present=True)
            if row["model_seed"] is not None:
                checks = {key: check() for key in CHECK_KEYS}
                if row["condition"] == "clean":
                    checks["same_model_clean"] = check("NOT_APPLICABLE", None, "SELF_REFERENCE")
                checks["full_execution"] = check("PASS", True, "PINNED_PRIOR_AUDIT_CONDITIONAL")
                row["integrity"] = checks
        elif row["cell_id"] == ORPHAN_ID:
            row.update(status="CLAIMED_INCOMPLETE", result_sha256=None,
                       exit_present=False, completion_present=False,
                       termination_cause="unknown", orphan_claim_bound=True)
        rows.append(row)
    result = _reconcile_validated_structure(rows, "PINNED_HISTORICAL_AUDIT")
    result.update({
        "historical_evidence_commit": ARCHIVE_COMMIT, "bindings": bindings,
        "historical_completed_manifest_immutable": True,
        "prior_integrity_audit_reused_not_recomputed_from_outcomes": True,
        "historical_failed_raw_flag": "UNCHANGED_BY_RAW_RESULT_HASH_NOT_REWRITTEN",
        "hashed_evidence_file_count": len(refs),
        "exact_unstarted_queue": {"count": 271, "first": registry[209]["cell_id"],
                                  "last": registry[-1]["cell_id"], "cell_ids": queue["cell_ids"],
                                  "orphan_excluded": True, "execution_authorized": False},
        "historical_completion_result_refs": [{"cell_id": row["cell_id"], "result": row["artifacts"]["result"]}
                                              for row in manifest["cells"]],
        "orphan_artifact_refs": deepcopy(orphan["artifacts"]),
    })
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--validate-current", action="store_true", required=True,
                        help="hash/read historical structural evidence; stdout only, no analysis")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(load_current_structure(args.repo_root), indent=2, sort_keys=True))
    except (StructuralError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"STRUCTURAL_VALIDATION_FAILED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
