"""Run only useful-veto pure/mock tests; never simulate or execute a network."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Verification output exists; choose a new path, never overwrite")
    sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
    test_paths = sorted((ROOT / "tests").glob("test_useful_veto_*.py"))
    code_paths = sorted({p for p in (ROOT / "scripts").glob("*.py") if "useful_veto" in p.name}
                        | {ROOT / "src/mise/learning/useful_veto_image_only.py"})
    for path in code_paths + test_paths:
        compile(path.read_bytes(), str(path), "exec")
    output = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_useful_veto_*.py")
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    neural_modules_loaded = sorted(k for k in sys.modules if k == "torch" or k.startswith("torch.") or k == "torchvision")
    report = {
        "schema_version": "mise.useful-veto.contract-verification.v1",
        "scope": "Pure/mock useful-veto tests and Python syntax only; no simulator construction, network construction, tensor forward, fitting or study execution",
        "python": platform.python_version(), "tests_run": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors),
        "skipped": len(result.skipped), "neural_modules_loaded": neural_modules_loaded,
        "passed": result.wasSuccessful() and not result.skipped and not neural_modules_loaded,
        "test_output": output.getvalue(),
        "implementation_and_test_files": [{"path": str(p.relative_to(ROOT)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                                          for p in code_paths + test_paths],
        "tensor_and_hardware_smoke_test_performed": False,
        "execution_authorized": False, "training_authorized": False,
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(output.getvalue(), end="")
    print(json.dumps({k: report[k] for k in ("tests_run", "failures", "errors", "skipped", "neural_modules_loaded", "passed")}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
