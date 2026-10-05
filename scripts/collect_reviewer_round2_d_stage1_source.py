"""Versioned parent/worker authority entrypoint; frozen collection unchanged."""
import argparse
from mise.reviewer_round2_d_stage1_bridge import load_frozen_module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("scientific",), required=True)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    # Frozen run's first action is the routed exact Stage 1 authorization.
    # Imports here instantiate no native environment or learned model.
    load_frozen_module("collect_reviewer_round2_d1").run(args)


if __name__ == "__main__":
    main()
