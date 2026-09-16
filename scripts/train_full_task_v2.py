"""Train the full-task multi-skill ACT policy on MISE demonstrations."""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from mise.learning.full_task_data_v2 import (
    FullTaskDataset,
    read_records,
    training_statistics,
)
from mise.learning.full_task_model import (
    FullTaskACT,
    FullTaskPolicyConfig,
)


def json_statistics(statistics):
    """Convert numpy statistics into JSON-serializable lists."""
    return {
        key: np.asarray(value).tolist()
        for key, value in statistics.items()
    }


@torch.inference_mode()
def evaluate(
    model,
    loader,
    device,
    action_std,
):
    """Evaluate offline action prediction on a held-out split."""

    model.eval()

    total_error = 0.0
    total_valid = 0

    arm_a_error = 0.0
    arm_b_error = 0.0

    first_action_error = 0.0
    observations = 0

    use_cuda = device.startswith("cuda")

    for (
        images,
        state,
        target,
        padding,
        step_ids,
    ) in loader:

        images = images.to(
            device,
            non_blocking=True,
        )

        state = state.to(
            device,
            non_blocking=True,
        )

        target = target.to(
            device,
            non_blocking=True,
        )

        padding = padding.to(
            device,
            non_blocking=True,
        )

        step_ids = step_ids.to(
            device,
            non_blocking=True,
        )

        with torch.amp.autocast(
            device_type="cuda",
            dtype=torch.bfloat16,
            enabled=use_cuda,
        ):
            prediction = model(
                images,
                state,
                step_ids,
            )

        #
        # Convert normalized prediction errors
        # back to joint-angle units.
        #
        error = (
            prediction.float()
            - target.float()
        ).abs()

        error = error * action_std

        valid = ~padding

        total_error += float(
            (
                error
                * valid[..., None]
            ).sum().cpu()
        )

        arm_a_error += float(
            (
                error[..., :6]
                * valid[..., None]
            ).sum().cpu()
        )

        arm_b_error += float(
            (
                error[..., 6:]
                * valid[..., None]
            ).sum().cpu()
        )

        total_valid += int(
            valid.sum().cpu()
        )

        first_action_error += float(
            error[:, 0].sum().cpu()
        )

        observations += int(
            state.shape[0]
        )

    return {
        "action_mae_rad":
            total_error
            / max(
                total_valid * 12,
                1,
            ),

        "arm_A_mae_rad":
            arm_a_error
            / max(
                total_valid * 6,
                1,
            ),

        "arm_B_mae_rad":
            arm_b_error
            / max(
                total_valid * 6,
                1,
            ),

        "first_action_mae_rad":
            first_action_error
            / max(
                observations * 12,
                1,
            ),

        "observations":
            observations,
    }


