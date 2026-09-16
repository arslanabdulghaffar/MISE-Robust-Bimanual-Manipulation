"""Standalone Intel/OpenVINO benchmark for the frozen MISE VLA planner."""

from __future__ import annotations

import hashlib
import json
import platform
import re
import time
from pathlib import Path

import numpy as np
import openvino as ov
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]

MODEL_XML = (
    ROOT
    / "artifacts"
    / "models"
    / "vla_planner_v1"
    / "openvino"
    / "vla_planner.xml"
)

DATA_ROOT = (
    ROOT
    / "data"
    / "vla_planner_v1"
)

OUTPUT = (
    ROOT
    / "artifacts"
    / "eval"
    / "intel_vla_openvino_benchmark.json"
)


COMMANDS = [
    "Set the table.",
    "Please set the table.",
    "Prepare the table setting.",
    "Arrange the table for one person.",
    "Complete the table setting.",

    "Open the drawer with arm A while arm B places the mug in the upper-right.",
    "Open the drawer and place the mug in the upper-right at the same time.",
    "Use arm A for the drawer while arm B moves the mug to the upper-right.",

    "Place the plate in the center with arm A.",
    "Move the plate to the center using arm A.",
    "Put the plate at the center of the table with arm A.",

    "Retrieve the spoon from the drawer with arm A.",
    "Pick up the spoon from the drawer using arm A.",
    "Use arm A to take the spoon out of the drawer.",

    "Pass the spoon from arm A to arm B.",
    "Hand the spoon from arm A to arm B.",
    "Transfer the spoon from arm A to arm B.",

    "Place the spoon on the right with arm B.",
    "Use arm B to put the spoon on the right.",
    "Move the spoon to the right side using arm B.",

    "Place the fork on the left with arm A.",
    "Use arm A to put the fork on the left.",
    "Move the fork to the left side using arm A.",
]


def words(text: str):
    return re.findall(
        r"[a-z0-9]+(?:-[a-z0-9]+)?",
        text.lower(),
    )


vocab_words = sorted(
    {
        token
        for command in COMMANDS
        for token in words(command)
    }
)

VOCAB = {
    "<pad>": 0,
    "<unk>": 1,
}

for token in vocab_words:
    VOCAB[token] = len(VOCAB)


MAX_TOKENS = 24


def tokenize(text: str):
    ids = [
        VOCAB.get(
            token,
            VOCAB["<unk>"],
        )
        for token in words(text)
    ][:MAX_TOKENS]

    length = len(ids)

    ids += [
        VOCAB["<pad>"]
    ] * (
        MAX_TOKENS - length
    )

    mask = (
        [1.0] * length
        + [0.0] * (
            MAX_TOKENS - length
        )
    )

    return ids, mask


MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32,
)[:, None, None]

STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32,
)[:, None, None]


