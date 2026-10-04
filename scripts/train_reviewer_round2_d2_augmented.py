"""D2 preserves historical corrected progress fitting except augmentation."""
from pathlib import Path
import argparse
from mise.learning.reviewer_round2_d_models import FIT_SEEDS, model_authority, load_d2_rows, train_records


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    p.add_argument("--mode", choices=("commissioning", "scientific"), required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--pretrained-weights", type=Path, required=True)
    p.add_argument("--fit-seed", type=int, choices=FIT_SEEDS, required=True)
    p.add_argument("--device", default="cuda")
    a = p.parse_args(argv)
    permit = model_authority("training", mode=a.mode, protocol=a.protocol, output=a.output, population="d2")
    rows, binding = load_d2_rows(a.manifest, permit)
    train_records(permit, rows, cell="D2_augmented", fit_seed=a.fit_seed, pretrained=a.pretrained_weights, device=a.device, data_binding=binding)


if __name__ == "__main__":
    main()
