"""Multi-skill ACT policy for complete MISE table-setting demonstrations.

Inputs:
- overhead RGB
- wrist A RGB
- wrist B RGB
- 12 robot joint positions
- current registered task-step ID

Output:
- chunk of 12-dimensional joint targets for both SO-101 arms

This is the learned motor-policy component. The multimodal language planner is
implemented separately so that task-step IDs are not treated as language reasoning.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import torch
from torch import nn
from torch.nn import functional as F


@dataclass(frozen=True)
class FullTaskPolicyConfig:
    image_size: int = 128
    cameras: int = 3
    joints: int = 12
    chunk_size: int = 30

    # Seven physical task steps + padding/unknown index 0.
    task_steps: int = 8

    hidden_dim: int = 256
    latent_dim: int = 64
    heads: int = 8

    encoder_layers: int = 3
    decoder_layers: int = 3

    feature_grid: int = 4
    dropout: float = 0.0
    action_context: bool = False

    @property
    def state_dim(self):
        return (
            self.joints * 2 + 1
            if self.action_context
            else self.joints
        )

    def to_dict(self):
        return asdict(self)


class Attention(nn.Module):

    def __init__(self, dim: int, heads: int):
        super().__init__()

        if dim % heads != 0:
            raise ValueError("hidden_dim must be divisible by heads")

        self.heads = heads
        self.head_dim = dim // heads

        self.q = nn.Linear(dim, dim)
        self.k = nn.Linear(dim, dim)
        self.v = nn.Linear(dim, dim)

        self.out = nn.Linear(dim, dim)

    def forward(
        self,
        query,
        memory,
        padding_mask=None,
    ):
        batch, length, dim = query.shape

        q = (
            self.q(query)
            .reshape(
                batch,
                length,
                self.heads,
                self.head_dim,
            )
            .transpose(1, 2)
        )

        k = (
            self.k(memory)
            .reshape(
                batch,
                memory.shape[1],
                self.heads,
                self.head_dim,
            )
            .transpose(1, 2)
        )

        v = (
            self.v(memory)
            .reshape(
                batch,
                memory.shape[1],
                self.heads,
                self.head_dim,
            )
            .transpose(1, 2)
        )

        scores = (
            q @ k.transpose(-1, -2)
        ) / math.sqrt(self.head_dim)

        if padding_mask is not None:
            scores = scores.masked_fill(
                padding_mask[:, None, None, :],
                -1e4,
            )

        attention = scores.softmax(dim=-1)

        values = (
            attention @ v
        ).transpose(1, 2).reshape(
            batch,
            length,
            dim,
        )

        return self.out(values)


class EncoderBlock(nn.Module):

    def __init__(
        self,
        dim: int,
        heads: int,
        dropout: float,
    ):
        super().__init__()

        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)

        self.attention = Attention(
            dim,
            heads,
        )

        self.ff = nn.Sequential(
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(dim * 4, dim),
        )

    def forward(
        self,
        x,
        padding_mask=None,
    ):
        normalized = self.norm1(x)

        x = x + self.attention(
            normalized,
            normalized,
            padding_mask,
        )

        x = x + self.ff(
            self.norm2(x)
        )

        return x


class DecoderBlock(nn.Module):

    def __init__(
        self,
        dim: int,
        heads: int,
        dropout: float,
    ):
        super().__init__()

        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)
        self.norm3 = nn.LayerNorm(dim)

        self.self_attention = Attention(
            dim,
            heads,
        )

        self.cross_attention = Attention(
            dim,
            heads,
        )

        self.ff = nn.Sequential(
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(dim * 4, dim),
        )

    def forward(
        self,
        x,
        memory,
    ):
        normalized = self.norm1(x)

        x = x + self.self_attention(
            normalized,
            normalized,
        )

        x = x + self.cross_attention(
            self.norm2(x),
            memory,
        )

        x = x + self.ff(
            self.norm3(x)
        )

        return x


class FullTaskACT(nn.Module):

    def __init__(
        self,
        config: FullTaskPolicyConfig,
        *,
        pretrained_backbone: bool = True,
    ):
        super().__init__()

        self.config = config

        from torchvision.models import (
            ResNet18_Weights,
            resnet18,
        )

        weights = (
            ResNet18_Weights.IMAGENET1K_V1
            if pretrained_backbone
            else None
        )

        network = resnet18(
            weights=weights
        )

        self.backbone = nn.Sequential(
            *list(network.children())[:-2]
        )

        self.visual_projection = nn.Linear(
            512,
            config.hidden_dim,
        )

        self.state_projection = nn.Linear(
            config.state_dim,
            config.hidden_dim,
        )

        self.step_embedding = nn.Embedding(
            config.task_steps,
            config.hidden_dim,
        )

        self.latent_projection = nn.Linear(
            config.latent_dim,
            config.hidden_dim,
        )

        visual_tokens = (
            config.cameras
            * config.feature_grid
            * config.feature_grid
        )

        # state + step + latent + visual tokens
        memory_tokens = visual_tokens + 3

        self.position = nn.Parameter(
            torch.randn(
                1,
                memory_tokens,
                config.hidden_dim,
            )
            * 0.02
        )

        self.encoder = nn.ModuleList(
            EncoderBlock(
                config.hidden_dim,
                config.heads,
                config.dropout,
            )
            for _ in range(
                config.encoder_layers
            )
        )

        self.decoder = nn.ModuleList(
            DecoderBlock(
                config.hidden_dim,
                config.heads,
                config.dropout,
            )
            for _ in range(
                config.decoder_layers
            )
        )

        self.query = nn.Parameter(
            torch.randn(
                1,
                config.chunk_size,
                config.hidden_dim,
            )
            * 0.02
        )

        self.output = nn.Sequential(
            nn.LayerNorm(
                config.hidden_dim
            ),
            nn.Linear(
                config.hidden_dim,
                config.joints,
            ),
        )

        #
        # CVAE training posterior
        #

        self.posterior_cls = nn.Parameter(
            torch.zeros(
                1,
                1,
                config.hidden_dim,
            )
        )

        # CLS + state + step + actions
        self.posterior_position = nn.Parameter(
            torch.randn(
                1,
                config.chunk_size + 3,
                config.hidden_dim,
            )
            * 0.02
        )

        self.action_projection = nn.Linear(
            config.joints,
            config.hidden_dim,
        )

        self.posterior = nn.ModuleList(
            EncoderBlock(
                config.hidden_dim,
                config.heads,
                config.dropout,
            )
            for _ in range(2)
        )

        self.posterior_statistics = nn.Linear(
            config.hidden_dim,
            config.latent_dim * 2,
        )

    def visual_features(
        self,
        images,
    ):
        """

        images:
            [B, cameras, 3, H, W]

        """

        batch, cameras, channels, height, width = (
            images.shape
        )

        features = self.backbone(
            images.reshape(
                batch * cameras,
                channels,
                height,
                width,
            )
        )

        features = F.adaptive_avg_pool2d(
            features,
            self.config.feature_grid,
        )

        features = (
            features
            .flatten(2)
            .transpose(1, 2)
        )

        features = features.reshape(
            batch,
            -1,
            512,
        )

        return self.visual_projection(
            features
        )

    def _step_token(
        self,
        step_ids,
    ):
        step_ids = step_ids.long()

        step_ids = step_ids.clamp(
            min=0,
            max=self.config.task_steps - 1,
        )

        return self.step_embedding(
            step_ids
        )

    def decode(
        self,
        features,
        state,
        step_ids,
        latent,
    ):
        state_token = self.state_projection(
            state
        ).unsqueeze(1)

        step_token = self._step_token(
            step_ids
        ).unsqueeze(1)

        latent_token = self.latent_projection(
            latent
        ).unsqueeze(1)

        memory = torch.cat(
            (
                state_token,
                step_token,
                latent_token,
                features,
            ),
            dim=1,
        )

        memory = (
            memory
            + self.position[
                :,
                : memory.shape[1],
            ]
        )

        for block in self.encoder:
            memory = block(memory)

        query = self.query.expand(
            state.shape[0],
            -1,
            -1,
        )

        for block in self.decoder:
            query = block(
                query,
                memory,
            )

        return self.output(query)

    def forward(
        self,
        images,
        state,
        step_ids,
    ):
        """Deterministic inference using the zero latent prior."""

        latent = torch.zeros(
            state.shape[0],
            self.config.latent_dim,
            dtype=state.dtype,
            device=state.device,
        )

        features = self.visual_features(
            images
        )

        return self.decode(
            features,
            state,
            step_ids,
            latent,
        )

    def training_prediction(
        self,
        images,
        state,
        step_ids,
        actions,
        padding_mask,
    ):
        batch = state.shape[0]

        cls = self.posterior_cls.expand(
            batch,
            -1,
            -1,
        )

        state_token = self.state_projection(
            state
        ).unsqueeze(1)

        step_token = self._step_token(
            step_ids
        ).unsqueeze(1)

        action_tokens = self.action_projection(
            actions
        )

        tokens = torch.cat(
            (
                cls,
                state_token,
                step_token,
                action_tokens,
            ),
            dim=1,
        )

        tokens = (
            tokens
            + self.posterior_position[
                :,
                : tokens.shape[1],
            ]
        )

        prefix_mask = torch.zeros(
            batch,
            3,
            dtype=torch.bool,
            device=state.device,
        )

        mask = torch.cat(
            (
                prefix_mask,
                padding_mask,
            ),
            dim=1,
        )

        for block in self.posterior:
            tokens = block(
                tokens,
                mask,
            )

        mean, log_variance = (
            self.posterior_statistics(
                tokens[:, 0]
            ).chunk(
                2,
                dim=-1,
            )
        )

        log_variance = log_variance.clamp(
            -10,
            10,
        )

        latent = (
            mean
            + torch.exp(
                0.5 * log_variance
            )
            * torch.randn_like(mean)
        )

        features = self.visual_features(
            images
        )

        prediction = self.decode(
            features,
            state,
            step_ids,
            latent,
        )

        kl = (
            -0.5
            * (
                1
                + log_variance
                - mean.square()
                - log_variance.exp()
            )
        ).sum(
            dim=-1
        ).mean()

        return prediction, kl