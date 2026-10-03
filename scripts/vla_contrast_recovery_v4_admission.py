"""Source-bound V4 future-completion admission, with no scientific estimation.

Historical results are byte-hashed and attested by their committed audit. They
are not decoded by commissioning or population accounting. The analysis loader
decodes historical gated results only AFTER separately authorized full450
admission. All frozen files remain unchanged.
"""
from __future__ import annotations

import ast
from collections import Counter
from contextlib import contextmanager
import copy
from datetime import datetime
import hashlib
import json
from pathlib import Path

import reconcile_vla_five_checkpoint_contrast_recovery_v4 as structure
import vla_contrast_recovery_canonical as canonical

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "scripts/vla_contrast_recovery_v4_admission.py"
UNAVAILABLE = "UNAVAILABLE_BOUND_SECONDARY_ORPHAN"
FULL_FIELDS = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps", "recovery_attempts",
               "simulation_seconds", "success", "independent_full_task_success")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def runner_module():
    import run_vla_five_checkpoint_contrast_recovery_v4
    return run_vla_five_checkpoint_contrast_recovery_v4


def dependencies():
    # These modules define pure validators. No estimator is invoked and no
    # Torch, MuJoCo, simulator or trained-model module is imported on this path.
    import reconcile_vla_five_checkpoint_contrast_recovery_v2
    return reconcile_vla_five_checkpoint_contrast_recovery_v2


