"""Append-only CPU/static validation supervisor; preserve the accepted V2 suite.

All thirteen original suites are rerun unchanged alongside three metadata-only
regression suites. No commissioning, scientific model or simulator is launched.
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import time

from mise.reviewer_round2_d_authority import ROOT, repo_path, sha256, write_new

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
    "test_prepare_reviewer_round2_d_provenance_v2.py",
    "test_reviewer_round2_d_preexecution_seeds_v3.py",
    "test_verify_reviewer_round2_d_preexecution_v3.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = repo_path(args.output)
    expected = ROOT / "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/pure_tests_v3.json"
    if output != expected or output.exists():
        raise PermissionError("One new metadata-only test report; never overwrite accepted evidence")
    old = ROOT / "scripts/test_reviewer_round2_d_preexecution.py"
    assignments = [node for node in ast.parse(old.read_text()).body
                   if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TESTS" for t in node.targets)]
    if len(assignments) != 1 or tuple(ast.literal_eval(assignments[0].value)) != TESTS[:13]:
        raise RuntimeError("The entire accepted original test registry must remain unchanged")
    roots = ("data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1",
             "artifacts/research/reviewer_round2_experiment_d_v1")
    if any((ROOT / name).exists() for name in roots):
        raise RuntimeError("Scientific roots must remain absent")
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
    absent = not any((ROOT / name).exists() for name in roots)
    passed = absent and len(results) == len(TESTS) and all(row["passed"] for row in results)
    write_new(output, {"schema": "mise.D.pure-static-validation.v3", "purpose": "PURE_SYNTHETIC_VALIDATION",
        "status": "PASS" if passed else "FAIL", "test_count": sum(row["count"] or 0 for row in results),
        "results": results, "original_registry": {"path": str(old.relative_to(ROOT)), "sha256": sha256(old)},
        "scientific_data_loaded": False, "scientific_execution": False,
        "native_environment_construction": False, "model_training_or_inference": False,
        "all_scientific_output_roots_absent": absent, "completed_commissioning_rerun": False})
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
