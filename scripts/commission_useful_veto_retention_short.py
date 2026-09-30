"""Second ground-truth-only retention timing candidate; ten reserved seeds.

Candidate01's1.5s zero-actuation-change sham lost B hold on seed99101 after
tick38. This prospective candidate uses0.2s opening +0.3s settling, paired
against the same0.5s unchanged-target sham. No predicate is loosened and no
learned model is inspected. Candidate01 remains immutable and fully reported.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from commission_useful_veto_interventions import require_pass
from useful_veto_harness import (
    ROOT, COMMISSIONING_SEEDS, Session, digest, intervene, json_bytes,
    prerequisite_state, restore, save_native_rgb, serialize, state_record, write_new,
)


def commission(directory, validation, state_audit, trigger):
    prerequisites = {"trajectory": require_pass(validation), "immediate_state": require_pass(state_audit)}
    evidence = json.loads(trigger.read_text())
    if (evidence.get("seed") != 99101 or evidence.get("boundary") != 5
            or evidence.get("assignment") != "equal_duration_sham"
            or evidence["generation"]["before"]["status"] != "valid"
            or evidence["generation"]["after"]["status"] == "valid"):
        raise RuntimeError("Required preserved first-candidate sham failure is absent")
    directory.mkdir(parents=True, exist_ok=False)
    plan = {
        "kind": "commissioning_not_efficacy", "candidate": "retention_short_02",
        "seeds": list(COMMISSIONING_SEEDS), "boundary": 5,
        "trigger": {"path": str(trigger.relative_to(ROOT)), "sha256": digest(trigger.read_bytes())},
        "decision_before_new_candidate_results": "Test a0.5s matched hold instead of1.5s; retain all physical truth predicates and actuator targets. No prediction or downstream outcome used.",
        "open_ticks": 6, "settle_ticks": 9, "control_hz": 30,
        "B_gripper_open_target_rad": .22, "sham": "unaltered saved12actuator targets",
        "feasibility_screen": "at least8/10 valid-sham/isolated-target-loss pairs; every source-valid sham remains valid; exact repeatability; no replacement",
        "parameter_selection_limit": "Development on reserved seeds; not independent efficacy evidence or a guarantee of study yield",
        "prerequisites": prerequisites,
        "source_sha256": {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in
                          (Path(__file__), ROOT / "scripts/useful_veto_harness.py")},
        "no_models": True, "no_training": True, "no_study_seeds": True,
    }
    write_new(directory / "plan.json", plan)
    began = time.monotonic()
    records, blinded = [], []
    for seed in COMMISSIONING_SEEDS:
        source = Session(seed, pause_targets=(5,))
        try:
            status = source.run()
            if status != "paused":
                row = {"seed": seed, "boundary": 5, "status": "boundary_unreached",
                       "source_run_status": status, "source_outcome": source.outcome()}
                records.append(row)
                write_new(directory / f"seed_{seed}_boundary_5_unreached.json", row)
                continue
            payload = serialize(source)
            snapshot_hash = digest(payload)
            baseline = prerequisite_state(source, 5)
            annotation_id = digest(f"mise-commission-short-v2/{seed}/source".encode())[:16]
            source_frame = save_native_rgb(directory / "native_rgb" / f"{annotation_id}.png", source)
            blinded.append({"annotation_id": annotation_id, "boundary": 5, "image": source_frame})
            signatures = {}
            for label, disturbed in (("equal_duration_sham", False), ("physical_disturbance", True)):
                clone = restore(payload, snapshot_hash)
                try:
                    generation = intervene(clone, 5, disturbed=disturbed, force_ticks=6, settle_ticks=9)
                    aid = digest(f"mise-commission-short-v2/{seed}/{label}".encode())[:16]
                    frame = save_native_rgb(directory / "native_rgb" / f"{aid}.png", clone)
                    blinded.append({"annotation_id": aid, "boundary": 5, "image": frame})
                    record = {"seed": seed, "boundary": 5, "assignment": label,
                              "kind": "intervention_generation_not_monitor_efficacy", "candidate": "retention_short_02",
                              "source_snapshot_sha256": snapshot_hash,
                              "snapshot_retention": "in-memory matched bytes; replay recipe retained",
                              "source_predicates": baseline, "source_native_rgb": source_frame,
                              "annotation_id": aid, "native_rgb": frame, "generation": generation,
                              "state_at_authorization": state_record(clone)}
                    write_new(directory / f"seed_{seed}_boundary_5_{label}_state.json", record)
                    signatures[label] = digest(json_bytes({"generation": generation, "state": state_record(clone)}))
                    run_status = clone.run()
                    record["schedule_only_continuation"] = {"run_status": run_status, "outcome": clone.outcome(),
                                                            "trace_sha256": digest(json_bytes(clone.trace)),
                                                            "used_for_validity_label": False}
                    write_new(directory / f"seed_{seed}_boundary_5_{label}_continuation.json",
                              record["schedule_only_continuation"])
                    records.append(record)
                    print(f"short retention commissioning seed={seed} assignment={label} truth={generation['after']['status']}", flush=True)
                finally:
                    clone.close()
            for label, disturbed in (("equal_duration_sham", False), ("physical_disturbance", True)):
                clone = restore(payload, snapshot_hash)
                try:
                    generation = intervene(clone, 5, disturbed=disturbed, force_ticks=6, settle_ticks=9)
                    signature = digest(json_bytes({"generation": generation, "state": state_record(clone)}))
                    row = {"seed": seed, "boundary": 5, "assignment": label,
                           "first_sha256": signatures[label], "repeated_sha256": signature,
                           "passed": signatures[label] == signature}
                    write_new(directory / f"seed_{seed}_boundary_5_{label}_replay.json", row)
                    if not row["passed"]:
                        raise RuntimeError("Repeated kernel divergence: stop")
                finally:
                    clone.close()
        finally:
            source.close()
    write_new(directory / "blinded_observability_manifest.json", {
        "blinding": "opaqueID+boundary+nativeRGB only; no truth, assignments, model predictions or outcomes",
        "records": sorted(blinded, key=lambda row: row["annotation_id"])})
    write_new(directory / "generation_summary.json", {**plan, "records": records,
              "wall_seconds": time.monotonic()-began, "model_inference_calls": 0,
              "training_runs": 0, "study_seed_runs": 0})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--state-audit", type=Path, required=True)
    parser.add_argument("--trigger", type=Path, required=True)
    args = parser.parse_args()
    commission(args.output_directory.resolve(), args.validation.resolve(), args.state_audit.resolve(), args.trigger.resolve())


if __name__ == "__main__":
    main()