def _ref(path, inventory=None):
    path = Path(path)
    relative = str(path.relative_to(ROOT))
    require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT.resolve()),
            f"missing/unsafe evidence: {relative}")
    for parent in path.parents:
        if parent == ROOT:
            break
        require(not parent.is_symlink(), "symlink evidence ancestor")
    data = path.read_bytes()
    ref = {"path": relative, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    if inventory is not None:
        require(relative not in inventory or inventory[relative] == ref, "evidence mutated during admission")
        inventory[relative] = ref
    return ref


def _bound(ref):
    require(not Path(ref["path"]).is_absolute() and ".." not in Path(ref["path"]).parts, "unsafe bound path")
    observed = _ref(ROOT / ref["path"])
    require(observed["sha256"] == ref["sha256"] and ("bytes" not in ref or observed["bytes"] == ref["bytes"]),
            f"bound evidence hash/length mismatch: {ref['path']}")
    return observed


def _assert_settings(protocol, settings):
    runner = runner_module()
    verified = runner.assert_frozen(settings)
    require(verified == protocol, "admission protocol differs from frozen source")
    sources = settings["implementation_sha256"]
    require(SOURCE_PATH in sources, "completion adapter not prospectively source-bound")
    _bound({"path": SOURCE_PATH, "sha256": sources[SOURCE_PATH]})
    require(settings["_mode"] in ("study", "commission"), "unknown admission scope")
    if settings["_mode"] == "study":
        # The runner checks the future signed-off source/queue/namespace sidecar.
        require(settings.get("_execution_authority_path"), "explicit future execution authority missing")
        verified_settings = runner.read_amendment(ROOT / settings["_amendment_path"], require_remote=True,
                                                 execution_authority=ROOT / settings["_execution_authority_path"])
    else:
        verified_settings = runner.read_commission_manifest(ROOT / settings["_manifest_path"])
    require(runner._authority(verified_settings) == runner._authority(settings)
            and verified_settings["outputs"] == settings["outputs"]
            and verified_settings["implementation_sha256"] == sources,
            "caller settings lack matching source-bound authority")
    semantics = ["original_protocol", "orphan_reference_binding", "systemic_stop"]
    semantics += ["commission_cells"] if settings["_mode"] == "commission" else ["queue", "_scientific_analysis_authorized"]
    for key in semantics:
        require(settings.get(key) == verified_settings.get(key), f"caller changed source-bound settings: {key}")


def _orphan(settings, seed):
    binding = settings["orphan_reference_binding"]
    if seed != binding["seed"]:
        return None
    require(binding["cell_id"] == f"seed_{seed}_ungated", "orphan binding identity mismatch")
    _bound(binding["claim"])
    if settings["_mode"] == "study":
        require(seed == 12014 and binding["cell_id"] == structure.ORPHAN_ID
                and binding["kind"] == "PERMANENT_STUDY_ORPHAN", "wrong permanent orphan")
        require(binding["claim"]["sha256"] == "fccdf9174c2fa88e8487934d7cf3a8e4240a9ea7b43223fae344e5436004a23a",
                "permanent orphan claim changed")
    else:
        require(seed not in structure.SEEDS and binding["kind"] == "NON_STUDY_MOCK_ORPHAN",
                "commission orphan binding must be non-study mock")
    return binding


def _typed_audit(saved, expected):
    v2 = dependencies()
    for key in ("passed", "canonical_left", "canonical_right", "normalization", "no_numeric_tolerance"):
        require(saved[key] == expected[key], f"canonical audit drift: {key}")
    for side in ("left", "right"):
        decoded = v2._decode_raw_snapshot(saved[f"raw_{side}"])
        require(canonical.canonical_json(canonical.canonicalize(decoded)) == saved[f"canonical_{side}"],
                "typed worker operands disagree with canonical operands")


def derive_matched_validation(protocol, settings, row, recorded=None):
    """Same exact comparisons before publication and after JSON round-trip.

    ``recorded`` is checked against recomputed operands, never accepted as a
    boolean assertion. A missing required reference other than the one bound
    secondary orphan is an integrity error.
    """
    runner, v2 = runner_module(), dependencies()
    protocol_ref = settings["original_protocol"]
    observed_protocol = _bound(protocol_ref)
    identity = {key: observed_protocol[key] for key in ("path", "sha256")}
    protocol_audit = canonical.compare_protocol_references(observed_protocol, identity, root=ROOT)
    validation = {"schema_version": "mise.research.vla-contrast-comparison-validation.v4",
                  "protocol_identity": protocol_audit, "matched_references": {},
                  "historical_results_unchanged": True}
    matched, missing, references = {}, [], {}
    model, seed = row["model_seed"], row["seed"]
    orphan = _orphan(settings, seed) if model is not None else None
    requested = {"shared_ungated": "ungated"} if model is not None else {}
    if model is not None and row["severity"] != "clean":
        requested["same_model_clean"] = f"model_{model}_clean"
    for label, variant in requested.items():
        if label == "shared_ungated" and orphan is not None:
            unavailable = {"status": UNAVAILABLE, "passed": None, "reference_cell_id": orphan["cell_id"]}
            matched[label] = unavailable
            missing.append({"reference": label, "cell_id": orphan["cell_id"], "status": UNAVAILABLE,
                            "binding": copy.deepcopy(orphan["claim"]), "passed": None})
            continue
        reference = runner.read_complete(protocol, settings, seed, variant)
        require(reference is not None, f"required matched reference incomplete: {seed}/{variant}")
        reference_ref = runner.result_reference(settings, seed, variant)
        _bound(reference_ref)
        references[label] = reference
        first, second = runner.isolation_view(reference), runner.isolation_view(row)
        compared = v2.legacy.frozen._isolation_pair(first, second)
        left, right = runner.comparison_operands(reference, row)
        audit = canonical.compare_metadata(left, right)
        require(compared["passed"] == audit["passed"], "frozen/canonical comparison disagreement")
        matched[label] = compared
        validation["matched_references"][label] = {"reference": reference_ref, "comparison": audit, "isolation": compared}
    if model is not None and row["gate_rejection"] is None:
        if orphan is not None:
            matched["shared_ungated_complete_execution"] = {
                "status": UNAVAILABLE, "passed": None, "reference_cell_id": orphan["cell_id"]}
        else:
            first = {key: references["shared_ungated"][key] for key in FULL_FIELDS}
            second = {key: row[key] for key in FULL_FIELDS}
            audit = canonical.compare_metadata(first, second)
            mismatches = [key for key in FULL_FIELDS if canonical.canonicalize(first[key]) != canonical.canonicalize(second[key])]
            matched["shared_ungated_complete_execution"] = {"passed": not mismatches, "mismatched_fields": mismatches}
            validation["complete_execution"] = audit
    if orphan is not None:
        if row["variant"] == "model_42_clean":
            cross = {"status": "ANCHOR_SELF", "passed": True, "anchor_cell_id": f"seed_{seed}_model_42_clean",
                     "scope": "reference identity only; intrinsic initialization validation remains mandatory"}
        else:
            anchor = runner.read_complete(protocol, settings, seed, "model_42_clean")
            require(anchor is not None, "all15 initialization anchor incomplete")
            anchor_ref = runner.result_reference(settings, seed, "model_42_clean")
            _bound(anchor_ref)
            audit = canonical.compare_metadata(
                {key: anchor[key] for key in ("initial_qpos_sha256", "randomization")},
                {key: row[key] for key in ("initial_qpos_sha256", "randomization")})
            cross = {"status": "COMPARED_TO_GATED_ANCHOR", "passed": audit["passed"],
                     "anchor_cell_id": f"seed_{seed}_model_42_clean", "anchor_ref": anchor_ref, "comparison": audit}
        validation["cross_gated_initialization"] = cross
    if recorded is not None:
        require(set(recorded) == set(validation), "worker comparison metadata fields changed")
        require(recorded["schema_version"] == validation["schema_version"]
                and recorded["historical_results_unchanged"] is True, "worker comparison authority changed")
        require(recorded["protocol_identity"] == validation["protocol_identity"], "protocol byte-boundary audit changed")
        require(set(recorded["matched_references"]) == set(validation["matched_references"]), "missing/extra matched reference")
        for label, expected in validation["matched_references"].items():
            saved = recorded["matched_references"][label]
            require(saved["reference"] == expected["reference"] and saved["isolation"] == expected["isolation"],
                    "matched reference hash/prefix disagreement")
            _typed_audit(saved["comparison"], expected["comparison"])
        if "complete_execution" in validation:
            _typed_audit(recorded["complete_execution"], validation["complete_execution"])
        if "cross_gated_initialization" in validation:
            saved, expected = recorded["cross_gated_initialization"], validation["cross_gated_initialization"]
            require({k: v for k, v in saved.items() if k != "comparison"}
                    == {k: v for k, v in expected.items() if k != "comparison"}, "cross15 initialization evidence changed")
            if "comparison" in expected:
                _typed_audit(saved["comparison"], expected["comparison"])
        require(row["matched_isolation"] == matched and row["matched_reference_unavailable"] == missing,
                "raw matched evidence changed; orphan PASS is forbidden")
    return {"matched_isolation": matched, "matched_reference_unavailable": missing, "v4_comparison_validation": validation}


def _intrinsic_extraction():
    """Compile exact frozen per-row intrinsic loop prefix, not an estimator.

    The full file digest, outer function, loop target/iterator, prefix start,
    and boundary assignment are checked. No scientific validator statement is
    rewritten or removed within the selected intrinsic prefix. Cross-reference
    checks are separately recomputed by derive_matched_validation.
    """
    v2 = dependencies()
    path = ROOT / structure.ANALYZER_SOURCE["path"]
    _bound(structure.ANALYZER_SOURCE)
    tree = ast.parse(path.read_text())
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "validate_rows")
    loops = [node for node in function.body if isinstance(node, ast.For)
             and ast.unparse(node.target) == "((seed, variant), row)"
             and ast.unparse(node.iter) == "indexed.items()"]
    require(len(loops) == 1, "frozen intrinsic loop AST shape changed")
    loop = loops[0]
    boundary = [i for i, node in enumerate(loop.body) if isinstance(node, ast.Assign)
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "references"]
    require(len(boundary) == 1 and boundary[0] > 10, "frozen intrinsic boundary changed")
    prefix = loop.body[:boundary[0]]
    require(ast.unparse(prefix[0]) == "runner.validate_row(row, seed, variant, protocol)"
            and ast.unparse(prefix[1]) == "validate_episode(row, variant, seed, validation_protocol)", "frozen validator prefix changed")
    parameters = [node for node in function.body if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == "validation_protocol" for target in node.targets)]
    require(len(parameters) == 1, "frozen canonical command validation parameter changed")
    wrapper = ast.parse("def intrinsic(protocol, row):\n    seed, variant = row['seed'], row['variant']\n").body[0]
    wrapper.body.extend(copy.deepcopy(parameters + prefix))
    module = ast.fix_missing_locations(ast.Module(body=[wrapper], type_ignores=[]))
    namespace = {"runner": v2.legacy.frozen.runner, "validate_episode": v2.legacy.frozen.validate_episode,
                 "_digest": v2.legacy.frozen._digest, "_finite_nonnegative": v2.legacy.frozen._finite_nonnegative}
    exec(compile(module, str(path) + ":intrinsic-only", "exec"), namespace)
    audit = {"source": {key: structure.ANALYZER_SOURCE[key] for key in ("path", "sha256")}, "function": "validate_rows",
             "selected_prefix_statements": len(prefix), "selection_ends_before": "references",
             "selected_ast_sha256": hashlib.sha256(ast.dump(ast.Module(body=prefix, type_ignores=[]), include_attributes=False).encode()).hexdigest(),
             "selected_statements_unchanged": True, "frozen_module_definitions_imported": True,
             "numerical_estimator_called": False}
    return namespace["intrinsic"], audit


