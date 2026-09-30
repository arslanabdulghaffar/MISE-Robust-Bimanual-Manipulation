"""Read-only commissioning parity and post-exit lifecycle verifier.

Only reserved commissioning sources 99101..99110 are accepted. No simulator,
controller, learned runtime, pickle loader, worker or Git command is invoked.
Each new branch is compared to both archived exact replay signatures; no extra
simulation is requested. JSON is returned/printed, never written by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from run_useful_veto_recovery_source import validate_memory

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "artifacts/research/reviewer_useful_veto_recovery_v1/commissioning"
REFERENCE = "artifacts/research/useful_veto_commissioning_v1"
SEEDS = tuple(range(99101, 99111))
CONDITIONS = ("equal_duration_sham", "physical_disturbance")
BOUNDS = {"parent_rss_delta_bytes": 32 * 1024**2,
          "container_anon_delta_bytes": 512 * 1024**2,
          "container_current_delta_bytes": 1024**3,
          "minimum_container_headroom_bytes": 8 * 1024**3,
          "cohort_anon_delta_bytes": 512 * 1024**2}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha256(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def read(path):
    def object_pairs(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, f"Duplicate JSON field {key}: {path}")
            value[key] = item
        return value
    def nonfinite(value):
        raise ValueError(f"Non-finite JSON constant {value}: {path}")
    return json.loads(Path(path).read_text(), object_pairs_hook=object_pairs, parse_constant=nonfinite)


def exact(left, right, label):
    require(json_bytes(left) == json_bytes(right), f"Exact commissioning parity failed: {label}")


def bound_path(root, relative, *, directory=None):
    require(isinstance(relative, str) and relative, "Missing repository-relative evidence path")
    path = Path(relative)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == relative,
            f"Noncanonical evidence path: {relative}")
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root) and (root / path).is_file(), f"Missing/escaped evidence file: {relative}")
    require(not (root / path).is_symlink(), f"Symlinked evidence file: {relative}")
    if directory is not None:
        require(resolved.is_relative_to(directory), f"Evidence escaped source directory: {relative}")
    return resolved


def verify_hash(path, expected):
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected), f"Invalid SHA256: {path}")
    actual = sha256(path)
    require(actual == expected, f"Evidence SHA256 mismatch: {path}")
    return actual


def native_image(root, metadata, *, directory=None):
    path = bound_path(root, metadata["path"], directory=directory)
    verify_hash(path, metadata["sha256"])
    require(metadata["dimensions"] == [256, 256], "Native dimensions metadata differs")
    from PIL import Image
    with Image.open(path) as frame:
        require(frame.format == "PNG" and frame.mode == "RGB" and frame.size == (256, 256),
                "Commissioning input is not original native 256x256 RGB PNG")
        require(hashlib.sha256(frame.tobytes()).hexdigest() == metadata["pixel_sha256"], "Native decoded pixels changed")
    return path


def compare_branch(reference_state, state, reference_continuation, continuation, archived_replay):
    """Pure exact scientific comparison; operational wrappers are kept separate."""
    for key in ("seed", "boundary", "assignment", "source_predicates", "generation", "state_at_authorization"):
        exact(reference_state[key], state[key], key)
    for key in ("run_status", "outcome", "trace_sha256", "used_for_validity_label"):
        exact(reference_continuation[key], continuation[key], "continuation." + key)
    require(continuation["used_for_validity_label"] is False and continuation.get("status") == "observed"
            and continuation.get("attempted") is True, "Continuation isolation/status changed")
    require(continuation["run_status"] in {"terminal", "budget"}, "Continuation did not reach a registered terminal/budget endpoint")
    signature = hashlib.sha256(json_bytes({"generation": state["generation"], "state": state["state_at_authorization"]})).hexdigest()
    require(archived_replay.get("passed") is True, "Archived replay did not pass")
    for key in ("seed", "boundary", "assignment"):
        exact(archived_replay[key], state[key], "archived_replay." + key)
    require(signature == archived_replay["first_sha256"] == archived_replay["repeated_sha256"],
            "Fresh branch differs from one or both archived deterministic replicas")
    for key in ("native_rgb", "source_native_rgb"):
        exact(reference_state[key]["pixel_sha256"], state[key]["pixel_sha256"], key + ".pixel_sha256")
        exact(reference_state[key]["dimensions"], state[key]["dimensions"], key + ".dimensions")
    require(hashlib.sha256(json_bytes(state["state_at_authorization"])).hexdigest() == state["state_sha256"],
            "New state digest does not match canonical saved state")
    return {"passed": True, "replay_signature_sha256": signature,
            "whole_generation_exact": True, "whole_authorization_state_exact": True,
            "whole_source_predicates_exact": True, "continuation_outcome_and_trace_exact": True,
            "source_and_branch_native_pixels_exact": True, "matches_both_archived_replay_signatures": True}


def positive_integer(value, label, *, zero_allowed=False):
    require(type(value) is int and value >= (0 if zero_allowed else 1), f"Invalid integer telemetry: {label}")


def check_telemetry(completion, started, worker):
    require(completion.get("status") == "complete" and completion.get("worker_exit_code") == 0,
            "Worker did not exit normally before completion")
    require(completion.get("worker_absent_after_wait") is True and completion.get("finalized_after_worker_exit") is True,
            "Completion is not post-exit finalized")
    require(worker.get("status") == "normal_worker_finalization", "Worker cleanup/finalization did not finish normally")
    telemetry = completion["telemetry"]
    pid = completion["worker_pid"]
    positive_integer(pid, "worker_pid")
    for record in (started, worker, telemetry):
        require(record.get("worker_pid") == pid, "Worker PID provenance mismatch")
    require(telemetry.get("worker_exit_code") == 0, "Telemetry records nonzero worker exit")
    for key in ("worker_starting_rss_bytes", "worker_peak_rss_bytes", "worker_ending_rss_bytes",
                "parent_rss_before", "parent_rss_after"):
        positive_integer(telemetry[key], key)
    exact(telemetry["worker_starting_rss_bytes"], started["starting_rss_bytes"], "starting RSS")
    exact(telemetry["worker_starting_rss_bytes"], worker["starting_rss_bytes"], "worker starting RSS")
    exact(telemetry["worker_ending_rss_bytes"], worker["ending_rss_bytes"], "worker ending RSS")
    positive_integer(worker["peak_rss_bytes"], "worker peak RSS")
    require(telemetry["worker_peak_rss_bytes"] >= max(telemetry["worker_starting_rss_bytes"],
            telemetry["worker_ending_rss_bytes"], worker["peak_rss_bytes"]), "Peak RSS is smaller than a measured RSS")
    for record in (telemetry, worker):
        elapsed = record["elapsed_seconds"]
        require(type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0, "Invalid elapsed telemetry")
    require(telemetry["elapsed_seconds"] >= worker["elapsed_seconds"], "Parent elapsed time excludes part of worker lifetime")
    for moment in ("container_before", "container_after"):
        entry = telemetry[moment]
        for key in ("current", "anon", "file"):
            positive_integer(entry[key], f"{moment}.{key}", zero_allowed=True)
        if entry["max"] is not None:
            positive_integer(entry["max"], moment + ".max")
    require(telemetry["container_before"]["max"] == telemetry["container_after"]["max"], "Container memory limit changed within worker")
    result = validate_memory(telemetry)
    require(result["passed"] is True and all(result["checks"].values()), "Prospective post-exit memory baseline bounds failed")
    exact(completion["memory_validation"], result, "parent memory validation")
    return result


def verify_source(seed, *, root=ROOT):
    """Verify one completed reserved worker immediately; raise on any mismatch."""
    require(type(seed) is int and seed in SEEDS, "Only commissioning seeds 99101–99110 may be verified")
    root = Path(root).resolve()
    directory = root / NAMESPACE / f"source_{seed}"
    require(directory.is_dir() and not directory.is_symlink(), "Commissioning source directory missing/symlinked")
    for name in ("worker_failure.json", "technical_interruption.json"):
        require(not (directory / name).exists(), "Failed/interrupted commissioning worker cannot pass")
    completion_path = directory / "completion.json"
    completion = read(completion_path)
    require(completion.get("seed") == seed and completion.get("mode") == "commissioning", "Completion identity differs")
    require(completion.get("model_inference_calls") == 0, "Commissioning recorded a model inference")
    candidate_path = bound_path(root, completion["candidate_manifest"]["path"], directory=directory)
    require(candidate_path == directory / "candidate_manifest.json", "Unexpected candidate manifest location")
    verify_hash(candidate_path, completion["candidate_manifest"]["sha256"])
    candidate = read(candidate_path)
    require(candidate.get("schema_version") == "mise.useful-veto.recovery-candidate.v1"
            and candidate.get("seed") == seed and candidate.get("mode") == "commissioning", "Candidate identity/schema differs")
    require(candidate.get("status") == "candidate_pending_parent_exit_validation" and candidate.get("assigned_state_slots") == 4
            and candidate.get("model_inference_calls") == 0 and candidate.get("diagnostic_snapshots_replay_authorized") is False,
            "Candidate scope/slot/replay contract differs")
    files = candidate["files"]
    expected_completed = {**files, candidate_path.relative_to(root).as_posix(): sha256(candidate_path)}
    exact(completion["files"], expected_completed, "completion inventory")
    actual_files = set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), "Symlink in commissioning source directory")
        if path.is_file(): actual_files.add(path.relative_to(root).as_posix())
    require(actual_files == set(expected_completed) | {completion_path.relative_to(root).as_posix()},
            "Source directory contains unfinalized/unregistered/missing files")
    for name, expected in sorted(expected_completed.items()):
        verify_hash(bound_path(root, name, directory=directory), expected)
    fingerprints = {**expected_completed, completion_path.relative_to(root).as_posix(): sha256(completion_path)}
    claim, started, worker = [read(directory / filename) for filename in ("claim.json", "worker_started.json", "worker_telemetry.json")]
    for record in (claim, started, worker):
        require(record.get("seed") == seed and record.get("mode") == "commissioning", "Child lifecycle identity differs")
    require(claim.get("no_replay") is True and started.get("no_replay") is True, "Fresh-worker no-replay declaration missing")
    require(claim["parent_pid"] != completion["worker_pid"], "Worker was not a distinct child process")
    for record in (started, worker):
        require(record.get("model_inference_calls") == 0, "Worker lifecycle recorded model inference")
    exact(started["guard_provenance"], candidate["guard_provenance"], "worker guard provenance")
    exact(claim["authority"], candidate["guard_provenance"]["amendment"], "claim amendment authority")
    authority_path = bound_path(root, claim["authority"]["path"])
    fingerprints[claim["authority"]["path"]] = verify_hash(authority_path, claim["authority"]["sha256"])
    import yaml
    authority = yaml.safe_load(authority_path.read_text())
    require(authority.get("schema_version") == "mise.useful-veto.operational-recovery.v1"
            and authority.get("status") == "AUTHORIZED_OPERATIONAL_COMMISSIONING_ONLY"
            and authority.get("mode") == "commissioning" and authority.get("source_seeds") == list(SEEDS)
            and authority.get("operational_only") is True and authority.get("no_replay") is True,
            "Commissioning authority scope differs")
    # Independently rebind current bytes after worker exit. Do not invoke the
    # execution guard, Git, model loaders, or parse preserved study records.
    original_protocol = authority["original_protocol"]
    original_path = bound_path(root, original_protocol["path"])
    protocol_sha = verify_hash(original_path, original_protocol["sha256"])
    fingerprints[original_protocol["path"]] = protocol_sha
    exact(candidate["guard_provenance"]["protocol_sha256"], protocol_sha, "worker original protocol binding")
    scientific_protocol = yaml.safe_load(original_path.read_text())
    require(scientific_protocol.get("schema_version") == "mise.research.useful-veto.v1"
            and scientific_protocol.get("status") == "FROZEN_READY_FOR_EXECUTION",
            "Original scientific protocol scope/status differs")
    for owner, field in ((authority, "implementation_sha256"), (authority, "preserved_evidence_sha256"),
                         (scientific_protocol, "source_sha256"), (scientific_protocol, "asset_sha256")):
        bindings = owner[field]
        require(isinstance(bindings, dict), f"Missing post-exit hash ledger: {field}")
        for relative, expected in sorted(bindings.items()):
            fingerprints[relative] = verify_hash(bound_path(root, relative), expected)
    exact(authority["memory_bounds"], BOUNDS, "prospective memory bounds")
    memory = check_telemetry(completion, started, worker)
    source_path = bound_path(root, candidate["source_file"]["path"], directory=directory)
    require(source_path == directory / f"source_{seed}.json", "Source file location differs")
    verify_hash(source_path, candidate["source_file"]["sha256"])
    source = read(source_path)
    require(source["seed"] == seed, "Source summary identity differs")
    source_boundaries = {row["boundary"]: row for row in source["boundaries"]}
    require(len(source["boundaries"]) == 2 and set(source_boundaries) == {3, 5}, "Source did not reach both commissioning boundaries")
    rows = candidate["records"]
    by_key = {(row["boundary"], row["assignment"]): row for row in rows}
    expected_keys = {(b, a) for b in (3, 5) for a in CONDITIONS}
    require(len(rows) == 4 and set(by_key) == expected_keys, "Candidate branch records missing/duplicated")
    branches, image_rows = [], {}
    for boundary, assignment in sorted(expected_keys):
        prefix = f"seed_{seed}_boundary_{boundary}_{assignment}"
        state_path = directory / (prefix + "_state.json")
        continuation_path = directory / (prefix + "_continuation.json")
        state, continuation = read(state_path), read(continuation_path)
        require((state["seed"], state["boundary"], state["assignment"]) == (seed, boundary, assignment)
                and state.get("generation_status") == "generated", "Commissioning state identity/generation differs")
        embedded = by_key[(boundary, assignment)]
        exact({k: v for k, v in embedded.items() if k not in {"sealed_state", "schedule_only_continuation"}}, state,
              "candidate raw state")
        exact(embedded["sealed_state"], {"path": state_path.relative_to(root).as_posix(), "sha256": sha256(state_path)}, "candidate sealed-state pointer")
        exact(embedded["schedule_only_continuation"], continuation, "candidate continuation")
        reference_directory = root / REFERENCE / ("kernel_01" if boundary == 3 else "retention_short_02")
        reference_paths = [reference_directory / (prefix + suffix) for suffix in ("_state.json", "_continuation.json", "_replay.json")]
        reference_state, reference_continuation, replay = [read(path) for path in reference_paths]
        for path in reference_paths: fingerprints[path.relative_to(root).as_posix()] = sha256(path)
        comparison = compare_branch(reference_state, state, reference_continuation, continuation, replay)
        for image_key in ("native_rgb", "source_native_rgb"):
            new_path = native_image(root, state[image_key], directory=directory)
            old_path = native_image(root, reference_state[image_key], directory=reference_directory)
            fingerprints[old_path.relative_to(root).as_posix()] = sha256(old_path)
            identifier = new_path.stem
            entry = {"annotation_id": identifier, "boundary": boundary, "image": state[image_key]}
            if identifier in image_rows: exact(entry, image_rows[identifier], "source image repeated reference")
            image_rows[identifier] = entry
        require(state["annotation_id"] == Path(state["native_rgb"]["path"]).stem, "Branch annotation ID mismatch")
        boundary_row = source_boundaries[boundary]
        for state_key, source_key in (("source_state", "state"), ("source_predicates", "predicates"),
                                      ("source_native_rgb", "native_rgb"), ("source_snapshot_sha256", "snapshot_sha256")):
            exact(state[state_key], boundary_row[source_key], "source boundary." + source_key)
        snapshot = boundary_row["diagnostic_snapshot"]
        snapshot_path = bound_path(root, snapshot["path"], directory=directory)
        require(snapshot_path == directory / f"source_boundary_{boundary}.snapshot.pkl.gz", "Diagnostic snapshot path differs")
        require(snapshot["sha256"] == state["source_snapshot_sha256"] and snapshot["replay_authorized"] is False
                and snapshot["durable_before_branches"] is True and snapshot["purpose"] == "diagnostic_provenance_only",
                "Snapshot diagnostic/no-replay contract differs")
        require(snapshot_path.stat().st_size == snapshot["bytes"], "Diagnostic snapshot size mismatch")
        exact(read(directory / f"source_boundary_{boundary}.snapshot.json"), snapshot, "diagnostic snapshot metadata")
        # Bytes already streamed/hashed by the candidate file ledger. Never load pickle.
        require(files[snapshot["path"]] == snapshot["sha256"], "Diagnostic snapshot hash binding differs")
        branches.append({"boundary": boundary, "assignment": assignment, "reference_directory": reference_directory.relative_to(root).as_posix(), **comparison})
    require(len(candidate["blinded_records"]) == len(image_rows), "Blinded capture count mismatch")
    blind = {row["annotation_id"]: row for row in candidate["blinded_records"]}
    exact(blind, image_rows, "blinded native capture inventory")
    png_files = {path.relative_to(root).as_posix() for path in (directory / "native_rgb").glob("*.png")}
    require(png_files == {row["image"]["path"] for row in image_rows.values()}, "Unreferenced/missing native capture")
    no_op = {"checked": False, "reason": "No archived uninterrupted full-source reference for this reserved seed; exact source-boundary/intervention parity still required."}
    if seed == 99101:
        path = root / REFERENCE / "harness_validation_03/reference.json"
        reference = read(path); fingerprints[path.relative_to(root).as_posix()] = sha256(path)
        for key in ("outcome", "trace_sha256", "trace_length"):
            exact(source[key], reference[key], "unperturbed_source." + key)
        exact(source["boundaries_sha256"], hashlib.sha256(json_bytes(reference["boundaries"])).hexdigest(), "unperturbed_source.boundaries_sha256")
        if "authorization_boundaries" in source:
            exact(source["authorization_boundaries"], reference["boundaries"], "unperturbed_source.authorization_boundaries")
        require(source.get("final_run_status") == "terminal", "No-op source did not reach archived terminal endpoint")
        no_op = {"checked": True, "passed": True, "reference": path.relative_to(root).as_posix(),
                 "outcome_trace_length_full_trace_and_boundary_hash_exact": True}
    return {"schema_version": "mise.useful-veto.recovery-source-commissioning-verification.v1", "passed": True,
        "seed": seed, "mode": "commissioning", "worker_pid": completion["worker_pid"],
        "worker_started_utc": started["started_utc"], "parent_pid": claim["parent_pid"],
        "worker_normal_exit": True, "post_exit_finalization": True, "memory_validation": memory,
        "post_exit_authority_implementation_preserved_evidence_and_scientific_hashes_exact": True,
        "memory_bounds": BOUNDS, "telemetry": completion["telemetry"], "branches": branches, "unperturbed_no_op": no_op,
        "model_inference_calls": 0, "new_source_constructors_by_design": 1, "new_extra_replay_branches_requested": 0,
        "files_sha256": dict(sorted(fingerprints.items())),
        "comparison_policy": {"exact": ["entire generation including every integration trace tick", "entire state_at_authorization",
             "source prerequisite record", "continuation outcome and full trace SHA", "decoded source and matched RGB pixels",
             "new generation/state signature against both archived repeats"],
             "not_cross_run_identity_targets": ["output paths and opaque annotation IDs", "pickle/compressed source snapshot hashes",
             "operational wall-clock timings, PIDs, memory telemetry", "PNG compressed encoding (each file independently hash-verified)"],
             "controller_hash_policy": "No controller field is excluded: reserved workers retain the frozen commissioning Session episode_id."},
        "limits": ["Operational/scientific parity commissioning only; no monitor efficacy or study outcomes evaluated.",
             "Process absence is attested by the parent after wait; this verifier does not attach to processes.",
             "Fresh-process isolation follows the bound worker design, distinct process identity and normal exit, not RSS alone.",
             "Memory thresholds are prospective operational bounds, not evidence of the cause of the prior interruption."]}


def verify_all(*, root=ROOT):
    results = [verify_source(seed, root=root) for seed in SEEDS]
    identities = {(row["worker_pid"], row["worker_started_utc"]) for row in results}
    require(len(identities) == len(SEEDS), "A worker process identity was reused across commissioning sources")
    first = results[0]["telemetry"]["container_before"]["anon"]
    final = results[-1]["telemetry"]["container_after"]["anon"]
    require(final - first <= BOUNDS["cohort_anon_delta_bytes"], "Commissioning cohort anonymous memory did not return to baseline")
    return {"schema_version": "mise.useful-veto.recovery-commissioning-verification.v1", "passed": True,
        "seeds": list(SEEDS), "source_count": len(results), "matched_branch_count": 4 * len(results),
        "memory_bounds": BOUNDS, "cohort_anonymous_memory": {"before_bytes": first, "after_bytes": final,
            "delta_bytes": final-first, "passed": True}, "sources": results,
        "no_simulator_or_model_execution_by_verifier": True, "scientific_efficacy_analysis": False,
        "new_replay_simulations_requested": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--seed", type=int, choices=SEEDS)
    args = parser.parse_args(argv)
    try:
        result = verify_source(args.seed, root=args.root) if args.seed is not None else verify_all(root=args.root)
    except Exception as exc:
        result = {"schema_version": "mise.useful-veto.recovery-commissioning-verification.v1", "passed": False,
                  "error": f"{type(exc).__name__}: {exc}", "action": "STOP before any further worker or study seed"}
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
