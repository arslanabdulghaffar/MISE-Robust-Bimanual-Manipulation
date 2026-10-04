"""Seal all 25 already selected future scientific fits before any test access."""
from pathlib import Path
import argparse
from mise.learning.reviewer_round2_d_models import REGISTRY_PATH, model_authority, seal_model_selection_registry


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    a = p.parse_args(argv)
    permit = model_authority("training", mode="scientific", protocol=a.protocol,
                              output=REGISTRY_PATH, population="d1")
    seal_model_selection_registry(permit)


if __name__ == "__main__":
    main()
