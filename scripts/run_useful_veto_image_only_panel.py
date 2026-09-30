"""Guarded fixed five-fit launcher; never resumes an incomplete fit or reads test images."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import time

import useful_veto_image_only_panel_common as common


def run(args):
    gate = common.verify_gate(args, operation="training", acknowledged=args.acknowledge_authorized_training)
    # Inspect the ENTIRE existing panel before any import/fit; a late partial
    # seed is not permission to fit earlier missing seeds first.
    entries = [common.verify_fit(seed, gate) for seed in common.frozen.FIT_SEEDS]
    if args.panel.exists():
        common.verify_panel(common.read(args.panel), entries, gate)
        print("All five sealed complete fits verified; no fit repeated.", flush=True)
        return 0
    failure = common.ROOT / "artifacts/research/useful_veto_image_only_panel_failure.json"
    if failure.exists():
        raise RuntimeError("Prior launcher failure retained; STOP for explicit review, not silent retry")
    plan_path = common.ROOT / "artifacts/research/useful_veto_image_only_panel_plan.json"
    plan = {"schema_version": "mise.useful-veto.image-only-panel-plan.v1", "binding": gate["binding"],
            "output_root": common.relative(common.MODEL_ROOT), "seed_order": list(common.frozen.FIT_SEEDS),
            "held_out_images_permitted_in_launcher": False, "incomplete_fit_action": "STOP_preserve_no_resume"}
    if plan_path.exists():
        if common.read(plan_path) != plan:
            raise ValueError("Saved panel plan differs from the current committed configuration")
    else:
        common.write_new(plan_path, plan)
    began = time.monotonic()
    stage, current_seed = "live_environment_verification", None
    try:
        if any(entry is None for entry in entries):
            common.verify_live_environment(gate, args.device)
        for index, seed in enumerate(common.frozen.FIT_SEEDS):
            current_seed = seed
            if entries[index] is not None:
                print(f"Seed {seed}: complete frozen fit verified; skipped without retraining.", flush=True)
                continue
            stage = "verify_authorization_and_configuration_before_fit"
            current = common.verify_gate(args, operation="training", acknowledged=args.acknowledge_authorized_training)
            if current["binding"] != gate["binding"]:
                raise ValueError("Preflight/configuration binding changed between fits")
            common.verify_live_environment(current, args.device)
            stage = "frozen_trainer_subprocess"
            command = [sys.executable, str(common.ROOT / "scripts/train_useful_veto_image_only.py"),
                "--protocol", str(args.protocol.resolve()), "--pretrained-weights", str(args.pretrained_weights.resolve()),
                "--seed", str(seed), "--device", args.device, "--acknowledge-authorized-training"]
            print(f"Starting the unchanged 12-epoch image-only fit for seed {seed}.", flush=True)
            completed = subprocess.run(command, cwd=common.ROOT, check=False)
            if completed.returncode != 0:
                raise RuntimeError(f"Seed {seed} trainer exited {completed.returncode}; preserve partial outputs and STOP")
            stage = "complete_fit_and_checkpoint_verification"
            entries[index] = common.verify_fit(seed, gate)
            if entries[index] is None:
                raise RuntimeError("Successful process omitted its canonical checkpoint/provenance")
            # This records the trainer's real local execution HEAD and proves
            # its configuration/environment had been committed at that HEAD.
            common.committed_hashes([common.ROOT / path for path in gate["binding"]["source_sha256"]],
                                    entries[index]["training_local_HEAD"])
        stage = "fixed_panel_seal_before_any_held_out_predictions"
        entries = [common.verify_fit(seed, gate) for seed in common.frozen.FIT_SEEDS]
        panel = {"schema_version": common.PANEL_SCHEMA, "status": "complete", "binding": gate["binding"],
            "fit_seeds": list(common.frozen.FIT_SEEDS), "checkpoints": entries,
            "sealed_before_held_out_inference": True, "held_out_evaluation_performed_by_launcher": False,
            "launcher_HEAD": gate["verified_HEAD"], "launcher_wall_seconds_this_invocation": time.monotonic()-began,
            "all_five_retained_no_best_seed_selection": True,
            "training_timing_scope": "Per-fit frozen trainer loop/checkpoint timing excludes import, input hashing and model initialization."}
        common.verify_panel(panel, entries, gate)
        common.write_new(args.panel, panel)
        print(f"All five complete checkpoints sealed: {args.panel}", flush=True)
        return 0
    except Exception as exc:
        if not failure.exists():
            common.write_new(failure, {"status": "failed", "stage": stage, "seed": current_seed,
                "error": f"{type(exc).__name__}: {exc}", "binding": gate["binding"],
                "partial_outputs_preserved": True, "action": "STOP_no_silent_resume_or_recipe_change"})
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=common.ROOT / "eval/research/useful_veto_training_authorization_v2.yaml")
    parser.add_argument("--preflight", type=Path, default=common.ROOT / "artifacts/research/useful_veto_preflight_v2.json")
    parser.add_argument("--pretrained-weights", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--panel", type=Path, default=common.PANEL_PATH)
    parser.add_argument("--acknowledge-authorized-training", action="store_true")
    args = parser.parse_args(argv)
    if args.panel.resolve() != common.PANEL_PATH:
        parser.error("The panel seal must use its declared unique output namespace")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
