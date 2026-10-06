"""Fresh read-only startup preflight, after execution-authority publication.

Run only as a dedicated preflight process. The reviewed implementation-only
guard is intentionally installed here and must never enter a simulator worker.
This script creates no source, checkpoint, annotation or scientific outcome.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from mise import reviewer_round2_d_stage1_final_test_execution_authority as authority
from mise import reviewer_round2_d_stage1_final_test_runtime as reviewed
from mise import reviewer_round2_d_stage1_ledger as ledger


def audit():
    reviewed.install_review_isolation()
    document = authority.read_execution_authority(require_committed=True, require_remote=True)
    from preflight_reviewer_round2_d_stage1_final_test_interface import audit as reviewed_audit
    prior = reviewed_audit(require_committed=True)
    head = prior["repository_head"]
    report = {"schema": authority.PREFLIGHT_SCHEMA, "status": authority.PREFLIGHT_STATUS,
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_repository_head": authority.BASE, "activation_repository_head": head,
        "repository_head": head, "remote_head": prior["remote_head"],
        "execution_authority": ledger.descriptor(ROOT / authority.AUTHORITY),
        "execution_source_sha256": document["execution_source_sha256"],
        "reviewed_interface_preflight": prior,
        "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED", "scientific_collection_started": False,
        "monitor_decision_placeholder_note": authority.SENTINEL_NOTE,
        **{key: 0 for key in authority.ZERO_COUNTERS}}
    authority.validate_preflight_document(report, document, report["execution_authority"])
    authority.require(authority.read_execution_authority(require_committed=True, require_remote=True) == document,
                      "Execution authority changed during live preflight")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdout-only", action="store_true")
    args = parser.parse_args(argv)
    if not args.stdout_only:
        authority.require(not os.path.lexists(ROOT / authority.PREFLIGHT), "Never overwrite immutable execution preflight")
    report = audit()
    if args.stdout_only:
        print(json.dumps(report, indent=2, sort_keys=True))
        return report
    binding = ledger.write_new(ROOT / authority.PREFLIGHT, report)
    print(json.dumps(binding, sort_keys=True))
    return binding


if __name__ == "__main__":
    main()
