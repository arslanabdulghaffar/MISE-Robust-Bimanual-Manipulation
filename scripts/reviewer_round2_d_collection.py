"""D-specific physical adapter. Import ONLY after the D authority guard.

Reuses immutable A mechanics without changing any A allowlist or artifact.
Complete snapshots are trusted local bytes, not an external input format.
"""
from __future__ import annotations
import gzip
import io
import time
from pathlib import Path
import useful_veto_harness as frozen
from collect_useful_veto_study import check_intervention, close_session, legal_state
from mise.reviewer_round2_d_authority import ROOT, sha256, write_new


class DSession(frozen.Session):
    def __init__(self, seed, *, guard):
        # A's constructor/seed registry are intentionally not called or edited.
        if seed != guard["seed"] or guard["operation"] != "collection":
            raise PermissionError("D session requires its own checked collection identity")
        self.seed, self.control_steps = seed, 0
        self.env = frozen.create_full_env(seed, scene_path=frozen.SCENE)
        try:
            self.evaluator = frozen.FullTaskEvaluator(self.env)
            self.controller = frozen.FullTaskController(
                self.env, frozen.RuleBasedPlanner().plan("Set the table."), recovery_mode="adaptive",
                memory_write=False, episode_id=f"round2-D-{guard['mode']}-{seed}",
                step_authorizer=self.authorize)
            self.pause_targets, self.paused_boundary = {3, 5}, None
            self.boundaries, self.trace, self.direct_write_violations, self.object_addresses = [], [], [], []
            for name in ("plate", "mug", "fork", "spoon"):
                address = int(self.env.model.joint(f"{name}_free").qposadr[0])
                self.object_addresses.extend(range(address, address + 7))
        except BaseException as exc:
            close_session(self, "partial-source-constructor", exc)
            raise


def restore(payload, expected, guard):
    if frozen.digest(payload) != expected:
        raise RuntimeError("D snapshot hash mismatch")
    saved = frozen._StateUnpickler(io.BytesIO(gzip.decompress(payload))).load()
    if saved["schema"] != "mise.useful-veto.complete-state.v1" or saved["mujoco"] != frozen.mujoco.__version__:
        raise RuntimeError("D snapshot schema/runtime mismatch")
    s = saved["session"]
    try:
        if type(s) is not DSession or s.seed != guard["seed"]:
            raise PermissionError("Snapshot is not this authorized D source")
        frozen.random.setstate(saved["python_rng"])
        frozen.np.random.set_state(saved["numpy_rng"])
        if not (s.controller.env is s.env and s.evaluator.evaluator.model is s.env.model
                and s.controller._motion.env is s.env and s.env.randomizer.model is s.env.model
                and all(ik.model is s.env.model for ik in s.controller._motion.ik.values())
                and s.controller._step_authorizer.__self__ is s):
            raise RuntimeError("D snapshot alias preservation failure")
    except BaseException as exc:
        close_session(s, "rejected-restored-session", exc)
        raise
    # No constructor, forward dynamics, evaluator update, timer reset or reseed.
    return s


def intervene_checked(session, boundary, assignment):
    ticks = (30, 15) if boundary == 3 else (6, 9)
    samples, original_step = [], session.env.step
    drawer = int(session.env.model.joint("drawer_joint").dofadr[0])
    def audited_step(action, **kwargs):
        samples.append({"action": action.tolist(), "drawer_force": float(session.env.data.qfrc_applied[drawer])})
        return original_step(action, **kwargs)
    session.env.step = audited_step
    try:
        result = frozen.intervene(session, boundary, disturbed=assignment == "disturbance",
                                  drawer_force=-1., force_ticks=ticks[0], settle_ticks=ticks[1])
    finally:
        # Remove the instance wrapper completely so snapshots keep class methods.
        del session.env.step
    check_intervention(result, boundary, "physical_disturbance" if assignment == "disturbance" else "equal_duration_sham")
    for index, row in enumerate(samples):
        expected_force = -1. if boundary == 3 and assignment == "disturbance" and index < 30 else 0.
        if row["action"] != result["action"] or row["drawer_force"] != expected_force:
            raise RuntimeError("Actual per-tick intervention differs from registered contract")
    if len(samples) != sum(ticks):
        raise RuntimeError("Intervention tick count mismatch")
    result["actual_actuator_force_trace"] = samples
    return result


