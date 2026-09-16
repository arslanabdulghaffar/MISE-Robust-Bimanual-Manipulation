"""Full-task demonstrations with action/progress context for ACT V2."""

from __future__ import annotations

import numpy as np
import torch
from torch.utils.data import Dataset

from .full_task_data import (
    load_episode,
    read_records,
    training_statistics,
)
from .preprocessing import (
    CAMERA_KEYS,
    contextual_state,
    preprocess_images,
)


class FullTaskDataset(Dataset):
    """Full-task dataset with phase-local action context.

    State supplied to ACT V2:

        12 current joint positions
        12 previous commanded joint targets
         1 elapsed phase-time feature

    Total contextual state dimension = 25.
    """

    def __init__(
        self,
        records,
        statistics,
        *,
        split: str,
        image_size: int = 128,
        chunk_size: int = 30,
        action_context: bool = True,
    ):
        self.samples = []
        self.episodes = []

        self.chunk_size = chunk_size
        self.action_context = action_context

        for record in records:

            if record["split"] != split:
                continue

            raw = load_episode(
                record["path"]
            )

            joints = raw[
                "observation.state"
            ].astype(np.float32)

            actions_raw = raw[
                "action"
            ].astype(np.float32)

            action_indices = raw[
                "observation_action_indices"
            ].astype(np.int64)

            step_ids = raw[
                "task.step_id"
            ].astype(np.int64)

            timestamps = raw[
                "observation.timestamp"
            ].astype(np.float64)

            #
            # Find beginning of each contiguous execution phase.
            #

            phase_start_frame = np.zeros(
                len(step_ids),
                dtype=np.int64,
            )

            current_start = 0

            for i in range(len(step_ids)):

                if (
                    i == 0
                    or step_ids[i]
                    != step_ids[i - 1]
                ):
                    current_start = i

                phase_start_frame[i] = (
                    current_start
                )

            #
            # Build contextual robot state.
            #

            if action_context:

                states = []

                for i, action_index in enumerate(
                    action_indices
                ):

                    if action_index > 0:
                        previous_action = (
                            actions_raw[
                                action_index - 1
                            ]
                        )
                    else:
                        previous_action = (
                            joints[i]
                        )

                    start_frame = int(
                        phase_start_frame[i]
                    )

                    elapsed_phase_s = float(
                        timestamps[i]
                        - timestamps[
                            start_frame
                        ]
                    )

                    state = contextual_state(
                        joints[i],
                        statistics,
                        previous_action,
                        elapsed_phase_s,
                    )

                    states.append(
                        state
                    )

                states = np.stack(
                    states
                ).astype(np.float32)

            else:

                state_mean = np.asarray(
                    statistics[
                        "state_mean"
                    ],
                    dtype=np.float32,
                )

                state_std = np.asarray(
                    statistics[
                        "state_std"
                    ],
                    dtype=np.float32,
                )

                states = (
                    joints
                    - state_mean
                ) / state_std

            #
            # Normalize output actions.
            #

            action_mean = np.asarray(
                statistics[
                    "action_mean"
                ],
                dtype=np.float32,
            )

            action_std = np.asarray(
                statistics[
                    "action_std"
                ],
                dtype=np.float32,
            )

            actions = (
                actions_raw
                - action_mean
            ) / action_std

            #
            # RGB preprocessing
            #

            images = np.stack(
                [
                    preprocess_images(
                        [
                            raw[key][i]
                            for key
                            in CAMERA_KEYS
                        ],
                        image_size,
                    )
                    for i in range(
                        len(joints)
                    )
                ]
            )

            episode = {
                "images":
                    torch.from_numpy(
                        images
                    ),

                "state":
                    torch.from_numpy(
                        states
                    ),

                "actions":
                    torch.from_numpy(
                        actions
                    ),

                "indices":
                    action_indices,

                "step_ids":
                    step_ids,

                "record":
                    record,
            }

            episode_index = len(
                self.episodes
            )

            self.episodes.append(
                episode
            )

            self.samples.extend(
                (
                    episode_index,
                    frame,
                )
                for frame
                in range(
                    len(joints)
                )
            )

        if not self.samples:
            raise ValueError(
                f"No successful "
                f"{split} observations."
            )

    def __len__(self):
        return len(
            self.samples
        )

    def __getitem__(
        self,
        index,
    ):

        episode_index, frame = (
            self.samples[index]
        )

        episode = self.episodes[
            episode_index
        ]

        start = int(
            episode[
                "indices"
            ][frame]
        )

        indices = torch.arange(
            start,
            start + self.chunk_size,
        )

        padding = (
            indices
            >= len(
                episode[
                    "actions"
                ]
            )
        )

        indices = indices.clamp(
            max=(
                len(
                    episode[
                        "actions"
                    ]
                )
                - 1
            )
        )

        target = episode[
            "actions"
        ][indices]

        step_id = int(
            episode[
                "step_ids"
            ][frame]
        )

        return (
            episode[
                "images"
            ][frame],

            episode[
                "state"
            ][frame],

            target,

            padding,

            step_id,
        )