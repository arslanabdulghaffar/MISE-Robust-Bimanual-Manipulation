"""V4 production recovery mechanics; study execution needs separate authority.

The frozen V1 single-cell native body and parent process lifecycle are reused
through exception-safe operational hooks. No model or simulator is imported by
this module. V5 readiness with execution_authorized:false is NOT execution
authority. Commissioning and any later authorized study use the same bundle
admission, canonical comparisons, worker, and parent machinery.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager, ExitStack
import copy
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback

import yaml
import run_vla_five_checkpoint_contrast_recovery as v1
import run_vla_five_checkpoint_contrast_recovery_v2 as v2
import reconcile_vla_five_checkpoint_contrast_recovery_v4 as structural
import vla_contrast_recovery_canonical as canonical

ROOT = v1.ROOT
original = v1.original
ORIGINAL_SHA = v1.ORIGINAL_SHA
BASE = "5409abdfe775d84707371bc7ed78fc71571ed1b4"
DEFAULT_AMENDMENT = ROOT / "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml"
NAMESPACE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v4"
COMMISSION_NAMESPACE = NAMESPACE + "_commission"
V4_READINESS_REF = {"path": "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v4.yaml",
                    "sha256": "e7ae2a24a5dbadf366e6417dc9d97d2cd82dc362584739c2f0dbbd499cb744d1"}
REQUIRED_SOURCES = {
    "scripts/run_vla_five_checkpoint_contrast_recovery.py",
    "scripts/run_vla_five_checkpoint_contrast_recovery_v2.py",
    "scripts/run_vla_five_checkpoint_contrast_recovery_v4.py",
    "scripts/reconcile_vla_five_checkpoint_contrast_recovery.py",
    "scripts/reconcile_vla_five_checkpoint_contrast_recovery_v2.py",
    "scripts/reconcile_vla_five_checkpoint_contrast_recovery_v4.py",
    "scripts/vla_contrast_recovery_v4_admission.py",
    "scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py",
    "scripts/vla_contrast_recovery_canonical.py",
}
ORPHAN = (12014, "ungated")
SCHEDULE = tuple(original.schedule())
FUTURE = SCHEDULE[209:]
STATUSES = (*v1.STATUSES, "CLAIMED_INCOMPLETE")
sha, now, cell_id = v1.sha, v1.now, v1.cell_id
dump_new = v1.dump_new
native_returncode = v1.native_returncode
resource_health_findings = v1.resource_health_findings
read_journal = v1.read_journal
comparison_operands, isolation_view = v2.comparison_operands, v2.isolation_view
_FROZEN = {name: getattr(v1, name) for name in
           ("_worker", "launch_worker", "read_complete", "classify_cell", "dump_new")}


def require(value, message):
    if not value:
        raise ValueError(message)


def relative(path):
    return str(Path(path).resolve().relative_to(ROOT.resolve()))


def _bound(ref):
    canonical.protocol_identity(ref, root=ROOT)
    return ref


def _json_ref(ref):
    _bound(ref)
    return json.loads((ROOT / ref["path"]).read_text())


def require_original_protocol(ref):
    require(ref.get("path") == structural.PINNED["protocol"][0]
            and ref.get("sha256") == ORIGINAL_SHA, "original protocol path/SHA identity changed")


def paths_for(settings, seed, variant):
    base = ROOT / settings["outputs"]["namespace"]
    stem = cell_id(seed, variant)
    paths = {name: base / name / f"{stem}.json" for name in
             ("episodes", "claims", "completed", "ready", "launches", "worker_exits",
              "missing", "child_telemetry", "errors", "parent_validation")}
    paths.update(predictions=base / "predictions" / f"{stem}.jsonl",
                 log=base / "logs" / f"{stem}.log",
                 comparison_failure=base / "comparison_failures" / f"{stem}.json")
    return paths


def assignment_for(settings, seed, variant):
    if settings["_mode"] == "study":
        candidates = structural.assignments()
    else:
        candidates = settings["commission_cells"]
    matches = [row for row in candidates if (row["seed"], row["variant"]) == (seed, variant)]
    require(len(matches) == 1, "cell is not a unique registered assignment")
    return copy.deepcopy(matches[0])


def _commission_registry(plan, protocol):
    records = []
    for index, (seed, variant) in enumerate(plan):
        setting = original.variants()[variant]
        model = setting["model_seed"]
        checkpoint = copy.deepcopy(protocol["models"]["checkpoints"][model]) if model is not None else None
        records.append({"assignment_index": index, "cell_id": cell_id(seed, variant),
                        "seed": seed, "variant": variant, "model_seed": model,
                        "condition": setting["severity"], "severity": setting["severity"],
                        "checkpoint": checkpoint, "checkpoint_sha256": checkpoint["sha256"] if checkpoint else None})
    return records


def validate_queue(queue):
    structural.validate_queue(queue["cells"])
    require(queue["cell_ids"] == [cell_id(*key) for key in FUTURE], "future queue identities/order changed")
    require(len(queue["cells"]) == 271 and ORPHAN not in FUTURE, "queue contains orphan or changed size")
    return queue["cells"]


def _history_manifest():
    path, digest = structural.PINNED["manifest"]
    manifest = _json_ref({"path": path, "sha256": digest})
    require(manifest["completed"] == 208 and len(manifest["cells"]) == 208, "historical population changed")
    for row, expected in zip(manifest["cells"], structural.assignments()[:208]):
        structural.validate_identity(row, expected)
    return manifest


def assert_frozen(settings):
    protocol = original.read_protocol()
    require(sha(original.PROTOCOL) == ORIGINAL_SHA, "frozen protocol changed")
    require(REQUIRED_SOURCES <= set(settings["implementation_sha256"]), "incomplete prospective implementation binding")
    for path, expected in settings["implementation_sha256"].items():
        require(sha(ROOT / path) == expected, f"bound operational source changed: {path}")
    for path, digest in structural.PINNED.values():
        _bound({"path": path, "sha256": digest})
    _bound(V4_READINESS_REF)
    # Hash historical result bytes without decoding scientific values.
    for row in _history_manifest()["cells"]:
        _bound(row["artifacts"]["result"])
    inventory_path, inventory_sha = structural.PINNED["inventory"]
    inventory = _json_ref({"path": inventory_path, "sha256": inventory_sha})
    expected_files = {ref["path"] for ref in inventory["v2_namespace_files"]}
    old_namespace = ROOT / structural.V2_NAMESPACE
    actual_files = set()
    for path in old_namespace.rglob("*"):
        require(not path.is_symlink(), "symlink in historical execution namespace")
        if path.is_file():
            actual_files.add(relative(path))
    require(actual_files == expected_files, "historical namespace changed or orphan completion/exit fabricated")
    _bound(settings["orphan_reference_binding"]["claim"])
    return protocol


def _check_namespace(namespace, mode):
    expected = NAMESPACE if mode == "study" else COMMISSION_NAMESPACE
    require(namespace == expected, "unexpected or historical output namespace")
    path = ROOT / namespace
    require(not any(p.is_symlink() for p in [path, *path.parents] if p != ROOT.parent),
            "symlink output namespace")


def _authority(settings):
    return {"parent_commit": settings["_authority"]["execution_commit"],
            "original_protocol_sha256": ORIGINAL_SHA,
            "amendment_sha256": settings.get("_amendment_sha256"),
            "diagnostic_manifest_sha256": settings.get("_manifest_sha256"),
            "execution_authority_sha256": settings.get("_execution_authority_sha256"),
            "mode": settings["_mode"]}


def _validate_orphan_binding(binding, mode, mock_seed=None):
    require(set(binding) == {"seed", "cell_id", "kind", "claim"}, "orphan binding shape changed")
    expected_seed = 12014 if mode == "study" else mock_seed
    require(type(binding["seed"]) is int and binding["seed"] == expected_seed
            and binding["cell_id"] == cell_id(expected_seed, "ungated"), "wrong orphan reference identity")
    _bound(binding["claim"])
    if mode == "study":
        require(binding["kind"] == "PERMANENT_STUDY_ORPHAN"
                and binding["claim"]["path"] == "artifacts/research/vla_five_checkpoint_contrast_recovery_v2/claims/seed_12014_ungated.json"
                and binding["claim"]["sha256"] == "fccdf9174c2fa88e8487934d7cf3a8e4240a9ea7b43223fae344e5436004a23a",
                "permanent orphan binding changed")
    else:
        mock = _json_ref(binding["claim"])
        require(binding["kind"] == "NON_STUDY_MOCK_ORPHAN" and expected_seed not in structural.SEEDS
                and mock["classification"] == "NON_STUDY_MOCK_ORPHAN"
                and mock["cell_id"] == binding["cell_id"] and mock["seed"] == expected_seed
                and mock["scientific_outcome"] is None and mock["actual_worker_claim"] is False,
                "commissioning orphan is not an explicit non-study mock")


def read_commission_manifest(path, *, check_files=True):
    path = Path(path)
    manifest = json.loads(path.read_text())
    require(manifest["classification"] == "NON_STUDY_DIAGNOSTIC"
            and manifest["base_research_commit"] == BASE
            and manifest["original_protocol_sha256"] == ORIGINAL_SHA,
            "commissioning authority changed")
    require(set(manifest["original_protocol"]) == {"path", "sha256"}, "commission must exercise asymmetric protocol byte assertion")
    require_original_protocol(manifest["original_protocol"])
    _bound(manifest["original_protocol"])
    _bound(manifest["author_approval"])
    audit = _json_ref(manifest["reserved_seed_audit"])
    plan = [(row["seed"], row["variant"]) for row in manifest["cells"]]
    seeds = list(dict.fromkeys(seed for seed, _ in plan))
    require(len(seeds) == 2 and all(type(seed) is int and seed not in structural.SEEDS for seed in seeds),
            "commissioning must use two reserved non-study seeds")
    variants = list(original.variants())
    expected = [(seeds[0], variant) for variant in variants[:5]] + [(seeds[1], variant) for variant in variants[1:]]
    require(plan == expected and len(plan) == 20, "commissioning exact normal5 plus orphan15 plan changed")
    require(audit["status"] == "PASS" and audit["approved_for_nonstudy_diagnostics"] is True
            and set(seeds) <= set(audit["reserved_diagnostic_seeds"])
            and audit["confirmed_execution_collisions"] == [] and audit["confirmed_model_seed_collisions"] == []
            and audit["unresolved_seed_candidates"] == [], "commissioning seed collision clearance failed")
    _check_namespace(manifest["output_namespace"], "commission")
    _validate_orphan_binding(manifest["orphan_reference_binding"], "commission", seeds[1])
    protocol = original.read_protocol(check_files=False)
    require(manifest["cells"] == _commission_registry(plan, protocol), "commissioning assignment/checkpoint metadata changed")
    settings = {"_mode": "commission", "_manifest_path": relative(path), "_manifest_sha256": sha(path),
                "_authority": {"execution_commit": BASE},
                "original_protocol": manifest["original_protocol"], "implementation_sha256": manifest["implementation_sha256"],
                "outputs": {"namespace": manifest["output_namespace"], "visualization": manifest["output_namespace"] + "/visualization"},
                "commission_cells": manifest["cells"], "orphan_reference_binding": manifest["orphan_reference_binding"],
                "systemic_stop": {"new_native_termination_count": 0, "maximum_native_missing": 1},
                "prospective_study_native_policy": {"baseline": 0, "threshold": 2}}
    # The recorded commissioning authority remains BASE. Descendant HEADs may
    # revalidate it read-only; collect/private-worker still require exact HEAD.
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=ROOT, check=True)
    if check_files:
        assert_frozen(settings)
    return settings


def _execution_sidecar(settings, path, *, verify_pushed=True):
    """No sidecar is created here; only future explicit author approval can supply it."""
    sidecar_path = Path(path)
    authorization = json.loads(sidecar_path.read_text())
    require(authorization["schema_version"] == "mise.research.contrast-v4-execution-authority.v1"
            and authorization["status"] == "AUTHORIZED_EXACT_FUTURE_SEGMENT"
            and authorization["execution_authorized"] is True, "future study execution is not separately authorized")
    expected = {"path": settings["_amendment_path"], "sha256": settings["_amendment_sha256"]}
    require(authorization["readiness_amendment"] == expected
            and authorization["original_protocol"] == settings["original_protocol"]
            and authorization["future_queue"] == settings["queue"]
            and authorization["implementation_sha256"] == settings["implementation_sha256"]
            and authorization["output_namespace"] == NAMESPACE
            and authorization["structural_base_commit"] == BASE
            and type(authorization["new_native_termination_count"]) is int and authorization["new_native_termination_count"] == 0
            and type(authorization["native_termination_stop_threshold"]) is int and authorization["native_termination_stop_threshold"] == 2,
            "future authority changed bound readiness, queue, code, namespace or stop policy")
    approval = authorization["author_approval"]
    _bound(approval)
    require(authorization["author_approval_scope"] == "EXECUTE_EXACT_271_ORIGINAL_UNSTARTED_CELLS"
            and (approval["path"], approval["sha256"]) != (settings["author_approval"]["path"], settings["author_approval"]["sha256"]),
            "preparation approval is not future execution approval")
    if not verify_pushed:
        # READY must not wait for model-byte hashes or a network operation.
        # This metadata-only capability cannot be used by parent collect/launch.
        # The frozen child re-enters the full pushed gate after CLAIM/GO.
        settings.update(_authority={"execution_commit": subprocess.check_output(
                            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()},
                        _execution_authority_path=relative(sidecar_path),
                        _execution_authority_sha256=sha(sidecar_path),
                        _execution_authority_preflight_only=True,
                        _scientific_analysis_authorized=False)
        return
    pushed = original.require_pushed(original.read_protocol())
    head = pushed["execution_commit"]
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT, check=True)
    readiness_commit = authorization["readiness_commit"]
    require(isinstance(readiness_commit, str) and len(readiness_commit) == 40
            and all(c in "0123456789abcdef" for c in readiness_commit), "missing exact readiness commit")
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, readiness_commit], cwd=ROOT, check=True)
    subprocess.run(["git", "merge-base", "--is-ancestor", readiness_commit, head], cwd=ROOT, check=True)
    readiness_blob = subprocess.check_output(["git", "show", f"{readiness_commit}:{settings['_amendment_path']}"], cwd=ROOT)
    require(hashlib.sha256(readiness_blob).hexdigest() == settings["_amendment_sha256"], "V5 bytes absent from readiness commit")
    sources = {**settings["implementation_sha256"], settings["_amendment_path"]: settings["_amendment_sha256"],
               settings["queue"]["path"]: settings["queue"]["sha256"],
               relative(sidecar_path): sha(sidecar_path), approval["path"]: approval["sha256"]}
    for source, digest in sources.items():
        blob = subprocess.check_output(["git", "show", f"{head}:{source}"], cwd=ROOT)
        require(hashlib.sha256(blob).hexdigest() == digest, "future authority/code not prospectively pushed unchanged")
    settings.update(_authority=pushed, _execution_authority_path=relative(sidecar_path),
                    _execution_authority_sha256=sha(sidecar_path),
                    _execution_authority_preflight_only=False,
                    _scientific_analysis_authorized=authorization.get("scientific_analysis_authorized") is True)


def read_amendment(path=DEFAULT_AMENDMENT, *, check_files=True, require_remote=False, execution_authority=None):
    path = Path(path)
    settings = yaml.safe_load(path.read_text())
    require(settings["status"] == "READY_FOR_AUTHOR_EXECUTION_REVIEW" and settings["execution_authorized"] is False,
            "only immutable V5 readiness can underlie a separate future execution authority")
    require(settings["original_protocol"]["sha256"] == ORIGINAL_SHA
            and type(settings["systemic_stop"]["new_native_termination_count"]) is int
            and settings["systemic_stop"]["new_native_termination_count"] == 0
            and type(settings["systemic_stop"]["maximum_native_missing"]) is int
            and settings["systemic_stop"]["maximum_native_missing"] == 2,
            "readiness protocol or native-event policy changed")
    require_original_protocol(settings["original_protocol"])
    if require_remote and execution_authority is None:
        raise PermissionError("V5 execution_authorized:false; separate future author authority is required")
    _check_namespace(settings["outputs"]["namespace"], "study")
    validate_queue(_json_ref(settings["queue"]))
    _validate_orphan_binding(settings["orphan_reference_binding"], "study")
    commissioning = settings["diagnostic_commissioning"]
    manifest, summary, parent = (_json_ref(commissioning[label]) for label in
                                 ("manifest", "summary", "parent_reconciliation"))
    require(manifest["implementation_sha256"] == settings["implementation_sha256"]
            and manifest["output_namespace"] == COMMISSION_NAMESPACE
            and summary["manifest_sha256"] == commissioning["manifest"]["sha256"]
            and parent["manifest_sha256"] == commissioning["manifest"]["sha256"]
            and summary["parent_reconciliation"]["path"] == commissioning["parent_reconciliation"]["path"]
            and summary["parent_reconciliation"]["sha256"] == commissioning["parent_reconciliation"]["sha256"],
            "commissioning belongs to different code, manifest, namespace or reconciliation")
    require(summary["passed"] is True and summary["workers_assigned"] == 20
            and summary["clean_worker_exits"] == 20 and summary["native_terminations"] == 0
            and summary["full_path_parent_reconciliation_passed"] is True
            and parent["passed"] is True and parent["completed_workers"] == 20
            and parent["real_production_admission_path"] is True
            and parent["mock_orphan_gated_cells"] == 15,
            "exact production/orphan commissioning did not pass")
    settings.update(_mode="study", _amendment_path=relative(path), _amendment_sha256=sha(path))
    if execution_authority is not None:
        _execution_sidecar(settings, execution_authority, verify_pushed=require_remote)
    if check_files:
        assert_frozen(settings)
    return settings


def result_reference(settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) in SCHEDULE[:208]:
        rows = _history_manifest()["cells"]
        return copy.deepcopy(rows[SCHEDULE.index((seed, variant))]["artifacts"]["result"])
    path = paths_for(settings, seed, variant)["episodes"]
    return {"path": relative(path), "sha256": sha(path)}


def read_complete(protocol, settings, seed, variant):
    if settings["_mode"] == "study" and (seed, variant) == ORPHAN:
        return None
    if settings["_mode"] == "study" and (seed, variant) in SCHEDULE[:208]:
        row = _json_ref(result_reference(settings, seed, variant))["result"]
        return original.validate_row(row, seed, variant, protocol)
    with operational_hooks(settings):
        row = _FROZEN["read_complete"](protocol, settings, seed, variant)
    if row is not None:
        expected = assignment_for(settings, seed, variant)
        require(type(row.get("assignment_index")) is int and row["assignment_index"] == expected["assignment_index"],
                "completed row assignment index changed")
    return row


def classify_cell(protocol, settings, seed, variant):
    if settings["_mode"] == "study":
        if (seed, variant) == ORPHAN:
            _validate_orphan_binding(settings["orphan_reference_binding"], "study")
            return "CLAIMED_INCOMPLETE"
        if (seed, variant) in SCHEDULE[:208]:
            _bound(result_reference(settings, seed, variant))
            return "COMPLETE"
    with operational_hooks(settings):
        return _FROZEN["classify_cell"](protocol, settings, seed, variant)


def _matched_isolation(frozen, protocol, settings, row):
    from vla_contrast_recovery_v4_admission import derive_matched_validation
    row["assignment_index"] = assignment_for(settings, row["seed"], row["variant"])["assignment_index"]
    try:
        derived = derive_matched_validation(protocol, settings, row)
    except Exception:
        dump_new(paths_for(settings, row["seed"], row["variant"])["comparison_failure"], {
            "cell_id": cell_id(row["seed"], row["variant"]), "kind": "v4_matched_integrity_derivation_failure",
            "returned_evaluation_result": row, "traceback": traceback.format_exc(), "no_rerun_or_repair": True})
        raise
    row["v4_comparison_validation"] = derived["v4_comparison_validation"]
    return derived["matched_isolation"], derived["matched_reference_unavailable"]


def scientific_integrity_failure(row, settings):
    if (row["runner_exception"] is not None or row["direct_object_write"]
            or row["isolation"]["all_gate_raw_inputs_unchanged"] is not True
            or row["isolation"]["all_gate_inputs_disjoint"] is not True):
        return True
    for label, check in row["matched_isolation"].items():
        binding = settings["orphan_reference_binding"]
        unavailable = {"status": "UNAVAILABLE_BOUND_SECONDARY_ORPHAN", "passed": None,
                       "reference_cell_id": binding["cell_id"]}
        if (row["seed"] == binding["seed"] and row["model_seed"] is not None
                and label in ("shared_ungated", "shared_ungated_complete_execution")):
            if check != unavailable:
                return True
            continue
        if check.get("passed") is True:
            continue
        return True
    cross = row.get("v4_comparison_validation", {}).get("cross_gated_initialization")
    if row["seed"] == settings["orphan_reference_binding"]["seed"] and row["model_seed"] is not None:
        if "shared_ungated" not in row["matched_isolation"] or not cross:
            return True
    return bool(cross and cross.get("passed") is not True)


def _dump_with_assignment(settings, path, value):
    value = copy.deepcopy(value)
    if isinstance(value, dict) and "cell_id" in value:
        candidates = [row for row in (structural.assignments() if settings["_mode"] == "study" else settings["commission_cells"])
                      if row["cell_id"] == value["cell_id"]]
        require(len(candidates) == 1, "publication has unregistered cell identity")
        value["assignment_index"] = candidates[0]["assignment_index"]
    elif isinstance(value, dict) and "seed" in value and "variant" in value:
        value["assignment_index"] = assignment_for(settings, value["seed"], value["variant"])["assignment_index"]
    if isinstance(value, dict) and "result" in value and isinstance(value["result"], dict):
        row = value["result"]
        index = assignment_for(settings, row["seed"], row["variant"])["assignment_index"]
        value["assignment_index"] = index
        row["assignment_index"] = index
    if isinstance(value, dict) and "mode" in value and "outputs" in value:
        value["execution_authority_path"] = settings.get("_execution_authority_path")
    _FROZEN["dump_new"](path, value)


@contextmanager
def operational_hooks(settings):
    replacements = {"__file__": __file__, "ROOT": ROOT, "paths_for": paths_for,
                    "read_complete": read_complete, "read_commission_manifest": read_commission_manifest,
                    "read_amendment": lambda path, **kwargs: read_amendment(
                        path, execution_authority=settings.get("_execution_authority_path"), **kwargs),
                    "assert_frozen": assert_frozen, "_authority": _authority, "_matched_isolation": _matched_isolation,
                    "scientific_integrity_failure": lambda row: scientific_integrity_failure(row, settings),
                    "dump_new": lambda path, value: _dump_with_assignment(settings, path, value)}
    previous = {key: getattr(v1, key) for key in replacements}
    try:
        for key, value in replacements.items():
            setattr(v1, key, value)
        yield
    finally:
        for key, value in previous.items():
            setattr(v1, key, value)


def _worker(launch_path):
    launch = json.loads(Path(launch_path).read_text())
    if launch["mode"] == "commission":
        # Keep READY lightweight; the unchanged child independently rehashes the
        # complete authority after durable CLAIM/GO and before native imports.
        settings = read_commission_manifest(ROOT / launch["manifest_path"], check_files=False)
    elif launch["mode"] == "study":
        require((launch["seed"], launch["variant"]) in FUTURE, "cannot execute historical completion/orphan/replacement")
        require(launch.get("execution_authority_path"), "private study worker lacks separate execution approval")
        settings = read_amendment(ROOT / launch["amendment_path"], check_files=False, require_remote=False,
                                  execution_authority=ROOT / launch["execution_authority_path"])
    else:
        raise ValueError("unknown worker mode")
    assignment_for(settings, launch["seed"], launch["variant"])
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            == settings["_authority"]["execution_commit"], "private worker execution HEAD differs from its authority")
    with operational_hooks(settings):
        return _FROZEN["_worker"](launch_path)


def launch_worker(protocol, settings, seed, variant):
    assignment_for(settings, seed, variant)
    if settings["_mode"] == "study":
        require((seed, variant) in FUTURE and settings.get("_execution_authority_sha256")
                and settings.get("_execution_authority_preflight_only") is False,
                "study cell is preserved/orphan/unapproved")
    queue = list(FUTURE) if settings["_mode"] == "study" else [
        (row["seed"], row["variant"]) for row in settings["commission_cells"]]
    attempted = preflight_namespace(settings, queue)
    require(len(attempted) < len(queue) and (seed, variant) == queue[len(attempted)],
            "direct launch is not the next exact unstarted queue cell")
    with operational_hooks(settings):
        return _FROZEN["launch_worker"](protocol, settings, seed, variant)


def stop_reason(event, row, native_count, maximum_native, settings):
    with operational_hooks(settings):
        return v1.stop_reason(event, row, native_count, maximum_native)


def preflight_namespace(settings, cells, *, allow_terminal=False):
    """Refuse unknown files and out-of-order attempts before any next CLAIM."""
    _check_namespace(settings["outputs"]["namespace"], settings["_mode"])
    require(len(set(cells)) == len(cells), "duplicate queued cell")
    expected = list(FUTURE) if settings["_mode"] == "study" else [
        (row["seed"], row["variant"]) for row in settings["commission_cells"]]
    require(list(cells) == expected, "execution queue was skipped, replaced or reordered")
    base = ROOT / settings["outputs"]["namespace"]
    allowed = {path for key in cells for path in paths_for(settings, *key).values()}
    allowed.add(base / "execution.lock")
    if allow_terminal:
        allowed.update(base / name for name in ("terminal.json", "parent_reconciliation.json", "summary.json"))
    for path in base.rglob("*"):
        require(not path.is_symlink(), "symlink in execution namespace")
        if path.is_file():
            require(path in allowed, "unknown/unassigned/orphan execution artifact")
    for path in allowed:
        require(not path.exists() or path.is_file(), "execution file replaced by a directory")
    attempted = [key for key in cells if any(path.exists() for path in paths_for(settings, *key).values())]
    require(attempted == list(cells)[:len(attempted)], "attempts are not an exact ordered queue prefix")
    return attempted


def collect(settings, *, resume=False):
    from vla_contrast_recovery_v4_admission import validate_parent_cell, validate_commissioning
    study = settings["_mode"] == "study"
    if study:
        require(settings.get("_execution_authority_sha256") and settings.get("_execution_authority_preflight_only") is False,
                "no separate future execution authority")
    protocol = assert_frozen(settings)
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            == settings["_authority"]["execution_commit"], "collection execution HEAD differs from its authority")
    cells = list(FUTURE) if study else [(c["seed"], c["variant"]) for c in settings["commission_cells"]]
    base = ROOT / settings["outputs"]["namespace"]
    base.mkdir(parents=True, exist_ok=True)
    require(not (base / "terminal.json").exists(), "terminal exists; no automatic restart")
    attempted = preflight_namespace(settings, cells)
    require(resume or not attempted, "prior attempt exists; no automatic rerun")
    native_count, stopped = 0, None
    for seed, variant in attempted:
        paths = paths_for(settings, seed, variant)
        require(paths["parent_validation"].is_file() and paths["worker_exits"].is_file(),
                "unexpected orphan/attempt lacks parent/exit; preserve and STOP")
        parent = json.loads(paths["parent_validation"].read_text())
        require(parent == validate_parent_cell(protocol, settings, seed, variant), "saved parent validation mismatch")
        event = json.loads(paths["worker_exits"].read_text())
        native_count += int(event["native_termination"])
        row = read_complete(protocol, settings, seed, variant)
        stopped = stop_reason(event, row, native_count, settings["systemic_stop"]["maximum_native_missing"], settings)
        if parent.get("passed") is not True:
            stopped = stopped or "parent_reconciliation_mismatch"
        if stopped:
            break
    with ExitStack() as locks:
        for index, path in enumerate((base / "execution.lock", ROOT / protocol["outputs"]["operations"] / "execution.lock",
                                      ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v1/execution.lock",
                                      ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v2/execution.lock")):
            # Historical locks must already exist; never repair archived paths.
            handle = locks.enter_context(path.open("a" if index == 0 else "r+"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for seed, variant in cells:
            if stopped:
                break
            preflight_namespace(settings, cells)
            if classify_cell(protocol, settings, seed, variant) != "UNSTARTED":
                paths = paths_for(settings, seed, variant)
                require(paths["parent_validation"].is_file() and paths["worker_exits"].is_file(),
                        "non-unstarted cell lacks validated parent/exit")
                require(json.loads(paths["parent_validation"].read_text()) == validate_parent_cell(protocol, settings, seed, variant),
                        "non-unstarted parent proof changed")
                continue
            assert_frozen(settings)
            require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
                    == settings["_authority"]["execution_commit"], "execution HEAD changed")
            event, row = launch_worker(protocol, settings, seed, variant)
            native_count += int(event["native_termination"])
            stopped = stop_reason(event, row, native_count, settings["systemic_stop"]["maximum_native_missing"], settings)
            try:
                parent = validate_parent_cell(protocol, settings, seed, variant)
                dump_new(paths_for(settings, seed, variant)["parent_validation"], parent)
                if parent["passed"] is not True:
                    stopped = stopped or "parent_reconciliation_mismatch"
            except Exception:
                dump_new(paths_for(settings, seed, variant)["parent_validation"], {
                    "passed": False, "cell_id": cell_id(seed, variant), "traceback": traceback.format_exc(),
                    "raw_evidence_retained": True, "no_rerun": True})
                stopped = stopped or "parent_reconciliation_mismatch"
            print(json.dumps({"cell_id": cell_id(seed, variant), "status": classify_cell(protocol, settings, seed, variant),
                              "returncode": event["returncode"], "native_termination_count": native_count,
                              "stop_reason": stopped, "scientific_values_not_reported": True}), flush=True)
    population = SCHEDULE if study else cells
    counts = Counter(classify_cell(protocol, settings, seed, variant) for seed, variant in population)
    terminal = {"status": "PROSPECTIVE_STOP" if stopped else "QUEUE_EXHAUSTED", "reason": stopped,
                "at": now(), "assigned_total": 480 if study else 20, "counts": dict(counts),
                "native_termination_count": native_count, "native_event_counter_initial_value": 0,
                "recovery_authority": _authority(settings), "no_rerun_or_replacement": True,
                "preserved_previous_completions": 208 if study else 0,
                "no_further_execution_authorized": True}
    dump_new(base / "terminal.json", terminal)
    if not study:
        try:
            parent = validate_commissioning(protocol, settings, cells)
        except Exception:
            parent = {"passed": False, "classification": "NON_STUDY_DIAGNOSTIC", "traceback": traceback.format_exc()}
        dump_new(base / "parent_reconciliation.json", parent)
        exits = [json.loads(paths_for(settings, *key)["worker_exits"].read_text()) for key in cells
                 if paths_for(settings, *key)["worker_exits"].exists()]
        clean = sum(e["returncode"] == 0 and e["valid_completion"] and e["process_cleanup_verified"] for e in exits)
        summary = {"classification": "NON_STUDY_DIAGNOSTIC", "passed": not stopped and clean == 20 and parent["passed"] is True,
                   "workers_assigned": 20, "workers_attempted": len(exits), "clean_worker_exits": clean,
                   "native_terminations": native_count, "full_path_parent_reconciliation_passed": parent["passed"] is True,
                   "manifest_sha256": settings["_manifest_sha256"], "output_namespace": settings["outputs"]["namespace"],
                   "parent_reconciliation": {"path": relative(base / "parent_reconciliation.json"), "sha256": sha(base / "parent_reconciliation.json")},
                   "terminal": terminal, "success_or_class_accuracy_required": False,
                   "scientific_outcome_analysis": False, "study_cells_executed": 0,
                   "nonstudy_model_inference_performed": any(
                       paths_for(settings, *key)["predictions"].exists()
                       and paths_for(settings, *key)["predictions"].stat().st_size > 0 for key in cells),
                   "scope": "Actual non-study native/model commissioning; no study execution or scientific outcome analysis."}
        dump_new(base / "summary.json", summary)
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
    parser.add_argument("--execution-authority", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.worker_launch:
        return _worker(args.worker_launch)
    if args.commission:
        require(args.manifest is not None and args.execution_authority is None, "commission needs manifest only")
        settings = read_commission_manifest(args.manifest)
    else:
        settings = read_amendment(args.amendment, require_remote=args.study, execution_authority=args.execution_authority)
    if args.validate_only:
        print("V5 readiness/provenance valid; no execution or scientific analysis authorized.")
        return 0
    terminal = collect(settings, resume=args.resume)
    if args.commission:
        summary = json.loads((ROOT / settings["outputs"]["namespace"] / "summary.json").read_text())
        return 0 if summary["passed"] is True else 2
    return 0 if terminal["status"] == "QUEUE_EXHAUSTED" else 2


if __name__ == "__main__":
    sys.exit(main())
