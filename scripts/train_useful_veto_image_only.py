"""Future guarded image-only fits. Current protocol blocks BEFORE Torch import.

No test-set evaluation, model downloads, existing-output overwrite, simulator,
or commissioning-state input is implemented. Training must be separately and
explicitly authorized after the comparator contract is frozen.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

from mise.learning.useful_veto_image_only import (
    ROOT, FIT_SEEDS, TRAIN_COUNTS, RECIPE, EXPECTED_PARAMETERS,
    PRETRAINED_SHA256, RECORDS_SHA256, METADATA_SHA256, MAPPING_SHA256,
    ImageOnlyDataset, authorize, revalidate, build_network, checkpoint_metadata,
    load_frozen_mapping, sha256, verify_hash,
)


def seed_worker(worker_id):
    del worker_id
    import numpy as np
    import torch
    seed = torch.initial_seed() % (2 ** 32)
    np.random.seed(seed)
    random.seed(seed)


def choose_checkpoint(score: float, best: float) -> bool:
    import math
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("Validation macro recall must be a finite probability")
    return score > best


def write_new(path: Path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def save_checkpoint_new(torch, path: Path, payload):
    with Path(path).open("xb") as stream:
        torch.save(payload, stream)


def evaluate(model, loader, device, torch):
    model.eval()
    confusion = [[0] * 6 for _ in range(6)]
    # Validation intentionally has no BF16 autocast, matching the frozen recipe.
    with torch.inference_mode():
        for batch in loader:
            images = batch["image"].to(device, non_blocking=True)
            labels = batch["label"].to(device, non_blocking=True)
            predicted = model(images).argmax(dim=-1)
            for label, prediction in zip(labels.cpu().tolist(), predicted.cpu().tolist()):
                confusion[label][prediction] += 1
    counts = [sum(row) for row in confusion]
    if any(count == 0 for count in counts):
        raise ValueError("Validation must contain every frozen phase")
    recalls = [confusion[index][index] / counts[index] for index in range(6)]
    return {"macro_recall": sum(recalls) / 6,
            "accuracy": sum(confusion[index][index] for index in range(6)) / sum(counts),
            "per_class_recall": {str(index + 1): recall for index, recall in enumerate(recalls)},
            "confusion_rows_true_columns_predicted_phases_1to6": confusion, "total": sum(counts)}


def train(args):
    # Authorization is deliberately the FIRST task action. False protocol/ack
    # must block before pretrained/data access, Torch import or model creation.
    authorization = authorize(args.protocol, acknowledged=args.acknowledge_authorized_training, operation="training")
    if type(args.seed) is not int or args.seed not in FIT_SEEDS:
        raise ValueError("Use every fit in the declared five-seed panel; no substituted seed")
    if args.device != "cuda" and not (args.device.startswith("cuda:") and args.device[5:].isdigit()):
        raise ValueError("CPU fitting is not the frozen CUDA BF16 recipe")
    output = (args.output_directory or ROOT / f"artifacts/models/reviewer_useful_veto_v1/image_only/seed_{args.seed}").resolve()
    if not output.is_relative_to((ROOT / "artifacts/models").resolve()) or output.exists():
        raise FileExistsError("Use a new model output directory; existing outputs are never overwritten")
    verify_hash(args.pretrained_weights, PRETRAINED_SHA256)
    verify_hash(args.data / "records.jsonl", RECORDS_SHA256)
    verify_hash(args.data / "metadata.json", METADATA_SHA256)
    splits = load_frozen_mapping(args.mapping, args.source_manifest)
    if os.environ.get("CUBLAS_WORKSPACE_CONFIG", ":4096:8") != ":4096:8":
        raise ValueError("Frozen cuBLAS workspace must be :4096:8")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    import numpy as np
    import torch
    import torchvision
    from torch.utils.data import DataLoader
    if not torch.cuda.is_available():
        raise RuntimeError("Frozen CUDA BF16 training hardware is unavailable")
    if args.device != "cuda":
        torch.cuda.set_device(args.device)
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("Frozen CUDA BF16 training hardware is unavailable")
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    revalidate(authorization, operation="training")
    provenance = {
        "fit_seed": args.seed, "protocol_path": authorization.protocol_path,
        "protocol_sha256": authorization.protocol_sha256, "recipe": RECIPE,
        "mapping_sha256": MAPPING_SHA256, "pretrained_sha256": PRETRAINED_SHA256,
        "source_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in (
            Path(__file__).resolve(), ROOT / "src/mise/learning/useful_veto_image_only.py",
            ROOT / "docs/research/useful-veto-comparator-design.md")},
        "records_sha256": RECORDS_SHA256, "metadata_sha256_provenance_only": METADATA_SHA256,
        "source_manifest_sha256": sha256(args.source_manifest),
        "local_training_HEAD": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": platform.python_version(), "numpy": str(np.__version__), "torch": str(torch.__version__),
        "torchvision": str(torchvision.__version__), "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(args.device), "device": args.device,
        "train_images": len(splits["train"]), "validation_images": len(splits["validation"]),
        "train_generator_seed": args.seed, "validation_generator_seed": args.seed + 1,
        "worker_seed_rule": "torch.initial_seed modulo2**32 to NumPy and Python",
        "deterministic_algorithms": True, "cudnn_deterministic": True, "cudnn_benchmark": False,
        "no_test_images_loaded_or_evaluated": True,
    }
    output.mkdir(parents=True, exist_ok=False)
    write_new(output / "training_plan.json", provenance)
    try:
        loaders = {}
        for split, shuffle, seed in (("train", True, args.seed), ("validation", False, args.seed + 1)):
            loaders[split] = DataLoader(ImageOnlyDataset(splits[split], args.data), batch_size=128,
                shuffle=shuffle, num_workers=2, pin_memory=True, drop_last=False,
                generator=torch.Generator().manual_seed(seed), worker_init_fn=seed_worker)
        model = build_network(authorization, pretrained_path=args.pretrained_weights).to(args.device)
        provenance["parameter_count"] = sum(parameter.numel() for parameter in model.parameters())
        if provenance["parameter_count"] != EXPECTED_PARAMETERS or not all(parameter.requires_grad for parameter in model.parameters()):
            raise RuntimeError("Architecture/fine-tuning contract mismatch")
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.0002, weight_decay=0.0001,
                                     betas=(0.9, 0.999), eps=1e-8, fused=True)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=12, eta_min=0)
        # Construct reciprocals as float32, then normalize, as in original code.
        weights = torch.tensor([1.0 / count for count in TRAIN_COUNTS], dtype=torch.float32)
        weights = (weights / weights.mean()).to(args.device)
        criterion = torch.nn.CrossEntropyLoss(weight=weights)
        history, best, best_path, updates = [], -1.0, None, 0
        started = time.monotonic()
        for epoch in range(1, 13):
            revalidate(authorization, operation="training")
            model.train()
            loss_sum, samples, epoch_updates = 0.0, 0, 0
            for batch in loaders["train"]:
                image = batch["image"].to(args.device, non_blocking=True)
                label = batch["label"].to(args.device, non_blocking=True)
                optimizer.zero_grad(set_to_none=True)
                with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
                    loss = criterion(model(image), label)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                loss_sum += float(loss.detach().cpu()) * len(label)
                samples += len(label)
                updates += 1
                epoch_updates += 1
            if samples != sum(TRAIN_COUNTS) or epoch_updates != 22:
                raise RuntimeError("Frozen sampling/update-count contract changed")
            scheduler.step()
            validation = evaluate(model, loaders["validation"], args.device, torch)
            row = {"epoch": epoch, "train_loss": loss_sum / samples, "validation": validation,
                   "optimizer_updates": updates, "wall_seconds": time.monotonic() - started,
                   "learning_rate_after_scheduler": optimizer.param_groups[0]["lr"]}
            history.append(row)
            write_new(output / f"epoch_{epoch:02d}.json", row)
            if choose_checkpoint(validation["macro_recall"], best):
                best, best_path = validation["macro_recall"], output / f"checkpoint_epoch_{epoch:02d}.pt"
                payload = checkpoint_metadata(args.seed, epoch, validation, provenance)
                payload["model"] = model.state_dict()
                save_checkpoint_new(torch, best_path, payload)
            print(json.dumps(row, sort_keys=True), flush=True)
        if updates != 264 or best_path is None:
            raise RuntimeError("Training did not satisfy the complete frozen recipe")
        # Immutable best-per-epoch files; final canonical checkpoint created ONCE.
        import shutil
        with best_path.open("rb") as source, (output / "checkpoint.pt").open("xb") as target:
            shutil.copyfileobj(source, target)
        selected_epoch = int(best_path.stem.rsplit("_", 1)[1])
        write_new(output / "training_provenance.json", {
            "status": "complete", "provenance": provenance, "epochs": history,
            "best_epoch": selected_epoch, "best_validation_macro_recall": best,
            "selected_epoch_checkpoint": best_path.name,
            "checkpoint_sha256": sha256(output / "checkpoint.pt"),
            "optimizer_updates": updates, "training_wall_seconds": time.monotonic() - started,
            "test_evaluation_performed": False})
    except Exception as exc:
        write_new(output / "training_failure.json", {"status": "failed", "error": f"{type(exc).__name__}: {exc}",
                                                     "existing_outputs_preserved": True})
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "eval/research/useful_veto_protocol_v1.yaml")
    parser.add_argument("--acknowledge-authorized-training", action="store_true")
    parser.add_argument("--seed", type=int, choices=FIT_SEEDS, required=True)
    parser.add_argument("--pretrained-weights", type=Path, required=True, help="Local SHA-verified ImageNet1K V1 weights; downloads forbidden")
    parser.add_argument("--data", type=Path, default=ROOT / "data/vla_planner_v1")
    parser.add_argument("--mapping", type=Path, default=ROOT / "artifacts/research/useful_veto_unique_image_targets.csv")
    parser.add_argument("--source-manifest", type=Path, default=ROOT / "data/full_task_v1/manifest.json")
    parser.add_argument("--output-directory", type=Path)
    parser.add_argument("--device", default="cuda")
    train(parser.parse_args(argv))


if __name__ == "__main__":
    main()
