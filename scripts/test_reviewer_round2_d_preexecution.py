"""Run only registered pure/synthetic tests, in isolated interpreter processes.

No collection, scientific dataset, model fit/inference or native simulator
worker is launched. The collection unit tests use fake environments.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from mise.reviewer_round2_d_authority import ROOT, sha256, write_new

TESTS = (
    "test_reviewer_round2_experiment_d_design.py",
    "test_reviewer_round2_d_preexecution_seeds.py",
    "test_reviewer_round2_d_collection.py",
    "test_reviewer_round2_d_models.py",
    "test_reviewer_round2_d_analysis.py",
    "test_seal_reviewer_round2_d_data.py",
    "test_reviewer_round2_d_registry.py",
    "test_verify_reviewer_round2_d_preexecution.py",
    "test_prepare_reviewer_round2_d_provenance.py",
    "test_reviewer_round2_d_commissioning_path_repair.py",
    "test_reviewer_round2_d_preexecution_seeds_v2.py",
    "test_reviewer_round2_d_models_v2_witness.py",
    "test_verify_reviewer_round2_d_preexecution_v2.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    results = []
    for name in TESTS:
        command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", name]
        start = time.monotonic()
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts")}, timeout=120)
        log = proc.stdout + proc.stderr
        count = re.search(r"Ran (\d+) tests? in", log)
        passed = proc.returncode == 0 and bool(count) and log.rstrip().endswith("OK")
        results.append({"test": "tests/" + name, "source_sha256": sha256(ROOT / "tests" / name),
            "count": int(count.group(1)) if count else None, "passed": passed,
            "return_code": proc.returncode, "wall_seconds": time.monotonic() - start, "log": log})
        print(json.dumps({key: results[-1][key] for key in ("test", "count", "passed")}), flush=True)
        if not passed:
            break
    passed = len(results) == len(TESTS) and all(row["passed"] for row in results)
    write_new(args.output, {"purpose": "PURE_SYNTHETIC_VALIDATION", "status": "PASS" if passed else "FAIL",
        "test_count": sum(row["count"] or 0 for row in results), "results": results,
        "scientific_data_loaded": False, "scientific_execution": False,
        "native_environment_construction": False, "model_training_or_inference": False})
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
