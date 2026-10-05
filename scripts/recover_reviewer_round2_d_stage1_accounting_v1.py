"""Fixed-source accounting recovery CLI; no collection/training/sealing dispatch."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from mise.reviewer_round2_d_stage1_authority import (
    ROOT, AUTHORITY, LEDGER, REVIEW_SHA256, descriptor, read_authority, sha256,
)
from mise.reviewer_round2_d_stage1_ledger import write_new, verify_descriptor, require

AMENDMENT = "eval/research/reviewer_round2_experiment_d_stage1_accounting_recovery_v1.yaml"
BEFORE = "artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_before_v1.json"
VERIFICATION = "artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_verification_v1.json"


def preservation_check(before, *, root=ROOT):
    """Check every original source and ledger file without changing any byte."""
    root = Path(root)
    for key in ("source_artifacts_before", "ledger_artifacts_before"):
        for item in before[key]:
            verify_descriptor(item, root=root)
    source = root / "data/reviewer_round2_experiment_d_v1/sources/source_14128"
    current = {str(p.relative_to(root)) for p in source.rglob("*") if p.is_file()}
    require(current == {d["path"] for d in before["source_artifacts_before"]}, "Source14128 file set changed")
    return True


def verify():
    from mise.reviewer_round2_d_stage1_accounting_recovery import read_amendment
    from mise.reviewer_round2_d_stage1_ledger import load_state
    from mise.reviewer_round2_d_stage1_recovery_evidence import verify_existing
    require(not (ROOT / VERIFICATION).exists(), "Verification report already exists; never overwrite")
    amendment = read_amendment(AMENDMENT)
    before = json.loads((ROOT / BEFORE).read_text())
    preservation_check(before)
    _, _, authority = read_authority(AUTHORITY)
    authority_hash = sha256(authority)
    state = load_state(ROOT / LEDGER, authority_hash, authority_hash, review_protocol_sha256=REVIEW_SHA256)
    require(state["events"] == 383 and len(state["train"]) == 100 and len(state["validation"]) == 27,
            "Recovery prefix/accounting differs from author-approved state")
    result = verify_existing(ROOT, state["active"], authority_hash,
                             expected_inventory=before["source_artifacts_before"])
    preservation_check(before)
    return write_new(ROOT / VERIFICATION, {
        "schema": "mise.D.stage1.accounting-recovery-verification.v1",
        "status": "PASS_EXISTING_INNER_EVIDENCE_NO_NEW_SCIENCE",
        "amendment": descriptor(ROOT / AMENDMENT), "before_audit": descriptor(ROOT / BEFORE),
        "verification": result, "old_ledger_bytes_unchanged": True,
        "source_bytes_unchanged": True, "scientific_execution": False,
    })


def adopt():
    from mise.reviewer_round2_d_stage1_accounting_recovery import publish_adoption
    return publish_adoption(AMENDMENT, VERIFICATION)


def status():
    """Coordinator-facing state inspection only; never grant execution permission."""
    from mise.reviewer_round2_d_stage1_accounting_recovery import load_state, read_amendment
    read_amendment(AMENDMENT)
    _, _, authority = read_authority(AUTHORITY)
    authority_hash = sha256(authority)
    state = load_state(ROOT / LEDGER, authority_hash, authority_hash, review_protocol_sha256=REVIEW_SHA256)
    normal = sum(row["status"] == "GENERATED" for row in state["validation"].values())
    recovered = sum(row["status"] == "RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN"
                    for row in state["validation"].values())
    return {"train_terminal": len(state["train"]), "validation_normal_terminal": normal,
            "validation_recovered_accounting": recovered, "validation_terminal_accounted": normal + recovered,
            "validation_unattempted": sorted(set(range(14101, 14131)) -
                {int(k.removeprefix("source_")) for k in state["claims"] if k.startswith("source_")}),
            "active_assignment": None if state["active"] is None else state["active"]["assignment_id"],
            "model_fits": len(state["fits"]), "final_test_sources": len(state["final_test"]),
            "execution_permit": False, "continuation_requires_separate_author_resumption": True}


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--stage", required=True, choices=("verify", "adopt", "status"))
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    result = {"verify": verify, "adopt": adopt, "status": status}[args.stage]()
    print(json.dumps(result, sort_keys=True, indent=2))
    return result


if __name__ == "__main__":
    main()
