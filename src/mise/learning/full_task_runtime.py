"""Runtime inference for learned full-task ACT policies."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from .full_task_model import (
    FullTaskACT,
    FullTaskPolicyConfig,
)
from .preprocessing import (
    contextual_state,
    denormalize_actions,
    normalize_state,
    preprocess_images,
)


class TorchFullTaskPolicy:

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

        self.config = FullTaskPolicyConfig(
            **payload["config"]
        )

        self.statistics = payload[
            "statistics"
        ]

        self.action_context = bool(
            self.config.action_context
        )

        self.model = FullTaskACT(
            self.config,
            pretrained_backbone=False,
        )

        self.model.load_state_dict(
            payload["model"]
        )

        self.model.to(
            device
        ).eval()

    @torch.inference_mode()
    def predict_chunk(
        self,
        observation,
        step_id: int,
        *,
        previous_action=None,
        elapsed_phase_s=None,
    ):

        if not 1 <= int(step_id) <= 6:
            raise ValueError(
                f"Execution phase must be 1..6, got {step_id}"
            )

        images = preprocess_images(
            (
                observation.top,
                observation.wrist_a,
                observation.wrist_b,
            ),
            self.config.image_size,
        )

        if self.action_context:

            if previous_action is None:
                raise ValueError(
                    "ACT V2 requires previous_action"
                )

            if elapsed_phase_s is None:
                raise ValueError(
                    "ACT V2 requires elapsed_phase_s"
                )

            state = contextual_state(
                observation.joint_positions,
                self.statistics,
                previous_action,
                elapsed_phase_s,
            )

        else:

            state = normalize_state(
                observation.joint_positions,
                self.statistics,
            )

        images_tensor = torch.from_numpy(
            images[None]
        ).to(
            self.device,
            non_blocking=True,
        )

        state_tensor = torch.from_numpy(
            state[None]
        ).to(
            self.device,
            non_blocking=True,
        )

        phase_tensor = torch.tensor(
            [step_id],
            dtype=torch.long,
            device=self.device,
        )

        with torch.amp.autocast(
            device_type="cuda",
            dtype=torch.bfloat16,
            enabled=self.device.startswith(
                "cuda"
            ),
        ):
            output = self.model(
                images_tensor,
                state_tensor,
                phase_tensor,
            )

        actions = (
            output[0]
            .float()
            .cpu()
            .numpy()
        )

        return denormalize_actions(
            actions,
            self.statistics,
        )