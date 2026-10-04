"""Serial, non-study commissioning supervisor; stops on the first bad worker."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import yaml
from mise.reviewer_round2_d_authority import ROOT, canonical_worker_output, sha256, write_new


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", choices=("collection", "d2"), required=True)
    p.add_argument("--protocol", required=True)
    a = p.parse_args()
    protocol = Path(a.protocol).resolve()
    doc = yaml.safe_load(protocol.read_text())
    if doc.get("purpose") != "NON_STUDY_COMMISSIONING":
        raise PermissionError("Non-study commissioning only")
    seeds = doc["commissioning_seeds"]["collection" if a.stage == "collection" else "d2"]
    results = []
    began = time.monotonic()
    for seed in seeds:
        if a.stage == "collection":
            target = "scripts/collect_reviewer_round2_d1.py"
            output = canonical_worker_output("commissioning", "collection", seed)
        else:
            target = "scripts/run_reviewer_round2_d2_closed_loop.py"
            case = doc["d2_cases"][str(seed)]
            output = canonical_worker_output("commissioning", "d2", seed, panel=case["panel"], fit_seed=case["fit_seed"], contrast=case["contrast"])
        subprocess.run([sys.executable, target, "--mode", "commissioning", "--protocol", str(protocol),
            "--seed", str(seed), "--output", str(output)], cwd=ROOT, check=True)
        parent = json.loads((output / "parent_exit.json").read_text())
        if not parent["completion_verified"] or not parent["worker_reaped"] or parent["exit_code"] != 0:
            raise RuntimeError("Parent lifecycle validation failed")
        results.append({"seed": seed, "parent_exit": str((output / "parent_exit.json").relative_to(ROOT)),
                        "sha256": sha256(output / "parent_exit.json"), "operational_status": "PASS"})
        print(json.dumps({"stage": a.stage, "completed_workers": len(results), "assigned_workers": len(seeds), "seed": seed}), flush=True)
    write_new(ROOT / f"artifacts/research/reviewer_round2_d_commissioning_v1/{a.stage}_commissioning.json",
        {"purpose": "NON_STUDY_COMMISSIONING", "status": "PASS", "scientific_conclusions": False,
         "protocol": str(protocol.relative_to(ROOT)), "protocol_sha256": sha256(protocol),
         "workers": results, "wall_seconds": time.monotonic()-began})


if __name__ == "__main__":
    main()
