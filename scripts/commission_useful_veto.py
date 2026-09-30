"""Commission reserved seeds only; never load a learned model or study seed."""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import mujoco
import numpy as np

from useful_veto_harness import (
    ROOT, EQUALITY_POLICY, Session, compare_runs, digest, json_bytes, restore,
    save_snapshot, state_record, write_new,
)


def validation(directory):
    directory.mkdir(parents=True, exist_ok=False)
    plan = {"kind": "commissioning_not_research_efficacy", "seed": 99101,
            "boundaries": [3, 5], "equality": EQUALITY_POLICY,
            "model_inference": False, "interventions_allowed_only_after_pass": True}
    plan["environment"] = {"python": platform.python_version(), "mujoco": mujoco.__version__,
                           "numpy": np.__version__, "render_backend": "egl"}
    plan["source_sha256"] = {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in (
        Path(__file__), ROOT / "scripts/useful_veto_harness.py", ROOT / "src/mise/full_task.py",
        ROOT / "src/mise/evaluation.py", ROOT / "src/mise/sim.py", ROOT / "src/mise/kinematics.py",
        ROOT / "assets/generated/mise_full_task.xml", ROOT / "configs/full_evaluator.yaml")}
    write_new(directory / "plan.json", plan)
    started = time.monotonic()
    reference = Session(99101)
    results = []
    snapshots = []
    try:
        print("Uninterrupted commissioning reference seed 99101", flush=True)
        reference_status = reference.run()
        if reference_status != "terminal":
            raise RuntimeError("Reference did not reach a terminal outcome; validation cannot pass")
        write_new(directory / "reference.json", {
            "outcome": reference.outcome(), "boundaries": reference.boundaries,
            "trace_sha256": digest(json_bytes(reference.trace)), "trace_length": len(reference.trace)})
        for boundary in (3, 5):
            paused = Session(99101, pause_targets=(boundary,))
            try:
                print(f"Pause/serialize/restore test at boundary {boundary}", flush=True)
                status = paused.run()
                if status != "paused":
                    raise RuntimeError(f"Required commissioning boundary {boundary} was not reached")
                before = state_record(paused)
                metadata = save_snapshot(directory / f"seed_99101_boundary_{boundary}.pkl.gz", paused)
                snapshots.append({"boundary": boundary, **metadata})
                payload = (ROOT / metadata["path"]).read_bytes()
                prior_clone = None
                for clone_index in range(3):
                    # First roundtrip = no-op restored branch. Two further
                    # independent deserializations establish clone replay.
                    clone = restore(payload, metadata["sha256"])
                    try:
                        restored_state = state_record(clone)
                        roundtrip = restored_state == before
                        if not roundtrip:
                            record = {"boundary": boundary, "clone": clone_index, "passed": False,
                                      "reason": "immediate_restore_divergence", "before": before,
                                      "after": restored_state}
                        else:
                            clone_status = clone.run()
                            if clone_status != "terminal":
                                raise RuntimeError("Restored branch did not reach terminal outcome")
                            record = {"boundary": boundary, "clone": clone_index,
                                      "immediate_restore_exact": True, **compare_runs(reference, clone)}
                            if prior_clone is not None:
                                record["independent_clone_trace_exact"] = prior_clone == record["trace_sha256"]
                                record["passed"] &= record["independent_clone_trace_exact"]
                            prior_clone = record.get("trace_sha256")
                        results.append(record)
                        write_new(directory / f"boundary_{boundary}_clone_{clone_index}.json", record)
                        print(f"boundary={boundary} clone={clone_index} exact_pass={record['passed']}", flush=True)
                        if not record["passed"]:
                            report = {**plan, "passed": False, "results": results, "snapshots": snapshots,
                                      "stop_reason": "No-op or clone divergence: interventions prohibited",
                                      "wall_seconds": time.monotonic() - started}
                            write_new(directory / "validation.json", report)
                            return False
                    finally:
                        clone.close()
            finally:
                paused.close()
        report = {**plan, "passed": True, "results": results, "snapshots": snapshots,
                  "wall_seconds": time.monotonic() - started}
        write_new(directory / "validation.json", report)
        return True
    finally:
        reference.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation-directory", type=Path, required=True)
    args = parser.parse_args()
    if not validation(args.validation_directory.resolve()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
