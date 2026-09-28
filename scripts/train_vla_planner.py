"""Train and evaluate the compact MISE vision-language planner."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path

# cuBLAS reads this before the first CUDA context is initialized.
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from mise.learning.vla_planner import (
    VLAPlanner,
    VLAPlannerConfig,
    tokenize,
)


MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32,
)[:, None, None]

STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32,
)[:, None, None]

EXPECTED_TRAIN_CLASS_COUNTS = (2794, 880, 760, 1120, 600, 1068, 1160)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_worker(worker_id: int) -> None:
    del worker_id
    worker_seed = torch.initial_seed() % (2**32)
    np.random.seed(worker_seed)
    random.seed(worker_seed)


def git_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
    ).strip()


class PlannerDataset(Dataset):

    def __init__(
        self,
        root: Path,
        *,
        split: str,
        image_size: int,
    ):
        self.root = root
        self.image_size = image_size

        records = []

        with (
            root / "records.jsonl"
        ).open(
            encoding="utf-8"
        ) as handle:

            for line in handle:

                row = json.loads(
                    line
                )

                if row["split"] == split:
                    records.append(
                        row
                    )

        if not records:
            raise ValueError(
                f"No {split} records."
            )

        self.records = records

    def __len__(self):
        return len(
            self.records
        )

    def _image(self, path):

        image = Image.open(
            self.root / path
        ).convert(
            "RGB"
        )

        image = image.resize(
            (
                self.image_size,
                self.image_size,
            ),
            Image.Resampling.BILINEAR,
        )

        image = np.asarray(
            image,
            dtype=np.float32,
        )

        image = (
            image
            .transpose(2, 0, 1)
            / 255.0
        )

        image = (
            image - MEAN
        ) / STD

        return torch.from_numpy(
            image
        )

    def __getitem__(
        self,
        index,
    ):

        row = self.records[
            index
        ]

        token_ids, token_mask = tokenize(
            row["command"]
        )

        return {
            "image":
                self._image(
                    row["image"]
                ),

            "tokens":
                torch.tensor(
                    token_ids,
                    dtype=torch.long,
                ),

            "mask":
                torch.tensor(
                    token_mask,
                    dtype=torch.float32,
                ),

            "label":
                torch.tensor(
                    row["label"],
                    dtype=torch.long,
                ),

            "kind":
                row["kind"],
        }


@torch.inference_mode()
def evaluate(
    model,
    loader,
    device,
    *,
    shuffle_images=False,
    shuffle_text=False,
):
    model.eval()

    correct = 0
    total = 0

    kind_correct = defaultdict(
        int
    )

    kind_total = defaultdict(
        int
    )

    class_correct = defaultdict(
        int
    )

    class_total = defaultdict(
        int
    )

    for batch in loader:

        image = batch[
            "image"
        ].to(
            device,
            non_blocking=True,
        )

        tokens = batch[
            "tokens"
        ].to(
            device,
            non_blocking=True,
        )

        mask = batch[
            "mask"
        ].to(
            device,
            non_blocking=True,
        )

        label = batch[
            "label"
        ].to(
            device,
            non_blocking=True,
        )

        if shuffle_images:

            order = torch.roll(
                torch.arange(
                    len(image),
                    device=device,
                ),
                shifts=1,
            )

            image = image[
                order
            ]

        if shuffle_text:

            order = torch.roll(
                torch.arange(
                    len(tokens),
                    device=device,
                ),
                shifts=1,
            )

            tokens = tokens[
                order
            ]

            mask = mask[
                order
            ]

        logits = model(
            image,
            tokens,
            mask,
        )

        prediction = logits.argmax(
            dim=-1
        )

        matches = (
            prediction == label
        )

        correct += int(
            matches.sum().cpu()
        )

        total += len(
            label
        )

        labels_cpu = label.cpu()
        matches_cpu = matches.cpu()

        for i, kind in enumerate(
            batch["kind"]
        ):

            kind_total[
                kind
            ] += 1

            kind_correct[
                kind
            ] += int(
                matches_cpu[i]
            )

            target = int(
                labels_cpu[i]
            )

            class_total[
                target
            ] += 1

            class_correct[
                target
            ] += int(
                matches_cpu[i]
            )

    per_class = {
        str(label):
            class_correct[label]
            / class_total[label]
        for label
        in sorted(
            class_total
        )
    }

    macro_recall = (
        sum(
            per_class.values()
        )
        / len(
            per_class
        )
    )

    return {
        "accuracy":
            correct / total,

        "macro_recall":
            macro_recall,

        "per_kind_accuracy": {
            kind:
                kind_correct[kind]
                / kind_total[kind]
            for kind
            in sorted(
                kind_total
            )
        },

        "per_class_recall":
            per_class,

        "total":
            total,
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data",
        type=Path,
        default=Path(
            "data/vla_planner_v1"
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/models/vla_planner_v1"
        ),
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=12,
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=128,
    )

    parser.add_argument(
        "--learning-rate",
        type=float,
        default=2e-4,
    )

    parser.add_argument(
        "--device",
        default=(
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        ),
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
    )

    args = parser.parse_args()

    if (args.output / "checkpoint.pt").exists():
        raise FileExistsError(f"Refusing to overwrite existing checkpoint: {args.output}")
    if os.environ["CUBLAS_WORKSPACE_CONFIG"] not in (":4096:8", ":16:8"):
        raise ValueError("CUBLAS_WORKSPACE_CONFIG must be :4096:8 or :16:8")

    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False

    random.seed(
        args.seed
    )

    np.random.seed(
        args.seed
    )

    torch.manual_seed(
        args.seed
    )

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(
            args.seed
        )

    train_generator = torch.Generator().manual_seed(args.seed)
    validation_generator = torch.Generator().manual_seed(args.seed + 1)

    config = VLAPlannerConfig()

    train_dataset = PlannerDataset(
        args.data,
        split="train",
        image_size=config.image_size,
    )

    validation_dataset = PlannerDataset(
        args.data,
        split="validation",
        image_size=config.image_size,
    )

    print(
        "Train records:",
        len(train_dataset),
        flush=True,
    )

    print(
        "Validation records:",
        len(validation_dataset),
        flush=True,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=2,
        pin_memory=args.device.startswith(
            "cuda"
        ),
        generator=train_generator,
        worker_init_fn=seed_worker,
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=2,
        pin_memory=args.device.startswith(
            "cuda"
        ),
        generator=validation_generator,
        worker_init_fn=seed_worker,
    )

    model = VLAPlanner(
        config,
        pretrained_backbone=True,
    ).to(
        args.device
    )

    #
    # Fine-tune entire small model.
    #

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=1e-4,
        fused=args.device.startswith(
            "cuda"
        ),
    )

    scheduler = (
        torch.optim.lr_scheduler
        .CosineAnnealingLR(
            optimizer,
            T_max=args.epochs,
        )
    )

    # The historical metadata class histogram pooled all splits. Never use it
    # for training: held-out labels must not influence the objective.
    class_counts = Counter(int(row["label"]) for row in train_dataset.records)
    count_vector = tuple(class_counts.get(i, 0) for i in range(config.classes))
    if count_vector != EXPECTED_TRAIN_CLASS_COUNTS:
        raise ValueError(f"Unexpected train-only class counts: {count_vector}")
    records_sha256 = sha256(args.data / "records.jsonl")
    metadata_sha256 = sha256(args.data / "metadata.json")  # provenance only
    script_sha256 = sha256(Path(__file__))
    implementation_commit = git_head()
    from torchvision.models import ResNet18_Weights
    pretrained_path = (
        Path(torch.hub.get_dir()) / "checkpoints"
        / Path(ResNet18_Weights.IMAGENET1K_V1.url).name
    )
    pretrained_sha256 = sha256(pretrained_path)
    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    gpu_model = torch.cuda.get_device_name(args.device) if args.device.startswith("cuda") else None
    provenance = {
        "seed": args.seed,
        "training_implementation_git_commit_sha": implementation_commit,
        "training_script_sha256": script_sha256,
        "records_sha256": records_sha256,
        "dataset_metadata_sha256_provenance_only": metadata_sha256,
        "train_only_class_counts": list(count_vector),
        "python_version": platform.python_version(),
        "torch_version": str(torch.__version__),
        "cuda_version": torch.version.cuda,
        "gpu_model": gpu_model,
        "pretrained_backbone_sha256": pretrained_sha256,
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "weight_decay": 1e-4,
        "parameter_count": parameter_count,
        "determinism": {
            "torch_deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "cudnn_benchmark": torch.backends.cudnn.benchmark,
            "cublas_workspace_config": os.environ["CUBLAS_WORKSPACE_CONFIG"],
            "dataloader_generator_seed": args.seed,
            "worker_seed_rule": "torch.initial_seed() modulo 2**32 -> NumPy and Python",
        },
    }
    print(json.dumps({"training_provenance": provenance}, sort_keys=True), flush=True)

    weights = torch.tensor(
        [
            1.0
            / max(
                class_counts.get(
                    i,
                    1,
                ),
                1,
            )
            for i in range(
                config.classes
            )
        ],
        dtype=torch.float32,
    )

    weights = (
        weights
        / weights.mean()
    ).to(
        args.device
    )

    criterion = (
        torch.nn.CrossEntropyLoss(
            weight=weights
        )
    )

    args.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    best = -1.0
    started = time.monotonic()
    history = []

    for epoch in range(
        1,
        args.epochs + 1,
    ):

        model.train()

        running_loss = 0.0
        samples = 0

        for batch in train_loader:

            image = batch[
                "image"
            ].to(
                args.device,
                non_blocking=True,
            )

            tokens = batch[
                "tokens"
            ].to(
                args.device,
                non_blocking=True,
            )

            mask = batch[
                "mask"
            ].to(
                args.device,
                non_blocking=True,
            )

            label = batch[
                "label"
            ].to(
                args.device,
                non_blocking=True,
            )

            optimizer.zero_grad(
                set_to_none=True
            )

            with torch.amp.autocast(
                device_type="cuda",
                dtype=torch.bfloat16,
                enabled=args.device.startswith(
                    "cuda"
                ),
            ):

                logits = model(
                    image,
                    tokens,
                    mask,
                )

                loss = criterion(
                    logits,
                    label,
                )

            loss.backward()

            torch.nn.utils.clip_grad_norm_(
                model.parameters(),
                1.0,
            )

            optimizer.step()

            running_loss += (
                float(
                    loss.detach().cpu()
                )
                * len(label)
            )

            samples += len(
                label
            )

        scheduler.step()

        validation = evaluate(
            model,
            validation_loader,
            args.device,
        )

        row = {
            "epoch":
                epoch,

            "train_loss":
                running_loss
                / max(samples, 1),

            "validation":
                validation,

            "wall_seconds":
                time.monotonic()
                - started,
        }

        print(
            json.dumps(row),
            flush=True,
        )
        history.append(row)

        score = validation[
            "macro_recall"
        ]

        if score > best:

            best = score

            torch.save(
                {
                    "model":
                        model.state_dict(),

                    "config":
                        config.to_dict(),

                    "epoch":
                        epoch,

                    "validation":
                        validation,
                    "training_provenance": provenance,
                },
                args.output
                / "checkpoint.pt",
            )

            print(
                "New best planner:",
                f"{best:.4f}",
                flush=True,
            )

    #
    # Reload best validation-selected model.
    #

    payload = torch.load(
        args.output
        / "checkpoint.pt",
        map_location="cpu",
        weights_only=True,
    )

    model.load_state_dict(
        payload[
            "model"
        ]
    )

    model.to(
        args.device
    ).eval()

    normal = evaluate(
        model,
        validation_loader,
        args.device,
    )

    shuffled_image = evaluate(
        model,
        validation_loader,
        args.device,
        shuffle_images=True,
    )

    shuffled_text = evaluate(
        model,
        validation_loader,
        args.device,
        shuffle_text=True,
    )

    final = {
        "best_epoch":
            payload["epoch"],

        "normal":
            normal,

        "image_shuffle":
            shuffled_image,

        "text_shuffle":
            shuffled_text,

        "vision_dependency_drop":
            (
                normal[
                    "macro_recall"
                ]
                - shuffled_image[
                    "macro_recall"
                ]
            ),

        "language_dependency_drop":
            (
                normal[
                    "macro_recall"
                ]
                - shuffled_text[
                    "macro_recall"
                ]
            ),
    }

    provenance.update({
        "best_epoch": payload["epoch"],
        "best_validation_macro_recall": payload["validation"]["macro_recall"],
        "final_epoch_validation_macro_recall": history[-1]["validation"]["macro_recall"],
        "training_wall_seconds": time.monotonic() - started,
        "checkpoint_sha256": sha256(args.output / "checkpoint.pt"),
    })
    (args.output / "training_provenance.json").write_text(
        json.dumps({"provenance": provenance, "epochs": history}, indent=2, sort_keys=True) + "\n"
    )

    (
        args.output
        / "validation_ablation.json"
    ).write_text(
        json.dumps(
            final,
            indent=2,
        )
        + "\n"
    )

    print()
    print(
        "============================="
    )
    print(
        "VLA PLANNER COMPLETE"
    )
    print(
        "============================="
    )

    print(
        json.dumps(
            final,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
