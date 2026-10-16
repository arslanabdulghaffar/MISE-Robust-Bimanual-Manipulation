"""Private, sequential D2 execution adapter around the unchanged frozen executor.

Importing this module launches nothing and imports no model/simulator. An
approved authority is required before output claims, checkpoint loading or a
worker spawn. An attempted run cannot be resumed or retried by this adapter.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import secrets
import signal
import stat
import subprocess
import sys
import time

from . import reviewer_round2_d2_execution_authority_v1 as authority

CLI = "scripts/run_reviewer_round2_d2_scientific_v1.py"
EVALUATOR = "scripts/run_vla_closed_loop_contrast.py"
LOCK = "artifacts/research/reviewer_round2_experiment_d_v1/d2_execution_v1.lock"


class ParentInterruption(KeyboardInterrupt):
    pass


@contextmanager
def parent_signal_handlers():
    """Route ordinary supervisor termination through durable child cleanup."""
    def interrupted(signum, _frame):
        raise ParentInterruption(f"Parent received signal {signum}")
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGHUP)}
    try:
        for sig in previous:
            signal.signal(sig, interrupted)
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def bind_parent_lifetime(parent_pid):
    """Linux child dies even if its isolated parent is killed without cleanup."""
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    authority.require(libc.prctl(1, signal.SIGKILL, 0, 0, 0) == 0, "Cannot enforce parent-death child cleanup")
    authority.require(os.getppid() == parent_pid, "Parent disappeared before child lifetime binding")


def now():
    return datetime.now(timezone.utc).isoformat()


def cell_name(cell):
    authority.require(any(authority.canonical(cell) == authority.canonical(expected) for expected in authority.queue()), "Cell outside fixed matrix")
    return f"seed_{cell['environment_seed']}_{cell['panel']}_fit_{cell['fit_seed']}_contrast_{str(float(cell['contrast'])).replace('.', 'p')}"


def cell_identity(cell, index, permit):
    authority.require(type(index) is int and 0 <= index < 900
                      and authority.canonical(cell) == authority.canonical(authority.queue()[index]), "Cell execution order changed")
    model = next(item for item in permit["document"]["models"]
                 if item["panel"] == cell["panel"] and item["fit_seed"] == cell["fit_seed"])
    return {**cell, "assignment_index": index, "purpose": "SCIENTIFIC",
            "authority_sha256": permit["authority_sha256"], "protocol_sha256": authority.REVIEW_SHA,
            "scope_sha256": permit["scope_sha256"], "checkpoint_sha256": model["sha256"],
            "checkpoint_path": model["path"], "implementation_head": permit["head"]}


def private_directory(path, *, create=False):
    path = Path(path)
    authority.require(not path.is_symlink(), "Private output cannot be a symlink")
    if create:
        path.mkdir(mode=0o700, parents=False, exist_ok=False)
    info = path.stat()
    authority.require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
                      and info.st_uid == os.getuid(), "D2 outcomes require owner-only directories")
    return path


def write_new(path, value):
    """Exclusive owner-only durable publication. Partial failures are retained."""
    path = Path(path)
    private_directory(path.parent)
    raw = authority.canonical(value) + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return {"filename": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def read_private(path):
    path = Path(path)
    private_directory(path.parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        authority.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                          and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600,
                          "Unsafe private result file")
        raw = stream.read()
    return json.loads(raw)


def log_descriptor(path, *, durable=False):
    """Hash an ordinary private log without exposing its contents."""
    path = Path(path)
    private_directory(path.parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        authority.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                          and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600,
                          "Unsafe private worker log")
        if durable:
            os.fsync(stream.fileno())
        hashed, size = hashlib.sha256(), 0
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hashed.update(chunk)
            size += len(chunk)
        after = os.fstat(stream.fileno())
        authority.require(size == info.st_size == after.st_size
                          and info.st_mtime_ns == after.st_mtime_ns, "Worker log changed during verification")
    return {"sha256": hashed.hexdigest(), "bytes": size}


def verify_file(directory, descriptor):
    authority.require(isinstance(descriptor, dict) and set(descriptor) == {"filename", "sha256", "bytes"}, "Exact private artifact descriptor required")
    name = descriptor["filename"]
    authority.require(isinstance(name, str) and Path(name).name == name and name not in ("", ".", ".."), "Artifact escaped cell directory")
    path = Path(directory) / name
    value = read_private(path)
    authority.require(path.stat().st_size == descriptor["bytes"] and authority.sha256(path) == descriptor["sha256"], "Private result hash/size mismatch")
    return value


def validate_episode(episode, identity):
    """Validate provenance and accounting without calculating scientific effects."""
    for key, expected in identity.items():
        authority.require(authority.canonical(episode.get(key)) == authority.canonical(expected), "Episode identity/checkpoint mismatch: " + key)
    authority.require(episode.get("seed") == identity["environment_seed"]
                      and episode.get("model_seed") == identity["fit_seed"]
                      and episode.get("command") == "Set the table."
                      and episode.get("generation_status") == "GENERATED", "Executor identity/command changed")
    for key in ("success", "controller_done", "independent_full_task_success", "direct_object_write"):
        authority.require(type(episode.get(key)) is bool, "Missing Boolean physical result: " + key)
    authority.require(episode["direct_object_write"] is False and episode.get("runner_exception") is None,
                      "Simulator exception or direct object edit")
    authority.require(type(episode.get("control_steps")) is int and 0 <= episode["control_steps"] <= 7500,
                      "Frozen control budget changed")
    authority.require(episode["success"] == (episode["controller_done"] and episode["independent_full_task_success"]
                      and not episode.get("controller_failure")), "Physical success definition differs")
    isolation = episode.get("isolation", {})
    authority.require(isolation.get("all_gate_raw_inputs_unchanged") is True
                      and isolation.get("all_gate_inputs_disjoint") is True
                      and isinstance(isolation.get("controller_render_trace"), list), "Gate/controller RGB isolation unverified")
    decisions = episode.get("decisions")
    authority.require(isinstance(decisions, list) and 1 <= len(decisions) <= 6
                      and episode.get("decision_count") == len(decisions)
                      and episode.get("vla_decision_count") == len(decisions), "Missing or inconsistent gate evidence")
    if episode.get("evaluation") is None:
        authority.require(episode["control_steps"] == 0 and episode["success"] is False
                          and episode["independent_full_task_success"] is False and len(decisions) == 1
                          and decisions[0].get("accepted") is False
                          and isinstance(episode.get("controller_failure"), str)
                          and episode["controller_failure"].startswith("VLA progress gate predicted phase"),
                          "Absent evaluator snapshot is valid only for immediate gate termination before physics")
    else:
        snapshot = episode["evaluation"]
        authority.require(isinstance(snapshot, dict)
                          and type(snapshot.get("full_task_success")) is bool
                          and snapshot["full_task_success"] == episode["independent_full_task_success"]
                          and type(snapshot.get("elapsed_s")) in (int, float)
                          and math.isfinite(snapshot["elapsed_s"]) and snapshot["elapsed_s"] >= 0
                          and isinstance(snapshot.get("evidence"), dict), "Physical evaluator evidence malformed")
    severity = {1.0: "clean", 0.5: "moderate", 0.25: "strong"}[identity["contrast"]]
    authority.require(episode.get("severity") == severity, "Wrong contrast severity")
    for index, decision in enumerate(decisions):
        transform = decision.get("image_transform", {})
        authority.require(decision.get("decision_index") == index and type(decision.get("accepted")) is bool
                          and decision.get("raw_unchanged_after_inference") is True
                          and transform.get("raw_unchanged") is True and transform.get("disjoint_arrays") is True
                          and transform.get("severity") == severity
                          and transform.get("factor") == (None if severity == "clean" else identity["contrast"]),
                          "Invalid per-gate contrast/isolation accounting")
        for key in ("raw_rgb_sha256", "gate_rgb_sha256"):
            value = transform.get(key)
            authority.require(isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef"), "Gate pixel hash missing")
        if severity == "clean":
            authority.require(transform["raw_rgb_sha256"] == transform["gate_rgb_sha256"], "Clean gate pixels differ")
    authority.require(sum(not item["accepted"] for item in decisions) <= 1
                      and all(item["accepted"] for item in decisions[:-1]), "Rejected gate was retried")
    cleanup = episode.get("cleanup", {})
    authority.require(cleanup.get("status") == "CLOSED_ON_NORMAL_RETURN"
                      and cleanup.get("proof") == "FROZEN_EXECUTOR_RETURNED_AFTER_AUDIT_AND_ENV_CLOSE_FINALLY"
                      and cleanup.get("executor_source_sha256") == episode.get("executor_source_sha256"), "Cleanup proof missing")
    return True


def verify_completion(directory, identity, *, executor_sha256, worker_pid=None, parent_pid=None):
    directory = Path(directory)
    for marker in ("failure.json", "technical_timeout.json", "parent_interrupted.json"):
        authority.require(not (directory / marker).exists(), "Failure marker forbids successful completion")
    claim = read_private(directory / "claim.json")
    completion = read_private(directory / "completion.json")
    started = read_private(directory / "started.json")
    for record in (claim, completion, started):
        authority.require(record.get("identity") == identity, "Lifecycle identity mismatch")
    if worker_pid is not None:
        authority.require(started.get("pid") == worker_pid and started.get("parent_pid") == parent_pid
                          and claim.get("parent_pid") == parent_pid, "Started process differs from the spawned/reaped worker")
    authority.require(claim.get("no_retry") is True and completion.get("status") == "COMPLETE"
                      and completion.get("environment_closed") is True, "Incomplete lifecycle")
    episode = verify_file(directory, completion["episode"])
    authority.require(episode.get("executor_source_sha256") == executor_sha256, "Frozen executor identity changed")
    validate_episode(episode, identity)
    return {"episode": completion["episode"], "completion_sha256": authority.sha256(directory / "completion.json"),
            "result": completion["episode"],
            "started_sha256": authority.sha256(directory / "started.json"), "claim_sha256": authority.sha256(directory / "claim.json")}


def verify_predecessors(output, index, permit, *, parent_pid=None):
    """Child-side no-skip barrier over durable parent/reap records, not outcomes."""
    output = Path(output)
    # Index 900 is a final whole-run verification, never a worker identity.
    authority.require(type(index) is int and 0 <= index <= 900, "Unknown assignment index")
    authority.require(not (output / "run-stopped.json").exists() and not (output / "run-completed.json").exists(), "Run already stopped or ended")
    started = read_private(output / "run-started.json")
    authority.require(started.get("status") == "STARTED" and started.get("assigned") == 900
                      and started.get("authority_sha256") == permit["authority_sha256"]
                      and started.get("scope_sha256") == permit["scope_sha256"]
                      and started.get("matrix_sha256") == authority.digest(authority.queue())
                      and started.get("preflight_sha256") == authority.sha256(output / "preflight.json"), "Run-start/preflight binding differs")
    if parent_pid is not None:
        authority.require(started.get("parent_pid") == parent_pid, "A new parent cannot adopt or resume a prior run")
    events = private_directory(output / "events")
    expected_names = [f"{number:06d}.json" for number in range(1, index + 1)]
    authority.require(sorted(path.name for path in events.iterdir()) == expected_names, "Missing, extra or skipped predecessor event")
    assignments = authority.queue()
    actual_directories = {path.name for path in output.iterdir() if path.is_dir() and path.name != "events"}
    authority.require(actual_directories == {cell_name(cell) for cell in assignments[:index + 1]}, "Unregistered, incomplete or reordered cell directories")
    previous = None
    for number, name in enumerate(expected_names):
        event_path = events / name
        event = read_private(event_path)
        cell = assignments[number]
        authority.require(event.get("sequence") == number + 1 and event.get("assignment_index") == number
                          and event.get("cell") == cell and event.get("previous_sha256") == previous, "Predecessor chain/order changed")
        directory = output / cell_name(cell)
        parent = verify_file(directory, event["parent_exit"])
        authority.require(parent.get("identity") == cell_identity(cell, number, permit)
                          and parent.get("status") == "GENERATED" and parent.get("exit_code") == 0
                          and parent.get("worker_reaped") is True and parent.get("completion_verified") is True
                          and parent.get("timed_out") is False and not parent.get("cleanup_errors"), "Predecessor process did not complete and reap normally")
        verified = parent.get("verified", {})
        authority.require(authority.sha256(directory / "completion.json") == verified.get("completion_sha256"), "Predecessor completion receipt changed")
        for name, key in (("claim.json", "claim_sha256"), ("started.json", "started_sha256")):
            read_private(directory / name)
            authority.require(authority.sha256(directory / name) == verified.get(key), "Predecessor start/claim evidence changed")
        logs = parent.get("logs", {})
        authority.require(isinstance(logs, dict) and set(logs) == {"stdout.log", "stderr.log"}, "Predecessor raw logs are not bound")
        for name, descriptor in logs.items():
            authority.require(isinstance(descriptor, dict) and set(descriptor) == {"sha256", "bytes"}
                              and type(descriptor["bytes"]) is int and descriptor["bytes"] >= 0
                              and log_descriptor(directory / name) == descriptor, "Predecessor raw log changed or absent")
        artifact = verified.get("episode", {})
        authority.require(artifact.get("filename") == "episode.json"
                          and authority.sha256(directory / "episode.json") == artifact.get("sha256"), "Predecessor result bytes changed")
        previous = authority.sha256(event_path)
    return True


def reap(process, *, terminate=False):
    """Reap the one child, including its session on timeout or interruption."""
    if terminate and process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=10 if terminate else 900)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)
    authority.require(process.returncode is not None, "Worker was not reaped")
    return process.returncode


@contextmanager
def exclusive_run_lock(root):
    path = authority.path_in_root(LOCK, root)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        authority.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                          and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600, "Unsafe D2 run lock")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def run_cell(permit, cell, index, directory):
    """Parent lifecycle. Every spawn/timeout/interruption produces a retained exit."""
    identity = cell_identity(cell, index, permit)
    private_directory(directory, create=True)
    claim = {"identity": identity, "status": "ASSIGNED", "parent_pid": os.getpid(), "created_at_utc": now(), "no_retry": True}
    write_new(directory / "claim.json", claim)
    read_fd, write_fd = None, None
    token = secrets.token_hex(32)
    command = [sys.executable, str(Path(permit["root"]) / CLI), "--worker", "--assignment-index", str(index),
               "--parent-pipe-fd", str(read_fd)]
    process, error, timed_out, interrupted, verified = None, None, False, False, None
    began, usage = time.monotonic(), resource.getrusage(resource.RUSAGE_CHILDREN)
    cleanup_errors = []

    def cleanup_child():
        if process is None:
            return
        try:
            reap(process, terminate=process.poll() is None)
        except BaseException as exc:
            cleanup_errors.append(f"{type(exc).__name__}: {exc}")

    try:
        read_fd, write_fd = os.pipe()
        command[-1] = str(read_fd)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        with os.fdopen(os.open(directory / "stdout.log", flags, 0o600), "wb") as out, \
                os.fdopen(os.open(directory / "stderr.log", flags, 0o600), "wb") as err:
            process = subprocess.Popen(command, cwd=permit["root"], stdout=out, stderr=err,
                env={**os.environ, "MUJOCO_GL": "osmesa", "PYTHONHASHSEED": "0"},
                pass_fds=(read_fd,), start_new_session=True)
            os.close(read_fd); read_fd = None
            with os.fdopen(write_fd, "w") as channel:
                write_fd = None
                json.dump({"parent_pid": os.getpid(), "worker_pid": process.pid, "token": token,
                           "claim_sha256": authority.sha256(directory / "claim.json"),
                           "preflight_sha256": authority.sha256(directory.parent / "preflight.json"),
                           "authority_sha256": permit["authority_sha256"]}, channel)
            process.wait(timeout=permit["document"]["runtime"]["worker_deadline_seconds"])
    except subprocess.TimeoutExpired:
        timed_out = True
        error = "WORKER_WALL_DEADLINE_EXCEEDED"
        cleanup_child()
        write_new(directory / "technical_timeout.json", {"identity": identity, "status": "TECHNICAL_MISSING", "no_retry": True})
    except BaseException as exc:
        interrupted = isinstance(exc, (KeyboardInterrupt, SystemExit))
        error = f"{type(exc).__name__}: {exc}"
        cleanup_child()
        write_new(directory / "parent_interrupted.json", {"identity": identity, "status": "INTEGRITY_FAILURE", "no_retry": True, "error": error})
    finally:
        for fd in (read_fd, write_fd):
            if fd is not None:
                os.close(fd)
        cleanup_child()
    code = None if process is None else process.returncode
    if cleanup_errors:
        error = "PARENT_REAP_INCOMPLETE: " + "; ".join(cleanup_errors)
    if code != 0 and error is None:
        error = "WORKER_EXIT_NONZERO_OR_UNKNOWN: " + str(code)
    if code == 0 and not timed_out and error is None:
        try:
            verified = verify_completion(directory, identity, executor_sha256=permit["document"]["source_sha256"][EVALUATOR],
                                         worker_pid=process.pid, parent_pid=os.getpid())
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
    logs = {}
    try:
        for name in ("stdout.log", "stderr.log"):
            path = directory / name
            if path.exists() or process is not None:
                logs[name] = log_descriptor(path, durable=True)
        if verified is not None:
            authority.require(set(logs) == {"stdout.log", "stderr.log"}, "Both raw worker logs are required")
    except (OSError, PermissionError) as exc:
        error = f"LOG_DURABILITY_UNCONFIRMED: {exc}"
        verified = None
    end_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    parent = {"identity": identity, "seed": cell["environment_seed"], "status": "GENERATED" if verified is not None else "TECHNICAL_MISSING" if timed_out else "INTEGRITY_FAILURE",
              "worker_pid": None if process is None else process.pid, "exit_code": code,
              "worker_reaped": process is not None and code is not None, "timed_out": timed_out,
              "cleanup_errors": cleanup_errors,
              "logs": logs,
              "interrupted": interrupted, "completion_verified": verified is not None, "verified": verified,
              "error": error, "wall_seconds": time.monotonic() - began, "finished_at_utc": now(),
              "child_user_cpu_seconds": end_usage.ru_utime - usage.ru_utime,
              "child_system_cpu_seconds": end_usage.ru_stime - usage.ru_stime,
              "max_child_rss_kib_cumulative": end_usage.ru_maxrss, "no_retry": True}
    receipt = write_new(directory / "parent_exit.json", parent)
    authority.require(parent["status"] == "GENERATED" and parent["worker_reaped"], "Worker failed; evidence retained; STOP without retry")
    return {"cell": cell, "assignment_index": index, "parent_exit": receipt, "parent_exit_sha256": receipt["sha256"]}


def execute():
    """Start a new complete 900-cell run. No skip, subset, resume or retry API."""
    permit = authority.authorize_execution()
    root = Path(permit["root"])
    output = authority.path_in_root(authority.OUTPUT, root)
    authority.require(not output.exists(), "D2 output already exists: no resume, replacement or retry")
    old_umask = os.umask(0o077)
    try:
        with exclusive_run_lock(root), parent_signal_handlers():
            private_directory(output, create=True)
            events = private_directory(output / "events", create=True)
            write_new(output / "preflight.json", permit)
            write_new(output / "run-started.json", {"schema": "mise.D2.execution-run.v1", "status": "STARTED",
                "authority_sha256": permit["authority_sha256"], "scope_sha256": permit["scope_sha256"],
                "matrix_sha256": authority.digest(authority.queue()), "assigned": 900,
                "preflight_sha256": authority.sha256(output / "preflight.json"),
                "created_at_utc": now(), "parent_pid": os.getpid(), "no_retry_or_resume": True})
            previous, attempted, completed = None, 0, 0
            began = time.monotonic()
            try:
                for index, cell in enumerate(authority.queue()):
                    # The child independently repeats the exact authority gate;
                    # checks cannot be delegated to existence of a parent marker.
                    authority.require(authority.sha256(authority.path_in_root(authority.AUTHORITY, root))
                                      == permit["authority_sha256"], "Authority changed during run")
                    attempted += 1
                    receipt = run_cell(permit, cell, index, output / cell_name(cell))
                    event = {"sequence": completed + 1, "previous_sha256": previous, **receipt}
                    bound = write_new(events / f"{completed + 1:06d}.json", event)
                    previous = bound["sha256"]
                    completed += 1
                    print(json.dumps({"assigned": 900, "attempted": attempted, "completed": completed,
                                      "scientific_outcomes": "SEALED"}), flush=True)
                final_permit = authority.authorize_execution()
                authority.require(final_permit["authority_sha256"] == permit["authority_sha256"]
                                  and final_permit["head"] == permit["head"], "Final authority/HEAD changed")
                verify_predecessors(output, 900, permit, parent_pid=os.getpid())
                write_new(output / "run-completed.json", {"status": "COMPLETE_SEALED", "assigned": 900,
                    "attempted": attempted, "completed": completed, "last_event_sha256": previous,
                    "complete_900_cell_chain_verified": True, "final_full_model_hashes_verified": True,
                    "wall_seconds": time.monotonic() - began, "finished_at_utc": now(), "analysis_performed": False})
            except BaseException as exc:
                write_new(output / "run-stopped.json", {"status": "STOPPED_REQUIRES_AUTHOR_REVIEW", "assigned": 900,
                    "attempted": attempted, "completed": completed, "last_event_sha256": previous,
                    "wall_seconds": time.monotonic() - began, "error": f"{type(exc).__name__}: {exc}",
                    "no_retry_or_resume": True, "finished_at_utc": now()})
                raise
    finally:
        os.umask(old_umask)


def worker(index, parent_pipe_fd):
    """Internal child entry, requiring a live parent pipe and independent permit."""
    authority.require(type(index) is int and 0 <= index < 900 and type(parent_pipe_fd) is int and parent_pipe_fd >= 3,
                      "Parent-assigned worker identity required")
    with os.fdopen(parent_pipe_fd, "r") as stream:
        handshake = json.load(stream)
    authority.require(handshake.get("parent_pid") == os.getppid() and handshake.get("worker_pid") == os.getpid()
                      and isinstance(handshake.get("token"), str) and len(handshake["token"]) == 64,
                      "Standalone scientific workers are prohibited")
    bind_parent_lifetime(handshake["parent_pid"])
    output = authority.path_in_root(authority.OUTPUT)
    authority.require(authority.sha256(output / "preflight.json") == handshake.get("preflight_sha256"), "Full preflight receipt changed")
    permit = read_private(output / "preflight.json")
    authority.require(Path(permit["root"]) == authority.ROOT, "Worker preflight belongs to another repository")
    cell = authority.queue()[index]
    authority.revalidate_worker(permit, cell)
    authority.require(handshake["authority_sha256"] == permit["authority_sha256"], "Worker authority changed")
    identity = cell_identity(cell, index, permit)
    directory = authority.path_in_root(authority.OUTPUT, permit["root"]) / cell_name(cell)
    private_directory(directory)
    claim = read_private(directory / "claim.json")
    authority.require(claim.get("identity") == identity and claim.get("parent_pid") == os.getppid()
                      and authority.sha256(directory / "claim.json") == handshake["claim_sha256"], "Parent claim changed")
    verify_predecessors(output, index, permit, parent_pid=os.getppid())
    os.umask(0o077)
    write_new(directory / "started.json", {"identity": identity, "pid": os.getpid(), "parent_pid": os.getppid(), "started_at_utc": now()})
    try:
        # All scientific imports and checkpoint payload loading are after the
        # complete live author/remote/runtime/source/model guard.
        import torch
        import yaml
        from run_vla_closed_loop_contrast import evaluate_episode
        from mise.learning.vla_runtime import TorchVLAPlanner

        authority.require(torch.cuda.is_available() and torch.cuda.is_bf16_supported(including_emulation=False), "Native CUDA BF16 capability unavailable")
        authority.require(torch.version.cuda == authority.RUNTIME["cuda_runtime"], "CUDA runtime differs from frozen contract")
        torch.set_num_threads(1)
        model_path = authority.path_in_root(identity["checkpoint_path"], permit["root"])
        authority.require(authority.sha256(model_path) == identity["checkpoint_sha256"], "Selected checkpoint changed before load")
        policy = TorchVLAPlanner(model_path, device="cuda")
        severity = {1.0: "clean", 0.5: "moderate", 0.25: "strong"}[cell["contrast"]]
        variant = f"D_{cell['panel']}_{cell['fit_seed']}_{severity}"
        adapter = {"variants": {variant: {"model_seed": cell["fit_seed"], "severity": severity}},
                   "population": {"control_step_budget": 7500},
                   "outputs": {"visualization": str(directory.relative_to(permit["root"]))}}
        original = yaml.safe_load(authority.path_in_root("eval/research/vla_ood_protocol.yaml", permit["root"]).read_text())
        # No monkeypatching or replacement of the simulator/controller/executor.
        # A normal return proves the frozen finally suite completed both close
        # calls. An exceptional/native exit cannot establish cleanup and stops.
        result = evaluate_episode(cell["environment_seed"], variant, adapter, original,
            authority.path_in_root("assets/generated/mise_full_task.xml", permit["root"]), policy, "cuda")
        authority.require(authority.sha256(model_path) == identity["checkpoint_sha256"], "Selected checkpoint changed during episode")
        executor_sha = permit["document"]["source_sha256"][EVALUATOR]
        result.update(identity)
        result.update(generation_status="GENERATED", environment_closed_before_publication=True, executor_source_sha256=executor_sha,
            cleanup={"status": "CLOSED_ON_NORMAL_RETURN",
                     "proof": "FROZEN_EXECUTOR_RETURNED_AFTER_AUDIT_AND_ENV_CLOSE_FINALLY",
                     "executor_source_sha256": executor_sha},
            worker_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        if result.get("evaluation") is None:
            result["evaluator_snapshot_status"] = "NO_PHYSICS_STEPS_NO_EVALUATOR_UPDATE"
        validate_episode(result, identity)
        saved = write_new(directory / "episode.json", result)
        write_new(directory / "completion.json", {**identity, "seed": cell["environment_seed"], "identity": identity, "status": "COMPLETE", "episode": saved,
            "environment_closed": True, "finished_at_utc": now()})
    except BaseException as exc:
        write_new(directory / "failure.json", {"identity": identity, "status": "INTEGRITY_FAILURE", "cleanup_status": "UNKNOWN",
            "error": f"{type(exc).__name__}: {exc}", "no_retry": True, "failed_at_utc": now()})
        raise