def save_checkpoint(
    path,
    model,
    config,
    statistics,
    step,
    validation,
):
    """Atomically save a model checkpoint."""

    payload = {
        "model": {
            key: value.detach().cpu()
            for key, value
            in model.state_dict().items()
        },

        "config":
            config.to_dict(),

        "statistics":
            json_statistics(
                statistics
            ),

        "step":
            step,

        "validation":
            validation,

        "task":
            "MISE complete table-setting",

        "controller":
            "FullTaskACT",

        "note":
            (
                "Offline prediction checkpoint. "
                "Closed-loop performance must "
                "be evaluated independently."
            ),
    }

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    torch.save(
        payload,
        temporary,
    )

    temporary.replace(
        path
    )


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Train the MISE full-task "
            "multi-skill ACT policy."
        )
    )

    parser.add_argument(
        "--data",
        type=Path,
        default=Path(
            "data/full_task_v1"
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/models/"
            "full_task_act_v2"
        ),
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=8000,
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=64,
    )

    parser.add_argument(
        "--chunk-size",
        type=int,
        default=30,
    )

    parser.add_argument(
        "--image-size",
        type=int,
        default=128,
    )

    parser.add_argument(
        "--learning-rate",
        type=float,
        default=1e-4,
    )

    parser.add_argument(
        "--kl-weight",
        type=float,
        default=10.0,
    )

    parser.add_argument(
        "--validation-every",
        type=int,
        default=250,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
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
        "--train-backbone",
        action="store_true",
        help=(
            "Train the ResNet visual backbone. "
            "By default it remains frozen."
        ),
    )

    parser.add_argument(
        "--no-pretrained",
        action="store_true",
        help=(
            "Do not initialize the visual "
            "backbone with ImageNet weights."
        ),
    )

    args = parser.parse_args()

    #
    # Reproducibility
    #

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

    use_cuda = (
        args.device.startswith("cuda")
    )

    if use_cuda:

        torch.set_float32_matmul_precision(
            "high"
        )

        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True

        print(
            "CUDA device:",
            torch.cuda.get_device_name(0),
            flush=True,
        )

    #
    # Read frozen dataset manifest
    #

    manifest, records = read_records(
        args.data
    )

    #
    # IMPORTANT:
    #
    # Count train, validation AND test so that
    # the retained failed test episode remains
    # visible in reporting.
    #

    counts = {
        split: sum(
            row["split"] == split
            for row in records
        )
        for split in (
            "train",
            "validation",
            "test",
        )
    }

    print(
        "Available successful episodes:",
        counts,
        flush=True,
    )

    #
    # Only train and validation must contain
    # all intended successful demonstrations.
    #
    # Test demonstrations are NOT required
    # for optimization and therefore a failed
    # expert test episode must not block
    # training.
    #

    expected = manifest.get(
        "splits",
        {},
    )

    for split in (
        "train",
        "validation",
    ):

        required = expected.get(
            split
        )

        if (
            isinstance(required, int)
            and counts[split] < required
        ):
            raise RuntimeError(
                f"{split} split incomplete: "
                f"{counts[split]}/{required}. "
                "Training has been stopped."
            )

    if counts["train"] == 0:
        raise RuntimeError(
            "No successful training "
            "episodes are available."
        )

    if counts["validation"] == 0:
        raise RuntimeError(
            "No successful validation "
            "episodes are available."
        )

    #
    # Compute normalization statistics using
    # TRAIN ONLY.
    #

    print(
        "Computing training statistics...",
        flush=True,
    )

    statistics = training_statistics(
        records
    )

    #
    # Model configuration
    #

    config = FullTaskPolicyConfig(
        image_size=args.image_size,
        chunk_size=args.chunk_size,
        action_context=True,
    )

    #
    # Build datasets
    #

    print(
        "Preparing training dataset...",
        flush=True,
    )

    train_dataset = FullTaskDataset(
        records,
        statistics,
        split="train",
        image_size=config.image_size,
        chunk_size=config.chunk_size,
        action_context=True,
    )

    print(
        f"Train observations: "
        f"{len(train_dataset):,}",
        flush=True,
    )

    print(
        "Preparing validation dataset...",
        flush=True,
    )

    validation_dataset = FullTaskDataset(
        records,
        statistics,
        split="validation",
        image_size=config.image_size,
        chunk_size=config.chunk_size,
        action_context=True,
    )

    print(
        f"Validation observations: "
        f"{len(validation_dataset):,}",
        flush=True,
    )

    #
    # Data loaders
    #

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=use_cuda,
        drop_last=True,
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=use_cuda,
    )

    #
    # Build model
    #

    print(
        "Creating FullTaskACT model...",
        flush=True,
    )

    model = FullTaskACT(
        config,
        pretrained_backbone=(
            not args.no_pretrained
        ),
    ).to(
        args.device
    )

    #
    # Freeze ResNet backbone initially.
    #
    # This is intentional because the dataset
    # is relatively small and the visual
    # features are already useful.
    #

    if not args.train_backbone:

        for parameter in (
            model.backbone.parameters()
        ):
            parameter.requires_grad_(
                False
            )

    total_parameters = sum(
        p.numel()
        for p in model.parameters()
    )

    trainable_parameters = sum(
        p.numel()
        for p in model.parameters()
        if p.requires_grad
    )

    print(
        f"Total parameters: "
        f"{total_parameters:,}",
        flush=True,
    )

    print(
        f"Trainable parameters: "
        f"{trainable_parameters:,}",
        flush=True,
    )

    #
    # Optimizer
    #

    optimizer_kwargs = {
        "lr":
            args.learning_rate,

        "weight_decay":
            1e-4,
    }

    #
    # Fused AdamW is useful on CUDA but not
    # supported by every backend.
    #

    if use_cuda:
        optimizer_kwargs[
            "fused"
        ] = True

    optimizer = torch.optim.AdamW(
        [
            p
            for p in model.parameters()
            if p.requires_grad
        ],
        **optimizer_kwargs,
    )

    #
    # Used only to report errors in radians.
    #

    action_std = torch.tensor(
        statistics["action_std"],
        dtype=torch.float32,
        device=args.device,
    )

    #
    # Output directory
    #

    args.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    #
    # Training provenance manifest
    #

    training_manifest = {
        "schema_version":
            "mise.full-task-act-training.v2",

        "model":
            "FullTaskACT",

        "task":
            "Set the table.",

        "execution_phases":
            6,

        "original_plan_nodes":
            7,

        "parallel_execution":
            (
                "Mug placement is executed "
                "concurrently with drawer opening."
            ),

        "config":
            config.to_dict(),

        "dataset":
            str(args.data),

        "successful_episode_counts":
            counts,

        "failed_test_demonstrations_retained":
            max(
                0,
                (
                    expected.get(
                        "test",
                        counts["test"],
                    )
                    if isinstance(
                        expected.get(
                            "test",
                            counts["test"],
                        ),
                        int,
                    )
                    else counts["test"]
                )
                - counts["test"],
            ),

        "statistics":
            json_statistics(
                statistics
            ),

        "normalization_fit_split":
            "train",

        "device":
            args.device,

        "device_name":
            (
                torch.cuda.get_device_name(0)
                if use_cuda
                else "CPU"
            ),

        "precision":
            (
                "bfloat16-autocast"
                if use_cuda
                else "float32"
            ),

        "train_backbone":
            args.train_backbone,

        "closed_loop_success":
            None,

        "note":
            (
                "Offline imitation metrics do "
                "not establish closed-loop "
                "full-task success. Test and "
                "closed-loop evaluation are "
                "performed separately."
            ),
    }

    (
        args.output
        / "training_manifest.json"
    ).write_text(
        json.dumps(
            training_manifest,
            indent=2,
        )
        + "\n"
    )

    #
    # Validation before optimization
    #

    print(
        "Running initial validation...",
        flush=True,
    )

    initial_validation = evaluate(
        model,
        validation_loader,
        args.device,
        action_std,
    )

    print(
        json.dumps(
            {
                "step":
                    0,

                "validation":
                    initial_validation,
            }
        ),
        flush=True,
    )

    #
    # Training loop
    #

    best_validation = float(
        "inf"
    )

    iterator = iter(
        train_loader
    )

    started = time.monotonic()

    metrics_path = (
        args.output
        / "training_metrics.jsonl"
    )

    with metrics_path.open(
        "w"
    ) as log:

        for step in range(
            1,
            args.steps + 1,
        ):

            try:
                batch = next(
                    iterator
                )

            except StopIteration:

                iterator = iter(
                    train_loader
                )

                batch = next(
                    iterator
                )

            (
                images,
                state,
                target,
                padding,
                step_ids,
            ) = batch

            images = images.to(
                args.device,
                non_blocking=True,
            )

            state = state.to(
                args.device,
                non_blocking=True,
            )

            target = target.to(
                args.device,
                non_blocking=True,
            )

            padding = padding.to(
                args.device,
                non_blocking=True,
            )

            step_ids = step_ids.to(
                args.device,
                non_blocking=True,
            )

            model.train()

            #
            # Keep frozen batch-normalization
            # layers in inference mode.
            #

            if not args.train_backbone:
                model.backbone.eval()

            optimizer.zero_grad(
                set_to_none=True
            )

            with torch.amp.autocast(
                device_type="cuda",
                dtype=torch.bfloat16,
                enabled=use_cuda,
            ):

                prediction, kl = (
                    model.training_prediction(
                        images,
                        state,
                        step_ids,
                        target,
                        padding,
                    )
                )

                valid = (
                    ~padding
                ).unsqueeze(-1)

                reconstruction = (
                    (
                        prediction
                        - target
                    ).abs()
                    * valid
                ).sum() / (
                    valid.sum()
                    * config.joints
                )

                loss = (
                    reconstruction
                    + args.kl_weight
                    * kl
                )

            if not torch.isfinite(
                loss
            ):
                raise RuntimeError(
                    "Non-finite training loss "
                    f"at step {step}."
                )

            loss.backward()

            torch.nn.utils.clip_grad_norm_(
                [
                    p
                    for p in model.parameters()
                    if p.requires_grad
                ],
                max_norm=1.0,
            )

            optimizer.step()

            #
            # Validation and checkpoints
            #

            if (
                step
                % args.validation_every
                == 0
                or step == args.steps
            ):

                validation = evaluate(
                    model,
                    validation_loader,
                    args.device,
                    action_std,
                )

                elapsed = (
                    time.monotonic()
                    - started
                )

                row = {
                    "step":
                        step,

                    "loss":
                        float(
                            loss
                            .detach()
                            .cpu()
                        ),

                    "reconstruction":
                        float(
                            reconstruction
                            .detach()
                            .cpu()
                        ),

                    "kl":
                        float(
                            kl
                            .detach()
                            .cpu()
                        ),

                    "validation":
                        validation,

                    "wall_seconds":
                        elapsed,

                    "steps_per_second":
                        (
                            step / elapsed
                            if elapsed > 0
                            else None
                        ),
                }

                print(
                    json.dumps(
                        row
                    ),
                    flush=True,
                )

                log.write(
                    json.dumps(
                        row
                    )
                    + "\n"
                )

                log.flush()

                #
                # Always retain latest.
                #

                save_checkpoint(
                    args.output
                    / "latest.pt",
                    model,
                    config,
                    statistics,
                    step,
                    validation,
                )

                #
                # Best checkpoint chosen only
                # using VALIDATION data.
                #

                current_validation = (
                    validation[
                        "action_mae_rad"
                    ]
                )

                if (
                    current_validation
                    < best_validation
                ):

                    best_validation = (
                        current_validation
                    )

                    save_checkpoint(
                        args.output
                        / "checkpoint.pt",
                        model,
                        config,
                        statistics,
                        step,
                        validation,
                    )

                    print(
                        "New best checkpoint: "
                        f"{best_validation:.6f} "
                        "rad",
                        flush=True,
                    )

    #
    # Finished
    #

    total_time = (
        time.monotonic()
        - started
    )

    print(
        "",
        flush=True,
    )

    print(
        "Training completed.",
        flush=True,
    )

    print(
        f"Best validation MAE: "
        f"{best_validation:.6f} rad",
        flush=True,
    )

    print(
        f"Training time: "
        f"{total_time / 60:.1f} minutes",
        flush=True,
    )

    print(
        "Best model:",
        args.output
        / "checkpoint.pt",
        flush=True,
    )

    print(
        "Latest model:",
        args.output
        / "latest.pt",
        flush=True,
    )


if __name__ == "__main__":
    main()