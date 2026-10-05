"""Versioned null-response blinded export; live operation permit required."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_stage1_annotations_v2 import export_annotations


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authority", required=True)
    parser.add_argument("--observation-seal", required=True)
    parser.add_argument("--public-output", required=True)
    parser.add_argument("--private-output", required=True)
    args = parser.parse_args(argv)
    result = export_annotations(authority_path=args.authority, observation_seal=args.observation_seal,
                                public_output=args.public_output, private_output=args.private_output)
    print(json.dumps(result, sort_keys=True))
    return result


if __name__ == "__main__":
    main()
