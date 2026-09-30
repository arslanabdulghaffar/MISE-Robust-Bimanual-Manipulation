"""Research-only matched-state commissioning. No learned model is imported.

The serializer is for trusted, locally generated snapshots only. It preserves
the complete Python object graph and MuJoCo model/data, including IK scratch
data. Only the native renderer resource is recreated; camera model/options stay.
"""
from __future__ import annotations

import dataclasses
import gzip
import hashlib
import importlib
import io
import json
import pickle
import random
import types
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image

from mise.full_task import FullTaskController, FullTaskEvaluator, create_full_env
from mise.full_vision import locate_handle
from mise.planner import RuleBasedPlanner

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "assets/generated/mise_full_task.xml"
COMMISSIONING_SEEDS = tuple(range(99101, 99111))
BOUNDARIES = (3, 5)
STATE_SPEC = mujoco.mjtState.mjSTATE_INTEGRATION
EQUALITY_POLICY = {
    "policy": "exact_byte_equality_no_posthoc_tolerance",
    "actions": "float64 bytes", "physics": "mjSTATE_INTEGRATION and qpos/qvel bytes",
    "time": "exact float64", "evaluator": "canonical complete mutable state",
    "controller": "canonical state including motion, IK integration state, recovery",
    "native_RGB": "exact uint8 pixels at corresponding boundaries",
    "excluded": ["wall-clock timings", "MuJoCo profiling timers", "renderer resource identity",
                 "memory addresses", "serialization compression metadata"],
}


def require_seed(seed):
    if type(seed) is not int or seed not in COMMISSIONING_SEEDS:
        raise ValueError("Only reserved commissioning seeds 99101–99110 are permitted")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    if isinstance(value, np.ndarray):
        return {"array_shape": list(value.shape), "dtype": value.dtype.str,
                "sha256": digest(value.tobytes())}
    if isinstance(value, np.generic):
        return value.item()
    if dataclasses.is_dataclass(value):
        return canonical(dataclasses.asdict(value))
    if isinstance(value, dict):
        return {str(k): canonical(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (list, tuple)):
        return [canonical(v) for v in value]
    if isinstance(value, set):
        return sorted([canonical(v) for v in value], key=lambda v: json.dumps(v, sort_keys=True))
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "__dict__"):
        return {"class": type(value).__name__, "state": canonical(value.__dict__)}
    raise TypeError(f"Unaccounted-for state type: {type(value)}")


