"""Rigorous held-out causal evaluation of the MISE vision-language planner."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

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


def preprocess(path: Path, size: int):
    image = Image.open(path).convert("RGB")

    image = image.resize(
        (size, size),
        Image.Resampling.BILINEAR,
    )

    image = (
        np.asarray(image, dtype=np.float32)
        .transpose(2, 0, 1)
        / 255.0
    )

    image = (image - MEAN) / STD

    return image


class EvalDataset(Dataset):

    def __init__(
        self,
        root: Path,
        samples,
        image_size: int,
    ):
        self.root = root
        self.samples = samples
        self.image_size = image_size

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        row = self.samples[index]

        ids, mask = tokenize(
            row["command"]
        )

        return (
            torch.from_numpy(
                preprocess(
                    self.root / row["image"],
                    self.image_size,
                )
            ),

            torch.tensor(
                ids,
                dtype=torch.long,
            ),

            torch.tensor(
                mask,
                dtype=torch.float32,
            ),

            torch.tensor(
                row["label"],
                dtype=torch.long,
            ),
        )


@torch.inference_mode()
def predict(
    model,
    root,
    samples,
    config,
    device,
):
    dataset = EvalDataset(
        root,
        samples,
        config.image_size,
    )

    loader = DataLoader(
        dataset,
        batch_size=128,
        shuffle=False,
        num_workers=2,
        pin_memory=device.startswith("cuda"),
    )

    predictions = []
    labels = []

    model.eval()

    for image, ids, mask, target in loader:

        image = image.to(
            device,
            non_blocking=True,
        )

        ids = ids.to(
            device,
            non_blocking=True,
        )

        mask = mask.to(
            device,
            non_blocking=True,
        )

        with torch.amp.autocast(
            device_type="cuda",
            dtype=torch.bfloat16,
            enabled=device.startswith("cuda"),
        ):
            logits = model(
                image,
                ids,
                mask,
            )

        predictions.extend(
            logits.argmax(-1)
            .cpu()
            .tolist()
        )

        labels.extend(
            target.tolist()
        )

    return predictions, labels


def accuracy(predictions, labels):
    return sum(
        p == y
        for p, y in zip(
            predictions,
            labels,
        )
    ) / len(labels)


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
        "--model",
        type=Path,
        default=Path(
            "artifacts/models/"
            "vla_planner_v1/"
            "checkpoint.pt"
        ),
    )

    parser.add_argument(
        "--device",
        default=(
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        ),
    )

    args = parser.parse_args()

    #
    # Load held-out TEST records only.
    #

    records = []

    with (
        args.data
        / "records.jsonl"
    ).open(
        encoding="utf-8"
    ) as handle:

        for line in handle:

            row = json.loads(line)

            if row["split"] == "test":
                records.append(row)

    print(
        "Held-out test records:",
        len(records),
        flush=True,
    )

    #
    # Load validation-selected checkpoint.
    #

    payload = torch.load(
        args.model,
        map_location="cpu",
        weights_only=True,
    )

    config = VLAPlannerConfig(
        **payload["config"]
    )

    model = VLAPlanner(
        config,
        pretrained_backbone=False,
    )

    model.load_state_dict(
        payload["model"]
    )

    model.to(
        args.device
    ).eval()

    #
    # 1. Normal held-out test accuracy
    #

    normal_predictions, normal_labels = predict(
        model,
        args.data,
        records,
        config,
        args.device,
    )

    normal_accuracy = accuracy(
        normal_predictions,
        normal_labels,
    )

    #
    # 2. VISUAL CAUSAL TEST
    #
    # Keep the same broad language instruction,
    # but replace its image with an image from
    # a DIFFERENT execution phase.
    #

    full_task = [
        row
        for row in records
        if row["kind"] == "full_task"
    ]

    by_phase = defaultdict(list)

    for row in full_task:
        by_phase[
            int(row["source_phase"])
        ].append(row)

    visual_counterfactual = []

    for phase in range(1, 7):

        original = by_phase[
            phase
        ]

        different_phase = (
            phase % 6
        ) + 1

        replacements = by_phase[
            different_phase
        ]

        for index, row in enumerate(original):

            replacement = replacements[
                index
                % len(replacements)
            ]

            visual_counterfactual.append(
                {
                    **row,

                    # Language and target remain
                    # from original phase.
                    "image":
                        replacement[
                            "image"
                        ],
                }
            )

    full_normal_predictions, full_labels = predict(
        model,
        args.data,
        full_task,
        config,
        args.device,
    )

    visual_cf_predictions, visual_cf_labels = predict(
        model,
        args.data,
        visual_counterfactual,
        config,
        args.device,
    )

    full_normal_accuracy = accuracy(
        full_normal_predictions,
        full_labels,
    )

    visual_cf_accuracy = accuracy(
        visual_cf_predictions,
        visual_cf_labels,
    )

    #
    # 3. LANGUAGE CAUSAL TEST
    #
    # Same EXACT image appears once with the
    # matching command and once with an
    # incompatible command.
    #
    # A successful pair requires:
    #   matching command -> physical phase
    #   incompatible command -> WAIT (0)
    #

    grouped = defaultdict(dict)

    for row in records:

        if row["kind"] in {
            "matching_skill",
            "blocked_skill",
        }:

            grouped[
                row["image"]
            ][
                row["kind"]
            ] = row

    matching = []
    blocked = []

    for pair in grouped.values():

        if (
            "matching_skill" in pair
            and "blocked_skill" in pair
        ):
            matching.append(
                pair["matching_skill"]
            )

            blocked.append(
                pair["blocked_skill"]
            )

    match_predictions, match_labels = predict(
        model,
        args.data,
        matching,
        config,
        args.device,
    )

    blocked_predictions, blocked_labels = predict(
        model,
        args.data,
        blocked,
        config,
        args.device,
    )

    pair_success = 0

    for (
        match_prediction,
        match_label,
        blocked_prediction,
    ) in zip(
        match_predictions,
        match_labels,
        blocked_predictions,
    ):

        if (
            match_prediction
            == match_label
            and blocked_prediction == 0
            and match_prediction
            != blocked_prediction
        ):
            pair_success += 1

    pair_accuracy = (
        pair_success
        / len(matching)
    )

    #
    # Summary
    #

    result = {
        "split":
            "test",

        "checkpoint_epoch":
            payload["epoch"],

        "normal_test_accuracy":
            normal_accuracy,

        "visual_test": {
            "samples":
                len(full_task),

            "normal_full_task_accuracy":
                full_normal_accuracy,

            "different_phase_image_accuracy":
                visual_cf_accuracy,

            "causal_drop":
                (
                    full_normal_accuracy
                    - visual_cf_accuracy
                ),
        },

        "language_test": {
            "same_image_pairs":
                len(matching),

            "matching_command_accuracy":
                accuracy(
                    match_predictions,
                    match_labels,
                ),

            "blocked_command_accuracy":
                accuracy(
                    blocked_predictions,
                    blocked_labels,
                ),

            "paired_command_switch_accuracy":
                pair_accuracy,
        },

        "interpretation": {
            "visual_test":
                (
                    "Same broad instruction; "
                    "image replaced with another "
                    "execution phase."
                ),

            "language_test":
                (
                    "Exactly the same image; "
                    "matching versus incompatible "
                    "instruction."
                ),
        },
    }

    output = (
        args.model.parent
        / "causal_test_results.json"
    )

    output.write_text(
        json.dumps(
            result,
            indent=2,
        )
        + "\n"
    )

    print()
    print("==============================")
    print("VLA CAUSAL TEST")
    print("==============================")

    print(
        json.dumps(
            result,
            indent=2,
        )
    )

    print()
    print(
        "Saved:",
        output,
    )


if __name__ == "__main__":
    main()