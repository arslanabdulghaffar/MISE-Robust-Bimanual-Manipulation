"""Run frozen regressions and synthetic recovery tests; never resume science."""
import json
import os
import re
import subprocess
import sys
import time

from mise.reviewer_round2_d_stage1_authority import ROOT, sha256
from mise.reviewer_round2_d_stage1_ledger import write_new, require
from test_reviewer_round2_d_stage1_interface_v2 import TESTS as PRIOR_TESTS
from recover_reviewer_round2_d_stage1_accounting_v1 import BEFORE, preservation_check
from mise.reviewer_round2_d_stage1_accounting_recovery import RECOVERY_SOURCES

TESTS = PRIOR_TESTS + (
    "test_reviewer_round2_d_stage1_recovery_ordering.py",
    "test_reviewer_round2_d_stage1_recovery_evidence.py",
    "test_reviewer_round2_d_stage1_accounting_recovery_v1.py",
    "test_reviewer_round2_d_stage1_recovery_cli.py",
)
OUTPUT = ROOT / "artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_tests_v1.json"


def main():
    require(not OUTPUT.exists(), "Immutable recovery test report already exists")
    before = json.loads((ROOT / BEFORE).read_text())
    preservation_check(before)
    code_before = {name: sha256(ROOT / name) for name in RECOVERY_SOURCES}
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
        results.append(row)
        print(json.dumps({k: row[k] for k in ("test", "count", "passed")}), flush=True)
        if not passed:
            print(log, flush=True)
            raise SystemExit("Tests failed; no passing report or recovery adoption published")
    preservation_check(before)
    require(code_before == {name: sha256(ROOT / name) for name in RECOVERY_SOURCES},
            "Recovery code/test bytes changed during validation")
    require(len(results) == len(TESTS), "Incomplete test run")
    report = {"schema": "mise.D.stage1.accounting-recovery-tests.v1", "purpose": "PURE_SYNTHETIC_VALIDATION",
              "status": "PASS", "test_count": sum(r["count"] for r in results),
              "prior_suite_count": len(PRIOR_TESTS), "results": results,
              "recovery_source_sha256": code_before,
              "source14128_and_original_ledger_bytes_unchanged": True,
              "scientific_collection_training_inference": False, "native_environments_constructed": False,
              "scientific_checkpoints_loaded": False, "commissioning_rerun": False,
              "synthetic_fixture_scope": "Temporary files/in-memory metadata only"}
    write_new(OUTPUT, report)


if __name__ == "__main__":
    main()
