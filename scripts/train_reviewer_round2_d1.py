"""Guarded D1 training; scientific flags must separately authorize real data."""
from pathlib import Path
import argparse
from mise.learning.reviewer_round2_d_models import CELLS, FIT_SEEDS, model_authority, load_boundary_manifest, train_records


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    p.add_argument("--mode", choices=("commissioning", "scientific"), required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--pretrained-weights", type=Path, required=True)
    p.add_argument("--cell", choices=CELLS, required=True)
    p.add_argument("--fit-seed", type=int, choices=FIT_SEEDS, required=True)
    p.add_argument("--device", default="cuda")
    a = p.parse_args(argv)
    permit = model_authority("training", mode=a.mode, protocol=a.protocol, output=a.output, population="d1")
    rows, binding = load_boundary_manifest(a.manifest, permit, training=True)
    train_records(permit, rows, cell=a.cell, fit_seed=a.fit_seed, pretrained=a.pretrained_weights, device=a.device, data_binding=binding)


if __name__ == "__main__":
    main()
