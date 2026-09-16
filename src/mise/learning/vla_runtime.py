"""Runtime inference for the learned MISE vision-language skill selector."""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from .vla_planner import (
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


class TorchVLAPlanner:

    def __init__(
        self,
        checkpoint: str | Path,
        *,
        device: str = "cuda",
    ):
        self.device = device

        payload = torch.load(
            checkpoint,
            map_location="cpu",
            weights_only=True,
        )

        self.config = VLAPlannerConfig(
            **payload["config"]
        )

        self.model = VLAPlanner(
            self.config,
            pretrained_backbone=False,
        )

        self.model.load_state_dict(
            payload["model"]
        )

        self.model.to(
            device
        ).eval()

        self.checkpoint_epoch = payload.get(
            "epoch"
        )

    def _image(self, image):

        image = Image.fromarray(
            np.asarray(
                image,
                dtype=np.uint8,
            )
        )

        image = image.resize(
            (
                self.config.image_size,
                self.config.image_size,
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

        return image

    @torch.inference_mode()
    def predict(
        self,
        image,
        command: str,
    ):

        image = self._image(
            image
        )

        token_ids, token_mask = tokenize(
            command
        )

        image_tensor = torch.from_numpy(
            image[None]
        ).to(
            self.device,
            non_blocking=True,
        )

        token_tensor = torch.tensor(
            [token_ids],
            dtype=torch.long,
            device=self.device,
        )

        mask_tensor = torch.tensor(
            [token_mask],
            dtype=torch.float32,
            device=self.device,
        )

        began = time.perf_counter()

        with torch.amp.autocast(
            device_type="cuda",
            dtype=torch.bfloat16,
            enabled=self.device.startswith(
                "cuda"
            ),
        ):

            logits = self.model(
                image_tensor,
                token_tensor,
                mask_tensor,
            )

        latency_ms = (
            time.perf_counter()
            - began
        ) * 1000.0

        probabilities = torch.softmax(
            logits.float(),
            dim=-1,
        )[0]

        phase = int(
            probabilities.argmax().item()
        )

        confidence = float(
            probabilities[
                phase
            ].item()
        )

        return {
            "phase":
                phase,

            "confidence":
                confidence,

            "latency_ms":
                latency_ms,

            "command":
                command,
        }