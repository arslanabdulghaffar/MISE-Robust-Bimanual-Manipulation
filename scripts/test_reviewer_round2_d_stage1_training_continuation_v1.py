"""Pure/synthetic regressions before any newly authorized scientific fit."""
import json
import os
import re
import subprocess
import sys
import time

from mise.reviewer_round2_d_stage1_authority import ROOT, sha256
from mise.reviewer_round2_d_stage1_ledger import require, write_new
from test_reviewer_round2_d_stage1_recovered_continuation_v1 import TESTS as PRIOR_TESTS
from recover_reviewer_round2_d_stage1_accounting_v1 import BEFORE, preservation_check

SOURCES = (
    "src/mise/reviewer_round2_d_stage1_training_runtime.py",
    "scripts/run_reviewer_round2_d_stage1_training.py",
    "tests/test_reviewer_round2_d_stage1_training_runtime.py",
    "src/mise/reviewer_round2_d_stage1_training_witness.py",
    "tests/test_reviewer_round2_d_stage1_training_witness.py",
    "src/mise/reviewer_round2_d_stage1_training_audit.py",
    "tests/test_reviewer_round2_d_stage1_training_audit.py",
    "tests/test_reviewer_round2_d_stage1_training_audit_integration.py",
    "scripts/preflight_reviewer_round2_d_stage1_training.py",
    "tests/test_reviewer_round2_d_stage1_training_preflight.py",
    "scripts/test_reviewer_round2_d_stage1_training_continuation_v1.py",
)
TESTS = PRIOR_TESTS + (
    "test_reviewer_round2_d_stage1_training_runtime.py",
    "test_reviewer_round2_d_stage1_training_witness.py",
    "test_reviewer_round2_d_stage1_training_audit.py",
    "test_reviewer_round2_d_stage1_training_audit_integration.py",
    "test_reviewer_round2_d_stage1_training_preflight.py",
)
OUTPUT = ROOT / "artifacts/research/reviewer_round2_experiment_d_stage1_training_continuation_tests_v1.json"


def main():
    require(not OUTPUT.exists(), "Immutable regression report already exists")
    before = json.loads((ROOT / BEFORE).read_text())
    preservation_check(before)
    code_before = {name: sha256(ROOT / name) for name in SOURCES}
    results = []
    for name in TESTS:
        started = time.monotonic()
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", name],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts"),
                 "PYTHONDONTWRITEBYTECODE": "1"})
        log = run.stdout + run.stderr
        count = re.search(r"Ran (\d+) tests? in", log)
        passed = run.returncode == 0 and bool(count) and log.rstrip().endswith("OK")
        row = {"test": "tests/" + name, "source_sha256": sha256(ROOT / "tests" / name),
               "count": int(count.group(1)) if count else 0, "passed": passed,
               "return_code": run.returncode, "wall_seconds": time.monotonic() - started, "log": log}
        results.append(row)
        print(json.dumps({key: row[key] for key in ("test", "count", "passed")}), flush=True)
        if not passed:
            print(log, flush=True)
            raise SystemExit("STOP: pure tests failed; no scientific claim may be made")
    preservation_check(before)
    require(code_before == {name: sha256(ROOT / name) for name in SOURCES}, "Code changed during test run")
    require(len(results) == len(TESTS), "Incomplete regression run")
    report = {"schema": "mise.D.stage1.training-continuation-tests.v1", "purpose": "PURE_SYNTHETIC_VALIDATION",
        "status": "PASS", "test_count": sum(r["count"] for r in results), "suite_count": len(TESTS),
        "prior_suite_count": len(PRIOR_TESTS), "results": results, "continuation_source_sha256": code_before,
        "source14128_and_original_ledger_bytes_unchanged": True,
        "scientific_collection_training_inference": False, "native_environments_constructed": False,
        "checkpoints_loaded": False, "scientific_models_constructed": False,
        "synthetic_fixture_scope": "Temporary metadata, synthetic byte strings and mocked APIs only"}
    print(json.dumps(write_new(OUTPUT, report), indent=2))


if __name__ == "__main__":
    main()
