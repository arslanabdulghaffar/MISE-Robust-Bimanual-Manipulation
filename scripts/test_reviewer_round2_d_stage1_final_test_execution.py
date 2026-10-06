"""Additive execution-routing pure tests; never launch a scientific worker."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from mise.reviewer_round2_d_stage1_final_test_runtime import ROOT, install_review_isolation
from mise.reviewer_round2_d_stage1_ledger import descriptor, require, sha256, write_new
import test_reviewer_round2_d_stage1_final_test_interface as reviewed

OUTPUT = "artifacts/research/reviewer_round2_experiment_d_final_test_execution_tests_v1.json"
SOURCES = (
    "src/mise/reviewer_round2_d_stage1_final_test_execution_authority.py",
    "src/mise/reviewer_round2_d_stage1_final_test_execution_runtime.py",
    "scripts/preflight_reviewer_round2_d_stage1_final_test_execution.py",
    "scripts/run_reviewer_round2_d_stage1_final_test.py",
    "scripts/archive_reviewer_round2_d_stage1_final_test.py",
    "scripts/test_reviewer_round2_d_stage1_final_test_execution.py",
    "tests/test_reviewer_round2_d_stage1_final_test_execution_authority.py",
    "tests/test_reviewer_round2_d_stage1_final_test_execution_runtime.py",
    "tests/test_reviewer_round2_d_stage1_final_test_archival.py",
)
NEW_TESTS = tuple(path for path in SOURCES if path.startswith("tests/"))


def source_bindings():
    return {path: sha256(ROOT / path) for path in sorted(SOURCES)}


def run():
    install_review_isolation()
    bindings = source_bindings()
    old = reviewed.run()  # Returns fresh evidence; never overwrites its archived report.
    results = list(old["results"])
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts"),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    code = """import sys,unittest
from mise.reviewer_round2_d_stage1_final_test_runtime import install_review_isolation
install_review_isolation()
suite = unittest.defaultTestLoader.discover('tests', pattern=sys.argv[1])
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
"""
    for path in NEW_TESTS:
        result = subprocess.run([sys.executable, "-B", "-c", code, Path(path).name],
                                cwd=ROOT, env=environment, capture_output=True, text=True)
        output = result.stdout + result.stderr
        match = re.search(r"Ran (\d+) tests? in", output)
        count = int(match.group(1)) if match else 0
        row = {"test": path, "source_sha256": sha256(ROOT / path), "count": count,
               "return_code": result.returncode, "passed": result.returncode == 0 and count > 0,
               "output": output}
        results.append(row)
        print(json.dumps({key: row[key] for key in ("test", "count", "passed", "return_code")}), flush=True)
        if not row["passed"]: print(output, file=sys.stderr, flush=True)
    require(source_bindings() == bindings, "Execution routing changed during pure tests")
    require(all(row["passed"] for row in results), "Pure failure; do not publish PASS evidence")
    return {"schema": "mise.D.stage1.final-test-execution-tests.v1", "status": "PASS",
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "repository_head_at_test": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "execution_source_sha256": bindings,
        "reviewed_interface_source_sha256": old["interface_source_sha256"],
        "reviewed_interface_tests": descriptor(ROOT / reviewed.OUTPUT),
        "test_count": sum(row["count"] for row in results), "suite_count": len(results), "results": results,
        "phase_exclusions": reviewed.PHASE_EXCLUSIONS, "phase_exclusion_count": len(reviewed.PHASE_EXCLUSIONS),
        "unmodified_legacy_probe": old["unmodified_legacy_probe"],
        "scientific_execution": False, "scientific_checkpoint_payloads_opened": 0,
        "checkpoint_deserializations": 0, "model_initializations": 0, "scientific_inference_calls": 0,
        "mujoco_scientific_executions": 0, "scientific_effect_analyses": 0,
        "isolation": "All test subprocesses deny scientific payload/model/simulator imports and scientific namespace writes; explicit external synthetic fixtures only.",
        "no_new_scientific_states": True, "reviewed_files_unchanged": True}


def main():
    require(len(sys.argv) == 1, "No test-runner scientific or runtime overrides")
    require(not (ROOT / OUTPUT).exists(), "Immutable execution test report already exists")
    print(json.dumps(write_new(ROOT / OUTPUT, run()), sort_keys=True, indent=2))


if __name__ == "__main__": main()
