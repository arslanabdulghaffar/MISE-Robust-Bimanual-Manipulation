"""Run only guarded pure/mock recovery tests; print a new verification record.

No native commissioning, study execution or numerical analysis is dispatched.
The caller archives stdout at a new path; this command writes no result files.
"""
from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

TEST_MODULES = (
    "test_vla_five_checkpoint_contrast_recovery_v4_runner",
    "test_vla_contrast_recovery_v4_admission",
    "test_vla_five_checkpoint_contrast_recovery_v4_analysis",
    "test_vla_five_checkpoint_contrast_recovery_v4",
)


def verify():
    import analyze_vla_five_checkpoint_contrast as frozen
    import paired_binary_uncertainty as paired

    targets = {
        frozen: ("analyze_rows", "transition_table", "paired_binary_summary", "holm_adjust", "describe", "_variant_summary"),
        paired: ("paired_binary_summary", "exact_mcnemar_p", "tango_score_interval", "holm_adjust"),
    }
    stream = io.StringIO()
    with ExitStack() as stack:
        guards = [stack.enter_context(patch.object(module, name, side_effect=AssertionError(
            "NUMERICAL_INVOCATION_FORBIDDEN_IN_PREPARATION")))
            for module, names in targets.items() for name in names]
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in TEST_MODULES)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        guard_calls = sum(guard.call_count for guard in guards)
    native_modules = sorted(name for name in ("torch", "torchvision", "mujoco") if name in sys.modules)
    paths = ["scripts/run_vla_five_checkpoint_contrast_recovery_v4.py",
             "scripts/vla_contrast_recovery_v4_admission.py",
             "scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py",
             "scripts/reconcile_vla_five_checkpoint_contrast_recovery_v4.py",
             "scripts/verify_vla_contrast_recovery_v4_preparation.py",
             *[f"tests/{name}.py" for name in TEST_MODULES]]
    passed = result.wasSuccessful() and guard_calls == 0 and native_modules == []
    return {
        "schema_version": "mise.research.contrast-v4-preexecution-verification.v1",
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "base_research_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "status": "PASS" if passed else "FAIL",
        "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
        "skipped": len(result.skipped), "test_modules": list(TEST_MODULES), "test_log": stream.getvalue(),
        "guarded_functions": [f"{module.__name__}.{name}" for module, names in targets.items() for name in names],
        "guarded_numerical_invocations": guard_calls, "native_modules_imported": native_modules,
        "source_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths},
        "study_cells_executed": 0, "model_inference_performed": False, "scientific_statistics_computed": False,
        "scope": "Pure/synthetic fixtures and mocked numerical dispatch only; not native commissioning or scientific evidence.",
    }


if __name__ == "__main__":
    report = verify()
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if report["status"] == "PASS" else 1)
