"""Run explicit pure suites under model/simulator/payload-denied subprocesses.

No study fixture is read or generated. Historical tests may use external
temporary dummy bytes; these are not scientific model payloads. The source
registry binds every additive interface implementation, CLI and test.
"""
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

OUTPUT = "artifacts/research/reviewer_round2_experiment_d_final_test_interface_tests_v1.json"
NEW_MODULES = ("annotations_v2", "final_test_replay", "final_provenance", "final_test_runtime")
NEW_SCRIPTS = ("export_reviewer_round2_d_stage1_annotations_v2.py",
               "verify_reviewer_round2_d_stage1_final_provenance.py",
               "preflight_reviewer_round2_d_stage1_final_test_interface.py",
               "test_reviewer_round2_d_stage1_final_test_interface.py")
HISTORICAL = ("authority", "ordering", "seals", "annotation_export", "preflight",
              "recovery_ordering", "recovery_evidence", "accounting_recovery_v1", "recovery_cli",
              "recovered_runtime", "recovered_seals", "recovered_preflight",
              "training_runtime", "training_witness", "training_audit", "training_audit_integration",
              "training_preflight")
SUITES = tuple("tests/test_reviewer_round2_d_stage1_" + suffix + ".py"
               for suffix in (*HISTORICAL, *NEW_MODULES, "final_test_preflight"))
PHASE_EXCLUSIONS = {
    "test_reviewer_round2_d_stage1_recovered_runtime.RuntimeGuard.test_accepted_operation_preserves_every_original_gate_argument":
        "Historical validation-14129/14130 runtime assumes an absent model namespace, which is correctly present after frozen training. No frozen test/runtime is modified.",
    "test_reviewer_round2_d_stage1_recovered_runtime.RuntimeGuard.test_original_authority_failure_not_bypassed":
        "Historical pre-training model-absence check correctly denies before the mocked original-authority check at the current post-training baseline.",
    "test_reviewer_round2_d_stage1_training_preflight.TrainingPreflightBindingTests.test_common_mask_is_identical_for_all_cells":
        "Imports mise.learning.reviewer_round2_d_models; current implementation-only phase intentionally denies model-module imports.",
    "test_reviewer_round2_d_stage1_training_preflight.TrainingPreflightBindingTests.test_test_split_rejected_by_frozen_metadata_checker":
        "Imports mise.learning.reviewer_round2_d_models; current implementation-only phase intentionally denies model-module imports.",
}
LEGACY_PROBE = "artifacts/research/reviewer_round2_experiment_d_final_test_legacy_test_probe_v1.json"


def source_bindings():
    paths = ["src/mise/reviewer_round2_d_stage1_" + suffix + ".py" for suffix in NEW_MODULES]
    paths += ["scripts/" + name for name in NEW_SCRIPTS]
    paths += ["tests/test_reviewer_round2_d_stage1_" + suffix + ".py"
              for suffix in (*NEW_MODULES, "final_test_preflight")]
    require(all((ROOT / name).is_file() for name in paths), "Additive interface registry is incomplete")
    return {name: sha256(ROOT / name) for name in sorted(paths)}


def run():
    install_review_isolation()
    bindings = source_bindings()
    results = []
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts"),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    bootstrap = """import sys,unittest
from mise.reviewer_round2_d_stage1_final_test_runtime import install_review_isolation
install_review_isolation()
from test_reviewer_round2_d_stage1_final_test_interface import PHASE_EXCLUSIONS
def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite): yield from cases(item)
        else: yield item
discovered = list(cases(unittest.defaultTestLoader.discover('tests',pattern=sys.argv[1])))
expected = {name for name in PHASE_EXCLUSIONS if name.split('.')[0] + '.py' == sys.argv[1]}
assert expected <= {item.id() for item in discovered}, 'Phase-excluded test disappeared or was renamed'
suite = unittest.TestSuite(item for item in discovered if item.id() not in PHASE_EXCLUSIONS)
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
"""
    for path in SUITES:
        result = subprocess.run([sys.executable, "-B", "-c", bootstrap, Path(path).name],
                                cwd=ROOT, env=environment, capture_output=True, text=True)
        output = result.stdout + result.stderr
        match = re.search(r"Ran (\d+) tests? in", output)
        count = int(match.group(1)) if match else 0
        row = {"test": path, "source_sha256": sha256(ROOT / path), "count": count,
               "return_code": result.returncode, "passed": result.returncode == 0 and count > 0,
               "output": output}
        results.append(row)
        print(json.dumps({key: row[key] for key in ("test", "count", "passed", "return_code")}), flush=True)
        if not row["passed"]:
            print(output, file=sys.stderr, flush=True)
    require(source_bindings() == bindings, "Interface source changed during tests")
    require(all(row["passed"] for row in results), "Pure test failure; do not publish PASS evidence")
    return {"schema": "mise.D.stage1.final-test-interface-tests.v1", "status": "PASS",
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "repository_head_at_test": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "interface_source_sha256": bindings, "suite_count": len(results),
            "test_count": sum(row["count"] for row in results), "results": results,
            "phase_exclusions": PHASE_EXCLUSIONS, "phase_exclusion_count": len(PHASE_EXCLUSIONS),
            "unmodified_legacy_probe": descriptor(ROOT / LEGACY_PROBE),
            "scientific_execution": False, "scientific_checkpoint_payloads_opened": 0,
            "checkpoint_deserializations": 0, "model_initializations": 0, "scientific_inference_calls": 0,
            "mujoco_scientific_executions": 0, "scientific_effect_analyses": 0,
            "negative_capability": "Every test subprocess denies model/simulator imports, scientific checkpoint payload opens and scientific namespace writes. Explicit external temporary dummy fixtures are allowed.",
            "test_scope": "22 explicit pure interface/lifecycle/metadata regression suites, with four individually named phase-incompatible historical tests excluded and their original failure probe preserved; no new-interface test is excluded. Not a scientific run or a full model-training suite."}


def main():
    require(len(sys.argv) == 1, "Pure test runner has no runtime/scientific overrides")
    require(not (ROOT / OUTPUT).exists(), "Immutable test evidence already exists")
    report = run()
    print(json.dumps(write_new(ROOT / OUTPUT, report), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