def _derive_validation(protocol, settings, row, inventory):
    matched = derive_matched_validation(protocol, settings, row, row["v4_comparison_validation"])
    intrinsic, extraction = _intrinsic_extraction()
    intrinsic(protocol, row)
    require(row["model_call_start_index_in_worker"] == (0 if row["model_seed"] is not None else None),
            "worker executed prior model calls")
    for value in [row["action_sha256"], row["physics_qpos_sha256"], row["initial_qpos_sha256"]]:
        require(isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value),
                "invalid action/physics/initialization hash")
    evidence = matched["v4_comparison_validation"]
    checks = [value["passed"] for value in matched["matched_isolation"].values() if value.get("status") != UNAVAILABLE]
    if "cross_gated_initialization" in evidence:
        checks.append(evidence["cross_gated_initialization"]["passed"])
    return {"schema_version": "mise.research.contrast-v4-parent-comparison-validation.v1",
            "cell_id": f"seed_{row['seed']}_{row['variant']}", "passed": all(item is True for item in checks),
            "intrinsic_passed": True, "intrinsic_extraction": extraction,
            "derived_matched_isolation": matched["matched_isolation"],
            "unavailable_references": matched["matched_reference_unavailable"],
            "matched_references": evidence["matched_references"],
            "cross_gated_initialization": evidence.get("cross_gated_initialization"),
            "raw_record_modified": False}


