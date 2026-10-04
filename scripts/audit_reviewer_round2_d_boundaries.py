"""Reconstruct the approved existing-log boundary example, without inference."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import authorize, write_new, ROOT, BASE
from mise.reviewer_round2_d_analysis import reconstruct_boundary_audit, require

SOURCE = "artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    authority = authorize("analysis", mode="commissioning", protocol=args.protocol, output=args.output)
    committed = subprocess.check_output(["git", "show", f"{BASE}:{SOURCE}"], cwd=ROOT)
    require((ROOT / SOURCE).read_bytes() == committed, "Immutable historical boundary source changed")
    report = reconstruct_boundary_audit(json.loads(committed))
    report.update(source=SOURCE, source_sha256=hashlib.sha256(committed).hexdigest(),
                  protocol_sha256=authority["protocol_sha256"], no_new_scientific_analysis=True)
    write_new(args.output, report)


if __name__ == "__main__":
    main()
