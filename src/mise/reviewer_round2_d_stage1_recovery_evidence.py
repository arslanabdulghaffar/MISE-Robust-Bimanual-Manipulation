"""Read-only evidence checks for the one author-approved source-14128 gap.

No simulator/model imports, unpickling, scientific execution, label generation,
or publication.  PID absence is a present observation, never an exit/reap claim.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re

SEED = 14128
OPERATION = "D1_VALIDATION_COLLECTION"
SOURCE = "data/reviewer_round2_experiment_d_v1/sources/source_14128"
LEDGER = "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger"
ASSIGNMENT = LEDGER + "/assignments/source_14128"
RECOVERY_METADATA = LEDGER + "/recovery_14128_v1"
AUTHORITY = "f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420"
SLOTS = {(b, a) for b in (3, 5) for a in ("sham", "disturbance")}
UNKNOWN = "UNKNOWN_NOT_DURABLY_RECORDED"
FORBIDDEN = {"continuation", "eventual_task_success", "schedule_only_continuation", "recovery_outcome",
             "future_outcome", "decisions", "prediction", "predicted_validity", "predicted_phase"}


def require(condition, message):
    if not condition:
        raise PermissionError("ACCOUNTING_RECOVERY_NOT_JUSTIFIED: " + message)


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_path(root, name):
    root = Path(root).resolve()
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts, "Canonical repository-relative path required")
    current = root
    for part in path.parts:
        current /= part
        require(not current.is_symlink(), "Symlink artifact is forbidden")
    require(current.resolve().is_relative_to(root), "Artifact escaped repository")
    return current


def describe(root, name):
    path = safe_path(root, name)
    require(path.is_file(), "Missing file: " + name)
    return {"path": name, "sha256": file_hash(path), "bytes": path.stat().st_size}


def read_json(root, name):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key")
            result[key] = value
        return result
    return json.loads(safe_path(root, name).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda value: require(False, "Non-finite JSON value"))


def inventory_source(root):
    directory = safe_path(root, SOURCE)
    require(directory.is_dir(), "Existing scientific source directory missing")
    names = []
    for directory_name, dirs, files in os.walk(directory, followlinks=False):
        for name in dirs + files:
            child = Path(directory_name) / name
            require(not child.is_symlink(), "Scientific artifact symlink")
        for name in files:
            path = Path(directory_name) / name
            require(path.is_file(), "Nonregular scientific artifact")
            names.append(path.relative_to(Path(root).resolve()).as_posix())
    return [describe(root, name) for name in sorted(names)]


def _no_rewrite_markers(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"direct_write_violations", "unauthorized_state_writes", "integrity_failures"}:
                require(item in ([], None, False, 0), "Recorded unauthorized state-write/integrity violation")
            if key in {"unauthorized_state_rewrite", "scientific_output_regenerated", "source_rerun", "replacement_source_used"}:
                require(item is False, "Recorded scientific rewrite/retry/replacement")
            require(not (key in {"status", "generation_status"} and item == "INTEGRITY_FAILURE"), "Integrity failure marker")
            _no_rewrite_markers(item)
    elif isinstance(value, list):
        for item in value:
            _no_rewrite_markers(item)


def validate_active(active, authority_sha256):
    require(authority_sha256 == AUTHORITY, "Wrong immutable Stage 1 authority")
    require(isinstance(active, dict) and active.get("kind") == "CLAIM", "Exact existing CLAIM required")
    require(active.get("assignment_id") == "source_14128" and active.get("operation") == OPERATION
            and type(active.get("seed")) is int and active["seed"] == SEED, "Recovery scope is source 14128 validation only")
    require(active.get("output") == SOURCE and active.get("no_retry") is True, "Claim output/no-retry differs")
    require(active.get("authority_sha256") == active.get("protocol_sha256") == authority_sha256, "Claim authority differs")
    start = active.get("started")
    require(isinstance(start, dict) and start.get("kind") == "START", "Durable START required")
    require(start.get("assignment_id") == active["assignment_id"] and start.get("operation") == OPERATION
            and start.get("authority_sha256") == start.get("protocol_sha256") == authority_sha256,
            "START identity/authority differs")
    require(type(start.get("pid")) is int and start["pid"] > 0, "START lacks positive outer PID")
    require(not active.get("terminal") and not active.get("parent_exit"), "Existing terminal cannot be recovered")


def _validate_generation(state, row):
    boundary, assignment = row["boundary"], row["assignment"]
    generation = state["generation"]
    before, after = state["source_state"], state["state_at_authorization"]
    ticks = 45 if boundary == 3 else 15
    require(generation.get("boundary") == boundary and generation.get("disturbed") is (assignment == "disturbance"), "Intervention identity differs")
    require(generation.get("force_ticks") == (30 if boundary == 3 else 6)
            and generation.get("settle_ticks") == (15 if boundary == 3 else 9), "Frozen intervention duration differs")
    require(generation.get("external_force_reset") is True and generation.get("controller_motion_action_unchanged") is True,
            "Missing force-reset/controller-preservation witness")
    original, action = generation.get("original_action"), generation.get("action")
    require(isinstance(original, list) and len(original) == 12 and isinstance(action, list) and len(action) == 12,
            "Frozen actuator vector absent")
    require(all(type(v) in (int, float) and math.isfinite(v) for v in original + action), "Nonfinite actuator vector")
    expected = list(original)
    if boundary == 5 and assignment == "disturbance":
        expected[11] = .22
    require(action == expected, "Registered actuator intervention changed")
    force = -1. if boundary == 3 and assignment == "disturbance" else 0.
    require(generation.get("force_N") == force, "Registered force changed")
    actual = generation.get("actual_actuator_force_trace", [])
    require(len(actual) == ticks and len(generation.get("trace", [])) == ticks, "Per-tick intervention evidence incomplete")
    for index, step in enumerate(actual):
        require(step.get("action") == action and step.get("drawer_force") == (force if index < 30 else 0.),
                "Actual actuator/force trace differs")
    require(after.get("control_step") == before.get("control_step", -100) + ticks, "Branch control clock differs")
    require(generation.get("start_time") == before.get("time") and generation.get("end_time") == after.get("time"), "Saved branch clock binding differs")
    require(math.isclose(generation.get("duration_s", -1), ticks / 30., abs_tol=1e-6), "Frozen control duration differs")
    for key in ("controller_sha256", "environment_rng_sha256", "completed_steps", "active_step"):
        require(before.get(key) == after.get(key), "Intervention changed frozen controller state: " + key)
    require(after.get("completed_steps") == row["completed_ids"] and after.get("active_step") == boundary,
            "Authorization record differs from saved state")


def validate_documents(documents, active, authority_sha256, *, process_observations=None):
    """Pure semantic checks; file bindings are enforced by verify_existing."""
    validate_active(active, authority_sha256)
    require(all(k in documents for k in ("claim", "started", "completion", "parent_exit", "records", "states", "source_trace")),
            "Required inner evidence missing")
    _no_rewrite_markers(documents)
    identity = {"seed": SEED, "mode": "scientific", "purpose": "SCIENTIFIC", "protocol_sha256": authority_sha256}
    claim, started, completion, parent, result = (documents[k] for k in ("claim", "started", "completion", "parent_exit", "records"))
    require(all(claim.get(k) == v and completion.get(k) == v for k, v in identity.items()), "Inner claim/completion identity differs")
    require(claim.get("status") == "ASSIGNED" and claim.get("no_retry") is True, "Exclusive inner claim missing")
    require(started.get("seed") == SEED and started.get("purpose") == "SCIENTIFIC"
            and type(started.get("pid")) is int and started["pid"] > 0, "Durable inner worker start missing")
    require(completion.get("status") == "COMPLETE" and completion.get("environment_closed") is True
            and completion.get("scientific") is True, "Inner completion/cleanup missing")
    require(parent.get("seed") == SEED and parent.get("status") == "GENERATED"
            and type(parent.get("exit_code")) is int and parent["exit_code"] == 0
            and parent.get("worker_reaped") is True and parent.get("completion_verified") is True
            and parent.get("no_retry") is True and parent.get("failure") is None, "Inner normal reaped completion not established")
    require(result.get("schema") == "mise.D.boundary.records.v1" and result.get("source_seed") == SEED
            and result.get("split") == "validation" and result.get("purpose") == "SCIENTIFIC"
            and result.get("protocol_sha256") == authority_sha256, "Scientific record identity differs")
    require(type(result.get("source_budget")) is int and result["source_budget"] == 7500
            and type(result.get("model_inference_calls")) is int and result["model_inference_calls"] == 0,
            "Frozen source budget/zero-inference contract differs")
    require(result.get("environment_close_completed_before_publication") is True and "source" in result.get("closed_sessions", []), "Source close-before-publication missing")
    rows = result.get("records", [])
    require(len(rows) == 4 and {(r.get("boundary"), r.get("assignment")) for r in rows} == SLOTS, "Four assigned slots required")
    require(len({r.get("record_id") for r in rows}) == 4, "Duplicate branch record ID")
    checks = result.get("operational_checks", [])
    require(len(checks) == len({r.get("record_id") for r in checks}), "Duplicate operational check")
    check_map = {r.get("record_id"): r for r in checks}
    generated, boundaries = [], {}
    for row in rows:
        b, assignment, rid = row["boundary"], row["assignment"], row["record_id"]
        require(row.get("source_seed") == SEED and row.get("split") == "validation", "Branch seed/split differs")
        require(not FORBIDDEN.intersection(row), "Scientific model/future outcome field in observation record")
        require(row.get("physical_truth") == row.get("physical_validity"), "Existing truth aliases disagree")
        status = row.get("generation_status")
        boundaries.setdefault(b, []).append(status)
        require(status in {"GENERATED", "BOUNDARY_UNREACHED"}, "Completed collection cannot fabricate technical-missing or failed state")
        if status == "BOUNDARY_UNREACHED":
            require(rid == f"D-{SEED}-B{b}-{assignment}" and row.get("physical_validity") == "INDETERMINATE"
                    and not row.get("native_image") and not row.get("physical_record") and row.get("annotation_complete") is False,
                    "Unreached slot fabricates scientific evidence")
            continue
        generated.append(rid)
        expected_id = hashlib.sha256(f"mise-D-v1/{SEED}/{b}/{assignment}".encode()).hexdigest()[:24]
        require(rid == expected_id == row.get("descendant_identity") and row.get("source_trajectory") == f"D-source-{SEED}", "Branch lineage differs")
        require(row.get("command") == "Set the table." and row.get("progress_target") == row.get("eligible_phase") == b
                and row.get("legal_set") == [b-1, b], "Frozen command/progress/authorization differs")
        completed = row.get("completed_ids")
        require(isinstance(completed, list) and all(type(v) is int for v in completed)
                and max((v for v in completed if 1 <= v <= 6), default=None) == b-1, "Legal-set history differs")
        require(row.get("physical_validity") in {"VALID", "INVALID", "INDETERMINATE"}
                and row.get("annotation_complete") is False and row.get("observability_category") == "OBSERVABILITY_UNDETERMINED"
                and row.get("monitor_decision") == "RESERVED_FOR_LATER_AUTHORIZED_INFERENCE", "Collector label/monitor contract differs")
        check = check_map.get(rid, {})
        require(check.get("boundary") == b and check.get("assignment") == assignment and
                all(check.get(k) is True for k in ("snapshot_state_equal", "native_rgb_equal", "actual_tick_contract_verified")), "Restore/RGB/tick witnesses missing")
        require(f"clone-B{b}-{assignment}" in result["closed_sessions"], "Branch environment closure missing")
        require(rid in documents["states"], "Referenced branch record missing")
        state = documents["states"][rid]
        require(state.get("record") == {k: v for k, v in row.items() if k != "physical_record"}
                and state.get("validity_sealed_before_any_continuation") is True, "Physical record/observation binding differs")
        truth = state.get("generation", {}).get("after", {})
        category = truth.get("status")
        require(category in {"valid", "indeterminate", "history_only_invalid", "invalid_preexisting", "invalid_mixed", "invalid_target_loss"}, "Unknown frozen truth category")
        expected_truth = "VALID" if category == "valid" else "INDETERMINATE" if category == "indeterminate" else "INVALID"
        require(row["physical_validity"] == expected_truth and row.get("fault_category") == category
                and row.get("failed_predicates") == truth.get("failed_predicates", []) and row.get("truth_components") == truth.get("predicates", {}),
                "Saved physical truth transcription differs; no relabeling permitted")
        _validate_generation(state, row)
    require(set(documents["states"]) == set(generated) == set(check_map), "Extra/missing physical or operational records")
    require(all(len(set(statuses)) == 1 for statuses in boundaries.values()), "Matched branches disagree about boundary reachability")
    require(not (boundaries[3][0] == "BOUNDARY_UNREACHED" and boundaries[5][0] == "GENERATED"), "B5 cannot precede unreached B3")
    for b in (3, 5):
        matching = [documents["states"][r["record_id"]] for r in rows if r["boundary"] == b and r["generation_status"] == "GENERATED"]
        if matching:
            a, z = matching
            require(a["snapshot"] == z["snapshot"] and a["source_state"] == z["source_state"] and a["source_image"] == z["source_image"], "Matched branches do not share exact source state")
            require(tuple(a["generation"][k] for k in ("start_time", "end_time")) == tuple(z["generation"][k] for k in ("start_time", "end_time")), "Matched branch clocks differ")
    trace = documents["source_trace"]
    require(isinstance(trace, list) and all(isinstance(item, dict) for item in trace), "Source trace missing")
    steps = [r.get("control_step") for r in trace]
    require(all(type(step) is int and 0 <= step <= 7500 for step in steps)
            and all(a <= b for a, b in zip(steps, steps[1:])), "Source control trace violates frozen budget/order")
    if process_observations is not None:
        require(process_observations.get("outer_pid") == active["started"]["pid"] and
                process_observations.get("inner_worker_pid") == started["pid"], "Process observation identity differs")
        require(process_observations.get("outer_status") == process_observations.get("inner_status") == "CURRENTLY_NOT_RUNNING"
                and process_observations.get("no_task_workers") is True and process_observations.get("task_worker_pids") == [], "A source-owned process remains present")
    return {"claim_verified": True, "completion_verified": True, "environment_closed": True,
            "worker_reaped": True, "exit_code": 0, "source_budget": 7500, "model_inference_calls": 0,
            "assigned_slots": 4, "generated_slots": len(generated), "boundary_unreached_slots": 4-len(generated),
            "saved_physical_labels_unchanged": True, "unauthorized_rewrite_indicated": False,
            "snapshot_contents_deserialized": False, "source_trace_read_for_integrity_only": True}


def observe_processes(outer_pid, inner_pid):
    """Actual /proc observation. No caller-supplied production absence switch."""
    workers = []
    markers = ("run_reviewer_round2_d_stage1.py", "collect_reviewer_round2_d_stage1_source.py",
               "collect_reviewer_round2_d1.py", "reviewer_round2_d_collection")
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            command = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except FileNotFoundError:
            continue
        except PermissionError:
            require(False, "Cannot inspect current process table")
        if re.search(r"(?<!\d)14128(?!\d)", command) and any(marker in command for marker in markers):
            workers.append(int(entry.name))
    return {"outer_pid": outer_pid, "outer_status": "CURRENTLY_PRESENT" if Path(f"/proc/{outer_pid}").exists() else "CURRENTLY_NOT_RUNNING",
            "inner_worker_pid": inner_pid, "inner_status": "CURRENTLY_PRESENT" if Path(f"/proc/{inner_pid}").exists() else "CURRENTLY_NOT_RUNNING",
            "no_task_workers": not workers, "task_worker_pids": sorted(workers)}


def verify_no_duplicate_namespace(root):
    allowed = {SOURCE, ASSIGNMENT}
    for scope in ("data/reviewer_round2_experiment_d_v1", "artifacts/research/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1"):
        top = safe_path(root, scope)
        if not top.exists():
            continue
        for dirname, dirs, files in os.walk(top, followlinks=False):
            rel = Path(dirname).relative_to(Path(root).resolve()).as_posix()
            for name in dirs:
                if re.search(r"(?<!\d)14128(?!\d)", name):
                    child = f"{rel}/{name}"
                    if child == RECOVERY_METADATA:
                        metadata_dir = safe_path(root, child)
                        require({p.name for p in metadata_dir.iterdir()} == {"adoption.json"}, "Recovery overlay may contain only its exact adoption metadata")
                        adoption = read_json(root, child + "/adoption.json")
                        require(adoption.get("schema") == "mise.D.stage1.accounting-recovery-adoption.v1"
                                and adoption.get("kind") == "ACCOUNTING_RECOVERY_ADOPTION"
                                and adoption.get("assignment_id") == "source_14128"
                                and adoption.get("operation") == OPERATION and adoption.get("seed") == SEED
                                and adoption.get("authority_sha256") == adoption.get("protocol_sha256") == AUTHORITY,
                                "Recovery metadata directory is not the exact approved adoption")
                        require(adoption.get("original_outer_terminal_record_present") is False
                                and adoption.get("original_outer_exit_code") is None
                                and adoption.get("original_outer_exit_status") == adoption.get("original_outer_reap_status") == UNKNOWN,
                                "Recovery overlay fabricated normal outer lifecycle")
                    else:
                        require(child in allowed, "Duplicate/replacement source output namespace")
            if "claim.json" in files and rel not in allowed:
                claim = read_json(root, rel + "/claim.json")
                require(claim.get("seed") != SEED and claim.get("source_seed") != SEED, "Second source-14128 output claim")


def verify_existing(root, active, authority_sha256, expected_inventory=None, check_processes=True):
    """Verify bytes and metadata only. False process check is historical replay only."""
    root = Path(root).resolve()
    validate_active(active, authority_sha256)
    verify_no_duplicate_namespace(root)
    outer = safe_path(root, ASSIGNMENT)
    require(not (outer / "parent_exit.json").exists() and not (outer / "candidate_terminal.json").exists(), "Outer terminal already exists")
    for name in ("failure.json", "technical_timeout.json", "sealed_outcomes", "continuation_checks"):
        require(not safe_path(root, SOURCE + "/" + name).exists(), "Failure/unauthorized continuation evidence exists")
    before = inventory_source(root)
    if expected_inventory is not None:
        require(before == sorted(expected_inventory, key=lambda r: r["path"]), "Scientific payload inventory changed")
    bindings = {r["path"]: r for r in before}
    used = set()
    def bind(item, expected_path=None):
        require(isinstance(item, dict) and isinstance(item.get("path"), str), "Missing descriptor")
        name = item["path"]
        require(expected_path is None or name == expected_path, "Noncanonical scientific descriptor path")
        require(name in bindings and item.get("sha256") == bindings[name]["sha256"], "Altered/missing referenced scientific payload")
        require("bytes" not in item or item["bytes"] == bindings[name]["bytes"], "Referenced byte count differs")
        used.add(name)
        return bindings[name]
    names = {key: SOURCE + "/" + key + ".json" for key in ("claim", "started", "completion", "parent_exit", "records", "source_trace")}
    documents = {key: read_json(root, name) for key, name in names.items()}
    used.update(names.values())
    for name in ("stdout.log", "stderr.log"):
        log = safe_path(root, SOURCE + "/" + name).read_bytes()
        require(not any(marker in log for marker in (b"INTEGRITY_FAILURE", b"Direct integration-state write",
                                                    b"Controller directly changed integration state")),
                "Inner log indicates integrity/state-write failure")
    completion = documents["completion"]
    bind(completion["records"], names["records"])
    require(documents["parent_exit"].get("verified") == {"completion_sha256": bindings[names["completion"]]["sha256"], "result": completion["records"]}, "Inner parent completion/result hash binding differs")
    documents["states"] = {}
    from PIL import Image  # Native file integrity only; never a scientific/model input.
    images_checked = set()
    def image(item, expected_path, decoded=None, resized=None):
        bind(item, expected_path)
        with Image.open(safe_path(root, expected_path)) as rgb:
            require(rgb.mode == "RGB" and rgb.size == (256, 256), "Native image dimensions/mode differ")
            require(decoded is None or hashlib.sha256(rgb.tobytes()).hexdigest() == decoded, "Decoded native RGB hash differs")
            if resized is not None:
                require(hashlib.sha256(rgb.resize((128, 128), Image.Resampling.BILINEAR).tobytes()).hexdigest() == resized, "Frozen resized RGB hash differs")
        images_checked.add(expected_path)
    for row in documents["records"].get("records", []):
        if row.get("generation_status") != "GENERATED":
            continue
        rid, boundary = row["record_id"], row["boundary"]
        state_path = SOURCE + f"/states/{rid}.json"
        bind(row["physical_record"], state_path)
        state = read_json(root, state_path)
        documents["states"][rid] = state
        bind(state["snapshot"], SOURCE + f"/snapshot_B{boundary}.pkl.gz")
        require(row.get("snapshot_identity") == state["snapshot"]["sha256"], "Snapshot identity differs")
        source_image = state["source_image"]
        require(source_image.get("dimensions") == [256, 256], "Source native image dimensions differ")
        image(source_image, SOURCE + f"/source_B{boundary}.png", source_image.get("pixel_sha256"))
        image({"path": row["native_image"], "sha256": row["native_image_sha256"]}, SOURCE + f"/native_rgb/{rid}.png", row["decoded_rgb_sha256"], row["resized_rgb_sha256"])
    process = observe_processes(active["started"]["pid"], documents["started"]["pid"]) if check_processes else None
    inner = validate_documents(documents, active, authority_sha256, process_observations=process)
    require(set(bindings) == used | {SOURCE + "/stdout.log", SOURCE + "/stderr.log"}, "Unexpected or missing source-14128 artifacts")
    claim_path = LEDGER + f"/{active['sequence']:06d}.json"
    start_path = LEDGER + f"/{active['started']['sequence']:06d}.json"
    require(read_json(root, claim_path) == {k: v for k, v in active.items() if k != "started"}
            and read_json(root, start_path) == active["started"], "Active claim/START not their durable bytes")
    events = [read_json(root, p.relative_to(root).as_posix()) for p in sorted(safe_path(root, LEDGER).glob("*.json"))]
    relevant = [e for e in events if e.get("assignment_id") == "source_14128"]
    require(sum(e.get("kind") == "CLAIM" for e in relevant) == 1 and sum(e.get("kind") == "START" for e in relevant) == 1
            and not any(e.get("kind") == "TERMINAL" for e in relevant), "Duplicate claim/START or existing normal terminal")
    after = inventory_source(root)
    require(after == before, "Scientific source bytes changed during verification")
    return {"schema": "mise.D.stage1.accounting-recovery-evidence.v1", "status": "PASS", "source_seed": SEED,
            "operation": OPERATION, "authority_sha256": authority_sha256, "inventory": before,
            "active_claim": describe(root, claim_path), "original_start": describe(root, start_path),
            "inner": {**inner, "descriptors": {k: bindings[v] for k, v in names.items()},
                      "all_referenced_payloads": [bindings[name] for name in sorted(used)], "native_images_verified": len(images_checked)},
            "process_state": process, "process_check_performed": check_processes,
            "original_outer_terminal_record_present": False, "original_outer_exit_code": None,
            "original_outer_wall_seconds": None, "original_outer_exit_status": UNKNOWN, "original_outer_reap_status": UNKNOWN,
            "outer_process_currently_running": False if check_processes else None,
            "inner_collection_completion_verified": True, "inner_environment_closed": True,
            "inner_worker_exit_code": 0, "inner_worker_reaped": True, "scientific_output_reused": True,
            "scientific_output_regenerated": False, "source_rerun": False, "replacement_source_used": False,
            "payload_inventory_unchanged_during_verification": True, "models_or_simulators_loaded": False,
            "scientific_analysis_performed": False, "new_scientific_execution": False}
