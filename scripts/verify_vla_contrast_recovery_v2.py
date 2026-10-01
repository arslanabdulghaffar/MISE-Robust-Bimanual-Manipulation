"""Exclusive-write pure verification record; no scientific execution."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import run_vla_five_checkpoint_contrast as frozen
import reconcile_vla_five_checkpoint_contrast_recovery_v2 as reconciliation

ROOT = Path(__file__).resolve().parents[1]
BASE = "774bcbf1836613581afc952908035406ce12556a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "artifacts/research").resolve()) or output.exists():
        raise ValueError("Verification requires a new research artifact path")
    protocol = frozen.read_protocol()
    queue_path = ROOT / "artifacts/research/vla_five_checkpoint_contrast_recovery_v2_queue.json"
    queue = json.loads(queue_path.read_text())
    reconciliation.validate_queue(protocol, queue)
    comparison_settings = {"_mode": "study", "original_protocol": {"path": str(frozen.PROTOCOL.relative_to(ROOT)), "sha256": frozen.sha(frozen.PROTOCOL)},
                           "outputs": {"namespace": reconciliation.NAMESPACE, "visualization": reconciliation.NAMESPACE + "/visualization/seed_12001"}}
    retained_inventory = {}
    retained = [reconciliation._read_retained_cell(protocol, comparison_settings, cell, retained_inventory)
                for cell in queue["completed_cells"]]
    retained_passed = all(cell["validation"]["passed"] for cell in retained)
    historical_flag_preserved = retained[1]["result"]["matched_isolation"]["shared_ungated"]["passed"] is False
    runs = []
    for pattern in ("test_vla_five_checkpoint*.py", "test_vla_contrast_recovery_canonical.py", "test_paired_binary_uncertainty.py"):
        command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", pattern, "-v"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        matches = re.findall(r"Ran (\d+) tests? in", result.stderr)
        runs.append({"command": command, "returncode": result.returncode,
                     "tests_run": int(matches[-1]) if matches else None,
                     "stdout": result.stdout, "stderr": result.stderr})
    old = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT, text=True).splitlines())
    changed = set(subprocess.check_output(["git", "diff", "--name-only", BASE], cwd=ROOT, text=True).splitlines())
    modified_old = sorted(old & changed)
    observed_sources = sorted({str(path.relative_to(ROOT)) for pattern in ("test_vla_five_checkpoint*.py", "test_vla_contrast_recovery_canonical.py", "test_paired_binary_uncertainty.py") for path in (ROOT / "tests").glob(pattern)}
                              | {"scripts/vla_contrast_recovery_canonical.py", "scripts/run_vla_five_checkpoint_contrast_recovery_v2.py",
                                 "scripts/reconcile_vla_five_checkpoint_contrast_recovery_v2.py", "scripts/verify_vla_contrast_recovery_v2.py"})
    observed_sources.append("scripts/vla_contrast_recovery_v2_visual_audit.py")
    record = {"schema_version": "mise.research.vla-contrast-recovery-pure-verification.v2", "at": frozen.now(),
              "base": BASE, "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "python": sys.version, "runs": runs, "total_tests": sum(run["tests_run"] or 0 for run in runs),
              "frozen_protocol_sha256": frozen.sha(frozen.PROTOCOL), "frozen_sources_checkpoints_scene_verified": True,
              "queue": {"path": str(queue_path.relative_to(ROOT)), "sha256": frozen.sha(queue_path)},
              "retained_results_unchanged": retained_passed and historical_flag_preserved,
              "historical_failed_flag_preserved": historical_flag_preserved,
              "retained_derived_validations": [{"cell_id": cell["cell_id"], "raw_result": cell["artifacts"]["result"],
                                                 "new_validation": cell["validation"]} for cell in retained],
              "retained_input_inventory": list(retained_inventory.values()),
              "modified_preexisting_tracked_paths": modified_old,
              "observed_source_sha256": {name: frozen.sha(ROOT / name) for name in observed_sources},
              "native_or_scientific_execution": False,
              "passed": not modified_old and retained_passed and historical_flag_preserved
                        and all(run["returncode"] == 0 and run["tests_run"] for run in runs)}
    frozen.dump_new(output, record)
    print(json.dumps({"path": str(output.relative_to(ROOT)), "sha256": frozen.sha(output),
                      "passed": record["passed"], "tests": record["total_tests"]}), flush=True)
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
