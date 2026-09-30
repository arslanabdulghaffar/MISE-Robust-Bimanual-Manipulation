"""One authorized useful-veto source per fresh process; never replay a source.

Native simulator imports happen only after the recovery guard and exclusive
worker-start record. Durable snapshots are diagnostic evidence, not resume
permission. The parent alone may mark completion after this process exits.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = ROOT / "artifacts/research/reviewer_useful_veto_recovery_v1"
CONDITIONS = ("equal_duration_sham", "physical_disturbance")
SEEDS = {"commissioning": tuple(range(99101, 99111)), "study": tuple(range(11025, 11051))}


def rss_bytes():
    """Read self-only telemetry; no sampling or attachment to another process."""
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError):
        pass
    return None


def peak_rss_bytes():
    # This frozen execution platform is Linux, where ru_maxrss is KiB.
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024


def source_directory(mode, seed):
    if mode not in SEEDS or type(seed) is not int or seed not in SEEDS[mode]:
        raise PermissionError("Only reserved commissioning or untouched recovery study seeds are authorized")
    return NAMESPACE / ("commissioning" if mode == "commissioning" else "physical_states") / f"source_{seed}"


def load_science(mode, guard):
    """Called only after authorization; no policy/checkpoint imports or calls."""
    import useful_veto_harness as frozen
    import useful_veto_study_harness as study
    from collect_useful_veto_study import check_intervention, close_session, legal_state, missing_row, opaque_id

    environment = {"python": platform.python_version(), "mujoco": frozen.mujoco.__version__,
                   "numpy": str(frozen.np.__version__), "render_backend": os.environ.get("MUJOCO_GL")}
    expected = json.loads((ROOT / "artifacts/research/useful_veto_commissioning_v1/harness_validation_03/plan.json").read_text())["environment"]
    if environment != expected:
        raise ValueError("Physical software/render backend differs from frozen commissioning")
    if mode == "study":
        authorization = guard["study_authorization"]
        create = lambda seed: study.StudySession(seed, authorization=authorization, pause_targets=(3, 5))
        restore = lambda payload, digest: study.restore_study(payload, digest, authorization=authorization)
    else:
        create = lambda seed: frozen.Session(seed, pause_targets=(3, 5))
        restore = frozen.restore
    return SimpleNamespace(create=create, restore=restore, environment=environment,
        serialize=frozen.serialize, digest=frozen.digest, json_bytes=frozen.json_bytes,
        state_record=frozen.state_record, prerequisite_state=frozen.prerequisite_state,
        intervene=frozen.intervene, save_native_rgb=frozen.save_native_rgb,
        check_intervention=check_intervention, close_session=close_session,
        legal_state=legal_state, missing_row=missing_row, opaque_id=opaque_id)


def publish_native_rgb(directory, annotation_id, session, *, science, common):
    """Preserve frozen PNG encoding, then atomically publish exact encoded bytes."""
    image_dir = directory / "native_rgb"
    final = image_dir / f"{annotation_id}.png"
    pending = image_dir / f".{annotation_id}.pending.png"
    if final.exists() or final.is_symlink() or pending.exists() or pending.is_symlink():
        raise FileExistsError("Native image publication would reuse existing evidence")
    image = science.save_native_rgb(pending, session)  # Original one-render, native-256 encoder.
    encoded = pending.read_bytes()
    if hashlib.sha256(encoded).hexdigest() != image["sha256"]:
        raise ValueError("Native PNG bytes changed before atomic publication")
    common.atomic_write(final, encoded)
    result = {**image, "path": common.relative(final)}
    common.native_verify(result)
    # This worker-created temporary has an already durable, verified identical
    # final copy. Never delete any pre-existing evidence or diagnostic snapshot.
    pending.unlink()
    return result


def collect_one_source(seed, *, mode, directory, guard, science, common):
    """Single-source scientific core; dependencies are replaceable by pure mocks.

    Parent-created claim and worker-start files already exist. Unexpected errors
    propagate: never fabricate a physical outcome or continue an interrupted
    source. The outer worker records infrastructure failure and exits nonzero.
    """
    if directory.resolve() != source_directory(mode, seed).resolve():
        raise PermissionError("Source output directory differs from the fixed recovery namespace")
    records, blinded = [], []
    source_record = {"seed": seed, "boundaries": [], "wall_seconds": None}
    source = None
    source_error = None
    began = time.monotonic()

    def save_accounting(row):
        path = directory / f"seed_{row['seed']}_boundary_{row['boundary']}_{row['assignment']}_state.json"
        common.atomic_write(path, row)
        row["sealed_state"] = {"path": common.relative(path), "sha256": common.sha256(path)}
        records.append(row)

    try:
        source = science.create(seed)
        for boundary in (3, 5):
            run_status = source.run()
            if run_status != "paused" or source.paused_boundary != boundary:
                for unreached in ((3, 5) if boundary == 3 else (5,)):
                    for assignment in CONDITIONS:
                        save_accounting(science.missing_row(seed, unreached, assignment, "boundary_unreached",
                            "source_did_not_reach_authorization_boundary", source_run_status=run_status,
                            source_outcome=source.outcome()))
                break
            source_state = science.state_record(source)
            science.legal_state(source_state, boundary)
            payload = science.serialize(source)
            snapshot_sha = science.digest(payload)
            snapshot_path = directory / f"source_boundary_{boundary}.snapshot.pkl.gz"
            common.atomic_write(snapshot_path, payload)  # Must fsync before any restore/branch.
            if common.sha256(snapshot_path) != snapshot_sha:
                raise ValueError("Diagnostic snapshot did not persist unchanged")
            snapshot = {"path": common.relative(snapshot_path), "sha256": snapshot_sha, "bytes": len(payload),
                "purpose": "diagnostic_provenance_only", "replay_authorized": False,
                "payload_git_archival": False, "durable_before_branches": True}
            common.atomic_write(directory / f"source_boundary_{boundary}.snapshot.json", snapshot)
            baseline = science.prerequisite_state(source, boundary)
            source_id = science.opaque_id(seed, boundary, "source")
            source_image = publish_native_rgb(directory, source_id, source, science=science, common=common)
            blinded.append({"annotation_id": source_id, "boundary": boundary, "image": source_image})
            source_record["boundaries"].append({"boundary": boundary, "state": source_state,
                "predicates": baseline, "native_rgb": source_image, "snapshot_sha256": snapshot_sha,
                "diagnostic_snapshot": snapshot})
            for assignment in CONDITIONS:
                clone, branch_error = None, None
                branch_began = time.monotonic()
                try:
                    clone = science.restore(payload, snapshot_sha)
                    if science.state_record(clone) != source_state:
                        raise RuntimeError("Immediate restored state differs from source")
                    clone.pause_targets.clear()
                    generation = science.intervene(clone, boundary, disturbed=assignment == CONDITIONS[1],
                        drawer_force=-1.0, force_ticks=30 if boundary == 3 else 6,
                        settle_ticks=15 if boundary == 3 else 9)
                    science.check_intervention(generation, boundary, assignment)
                    state = science.state_record(clone)
                    legal = science.legal_state(state, boundary)
                    annotation_id = science.opaque_id(seed, boundary, assignment)
                    frame = publish_native_rgb(directory, annotation_id, clone, science=science, common=common)
                    blinded.append({"annotation_id": annotation_id, "boundary": boundary, "image": frame})
                    row = {"seed": seed, "boundary": boundary, "assignment": assignment,
                        "generation_status": "generated", "annotation_id": annotation_id,
                        "source_snapshot_sha256": snapshot_sha, "source_state": source_state,
                        "source_predicates": baseline, "source_native_rgb": source_image,
                        "native_rgb": frame, "generation": generation,
                        "state_at_authorization": state, "authorization_contract": legal,
                        "state_sha256": science.digest(science.json_bytes(state)),
                        "generation_wall_seconds": time.monotonic() - branch_began}
                    save_accounting(row)  # Independent physical evidence durable before continuation.
                    continued = time.monotonic()
                    continuation_status = clone.run()
                    continuation = {"status": "observed", "run_status": continuation_status, "attempted": True,
                        "outcome": clone.outcome(), "trace_sha256": science.digest(science.json_bytes(clone.trace)),
                        "used_for_validity_label": False, "wall_seconds": time.monotonic() - continued}
                    if continuation_status not in ("terminal", "budget"):
                        raise RuntimeError("An unpaused continuation ended outside the frozen terminal/budget contract")
                    row["schedule_only_continuation"] = continuation
                    common.atomic_write(directory / f"seed_{seed}_boundary_{boundary}_{assignment}_continuation.json", continuation)
                except BaseException as exc:
                    branch_error = exc
                    raise
                finally:
                    science.close_session(clone, "clone", branch_error)
            del payload
        if source.paused_boundary == 5 and not source.controller.done and not source.controller.failed_reason:
            source_record["final_run_status"] = source.run()
        source_record["outcome"] = source.outcome()
        source_record["trace_sha256"] = science.digest(science.json_bytes(source.trace))
        source_record["trace_length"] = len(source.trace)
        source_record["authorization_boundaries"] = source.boundaries
        source_record["boundaries_sha256"] = science.digest(science.json_bytes(source.boundaries))
    except BaseException as exc:
        source_error = exc
        raise
    finally:
        science.close_session(source, "source", source_error)
    source_record["wall_seconds"] = time.monotonic() - began
    expected = {(seed, boundary, assignment) for boundary in (3, 5) for assignment in CONDITIONS}
    if len(records) != 4 or {(r["seed"], r["boundary"], r["assignment"]) for r in records} != expected:
        raise RuntimeError("One-source assigned population accounting is incomplete")
    for row in records:
        if row["generation_status"] == "generated" and row.get("schedule_only_continuation", {}).get("status") != "observed":
            raise RuntimeError("Generated candidate state lacks a completed recorded continuation")
    source_path = directory / f"source_{seed}.json"
    common.atomic_write(source_path, source_record)
    return {"records": records, "blinded_records": blinded,
        "source_file": {"path": common.relative(source_path), "sha256": common.sha256(source_path)}}


def failure_kind(exc):
    return "harness_integrity_failure" if isinstance(exc, (RuntimeError, ValueError, PermissionError, FileExistsError, KeyError, TypeError, AssertionError)) else "technical_worker_failure"


def run_worker(args, *, common=None, science_loader=load_science):
    if common is None:
        import useful_veto_recovery_common as common
    directory = source_directory(args.mode, args.seed)
    # The root-owned guard verifies amendment/protocol/source/claim authority.
    guard = common.authorize_worker(args.amendment, args.protocol, mode=args.mode,
        seed=args.seed, acknowledged=args.acknowledge_authorized_recovery)
    if not directory.is_dir() or directory.is_symlink():
        raise PermissionError("Parent must exclusively claim the source directory before worker launch")
    claim = json.loads((directory / "claim.json").read_text())
    if claim.get("seed") != args.seed or claim.get("mode") != args.mode:
        raise PermissionError("Parent source claim disagrees with worker identity")
    began = time.monotonic()
    started = datetime.now(timezone.utc).isoformat()
    start_rss = rss_bytes()
    common.atomic_write(directory / "worker_started.json", {"seed": args.seed, "mode": args.mode,
        "worker_pid": os.getpid(), "started_utc": started, "starting_rss_bytes": start_rss,
        "guard_provenance": guard["provenance"], "no_replay": True, "model_inference_calls": 0})
    try:
        science = science_loader(args.mode, guard)
        result = collect_one_source(args.seed, mode=args.mode, directory=directory,
            guard=guard, science=science, common=common)
        telemetry = {"seed": args.seed, "mode": args.mode, "worker_pid": os.getpid(),
            "started_utc": started, "starting_rss_bytes": start_rss,
            "peak_rss_bytes": peak_rss_bytes(), "ending_rss_bytes": rss_bytes(),
            "elapsed_seconds": time.monotonic() - began, "status": "normal_worker_finalization",
            "measurement_scope": "worker process, after session close and before process exit; actual exit and container memory recorded by parent",
            "model_inference_calls": 0, "environment": science.environment}
        common.atomic_write(directory / "worker_telemetry.json", telemetry)
        files = {common.relative(path): common.sha256(path) for path in sorted(directory.rglob("*")) if path.is_file()}
        if any(Path(path).name.startswith(".") for path in files):
            raise RuntimeError("Unfinalized temporary source files prevent candidate publication")
        candidate = {"schema_version": "mise.useful-veto.recovery-candidate.v1", "seed": args.seed, "mode": args.mode,
            "status": "candidate_pending_parent_exit_validation", "files": files, **result,
            "assigned_state_slots": 4, "model_inference_calls": 0,
            "diagnostic_snapshots_replay_authorized": False,
            "guard_provenance": guard["provenance"], "completion_marker_owner": "parent_after_normal_exit"}
        common.atomic_write(directory / "candidate_manifest.json", candidate)
        common.candidate_verify(directory, args.seed)
        return 0
    except BaseException as exc:
        failure = {"schema_version": "mise.useful-veto.recovery-worker-failure.v1", "seed": args.seed,
            "mode": args.mode, "worker_pid": os.getpid(), "failure_kind": failure_kind(exc),
            "error": f"{type(exc).__name__}: {exc}", "model_inference_calls": 0,
            "action": "preserve_all_evidence_no_replay_parent_accounts_technical_missingness",
            "elapsed_seconds": time.monotonic() - began}
        if not (directory / "worker_failure.json").exists():
            common.atomic_write(directory / "worker_failure.json", failure)
        if not (directory / "worker_telemetry.json").exists():
            common.atomic_write(directory / "worker_telemetry.json", {**failure, "started_utc": started,
                "starting_rss_bytes": start_rss, "peak_rss_bytes": peak_rss_bytes(), "ending_rss_bytes": rss_bytes(),
                "status": "failed_worker_finalization",
                "measurement_scope": "worker-only; parent records actual exit and container memory"})
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=tuple(SEEDS), required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--amendment", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=ROOT / "eval/research/useful_veto_protocol_final.yaml")
    parser.add_argument("--acknowledge-authorized-recovery", action="store_true")
    return run_worker(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
