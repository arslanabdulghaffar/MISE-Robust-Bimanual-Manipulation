"""Build a causal multimodal planner dataset from frozen full-task demonstrations.

The dataset is designed so that neither language nor vision alone is sufficient:

1. Full-task command:
       same language + different visual progress -> different next phase

2. Phase-specific command:
       same scene + matching command -> execute requested phase
       same scene + incompatible command -> WAIT

No privileged simulator object state is used.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

from mise.learning.full_task_data import (
    load_episode,
    read_records,
)


FULL_COMMANDS = [
    "Set the table.",
    "Please set the table.",
    "Prepare the table setting.",
    "Arrange the table for one person.",
    "Complete the table setting.",
]


PHASE_COMMANDS = {
    1: [
        "Open the drawer with arm A while arm B places the mug in the upper-right.",
        "Open the drawer and place the mug in the upper-right at the same time.",
        "Use arm A for the drawer while arm B moves the mug to the upper-right.",
    ],

    2: [
        "Place the plate in the center with arm A.",
        "Move the plate to the center using arm A.",
        "Put the plate at the center of the table with arm A.",
    ],

    3: [
        "Retrieve the spoon from the drawer with arm A.",
        "Pick up the spoon from the drawer using arm A.",
        "Use arm A to take the spoon out of the drawer.",
    ],

    4: [
        "Pass the spoon from arm A to arm B.",
        "Hand the spoon from arm A to arm B.",
        "Transfer the spoon from arm A to arm B.",
    ],

    5: [
        "Place the spoon on the right with arm B.",
        "Use arm B to put the spoon on the right.",
        "Move the spoon to the right side using arm B.",
    ],

    6: [
        "Place the fork on the left with arm A.",
        "Use arm A to put the fork on the left.",
        "Move the fork to the left side using arm A.",
    ],
}


def save_image(
    image,
    destination: Path,
):
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    Image.fromarray(
        image.astype(np.uint8)
    ).save(
        destination,
        format="JPEG",
        quality=90,
        optimize=True,
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source",
        type=Path,
        default=Path(
            "data/full_task_v1"
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "data/vla_planner_v1"
        ),
    )

    parser.add_argument(
        "--stride",
        type=int,
        default=10,
        help=(
            "Sample one visual frame every N "
            "recorded observations."
        ),
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
    )

    args = parser.parse_args()

    if args.stride < 1:
        raise ValueError(
            "stride must be positive"
        )

    random.seed(
        args.seed
    )

    args.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    images_directory = (
        args.output
        / "images"
    )

    images_directory.mkdir(
        exist_ok=True,
    )

    _, records = read_records(
        args.source
    )

    output_records = []

    image_count = 0

    kind_counts = {}
    class_counts = {
        i: 0
        for i in range(7)
    }

    for record in records:

        raw = load_episode(
            record["path"]
        )

        top_images = raw[
            "observation.images.top"
        ]

        phases = raw[
            "task.step_id"
        ].astype(int)

        for frame in range(
            0,
            len(phases),
            args.stride,
        ):

            phase = int(
                phases[frame]
            )

            if phase not in PHASE_COMMANDS:
                continue

            image_name = (
                f"{record['split']}_"
                f"{record['seed']}_"
                f"{frame:05d}.jpg"
            )

            image_relative = (
                Path("images")
                / image_name
            )

            save_image(
                top_images[frame],
                args.output
                / image_relative,
            )

            image_count += 1

            rng = random.Random(
                (
                    int(record["seed"])
                    * 1000003
                    + frame
                    * 9176
                    + args.seed
                )
            )

            #
            # A. Broad task instruction.
            #
            # The image determines which phase
            # should happen next.
            #

            full_command = rng.choice(
                FULL_COMMANDS
            )

            output_records.append(
                {
                    "split":
                        record["split"],

                    "seed":
                        int(record["seed"]),

                    "frame":
                        frame,

                    "image":
                        str(image_relative),

                    "command":
                        full_command,

                    "label":
                        phase,

                    "kind":
                        "full_task",

                    "source_phase":
                        phase,
                }
            )

            #
            # B. Matching specific command.
            #
            # Image + language agree.
            #

            matching = rng.choice(
                PHASE_COMMANDS[
                    phase
                ]
            )

            output_records.append(
                {
                    "split":
                        record["split"],

                    "seed":
                        int(record["seed"]),

                    "frame":
                        frame,

                    "image":
                        str(image_relative),

                    "command":
                        matching,

                    "label":
                        phase,

                    "kind":
                        "matching_skill",

                    "source_phase":
                        phase,
                }
            )

            #
            # C. Incompatible command on exactly
            # the SAME image.
            #
            # Correct action is WAIT/blocked.
            #
            # This prevents the network from
            # ignoring the language.
            #

            alternatives = [
                p
                for p in range(1, 7)
                if p != phase
            ]

            requested_phase = rng.choice(
                alternatives
            )

            incompatible = rng.choice(
                PHASE_COMMANDS[
                    requested_phase
                ]
            )

            output_records.append(
                {
                    "split":
                        record["split"],

                    "seed":
                        int(record["seed"]),

                    "frame":
                        frame,

                    "image":
                        str(image_relative),

                    "command":
                        incompatible,

                    "label":
                        0,

                    "kind":
                        "blocked_skill",

                    "source_phase":
                        phase,

                    "requested_phase":
                        requested_phase,
                }
            )

    manifest = (
        args.output
        / "records.jsonl"
    )

    with manifest.open(
        "w",
        encoding="utf-8",
    ) as handle:

        for row in output_records:

            handle.write(
                json.dumps(
                    row,
                    sort_keys=True,
                )
                + "\n"
            )

            kind_counts[
                row["kind"]
            ] = (
                kind_counts.get(
                    row["kind"],
                    0,
                )
                + 1
            )

            class_counts[
                row["label"]
            ] += 1

    split_counts = {}

    for split in (
        "train",
        "validation",
        "test",
    ):

        split_counts[
            split
        ] = sum(
            row["split"] == split
            for row in output_records
        )

    metadata = {
        "schema_version":
            "mise.vla-planner.v1",

        "source_dataset":
            str(args.source),

        "image_count":
            image_count,

        "record_count":
            len(output_records),

        "stride":
            args.stride,

        "classes": {
            "0":
                "WAIT_OR_BLOCKED",

            "1":
                "drawer_and_mug_parallel",

            "2":
                "plate_center",

            "3":
                "retrieve_spoon",

            "4":
                "spoon_handoff",

            "5":
                "spoon_right",

            "6":
                "fork_left",
        },

        "split_counts":
            split_counts,

        "kind_counts":
            kind_counts,

        "class_counts":
            class_counts,

        "design": {
            "vision_required":
                (
                    "Full-task language is held "
                    "constant while visual task "
                    "progress changes the target."
                ),

            "language_required":
                (
                    "Identical scene images are "
                    "paired with matching and "
                    "incompatible commands."
                ),

            "privileged_state_used":
                False,
        },
    }

    (
        args.output
        / "metadata.json"
    ).write_text(
        json.dumps(
            metadata,
            indent=2,
        )
        + "\n"
    )

    print(
        json.dumps(
            metadata,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()