"""Read-only saved-metadata diagnosis of the prospective Experiment-B stop.

This does not import or execute a model/simulator, repair a result, change the
frozen comparator, or authorize resumption. Only a new audit is published.
"""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path

import run_vla_five_checkpoint_contrast as original

ROOT = original.ROOT
NAMESPACE = ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v1"
OUTPUT = NAMESPACE / "stop_metadata_audit.json"


def audit():
    if OUTPUT.exists():
        raise FileExistsError("Never overwrite the retained metadata diagnosis")
    original.read_protocol()  # File hashes only; no model deserialization.
    paths = {
        "preserved_control": ROOT / "artifacts/research/vla_five_checkpoint_contrast_v1_episodes/seed_12001_ungated.json",
        "new_completed_cell": NAMESPACE / "episodes/seed_12001_model_42_clean.json",
        "terminal": NAMESPACE / "terminal.json",
        "worker_exit": NAMESPACE / "worker_exits/seed_12001_model_42_clean.json",
        "frozen_evaluator": ROOT / "scripts/run_vla_closed_loop_contrast.py",
        "frozen_environment_constructor": ROOT / "src/mise/full_task.py",
        "frozen_recovery_runner": ROOT / "scripts/run_vla_five_checkpoint_contrast_recovery.py",
        "audit_implementation": Path(__file__).resolve(),
    }
    refs = {key: {"path": str(path.relative_to(ROOT)), "sha256": original.sha(path)} for key, path in paths.items()}
    old = json.loads(paths["preserved_control"].read_text())["result"]
    new = json.loads(paths["new_completed_cell"].read_text())["result"]
    terminal = json.loads(paths["terminal"].read_text())
    worker = json.loads(paths["worker_exit"].read_text())
    if (terminal["status"], terminal["reason"], terminal["counts"]["COMPLETE"], terminal["counts"]["UNSTARTED"]) != (
            "PROSPECTIVE_STOP", "scientific_integrity_failure", 2, 478):
        raise ValueError("Unexpected terminal population; this audit is scoped to the retained first-cell stop")
    if worker["returncode"] != 2 or worker["native_termination"] or not worker["valid_completion"]:
        raise ValueError("Not the recorded deliberate post-completion integrity exit")
    # Compile only the existing pure comparison function, never import the native
    # evaluation module. Its source file remains byte-unchanged and hash-bound.
    tree = ast.parse(paths["frozen_evaluator"].read_text())
    comparator = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "isolation_pair")
    namespace = {}
    exec(compile(ast.Module(body=[comparator], type_ignores=[]), str(paths["frozen_evaluator"]), "exec"), namespace)
    compare = namespace["isolation_pair"]
    json_pair = compare(old, new)
    reconstructed = copy.deepcopy(new)
    reconstructed["randomization"]["object_offsets_m"] = {
        name: tuple(values) for name, values in new["randomization"]["object_offsets_m"].items()
    }
    mixed_pair = compare(old, reconstructed)
    recorded = new["matched_isolation"]["shared_ungated"]
    if not json_pair["passed"] or mixed_pair != recorded or recorded["initial_environment_mismatches"] != ["randomization"]:
        raise ValueError("Source-derived type-only reconstruction did not reproduce the retained mismatch exactly")
    fields = ("initial_qpos_sha256", "randomization", "action_sha256", "physics_qpos_sha256", "control_steps",
              "completed_steps", "recovery_attempts", "simulation_seconds", "success", "independent_full_task_success")
    equalities = {key: old[key] == new[key] for key in fields}
    equalities["all_controller_render_records"] = old["isolation"]["controller_render_trace"] == new["isolation"]["controller_render_trace"]
    if not all(equalities.values()):
        raise ValueError("A retained numeric/physical parity field differs; do not claim type-only evidence")
    source = paths["frozen_environment_constructor"].read_text()
    if "offsets = {name: tuple(float(value)" not in source:
        raise ValueError("Executed constructor does not support the asserted runtime representation")
    result = {
        "schema_version": "mise.research.vla-contrast-recovery-stop-metadata-audit.v1",
        "classification": "POSTHOC_READ_ONLY_METADATA_DIAGNOSIS_NOT_A_STUDY_EPISODE",
        "status": "SOURCE_DERIVED_TYPE_MISMATCH_REPRODUCED_WITHOUT_NATIVE_EXECUTION",
        "sources": refs,
        "original_native_crash_root_cause": "UNKNOWN",
        "current_stop": {"reason": terminal["reason"], "native_fault": False,
                         "worker_returncode": 2, "valid_completion_retained": True,
                         "recorded_integrity_failures": 1, "recorded_comparison": recorded},
        "source_derived_diagnosis": "Fresh object_offsets_m values are tuples; JSON-loaded reference offsets are lists. Frozen direct dictionary inequality rejects those equal-number but different-type values.",
        "runtime_type_reconstruction_scope": "Types follow the hash-bound executed constructor and evaluator; this is not another runtime observation or physical replay.",
        "type_only_paths": [f"randomization.object_offsets_m.{name}" for name in sorted(new["randomization"]["object_offsets_m"])],
        "saved_json_field_equalities": equalities,
        "both_saved_JSON_rows_comparison": json_pair,
        "source_derived_tuple_candidate_vs_JSON_reference_comparison": mixed_pair,
        "reconstructed_comparison_exactly_equals_retained_flag": mixed_pair == recorded,
        "original_failure_flag_modified": False,
        "commissioning_coverage_gap": "Non-study mode returns empty matched-isolation checks; the JSON-reference versus runtime-tuple boundary was not exercised. Synthetic fixtures did not cover this tuple/list round trip.",
        "observed_new_gate_decisions": [{key: decision[key] for key in ("decision_index", "expected_phase", "predicted_phase", "legal_set", "accepted")}
                                        for decision in new["decisions"]],
        "scientific_rows_reevaluated": 0,
        "model_or_simulator_execution": False,
        "result_or_frozen_source_modified": False,
        "resumption_authorized": False,
        "scope": "The observed population remains 2 COMPLETE and 478 UNSTARTED out of480. Preserve the stop; no estimator, correction or rerun is authorized by this audit.",
        "category_count_caveat": "The retained row has failure_category=success despite a failed matched-isolation flag. A zero mixed_other count does not mean zero integrity findings.",
    }
    if any(original.sha(path) != refs[key]["sha256"] for key, path in paths.items()):
        raise ValueError("A source changed during the read-only diagnosis")
    original.dump_new(OUTPUT, result)
    return result


if __name__ == "__main__":
    result = audit()
    print(json.dumps({"status": result["status"], "retained_integrity_failures": 1, "native_execution": False, "resumption_authorized": False}))
