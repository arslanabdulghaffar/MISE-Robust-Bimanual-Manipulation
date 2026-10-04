"""Isolated D2 workers reusing the immutable deployed contrast executor.

Planning is pure. Scientific execution requires a later committed/pushed
authority. The current commissioning registry cannot address scientific seeds.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from mise.reviewer_round2_d_authority import (ROOT, authorize, repo_path, sha256, write_new,
    canonical_worker_output, verify_claim, verify_completion)

FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CONTRAST = (1.0, .5, .25)


def scientific_queue():
    return [{"environment_seed": s, "fit_seed": f, "panel": panel, "contrast": contrast}
            for s in range(15001, 15031) for f in FIT_SEEDS
            for panel in ("original", "augmented") for contrast in CONTRAST]


def selected_scientific_model(document, panel, fit_seed):
    """Resolve one fixed panel member, not an alternative selection registry.

    The common authority has already validated the committed complete 25-fit
    model-selection seal before this metadata-only function is reached.
    """
    from mise.learning.reviewer_round2_d_models import ORIGINAL_CHECKPOINTS, validate_model_registry
    if fit_seed not in FIT_SEEDS or panel not in ("original", "augmented"):
        raise PermissionError("Unknown scientific model identity")
    if panel == "original":
        model = document["original_model_registry"][str(fit_seed)]
        if model.get("sha256") != ORIGINAL_CHECKPOINTS[fit_seed]:
            raise PermissionError("Historical nonaugmented comparator changed")
        return model
    descriptor = document["model_selection_registry"]
    path = repo_path(descriptor["path"])
    registry = json.loads(path.read_text())
    validate_model_registry(registry)
    matches = [row for row in registry["models"]
               if row["cell"] == "D2_augmented" and row["fit_seed"] == fit_seed]
    if len(matches) != 1 or matches[0].get("purpose") != "SCIENTIFIC":
        raise PermissionError("One sealed scientific augmented fit is required")
    return {"path": matches[0]["checkpoint_path"], "sha256": matches[0]["checkpoint_sha256"],
            "purpose": "SCIENTIFIC"}


def run(args):
    directory = repo_path(args.output)
    guard = authorize("closed_loop", mode=args.mode, protocol=args.protocol, output=directory,
                      seed=args.seed, population="d2")
    doc = guard["document"]
    if args.mode == "commissioning":
        case = doc["d2_cases"][str(args.seed)]
        panel, fit_seed, factor = case["panel"], case["fit_seed"], case["contrast"]
        model = doc["commissioning_models"][panel]
    else:
        panel, fit_seed, factor = args.panel, args.fit_seed, args.contrast
        cell = {"environment_seed": args.seed, "fit_seed": fit_seed, "panel": panel, "contrast": factor}
        if cell not in scientific_queue():
            raise PermissionError("Unknown D2 scientific cell")
        model = selected_scientific_model(doc, panel, fit_seed)
    checkpoint = repo_path(model["path"])
    if sha256(checkpoint) != model["sha256"]:
        raise PermissionError("D2 checkpoint bytes mismatch")
    if directory != canonical_worker_output(args.mode, "d2", args.seed, panel=panel, fit_seed=fit_seed, contrast=factor):
        raise PermissionError("D2 cell requires its unique canonical output; no alternate-path replay")
    identity = {"seed": args.seed, "mode": args.mode, "purpose": guard["purpose"],
                "protocol_sha256": guard["protocol_sha256"], "panel": panel, "fit_seed": fit_seed, "contrast": factor}
    if not args.worker:
        directory.mkdir(parents=True, exist_ok=False)
        write_new(directory / "claim.json", {**identity, "status": "ASSIGNED", "no_retry": True})
        command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--mode", args.mode,
            "--protocol", args.protocol, "--output", str(directory), "--seed", str(args.seed),
            "--device", args.device, "--panel", panel, "--fit-seed", str(fit_seed), "--contrast", str(factor)]
        began = time.monotonic()
        with (directory / "stdout.log").open("xb") as out, (directory / "stderr.log").open("xb") as err:
            process = subprocess.Popen(command, cwd=ROOT, stdout=out, stderr=err,
                env={**os.environ, "MUJOCO_GL": "osmesa", "PYTHONHASHSEED": "0"})
            try:
                code = process.wait(timeout=doc["worker_wall_deadline_seconds"])
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
                code = process.returncode
                write_new(directory / "technical_timeout.json", {"status": "TECHNICAL_MISSING", "no_retry": True})
        completed, failure, verified = False, None, None
        if code == 0:
            try:
                verified = verify_completion(directory, identity, "d2")
                completed = True
            except Exception as exc:
                failure = {"status": "INTEGRITY_FAILURE", "error": str(exc)}
        elif (directory / "failure.json").is_file():
            failure = json.loads((directory / "failure.json").read_text())
        write_new(directory / "parent_exit.json", {"seed": args.seed, "exit_code": code,
            "worker_reaped": True, "completion_verified": completed, "wall_seconds": time.monotonic()-began,
            "status": "GENERATED" if completed else (failure or {}).get("status", "TECHNICAL_MISSING"),
            "failure": failure, "verified": verified, "no_retry": True})
        if not completed:
            raise RuntimeError("D2 worker failed: retain evidence, no retry, STOP")
        return
    if not (directory / "claim.json").is_file():
        raise PermissionError("Worker requires parent claim")
    verify_claim(directory, identity)
    write_new(directory / "started.json", {"pid": os.getpid(), "purpose": guard["purpose"]})
    try:
        import torch
        import yaml
        from run_vla_closed_loop_contrast import evaluate_episode
        from mise.learning.vla_runtime import TorchVLAPlanner
        if not args.device.startswith("cuda") or not torch.cuda.is_available():
            raise RuntimeError("Frozen deployed runtime requires CUDA BF16")
        torch.set_num_threads(1)
        policy = TorchVLAPlanner(checkpoint, device=args.device)
        severity = {1.: "clean", .5: "moderate", .25: "strong"}[factor]
        variant = f"D_{panel}_{fit_seed}_{severity}"
        adapter_protocol = {"variants": {variant: {"model_seed": fit_seed, "severity": severity}},
            "population": {"control_step_budget": 7500}, "outputs": {"visualization": str(directory.relative_to(ROOT))}}
        original = yaml.safe_load((ROOT / "eval/research/vla_ood_protocol.yaml").read_text())
        result = evaluate_episode(args.seed, variant, adapter_protocol, original,
            ROOT / "assets/generated/mise_full_task.xml", policy, args.device)
        # evaluate_episode closes audit and environment in finally before return.
        if result["runner_exception"] or result["direct_object_write"]:
            raise RuntimeError("Frozen D2 executor reported integrity/runtime failure")
        if not all(result["isolation"][k] for k in ("all_gate_raw_inputs_unchanged", "all_gate_inputs_disjoint")):
            raise RuntimeError("D2 gate/controller RGB isolation failed")
        result.update(purpose=guard["purpose"], environment_seed=args.seed, panel=panel,
            fit_seed=fit_seed, contrast=factor, generation_status="GENERATED", protocol_sha256=guard["protocol_sha256"],
            checkpoint_sha256=model["sha256"], environment_closed_before_publication=True)
        saved = write_new(directory / "episode.json", result)
        write_new(directory / "completion.json", {**identity, "status": "COMPLETE", "episode": saved,
            "environment_closed": True, "controller_RGB_unchanged": True, "purpose": guard["purpose"]})
    except BaseException as exc:
        write_new(directory / "failure.json", {"status": "INTEGRITY_FAILURE", "error": f"{type(exc).__name__}: {exc}", "no_retry": True})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--mode", choices=("commissioning", "scientific"))
    parser.add_argument("--protocol")
    parser.add_argument("--output")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--fit-seed", type=int, choices=FIT_SEEDS, default=2026)
    parser.add_argument("--panel", choices=("original", "augmented"), default="original")
    parser.add_argument("--contrast", type=float, choices=CONTRAST, default=1.)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps({"purpose": "ASSIGNMENT_METADATA_ONLY", "execution_authorized": False, "cells": scientific_queue()}))
        return
    if any(getattr(args, key) is None for key in ("mode", "protocol", "output", "seed")):
        parser.error("mode, protocol, output and seed are required")
    run(args)


if __name__ == "__main__":
    main()