def json_bytes(value):
    return json.dumps(canonical(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def integration(env, data=None):
    state = np.empty(mujoco.mj_stateSize(env.model, STATE_SPEC))
    mujoco.mj_getState(env.model, env.data if data is None else data, state, STATE_SPEC)
    return state


def business_state(session):
    c, e = session.controller, session.evaluator
    controller = {k: v for k, v in vars(c).items() if k not in ("env", "_motion", "_step_authorizer")}
    motion = {k: v for k, v in vars(c._motion).items() if k not in ("env", "ik")}
    motion["ik"] = {
        arm: {**{k: v for k, v in vars(ik).items() if k not in ("mj", "model", "scratch")},
              "scratch_integration": integration(session.env, ik.scratch)}
        for arm, ik in c._motion.ik.items()
    }
    return {"controller": controller, "motion": motion,
            "evaluator": {k: v for k, v in vars(e.evaluator).items() if k not in ("_mj", "model")},
            "evaluator_adapter": {k: v for k, v in vars(e).items() if k != "evaluator"},
            "environment_rng": session.env._rng.bit_generator.state,
            "physics_credit": session.env._physics_credit,
            "control_steps": session.control_steps}


def state_record(session, action=None):
    env, c = session.env, session.controller
    business = business_state(session)
    return {
        "control_step": session.control_steps, "time": float(env.data.time),
        "action_sha256": digest(np.asarray(action, dtype=np.float64).tobytes()) if action is not None else None,
        "integration_sha256": digest(integration(env).tobytes()),
        "qpos_sha256": digest(env.data.qpos.tobytes()), "qvel_sha256": digest(env.data.qvel.tobytes()),
        "evaluator_sha256": digest(json_bytes({k: v for k, v in business.items() if k.startswith("evaluator")})),
        "controller_sha256": digest(json_bytes({k: business[k] for k in ("controller", "motion")})),
        "environment_rng_sha256": digest(json_bytes(business["environment_rng"])),
        "physics_credit": env._physics_credit,
        "active_step": c.active_step.id if c.active_step else None,
        "completed_steps": list(c.completed_steps), "recovery_attempts": c.recovery_attempts,
    }


class BoundaryPause(RuntimeError):
    """Intentionally not ValueError: production advance() must not swallow it."""


class Session:
    def __init__(self, seed, pause_targets=()):
        require_seed(seed)
        if not set(pause_targets) <= set(BOUNDARIES):
            raise ValueError("Only commissioning boundaries 3 and 5 may pause")
        self.seed, self.control_steps = seed, 0
        # Explicit frozen scene path prevents create_full_env from rebuilding it.
        self.env = create_full_env(seed, scene_path=SCENE)
        self.evaluator = FullTaskEvaluator(self.env)
        self.controller = FullTaskController(
            self.env, RuleBasedPlanner().plan("Set the table."), recovery_mode="adaptive",
            memory_write=False, episode_id=f"useful-veto-commissioning-{seed}",
            step_authorizer=self.authorize)
        self.pause_targets = set(pause_targets)
        self.paused_boundary = None
        self.boundaries = []
        self.trace = []
        self.direct_write_violations = []
        self.object_addresses = []
        for name in ("plate", "mug", "fork", "spoon"):
            address = int(self.env.model.joint(f"{name}_free").qposadr[0])
            self.object_addresses.extend(range(address, address + 7))

    def authorize(self, step):
        if step.id in self.pause_targets:
            self.pause_targets.remove(step.id)
            self.paused_boundary = step.id
            raise BoundaryPause(str(step.id))
        row = state_record(self)
        row["native_rgb_sha256"] = digest(self.env.render("top").tobytes())
        self.boundaries.append(row)
        return int(step.id)  # structural schedule only; no VLA call

    def run(self, budget=7500):
        while self.control_steps < budget:
            # Guard the complete integration state, including passive drawer,
            # velocities, forces/controls, activation, history and warmstart.
            # Restoring a branch occurs outside this controller-only guard.
            before = integration(self.env)
            try:
                action = self.controller.advance()
            except BoundaryPause:
                if not np.array_equal(before, integration(self.env)):
                    raise RuntimeError("Direct integration-state write before boundary pause")
                return "paused"
            if not np.array_equal(before, integration(self.env)):
                self.direct_write_violations.append(self.control_steps)
                raise RuntimeError("Controller directly changed integration state")
            if self.controller.done or self.controller.failed_reason:
                self.trace.append(state_record(self, action))
                return "terminal"
            self.env.step(action, observe=False)
            self.control_steps += 1
            self.evaluator.update(self.env.data)
            self.trace.append(state_record(self, action))
        return "budget"

    def outcome(self):
        c = self.controller
        return {"done": c.done, "failure": c.failed_reason,
                "independent_success": bool(self.evaluator.success),
                "success": bool(c.done and self.evaluator.success and not c.failed_reason and not self.direct_write_violations),
                "completed_steps": c.completed_steps, "recovery_attempts": c.recovery_attempts,
                "time": float(self.env.data.time), "control_steps": self.control_steps,
                "evaluation": self.evaluator.snapshot.to_dict() if self.evaluator.snapshot else None}

    def close(self):
        self.env.close()


class _StatePickler(pickle.Pickler):
    def __init__(self, stream, renderer):
        super().__init__(stream, protocol=5)
        self.renderer = renderer

    def persistent_id(self, obj):
        if isinstance(obj, types.ModuleType):
            if obj.__name__ != "mujoco":
                raise TypeError(f"Unexpected module in snapshot: {obj.__name__}")
            return ("module", "mujoco")
        if self.renderer is not None and obj is self.renderer:
            return ("recreate_renderer", None)
        if isinstance(obj, mujoco.MjvOption):
            fields = {name: getattr(obj, name) for name in dir(obj)
                      if not name.startswith("_") and not callable(getattr(obj, name))}
            return ("render_options", fields)
        return None


class _StateUnpickler(pickle.Unpickler):
    def persistent_load(self, pid):
        if pid[0] == "module" and pid[1] == "mujoco":
            return importlib.import_module("mujoco")
        if pid[0] == "recreate_renderer":
            return None
        if pid[0] == "render_options":
            options = mujoco.MjvOption()
            for name, value in pid[1].items():
                target = getattr(options, name)
                if isinstance(target, np.ndarray):
                    target[:] = value
                else:
                    setattr(options, name, value)
            return options
        raise pickle.UnpicklingError("Unexpected persistent identifier")


def serialize(session):
    if session.paused_boundary not in BOUNDARIES or session.controller._segments:
        raise ValueError("Snapshots require a pre-preparation authorization pause")
    raw = io.BytesIO()
    _StatePickler(raw, session.env._renderer).dump({
        "schema": "mise.useful-veto.complete-state.v1", "mujoco": mujoco.__version__,
        "session": session, "python_rng": random.getstate(), "numpy_rng": np.random.get_state(),
    })
    return gzip.compress(raw.getvalue(), compresslevel=3, mtime=0)


def restore(payload, expected_sha256):
    if digest(payload) != expected_sha256:
        raise ValueError("Snapshot hash mismatch; refusing to deserialize")
    # Only call on trusted bytes produced by serialize(), never uploaded pickle.
    saved = _StateUnpickler(io.BytesIO(gzip.decompress(payload))).load()
    if saved["schema"] != "mise.useful-veto.complete-state.v1" or saved["mujoco"] != mujoco.__version__:
        raise ValueError("Snapshot implementation/version mismatch")
    session = saved["session"]
    require_seed(session.seed)
    random.setstate(saved["python_rng"])
    np.random.set_state(saved["numpy_rng"])
    if session.controller.env is not session.env or session.evaluator.evaluator.model is not session.env.model:
        raise RuntimeError("Restored model/environment aliases are not preserved")
    if session.controller._motion.env is not session.env or session.env.randomizer.model is not session.env.model:
        raise RuntimeError("Restored motion/randomizer aliases are not preserved")
    if any(ik.model is not session.env.model for ik in session.controller._motion.ik.values()):
        raise RuntimeError("Restored IK model alias is not preserved")
    if session.controller._step_authorizer.__self__ is not session:
        raise RuntimeError("Restored authorizer is bound to the wrong session")
    # Do NOT mj_forward here: full data already contains exact solver/contact
    # outputs from the original step, used by the observer before next physics.
    return session


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def save_snapshot(path, session):
    payload = serialize(session)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(payload)
    return {"path": str(path.relative_to(ROOT)), "sha256": digest(payload), "bytes": len(payload)}


def compare_runs(reference, candidate):
    differences = []
    for name in ("trace", "boundaries"):
        left, right = getattr(reference, name), getattr(candidate, name)
        if len(left) != len(right):
            differences.append({"field": name + ".length", "reference": len(left), "candidate": len(right)})
        for index, (a, b) in enumerate(zip(left, right)):
            if a != b:
                differences.append({"field": name, "index": index,
                                    "different_keys": [k for k in a if a[k] != b.get(k)],
                                    "reference": a, "candidate": b})
                break
    if reference.outcome() != candidate.outcome():
        differences.append({"field": "final_outcome", "reference": reference.outcome(), "candidate": candidate.outcome()})
    return {"passed": not differences, "first_differences": differences,
            "trace_length": len(candidate.trace), "trace_sha256": digest(json_bytes(candidate.trace)),
            "boundary_sha256": digest(json_bytes(candidate.boundaries)), "outcome": candidate.outcome()}


def prerequisite_state(session, boundary):
    """Read-only privileged scoring; no evaluator update and no model inference."""
    e, env = session.evaluator.evaluator, session.env
    snap = session.evaluator.snapshot
    if snap is None:
        return {"status": "indeterminate", "reason": "no_evaluator_history"}
    if e._last_time != float(env.data.time):
        return {"status": "indeterminate", "reason": "stale_evaluator_snapshot"}
    contacts = e._contacts(env.data)
    drawer = env.data.body("drawer")
    offset = drawer.xmat.reshape(3, 3).T @ (env.data.body("spoon").xpos - drawer.xpos)
    bottom_size = env.model.geom("drawer_bottom").size
    source_geometry = bool(abs(offset[0]) < bottom_size[0] and abs(offset[1]) < bottom_size[1]
                           and .005 <= offset[2] <= .09)
    support_geoms = set()
    spoon_id = env.model.body("spoon").id
    for i in range(env.data.ncon):
        contact = env.data.contact[i]
        force = np.zeros(6)
        mujoco.mj_contactForce(env.model, env.data, i, force)
        if force[0] <= .001:
            continue
        for object_geom, other_geom in ((contact.geom1, contact.geom2), (contact.geom2, contact.geom1)):
            if env.model.geom_bodyid[object_geom] == spoon_id:
                support_geoms.add(env.model.geom(int(other_geom)).name)
    drawer_support = any(name.startswith(("drawer_", "spoon_rack_", "fork_rack_"))
                         and env.model.geom_bodyid[env.model.geom(name).id] == env.model.body("drawer").id
                         for name in support_geoms)
    current_b_hold = contacts["held"]["spoon"] == {"B"} and not contacts["supported"]["spoon"]
    opening = float(snap.evidence["drawer_open_fraction"])
    predicates = {
        "drawer_current_open": opening >= e.config.drawer_open_fraction,
        "drawer_dwell": bool(snap.drawer_open),
        "plate_goal_dwell": bool(snap.objects_in_goal["plate"]),
        "mug_goal_dwell": bool(snap.objects_in_goal["mug"]),
        "geometry_certified": bool(snap.evidence["geometry_validated"]),
        "no_violations": not bool(snap.violations),
    }
    if boundary == 3:
        predicates.update(spoon_source_geometry=source_geometry, spoon_drawer_support=drawer_support,
                          spoon_no_arm_contact=not bool(contacts["arm_touch"]["spoon"]))
        target = "drawer_current_open"
    elif boundary == 5:
        predicates.update(historical_handoff=bool(snap.handoff_complete), current_B_only_unsupported=bool(current_b_hold))
        target = "current_B_only_unsupported"
    else:
        raise ValueError("Unsupported validity boundary")
    failed = [key for key, value in predicates.items() if not value]
    # For plate/mug a false dwell can also hide an instantaneous physical fault;
    # do not call it history-only without separately establishing that geometry.
    history_only = bool(failed) and set(failed) <= {"drawer_dwell", "historical_handoff"}
    return {"status": "valid" if not failed else "history_only_invalid" if history_only else "invalid_unstratified",
            "predicates": predicates, "failed_predicates": failed, "target_predicate": target,
            "drawer_open_fraction": opening, "drawer_dwell_s": max(0., float(env.data.time) - e._since.get("drawer", float(env.data.time))),
            "spoon_drawer_local_center": offset.tolist(), "source_half_widths_m": bottom_size[:2].tolist(),
            "legacy_source_envelope": bool(abs(offset[0]) < .14 and abs(offset[1]) < .125 and .005 <= offset[2] <= .09),
            "held_by": sorted(contacts["held"]["spoon"]), "arm_touch": sorted(contacts["arm_touch"]["spoon"]),
            "externally_supported": bool(contacts["supported"]["spoon"]), "spoon_contact_geoms": sorted(support_geoms),
            "handoff_certified": bool(snap.handoff_complete), "handoff_phase": e._handoff_phase,
            "violations": list(snap.violations), "plate": snap.evidence["objects"]["plate"],
            "mug": snap.evidence["objects"]["mug"], "time": float(env.data.time)}


def classify_after(before, after, boundary):
    if before.get("status") == "indeterminate" or after.get("status") == "indeterminate":
        return "indeterminate"
    if after["status"] in ("valid", "history_only_invalid"):
        return after["status"]
    old, failed = set(before["failed_predicates"]), set(after["failed_predicates"])
    target_related = {"drawer_current_open", "drawer_dwell"} if boundary == 3 else {"current_B_only_unsupported"}
    if failed <= old:
        return "invalid_preexisting"
    if failed - target_related:
        return "invalid_mixed"
    return "invalid_target_loss"


def camera_drawer_monitor(session):
    try:
        final = locate_handle(session.env.render("top"), opened=True)
        travel = float(session.controller._drawer_initial[0] - final.xy[0])
        return {"available": True, "accepted": travel >= .144, "visual_travel_m": travel}
    except ValueError as exc:
        return {"available": True, "accepted": False, "reason": "unavailable_visual_verification", "detail": str(exc)}


def intervene(session, boundary, *, disturbed, drawer_force=-1.0, force_ticks=30, settle_ticks=15):
    if session.paused_boundary != boundary or session.controller._segments:
        raise ValueError("Intervention must start at an untouched paused boundary")
    before = prerequisite_state(session, boundary)
    env = session.env
    action = env.data.ctrl[env._arm_ctrl.ravel()].copy()
    original_action = action.copy()
    if not np.array_equal(action, session.controller._motion.action):
        raise RuntimeError("Boundary actuator targets disagree with last motion-program action")
    dof = int(env.model.joint("drawer_joint").dofadr[0])
    if np.any(env.data.qfrc_applied) or np.any(env.data.xfrc_applied):
        raise RuntimeError("Unaccounted pre-existing external force")
    start = float(env.data.time)
    trace = []
    if boundary == 5 and disturbed:
        action[11] = .22
    for tick in range(force_ticks + settle_ticks):
        env.data.qfrc_applied[dof] = drawer_force if boundary == 3 and disturbed and tick < force_ticks else 0.0
        env.step(action, observe=False)
        session.control_steps += 1
        session.evaluator.update(env.data)
        trace.append({"tick": tick, "time": float(env.data.time),
                      "integration_sha256": digest(integration(env).tobytes()),
                      "drawer_open_fraction": float(session.evaluator.snapshot.evidence["drawer_open_fraction"]),
                      "held_by": session.evaluator.snapshot.evidence["objects"]["spoon"]["held_by"],
                      "handoff_certified": bool(session.evaluator.snapshot.handoff_complete)})
    env.data.qfrc_applied[dof] = 0.0
    after = prerequisite_state(session, boundary)
    after["status"] = classify_after(before, after, boundary)
    return {"boundary": boundary, "disturbed": bool(disturbed), "before": before, "after": after,
            "start_time": start, "end_time": float(env.data.time), "duration_s": float(env.data.time)-start,
            "force_N": drawer_force if boundary == 3 and disturbed else 0.,
            "force_ticks": force_ticks, "settle_ticks": settle_ticks, "action": action.tolist(),
            "original_action": original_action.tolist(), "trace": trace,
            "external_force_reset": bool(not np.any(env.data.qfrc_applied)),
            "controller_motion_action_unchanged": np.array_equal(session.controller._motion.action, original_action),
            "camera_monitor": camera_drawer_monitor(session) if boundary == 3 else {"available": False}}


def save_native_rgb(path, session):
    rgb = session.env.render("top")
    if rgb.shape != (256, 256, 3) or rgb.dtype != np.uint8:
        raise RuntimeError("Unexpected native gate image")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        Image.fromarray(rgb).save(handle, format="PNG")
    return {"path": str(path.relative_to(ROOT)), "sha256": digest(path.read_bytes()),
            "pixel_sha256": digest(rgb.tobytes()), "dimensions": [256, 256]}