@contextmanager
def _hooks():
    v2 = dependencies()
    changes = {"runner_module": runner_module, "derive_validation": _derive_validation, "ROOT": ROOT}
    old = {key: getattr(v2, key) for key in changes}
    try:
        for key, value in changes.items():
            setattr(v2, key, value)
        yield v2
    finally:
        for key, value in old.items():
            setattr(v2, key, value)


def _validate_future_cell(protocol, settings, seed, variant):
    runner = runner_module()
    assignment = runner.assignment_for(settings, seed, variant)
    require(assignment["cell_id"] != structure.ORPHAN_ID, "fabricated orphan completion forbidden")
    if settings["_mode"] == "study":
        require(assignment in structure.assignments()[209:], "completed/replacement cell outside exact future queue")
    else:
        require(seed not in structure.SEEDS, "study identity in commissioning")
    inventory = {}
    with _hooks() as v2:
        cell = v2._read_new_cell(protocol, settings, seed, variant, inventory)
    paths = runner.paths_for(settings, seed, variant)
    if cell["status"] == "COMPLETE":
        required = {"ready", "claim", "launch", "result", "completion", "predictions", "worker_exit", "child_telemetry", "log"}
        require(required <= set(cell["artifacts"]), "complete cell lacks required provenance/lifecycle evidence")
        require(cell["validation"]["passed"] is True, "scientific integrity/prefix mismatch")
        event = cell["worker_exit"]
        require(event["process_cleanup_verified"] is True and event["ending_process_after_exit"] is None,
                "process cleanup unverifiable")
        require(not event["resource_health_findings"], "positive resource warning/stale GPU process")
        require(event["parent_error"] is None and not event["parent_errors"], "parent handshake/publication error")
        require(event["returncode"] == 0 or event["native_termination"] is True, "non-native worker error")
        require(event["go_sent"] is True and event["completion_validation_error"] is None, "GO/completion publication mismatch")
        for label, key in (("ready", "ready"), ("claim", "claims"), ("launch", "launches"),
                           ("result", "episodes"), ("completion", "completed"),
                           ("worker_exit", "worker_exits"), ("child_telemetry", "child_telemetry")):
            document = json.loads(paths[key].read_text())
            require(type(document["assignment_index"]) is int and document["assignment_index"] == assignment["assignment_index"],
                    f"{label} assignment index changed")
        require(cell["result"]["assignment_index"] == assignment["assignment_index"], "result assignment index changed")
        claim = json.loads(paths["claims"].read_text())
        for key in ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint"):
            require(claim[key] == assignment[key], f"claim {key} mismatch")
        child = json.loads(paths["child_telemetry"].read_text())
        require(child["scientific_integrity_failure"] is False, "child scientific integrity finding")
        require(child["start"] == json.loads(paths["ready"].read_text())["child_start"], "READY/telemetry start disagreement")
        require(child["end"]["environment_closed"] is True and child["end"]["exactly_one_evaluation_call"] is True,
                "not exactly one closed environment/episode")
        for key in ("at", "process", "container_memory", "peak_rss_bytes", "cuda_device", "gpu_memory_before_bytes",
                    "gpu_memory_after_bytes", "gpu_peak_allocated_bytes", "gpu_peak_reserved_bytes"):
            require(key in child["end"], f"missing child lifecycle telemetry: {key}")
        payload = json.loads(paths["episodes"].read_text())
        marker = json.loads(paths["completed"].read_text())
        chronology = [event["parent_started_at"], child["start"]["at"], claim["start_timestamp"],
                      payload["created_at"], payload["completed_at"], marker["completed_at"],
                      child["end"]["at"], event["finished_at"]]
        instants = [datetime.fromisoformat(value) for value in chronology]
        require(all(value.tzinfo is not None for value in instants) and instants == sorted(instants),
                "READY/CLAIM/episode/completion/telemetry/exit timestamp ordering invalid")
    for ref in inventory.values():
        _bound(ref)
    cell["assignment_index"] = assignment["assignment_index"]
    return cell


