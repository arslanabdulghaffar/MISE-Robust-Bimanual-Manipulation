"""Export the validated MISE VLA planner to OpenVINO and verify numerical parity."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import openvino as ov
import torch
from PIL import Image

from mise.learning.vla_planner import (
    VLAPlanner,
    VLAPlannerConfig,
    tokenize,
)


RGB_MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32,
)[:, None, None]

RGB_STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32,
)[:, None, None]


def sha256(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def preprocess_image(
    path: Path,
    image_size: int,
):
    image = Image.open(
        path
    ).convert(
        "RGB"
    )

    image = image.resize(
        (
            image_size,
            image_size,
        ),
        Image.Resampling.BILINEAR,
    )

    image = np.asarray(
        image,
        dtype=np.float32,
    )

    image = (
        image.transpose(
            2,
            0,
            1,
        )
        / 255.0
    )

    return (
        image
        - RGB_MEAN
    ) / RGB_STD


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=Path(
            "artifacts/models/"
            "vla_planner_v1/"
            "checkpoint.pt"
        ),
    )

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
            "artifacts/models/"
            "vla_planner_v1/"
            "openvino"
        ),
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=30,
    )

    parser.add_argument(
        "--max-logit-error",
        type=float,
        default=1e-3,
    )

    args = parser.parse_args()

    torch.set_num_threads(2)

    #
    # Load validated checkpoint
    #

    payload = torch.load(
        args.checkpoint,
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

    model.eval()

    #
    # OpenVINO conversion
    #

    example_image = torch.zeros(
        1,
        3,
        config.image_size,
        config.image_size,
        dtype=torch.float32,
    )

    example_tokens = torch.zeros(
        1,
        config.max_tokens,
        dtype=torch.long,
    )

    example_mask = torch.ones(
        1,
        config.max_tokens,
        dtype=torch.float32,
    )

    print(
        "Converting VLA planner...",
        flush=True,
    )

    began = time.monotonic()

    converted = ov.convert_model(
        model,
        example_input=(
            example_image,
            example_tokens,
            example_mask,
        ),
    )

    conversion_seconds = (
        time.monotonic()
        - began
    )

    converted.inputs[
        0
    ].get_tensor().set_names(
        {"image"}
    )

    converted.inputs[
        1
    ].get_tensor().set_names(
        {"token_ids"}
    )

    converted.inputs[
        2
    ].get_tensor().set_names(
        {"token_mask"}
    )

    converted.outputs[
        0
    ].get_tensor().set_names(
        {"logits"}
    )

    args.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_xml = (
        args.output
        / "vla_planner.xml"
    )

    ov.save_model(
        converted,
        str(model_xml),
        compress_to_fp16=False,
    )

    #
    # Compile CPU reference
    #

    core = ov.Core()

    began = time.monotonic()

    compiled = core.compile_model(
        str(model_xml),
        "CPU",
        {
            "PERFORMANCE_HINT":
                "LATENCY",

            "INFERENCE_PRECISION_HINT":
                "f32",

            "INFERENCE_NUM_THREADS":
                2,
        },
    )

    compilation_seconds = (
        time.monotonic()
        - began
    )

    #
    # Use held-out TEST records only
    #

    records = []

    with (
        args.data
        / "records.jsonl"
    ).open(
        encoding="utf-8"
    ) as handle:

        for line in handle:

            row = json.loads(
                line
            )

            if row["split"] == "test":
                records.append(
                    row
                )

    if not records:
        raise RuntimeError(
            "No held-out test records."
        )

    indices = np.linspace(
        0,
        len(records) - 1,
        min(
            args.samples,
            len(records),
        ),
        dtype=int,
    )

    results = []

    openvino_correct = 0
    torch_correct = 0

    for index in indices:

        row = records[
            int(index)
        ]

        image = preprocess_image(
            args.data
            / row["image"],
            config.image_size,
        )

        token_ids, token_mask = tokenize(
            row["command"]
        )

        image_batch = image[
            None
        ].astype(
            np.float32
        )

        tokens_batch = np.asarray(
            [token_ids],
            dtype=np.int64,
        )

        mask_batch = np.asarray(
            [token_mask],
            dtype=np.float32,
        )

        #
        # Torch reference
        #

        with torch.inference_mode():

            torch_logits = model(
                torch.from_numpy(
                    image_batch
                ),
                torch.from_numpy(
                    tokens_batch
                ),
                torch.from_numpy(
                    mask_batch
                ),
            ).numpy()

        #
        # OpenVINO warmup
        #

        inputs = {
            "image":
                image_batch,

            "token_ids":
                tokens_batch,

            "token_mask":
                mask_batch,
        }

        compiled(
            inputs
        )

        began = time.perf_counter()

        ov_logits = compiled(
            inputs
        )[
            compiled.output(0)
        ]

        latency_ms = (
            time.perf_counter()
            - began
        ) * 1000.0

        difference = np.abs(
            ov_logits
            - torch_logits
        )

        torch_prediction = int(
            torch_logits.argmax(
                axis=-1
            )[0]
        )

        ov_prediction = int(
            ov_logits.argmax(
                axis=-1
            )[0]
        )

        target = int(
            row["label"]
        )

        torch_correct += int(
            torch_prediction
            == target
        )

        openvino_correct += int(
            ov_prediction
            == target
        )

        results.append(
            {
                "record":
                    int(index),

                "target":
                    target,

                "torch_prediction":
                    torch_prediction,

                "openvino_prediction":
                    ov_prediction,

                "max_absolute_logit_error":
                    float(
                        difference.max()
                    ),

                "mean_absolute_logit_error":
                    float(
                        difference.mean()
                    ),

                "warm_inference_ms":
                    latency_ms,
            }
        )

    maximum_error = max(
        row[
            "max_absolute_logit_error"
        ]
        for row in results
    )

    prediction_parity = all(
        row["torch_prediction"]
        == row[
            "openvino_prediction"
        ]
        for row in results
    )

    report = {
        "schema_version":
            "mise.vla-openvino.v1",

        "source_checkpoint_sha256":
            sha256(
                args.checkpoint
            ),

        "config":
            config.to_dict(),

        "checkpoint_epoch":
            payload.get(
                "epoch"
            ),

        "device":
            "CPU",

        "precision":
            "FP32",

        "host":
            platform.node(),

        "processor":
            platform.processor(),

        "openvino_version":
            ov.__version__,

        "torch_version":
            str(
                torch.__version__
            ),

        "conversion_seconds":
            conversion_seconds,

        "compilation_seconds":
            compilation_seconds,

        "held_out_samples":
            len(results),

        "torch_accuracy":
            torch_correct
            / len(results),

        "openvino_accuracy":
            openvino_correct
            / len(results),

        "prediction_parity":
            prediction_parity,

        "max_absolute_logit_error":
            maximum_error,

        "acceptance_max_logit_error":
            args.max_logit_error,

        "numerical_parity_passed":
            (
                maximum_error
                <= args.max_logit_error
                and prediction_parity
            ),

        "warm_p50_ms":
            float(
                np.median(
                    [
                        row[
                            "warm_inference_ms"
                        ]
                        for row
                        in results
                    ]
                )
            ),

        "warm_p95_ms":
            float(
                np.percentile(
                    [
                        row[
                            "warm_inference_ms"
                        ]
                        for row
                        in results
                    ],
                    95,
                )
            ),

        "files_sha256": {
            "vla_planner.xml":
                sha256(
                    args.output
                    / "vla_planner.xml"
                ),

            "vla_planner.bin":
                sha256(
                    args.output
                    / "vla_planner.bin"
                ),
        },

        "per_sample":
            results,
    }

    (
        args.output
        / "model_manifest.json"
    ).write_text(
        json.dumps(
            report,
            indent=2,
        )
        + "\n"
    )

    printable = {
        key: value
        for key, value
        in report.items()
        if key != "per_sample"
    }

    print()
    print("==============================")
    print("OPENVINO VLA EXPORT")
    print("==============================")

    print(
        json.dumps(
            printable,
            indent=2,
        )
    )

    if not report[
        "numerical_parity_passed"
    ]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()