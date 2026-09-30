"""Run exactly one exclusively claimed source in a fresh, bounded child process.

No simulator, controller, native dynamics or learned-model module is imported by
this parent. Every invocation ends after its one worker has exited and been
validated. A durable claim is never removed or reused, including after crashes.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from useful_veto_recovery_common import (
    COMMISSIONING_SEEDS, NAMESPACE, PROTOCOL, ROOT, STUDY_SEEDS, atomic_write,
    candidate_verify, fsync_directory, relative, require, sha256, validate_authority,
)

MIB = 1024 ** 2
GIB = 1024 ** 3


def process_rss(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except FileNotFoundError:
        return None
    return None


def container_memory():
    base = Path("/sys/fs/cgroup")
    values = dict(line.split() for line in (base / "memory.stat").read_text().splitlines())
    limit = (base / "memory.max").read_text().strip()
    return {"current": int((base / "memory.current").read_text()),
            "anon": int(values["anon"]), "file": int(values["file"]),
            "max": None if limit == "max" else int(limit)}


def validate_memory(telemetry):
    before, after = telemetry["container_before"], telemetry["container_after"]
    checks = {
        "parent_rss_delta_le_32MiB": telemetry["parent_rss_after"] - telemetry["parent_rss_before"] <= 32 * MIB,
        "container_anon_delta_le_512MiB": after["anon"] - before["anon"] <= 512 * MIB,
        "container_current_delta_le_1GiB": after["current"] - before["current"] <= GIB,
        "container_headroom_ge_8GiB": after["max"] is None or after["current"] <= after["max"] - 8 * GIB,
    }
    return {"passed": all(checks.values()), "checks": checks,
        "interpretation": "Anonymous memory is the process-lifecycle baseline; file cache may retain newly durable snapshots. No cause attribution for the original termination."}


def validate_sequence(base, seed, seeds):
    for earlier in seeds[:seeds.index(seed)]:
        directory = base / f"source_{earlier}"
        require((directory / "completion.json").exists() or (directory / "technical_interruption.json").exists(),
                f"Earlier source {earlier} is not post-exit finalized; never silently restart it")
    failures = list(base.glob("source_*/technical_interruption.json"))
    require(len(failures) < 2, "Multiple worker interruptions: global STOP")
    for marker in failures:
        require(json.loads(marker.read_text())["failure_kind"] != "harness_integrity_failure", "Previous integrity failure: global STOP")
    require(not (base / f"source_{seed}").exists(), "Source already claimed/started; no replay permitted")


def run_source(amendment, protocol, mode, seed, acknowledged):
    guard = validate_authority(amendment, protocol, mode=mode, seed=seed, acknowledged=acknowledged)
    base = NAMESPACE / ("commissioning" if mode == "commissioning" else "physical_states")
    base.mkdir(parents=True, exist_ok=True)
    with (base / ".orchestration.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        seeds = COMMISSIONING_SEEDS if mode == "commissioning" else STUDY_SEEDS
        validate_sequence(base, seed, seeds)
        if mode == "commissioning":
            from verify_useful_veto_recovery_commissioning import verify_source
            for earlier in seeds[:seeds.index(seed)]:
                require(verify_source(earlier, root=ROOT)["passed"], "Earlier commissioning comparison failed: STOP")
        if mode == "study":
            old = ROOT / "artifacts/research/reviewer_useful_veto_v1/physical_states"
            require(not list(old.glob(f"*{seed}*")), "Untouched seed has historical study evidence: STOP")
        require(not any(name == "mujoco" or name == "torch" or name.startswith("mise.") for name in sys.modules),
                "Parent must not retain simulator/controller/model objects")
        memory_before = container_memory()
        require(memory_before["max"] is None or memory_before["current"] <= memory_before["max"] - 8 * GIB,
                "Insufficient container headroom before worker construction")
        directory = base / f"source_{seed}"
        directory.mkdir(exist_ok=False)
        fsync_directory(base)
        token = secrets.token_hex(32)
        atomic_write(directory / "claim.json", {"seed": seed, "mode": mode, "parent_pid": os.getpid(),
            "authority": guard["provenance"]["amendment"], "head": guard["provenance"]["head"],
            "worker_token_sha256": hashlib.sha256(token.encode()).hexdigest(),
            "claim_time_ns": time.time_ns(), "no_replay": True,
            "constructor_budget": "one unperturbed source plus exact matched branches only"})
        parent_before = process_rss(os.getpid())
        began = time.monotonic()
        command = [sys.executable, str(ROOT / "scripts/useful_veto_recovery_worker.py"),
            "--mode", mode, "--seed", str(seed), "--amendment", str(Path(amendment).resolve()),
            "--protocol", str(Path(protocol).resolve()), "--acknowledge-authorized-recovery"]
        worker = subprocess.Popen(command, cwd=ROOT, env={**os.environ, "MUJOCO_GL": "egl",
            "MISE_RECOVERY_WORKER_TOKEN": token})
        peak = 0
        while True:
            measured = process_rss(worker.pid)
            peak = max(peak, measured or 0)
            try:
                code = worker.wait(timeout=.25)
                break
            except subprocess.TimeoutExpired:
                pass
        elapsed = time.monotonic() - began
        absent = not Path(f"/proc/{worker.pid}").exists()
        telemetry_path = directory / "worker_telemetry.json"
        own = json.loads(telemetry_path.read_text()) if telemetry_path.exists() else {}
        telemetry = {"worker_pid": worker.pid, "worker_exit_code": code, "elapsed_seconds": elapsed,
            "worker_starting_rss_bytes": own.get("starting_rss_bytes"),
            "worker_peak_rss_bytes": max(peak, own.get("peak_rss_bytes") or 0),
            "worker_ending_rss_bytes": own.get("ending_rss_bytes"),
            "parent_rss_before": parent_before, "parent_rss_after": process_rss(os.getpid()),
            "container_before": memory_before, "container_after": container_memory()}
        memory_check = validate_memory(telemetry)
        common = {"seed": seed, "mode": mode, "worker_pid": worker.pid, "worker_exit_code": code,
            "worker_absent_after_wait": absent, "finalized_after_worker_exit": True,
            "telemetry": telemetry, "memory_validation": memory_check,
            "finalization_time_ns": time.time_ns(), "model_inference_calls": 0}
        require(absent, "Worker PID still present after wait; cannot finalize")
        if code != 0:
            failure_path = directory / "worker_failure.json"
            failure = json.loads(failure_path.read_text()) if failure_path.exists() else {}
            atomic_write(directory / "technical_interruption.json", {**common,
                "status": "TECHNICAL_MISSING_INTERRUPTION",
                "failure_kind": failure.get("failure_kind", "technical_worker_failure" if (directory / "worker_started.json").exists() else "harness_integrity_failure"),
                "reason": "Worker did not exit successfully; preserve all surviving records, no replay",
                "files": {relative(path): sha256(path) for path in sorted(directory.rglob("*")) if path.is_file()}})
            raise RuntimeError("Worker interruption preserved; no replay. Commissioning failure or repeated/integrity study failure requires STOP.")
        # Completion cannot exist until the child has exited and all files verify.
        try:
            after_guard = validate_authority(amendment, protocol, mode=mode, seed=seed, acknowledged=acknowledged)
            require(after_guard["provenance"] == guard["provenance"], "Recovery authority changed during worker lifetime")
            candidate = candidate_verify(directory, seed)
            require(memory_check["passed"], "Post-exit memory validation failed: STOP")
        except Exception as exc:
            atomic_write(directory / "parent_validation_failure.json", {**common,
                "failure_kind": "harness_integrity_failure", "error": f"{type(exc).__name__}: {exc}",
                "action": "STOP; preserve all records; no replay or automatic repair"})
            raise
        files = {**candidate["files"], relative(directory / "candidate_manifest.json"): sha256(directory / "candidate_manifest.json")}
        atomic_write(directory / "completion.json", {**common, "status": "complete",
            "candidate_manifest": {"path": relative(directory / "candidate_manifest.json"),
                "sha256": sha256(directory / "candidate_manifest.json")}, "files": files})
        if mode == "commissioning":
            require(verify_source(seed, root=ROOT)["passed"], "Commissioning comparison failed: STOP before any next source")
        print(json.dumps({"seed": seed, "mode": mode, "status": "complete", "telemetry": telemetry,
                          "memory_validation": memory_check}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("commissioning", "study"))
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--amendment", required=True, type=Path)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--acknowledge-authorized-recovery", action="store_true")
    args = parser.parse_args()
    run_source(args.amendment, args.protocol, args.mode, args.seed, args.acknowledge_authorized_recovery)


if __name__ == "__main__":
    main()