def _report(cell, settings):
    return {"schema_version": "mise.research.vla-contrast-v4-parent-cell.v1",
            "cell_id": cell["cell_id"], "assignment_index": cell["assignment_index"], "status": cell["status"],
            "passed": cell["validation"]["passed"] if cell["status"] == "COMPLETE" else True,
            "scientific_endpoint_available": cell["status"] == "COMPLETE",
            "validation": cell["validation"], "artifacts": cell["artifacts"],
            "partial_json_parse_errors": cell.get("partial_json_parse_errors", {}),
            "recovery_authority": runner_module()._authority(settings),
            "adapter_source": {"path": SOURCE_PATH, "sha256": settings["implementation_sha256"][SOURCE_PATH]},
            "raw_evidence_retained": True, "no_rerun": True, "scientific_statistics_computed": False}


def validate_parent_cell(protocol, settings, seed, variant, *, require_persisted_parent=False):
    _assert_settings(protocol, settings)
    cell = _validate_future_cell(protocol, settings, seed, variant)
    report = _report(cell, settings)
    if require_persisted_parent:
        path = runner_module().paths_for(settings, seed, variant)["parent_validation"]
        _ref(path)
        require(json.loads(path.read_text()) == report, "saved parent validation differs from recomputed admission")
    return report


def admit_complete(protocol, settings, seed, variant):
    _assert_settings(protocol, settings)
    cell = _validate_future_cell(protocol, settings, seed, variant)
    require(cell["status"] == "COMPLETE", "future cell is not a genuinely COMPLETE bundle")
    path = runner_module().paths_for(settings, seed, variant)["parent_validation"]
    ref = _ref(path)
    require(json.loads(path.read_text()) == _report(cell, settings), "saved parent validation differs from recomputed admission")
    cell["artifacts"]["parent_validation"] = ref
    return cell


def verify_historical_evidence():
    """Pinned prior audit plus bytes, not new decoding of historical outcomes."""
    docs = {}
    for path, sha in structure.PINNED.values():
        _bound({"path": path, "sha256": sha})
    for label in ("manifest", "queue", "archive", "audit", "inventory", "registry"):
        path, sha = structure.PINNED[label]
        _bound({"path": path, "sha256": sha})
        docs[label] = json.loads((ROOT / path).read_text())
    registry = structure.assignments()
    require(docs["registry"]["assigned_cells"] == registry, "480 original assignments changed")
    structure.validate_queue(docs["queue"]["cells"])
    manifest = docs["manifest"]["cells"]
    require(len(manifest) == 208 and docs["audit"]["audit_status"] == "PASS_COUNTS_AND_INTEGRITY_ONLY",
            "historical immutable completion/audit identity changed")
    for row, assigned in zip(manifest, registry[:208]):
        structure.validate_identity(row, assigned)
        for ref in row["artifacts"].values():
            _bound(ref)
    for ref in docs["inventory"]["v2_namespace_files"]:
        _bound(ref)
    orphan = docs["archive"]["orphan"]
    require(orphan["cell_id"] == structure.ORPHAN_ID and orphan["status"] == "CLAIMED_INCOMPLETE", "orphan changed")
    root = ROOT / structure.V2_NAMESPACE
    allowed = {ref["path"] for ref in docs["inventory"]["v2_namespace_files"]}
    actual = {str(path.relative_to(ROOT)) for path in root.rglob("*") if path.is_file()}
    require(actual == allowed, "historical namespace changed, including orphan completion/exit")
    return docs


