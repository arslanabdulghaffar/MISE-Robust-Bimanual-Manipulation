"""Guarded five-factor boundary response inference, never outcome analysis."""
from pathlib import Path
import argparse
from mise.learning.reviewer_round2_d_models import model_authority, infer_boundary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    p.add_argument("--mode", choices=("commissioning", "scientific"), required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--checkpoint-sha256", required=True)
    p.add_argument("--original", action="store_true")
    p.add_argument("--device", default="cuda")
    a = p.parse_args(argv)
    permit = model_authority("inference", mode=a.mode, protocol=a.protocol, output=a.output, population="d1")
    infer_boundary(permit, a.manifest, a.checkpoint, a.checkpoint_sha256, device=a.device, original=a.original)


if __name__ == "__main__":
    main()
