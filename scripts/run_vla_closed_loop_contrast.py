"""Frozen Phase 5 gate-only contrast collection; never reruns Phase 4."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import time
import traceback
from pathlib import Path
from runpy import run_path

import numpy as np
import torch
import yaml

from mise.full_task import FullTaskController, FullTaskEvaluator, create_full_env
from mise.learning.vla_runtime import TorchVLAPlanner
from mise.planner import RuleBasedPlanner
from run_vla_closed_loop_50 import dump_new, now, physical_failure, provenance, sha256
from vla_closed_loop_support import gate_semantics
from vla_closed_loop_contrast_support import ControllerRenderAudit, GateFrames, prepare_gate_image


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_closed_loop_contrast_protocol.yaml"
VARIANTS = ("ungated", "vla_clean", "vla_moderate", "vla_strong")
COMMAND = "Set the table."


def frozen_sources(protocol: dict) -> dict:
    inherited = protocol["integrity"]["inherited_frozen_sources"]
    sources = yaml.safe_load((ROOT / inherited).read_text())["integrity"]["frozen_source_sha256"].copy()
    for path in [inherited, *protocol["integrity"]["additional_frozen_sources"]]:
        blob = subprocess.check_output(["git", "show", f"{protocol['base_research_commit']}:{path}"], cwd=ROOT)
        sources[path] = hashlib.sha256(blob).hexdigest()
    return sources


def load_protocol() -> tuple[dict, dict, dict]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "frozen_before_study_outcomes" or protocol["population"]["seeds"] != list(range(9101, 9131)) or tuple(protocol["variants"]) != VARIANTS:
        raise ValueError("frozen Phase 5 population changed")
    if protocol["population"]["command"] != COMMAND or protocol["population"]["control_step_budget"] != 7500:
        raise ValueError("frozen command/budget changed")
    sources = frozen_sources(protocol)
    for path, digest in sources.items():
        if sha256(ROOT / path) != digest:
            raise ValueError(f"prior frozen source changed: {path}")
    model = protocol["model"]
    if model["training_seed"] != 2026 or sha256(ROOT / model["checkpoint"]) != model["checkpoint_sha256"]:
        raise ValueError("checkpoint changed")
    population = protocol["population"]
    if sha256(ROOT / population["seed_audit"]) != population["seed_audit_sha256"]:
        raise ValueError("fresh seed audit changed")
    contrast = protocol["contrast"]
    for path_key, hash_key in (("source_protocol", "source_protocol_sha256"), ("implementation", "implementation_sha256")):
        if sha256(ROOT / contrast[path_key]) != contrast[hash_key]:
            raise ValueError("Phase 3B contrast source changed")
    original = yaml.safe_load((ROOT / contrast["source_protocol"]).read_text())
    for severity, value in (("moderate", .5), ("strong", .25)):
        if original["visual"]["contrast"][severity] != value or contrast[severity]["visual_value"] != value:
            raise ValueError("Phase 3B contrast factors changed")
    if contrast["clean"]["visual_family"] is not None or contrast["clean"]["visual_value"] is not None:
        raise ValueError("clean must bypass corruption")
    return protocol, original, sources


def fingerprint(sources: dict) -> dict:
    return {"protocol_sha256": sha256(PROTOCOL), "runner_sha256": sha256(Path(__file__)),
            "support_sha256": sha256(ROOT / "scripts/vla_closed_loop_contrast_support.py"), "source_sha256": sources}


def require_pushed(protocol: dict, frozen: dict) -> dict:
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()[0]
    for relative in (str(PROTOCOL.relative_to(ROOT)), "scripts/run_vla_closed_loop_contrast.py",
                     "scripts/vla_closed_loop_contrast_support.py", protocol["population"]["seed_audit"], protocol["sanity"]["artifact"]):
        path = ROOT / relative
        subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", relative], cwd=ROOT, check=True)
        blob = subprocess.check_output(["git", "show", f"{remote}:{relative}"], cwd=ROOT)
        if hashlib.sha256(blob).hexdigest() != sha256(path):
            raise ValueError(f"prerequisite not pushed unchanged: {relative}")
    sanity = json.loads((ROOT / protocol["sanity"]["artifact"]).read_text())
    if sanity.get("passed") is not True or sanity["fingerprint"] != frozen:
        raise ValueError("successful sanity does not match frozen implementation")
    return {"research_main_at_start": remote,
            "protocol_commit": subprocess.check_output(["git", "log", "-1", "--format=%H", "--", str(PROTOCOL.relative_to(ROOT))], cwd=ROOT, text=True).strip()}


def isolation_pair(first: dict, second: dict) -> dict:
    """Compare observed common prefixes only; never invent post-rejection data."""
    differences = [key for key in ("initial_qpos_sha256", "randomization") if first[key] != second[key]]
    left, right = first["isolation"]["controller_render_trace"], second["isolation"]["controller_render_trace"]
    common = min(len(left), len(right))
    trace_mismatch = [index for index in range(common) if left[index] != right[index]]
    by_phase = {row["expected_phase"]: row for row in first["decisions"]}
    boundaries, mismatches = [], []
    for row in second["decisions"]:
        phase = row["expected_phase"]
        if phase not in by_phase:
            continue
        baseline = by_phase[phase]
        boundaries.append(phase)
        fields = [key for key in ("control_step_index", "simulation_seconds", "controller_prefix", "execution_prefix") if baseline[key] != row[key]]
        if baseline["image_transform"]["raw_rgb_sha256"] != row["image_transform"]["raw_rgb_sha256"]:
            fields.append("raw_rgb_sha256")
        if fields:
            mismatches.append({"expected_phase": phase, "fields": fields})
    return {"initial_environment_mismatches": differences, "common_controller_render_count": common,
            "controller_trace_mismatch_indices": trace_mismatch, "common_gate_phases": boundaries,
            "gate_boundary_mismatches": mismatches, "controller_trace_lengths": [len(left), len(right)],
            "passed": not differences and not trace_mismatch and not mismatches}


def evaluate_episode(seed: int, variant: str, protocol: dict, original: dict,
                     scene: Path, policy: TorchVLAPlanner, device: str, *, sanity: bool = False) -> dict:
    started = time.monotonic()
    settings = protocol["variants"][variant]
    model_seed, severity = settings["model_seed"], settings["severity"]
    env = create_full_env(seed, scene_path=scene)
    audit = ControllerRenderAudit(env)
    visual_directory = ROOT / protocol["outputs"]["visualization"] / variant if not sanity and seed == 9101 and model_seed is not None else None
    frames = GateFrames(visual_directory)
    decisions = []
    controller = None
    control_index = physical_steps = 0
    action_digest, state_digest = hashlib.sha256(), hashlib.sha256()
    try:
        initial_qpos_hash = hashlib.sha256(env.data.qpos.tobytes()).hexdigest()

        def authorize(step):
            raw = audit.render_gate("top")
            gate, transform = prepare_gate_image(raw, severity, original, f"seed-{seed}/phase-{step.id}")
            prefix = {"action_sha256": action_digest.hexdigest(), "physics_qpos_sha256": state_digest.hexdigest(), "control_steps": physical_steps}
            torch.cuda.synchronize(device)
            began = time.perf_counter()
            prediction = policy.predict(gate, COMMAND)
            torch.cuda.synchronize(device)
            latency = (time.perf_counter() - began) * 1000.0
            unchanged = hashlib.sha256(raw.tobytes()).hexdigest() == transform["raw_rgb_sha256"]
            if not unchanged or hashlib.sha256(gate.tobytes()).hexdigest() != transform["gate_rgb_sha256"]:
                raise RuntimeError("inference changed source or gate image pixels")
            phase = int(prediction["phase"])
            record = {"decision_index": len(decisions), "control_step_index": control_index,
                      "active_step": {"id": int(step.id), "skill": step.skill, "arm": step.arm, "object": step.object, "target": step.target},
                      "expected_phase": int(step.id), "predicted_phase": phase,
                      **gate_semantics(phase, int(step.id), controller.completed_steps),
                      "confidence": float(prediction["confidence"]), "inference_latency_ms": latency,
                      "command": COMMAND, "simulation_seconds": float(env.data.time),
                      "image_transform": transform, "raw_unchanged_after_inference": unchanged,
                      "controller_prefix": audit.snapshot(), "execution_prefix": prefix}
            decisions.append(record)
            frames.capture(raw, gate, record)
            return {"phase": phase, "confidence": record["confidence"], "latency_ms": latency, "command": COMMAND}

        controller = FullTaskController(env, RuleBasedPlanner().plan(COMMAND), recovery_mode="adaptive",
                                        episode_id=f"phase5-{variant}-{seed}", memory_write=False,
                                        step_authorizer=None if model_seed is None else authorize)
        evaluator = FullTaskEvaluator(env)
        addresses = []
        for name in ("plate", "fork", "spoon", "mug"):
            start = int(env.model.joint(f"{name}_free").qposadr[0])
            addresses.extend(range(start, start + 7))
        checks, violations, exception = 0, [], None
        try:
            for control_index in range(protocol["population"]["control_step_budget"]):
                audit.control_step_index = control_index
                before = env.data.qpos[addresses].copy()
                action = controller.advance()
                checks += 1
                action_digest.update(np.asarray(action, dtype=np.float64).tobytes())
                if not np.array_equal(before, env.data.qpos[addresses]):
                    violations.append({"control_step": control_index, "simulation_seconds": float(env.data.time)})
                    break
                evidence = controller.evidence.get("vla_decisions", [])
                if len(evidence) != len(decisions):
                    raise RuntimeError("production/research decision count mismatch")
                for expected, actual in zip(decisions, evidence):
                    if any(expected[key] != actual[key] for key in ("predicted_phase", "expected_phase")):
                        raise RuntimeError("production/research decision mismatch")
                    if expected["accepted"] and (actual.get("acceptance") != expected["acceptance_reason"] or actual.get("latest_completed_phase") != expected["latest_completed_phase"]):
                        raise RuntimeError("production gate semantics changed")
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
            raise RuntimeError("fail-closed gate retried a rejection")
        direct_write = bool(violations)
        failure = physical_failure(controller, evaluator, direct_write, protocol["population"]["control_step_budget"])
        success = bool(controller.done and evaluator.success and not controller.failed_reason and not direct_write and exception is None)
        if exception is not None:
            failure = "Research runner exception: " + exception.splitlines()[-1]
        category = "mixed_other" if direct_write or exception is not None else "vla_gate_failure" if rejected else "success" if success else "physical_controller_failure"
        if rejected and (not controller.failed_reason or not controller.failed_reason.startswith("VLA progress gate predicted phase")):
            raise RuntimeError("rejection did not fail closed in production controller")
        visual = frames.finish(failure)
        return {"seed": seed, "variant": variant, "model_seed": model_seed, "severity": severity,
                "command": COMMAND, "success": success, "controller_done": controller.done,
                "independent_full_task_success": bool(evaluator.success), "completed_steps": list(controller.completed_steps),
                "controller_failure": controller.failed_reason, "failure": failure,
                "failure_step": ({"id": int(controller.active_step.id), "skill": controller.active_step.skill, "arm": controller.active_step.arm, "object": controller.active_step.object, "target": controller.active_step.target} if not success and controller.active_step is not None else None),
                "physical_failure_reason": failure if category == "physical_controller_failure" else None,
                "gate_failure_reason": controller.failed_reason if rejected else None,
                "failure_category": category, "runner_exception": exception, "recovery_attempts": controller.recovery_attempts,
                "simulation_seconds": float(env.data.time), "wall_seconds": time.monotonic() - started,
                "control_steps": physical_steps, "direct_object_write": direct_write,
                "object_write_audit": {"checks": checks, "violations": violations, "qpos_addresses": addresses},
                "decision_count": len(decisions), "vla_decision_count": len(decisions), "decisions": decisions,
                "gate_rejection": rejected[0] if rejected else None, "action_sha256": action_digest.hexdigest(),
                "physics_qpos_sha256": state_digest.hexdigest(), "initial_qpos_sha256": initial_qpos_hash,
                "randomization": {"object_offsets_m": env.last_randomization.object_offsets_m, "mass_scale": env.last_randomization.mass_scale, "friction_scale": env.last_randomization.friction_scale},
                "evaluation": evaluator.snapshot.to_dict() if evaluator.snapshot else None,
                "controller_evidence": controller.evidence, "visualization_frames": visual,
                "isolation": {"controller_render_trace": audit.trace, "controller_render_summary": audit.snapshot(),
                              "all_gate_raw_inputs_unchanged": all(row["image_transform"]["raw_unchanged"] and row["raw_unchanged_after_inference"] for row in decisions),
                              "all_gate_inputs_disjoint": all(row["image_transform"]["disjoint_arrays"] for row in decisions)}}
    finally:
        audit.close()
        env.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--sanity", action="store_true")
    modes.add_argument("--study", action="store_true")
    modes.add_argument("--validate-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    protocol, original, sources = load_protocol()
    frozen = fingerprint(sources)
    if args.validate_only:
        print("Frozen Phase 5 inputs valid; no episode executed")
        return
    if os.environ.get("MUJOCO_GL") != "osmesa" or not args.device.startswith("cuda") or not torch.cuda.is_available():
        raise ValueError("frozen run requires MUJOCO_GL=osmesa and CUDA")
    output = ROOT / (protocol["sanity"]["artifact"] if args.sanity else protocol["outputs"]["results"])
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    freeze = require_pushed(protocol, frozen) if args.study else None
    directory = ROOT / protocol["outputs"]["episodes"]
    if args.study and directory.exists() and any(directory.iterdir()) and not args.resume:
        raise FileExistsError("saved episodes exist; --resume validates completed files")
    lock_path = ROOT / "artifacts/research/vla_closed_loop_execution.lock"
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        created = now()
        policy = TorchVLAPlanner(ROOT / protocol["model"]["checkpoint"], device=args.device)
        scene = run_path(str(ROOT / "scripts/build_full_scene.py"))["build_full_scene"]()
        runtime = provenance(args.device)
        runtime["inference_latency_scope"] = protocol["statistics"]["prediction_latency"]
        if args.sanity:
            rows = []
            for variant in VARIANTS:
                row = evaluate_episode(protocol["sanity"]["seed"], variant, protocol, original, scene, policy, args.device, sanity=True)
                rows.append(row)
                print(json.dumps({"sanity_seed": row["seed"], "variant": variant, "success": row["success"], "failure_category": row["failure_category"], "decisions": row["decision_count"]}), flush=True)
            pairs = {f"{first['variant']}_vs_{second['variant']}": isolation_pair(first, second) for first in rows[:2] for second in rows[1:] if first is not second}
            checks = {"clean_gate_calls_complete": rows[1]["controller_done"] and rows[1]["decision_count"] == 6,
                      "all_object_audits_clear": all(not row["direct_object_write"] for row in rows),
                      "no_runner_exceptions": all(row["runner_exception"] is None for row in rows),
                      "isolation_pairs_pass": all(pair["passed"] for pair in pairs.values()),
                      "source_RGB_unchanged_and_disjoint": all(row["isolation"]["all_gate_raw_inputs_unchanged"] and row["isolation"]["all_gate_inputs_disjoint"] for row in rows),
                      "contrast_reaches_gate": all(row["decisions"] and all(d["image_transform"]["raw_rgb_sha256"] != d["image_transform"]["gate_rgb_sha256"] for d in row["decisions"]) for row in rows[2:]),
                      "clean_RGB_pixel_identity": all(d["image_transform"]["raw_rgb_sha256"] == d["image_transform"]["gate_rgb_sha256"] for d in rows[1]["decisions"])}
            report = {"schema_version": "mise.research.vla-closed-loop-contrast-sanity.v1", "passed": all(checks.values()),
                      "checks": checks, "fingerprint": frozen, "created_at": created, "completed_at": now(),
                      "provenance": runtime, "scene_sha256": sha256(scene), "isolation_pairs": pairs, "results": rows}
            dump_new(output, report)
            if not report["passed"]:
                raise ValueError("sanity failed; study blocked")
            print(f"Sanity passed; saved {output}", flush=True)
            return
        report = {"schema_version": "mise.research.vla-closed-loop-contrast.v1", "status": "complete", **frozen,
                  "seeds": protocol["population"]["seeds"], "created_at": created, "provenance": runtime,
                  "protocol_freeze": freeze, "scene_sha256": sha256(scene), "episode_files": [], "variants": {}}
        for variant, settings in protocol["variants"].items():
            report["variants"][variant] = {**settings, "checkpoint_sha256": protocol["model"]["checkpoint_sha256"] if settings["model_seed"] is not None else None, "results": []}
        completed = 0
        for seed in protocol["population"]["seeds"]:
            for variant in VARIANTS:
                path = directory / f"seed_{seed}_{variant}.json"
                if path.exists():
                    payload = json.loads(path.read_text())
                    if payload["fingerprint"] != frozen or payload["seed"] != seed or payload["variant"] != variant:
                        raise ValueError("resume episode fingerprint/identity mismatch")
                    row = payload["result"]
                    from analyze_vla_closed_loop_50 import validate_episode
                    validate_episode(row, variant, seed, protocol)
                else:
                    row = evaluate_episode(seed, variant, protocol, original, scene, policy, args.device)
                    payload = {"schema_version": "mise.research.vla-closed-loop-contrast-episode.v1", "fingerprint": frozen,
                               "seed": seed, "variant": variant, "saved_at": now(), "result": row}
                    dump_new(path, payload)
                report["variants"][variant]["results"].append(row)
                report["episode_files"].append({"path": str(path.relative_to(ROOT)), "sha256": sha256(path)})
                completed += 1
                print(json.dumps({"completed": completed, "planned": 120, "seed": seed, "variant": variant,
                                  "success": row["success"], "failure_category": row["failure_category"], "decisions": row["decision_count"], "wall_seconds": round(row["wall_seconds"], 3)}), flush=True)
        load_protocol()
        report["completed_at"] = now()
        report["visualization_manifests"] = [{"path": str(Path(protocol["outputs"]["visualization"]) / variant / "manifest.json"),
                                              "sha256": sha256(ROOT / protocol["outputs"]["visualization"] / variant / "manifest.json")} for variant in VARIANTS[1:]]
        dump_new(output, report)
        print(f"Completed all 120 episodes: {output}", flush=True)


if __name__ == "__main__":
    main()