def load_current_structure(settings_path):
    """Outcome-blind postcommission readiness check, never execution authority."""
    import yaml
    runner = runner_module()
    path = Path(settings_path)
    if not path.is_absolute():
        path = ROOT / path
    readiness_ref = _ref(path)
    settings = yaml.safe_load(path.read_text())
    require(settings["status"] == "READY_FOR_AUTHOR_EXECUTION_REVIEW" and settings["execution_authorized"] is False,
            "readiness CLI requires the non-executing V5 preparation state")
    # The production reader validates the permanent orphan, exact queue,
    # baseline0/threshold2, frozen sources and commissioning authority without
    # granting execution; no future execution sidecar is supplied here.
    verified = runner.read_amendment(path, require_remote=False)
    require(all(verified.get(key) == value for key, value in settings.items()), "readiness reader metadata disagreement")
    _bound(settings["author_approval"])
    require(settings["original_protocol"] == {"path": structure.PINNED["protocol"][0],
                                             "sha256": structure.PINNED["protocol"][1]}, "readiness protocol changed")
    require(settings["queue"] == {"path": structure.PINNED["queue"][0], "sha256": structure.PINNED["queue"][1]},
            "readiness exact271 queue binding changed")
    require(runner.REQUIRED_SOURCES <= set(settings["implementation_sha256"]), "readiness source set incomplete")
    for source, digest in settings["implementation_sha256"].items():
        _bound({"path": source, "sha256": digest})
    history = verify_historical_evidence()
    commission = settings["diagnostic_commissioning"]
    documents = {}
    for key in ("manifest", "summary", "parent_reconciliation", "inventory"):
        _bound(commission[key])
        documents[key] = json.loads((ROOT / commission[key]["path"]).read_text())
    manifest, summary, parent, inventory = (documents[key] for key in ("manifest", "summary", "parent_reconciliation", "inventory"))
    require(manifest["implementation_sha256"] == settings["implementation_sha256"]
            and manifest["author_approval"] == settings["author_approval"]
            and manifest["output_namespace"] == runner.COMMISSION_NAMESPACE,
            "commission did not exercise these exact production sources/namespace")
    require(summary["passed"] is True and summary["clean_worker_exits"] == 20
            and summary["manifest_sha256"] == commission["manifest"]["sha256"]
            and summary["parent_reconciliation"]["sha256"] == commission["parent_reconciliation"]["sha256"]
            and parent["passed"] is True and parent["completed_workers"] == 20,
            "commission full production path did not pass")
    require(inventory["namespace"] == runner.COMMISSION_NAMESPACE, "commission inventory namespace changed")
    expected = set()
    for ref in inventory["files"]:
        require(ref["path"].startswith(runner.COMMISSION_NAMESPACE + "/"), "commission inventory outside namespace")
        require(ref["path"] not in expected, "duplicate commission inventory reference")
        expected.add(ref["path"])
        _bound(ref)
    namespace = ROOT / runner.COMMISSION_NAMESPACE
    actual = set()
    for item in namespace.rglob("*"):
        require(not item.is_symlink(), "commission namespace symlink")
        if item.is_file():
            actual.add(str(item.relative_to(ROOT)))
    require(actual == expected, "extra/missing/unapproved commission artifact")
    require(settings["outputs"]["namespace"] == runner.NAMESPACE, "future study namespace changed")
    future = structure.assignments()[209:]
    attempted = runner.preflight_namespace({"_mode": "study", "outputs": settings["outputs"]},
                                         [(row["seed"], row["variant"]) for row in future])
    require(not attempted, "readiness requires all271 future cells still untouched")
    return {"status": "READY_FOR_AUTHOR_EXECUTION_REVIEW", "execution_authorized": False,
            "assigned_total": 480, "complete": 208, "gated_assigned": 450, "gated_complete": 195,
            "gated_unstarted": 255, "ungated_assigned": 30, "ungated_complete": 13,
            "ungated_unstarted": 16, "orphan_count": 1, "unstarted": 271,
            "status_counts": {"COMPLETE": 208, "CLAIMED_INCOMPLETE": 1, "UNSTARTED": 271},
            "primary_structural_eligibility": False, "repository_primary_analysis_eligible": False,
            "scientific_analysis_authorized": False, "scientific_analysis_performed": False,
            "scientific_result_values_decoded": False,
            "readiness": readiness_ref, "commission_raw_inventory_verified": True,
            "historical_completed_manifest_immutable": True, "orphan_cell_id": structure.ORPHAN_ID,
            "exact_future_queue": history["queue"]["cell_ids"], "new_native_event_counter_baseline": 0,
            "native_event_stop_threshold": 2}