def sha256(path: Path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def preprocess(path: Path):
    image = Image.open(
        path
    ).convert("RGB")

    image = image.resize(
        (128, 128),
        Image.Resampling.BILINEAR,
    )

    image = np.asarray(
        image,
        dtype=np.float32,
    )

    image = (
        image.transpose(2, 0, 1)
        / 255.0
    )

    image = (
        image - MEAN
    ) / STD

    return image[None].astype(
        np.float32
    )


def load_test_records():
    records = []

    with (
        DATA_ROOT
        / "records.jsonl"
    ).open(
        encoding="utf-8"
    ) as handle:

        for line in handle:
            row = json.loads(line)

            if row["split"] == "test":
                records.append(row)

    return records


def resolved_property(compiled, name):
    try:
        value = compiled.get_property(name)

        if isinstance(value, (list, tuple)):
            return [
                str(v)
                for v in value
            ]

        return str(value)

    except Exception:
        return None


def benchmark_device(
    core,
    device,
    records,
):
    print()
    print(
        "=============================="
    )
    print(
        "BENCHMARKING",
        device
    )
    print(
        "=============================="
    )

    model = core.read_model(
        str(MODEL_XML)
    )

    #
    # Freeze all exported dynamic dimensions.
    #
    model.reshape(
        {
            "image":
                [1, 3, 128, 128],

            "token_ids":
                [1, 24],

            "token_mask":
                [1, 24],
        }
    )

    config = {
        "PERFORMANCE_HINT":
            "LATENCY",
    }

    if device == "CPU":
        config[
            "INFERENCE_NUM_THREADS"
        ] = 2

    compile_start = time.perf_counter()

    compiled = core.compile_model(
        model,
        device,
        config,
    )

    compile_seconds = (
        time.perf_counter()
        - compile_start
    )

    #
    # Accuracy on 50 deterministic held-out
    # samples spanning the entire test split.
    #
    indices = np.linspace(
        0,
        len(records) - 1,
        min(50, len(records)),
        dtype=int,
    )

    prepared = []
    correct = 0

    for index in indices:
        row = records[int(index)]

        ids, mask = tokenize(
            row["command"]
        )

        inputs = {
            "image":
                preprocess(
                    DATA_ROOT
                    / row["image"]
                ),

            "token_ids":
                np.asarray(
                    [ids],
                    dtype=np.int64,
                ),

            "token_mask":
                np.asarray(
                    [mask],
                    dtype=np.float32,
                ),
        }

        output = compiled(
            inputs
        )[
            compiled.output(0)
        ]

        prediction = int(
            np.asarray(output)
            .argmax(axis=-1)[0]
        )

        correct += int(
            prediction
            == int(row["label"])
        )

        prepared.append(inputs)

    #
    # Warmup + repeated single-stream latency.
    #
    benchmark_input = prepared[0]

    warmup = 30
    iterations = 300

    for _ in range(warmup):
        compiled(
            benchmark_input
        )

    latencies = []

    total_start = time.perf_counter()

    for _ in range(iterations):
        start = time.perf_counter()

        compiled(
            benchmark_input
        )

        latencies.append(
            (
                time.perf_counter()
                - start
            )
            * 1000.0
        )

    total_seconds = (
        time.perf_counter()
        - total_start
    )

    result = {
        "device_requested":
            device,

        "full_device_name":
            core.get_property(
                device,
                "FULL_DEVICE_NAME",
            ),

        "compile_seconds":
            compile_seconds,

        "execution_devices":
            resolved_property(
                compiled,
                "EXECUTION_DEVICES",
            ),

        "inference_precision_hint":
            resolved_property(
                compiled,
                "INFERENCE_PRECISION_HINT",
            ),

        "performance_hint":
            resolved_property(
                compiled,
                "PERFORMANCE_HINT",
            ),

        "held_out_samples":
            len(indices),

        "held_out_accuracy":
            correct / len(indices),

        "warmup_iterations":
            warmup,

        "benchmark_iterations":
            iterations,

        "latency_mean_ms":
            float(
                np.mean(latencies)
            ),

        "latency_p50_ms":
            float(
                np.percentile(
                    latencies,
                    50,
                )
            ),

        "latency_p95_ms":
            float(
                np.percentile(
                    latencies,
                    95,
                )
            ),

        "latency_min_ms":
            float(
                np.min(latencies)
            ),

        "single_stream_fps":
            float(
                iterations
                / total_seconds
            ),
    }

    print(
        json.dumps(
            result,
            indent=2,
        )
    )

    return result


def main():
    if not MODEL_XML.exists():
        raise FileNotFoundError(
            MODEL_XML
        )

    core = ov.Core()

    print(
        "OpenVINO:",
        ov.__version__
    )

    print(
        "Platform:",
        platform.platform()
    )

    print(
        "Available devices:",
        core.available_devices
    )

    print(
        "Vocabulary size:",
        len(VOCAB)
    )

    if len(VOCAB) != 53:
        raise RuntimeError(
            "Tokenizer vocabulary mismatch."
        )

    for device in core.available_devices:
        try:
            print(
                device,
                ":",
                core.get_property(
                    device,
                    "FULL_DEVICE_NAME",
                ),
            )
        except Exception:
            pass

    records = load_test_records()

    print(
        "Held-out test records:",
        len(records)
    )

    results = []

    for device in (
        "CPU",
        "GPU",
        "NPU",
    ):
        if device not in core.available_devices:
            continue

        try:
            results.append(
                benchmark_device(
                    core,
                    device,
                    records,
                )
            )

        except Exception as exc:
            print()
            print(
                device,
                "FAILED:",
                type(exc).__name__,
                str(exc),
            )

            results.append(
                {
                    "device_requested":
                        device,

                    "failed":
                        True,

                    "error":
                        (
                            f"{type(exc).__name__}: "
                            f"{exc}"
                        ),
                }
            )

    report = {
        "schema_version":
            "mise.intel-vla-openvino.v2",

        "created_on":
            platform.node(),

        "platform":
            platform.platform(),

        "openvino_version":
            ov.__version__,

        "available_devices":
            list(
                core.available_devices
            ),

        "model_xml_sha256":
            sha256(
                MODEL_XML
            ),

        "model_bin_sha256":
            sha256(
                MODEL_XML.with_suffix(
                    ".bin"
                )
            ),

        "test_records":
            len(records),

        "results":
            results,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT.write_text(
        json.dumps(
            report,
            indent=2,
        )
        + "\n"
    )

    print()
    print(
        "=============================="
    )
    print(
        "INTEL BENCHMARK COMPLETE"
    )
    print(
        "=============================="
    )
    print(
        "Saved:",
        OUTPUT
    )


if __name__ == "__main__":
    main()