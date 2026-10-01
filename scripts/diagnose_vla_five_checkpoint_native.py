"""Non-study native lifecycle diagnosis, exclusively recorded and never resumed.

This does not collect Experiment-B observations or change scientific code.
Every diagnostic case owns a fresh subprocess with faulthandler/stderr capture.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import faulthandler
import gc
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

import run_vla_five_checkpoint_contrast as frozen_runner

ROOT = frozen_runner.ROOT
OUTPUT = ROOT / "artifacts/research/vla_five_checkpoint_contrast_native_diagnostics_v1"
SEED_AUDIT = ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_seed_audit.json"
CASES = {"A": 990101, "B": 990102, "C": 990103, "D": 990104, "E": 990105, "F": 990106}


def require_seed_audit():
    audit = json.loads(SEED_AUDIT.read_text())
    if (audit.get("approved_for_nonstudy_diagnostics") is not True
            or audit.get("reserved_diagnostic_seeds") != list(range(990101, 990121))
            or audit.get("confirmed_execution_collisions") != []):
        raise ValueError("diagnostic seed audit is not an explicit complete clearance")
    return audit


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def status_memory(pid="self"):
    try:
        values = {}
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith(("VmRSS:", "VmHWM:")):
                key, value, _unit = line.split()
                values[key.rstrip(":") + "_bytes"] = int(value) * 1024
        return values
    except (FileNotFoundError, ProcessLookupError):
        return {}


def event(handle, label, **details):
    record = {"at": timestamp(), "pid": os.getpid(), "event": label,
              "rss": status_memory(), **details}
    handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
    handle.flush()
    os.fsync(handle.fileno())
    print(json.dumps(record, sort_keys=True), flush=True)


def child(case):
    faulthandler.enable(all_threads=True)
    protocol = frozen_runner.read_protocol()
    seed = CASES[case]
    if 12001 <= seed <= 12030:
        raise ValueError("reserved diagnostic audit required; study seeds forbidden")
    require_seed_audit()
    directory = OUTPUT / case
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "events.jsonl").open("x", buffering=1) as log:
        event(log, "before_native_imports", classification="NON_STUDY_DIAGNOSTIC", seed=seed)
        import numpy as np
        import torch
        import run_vla_closed_loop_contrast as evaluation
        event(log, "native_imports_returned")
        if os.environ.get("MUJOCO_GL") != "osmesa" or not torch.cuda.is_available():
            raise ValueError("same frozen OSMesa/CUDA runtime required")
        scene = ROOT / protocol["scene"]["path"]
        # Match the interrupted worker's initial runtime query, before any model.
        runtime = evaluation.provenance("cuda")
        event(log, "runtime_query_returned", runtime=runtime)
        y, x = np.indices((256, 256), dtype=np.uint16)
        synthetic = np.stack((x, y, (3*x + 5*y) % 256), axis=-1).astype(np.uint8)

        def make_env(label):
            event(log, label + ":before_environment_create")
            env = evaluation.create_full_env(seed, scene_path=scene)
            event(log, label + ":environment_created", initial_qpos_sha256=hashlib.sha256(env.data.qpos.tobytes()).hexdigest())
            return env

        def run_env(env, label, render=False):
            action = env.joint_positions()
            for _ in range(3):
                env.step(action, observe=False)
            if render:
                event(log, label + ":before_render")
                rgb = env.render("top")
                event(log, label + ":render_returned", pixels=hashlib.sha256(rgb.tobytes()).hexdigest())
            return hashlib.sha256(env.data.qpos.tobytes()).hexdigest()

        def close_env(env, label):
            event(log, label + ":before_environment_close")
            env.close()
            event(log, label + ":environment_close_returned")

        def load_model(model, label):
            event(log, label + ":before_model_constructor", model_seed=model)
            policy = evaluation.TorchVLAPlanner(ROOT / protocol["models"]["checkpoints"][model]["path"], device="cuda")
            torch.cuda.synchronize()
            event(log, label + ":model_constructor_returned", cuda_allocated=torch.cuda.memory_allocated(), cuda_peak_allocated=torch.cuda.max_memory_allocated())
            return policy

        def predict(policy, label):
            event(log, label + ":before_synthetic_inference")
            first = policy.predict(synthetic.copy(), "Set the table.")
            torch.cuda.synchronize()
            second = policy.predict(synthetic.copy(), "Set the table.")
            torch.cuda.synchronize()
            if (first["phase"], first["confidence"]) != (second["phase"], second["confidence"]):
                raise ValueError("identical synthetic inputs produced nonidentical predictions")
            event(log, label + ":synthetic_inference_returned", predicted_phase=first["phase"], confidence=first["confidence"], diagnostic_only_no_accuracy_claim=True)

        if case == "A":
            states = []
            for index in range(2):
                env = make_env(f"environment_{index}")
                states.append(run_env(env, f"environment_{index}"))
                close_env(env, f"environment_{index}")
                del env
                gc.collect()
            if states[0] != states[1]:
                raise ValueError("same diagnostic seed/hold action not deterministic")
        elif case == "B":
            env = make_env("renderer_fixture")
            pixels = []
            for index in range(2):
                event(log, f"renderer_{index}:before_create")
                renderer = env._mj.Renderer(env.model, height=256, width=256)
                renderer.update_scene(env.data, camera="top", scene_option=env._render_options)
                rgb = renderer.render().copy()
                pixels.append(hashlib.sha256(rgb.tobytes()).hexdigest())
                event(log, f"renderer_{index}:before_close", pixel_sha256=pixels[-1])
                renderer.close()
                event(log, f"renderer_{index}:close_returned")
                del renderer
                gc.collect()
            close_env(env, "renderer_fixture")
            if pixels[0] != pixels[1]:
                raise ValueError("stationary renderer fixture changed pixels")
        elif case == "C":
            for model in (42, 123):
                policy = load_model(model, f"model_{model}")
                predict(policy, f"model_{model}")
                torch.cuda.synchronize()
                event(log, f"model_{model}:before_delete")
                del policy
                gc.collect()
                torch.cuda.synchronize()
                event(log, f"model_{model}:delete_returned")
        elif case == "D":
            env = make_env("close_then_model")
            run_env(env, "close_then_model", render=True)
            close_env(env, "close_then_model")
            del env
            gc.collect()
            policy = load_model(42, "after_environment_close")
            predict(policy, "after_environment_close")
        elif case == "E":
            policy = load_model(42, "before_environment")
            predict(policy, "before_environment")
            torch.cuda.synchronize()
            event(log, "before_model_delete")
            del policy
            gc.collect()
            torch.cuda.synchronize()
            event(log, "model_delete_returned")
            env = make_env("after_model_delete")
            run_env(env, "after_model_delete", render=True)
            close_env(env, "after_model_delete")
        elif case == "F":
            import yaml
            original = yaml.safe_load((ROOT / protocol["contrast_implementation"]["source_protocol"]).read_text())
            event(log, "before_exact_ungated_evaluation")
            with frozen_runner.passive_adapters(evaluation, None):
                control = evaluation.evaluate_episode(seed, "ungated", protocol, original, scene, None, "cuda")
            frozen_runner.dump_new(directory / "diagnostic_ungated_result.json", {"classification": "NON_STUDY_DIAGNOSTIC", "result": control})
            frozen_runner.dump_new(directory / "diagnostic_ungated_completion.json", {"result_sha256": frozen_runner.sha(directory / "diagnostic_ungated_result.json")})
            event(log, "exact_ungated_completion_published", physical_outcome_diagnostic_only=control["success"])
            policy = load_model(42, "intended_second_cell")
            event(log, "before_exact_second_diagnostic_evaluation")
            with frozen_runner.passive_adapters(evaluation, None):
                second = evaluation.evaluate_episode(seed, "model_42_clean", protocol, original, scene, policy, "cuda")
            frozen_runner.dump_new(directory / "diagnostic_clean_result.json", {"classification": "NON_STUDY_DIAGNOSTIC", "result": second})
            event(log, "exact_second_diagnostic_evaluation_returned", physical_outcome_diagnostic_only=second["success"])
        event(log, "diagnostic_case_returned", case=case, maximum_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        frozen_runner.dump_new(directory / "returned.json", {"case": case, "classification": "NON_STUDY_DIAGNOSTIC", "completed_at": timestamp(), "no_study_observation": True})


def parent():
    protocol = frozen_runner.read_protocol()
    require_seed_audit()
    # Root inspects the typed audit before this parent is invoked; bind its exact bytes.
    OUTPUT.mkdir(parents=True, exist_ok=False)
    frozen_runner.dump_new(OUTPUT / "diagnostic_plan.json", {"classification": "NON_STUDY_DIAGNOSTIC", "cases": CASES,
        "created_at": timestamp(), "original_protocol_sha256": frozen_runner.sha(frozen_runner.PROTOCOL),
        "diagnostic_script_sha256": frozen_runner.sha(Path(__file__)), "seed_audit_sha256": frozen_runner.sha(SEED_AUDIT),
        "approval": "docs/research/experiment-b-recovery-author-approval.txt",
        "approval_sha256": frozen_runner.sha(ROOT / "docs/research/experiment-b-recovery-author-approval.txt"),
        "core_dump_limit": list(resource.getrlimit(resource.RLIMIT_CORE)),
        "core_pattern": Path('/proc/sys/kernel/core_pattern').read_text().strip(),
        "no_limits_changed": True, "execution_commit": subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()})
    records = []
    for case, seed in CASES.items():
        log_path = OUTPUT / f"{case}_stderr_stdout.log"
        began, started = time.monotonic(), timestamp()
        with log_path.open("x") as log:
            worker = subprocess.Popen([sys.executable, "-u", "-X", "faulthandler", str(Path(__file__).resolve()), "--case", case],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "MUJOCO_GL": "osmesa", "PYTHONFAULTHANDLER": "1"})
            peak = 0
            while worker.poll() is None:
                peak = max(peak, status_memory(worker.pid).get("VmHWM_bytes", 0))
                time.sleep(.05)
        record = {"case": case, "seed": seed, "pid": worker.pid, "started_at": started, "ended_at": timestamp(),
                  "wall_seconds": time.monotonic()-began, "exit_code": worker.returncode,
                  "returned_marker_exists": (OUTPUT/case/'returned.json').exists(), "sampled_peak_rss_bytes": peak,
                  "log": str(log_path.relative_to(ROOT)), "log_sha256": frozen_runner.sha(log_path),
                  "classification": "NON_STUDY_DIAGNOSTIC"}
        records.append(record)
        frozen_runner.dump_new(OUTPUT / f"{case}_exit.json", record)
        print(json.dumps(record), flush=True)
    frozen_runner.dump_new(OUTPUT / "summary.json", {"classification": "NON_STUDY_DIAGNOSTIC", "cases": records,
        "all_returned_cleanly": all(row['exit_code']==0 and row['returned_marker_exists'] for row in records),
        "cause_of_original_crash": "NOT_AUTOMATICALLY_ESTABLISHED_BY_DIAGNOSTIC_OUTCOME",
        "scientific_study_cells_executed": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--run-diagnostics", action="store_true")
    modes.add_argument("--case", choices=CASES)
    args = parser.parse_args()
    child(args.case) if args.case else parent()
