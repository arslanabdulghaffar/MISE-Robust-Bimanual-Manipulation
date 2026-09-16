"""Compact learned vision-language planner for MISE."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re

import torch
from torch import nn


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


_vocab_words = sorted(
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

for token in _vocab_words:
    VOCAB[token] = len(
        VOCAB
    )


MAX_TOKENS = 24


def tokenize(
    text: str,
    *,
    max_tokens: int = MAX_TOKENS,
):
    ids = [
        VOCAB.get(
            token,
            VOCAB["<unk>"],
        )
        for token in words(text)
    ][:max_tokens]

    length = len(ids)

    ids += [
        VOCAB["<pad>"]
    ] * (
        max_tokens
        - len(ids)
    )

    mask = [
        1.0
    ] * length + [
        0.0
    ] * (
        max_tokens
        - length
    )

    return ids, mask


@dataclass(frozen=True)
class VLAPlannerConfig:
    image_size: int = 128
    text_dim: int = 96
    visual_dim: int = 256
    hidden_dim: int = 256
    classes: int = 7
    max_tokens: int = MAX_TOKENS

    def to_dict(self):
        return asdict(self)


class VLAPlanner(nn.Module):

    def __init__(
        self,
        config: VLAPlannerConfig,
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

        self.visual_backbone = (
            nn.Sequential(
                *list(
                    network.children()
                )[:-1]
            )
        )

        self.visual_projection = nn.Sequential(
            nn.Linear(
                512,
                config.visual_dim,
            ),
            nn.GELU(),
            nn.LayerNorm(
                config.visual_dim
            ),
        )

        self.text_embedding = nn.Embedding(
            len(VOCAB),
            config.text_dim,
            padding_idx=VOCAB["<pad>"],
        )

        self.text_projection = nn.Sequential(
            nn.Linear(
                config.text_dim,
                config.text_dim,
            ),
            nn.GELU(),
            nn.LayerNorm(
                config.text_dim
            ),
        )

        self.fusion = nn.Sequential(
            nn.Linear(
                config.visual_dim
                + config.text_dim,
                config.hidden_dim,
            ),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.LayerNorm(
                config.hidden_dim
            ),
            nn.Linear(
                config.hidden_dim,
                config.classes,
            ),
        )

    def encode_text(
        self,
        token_ids,
        token_mask,
    ):
        embedded = self.text_embedding(
            token_ids
        )

        mask = token_mask.unsqueeze(-1)

        pooled = (
            embedded * mask
        ).sum(dim=1) / (
            mask.sum(dim=1)
            .clamp_min(1.0)
        )

        return self.text_projection(
            pooled
        )

    def forward(
        self,
        image,
        token_ids,
        token_mask,
    ):
        visual = self.visual_backbone(
            image
        ).flatten(1)

        visual = (
            self.visual_projection(
                visual
            )
        )

        text = self.encode_text(
            token_ids,
            token_mask,
        )

        fused = torch.cat(
            (
                visual,
                text,
            ),
            dim=-1,
        )

        return self.fusion(
            fused
        )