"""Reconstruct Table 8 and the wrist motion count from the recorded D5 totals."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "review/results/provenance/source_snapshots/evidence"
          / "journal_strengthening_mechanism_v1/POLICY_RESULTS.csv")
POLICIES = {"P2": "P2", "det_history": "Deterministic history",
            "M3-aux_repair": "M3-aux", "M4_repair": "M4"}


def main():
    with SOURCE.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    print("Condition,Policy,Assigned,Requested,Finished,Immediate,After motion,Completed")
    for condition in ("mild", "wrist"):
        for policy, label in POLICIES.items():
            row, = [r for r in rows if r["condition"] == condition and r["model"] == policy]
            n, requested, finished, authorized, completed = (
                int(row[k]) for k in ("cells", "attempts", "motion", "authorized", "completed")
            )
            immediate = n - requested
            later = authorized - immediate
            assert 0 <= later <= finished <= requested <= n
            assert 0 <= completed <= authorized
            print(condition.title(), label, n, requested, finished, immediate, later, completed, sep=",")
            if condition == "wrist" and policy == "M4_repair":
                assert (requested - finished, n - completed) == (375, 478)


if __name__ == "__main__":
    main()