def _final_population_admission(protocol, settings):
    """Validate full attempt order, terminal, stop counter and complete bundles."""
    runner = runner_module()
    expected = [(row["seed"], row["variant"]) for row in structure.assignments()[209:]]
    attempted = runner.preflight_namespace(settings, expected, allow_terminal=True)
    require(attempted == expected, "not all271 original future assignments attempted in order")
    terminal_path = ROOT / settings["outputs"]["namespace"] / "terminal.json"
    terminal_ref = _ref(terminal_path)
    terminal = json.loads(terminal_path.read_text())
    require(terminal["assigned_total"] == 480 and terminal["native_event_counter_initial_value"] == 0
            and terminal["recovery_authority"] == runner._authority(settings)
            and terminal["no_rerun_or_replacement"] is True,
            "terminal population/authority/native baseline changed")
    admitted, native_count, trigger = [], 0, None
    for seed, variant in expected:
        require(trigger is None, "worker launched after a prospective stop trigger")
        cell = admit_complete(protocol, settings, seed, variant)
        native_count += int(cell["worker_exit"]["native_termination"])
        trigger = runner.stop_reason(cell["worker_exit"], cell["result"], native_count, 2, settings)
        admitted.append(cell)
    counts = Counter(cell["status"] for cell in admitted)
    counts["COMPLETE"] += 208
    counts["CLAIMED_INCOMPLETE"] += 1
    require(terminal["counts"] == dict(counts) and terminal["native_termination_count"] == native_count,
            "terminal completion/native counters disagree")
    require(terminal["reason"] == trigger and terminal["status"] == ("PROSPECTIVE_STOP" if trigger else "QUEUE_EXHAUSTED"),
            "terminal stop decision disagrees with prospective rule")
    require(settings["systemic_stop"]["maximum_native_missing"] == 2, "native threshold changed")
    orphan_rows = [cell for cell in admitted if cell["seed"] == 12014]
    require(len(orphan_rows) == 15, "all15 gated initialization population incomplete")
    initial = [{key: cell["result"][key] for key in ("initial_qpos_sha256", "randomization")} for cell in orphan_rows]
    require(all(canonical.canonicalize(value) == canonical.canonicalize(initial[0]) for value in initial),
            "final all15 gated initialization mismatch")
    return admitted, terminal_ref


def validate_commissioning(protocol, settings, cells=None):
    require(settings["_mode"] == "commission", "commissioning scope required")
    _assert_settings(protocol, settings)
    planned = [(row["seed"], row["variant"]) for row in settings["commission_cells"]]
    require(len(planned) >= 20 and len(set(planned)) == len(planned), "commission must have >=20 unique workers")
    if cells is not None:
        supplied = [(item["seed"], item["variant"]) if isinstance(item, dict) else tuple(item) for item in cells]
        require(supplied == planned, "commission population/order changed")
    require(runner_module().preflight_namespace(settings, planned, allow_terminal=True) == planned,
            "commission namespace has incomplete, unknown or reordered attempts")
    admitted = [admit_complete(protocol, settings, seed, variant) for seed, variant in planned]
    require(all(cell["worker_exit"]["returncode"] == 0 for cell in admitted), "commission requires clean fresh exits")
    pids = [cell["worker_exit"]["worker_pid"] for cell in admitted]
    require(len(set(pids)) == len(pids), "commission worker PID reused")
    orphan_seed = settings["orphan_reference_binding"]["seed"]
    orphan_cells = [cell for cell in admitted if cell["seed"] == orphan_seed]
    require({cell["variant"] for cell in orphan_cells} == {
        f"model_{model}_{condition}" for model in structure.MODELS for condition in structure.CONDITIONS},
        "commission lacks all15 mock-orphan gated initialization checks")
    return {"schema_version": "mise.research.contrast-v4-production-commission.v1", "passed": True,
            "completed_workers": len(admitted), "clean_worker_exits": len(admitted), "unique_worker_pids": len(set(pids)),
            "native_termination_events": 0, "mock_orphan_gated_cells": 15,
            "real_production_admission_path": True, "scientific_statistics_computed": False,
            "manifest_sha256": settings["_manifest_sha256"], "recovery_authority": runner_module()._authority(settings),
            "cell_reports": [{"cell_id": cell["cell_id"], "parent_validation": cell["artifacts"]["parent_validation"]}
                             for cell in admitted]}


