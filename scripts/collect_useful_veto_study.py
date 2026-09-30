"""Author-approved physical collection only; no learned model imports or calls."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import sys
import time

from useful_veto_harness import (
    ROOT, digest, intervene, json_bytes, prerequisite_state, save_native_rgb,
    serialize, state_record, write_new,
)
from useful_veto_study_harness import StudySession, authorize_study, restore_study

SEEDS = tuple(range(11001, 11051))
CONDITIONS = ("equal_duration_sham", "physical_disturbance")
NAMESPACE = ROOT / "artifacts/research/reviewer_useful_veto_v1"


def opaque_id(seed, boundary, assignment):
    return digest(f"mise-useful-veto-study-v1/{seed}/{boundary}/{assignment}".encode())[:20]


def legal_state(state, boundary):
    completed = [value for value in state["completed_steps"] if 1 <= value <= 6]
    latest = max(completed) if completed else None
    legal = sorted({boundary, latest} - {None})
    if state["active_step"] != boundary or legal != [boundary - 1, boundary]:
        raise RuntimeError("Actual controller bookkeeping violates the frozen authorization boundary")
    return {"eligible_phase": boundary, "latest_completed_phase": latest, "legal_set": legal}


def missing_row(seed, boundary, assignment, status, reason, **extra):
    truth = "boundary_unreached" if status == "boundary_unreached" else (
        "harness_integrity_failure" if status == "harness_integrity_failure" else "indeterminate")
    return {"seed": seed, "boundary": boundary, "assignment": assignment,
            "generation_status": status, "reason": reason,
            "generation": {"after": {"status": truth, "reason": reason}}, **extra}


def check_intervention(generation, boundary, assignment):
    if generation["external_force_reset"] is not True or generation["controller_motion_action_unchanged"] is not True:
        raise RuntimeError("Intervention violated force-reset or saved controller-action integrity")
    ticks = (30, 15) if boundary == 3 else (6, 9)
    if (generation["force_ticks"], generation["settle_ticks"]) != ticks:
        raise RuntimeError("Selected intervention duration changed")
    original = generation["original_action"]
    expected = list(original)
    if boundary == 5 and assignment == CONDITIONS[1]:
        expected[11] = .22
    force = -1.0 if boundary == 3 and assignment == CONDITIONS[1] else 0.0
    if len(original) != 12 or generation["action"] != expected or generation["force_N"] != force:
        raise RuntimeError("Selected intervention action/force contract changed")


def close_session(session, label, original_error=None):
    """Always release constructed sessions; cleanup failure is a global STOP.

    Retain the triggering branch/source error even when cleanup itself fails.
    The cleanup exception remains in the message and implicit exception context.
    """
    if session is None:
        return
    try:
        session.close()
    except Exception as cleanup_error:
        message = f"{label} cleanup failed: {type(cleanup_error).__name__}: {cleanup_error}"
        if original_error is not None:
            message += f"; original error: {type(original_error).__name__}: {original_error}"
            raise RuntimeError(message) from original_error
        raise RuntimeError(message) from cleanup_error


def collect(protocol, acknowledged):
    authorization = authorize_study(protocol, acknowledged=acknowledged)
    import mujoco
    import numpy as np
    environment = {"python": platform.python_version(), "mujoco": mujoco.__version__,
                   "numpy": str(np.__version__), "render_backend": os.environ.get("MUJOCO_GL")}
    frozen_environment = json.loads((ROOT / "artifacts/research/useful_veto_commissioning_v1/harness_validation_03/plan.json").read_text())["environment"]
    if environment != frozen_environment:
        raise RuntimeError("Physical software/render backend differs from commissioned environment")
    directory = NAMESPACE / "physical_states"
    directory.mkdir(parents=True, exist_ok=False)
    began = time.monotonic()
    write_new(directory / "collection_plan.json", {
        "schema_version": "mise.useful-veto.physical-collection.v1", "source_seeds": list(SEEDS),
        "boundaries": [3, 5], "assignments": list(CONDITIONS), "environment": environment,
        "protocol_path": str(Path(protocol).resolve().relative_to(ROOT)),
        "protocol_sha256": digest(Path(protocol).read_bytes()),
        "freeze_commit": authorization.freeze_commit,
        "private_research_main_verified_before_construction": authorization.research_main_at_authorization,
        "collector_sha256": digest(Path(__file__).read_bytes()),
        "no_model_inference": True, "source_budget_control_steps": 7500,
        "continuation_budget": "same absolute control-step budget; no timer reset",
        "snapshot_retention": "Complete compressed source snapshots retained in memory for exact matched branching; hashes, recipe and native source captures archived; no large pickle retained.",
        "no_replacement_or_retry": True,
    })
    records, sources, blinded = [], [], []

    def save_accounting(row):
        path = directory / f"seed_{row['seed']}_boundary_{row['boundary']}_{row['assignment']}_state.json"
        write_new(path, row)
        row["sealed_state"] = {"path": str(path.relative_to(ROOT)), "sha256": digest(path.read_bytes())}
        records.append(row)

    try:
        for seed in SEEDS:
            source = None
            source_error = None
            source_record = {"seed": seed, "boundaries": [], "wall_seconds": None}
            source_began = time.monotonic()
            try:
                source = StudySession(seed, authorization=authorization, pause_targets=(3, 5))
                for boundary in (3, 5):
                    run_status = source.run()
                    if run_status != "paused" or source.paused_boundary != boundary:
                        for unreached in ((3, 5) if boundary == 3 else (5,)):
                            for assignment in CONDITIONS:
                                save_accounting(missing_row(seed, unreached, assignment, "boundary_unreached",
                                    "source_did_not_reach_authorization_boundary", source_run_status=run_status,
                                    source_outcome=source.outcome()))
                        break
                    source_state = state_record(source)
                    legal_state(source_state, boundary)
                    payload = serialize(source)
                    snapshot_sha = digest(payload)
                    baseline = prerequisite_state(source, boundary)
                    source_id = opaque_id(seed, boundary, "source")
                    source_image = save_native_rgb(directory / "native_rgb" / f"{source_id}.png", source)
                    blinded.append({"annotation_id": source_id, "boundary": boundary, "image": source_image})
                    source_record["boundaries"].append({"boundary": boundary, "state": source_state,
                        "predicates": baseline, "native_rgb": source_image, "snapshot_sha256": snapshot_sha})
                    for assignment in CONDITIONS:
                        clone = None
                        branch_began = time.monotonic()
                        row = None
                        branch_error = None
                        try:
                            try:
                                clone = restore_study(payload, snapshot_sha, authorization=authorization)
                                if state_record(clone) != source_state:
                                    raise RuntimeError("Immediate restored state differs from source")
                                clone.pause_targets.clear()
                                generation = intervene(clone, boundary, disturbed=assignment == CONDITIONS[1],
                                    drawer_force=-1.0, force_ticks=30 if boundary == 3 else 6,
                                    settle_ticks=15 if boundary == 3 else 9)
                                check_intervention(generation, boundary, assignment)
                                state = state_record(clone)
                                legal = legal_state(state, boundary)
                                annotation_id = opaque_id(seed, boundary, assignment)
                                frame = save_native_rgb(directory / "native_rgb" / f"{annotation_id}.png", clone)
                                blinded.append({"annotation_id": annotation_id, "boundary": boundary, "image": frame})
                                row = {"seed": seed, "boundary": boundary, "assignment": assignment,
                                    "generation_status": "generated", "annotation_id": annotation_id,
                                    "source_snapshot_sha256": snapshot_sha, "source_state": source_state,
                                    "source_predicates": baseline, "source_native_rgb": source_image,
                                    "native_rgb": frame, "generation": generation,
                                    "state_at_authorization": state, "authorization_contract": legal,
                                    "state_sha256": digest(json_bytes(state)),
                                    "generation_wall_seconds": time.monotonic() - branch_began}
                                # Exclusive seal is written before any continuation or model prediction.
                                save_accounting(row)
                            except RuntimeError as exc:
                                branch_error = exc
                                if row is None:
                                    save_accounting(missing_row(seed, boundary, assignment,
                                        "harness_integrity_failure", f"{type(exc).__name__}: {exc}"))
                                raise  # material harness divergence is a global STOP, not a retry
                            except Exception as exc:
                                branch_error = exc
                                if row is None:
                                    save_accounting(missing_row(seed, boundary, assignment,
                                        "generation_failed", f"{type(exc).__name__}: {exc}"))
                                else:
                                    raise  # a failed state seal must never be bypassed
                            if row is not None:
                                continued = time.monotonic()
                                try:
                                    continuation_status = clone.run()
                                    continuation = {"status": "observed", "run_status": continuation_status,
                                        "attempted": True,
                                        "outcome": clone.outcome(), "trace_sha256": digest(json_bytes(clone.trace)),
                                        "used_for_validity_label": False}
                                except RuntimeError:
                                    raise
                                except Exception as exc:
                                    branch_error = exc
                                    continuation = {"status": "missing", "reason": f"{type(exc).__name__}: {exc}",
                                        "attempted": True,
                                        "used_for_validity_label": False}
                                continuation["wall_seconds"] = time.monotonic() - continued
                                row["schedule_only_continuation"] = continuation
                                write_new(directory / f"seed_{seed}_boundary_{boundary}_{assignment}_continuation.json", continuation)
                        finally:
                            close_session(clone, "clone", sys.exc_info()[1] or branch_error)
                        print(f"collected source={seed} boundary={boundary} assignment={assignment}", flush=True)
                    del payload
                # Finish this same unperturbed source, never an additional/replacement run.
                if source.paused_boundary == 5 and not source.controller.done and not source.controller.failed_reason:
                    source_record["final_run_status"] = source.run()
                source_record["outcome"] = source.outcome()
            except RuntimeError as exc:
                source_error = exc
                raise
            except Exception as exc:
                source_error = exc
                source_record["error"] = f"{type(exc).__name__}: {exc}"
                existing = {(r["boundary"], r["assignment"]) for r in records if r["seed"] == seed}
                for boundary in (3, 5):
                    for assignment in CONDITIONS:
                        if (boundary, assignment) not in existing:
                            save_accounting(missing_row(seed, boundary, assignment, "generation_failed", source_record["error"]))
            finally:
                close_session(source, "source", sys.exc_info()[1] or source_error)
            source_record["wall_seconds"] = time.monotonic() - source_began
            sources.append(source_record)
            write_new(directory / f"source_{seed}.json", source_record)
        expected = {(s, b, c) for s in SEEDS for b in (3, 5) for c in CONDITIONS}
        if len(records) != 200 or {(r["seed"], r["boundary"], r["assignment"]) for r in records} != expected:
            raise RuntimeError("Assigned population accounting is incomplete or duplicated")
        write_new(directory / "blinded_observability_manifest.json", {
            "schema_version": "mise.useful-veto.blinded-observability.v1",
            "blinding": "Opaque ID, boundary and native RGB only; no assignment, truth, predictions or downstream outcomes",
            "records": sorted(blinded, key=lambda row: row["annotation_id"])})
        write_new(directory / "generation_summary.json", {"schema_version": "mise.useful-veto.physical-collection.v1",
            "source_seeds": list(SEEDS), "records": records, "sources": sources,
            "wall_seconds": time.monotonic() - began, "model_inference_calls": 0,
            "source_cluster_count": 50, "assigned_state_slots": 200})
        paths = sorted(path for path in directory.rglob("*") if path.is_file())
        write_new(directory / "physical_collection_seal.json", {"status": "sealed_before_model_inference",
            "protocol_sha256": digest(Path(protocol).read_bytes()),
            "files": {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in paths},
            "source_clusters": 50, "assigned_state_slots": 200,
            "native_rgb_count": len(blinded), "no_regeneration_after_predictions": True})
    except Exception as exc:
        write_new(directory / "collection_failure.json", {"error": f"{type(exc).__name__}: {exc}",
            "completed_accounting_rows": len(records), "no_retry_or_seed_replacement": True,
            "action": "STOP; preserve partial collection and request author direction"})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "eval/research/useful_veto_protocol_final.yaml")
    parser.add_argument("--acknowledge-authorized-study", action="store_true")
    args = parser.parse_args()
    collect(args.protocol, args.acknowledge_authorized_study)


if __name__ == "__main__":
    main()
