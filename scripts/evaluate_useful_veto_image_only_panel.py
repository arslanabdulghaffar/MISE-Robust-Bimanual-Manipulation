"""Evaluate all five sealed image-only fits on original validation/test splits.

This is six-class active-phase evaluation, not Experiment A monitoring efficacy.
No test image is accessed before all five fits and their immutable seal verify.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import time

import useful_veto_image_only_panel_common as common
from train_useful_veto_image_only import seed_worker

OUTPUT = common.ROOT / "artifacts/research/useful_veto_image_only_heldout.json"


def summarize_predictions(rows, predictions):
    if len(rows) != len(predictions):
        raise ValueError("Missing or extra held-out predictions")
    confusion = [[0]*6 for _ in range(6)]
    groups = {}
    for row, prediction in zip(rows, predictions):
        label = common.frozen.phase_to_index(row["chosen_image_only_target"])
        predicted = common.frozen.phase_to_index(prediction)
        confusion[label][predicted] += 1
        group = groups.setdefault(row["source_trajectory"], {"source_seed": row["source_seed"], "confusion": [[0]*6 for _ in range(6)]})
        if group["source_seed"] != row["source_seed"]:
            raise ValueError("Trajectory source seed changed")
        group["confusion"][label][predicted] += 1
    return {"unique_image_metrics": common.confusion_metrics(confusion),
        "per_trajectory": {key: {"source_seed": value["source_seed"], **common.confusion_metrics(value["confusion"])} for key, value in groups.items()},
        "predicted_phases_ordered_like_split_manifest": predictions,
        "unit": "one unique image, dependent within original source trajectory"}


def load_model(entry, gate, torch, device):
    common.frozen.verify_hash(common.ROOT / entry["path"], entry["sha256"])
    payload = torch.load(common.ROOT / entry["path"], map_location="cpu", weights_only=True)
    common.frozen.validate_checkpoint_metadata(payload)
    provenance = common.read(common.ROOT / entry["training_provenance_path"])["provenance"]
    if (payload["fit_seed"] != entry["seed"] or payload["epoch"] != entry["best_epoch"]
            or payload["validation"] != entry["validation"] or payload["training_provenance"] != provenance):
        raise ValueError("Checkpoint metadata differs from sealed training provenance")
    model = common.frozen.build_network(gate["authorization"], pretrained_path=None)
    model.load_state_dict(payload["model"], strict=True)
    if sum(parameter.numel() for parameter in model.parameters()) != common.frozen.EXPECTED_PARAMETERS:
        raise ValueError("Unexpected image-only parameter count")
    return model.to(device).eval()


def predict_split(model, rows, seed, device, torch, *, split):
    from torch.utils.data import DataLoader
    loader = DataLoader(common.frozen.ImageOnlyDataset(rows, common.ROOT / "data/vla_planner_v1"),
        batch_size=128, shuffle=False, num_workers=2, pin_memory=True, drop_last=False,
        generator=torch.Generator().manual_seed(seed+(1 if split == "validation" else 2)), worker_init_fn=seed_worker)
    predictions = []
    began = time.monotonic()
    with torch.inference_mode():
        for batch in loader:
            logits = model(batch["image"].to(device, non_blocking=True))  # Deliberately no autocast.
            if logits.dtype != torch.float32 or not bool(torch.isfinite(logits).all().item()):
                raise RuntimeError("Held-out FP32 forward produced wrong precision/non-finite logits")
            predictions.extend(int(index)+1 for index in logits.argmax(dim=-1).cpu().tolist())
    torch.cuda.synchronize(device)
    return {**summarize_predictions(rows, predictions), "evaluation_wall_seconds": time.monotonic()-began}


def evaluate(args):
    if args.output.exists():
        raise FileExistsError("Held-out output exists; preserve it, never overwrite or silently re-evaluate")
    gate = common.verify_gate(args, operation="model_inference", acknowledged=args.acknowledge_held_out_evaluation)
    entries = [common.verify_fit(seed, gate) for seed in common.frozen.FIT_SEEDS]
    panel = common.read(args.panel)
    common.verify_panel(panel, entries, gate)
    failure = OUTPUT.with_name(OUTPUT.stem+"_failure.json")
    if failure.exists():
        raise RuntimeError("Prior held-out failure preserved; STOP for explicit review")
    # Hash-only/read-only accounting above must complete before Torch or images.
    began, stage = time.monotonic(), "live_environment_verification"
    results = {str(entry["seed"]): {"checkpoint": entry} for entry in entries}
    try:
        torch = common.verify_live_environment(gate, args.device)
        splits = common.frozen.load_frozen_mapping(common.ROOT / "artifacts/research/useful_veto_unique_image_targets.csv",
                                                  common.ROOT / "data/full_task_v1/manifest.json")
        # Validate all five chosen checkpoints before the FIRST test image.
        for split in ("validation", "test"):
            stage = f"all_five_{split}_FP32_evaluation"
            for entry in entries:
                common.frozen.revalidate(gate["authorization"], operation="model_inference")
                model = load_model(entry, gate, torch, args.device)
                result = predict_split(model, splits[split], entry["seed"], args.device, torch, split=split)
                if split == "validation":
                    metrics = result["unique_image_metrics"]
                    if metrics["confusion_rows_true_columns_predicted_phases_1to6"] != entry["validation"]["confusion_rows_true_columns_predicted_phases_1to6"]:
                        raise RuntimeError(f"Seed {entry['seed']}: selected validation confusion failed exact reproduction; no test evaluation")
                    for key in ("accuracy", "macro_recall", "total"):
                        if metrics[key] != entry["validation"][key]:
                            raise RuntimeError("Validation point estimate differs from selected frozen checkpoint")
                    result["selected_validation_reproduced_exactly"] = True
                results[str(entry["seed"])][split] = result
                del model
                print(f"Seed {entry['seed']}: {split} evaluation complete ({len(splits[split])} unique images).", flush=True)
        manifests = {split: [{key: row[key] for key in ("unique_image", "source_trajectory", "source_seed", "source_frame",
            "chosen_image_only_target", "image_file_sha256", "decoded_rgb_sha256", "model_input_rgb128_sha256")} for row in splits[split]]
            for split in ("validation", "test")}
        report = {"schema_version": "mise.useful-veto.image-only-heldout.v1", "status": "complete",
            "binding": gate["binding"], "panel_path": common.relative(args.panel), "panel_sha256": common.frozen.sha256(args.panel),
            "fit_seeds": list(common.frozen.FIT_SEEDS), "per_model": results, "split_manifests": manifests,
            "fixed_panel_descriptive_variation": {split: {metric: common.describe([results[str(seed)][split]["unique_image_metrics"][metric]
                for seed in common.frozen.FIT_SEEDS]) for metric in ("accuracy", "macro_recall", "macro_f1")} for split in ("validation", "test")},
            "held_out_population": {"unique_test_images": 555, "represented_test_trajectories": 4,
                "original_test_trajectory_allocation": 5, "failed_source_absent_from_success_conditioned_dataset": "test-62001",
                "phase_support_1to6": list(common.frozen.TEST_COUNTS)},
            "precision": "FP32 eval/inference mode without autocast; same selected-validation convention. Study gate inference separately uses frozen CUDA BF16.",
            "statistics_scope": "Fixed five fitted-model mean/sample SD/range only; no pooling images/models as independent environment samples; no confidence interval claimed.",
            "selection": "All five sealed before held-out use; earliest strict-best validation checkpoint per fit; no test or best-seed selection.",
            "task": "six-class active-controller-phase classification, not physical validity or monitor efficacy",
            "study_states_used": 0, "simulator_runs": 0, "evaluation_HEAD": gate["verified_HEAD"],
            "evaluation_wall_seconds": time.monotonic()-began}
        # Rehash all five canonical fits and the seal before final exclusive save.
        common.verify_panel(common.read(args.panel), [common.verify_fit(seed, gate) for seed in common.frozen.FIT_SEEDS], gate)
        common.write_new(args.output, report)
        return 0
    except Exception as exc:
        if not failure.exists():
            common.write_new(failure, {"status": "failed", "stage": stage, "error": f"{type(exc).__name__}: {exc}",
                "binding": gate["binding"], "completed_split_names": {key: sorted(set(value)-{"checkpoint"}) for key, value in results.items()},
                "action": "STOP_preserve_no_retuning_or_silent_retry"})
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=common.ROOT / "eval/research/useful_veto_training_authorization_v2.yaml")
    parser.add_argument("--preflight", type=Path, default=common.ROOT / "artifacts/research/useful_veto_preflight_v2.json")
    parser.add_argument("--pretrained-weights", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--panel", type=Path, default=common.PANEL_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--acknowledge-held-out-evaluation", action="store_true")
    args = parser.parse_args(argv)
    if args.panel.resolve() != common.PANEL_PATH or args.output.resolve() != OUTPUT:
        parser.error("Use the declared exclusive panel and held-out output namespaces")
    return evaluate(args)


if __name__ == "__main__":
    raise SystemExit(main())
