"""Supplement complete-state commissioning with immediate, read-only checks.

This file is safe to import for pure helper tests: MuJoCo and the harness are
imported only after a passed, source-matched validation report is verified.
Execution uses only seed 99102. Restored clones are never stepped or rendered.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import numbers
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SEED = 99102
BOUNDARIES = (3, 5)
SCHEMA = "mise.useful-veto.immediate-snapshot-audit.v1"
REQUIRED_SOURCES = {
    "scripts/useful_veto_harness.py", "src/mise/full_task.py",
    "src/mise/evaluation.py", "src/mise/sim.py", "src/mise/kinematics.py",
    "assets/generated/mise_full_task.xml", "configs/full_evaluator.yaml",
}
# These are live buffers read directly or indirectly by prerequisite scoring,
# mj_contactForce and mj_objectVelocity; integration state alone omits them.
REQUIRED_DATA_ARRAYS = (
    "qpos", "qvel", "qacc", "qacc_warmstart", "ctrl", "act",
    "qfrc_applied", "xfrc_applied", "xpos", "xmat", "xipos", "ximat",
    "cvel", "subtree_com", "qfrc_constraint", "efc_force",
    "geom_xpos", "geom_xmat", "site_xpos", "site_xmat",
)
REQUIRED_MODEL_ARRAYS = (
    "body_mass", "body_inertia", "geom_friction", "geom_size", "geom_bodyid",
    "jnt_range", "jnt_qposadr", "jnt_dofadr", "cam_pos", "cam_quat", "cam_fovy",
)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def packed(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def array_record(value: np.ndarray) -> dict:
    array = np.asarray(value)
    if array.dtype.hasobject:
        raise TypeError("Object arrays are not a stable native-state fingerprint")
    return {"shape": list(array.shape), "dtype": array.dtype.str,
            "sha256": sha(array.tobytes(order="C")), "nbytes": array.nbytes}


def public_arrays(obj: Any, required=()) -> dict[str, np.ndarray]:
    values = {}
    for name in dir(obj):
        if not name.startswith("_"):
            value = getattr(obj, name)
            if isinstance(value, np.ndarray):
                values[name] = value
    missing = set(required) - values.keys()
    if missing:
        raise ValueError(f"Required native arrays missing: {sorted(missing)}")
    return values


def public_record(obj: Any, *, depth=0) -> dict:
    """Fingerprint small native option structures without address reprs."""
    if depth > 6:
        raise TypeError("Unexpected native-option nesting")
    result = {}
    for name in dir(obj):
        if name.startswith("_"):
            continue
        value = getattr(obj, name)
        if callable(value):
            continue
        if isinstance(value, np.ndarray):
            result[name] = array_record(value)
        elif value is None or isinstance(value, (str, bool, int)):
            result[name] = value
        elif isinstance(value, np.generic):
            result[name] = value.item()
        elif isinstance(value, numbers.Real):
            if not math.isfinite(float(value)):
                raise ValueError(f"Non-finite native option: {name}")
            result[name] = float(value)
        elif isinstance(value, bytes):
            result[name] = {"bytes": len(value), "sha256": sha(value)}
        elif hasattr(value, "value") and isinstance(value.value, int):
            result[name] = {"enum": type(value).__name__, "value": value.value}
        elif type(value).__module__.startswith("mujoco"):
            result[name] = public_record(value, depth=depth + 1)
        else:
            raise TypeError(f"Unhandled public option {name}: {type(value)}")
    return result


def first_differences(left: Any, right: Any, path="", limit=20) -> list[dict]:
    differences = []

    def visit(a, b, current):
        if len(differences) >= limit:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(a.keys() | b.keys()):
                child = f"{current}.{key}" if current else str(key)
                if key not in a or key not in b:
                    differences.append({"path": child, "reason": "missing_field",
                                        "left_present": key in a, "right_present": key in b})
                else:
                    visit(a[key], b[key], child)
                if len(differences) >= limit:
                    break
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                differences.append({"path": current, "reason": "length", "left": len(a), "right": len(b)})
            for index, (x, y) in enumerate(zip(a, b)):
                visit(x, y, f"{current}[{index}]")
                if len(differences) >= limit:
                    break
        elif type(a) is not type(b) or packed(a) != packed(b):
            differences.append({"path": current, "reason": "value", "left": a, "right": b})

    visit(left, right, path)
    return differences


def memory_bounds(array: np.ndarray) -> tuple[int, int]:
    if array.size == 0:
        return (0, 0)
    pointer = int(array.__array_interface__["data"][0])
    steps = [(size - 1) * stride for size, stride in zip(array.shape, array.strides)]
    return pointer + sum(min(0, step) for step in steps), pointer + sum(max(0, step) for step in steps) + array.itemsize


def check_independent_arrays(left: dict, right: dict) -> dict:
    """Check corresponding and cross-named views; do not mutate either clone."""
    missing = sorted(left.keys() ^ right.keys())
    violations = []
    checked = set()
    for name in sorted(left.keys() & right.keys()):
        checked.add((name, name))
        if np.shares_memory(left[name], right[name]):
            violations.append({"left": name, "right": name})
    right_bounds = [(name, memory_bounds(array)) for name, array in right.items() if array.size]
    for lname, larray in left.items():
        low, high = memory_bounds(larray)
        if not larray.size:
            continue
        for rname, (rlow, rhigh) in right_bounds:
            if (lname, rname) not in checked and low < rhigh and rlow < high:
                checked.add((lname, rname))
                if np.shares_memory(larray, right[rname]):
                    violations.append({"left": lname, "right": rname})
    return {"passed": not missing and not violations, "array_count_left": len(left),
            "array_count_right": len(right), "np_shares_memory_calls": len(checked),
            "missing_paths": missing, "shared_memory": violations}


def verify_validation(path: Path, root: Path = ROOT) -> dict:
    report = json.loads(path.read_text())
    if report.get("passed") is not True or report.get("seed") != 99101 or report.get("model_inference") is not False:
        raise ValueError("A passed, no-model seed-99101 validation.json is required")
    rows = report.get("results", [])
    expected = {(boundary, clone) for boundary in BOUNDARIES for clone in range(3)}
    observed = {(row.get("boundary"), row.get("clone")) for row in rows}
    if len(rows) != 6 or observed != expected or any(row.get("passed") is not True for row in rows):
        raise ValueError("Both boundaries and all three passed base roundtrips are required")
    hashes = report.get("source_sha256", {})
    if not REQUIRED_SOURCES <= hashes.keys():
        raise ValueError("Base validation source ledger is incomplete")
    for rel, expected_sha in hashes.items():
        source = (root / rel).resolve()
        if not source.is_relative_to(root.resolve()) or sha(source.read_bytes()) != expected_sha:
            raise ValueError(f"Base-validation source mismatch: {rel}")
    return {"path": str(path.resolve()), "sha256": sha(path.read_bytes()),
            "source_sha256": hashes, "base_validation_passed": True}


def alias_checks(session) -> dict:
    env, controller = session.env, session.controller
    checks = {
        "controller_env": controller.env is env,
        "motion_env": controller._motion.env is env,
        "evaluator_model": session.evaluator.evaluator.model is env.model,
        "randomizer_model": env.randomizer.model is env.model,
        "authorizer_session": controller._step_authorizer.__self__ is session,
    }
    for arm, ik in controller._motion.ik.items():
        checks[f"IK_{arm}_model"] = ik.model is env.model
        checks[f"IK_{arm}_scratch_distinct_from_live"] = ik.scratch is not env.data
    checks["IK_scratch_distinct_arms"] = controller._motion.ik["A"].scratch is not controller._motion.ik["B"].scratch
    return {"passed": all(checks.values()), "checks": checks,
            "data_model_binding_limit": "Native MjData binding is checked through compatible model dimensions, complete model fingerprints and operational score equality; no undocumented pointer API is assumed."}


def collect_array_refs(session) -> dict:
    env, controller = session.env, session.controller
    result = {}
    for prefix, obj in (("model", env.model), ("data", env.data),
                        ("IK_A_data", controller._motion.ik["A"].scratch),
                        ("IK_B_data", controller._motion.ik["B"].scratch)):
        result.update({f"{prefix}.{name}": array for name, array in public_arrays(obj).items()})

    def walk(value, path):
        if isinstance(value, np.ndarray):
            result[path] = value
        elif isinstance(value, dict):
            for key, child in value.items():
                walk(child, f"{path}.{key}")
        elif isinstance(value, (list, tuple)):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    walk({k: v for k, v in vars(controller._motion).items() if k not in ("env", "ik")}, "motion")
    walk(controller._segments, "segments")
    walk(env.randomizer._original, "randomizer_original")
    walk({"arm_qpos": env._arm_qpos, "arm_ctrl": env._arm_ctrl}, "environment")
    for prefix, obj in (("model_options", env.model.opt), ("render_options", env._render_options)):
        result.update({f"{prefix}.{name}": array for name, array in public_arrays(obj).items()})
    return result


def contact_record(env) -> list:
    rows = []
    for index in range(env.data.ncon):
        contact = env.data.contact[index]
        force = np.zeros(6, dtype=np.float64)
        env._mj.mj_contactForce(env.model, env.data, index, force)
        rows.append({"index": index, "contact": public_record(contact),
                     "force6": array_record(force), "force6_values": force.tolist(),
                     "geom_names": [env.model.geom(int(contact.geom1)).name,
                                    env.model.geom(int(contact.geom2)).name]})
    return rows


def immediate_record(session, boundary, harness) -> dict:
    """No forward, physics step, evaluator update, inference, or render here."""
    env = session.env
    if session.paused_boundary != boundary or session.controller._segments:
        raise ValueError("Not at a pre-preparation target boundary")
    if session.evaluator.evaluator._last_time != float(env.data.time):
        raise ValueError("Boundary evaluator snapshot is stale")
    if session.controller.active_step.id != boundary:
        raise ValueError("Active controller phase disagrees with paused boundary")
    model_arrays = public_arrays(env.model, REQUIRED_MODEL_ARRAYS)
    data_arrays = public_arrays(env.data, REQUIRED_DATA_ARRAYS)
    before = {name: array_record(data_arrays[name]) for name in REQUIRED_DATA_ARRAYS}
    before_integration = sha(harness.integration(env).tobytes())
    truth = harness.prerequisite_state(session, boundary)
    contacts = contact_record(env)
    after = {name: array_record(data_arrays[name]) for name in REQUIRED_DATA_ARRAYS}
    if before != after or before_integration != sha(harness.integration(env).tobytes()):
        raise RuntimeError("Read-only boundary scoring mutated native data")
    model_record = {name: array_record(array) for name, array in model_arrays.items()}
    record = {
        "boundary": boundary, "seed": session.seed, "state": harness.state_record(session),
        "prerequisite": truth, "ncon": int(env.data.ncon), "contacts": contacts,
        "score_derived_buffers": before, "model_arrays": model_record,
        "model_options": public_record(env.model.opt), "model_visual": public_record(env.model.vis),
        "model_statistics": public_record(env.model.stat), "render_options": public_record(env._render_options),
        "last_randomization": harness.canonical(env.last_randomization),
        "randomizer_original": harness.canonical(env.randomizer._original),
        "read_only_scoring_passed": True,
    }
    return record


def object_independence(left, right) -> dict:
    lobjects = {"session": left, "env": left.env, "model": left.env.model, "data": left.env.data,
                "controller": left.controller, "motion": left.controller._motion,
                "evaluator": left.evaluator.evaluator, "render_options": left.env._render_options}
    robjects = {"session": right, "env": right.env, "model": right.env.model, "data": right.env.data,
                "controller": right.controller, "motion": right.controller._motion,
                "evaluator": right.evaluator.evaluator, "render_options": right.env._render_options}
    for arm in ("A", "B"):
        lobjects[f"IK_{arm}_scratch"] = left.controller._motion.ik[arm].scratch
        robjects[f"IK_{arm}_scratch"] = right.controller._motion.ik[arm].scratch
    checks = {name: lobjects[name] is not robjects[name] for name in lobjects}
    return {"passed": all(checks.values()), "checks": checks}


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def audit(validation_path: Path, output_directory: Path) -> bool:
    base = verify_validation(validation_path)
    destination = output_directory.resolve()
    research = (ROOT / "artifacts/research").resolve()
    if not destination.is_relative_to(research) or not destination.name.startswith("useful_veto_snapshot_audit"):
        raise ValueError("Use a NEW artifacts/research/useful_veto_snapshot_audit* namespace")
    destination.mkdir(parents=True, exist_ok=False)
    plan = {"schema_version": SCHEMA, "kind": "commissioning_not_research_efficacy",
            "seed": SEED, "boundaries": list(BOUNDARIES), "validation": base,
            "auditor_sha256": sha(Path(__file__).read_bytes()), "model_inference": False,
            "interventions": False, "snapshot_files_written": False,
            "equality": "exact_byte_fingerprints_no_tolerance",
            "scope": "Immediate restored-state audit before any clone physics/render; trajectory replay is supplied by the prerequisite base validation, not rerun here.",
            "excluded": ["profiling timers", "renderer resource identity", "memory addresses", "compression metadata"]}
    write_new(destination / "plan.json", plan)
    # Import only after the prerequisite validation/source checks and exclusive
    # output reservation. No model or inference module is imported by this audit.
    import useful_veto_harness as harness

    report = {**plan, "passed": False, "boundaries_checked": []}
    try:
        for boundary in BOUNDARIES:
            sessions = []
            try:
                original = harness.Session(SEED, pause_targets=(boundary,))
                sessions.append(original)
                if original.run() != "paused":
                    raise RuntimeError(f"Commissioning boundary {boundary} not reached")
                original_record = immediate_record(original, boundary, harness)
                payload = harness.serialize(original)
                payload_hash = sha(payload)
                if first_differences(original_record, immediate_record(original, boundary, harness)):
                    raise RuntimeError("Serialization changed the original boundary state")
                boundary_result = {"boundary": boundary, "snapshot_sha256": payload_hash,
                                   "snapshot_bytes_in_memory": len(payload), "original": original_record,
                                   "serialization_read_only_passed": True,
                                   "aliases": {"original": alias_checks(original)}, "clones": [], "independence": []}
                if not boundary_result["aliases"]["original"]["passed"]:
                    raise RuntimeError("Original object graph aliases are inconsistent")
                for clone_index in range(2):
                    clone = harness.restore(payload, payload_hash)
                    sessions.append(clone)
                    # This is intentionally the first diagnostic after restore:
                    # no clone render, mj_forward, evaluator update or env.step.
                    record = immediate_record(clone, boundary, harness)
                    aliases = alias_checks(clone)
                    differences = first_differences(original_record, record)
                    boundary_result["aliases"][f"clone_{clone_index}"] = aliases
                    boundary_result["clones"].append({"clone": clone_index, "record_sha256": sha(packed(record)),
                                                      "exact_immediate_match": not differences,
                                                      "first_differences": differences})
                    if differences or not aliases["passed"]:
                        report["boundaries_checked"].append(boundary_result)
                        raise RuntimeError("Immediate clone/alias divergence: stop; no interventions permitted by this audit")
                refs = [collect_array_refs(session) for session in sessions]
                for left, right in ((0, 1), (0, 2), (1, 2)):
                    objects = object_independence(sessions[left], sessions[right])
                    arrays = check_independent_arrays(refs[left], refs[right])
                    pair = {"session_indices": [left, right], "objects": objects, "arrays": arrays}
                    boundary_result["independence"].append(pair)
                    if not objects["passed"] or not arrays["passed"]:
                        report["boundaries_checked"].append(boundary_result)
                        raise RuntimeError("Restored branches share mutable state")
                boundary_result["passed"] = True
                report["boundaries_checked"].append(boundary_result)
                write_new(destination / f"boundary_{boundary}.json", boundary_result)
                print(f"seed={SEED} boundary={boundary}: immediate state/contacts/model and independent clones PASS", flush=True)
                del payload, refs
            finally:
                for session in reversed(sessions):
                    session.close()
        report["passed"] = True
    except Exception as exc:
        report["stop_reason"] = f"{type(exc).__name__}: {exc}"
        write_new(destination / "audit.json", report)
        raise
    write_new(destination / "audit.json", report)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation-json", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path,
                        default=ROOT / "artifacts/research/useful_veto_snapshot_audit_v1")
    args = parser.parse_args()
    audit(args.validation_json.resolve(), args.output_directory)


if __name__ == "__main__":
    main()
