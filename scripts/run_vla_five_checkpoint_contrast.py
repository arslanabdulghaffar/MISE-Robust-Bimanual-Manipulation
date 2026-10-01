"""Experiment B: frozen Phase-5 evaluation in fresh, isolated environment blocks.

No old CLI is invoked. The physical evaluator is imported unchanged. The only
scoped adapters add passive decision metadata and redirect selected PNG files.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_five_checkpoint_contrast_protocol_final.yaml"
MODELS = (42, 123, 2026, 3407, 7777)
CONDITIONS = ("clean", "moderate", "strong")
BASE = "f5f244702b76d17f03cc5ec73e8b7bd7543b8942"


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def variants():
    return {"ungated": {"model_seed": None, "severity": "clean"}, **{
        f"model_{model}_{condition}": {"model_seed": model, "severity": condition}
        for model in MODELS for condition in CONDITIONS}}


def schedule():
    return [(seed, variant) for seed in range(12001, 12031) for variant in variants()]


def read_protocol(*, check_files=True):
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if (protocol["status"] != "FROZEN_READY_FOR_EXECUTION" or protocol["execution_authorized"] is not True
            or protocol["population"]["seeds"] != list(range(12001, 12031))
            or protocol["variants"] != variants()
            or protocol["population"]["control_step_budget"] != 7500
            or protocol["models"]["training_seeds"] != list(MODELS)):
        raise ValueError("frozen experiment identity changed")
    if check_files:
        for path, digest in protocol["source_sha256"].items():
            if sha(ROOT / path) != digest:
                raise ValueError(f"frozen source changed: {path}")
        for settings in protocol["models"]["checkpoints"].values():
            if sha(ROOT / settings["path"]) != settings["sha256"]:
                raise ValueError(f"frozen checkpoint changed: {settings['path']}")
        if sha(ROOT / protocol["scene"]["path"]) != protocol["scene"]["sha256"]:
            raise ValueError("existing scene changed; regeneration is forbidden")
        for path, digest in protocol["scene"]["assets_sha256"].items():
            if sha(ROOT / path) != digest:
                raise ValueError(f"frozen scene asset changed: {path}")
        submodule = protocol["scene"]["submodule"]
        revision = subprocess.check_output(["git", "-C", str(ROOT / submodule["path"]), "rev-parse", "HEAD"], text=True).strip()
        if revision != submodule["commit"]:
            raise ValueError("scene vendor submodule revision changed")
    return protocol


def fingerprint(protocol):
    return {"protocol_sha256": sha(PROTOCOL), "source_sha256": protocol["source_sha256"],
            "scene_sha256": protocol["scene"]["sha256"]}


def require_pushed(protocol):
    local = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()[0]
    if local != remote:
        raise ValueError("current research HEAD must equal private research/main")
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, local], cwd=ROOT, check=True)
    paths = [str(PROTOCOL.relative_to(ROOT)), *protocol["source_sha256"]]
    for path in paths:
        blob = subprocess.check_output(["git", "show", f"{remote}:{path}"], cwd=ROOT)
        if hashlib.sha256(blob).hexdigest() != sha(ROOT / path):
            raise ValueError(f"freeze not pushed unchanged: {path}")
    changed = subprocess.check_output(["git", "diff", "--name-only", BASE], cwd=ROOT, text=True).splitlines()
    old = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT, text=True).splitlines())
    if set(changed) & old:
        raise ValueError(f"preexisting tracked files changed: {sorted(set(changed) & old)}")
    return {"execution_commit": local, "research_main_before_execution": remote,
            "verified_at": now(), "base_preserved": BASE}


@contextmanager
def passive_adapters(module, directory, *, call_offset=0):
    """Do not alter physical evaluation, pixels, predictions, or gate semantics."""
    original_frames, original_semantics = module.GateFrames, module.gate_semantics
    call_index = call_offset

    def frames(_legacy_directory):
        if _legacy_directory is not None:
            raise ValueError("old visualization seed unexpectedly selected")
        return original_frames(directory)

    def metadata(predicted, expected, completed):
        nonlocal call_index
        result = original_semantics(predicted, expected, completed)
        legal = sorted({expected} | ({result["latest_completed_phase"]}
                                   if result["latest_completed_phase"] is not None else set()))
        annotation = {**result, "completed_IDs_before_decision": list(completed),
                "legal_set": legal, "camera": "top", "image_shape": [256, 256, 3],
                "image_dtype": "uint8", "next_registered_execution_phase": expected,
                "model_call_index_in_worker": call_index, "first_call_in_worker_for_model": call_index == 0}
        call_index += 1
        return annotation

    module.GateFrames, module.gate_semantics = frames, metadata
    try:
        yield
    finally:
        module.GateFrames, module.gate_semantics = original_frames, original_semantics


def paths_for(protocol, seed, variant):
    stem = f"seed_{seed}_{variant}"
    directory = ROOT / protocol["outputs"]["episodes"]
    operations = ROOT / protocol["outputs"]["operations"]
    return directory / f"{stem}.json", operations / "claims" / f"{stem}.json", operations / "completed" / f"{stem}.json"


def validate_row(row, seed, variant, protocol):
    setting = variants()[variant]
    if any(row[key] != value for key, value in {"seed": seed, "variant": variant,
                                               "model_seed": setting["model_seed"],
                                               "severity": setting["severity"]}.items()):
        raise ValueError("episode identity mismatch")
    if type(row["success"]) is not bool or row["command"] != "Set the table.":
        raise ValueError("invalid endpoint/command")
    if row["decision_count"] != len(row["decisions"]) or len(row["decisions"]) > 6:
        raise ValueError("invalid decision count")
    if setting["model_seed"] is None and row["decisions"]:
        raise ValueError("ungated control made a prediction")
    rejected = []
    if [decision["expected_phase"] for decision in row["decisions"]] != list(range(1, len(row["decisions"]) + 1)):
        raise ValueError("authorization boundary sequence changed")
    for index, decision in enumerate(row["decisions"]):
        latest = max([value for value in decision["completed_IDs_before_decision"] if 1 <= value <= 6], default=None)
        legal = sorted({decision["expected_phase"]} | ({latest} if latest is not None else set()))
        accepted = decision["predicted_phase"] in legal and decision["predicted_phase"] != 0
        route = ("eligible_phase" if decision["predicted_phase"] == decision["expected_phase"]
                 else "completed_phase_progress") if accepted else None
        if (decision["decision_index"] != index or decision["legal_set"] != legal
                or decision["latest_completed_phase"] != latest or decision["accepted"] != accepted
                or decision["acceptance_reason"] != route or decision["command"] != "Set the table."):
            raise ValueError("decision semantics changed")
        transform = decision["image_transform"]
        factor = {"clean": None, "moderate": .5, "strong": .25}[setting["severity"]]
        if transform["factor"] != factor or not all((transform["disjoint_arrays"], transform["raw_unchanged"], decision["raw_unchanged_after_inference"])):
            raise ValueError("gate-only image isolation failed")
        if factor is None and transform["raw_rgb_sha256"] != transform["gate_rgb_sha256"]:
            raise ValueError("clean pixels changed")
        if not accepted:
            rejected.append(decision)
    if len(rejected) > 1 or (rejected and rejected[0] != row["decisions"][-1]):
        raise ValueError("gate rejection retried")
    if row["gate_rejection"] != (rejected[0] if rejected else None):
        raise ValueError("rejection record mismatch")
    expected_success = bool(row["controller_done"] and row["independent_full_task_success"]
                            and not row["controller_failure"] and not row["direct_object_write"]
                            and row["runner_exception"] is None)
    if row["success"] != expected_success:
        raise ValueError("physical endpoint changed")
    return row


def read_complete(protocol, seed, variant):
    result, claim, completion = paths_for(protocol, seed, variant)
    if not any(path.exists() for path in (result, claim, completion)):
        return None
    if not all(path.exists() for path in (result, claim, completion)):
        raise RuntimeError(f"Incomplete claimed cell {seed}/{variant}; preserve and STOP, no retry")
    payload = json.loads(result.read_text())
    marker = json.loads(completion.read_text())
    claimed = json.loads(claim.read_text())
    if (marker["result_sha256"] != sha(result) or marker["claim_sha256"] != sha(claim)
            or payload["fingerprint"] != fingerprint(protocol)
            or claimed["fingerprint"] != fingerprint(protocol)
            or (claimed["seed"], claimed["variant"]) != (seed, variant)
            or (marker["seed"], marker["variant"]) != (seed, variant)):
        raise ValueError("saved completion/claim hash mismatch")
    return validate_row(payload["result"], seed, variant, protocol)


def execution_mask(row):
    reached = {decision["expected_phase"]: decision for decision in row["decisions"]}
    active = (row.get("failure_step") or {}).get("id")
    return {str(phase): ("COMPLETED" if phase in row["completed_steps"] else
                        "REJECTED_BEFORE_EXECUTION" if phase in reached and not reached[phase]["accepted"] else
                        "AUTHORIZED_NOT_COMPLETED" if phase in reached else
                        "EXECUTION_STARTED_NOT_COMPLETED" if phase == active else "UNOBSERVED")
            for phase in range(1, 7)}


def run_block(protocol, seed, launch):
    # A direct/stale internal-worker CLI cannot bypass the pushed-freeze gate.
    authority = require_pushed(protocol)
    if authority["execution_commit"] != launch["authority"]["execution_commit"]:
        raise ValueError("worker execution authority changed")
    # Native libraries are loaded only inside this short-lived worker process.
    import torch
    import run_vla_closed_loop_contrast as frozen
    if os.environ.get("MUJOCO_GL") != "osmesa" or not torch.cuda.is_available():
        raise ValueError("OSMesa and CUDA are required")
    if launch["fingerprint"] != fingerprint(protocol):
        raise ValueError("launch/freeze mismatch")
    original = yaml.safe_load((ROOT / protocol["contrast_implementation"]["source_protocol"]).read_text())
    runtime = frozen.provenance("cuda")
    policies, policy_calls, rows = {}, {}, {}
    for variant, setting in variants().items():
        existing = read_complete(protocol, seed, variant)
        if existing is not None:
            rows[variant] = existing
            continue
        model = setting["model_seed"]
        if model is not None and model not in policies:
            policies[model] = frozen.TorchVLAPlanner(ROOT / protocol["models"]["checkpoints"][model]["path"], device="cuda")
            policy_calls[model] = 0
        output, claim, completion = paths_for(protocol, seed, variant)
        dump_new(claim, {"seed": seed, "variant": variant, "created_at": now(),
                         "fingerprint": fingerprint(protocol), "launch": launch["authority"]})
        directory = ROOT / protocol["outputs"]["visualization"] / variant if seed == 12001 and model is not None else None
        started = now()
        call_offset = policy_calls.get(model, 0)
        with passive_adapters(frozen, directory, call_offset=call_offset):
            row = frozen.evaluate_episode(seed, variant, protocol, original, ROOT / protocol["scene"]["path"], policies.get(model), "cuda")
        row["worker_process_id"] = os.getpid()
        row["model_call_start_index_in_worker"] = call_offset if model is not None else None
        if model is not None:
            policy_calls[model] += row["decision_count"]
        row["execution_reached_mask"] = execution_mask(row)
        references = {"shared_ungated": rows["ungated"]} if model is not None else {}
        if model is not None and setting["severity"] != "clean":
            references["same_model_clean"] = rows[f"model_{model}_clean"]
        row["matched_isolation"] = {key: frozen.isolation_pair(reference, row) for key, reference in references.items()}
        # Ungated execution has no authorization callback/boundary records. For
        # non-rejected runs, compare complete action/physics trajectories too.
        # Corrupt prefixes are compared directly with same-model clean above.
        if model is not None and row["gate_rejection"] is None:
            keys = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps",
                    "recovery_attempts", "simulation_seconds", "success", "independent_full_task_success")
            mismatch = [key for key in keys if row[key] != rows["ungated"][key]]
            row["matched_isolation"]["shared_ungated_complete_execution"] = {"passed": not mismatch, "mismatched_fields": mismatch}
        row["study_id"] = protocol["study_id"]
        row["checkpoint_sha256"] = protocol["models"]["checkpoints"][model]["sha256"] if model is not None else None
        row["legacy_diagnostic_episode_id"] = f"phase5-{variant}-{seed}"
        payload = {"schema_version": "mise.research.five-checkpoint-contrast-episode.v1", "fingerprint": fingerprint(protocol),
                   "created_at": started, "completed_at": now(), "authority": launch["authority"], "runtime": runtime, "result": row}
        # Persist even scientifically adverse/integrity outcomes, before validation.
        dump_new(output, payload)
        validate_row(row, seed, variant, protocol)
        dump_new(completion, {"seed": seed, "variant": variant, "completed_at": now(),
                              "result_sha256": sha(output), "claim_sha256": sha(claim),
                              "environment_closed_before_result_publication": True})
        rows[variant] = row
        print(json.dumps({"seed": seed, "variant": variant, "success": row["success"],
                          "failure_category": row["failure_category"], "rejected_phase": row["gate_rejection"]["expected_phase"] if row["gate_rejection"] else None,
                          "wall_seconds": row["wall_seconds"]}), flush=True)
        if row["runner_exception"] or row["direct_object_write"] or any(not check["passed"] for check in row["matched_isolation"].values()):
            raise RuntimeError("retained infrastructure/integrity finding; STOP without repair/replacement")


def collect(protocol, *, resume=False):
    authority = require_pushed(protocol)
    operations = ROOT / protocol["outputs"]["operations"]
    operations.mkdir(parents=True, exist_ok=True)
    launch_path = operations / "launch.json"
    if launch_path.exists():
        if not resume:
            raise FileExistsError("use --resume only to validate/skip complete immutable cells")
        launch = json.loads(launch_path.read_text())
        if launch["fingerprint"] != fingerprint(protocol) or launch["authority"]["execution_commit"] != authority["execution_commit"]:
            raise ValueError("resume authority changed")
    else:
        launch = {"created_at": now(), "fingerprint": fingerprint(protocol), "authority": authority,
                  "process_plan": "one_fresh_worker_per_environment_up_to16sequential_episodes"}
        dump_new(launch_path, launch)
    with (operations / "execution.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for seed in protocol["population"]["seeds"]:
            rows = [read_complete(protocol, seed, variant) for variant in variants()]
            if any(row is not None and (row["runner_exception"] or row["direct_object_write"]
                   or any(not check["passed"] for check in row["matched_isolation"].values())) for row in rows):
                raise RuntimeError("saved integrity/infrastructure finding blocks automatic continuation")
            if all(row is not None for row in rows):
                continue
            logpath = operations / f"worker_{seed}_{time.time_ns()}.log"
            began = time.monotonic()
            with logpath.open("x") as log:
                child = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()), "--worker-seed", str(seed)],
                                         cwd=ROOT, env={**os.environ, "MUJOCO_GL": "osmesa"}, stdout=log, stderr=subprocess.STDOUT)
                returncode = child.wait()
            dump_new(operations / f"worker_exit_{seed}_{time.time_ns()}.json", {
                "seed": seed, "returncode": returncode, "elapsed_seconds": time.monotonic() - began,
                "log": str(logpath.relative_to(ROOT)), "log_sha256": sha(logpath), "finished_at": now()})
            if returncode:
                raise RuntimeError(f"worker {seed} exited {returncode}; preserved {logpath}; no retry")
            complete = [read_complete(protocol, seed, variant) for variant in variants()]
            if any(row is None for row in complete):
                raise RuntimeError("worker exited without all16 complete cells")
            print(json.dumps({"environment_seed": seed, "completed_episodes": (seed - 12000) * 16,
                              "successes_in_block": sum(row["success"] for row in complete),
                              "elapsed_block_seconds": time.monotonic() - began}), flush=True)
        result = {"schema_version": "mise.research.five-checkpoint-contrast-study.v1", "status": "COMPLETE",
                  "study_id": protocol["study_id"], "fingerprint": fingerprint(protocol), "launch": launch,
                  "completed_at": now(), "population": protocol["population"], "variants": variants(),
                  "episodes": []}
        for seed, variant in schedule():
            row = read_complete(protocol, seed, variant)
            path = paths_for(protocol, seed, variant)[0]
            result["episodes"].append({"seed": seed, "variant": variant, "path": str(path.relative_to(ROOT)), "sha256": sha(path)})
        dump_new(ROOT / protocol["outputs"]["study"], result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--validate-only", action="store_true")
    group.add_argument("--study", action="store_true")
    group.add_argument("--worker-seed", type=int, choices=range(12001, 12031), help=argparse.SUPPRESS)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    protocol = read_protocol()
    if args.validate_only:
        print("Frozen hashes valid; no environment or inference created.")
    elif args.worker_seed is not None:
        launch = json.loads((ROOT / protocol["outputs"]["operations"] / "launch.json").read_text())
        try:
            with (ROOT / protocol["outputs"]["operations"] / "native_worker.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                run_block(protocol, args.worker_seed, launch)
        except BaseException:
            error = ROOT / protocol["outputs"]["operations"] / f"worker_error_{args.worker_seed}_{time.time_ns()}.json"
            dump_new(error, {"seed": args.worker_seed, "at": now(), "traceback": traceback.format_exc()})
            raise
    else:
        collect(protocol, resume=args.resume)


if __name__ == "__main__":
    main()
