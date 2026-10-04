"""Account for each D source/branch without inventing missing outcomes."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import authorize, write_new, sha256, repo_path, COMMISSION_ROOT
from mise.reviewer_round2_d_analysis import reconcile_records, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--mode", required=True, choices=("commissioning", "scientific"))
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    authority = authorize("analysis", mode=args.mode, protocol=args.protocol, output=args.output)
    path = repo_path(args.manifest)
    if args.mode == "commissioning" and not path.is_relative_to(COMMISSION_ROOT):
        raise PermissionError("Commissioning reconciliation input must be isolated")
    manifest = json.loads(path.read_text())
    require(manifest.get("purpose") == authority["purpose"], "Manifest purpose mismatch")
    require(manifest.get("schema") == "mise.D.boundary.records.v1", "Unknown boundary records schema")
    population = authority["document"]["commissioning_seeds"]["collection"] if args.mode == "commissioning" else sum(authority["document"]["population"]["d1"]["splits"].values(), [])
    # Reconciliation is lifecycle/truth accounting, never recognition statistics.
    report = reconcile_records(manifest["records"], population)
    report.update(schema="mise.D.reconciliation.v1", purpose=authority["purpose"],
                  protocol_sha256=authority["protocol_sha256"], input_sha256=sha256(path),
                  scientific_outcome_analysis=False)
    write_new(args.output, report)


if __name__ == "__main__":
    main()
