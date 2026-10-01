"""Prospective V2 comparison-only recovery; frozen native execution is reused.

V1 files, both completed observations, and historical failed comparisons remain
immutable. Explicit scoped module hooks route the V1 one-cell native body and
its parent lifecycle through V2 authority, reference loading, canonical exact
comparisons, and this subprocess entrypoint. The hooks are restored on every
exit. Commissioning exercises the same matched-reference and parent-validation
path as the study, using separately authorized non-study assignments.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

import yaml
import run_vla_five_checkpoint_contrast_recovery as v1
import vla_contrast_recovery_canonical as canonical

ROOT = v1.ROOT
original = v1.original
ORIGINAL_SHA, FREEZE, INTERRUPTION = v1.ORIGINAL_SHA, v1.FREEZE, v1.INTERRUPTION
BASE = "774bcbf1836613581afc952908035406ce12556a"
V1_COMMIT = "5675afe193e0f5661043caa5c9aa43666b41470c"
DEFAULT_AMENDMENT = ROOT / "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v2.yaml"
PRIOR_AMENDMENT = "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v1.yaml"
SCHEDULE = tuple(original.schedule())
PRESERVED = {
    (12001, "ungated"): {"path": "artifacts/research/vla_five_checkpoint_contrast_v1_episodes/seed_12001_ungated.json",
                         "sha256": "7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d"},
    (12001, "model_42_clean"): {"path": "artifacts/research/vla_five_checkpoint_contrast_recovery_v1/episodes/seed_12001_model_42_clean.json",
                                "sha256": "a712f171b97e4de56525030a63fc48dcbf3dcd9d3556a2f3089f2bc44c44eb70"},
}
STATUSES = v1.STATUSES
sha, now, dump_new, cell_id = v1.sha, v1.now, v1.dump_new, v1.cell_id
native_returncode, stop_reason = v1.native_returncode, v1.stop_reason
resource_health_findings = v1.resource_health_findings
read_journal, scientific_integrity_failure = v1.read_journal, v1.scientific_integrity_failure
_V1 = {name: getattr(v1, name) for name in ("read_complete", "assert_frozen", "paths_for", "_worker", "launch_worker", "classify_cell")}


def relative(path):
    return str(Path(path).resolve().relative_to(ROOT.resolve()))


def paths_for(settings, seed, variant):
    namespace = ROOT / settings["outputs"]["namespace"]
    stem = cell_id(seed, variant)
    result = {name: namespace / name / f"{stem}.json" for name in (
        "episodes", "claims", "completed", "ready", "launches", "worker_exits", "missing", "child_telemetry", "errors")}
    result["predictions"] = namespace / "predictions" / f"{stem}.jsonl"
    result["log"] = namespace / "logs" / f"{stem}.log"
    result["parent_validation"] = namespace / "parent_validation" / f"{stem}.json"
    result["comparison_failure"] = namespace / "comparison_failures" / f"{stem}.json"
    return result


def _check_namespace(value):
    path = v1._check_namespace(value)
    previous = ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v1"
    if path == previous or path.is_relative_to(previous) or previous.is_relative_to(path):
        raise ValueError("V2 outputs must not overlap immutable V1 evidence")
    return path


def _prior_settings():
    path = ROOT / PRIOR_AMENDMENT
    settings = yaml.safe_load(path.read_text())
    settings.update(_mode="study", _amendment_path=PRIOR_AMENDMENT, _amendment_sha256=sha(path))
    return settings


def assert_frozen(settings):
    protocol = _V1["assert_frozen"](settings)
    canonical.protocol_identity({"path": relative(original.PROTOCOL), "sha256": ORIGINAL_SHA}, root=ROOT)
    for ref in PRESERVED.values():
        canonical.protocol_identity(ref, root=ROOT)
    # Validate without replacing the historical failed comparison record.
    _V1["read_complete"](protocol, _prior_settings(), 12001, "model_42_clean")
    return protocol


def validate_queue(queue):
    if (queue["assigned_total"] != 480 or queue["completed_count"] != 2 or queue["remaining_count"] != 478
            or [(row["seed"], row["variant"]) for row in queue["cells"]] != list(SCHEDULE[2:])):
        raise ValueError("V2 queue must retain480 and exclude exactly the two completed cells")
    if len(queue["assigned_cells"]) != 480 or queue["remaining_cells"] != queue["cells"]:
        raise ValueError("V2 assignment registry/remaining queue mismatch")
    if [(row["seed"], row["variant"]) for row in queue["assigned_cells"]] != list(SCHEDULE):
        raise ValueError("original480 order changed")
    for row in queue["cells"]:
        setting = original.variants()[row["variant"]]
        if (row["cell_id"] != cell_id(row["seed"], row["variant"]) or row["model_seed"] != setting["model_seed"]
                or row.get("condition", row.get("severity")) != setting["severity"]):
            raise ValueError("V2 queue changed identity/model/condition")
    if [(row["seed"], row["variant"]) for row in queue["completed_cells"]] != list(PRESERVED):
        raise ValueError("V2 completed registry must contain exactly both original observations")
    for row in queue["completed_cells"]:
        expected = PRESERVED[row["seed"], row["variant"]]
        if row["result"]["path"] != expected["path"] or row["result"]["sha256"] != expected["sha256"]:
            raise ValueError("a preserved completed result changed")
    return queue["cells"]


def _verify_reference(ref):
    canonical.protocol_identity(ref, root=ROOT)
    return json.loads((ROOT / ref["path"]).read_text())


def _require_protocol_equal(left, right):
    audit = canonical.compare_protocol_references(left, right, root=ROOT)
    if audit["passed"] is not True:
        raise ValueError("canonical protocol path/hash identities genuinely differ")
    return audit


def read_amendment(path=DEFAULT_AMENDMENT, *, check_files=True, require_remote=False):
    path = Path(path)
    settings = yaml.safe_load(path.read_text())
    if (settings["status"] != "FROZEN_READY_FOR_EXECUTION" or settings["original_protocol"]["sha256"] != ORIGINAL_SHA
            or settings["execution_freeze_commit"] != FREEZE or not settings["interruption_commit"].startswith(INTERRUPTION)
            or settings["v1_recovery_commit"] != V1_COMMIT or settings["prospective_stop_commit"] != BASE
            or settings["systemic_stop"]["maximum_native_missing"] != 2):
        raise ValueError("V2 amendment identity or systemic stop changed")
    _check_namespace(settings["outputs"]["namespace"])
    if not (ROOT / settings["outputs"]["visualization"]).resolve().is_relative_to((ROOT / settings["outputs"]["namespace"]).resolve()):
        raise ValueError("V2 visualization must remain inside its new namespace")
    queue = _verify_reference(settings["queue"])
    validate_queue(queue)
    _require_protocol_equal(queue["original_protocol"], settings["original_protocol"])
    prior = settings["prior_amendment"]
    if prior["path"] != PRIOR_AMENDMENT:
        raise ValueError("wrong prior operational amendment")
    canonical.protocol_identity(prior, root=ROOT)
    commissioning = settings["diagnostic_commissioning"]
    for label in ("manifest", "summary", "parent_reconciliation"):
        canonical.protocol_identity({"path": commissioning[f"{label}_path"], "sha256": commissioning[f"{label}_sha256"]}, root=ROOT)
    summary = json.loads((ROOT / commissioning["summary_path"]).read_text())
    parent = json.loads((ROOT / commissioning["parent_reconciliation_path"]).read_text())
    manifest = json.loads((ROOT / commissioning["manifest_path"]).read_text())
    if (manifest["implementation_sha256"] != settings["implementation_sha256"]
            or summary["manifest_sha256"] != commissioning["manifest_sha256"]
            or summary["output_namespace"] != manifest["output_namespace"]
            or parent["manifest_sha256"] != commissioning["manifest_sha256"]
            or parent["output_namespace"] != manifest["output_namespace"]
            or parent["recovery_authority"]["diagnostic_manifest_sha256"] != commissioning["manifest_sha256"]
            or parent["recovery_authority"]["mode"] != "commission"
            or summary["terminal"]["recovery_authority"] != parent["recovery_authority"]):
        raise ValueError("commissioning PASS belongs to different code, manifest, output namespace or authority")
    _require_protocol_equal(summary["parent_reconciliation"], {
        "path": commissioning["parent_reconciliation_path"], "sha256": commissioning["parent_reconciliation_sha256"]})
    if (summary["passed"] is not True or summary["clean_worker_exits"] < 20 or summary["native_terminations"] != 0
            or summary["full_path_parent_reconciliation_passed"] is not True or parent["passed"] is not True):
        raise ValueError("V2 full comparison-path commissioning did not pass")
    if check_files:
        assert_frozen(settings)
    settings.update(_mode="study", _amendment_path=relative(path), _amendment_sha256=sha(path))
    if require_remote:
        authority = original.require_pushed(original.read_protocol())
        head = authority["execution_commit"]
        subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT, check=True)
        protected = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT, text=True).splitlines())
        changed = set(subprocess.check_output(["git", "diff", "--name-only", BASE], cwd=ROOT, text=True).splitlines())
        if protected & changed:
            raise ValueError("V2 modified a frozen preexisting file")
        bindings = [relative(path), settings["queue"]["path"], prior["path"], *settings["implementation_sha256"],
                    *(commissioning[f"{label}_path"] for label in ("manifest", "summary", "parent_reconciliation"))]
        for source in bindings:
            blob = subprocess.check_output(["git", "show", f"{head}:{source}"], cwd=ROOT)
            if hashlib.sha256(blob).hexdigest() != sha(ROOT / source):
                raise ValueError(f"V2 operational freeze not pushed unchanged: {source}")
        settings["_authority"] = authority
    return settings


def read_commission_manifest(path):
    path = Path(path)
    manifest = json.loads(path.read_text())
    if manifest["classification"] != "NON_STUDY_DIAGNOSTIC" or manifest["original_protocol_sha256"] != ORIGINAL_SHA:
        raise ValueError("V2 commissioning requires explicit non-study authority")
    if set(manifest["original_protocol"]) != {"path", "sha256"}:
        raise ValueError("full commissioning must exercise loaded bytes assertion versus identity without bytes")
    cells = manifest["cells"]
    plan = [(row["seed"], row["variant"]) for row in cells]
    seeds = sorted({seed for seed, _ in plan})
    expected = [(seeds[0], variant) for variant in original.variants()] + [(seeds[1], variant) for variant in list(original.variants())[:4]] if len(seeds) == 2 else []
    if len(plan) != 20 or plan != expected or any(type(seed) is not int or seed in {s for s, _ in SCHEDULE} for seed in seeds):
        raise ValueError("V2 commissioning requires full16 plus first4 ordered nonstudy cells")
    audit = _verify_reference(manifest["reserved_seed_audit"])
    if (audit.get("status") != "PASS" or audit.get("approved_for_nonstudy_diagnostics") is not True
            or audit.get("confirmed_execution_collisions") != [] or audit.get("confirmed_model_seed_collisions") != []
            or audit.get("unresolved_seed_candidates") != [] or not set(seeds) <= set(audit.get("reserved_diagnostic_seeds", []))):
        raise ValueError("V2 nonstudy seeds lack explicit collision-free clearance")
    _check_namespace(manifest["output_namespace"])
    settings = {"_mode": "commission", "_manifest_path": relative(path), "_manifest_sha256": sha(path),
                "_authority": {"execution_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()},
                "outputs": {"namespace": manifest["output_namespace"], "visualization": manifest["output_namespace"] + "/visualization"},
                "implementation_sha256": manifest["implementation_sha256"],
                "original_protocol": manifest["original_protocol"], "commission_cells": cells,
                "systemic_stop": {"maximum_native_missing": 1}}
    _require_protocol_equal(manifest["original_protocol"], {"path": relative(original.PROTOCOL), "sha256": ORIGINAL_SHA})
    assert_frozen(settings)
    return settings


def _authority(settings):
    return {"parent_commit": settings["_authority"]["execution_commit"], "original_protocol_sha256": ORIGINAL_SHA,
            "amendment_sha256": settings.get("_amendment_sha256"),
            "diagnostic_manifest_sha256": settings.get("_manifest_sha256"), "mode": settings["_mode"]}


def read_complete(protocol, settings, seed, variant):
    key = seed, variant
    if settings["_mode"] == "study" and key in PRESERVED:
        canonical.protocol_identity(PRESERVED[key], root=ROOT)
        if key == SCHEDULE[0]:
            return original.read_complete(protocol, seed, variant)
        return _V1["read_complete"](protocol, _prior_settings(), seed, variant)
    return _V1["read_complete"](protocol, settings, seed, variant)


def classify_cell(protocol, settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) in PRESERVED:
        read_complete(protocol, settings, seed, variant)
        return "COMPLETE"
    with operational_hooks():
        return _V1["classify_cell"](protocol, settings, seed, variant)


def result_reference(settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) in PRESERVED:
        return copy.deepcopy(PRESERVED[seed, variant])
    path = paths_for(settings, seed, variant)["episodes"]
    return {"path": relative(path), "sha256": sha(path)}


def comparison_operands(first, second):
    """Exactly the operands tested by frozen isolation_pair, with common prefixes."""
    traces = (first["isolation"]["controller_render_trace"], second["isolation"]["controller_render_trace"])
    common = min(map(len, traces))
    by_phase = {decision["expected_phase"]: decision for decision in first["decisions"]}
    shared = [(by_phase[decision["expected_phase"]], decision) for decision in second["decisions"] if decision["expected_phase"] in by_phase]

    def operand(row, trace, column):
        boundaries = []
        for pair in shared:
            decision = pair[column]
            boundaries.append({key: decision[key] for key in ("expected_phase", "control_step_index", "simulation_seconds", "controller_prefix", "execution_prefix")}
                              | {"raw_rgb_sha256": decision["image_transform"]["raw_rgb_sha256"]})
        return {"initial_qpos_sha256": row["initial_qpos_sha256"], "randomization": row["randomization"],
                "common_controller_render_prefix": trace[:common], "common_gate_boundaries": boundaries}

    return operand(first, traces[0], 0), operand(second, traces[1], 1)


def isolation_view(row):
    """Only fields consumed by frozen isolation_pair, copied for comparison."""
    decisions = [{key: decision[key] for key in ("expected_phase", "control_step_index", "simulation_seconds",
                                                "controller_prefix", "execution_prefix")}
                 | {"image_transform": {"raw_rgb_sha256": decision["image_transform"]["raw_rgb_sha256"]}}
                 for decision in row["decisions"]]
    return canonical.canonical_json({"initial_qpos_sha256": row["initial_qpos_sha256"],
                                     "randomization": row["randomization"], "decisions": decisions,
                                     "isolation": {"controller_render_trace": row["isolation"]["controller_render_trace"]}})


def _raw_failure_operand(value):
    try:
        return canonical.raw_snapshot(value)
    except Exception:
        return {"type": f"{type(value).__module__}.{type(value).__qualname__}", "unrepresentable_raw_repr": repr(value),
                "no_canonical_value_substituted": True}


def _matched_isolation(frozen, protocol, settings, row):
    """Same real reference-reload/canonical comparison path in both modes."""
    loaded_protocol = {"path": relative(original.PROTOCOL), "sha256": sha(original.PROTOCOL), "bytes": original.PROTOCOL.stat().st_size}
    expected_protocol = settings["original_protocol"]
    protocol_audit = None
    try:
        protocol_audit = canonical.compare_protocol_references(loaded_protocol, expected_protocol, root=ROOT)
        if protocol_audit["passed"] is not True:
            raise ValueError("canonical protocol identities genuinely differ after evaluation")
    except Exception:
        dump_new(paths_for(settings, row["seed"], row["variant"])["comparison_failure"], {
            "cell_id": cell_id(row["seed"], row["variant"]), "kind": "post_evaluation_protocol_identity_failure",
            "raw_left": loaded_protocol, "raw_right": expected_protocol, "verified_comparison": protocol_audit,
            "returned_evaluation_result": row, "traceback": traceback.format_exc(),
            "no_outcome_rewrite_or_automatic_normalization": True})
        raise
    validation = {"schema_version": "mise.research.vla-contrast-comparison-validation.v2",
                  "protocol_identity": protocol_audit, "matched_references": {}, "historical_results_unchanged": True}
    row["v2_comparison_validation"] = validation
    if row["model_seed"] is None:
        return {}, []
    seed, model = row["seed"], row["model_seed"]
    references = {"shared_ungated": "ungated"}
    if row["severity"] != "clean":
        references["same_model_clean"] = f"model_{model}_clean"
    available, unavailable, observed = {}, [], {}
    for label, variant in references.items():
        reference = read_complete(protocol, settings, seed, variant)
        if reference is None:
            status = classify_cell(protocol, settings, seed, variant)
            if status not in STATUSES[1:3]:
                raise ValueError("required earlier reference is neither complete nor technical-missing")
            unavailable.append({"reference": label, "cell_id": cell_id(seed, variant), "status": status})
            continue
        observed[label] = reference
        left, right = comparison_operands(reference, row)
        audit = None
        try:
            audit = canonical.compare_metadata(left, right)
            compared = frozen.isolation_pair(isolation_view(reference), isolation_view(row))
        except Exception:
            dump_new(paths_for(settings, row["seed"], row["variant"])["comparison_failure"], {
                "cell_id": cell_id(row["seed"], row["variant"]), "kind": "canonical_comparison_construction_failure",
                "reference_label": label, "raw_left": _raw_failure_operand(left), "raw_right": _raw_failure_operand(right),
                "comparison_if_constructed": audit, "returned_evaluation_result": row,
                "traceback": traceback.format_exc(), "no_outcome_rewrite_or_automatic_normalization": True})
            raise
        validation["matched_references"][label] = {"reference": result_reference(settings, seed, variant),
                                                    "comparison": audit, "isolation": compared}
        if compared["passed"] != audit["passed"]:
            dump_new(paths_for(settings, row["seed"], row["variant"])["comparison_failure"], {
                "cell_id": cell_id(row["seed"], row["variant"]), "kind": "canonical_and_frozen_comparator_disagreement",
                "reference_label": label, "comparison": audit, "frozen_isolation": compared,
                "returned_evaluation_result": row, "no_outcome_rewrite_or_automatic_normalization": True})
            raise ValueError("canonical audit disagrees with unchanged frozen isolation comparator")
        available[label] = compared
    if row["gate_rejection"] is None and "shared_ungated" in observed:
        keys = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps", "recovery_attempts",
                "simulation_seconds", "success", "independent_full_task_success")
        first = {key: observed["shared_ungated"][key] for key in keys}
        second = {key: row[key] for key in keys}
        audit = canonical.compare_metadata(first, second)
        mismatches = [key for key in keys if canonical.canonicalize(first[key]) != canonical.canonicalize(second[key])]
        available["shared_ungated_complete_execution"] = {"passed": not mismatches, "mismatched_fields": mismatches}
        validation["complete_execution"] = audit
    return available, unavailable


@contextmanager
def operational_hooks():
    """Replace only operational dispatch globals, never a source file or model."""
    replacements = {"__file__": __file__, "ROOT": ROOT, "read_amendment": read_amendment,
                    "read_commission_manifest": read_commission_manifest, "assert_frozen": assert_frozen,
                    "read_complete": read_complete, "paths_for": paths_for, "_matched_isolation": _matched_isolation,
                    "_authority": _authority}
    previous = {name: getattr(v1, name) for name in replacements}
    try:
        for name, value in replacements.items():
            setattr(v1, name, value)
        yield
    finally:
        for name, value in previous.items():
            setattr(v1, name, value)


def _worker(launch_path):
    # No native imports. The V1 body independently checks pushed V2 authority
    # after its PID/CLAIM handshake, before model/environment initialization.
    launch = json.loads(Path(launch_path).read_text())
    if launch["mode"] == "study" and (launch["seed"], launch["variant"]) not in SCHEDULE[2:]:
        raise ValueError("V2 cannot execute either preserved cell or a replacement")
    with operational_hooks():
        return _V1["_worker"](launch_path)


def launch_worker(protocol, settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) not in SCHEDULE[2:]:
        raise ValueError("V2 scheduler cannot rerun a preserved completed cell")
    with operational_hooks():
        return _V1["launch_worker"](protocol, settings, seed, variant)


def _accounting(protocol, settings, cells):
    counts = Counter(classify_cell(protocol, settings, seed, variant) for seed, variant in cells)
    return {status: counts[status] for status in STATUSES}


def collect(settings, *, resume=False):
    protocol = assert_frozen(settings)
    study = settings["_mode"] == "study"
    cells = list(SCHEDULE[2:]) if study else [(cell["seed"], cell["variant"]) for cell in settings["commission_cells"]]
    population = list(SCHEDULE) if study else cells
    namespace = ROOT / settings["outputs"]["namespace"]
    namespace.mkdir(parents=True, exist_ok=True)
    if (namespace / "terminal.json").exists():
        raise RuntimeError("V2 terminal state exists; no automatic resumption")
    if not resume and any(paths_for(settings, seed, variant)["launches"].exists() for seed, variant in cells):
        raise FileExistsError("V2 prior launches exist; explicit resume validates/skips only")
    import reconcile_vla_five_checkpoint_contrast_recovery_v2 as reconciliation
    native_count, stop = 0, None
    for seed, variant in cells:
        paths = paths_for(settings, seed, variant)
        path = paths["worker_exits"]
        attempted = any(paths[name].exists() for name in ("launches", "claims", "worker_exits"))
        if attempted and not paths["parent_validation"].is_file():
            raise RuntimeError("Prior V2 attempt lacks its durable parent validation; preserve evidence and do not resume")
        if paths["parent_validation"].exists() and not path.is_file():
            raise RuntimeError("Prior V2 parent validation lacks its worker exit; preserve evidence and do not resume")
        if path.exists():
            event = json.loads(path.read_text())
            validation = json.loads(paths["parent_validation"].read_text())
            if (validation.get("cell_id") != cell_id(seed, variant)
                    or type(validation.get("passed")) is not bool):
                raise ValueError("Prior V2 parent validation identity/status changed; do not resume")
            native_count += int(event["native_termination"])
            row = read_complete(protocol, settings, seed, variant)
            stop = stop_reason(event, row, native_count, settings["systemic_stop"]["maximum_native_missing"])
            if validation["passed"] is False:
                stop = stop or "v2_parent_reconciliation_mismatch"
            elif validation != reconciliation.validate_parent_cell(protocol, settings, seed, variant):
                raise ValueError("Prior V2 parent validation no longer matches its evidence; do not resume")
            if stop:
                break
    with (namespace / "execution.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (ROOT / protocol["outputs"]["operations"] / "execution.lock").open("a") as original_lock:
            fcntl.flock(original_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with (ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v1/execution.lock").open("a") as previous_lock:
                fcntl.flock(previous_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                for seed, variant in cells:
                    if stop:
                        break
                    status = classify_cell(protocol, settings, seed, variant)
                    if status != "UNSTARTED":
                        continue
                    assert_frozen(settings)
                    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() != settings["_authority"]["execution_commit"]:
                        raise ValueError("V2 execution HEAD changed")
                    event, row = launch_worker(protocol, settings, seed, variant)
                    native_count += int(event["native_termination"])
                    stop = stop_reason(event, row, native_count, settings["systemic_stop"]["maximum_native_missing"])
                    try:
                        validation = reconciliation.validate_parent_cell(protocol, settings, seed, variant)
                        dump_new(paths_for(settings, seed, variant)["parent_validation"], validation)
                        if validation["passed"] is not True:
                            stop = stop or "v2_parent_reconciliation_mismatch"
                    except Exception:
                        dump_new(paths_for(settings, seed, variant)["parent_validation"], {
                            "passed": False, "cell_id": cell_id(seed, variant), "traceback": traceback.format_exc(),
                            "raw_evidence_retained": True, "no_rerun": True})
                        stop = stop or "v2_parent_reconciliation_mismatch"
                    print(json.dumps({"cell_id": cell_id(seed, variant), "status": classify_cell(protocol, settings, seed, variant),
                                      "returncode": event["returncode"], "success": row["success"] if row else None,
                                      "first_rejected_phase": row["gate_rejection"]["expected_phase"] if row and row["gate_rejection"] else None,
                                      "native_termination_count": native_count, "stop_reason": stop}), flush=True)
    counts = _accounting(protocol, settings, population)
    terminal = {"status": "PROSPECTIVE_STOP" if stop else "QUEUE_EXHAUSTED", "reason": stop, "at": now(),
                "assigned_total": 480 if study else len(cells), "counts": counts, "native_termination_count": native_count,
                "recovery_authority": _authority(settings), "no_rerun_or_replacement": True,
                "no_further_execution_authorized": True, "preserved_previous_completions": 2 if study else 0}
    dump_new(namespace / "terminal.json", terminal)
    if not study:
        try:
            parent = reconciliation.validate_commissioning(protocol, settings, cells)
        except Exception:
            parent = {"passed": False, "traceback": traceback.format_exc(), "classification": "NON_STUDY_DIAGNOSTIC"}
        dump_new(namespace / "parent_reconciliation.json", parent)
        exits = [json.loads(paths_for(settings, seed, variant)["worker_exits"].read_text()) for seed, variant in cells
                 if paths_for(settings, seed, variant)["worker_exits"].exists()]
        clean = sum(event["returncode"] == 0 and event["valid_completion"] and event["process_cleanup_verified"] for event in exits)
        parent_ref = {"path": relative(namespace / "parent_reconciliation.json"), "sha256": sha(namespace / "parent_reconciliation.json")}
        summary = {"classification": "NON_STUDY_DIAGNOSTIC", "passed": not stop and clean == len(cells) and parent["passed"] is True,
                   "workers_assigned": len(cells), "workers_attempted": len(exits), "clean_worker_exits": clean,
                   "output_namespace": settings["outputs"]["namespace"],
                   "native_terminations": native_count, "full_path_parent_reconciliation_passed": parent["passed"] is True,
                   "parent_reconciliation": parent_ref, "manifest_sha256": settings["_manifest_sha256"], "terminal": terminal,
                   "scientific_inference": "none; actual fixture episodes validate lifecycle and full comparison boundaries only",
                   "worker_exit_files": [{"path": relative(paths_for(settings, seed, variant)["worker_exits"]),
                                          "sha256": sha(paths_for(settings, seed, variant)["worker_exits"])} for seed, variant in cells
                                         if paths_for(settings, seed, variant)["worker_exits"].exists()],
                   "success_or_class_accuracy_required": False}
        dump_new(namespace / "summary.json", summary)
    return terminal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--validate-only", action="store_true")
    group.add_argument("--study", action="store_true")
    group.add_argument("--commission", action="store_true")
    group.add_argument("--worker-launch", help=argparse.SUPPRESS)
    parser.add_argument("--amendment", type=Path, default=DEFAULT_AMENDMENT)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.worker_launch:
        return _worker(args.worker_launch)
    if args.commission:
        if args.manifest is None:
            parser.error("--commission requires --manifest")
        settings = read_commission_manifest(args.manifest)
    else:
        settings = read_amendment(args.amendment, require_remote=args.study)
    if args.validate_only:
        print("V2 immutable evidence, canonical protocol identity, queue and authority valid; no native execution.")
        return 0
    terminal = collect(settings, resume=args.resume)
    if args.commission:
        summary = json.loads((ROOT / settings["outputs"]["namespace"] / "summary.json").read_text())
        if summary["passed"] is not True:
            return 2
    return 0 if terminal["status"] == "QUEUE_EXHAUSTED" else 2


if __name__ == "__main__":
    sys.exit(main())
