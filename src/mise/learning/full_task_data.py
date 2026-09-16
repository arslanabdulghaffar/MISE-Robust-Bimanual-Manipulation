"""Dataset loader for full-table expert demonstrations."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from .preprocessing import CAMERA_KEYS, preprocess_images


STEP_TEXT = {
    1: "Open the drawer with arm A while arm B places the mug in the upper-right.",
    2: "Place the plate in the center with arm A.",
    3: "Retrieve the spoon from the drawer with arm A.",
    4: "Pass the spoon from arm A to arm B.",
    5: "Place the spoon on the right with arm B.",
    6: "Place the fork on the left with arm A.",
}


def read_records(directory: Path):
    manifest = json.loads((directory / "manifest.json").read_text())

    records = []

    for spec in manifest["episodes"]:
        episode_id = spec["episode_id"]

        metadata_path = directory / "episodes" / f"{episode_id}.json"
        data_path = directory / "episodes" / f"{episode_id}.npz"

        # Collection may still be running.
        if not metadata_path.exists() or not data_path.exists():
            continue

        metadata = json.loads(metadata_path.read_text())

        if metadata.get("success") is True:
            records.append(
                {
                    **spec,
                    "path": data_path,
                    "metadata": metadata,
                }
            )

    return manifest, records


def load_episode(path: Path):
    with np.load(path, allow_pickle=False) as bundle:
        data = {key: bundle[key] for key in bundle.files}

    required = [
        "observation.images.top",
        "observation.images.wrist_a",
        "observation.images.wrist_b",
        "observation.state",
        "action",
        "observation_action_indices",
        "task.step_id",
    ]

    for key in required:
        if key not in data:
            raise ValueError(f"{path}: missing {key}")

    return data


def training_statistics(records):
    states = []
    actions = []

    for record in records:
        if record["split"] != "train":
            continue

        episode = load_episode(record["path"])

        states.append(
            episode["observation.state"].astype(np.float32)
        )

        actions.append(
            episode["action"].astype(np.float32)
        )

    if not states:
        raise ValueError("No successful training episodes available.")

    state = np.concatenate(states)
    action = np.concatenate(actions)

    return {
        "state_mean": state.mean(0),
        "state_std": np.maximum(state.std(0), 0.05),
        "action_mean": action.mean(0),
        "action_std": np.maximum(action.std(0), 0.05),
    }


class FullTaskDataset(Dataset):

    def __init__(
        self,
        records,
        statistics,
        *,
        split: str,
        image_size: int = 128,
        chunk_size: int = 30,
    ):
        self.samples = []
        self.episodes = []

        self.chunk_size = chunk_size

        for record in records:

            if record["split"] != split:
                continue

            raw = load_episode(record["path"])

            state = (
                raw["observation.state"].astype(np.float32)
                - statistics["state_mean"]
            ) / statistics["state_std"]

            actions = (
                raw["action"].astype(np.float32)
                - statistics["action_mean"]
            ) / statistics["action_std"]

            images = np.stack(
                [
                    preprocess_images(
                        [
                            raw[key][i]
                            for key in CAMERA_KEYS
                        ],
                        image_size,
                    )
                    for i in range(len(state))
                ]
            )

            episode = {
                "images": torch.from_numpy(images),
                "state": torch.from_numpy(state),
                "actions": torch.from_numpy(actions),
                "indices": raw["observation_action_indices"],
                "step_ids": raw["task.step_id"],
            }

            episode_index = len(self.episodes)

            self.episodes.append(episode)

            for frame in range(len(state)):
                self.samples.append(
                    (episode_index, frame)
                )

        if not self.samples:
            raise ValueError(
                f"No successful {split} observations available."
            )

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        episode_index, frame = self.samples[index]

        episode = self.episodes[episode_index]

        start = int(
            episode["indices"][frame]
        )

        action_indices = torch.arange(
            start,
            start + self.chunk_size,
        )

        padding = (
            action_indices
            >= len(episode["actions"])
        )

        action_indices = action_indices.clamp(
            max=len(episode["actions"]) - 1
        )

        target = episode["actions"][
            action_indices
        ]

        step_id = int(
            episode["step_ids"][frame]
        )

        return (
            episode["images"][frame],
            episode["state"][frame],
            target,
            padding,
            step_id,
        )