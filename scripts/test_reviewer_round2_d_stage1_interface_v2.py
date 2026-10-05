"""Run unchanged prior pure suites plus Stage1 pure suites; no commissioning."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from mise.reviewer_round2_d_authority import ROOT, sha256, write_new
from test_reviewer_round2_d_preexecution_v3 import TESTS as ORIGINAL_TESTS

TESTS = ORIGINAL_TESTS + (
    "test_reviewer_round2_d_stage1_authority.py", "test_reviewer_round2_d_stage1_ordering.py",
    "test_reviewer_round2_d_stage1_seals.py", "test_reviewer_round2_d_stage1_annotation_export.py",
    "test_reviewer_round2_d_stage1_preflight.py",
)
OUTPUT = ROOT / "artifacts/research/reviewer_round2_experiment_d_stage1_pure_tests_v2.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() != OUTPUT or OUTPUT.exists():
        raise PermissionError("New exact Stage1 test report only; no overwrite")
    roots = [ROOT / p for p in ("data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1", "artifacts/research/reviewer_round2_experiment_d_v1")]
    if any(os.path.lexists(p) for p in roots):
        raise PermissionError("Scientific namespaces must remain absent")
    results = []
    for name in TESTS:
        started = time.monotonic()
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", name],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts"), "PYTHONDONTWRITEBYTECODE": "1"})
        log = run.stdout + run.stderr
        count = re.search(r"Ran (\d+) tests? in", log)
        passed = run.returncode == 0 and bool(count) and log.rstrip().endswith("OK")
        row = {"test": "tests/" + name, "source_sha256": sha256(ROOT / "tests" / name),
               "count": int(count.group(1)) if count else 0, "passed": passed, "return_code": run.returncode,
               "wall_seconds": time.monotonic() - started, "log": log}
        results.append(row); print(json.dumps({k: row[k] for k in ("test", "count", "passed")}), flush=True)
        if not passed:
            break
    absent = not any(os.path.lexists(p) for p in roots)
    passed = len(results) == len(TESTS) and all(r["passed"] for r in results) and absent
    report = {"schema": "mise.D.stage1.pure-tests.v2", "purpose": "PURE_SYNTHETIC_VALIDATION",
              "status": "PASS" if passed else "FAIL", "test_count": sum(r["count"] for r in results),
              "original_suite_count": len(ORIGINAL_TESTS), "results": results,
              "scientific_namespaces_absent": absent, "scientific_collection_training_inference": False,
              "native_environments_constructed": False, "scientific_checkpoints_loaded": False,
              "commissioning_rerun": False, "synthetic_fixture_scope": "Temporary files/in-memory metadata only"}
    write_new(OUTPUT, report)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