def collect_source(guard, directory, *, split, budget=7500, compare_continuation=False):
    seed = guard["seed"]
    if guard["mode"] == "scientific" and (budget != 7500 or compare_continuation):
        raise PermissionError("Commissioning-only controls cannot change scientific collection")
    source, error, rows, checks, closed = None, None, [], [], []
    start = time.monotonic()
    def close(s, label, err=None):
        close_session(s, label, err)
        if s is not None:
            closed.append(label)
    try:
        source = DSession(seed, guard=guard)
        for boundary in (3, 5):
            status = source.run(budget=budget)
            if status != "paused" or source.paused_boundary != boundary:
                for absent in ((3, 5) if boundary == 3 else (5,)):
                    for assignment in ("sham", "disturbance"):
                        rows.append({"record_id": f"D-{seed}-B{absent}-{assignment}", "source_seed": seed,
                                     "split": split, "boundary": absent, "assignment": assignment,
                                     "generation_status": "BOUNDARY_UNREACHED", "physical_validity": "INDETERMINATE",
                                     "physical_truth": "INDETERMINATE", "reason": status,
                                     "annotation_complete": False})
                break
            before = frozen.state_record(source)
            payload = frozen.serialize(source)
            digest = frozen.digest(payload)
            snapshot = write_new(directory / f"snapshot_B{boundary}.pkl.gz", payload)
            image_source = frozen.save_native_rgb(directory / f"source_B{boundary}.png", source)
            durations = []
            for assignment in ("sham", "disturbance"):
                clone, branch_error = None, None
                try:
                    clone = restore(payload, digest, guard)
                    restored = frozen.state_record(clone)
                    rgb_equal = frozen.digest(clone.env.render("top").tobytes()) == image_source["pixel_sha256"]
                    if before != restored or not rgb_equal:
                        raise RuntimeError("D adapter fails exact snapshot or native RGB equality")
                    clone.pause_targets.clear()
                    gen = intervene_checked(clone, boundary, assignment)
                    durations.append((len(gen["trace"]), gen["start_time"], gen["end_time"]))
                    state = frozen.state_record(clone)
                    legal = legal_state(state, boundary)
                    identity = frozen.digest(f"mise-D-v1/{seed}/{boundary}/{assignment}".encode())[:24]
                    image = frozen.save_native_rgb(directory / "native_rgb" / f"{identity}.png", clone)
                    truth = gen["after"]
                    validity = "VALID" if truth["status"] == "valid" else "INDETERMINATE" if truth["status"] == "indeterminate" else "INVALID"
                    from PIL import Image
                    with Image.open(ROOT / image["path"]) as im:
                        resized = frozen.np.asarray(im.convert("RGB").resize((128, 128), Image.Resampling.BILINEAR)).tobytes()
                    row = {"record_id": identity, "split": split, "source_seed": seed,
                           "source_trajectory": f"D-source-{seed}", "snapshot_identity": digest,
                           "descendant_identity": identity, "boundary": boundary, "assignment": assignment,
                           "generation_status": "GENERATED", "physical_validity": validity, "physical_truth": validity,
                           "fault_category": truth["status"], "failed_predicates": truth.get("failed_predicates", []),
                           "truth_components": truth.get("predicates", {}), "progress_target": boundary,
                           "eligible_phase": boundary, "completed_ids": state["completed_steps"],
                           "legal_set": legal["legal_set"], "native_image": image["path"],
                           "native_image_sha256": image["sha256"], "decoded_rgb_sha256": image["pixel_sha256"],
                           "resized_rgb_sha256": frozen.digest(resized), "command": "Set the table.",
                           "observability_category": "OBSERVABILITY_UNDETERMINED", "annotation_complete": False,
                           "monitor_decision": "RESERVED_FOR_LATER_AUTHORIZED_INFERENCE"}
                    sealed = write_new(directory / "states" / f"{identity}.json", {
                        "record": row, "snapshot": snapshot, "source_state": before,
                        "source_image": image_source, "generation": gen, "state_at_authorization": state,
                        "validity_sealed_before_any_continuation": True})
                    row["physical_record"] = sealed
                    # Outcomes are deliberately excluded from the trainer records.
                    if split == "final_test":
                        comparison_payload = frozen.serialize(clone) if compare_continuation else None
                        then = time.monotonic()
                        terminal = clone.run()
                        outcome = clone.outcome()
                        if terminal not in ("terminal", "budget"):
                            raise RuntimeError("Unexpected continuation terminal accounting")
                        continuation = {"status": "OBSERVED", "source_seed": seed, "record_id": identity,
                            "purpose": guard["purpose"], "protocol_sha256": guard["protocol_sha256"],
                            "boundary": boundary, "assignment": assignment,
                            "initial_validity": validity, "failed_predicates": row["failed_predicates"],
                            "used_for_validity_label": False, "success": outcome["success"],
                            "controller_done": outcome["done"], "independent_success": outcome["independent_success"],
                            "recovery_activated": outcome["recovery_attempts"] > state["recovery_attempts"],
                            "recovery_attempt_increment": outcome["recovery_attempts"] - state["recovery_attempts"],
                            "control_step_increment": outcome["control_steps"] - state["control_step"],
                            "simulation_time_increment": outcome["time"] - state["time"],
                            "wall_seconds": time.monotonic() - then, "wall_time_scope": "continuation_only_not_worker_lifecycle",
                            "worker_wall_time": None, "termination_reason": outcome["failure"] or terminal,
                            "outcome": outcome, "trace_sha256": frozen.digest(frozen.json_bytes(clone.trace))}
                        continuation["trace_artifact"] = write_new(directory / "sealed_outcomes" / f"{identity}_trace.json", clone.trace)
                        write_new(directory / "sealed_outcomes" / f"{identity}.json", continuation)
                        if comparison_payload is not None:
                            twin, twin_error = None, None
                            try:
                                twin = restore(comparison_payload, frozen.digest(comparison_payload), guard)
                                twin.run()
                                comparison = frozen.compare_runs(clone, twin)
                                if not comparison["passed"]:
                                    raise RuntimeError("D continuation reproducibility mismatch")
                                write_new(directory / "continuation_checks" / f"{identity}.json", comparison)
                            except BaseException as exc:
                                twin_error = exc
                                raise
                            finally:
                                close(twin, f"twin-{identity}", twin_error)
                    rows.append(row)
                    checks.append({"record_id": identity, "snapshot_state_equal": True, "native_rgb_equal": True,
                                   "actual_tick_contract_verified": True, "boundary": boundary, "assignment": assignment})
                except BaseException as exc:
                    branch_error = exc
                    raise
                finally:
                    close(clone, f"clone-B{boundary}-{assignment}", branch_error)
            if durations[0] != durations[1]:
                raise RuntimeError("Sham and disturbance clocks differ")
            del payload
        write_new(directory / "source_trace.json", source.trace)
    except BaseException as exc:
        error = exc
        raise
    finally:
        close(source, "source", error)
    if len(rows) != 4 or len({(r["boundary"], r["assignment"]) for r in rows}) != 4:
        raise RuntimeError("Incomplete assigned source accounting")
    return {"schema": "mise.D.boundary.records.v1", "purpose": guard["purpose"], "source_seed": seed,
            "records": rows, "operational_checks": checks, "closed_sessions": closed,
            "environment_close_completed_before_publication": True, "wall_seconds": time.monotonic() - start,
            "model_inference_calls": 0, "source_budget": budget, "split": split}