def load_analysis_population(settings_path, *, execution_authority_path=None):
    """Only authorized complete450 gated outcomes can cross this boundary.

    There is no CLI and no caller-supplied boolean/proof input. Calling this
    function in the current preparation phase is forbidden; current false
    authority additionally causes the runner's authority reader to reject it.
    """
    runner = runner_module()
    require(execution_authority_path is not None, "explicit execution-authority sidecar required")
    settings_file = Path(settings_path)
    authority_file = Path(execution_authority_path)
    settings = runner.read_amendment(settings_file if settings_file.is_absolute() else ROOT / settings_file,
                                     require_remote=True,
                                     execution_authority=authority_file if authority_file.is_absolute() else ROOT / authority_file)
    require(settings["_mode"] == "study", "commission data cannot enter scientific analysis")
    # Execution approval does not silently imply final scientific-analysis approval.
    require(settings.get("_scientific_analysis_authorized") is True, "scientific analysis lacks explicit authorization")
    protocol = runner.assert_frozen(settings)
    _assert_settings(protocol, settings)
    historical = verify_historical_evidence()
    admitted, terminal_ref = _final_population_admission(protocol, settings)
    admitted_controls = [cell for cell in admitted if cell["result"]["model_seed"] is None]
    gated_assignments = [row for row in structure.assignments()[209:] if row["model_seed"] is not None]
    require(len(gated_assignments) == 255, "future gated population changed")
    future = [cell for cell in admitted if cell["result"]["model_seed"] is not None]
    require(len(future) == 255 and all(cell["validation"]["passed"] is True for cell in future), "incomplete gated factorial")
    # Only now may the immutable historical195 gated rows be decoded.
    rows = []
    for prior in historical["manifest"]["cells"]:
        if prior["model_seed"] is None:
            continue
        ref = prior["artifacts"]["result"]
        _bound(ref)
        rows.append(json.loads((ROOT / ref["path"]).read_text())["result"])
    rows.extend(cell["result"] for cell in future)
    require(len(rows) == 450 and len({(row["seed"], row["variant"]) for row in rows}) == 450,
            "gated450 identity/completeness mismatch")
    # Use the frozen structural pairing constructor, not synthetic evidence
    # as production admission. Every future row above has a recomputed bundle.
    plans = []
    for model in structure.MODELS:
        for condition in ("moderate", "strong"):
            plans.append({"comparison_id": f"model_{model}_{condition}_minus_clean", "model_seed": model,
                          "reference": "clean", "candidate": condition, "assigned_pairs": 30,
                          "matched_seeds": list(structure.SEEDS),
                          "pairs": [{"seed": seed, "reference_cell_id": f"seed_{seed}_model_{model}_clean",
                                     "candidate_cell_id": f"seed_{seed}_model_{model}_{condition}"}
                                    for seed in structure.SEEDS], "numerical_analysis_performed": False})
    complete_controls = len(admitted_controls)
    admission = {"evidence_scope": "SOURCE_BOUND_PRODUCTION_ADMISSION", "assigned_total": 480,
                 "gated_assigned": 450, "gated_complete": 450, "ungated_assigned": 30, "orphan_count": 1,
                 "primary_structural_eligibility": True, "repository_primary_analysis_eligible": True,
                 "scientific_analysis_authorized": True, "required_integrity_failures": [],
                 "primary_pairing_manifests": plans, "holm_family_size": 10,
                 "ungated_diagnostic": {"assigned": 30, "observed_completed": 13 + complete_controls,
                                        "maximum_observed": 29, "permanent_missing": 1, "complete_population": False,
                                        "control_outcome_statistics_computed": False,
                                        "matched_control_tables": "WITHHELD_INCOMPLETE_REGISTERED_30_CONTROL_POPULATION"},
                 "unavailable_shared_control_cell_id": structure.ORPHAN_ID,
                 "historical_integrity_audit": {"path": structure.PINNED["audit"][0], "sha256": structure.PINNED["audit"][1]}}
    return {"protocol": protocol, "rows": rows, "admission": admission,
            "provenance": {"recovery_authority": runner._authority(settings),
                           "future_parent_validations": [cell["artifacts"]["parent_validation"] for cell in future],
                           "historical_completed_manifest": {"path": structure.PINNED["manifest"][0], "sha256": structure.PINNED["manifest"][1]},
                           "final_terminal": terminal_ref,
                           "ungated_outcomes_not_returned": True}}
