"""Archive a passed read-only commissioning audit without rerunning any physics."""
import json
from pathlib import Path

from useful_veto_recovery_common import NAMESPACE, ROOT, atomic_write, git, relative, sha256
from verify_useful_veto_recovery_commissioning import verify_all


def main():
    output = NAMESPACE / "operations/commissioning_verification.json"
    if output.exists():
        raise FileExistsError("Commissioning verification already archived; no overwrite")
    result = verify_all(root=ROOT)
    result["archival_provenance"] = {"head_before_study_amendment": git("rev-parse", "HEAD"),
        "archiver_sha256": sha256(Path(__file__)),
        "commissioning_authority_sha256": sha256(ROOT / "eval/research/useful_veto_recovery_commissioning_v1.yaml"),
        "verifier_sha256": sha256(ROOT / "scripts/verify_useful_veto_recovery_commissioning.py")}
    artifact = atomic_write(output, result)
    print(json.dumps({"passed": result["passed"], "artifact": artifact,
        "source_count": result["source_count"], "matched_branch_count": result["matched_branch_count"],
        "cohort_anonymous_memory": result["cohort_anonymous_memory"]}, sort_keys=True))


if __name__ == "__main__":
    main()
