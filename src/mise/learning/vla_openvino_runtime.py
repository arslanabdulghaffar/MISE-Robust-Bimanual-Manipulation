"""OpenVINO runtime for the validated MISE vision-language planner."""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import openvino as ov
from PIL import Image

from .vla_planner import tokenize
from .openvino_config import (
    compile_config,
    resolved_properties,
)


RGB_MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32,
)[:, None, None]

RGB_STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32,
)[:, None, None]


class OpenVINOVLAPlanner:

    def __init__(
        self,
        model_path: str | Path,
        *,
        device: str = "CPU",
        precision: str = "auto",
        threads: int = 2,
    ):
        self.model_path = Path(model_path)
        self.device = device

        self.core = ov.Core()

        model = self.core.read_model(
            str(self.model_path)
        )

        self.image_size = int(
            model.input("image").shape[-1]
        )

        config = compile_config(
            device,
            precision,
            threads,
        )

        self.compiled = self.core.compile_model(
            model,
            device,
            config,
        )

        self.properties = resolved_properties(
            self.compiled
        )

    def _preprocess_image(
        self,
        image,
    ):
        image = Image.fromarray(
            np.asarray(
                image,
                dtype=np.uint8,
            )
        ).convert("RGB")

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
            image.transpose(
                2,
                0,
                1,
            )
            / 255.0
        )

        image = (
            image - RGB_MEAN
        ) / RGB_STD

        return image[None].astype(
            np.float32
        )

    def predict(
        self,
        image,
        command: str,
    ):
        image = self._preprocess_image(
            image
        )

        token_ids, token_mask = tokenize(
            command
        )

        inputs = {
            "image":
                image,

            "token_ids":
                np.asarray(
                    [token_ids],
                    dtype=np.int64,
                ),

            "token_mask":
                np.asarray(
                    [token_mask],
                    dtype=np.float32,
                ),
        }

        began = time.perf_counter()

        result = self.compiled(
            inputs
        )

        latency_ms = (
            time.perf_counter()
            - began
        ) * 1000.0

        logits = np.asarray(
            result[
                self.compiled.output(0)
            ]
        )[0]

        logits = logits - logits.max()

        probabilities = np.exp(
            logits
        )

        probabilities /= probabilities.sum()

        phase = int(
            probabilities.argmax()
        )

        return {
            "phase":
                phase,

            "confidence":
                float(
                    probabilities[
                        phase
                    ]
                ),

            "latency_ms":
                latency_ms,

            "device":
                self.device,

            "execution_properties":
                self.properties,

            "command":
                command,
        }