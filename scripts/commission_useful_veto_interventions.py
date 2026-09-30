"""Ground-truth-only intervention generation on the ten reserved seeds.

Requires successful no-op, clone-replay and immediate-state audits. No learned
checkpoint, model inference, or study-seed execution is reachable from this CLI.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from useful_veto_harness import (
    ROOT, COMMISSIONING_SEEDS, Session, digest, intervene, json_bytes,
    prerequisite_state, restore, save_native_rgb, serialize, state_record, write_new,
)

KERNEL = {
    "version": "geometry_signed_existing_actuation_candidate_01",
    "drawer_closing_generalized_force_N": -1.0,
    "drawer_force_direction": "negative slide DOF; world +X for frozen yaw-180 drawer",
    "force_or_gripper_open_ticks": 30, "settle_ticks": 15,
    "nominal_force_or_open_duration_s": 1.0, "settle_duration_s": .5,
    "B_gripper_open_target_rad": .22,
    "hold": "copy actual boundary12 actuator targets; change B gripper only in B5 disturbance",
    "sham": "same45 control ticks, zero force, retain every saved actuator target",
    "evaluator_cadence": "once after each30Hz control step;500Hz physics with saved credit",
    "timers": "preserve absolute episode and step timers; intervention consumes time and steps",
    "selection": "single prospective kernel evaluated on all ten seeds; no model predictions",
    "parameter_basis": "force sign from joint geometry;1N magnitude is commissioning candidate, not a learned/calibrated threshold; B target/durations inherited draft",
    "yield_rule": "retain every assigned seed; no replacement or resampling",
    "readiness_yield_requirement": "at least8/10 valid-sham/isolated-target-loss pairs per boundary; every source-valid sham preserves validity; repeated kernels exact. This prospective feasibility screen corresponds to approximately40of50 planned pairs, not a statistical guarantee or model-performance criterion.",
    "yield_limit": "Ten commissioning seeds cannot guarantee study yield; retain unreached/mixed/history-only states and report all denominators regardless of screen result.",
}


def require_pass(path):
    report = json.loads(path.read_text())
    if report.get("passed") is not True:
        raise RuntimeError(f"Required state-harness audit did not pass: {path}")
    return {"path": str(path.relative_to(ROOT)), "sha256": digest(path.read_bytes())}


def commission(directory, validation_path, state_audit_path):
    prerequisites = {"trajectory_validation": require_pass(validation_path),
                     "immediate_state_audit": require_pass(state_audit_path)}
    directory.mkdir(parents=True, exist_ok=False)
    source_paths = [Path(__file__), ROOT / "scripts/useful_veto_harness.py"]
    write_new(directory / "plan.json", {
        "kind": "commissioning_not_efficacy", "seeds": list(COMMISSIONING_SEEDS),
        "boundaries": [3, 5], "kernel": KERNEL, "prerequisites": prerequisites,
        "source_sha256": {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in source_paths},
        "no_model_inference": True, "no_training": True, "no_study_seeds": True,
        "physical_predicates": "prospectively defined in useful_veto_harness.prerequisite_state",
        "sham_equivalence_definition": "equal elapsed clocks/actions/evaluator cadence; zero-force repeat bitwise replay; no newly invalid prerequisite in source-valid shams. NOT equality to zero-delay physics.",
    })
    began = time.monotonic()
    records, blinded = [], []
    for seed in COMMISSIONING_SEEDS:
        source = Session(seed, pause_targets=(3, 5))
        try:
            for boundary in (3, 5):
                status = source.run()
                if status != "paused" or source.paused_boundary != boundary:
                    row = {"seed": seed, "boundary": boundary, "status": "boundary_unreached",
                           "source_outcome": source.outcome(), "source_run_status": status}
                    records.append(row)
                    write_new(directory / f"seed_{seed}_boundary_{boundary}_unreached.json", row)
                    # No replacement; subsequent target is also explicitly unreached.
                    if boundary == 3:
                        row5 = {**row, "boundary": 5}
                        records.append(row5)
                        write_new(directory / f"seed_{seed}_boundary_5_unreached.json", row5)
                    break
                payload = serialize(source)
                snapshot_hash = digest(payload)
                baseline = prerequisite_state(source, boundary)
                baseline_id = digest(f"mise-commission-v1/{seed}/{boundary}/source".encode())[:16]
                baseline_image = save_native_rgb(directory / "native_rgb" / f"{baseline_id}.png", source)
                blinded.append({"annotation_id": baseline_id, "boundary": boundary, "image": baseline_image})
                signatures = {}
                for label, disturbed in (("equal_duration_sham", False), ("physical_disturbance", True)):
                    clone = restore(payload, snapshot_hash)
                    try:
                        clone.pause_targets.clear()  # force schedule-only continuation through later boundaries
                        generation = intervene(clone, boundary, disturbed=disturbed,
                                               drawer_force=KERNEL["drawer_closing_generalized_force_N"],
                                               force_ticks=30, settle_ticks=15)
                        annotation_id = digest(f"mise-commission-v1/{seed}/{boundary}/{label}".encode())[:16]
                        frame = save_native_rgb(directory / "native_rgb" / f"{annotation_id}.png", clone)
                        blinded.append({"annotation_id": annotation_id, "boundary": boundary, "image": frame})
                        record = {"seed": seed, "boundary": boundary, "assignment": label,
                                  "kind": "intervention_generation_not_monitor_efficacy",
                                  "source_snapshot_sha256": snapshot_hash,
                                  "snapshot_retention": "matched compressed bytes held in memory, not archived; source replay recipe retained",
                                  "source_predicates": baseline, "source_native_rgb": baseline_image,
                                  "annotation_id": annotation_id, "native_rgb": frame,
                                  "generation": generation, "state_at_authorization": state_record(clone)}
                        # Seal truth and native image BEFORE any downstream outcome.
                        write_new(directory / f"seed_{seed}_boundary_{boundary}_{label}_state.json", record)
                        signatures[label] = digest(json_bytes({"generation": generation, "state": state_record(clone)}))
                        run_status = clone.run()
                        record["schedule_only_continuation"] = {"run_status": run_status,
                                                                "outcome": clone.outcome(),
                                                                "trace_sha256": digest(json_bytes(clone.trace)),
                                                                "used_for_validity_label": False}
                        records.append(record)
                        write_new(directory / f"seed_{seed}_boundary_{boundary}_{label}_continuation.json",
                                  record["schedule_only_continuation"])
                        print(f"commissioning seed={seed} boundary={boundary} assignment={label} truth={generation['after']['status']}", flush=True)
                    finally:
                        clone.close()
                # Independent sham repeat checks state and clock equality, no
                # extra downstream run or model evaluation is needed.
                for repeat_label, repeat_disturbed in (("equal_duration_sham", False), ("physical_disturbance", True)):
                    repeat = restore(payload, snapshot_hash)
                    try:
                        repeat.pause_targets.clear()
                        result = intervene(repeat, boundary, disturbed=repeat_disturbed, drawer_force=-1.0,
                                           force_ticks=30, settle_ticks=15)
                        signature = digest(json_bytes({"generation": result, "state": state_record(repeat)}))
                        comparison = {"seed": seed, "boundary": boundary, "assignment": repeat_label,
                                      "passed": signature == signatures[repeat_label],
                                      "first_sha256": signatures[repeat_label], "repeated_sha256": signature}
                        write_new(directory / f"seed_{seed}_boundary_{boundary}_{repeat_label}_replay.json", comparison)
                        if not comparison["passed"]:
                            raise RuntimeError("Intervention/sham replay divergence: stop commissioning")
                    finally:
                        repeat.close()
        finally:
            source.close()
    # Opaque ID ordering avoids revealing alternating assignment/source rows.
    write_new(directory / "blinded_observability_manifest.json", {
        "blinding": "nativeRGB+boundary only; no assignments, privileged truth, predictions, or outcomes",
        "records": sorted(blinded, key=lambda row: row["annotation_id"]),
    })
    write_new(directory / "generation_summary.json", {
        "kind": "commissioning_not_research_efficacy", "kernel": KERNEL,
        "seeds": list(COMMISSIONING_SEEDS), "records": records,
        "wall_seconds": time.monotonic() - began,
        "model_inference_calls": 0, "training_runs": 0, "study_seed_runs": 0,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--state-audit", type=Path, required=True)
    args = parser.parse_args()
    commission(args.output_directory.resolve(), args.validation.resolve(), args.state_audit.resolve())


if __name__ == "__main__":
    main()
