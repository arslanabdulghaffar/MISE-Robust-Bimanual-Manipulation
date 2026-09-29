"""Sequential, immutable episode collection for the preregistered Phase 4 study."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from runpy import run_path

import numpy as np
import torch
import yaml

from mise.full_task import FullTaskController, FullTaskEvaluator, create_full_env
from mise.learning.vla_runtime import TorchVLAPlanner
from mise.planner import RuleBasedPlanner
from vla_closed_loop_support import BoundaryFrames, gate_semantics, render_snapshot


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_closed_loop_50_protocol.yaml"
COMMAND = "Set the table."
VARIANTS = ("ungated", "oracle", "vla_42", "vla_123", "vla_2026", "vla_3407", "vla_7777")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def dump_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def load_protocol() -> dict:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "frozen_before_study_outcomes":
        raise ValueError("closed-loop protocol is not frozen")
    if protocol["population"]["seeds"] != list(range(9001, 9051)) or tuple(protocol["variants"]) != VARIANTS:
        raise ValueError("study seed or variant population changed")
    if protocol["population"]["command"] != COMMAND or protocol["population"]["control_step_budget"] != 7500:
        raise ValueError("frozen task or step budget changed")
    if sha256(ROOT / protocol["population"]["seed_audit"]) != protocol["population"]["seed_audit_sha256"]:
        raise ValueError("fresh-seed audit changed")
    for path, digest in protocol["integrity"]["frozen_source_sha256"].items():
        if sha256(ROOT / path) != digest:
            raise ValueError(f"frozen implementation changed: {path}")
    for seed, digest in protocol["models"]["checkpoint_sha256"].items():
        if sha256(ROOT / protocol["models"]["directory_pattern"].format(seed=seed)) != digest:
            raise ValueError(f"frozen checkpoint changed: {seed}")
    return protocol


def fingerprint(protocol: dict) -> dict:
    return {"protocol_sha256": sha256(PROTOCOL), "runner_sha256": sha256(Path(__file__)),
            "support_sha256": sha256(ROOT / "scripts/vla_closed_loop_support.py"),
            "source_sha256": protocol["integrity"]["frozen_source_sha256"]}


def require_pushed(protocol: dict) -> dict:
    paths = [PROTOCOL, Path(__file__), ROOT / "scripts/vla_closed_loop_support.py",
             ROOT / protocol["sanity"]["artifact"], ROOT / protocol["population"]["seed_audit"]]
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()[0]
    for path in paths:
        relative = str(path.relative_to(ROOT))
        subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", relative], cwd=ROOT, check=True)
        blob = subprocess.check_output(["git", "show", f"{remote}:{relative}"], cwd=ROOT)
        if hashlib.sha256(blob).hexdigest() != sha256(path):
            raise ValueError(f"uncommitted or unpushed study prerequisite: {relative}")
    sanity = json.loads((ROOT / protocol["sanity"]["artifact"]).read_text())
    if sanity.get("passed") is not True or sanity["fingerprint"] != fingerprint(protocol):
        raise ValueError("successful sanity does not match frozen implementation")
    return {"research_main_at_start": remote,
            "protocol_commit": subprocess.check_output(["git", "log", "-1", "--format=%H", "--", str(PROTOCOL.relative_to(ROOT))], cwd=ROOT, text=True).strip()}


def physical_failure(controller, evaluator, direct_write: bool, budget: int) -> str | None:
    if direct_write:
        return "Controller modified free-object state."
    if controller.failed_reason:
        return controller.failed_reason
    if not controller.done:
        return f"Controller did not finish within the evaluation step budget ({budget})."
    if not evaluator.success:
        if evaluator.snapshot is None:
            return "No independent evaluation snapshot was produced."
        snapshot = evaluator.snapshot
        unmet = [f"placement:{name}" for name, valid in snapshot.objects_in_goal.items() if not valid]
        if not snapshot.drawer_open:
            unmet.append("drawer_open")
        if not snapshot.handoff_complete:
            unmet.append("physical_handoff")
        unmet.extend(snapshot.violations)
        return "Independent evaluation failed: " + ", ".join(unmet or ["contact provenance or geometry certification"])
    return None


def evaluate_episode(seed: int, variant: str, protocol: dict, scene: Path,
                     policies: dict[int, TorchVLAPlanner], device: str, *, sanity: bool = False) -> dict:
    started = time.monotonic()
    model_seed = int(variant[4:]) if variant.startswith("vla_") else None
    env = create_full_env(seed, scene_path=scene)
    controller = None
    decisions = []
    control_index = 0
    visual_directory = None
    if not sanity and seed == 9001 and variant == "vla_2026":
        visual_directory = ROOT / protocol["outputs"]["visualization"]
    frames = BoundaryFrames(env, visual_directory)
    try:
        initial_qpos_hash = hashlib.sha256(env.data.qpos.tobytes()).hexdigest()

        def authorize(step):
            raw = None
            if model_seed is not None:
                raw = env.render("top")
                torch.cuda.synchronize(device)
                began = time.perf_counter()
                prediction = policies[model_seed].predict(raw, COMMAND)
                torch.cuda.synchronize(device)
                latency = (time.perf_counter() - began) * 1000.0
                phase, confidence = int(prediction["phase"]), float(prediction["confidence"])
            else:
                phase = 0 if variant == "probe_wait" else 6 if variant == "probe_illegal" else int(step.id)
                confidence, latency = None, None
            semantics = gate_semantics(phase, int(step.id), controller.completed_steps)
            record = {
                "decision_index": len(decisions), "control_step_index": control_index,
                "active_step": {"id": int(step.id), "skill": step.skill, "arm": step.arm,
                                "object": step.object, "target": step.target},
                "expected_phase": int(step.id), "predicted_phase": phase,
                **semantics, "confidence": confidence, "inference_latency_ms": latency,
                "command": COMMAND, "simulation_seconds": float(env.data.time),
            }
            decisions.append(record)
            boundary = {1: "drawer_mug_start", 2: "plate_start_after_drawer_mug",
                        3: "retrieval_start_after_plate", 4: "handoff_start_after_retrieval",
                        5: "spoon_placement_start_after_handoff", 6: "fork_start_after_spoon_placement"}
            frames.capture(boundary[int(step.id)], controller, record, raw)
            # Only phase/confidence/timing enter the unchanged controller API.
            return {"phase": phase, "confidence": confidence if confidence is not None else 1.0,
                    "latency_ms": latency if latency is not None else 0.0, "command": COMMAND}

        controller = FullTaskController(
            env, RuleBasedPlanner().plan(COMMAND), recovery_mode="adaptive",
            episode_id=f"phase4-{variant}-{seed}", memory_write=False,
            step_authorizer=None if variant == "ungated" else authorize,
        )
        evaluator = FullTaskEvaluator(env)
        frames.capture("initial", controller)
        addresses = []
        for name in ("plate", "fork", "spoon", "mug"):
            start = int(env.model.joint(f"{name}_free").qposadr[0])
            addresses.extend(range(start, start + 7))
        checks, violations, physical_steps = 0, [], 0
        action_digest, state_digest = hashlib.sha256(), hashlib.sha256()
        exception = None
        try:
            for control_index in range(protocol["population"]["control_step_budget"]):
                before = env.data.qpos[addresses].copy()
                action = controller.advance()
                checks += 1
                action_digest.update(np.asarray(action, dtype=np.float64).tobytes())
                if not np.array_equal(before, env.data.qpos[addresses]):
                    violations.append({"control_step": control_index, "simulation_seconds": float(env.data.time)})
                    break
                # Check the research log against actual production decisions.
                evidence = controller.evidence.get("vla_decisions", [])
                if len(evidence) != len(decisions):
                    raise RuntimeError("research and production gate counts disagree")
                for expected, actual in zip(decisions, evidence):
                    if expected["predicted_phase"] != actual["predicted_phase"] or expected["expected_phase"] != actual["expected_phase"]:
                        raise RuntimeError("research and production gate decisions disagree")
                    if expected["accepted"] and (actual.get("acceptance") != expected["acceptance_reason"]
                        or actual.get("latest_completed_phase") != expected["latest_completed_phase"]):
                        raise RuntimeError("research and production acceptance semantics disagree")
                if controller.done or controller.failed_reason:
                    break
                env.step(action, observe=False)
                physical_steps += 1
                state_digest.update(env.data.qpos.tobytes())
                evaluator.update(env.data)
        except Exception:
            exception = traceback.format_exc()

        rejected = [row for row in decisions if not row["accepted"]]
        if len(rejected) > 1:
            raise RuntimeError("fail-closed study unexpectedly retried rejected authorization")
        direct_write = bool(violations)
        failure = physical_failure(controller, evaluator, direct_write, protocol["population"]["control_step_budget"])
        success = bool(controller.done and evaluator.success and not controller.failed_reason and not direct_write and exception is None)
        if exception is not None:
            failure = "Research runner exception: " + exception.splitlines()[-1]
        if direct_write or exception is not None:
            category = "mixed_other"
        elif rejected:
            category = "vla_gate_failure"
            if not controller.failed_reason or not controller.failed_reason.startswith("VLA progress gate predicted phase"):
                raise RuntimeError("rejected callback did not fail closed in the controller")
        else:
            category = "success" if success else "physical_controller_failure"
        frames.capture("terminal", controller)
        visualization_frames = frames.finish(failure)
        render_check = None
        if sanity and variant == "vla_2026":
            before_render = env.data.qpos.copy()
            before_qvel, before_ctrl = env.data.qvel.copy(), env.data.ctrl.copy()
            before_dimensions = [env.model.vis.global_.offwidth, env.model.vis.global_.offheight]
            rgb = render_snapshot(env, before_render)
            render_check = {"shape": list(rgb.shape), "live_qpos_unchanged": bool(np.array_equal(before_render, env.data.qpos)),
                            "live_qvel_unchanged": bool(np.array_equal(before_qvel, env.data.qvel)),
                            "live_ctrl_unchanged": bool(np.array_equal(before_ctrl, env.data.ctrl)),
                            "live_render_dimensions_unchanged": before_dimensions == [env.model.vis.global_.offwidth, env.model.vis.global_.offheight]}
            if rgb.shape != (768, 768, 3) or not all(value for key, value in render_check.items() if key != "shape"):
                raise ValueError("isolated high-resolution rendering sanity failed")
        return {
            "seed": seed, "variant": variant, "model_seed": model_seed,
            "command": COMMAND, "success": success, "controller_done": controller.done,
            "independent_full_task_success": bool(evaluator.success),
            "completed_steps": list(controller.completed_steps),
            "controller_failure": controller.failed_reason, "failure": failure,
            "failure_step": ({"id": int(controller.active_step.id), "skill": controller.active_step.skill,
                              "arm": controller.active_step.arm, "object": controller.active_step.object,
                              "target": controller.active_step.target}
                             if not success and controller.active_step is not None else None),
            "physical_failure_reason": failure if category == "physical_controller_failure" else None,
            "gate_failure_reason": controller.failed_reason if rejected else None,
            "failure_category": category, "runner_exception": exception,
            "recovery_attempts": controller.recovery_attempts,
            "simulation_seconds": float(env.data.time), "wall_seconds": time.monotonic() - started,
            "control_steps": physical_steps, "direct_object_write": direct_write,
            "object_write_audit": {"checks": checks, "violations": violations, "qpos_addresses": addresses},
            "decision_count": len(decisions), "vla_decision_count": len(decisions) if model_seed is not None else 0,
            "decisions": decisions, "gate_rejection": rejected[0] if rejected else None,
            "action_sha256": action_digest.hexdigest(), "physics_qpos_sha256": state_digest.hexdigest(),
            "initial_qpos_sha256": initial_qpos_hash,
            "randomization": {"object_offsets_m": env.last_randomization.object_offsets_m,
                              "mass_scale": env.last_randomization.mass_scale,
                              "friction_scale": env.last_randomization.friction_scale},
            "evaluation": evaluator.snapshot.to_dict() if evaluator.snapshot else None,
            "controller_evidence": controller.evidence,
            "visualization_frames": visualization_frames, "sanity_render_check": render_check,
        }
    finally:
        env.close()


def structural_mismatches(first: dict, second: dict) -> list[str]:
    fields = ("success", "controller_done", "independent_full_task_success", "completed_steps",
              "failure", "recovery_attempts", "simulation_seconds", "control_steps",
              "direct_object_write", "action_sha256", "physics_qpos_sha256", "initial_qpos_sha256", "randomization")
    return [field for field in fields if first[field] != second[field]]


def provenance(device: str) -> dict:
    return {"python": platform.python_version(), "platform": platform.platform(),
            "packages": {name: importlib.metadata.version(name) for name in ("torch", "torchvision", "mujoco", "numpy", "Pillow")},
            "device": device, "gpu": torch.cuda.get_device_name(device),
            "cuda": torch.version.cuda, "MUJOCO_GL": os.environ.get("MUJOCO_GL"),
            "torch_num_threads": torch.get_num_threads(), "render_backend": "osmesa",
            "inference_latency_scope": "synchronized prediction call including preprocessing, excluding render and model loading"}


def validate_episode(payload: dict, protocol: dict, seed: int, variant: str, frozen: dict) -> None:
    if payload["fingerprint"] != frozen or payload["seed"] != seed or payload["variant"] != variant:
        raise ValueError("saved episode provenance mismatch")
    row = payload["result"]
    if row["seed"] != seed or row["variant"] != variant or row["model_seed"] != protocol["variants"][variant]["model_seed"]:
        raise ValueError("saved episode identity mismatch")
    if row["decision_count"] != len(row["decisions"]) or row["direct_object_write"] != bool(row["object_write_audit"]["violations"]):
        raise ValueError("saved episode decision/audit mismatch")
    for decision in row["decisions"]:
        prior = [] if decision["latest_completed_phase"] is None else [decision["latest_completed_phase"]]
        semantic = gate_semantics(decision["predicted_phase"], decision["expected_phase"], prior)
        if any(decision[key] != value for key, value in semantic.items()):
            raise ValueError("saved gate semantics mismatch")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--sanity", action="store_true")
    modes.add_argument("--study", action="store_true")
    modes.add_argument("--validate-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    protocol = load_protocol()
    frozen = fingerprint(protocol)
    if args.validate_only:
        print("Frozen Phase 4 inputs valid; no episode executed")
        return
    if not args.device.startswith("cuda") or not torch.cuda.is_available():
        raise ValueError("frozen study requires CUDA")
    if os.environ.get("MUJOCO_GL") != "osmesa":
        raise ValueError("set MUJOCO_GL=osmesa before starting the frozen research runner")
    final_output = ROOT / (protocol["sanity"]["artifact"] if args.sanity else protocol["outputs"]["results"])
    if final_output.exists():
        raise FileExistsError(f"refusing to overwrite completed output {final_output}")
    study_freeze = require_pushed(protocol) if args.study else None
    directory = ROOT / protocol["outputs"]["episodes"]
    if args.study and directory.exists() and any(directory.iterdir()) and not args.resume:
        raise FileExistsError("episode files exist; use --resume to validate and continue")
    lock_path = ROOT / "artifacts/research/vla_closed_loop_execution.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        created = now()
        model_seeds = [2026] if args.sanity else list(protocol["models"]["checkpoint_sha256"])
        # Load Torch/CUDA before any MuJoCo rendering context, as in the original runner.
        policies = {seed: TorchVLAPlanner(ROOT / protocol["models"]["directory_pattern"].format(seed=seed), device=args.device)
                    for seed in model_seeds}
        scene = run_path(str(ROOT / "scripts/build_full_scene.py"))["build_full_scene"]()
        runtime = provenance(args.device)
        if args.sanity:
            rows = []
            for variant in protocol["sanity"]["variants"]:
                row = evaluate_episode(99992, variant, protocol, scene, policies, args.device, sanity=True)
                rows.append(row)
                print(json.dumps({"sanity_seed": 99992, "variant": variant, "success": row["success"],
                                  "failure_category": row["failure_category"], "decisions": row["decision_count"],
                                  "wall_seconds": row["wall_seconds"]}), flush=True)
            checks = {
                "baseline_oracle_physical_match": not structural_mismatches(rows[0], rows[1]),
                "all_object_audits_clear": all(not row["direct_object_write"] for row in rows),
                "no_runner_exceptions": all(row["runner_exception"] is None for row in rows),
                "learned_decisions_recorded": rows[2]["decision_count"] > 0,
                "wait_rejected_at_initial_boundary": rows[3]["failure_category"] == "vla_gate_failure" and rows[3]["control_steps"] == 0 and rows[3]["decision_count"] == 1,
                "illegal_rejected_at_initial_boundary": rows[4]["failure_category"] == "vla_gate_failure" and rows[4]["control_steps"] == 0 and rows[4]["decision_count"] == 1,
                "isolated_render_live_state_unchanged": bool(rows[2]["sanity_render_check"]["live_qpos_unchanged"]),
            }
            report = {"schema_version": "mise.research.vla-closed-loop-sanity.v1", "passed": all(checks.values()),
                      "checks": checks, "fingerprint": frozen, "created_at": created, "completed_at": now(),
                      "provenance": runtime, "scene_sha256": sha256(scene), "results": rows}
            dump_new(final_output, report)
            if not report["passed"]:
                raise ValueError("sanity failed; study execution is blocked")
            print(f"Sanity passed; saved {final_output}", flush=True)
            return

        report = {"schema_version": "mise.research.vla-closed-loop-50.v1", "status": "complete",
                  **frozen, "seeds": protocol["population"]["seeds"], "created_at": created,
                  "provenance": runtime, "protocol_freeze": study_freeze, "scene_sha256": sha256(scene),
                  "visualization_manifest": str(Path(protocol["outputs"]["visualization"]) / "manifest.json"),
                  "episode_files": [], "variants": {}}
        for variant, settings in protocol["variants"].items():
            model_seed = settings["model_seed"]
            report["variants"][variant] = {"model_seed": model_seed,
                "checkpoint_sha256": protocol["models"]["checkpoint_sha256"].get(model_seed), "results": []}
        completed = 0
        for seed in protocol["population"]["seeds"]:
            for variant in VARIANTS:
                output = directory / f"seed_{seed}_{variant}.json"
                if output.exists():
                    payload = json.loads(output.read_text())
                    validate_episode(payload, protocol, seed, variant, frozen)
                    row = payload["result"]
                else:
                    row = evaluate_episode(seed, variant, protocol, scene, policies, args.device)
                    payload = {"schema_version": "mise.research.vla-closed-loop-episode.v1", "fingerprint": frozen,
                               "seed": seed, "variant": variant, "saved_at": now(), "result": row}
                    dump_new(output, payload)
                report["variants"][variant]["results"].append(row)
                report["episode_files"].append({"path": str(output.relative_to(ROOT)), "sha256": sha256(output)})
                completed += 1
                print(json.dumps({"completed": completed, "planned": 350, "seed": seed, "variant": variant,
                                  "success": row["success"], "failure_category": row["failure_category"],
                                  "recovery_attempts": row["recovery_attempts"], "decisions": row["decision_count"],
                                  "wall_seconds": round(row["wall_seconds"], 3)}), flush=True)
        load_protocol()  # Verify all frozen code and checkpoint bytes again.
        report["completed_at"] = now()
        report["visualization_manifest_sha256"] = sha256(ROOT / report["visualization_manifest"])
        dump_new(final_output, report)
        print(f"Completed all 350 episodes: {final_output}", flush=True)


if __name__ == "__main__":
    main()
