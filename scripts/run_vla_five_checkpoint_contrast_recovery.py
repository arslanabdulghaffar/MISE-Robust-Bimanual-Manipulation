"""Operational-only Experiment B recovery: exactly one cell per native process.

The frozen evaluation function and passive metadata adapters are imported
unchanged. No model or simulator is imported in the scheduling process. A child
announces its PID and waits for an exclusive durable CLAIM before native imports.
The original evaluator closes its environment before returning; completion is
therefore published after that close, not before it. Every new gate decision is
also journaled durably as observed, including decisions preceding a native fault.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import faulthandler
import fcntl
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import traceback

import yaml
import run_vla_five_checkpoint_contrast as original

ROOT = original.ROOT
ORIGINAL_SHA = "f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2"
COMPLETED_SHA = "7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d"
FREEZE = "600edc2e70bbaaf61289c8f28df04a848d02255c"
INTERRUPTION = "2a6466c"
DEFAULT_AMENDMENT = ROOT / "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v1.yaml"
STATUSES = ("COMPLETE", "TECHNICAL_MISSING_NATIVE_RUNTIME", "TECHNICAL_MISSING_OTHER", "UNSTARTED")
NATIVE_SIGNALS = {signal.SIGSEGV, signal.SIGABRT, signal.SIGBUS, signal.SIGILL, signal.SIGFPE, signal.SIGKILL}
sha, now = original.sha, original.now


def relative(path):
    return str(Path(path).resolve().relative_to(ROOT.resolve()))


def fsync_directory(path):
    descriptor = os.open(Path(path), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def dump_new(path, value):
    """Exclusive file publication; only its separately bound marker is completion."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    fsync_directory(path.parent)


def cell_id(seed, variant):
    if type(seed) is not int or variant not in original.variants():
        raise ValueError("invalid cell identity")
    return f"seed_{seed}_{variant}"


def paths_for(amendment, seed, variant):
    namespace = ROOT / amendment["outputs"]["namespace"]
    stem = cell_id(seed, variant)
    result = {name: namespace / name / f"{stem}.json" for name in (
        "episodes", "claims", "completed", "ready", "launches", "worker_exits", "missing", "child_telemetry", "errors")}
    result["predictions"] = namespace / "predictions" / f"{stem}.jsonl"
    result["log"] = namespace / "logs" / f"{stem}.log"
    return result


def _check_namespace(value):
    path = (ROOT / value).resolve()
    research = (ROOT / "artifacts/research").resolve()
    if not path.is_relative_to(research) or path == research:
        raise ValueError("recovery namespace must be a new research subdirectory")
    frozen = original.read_protocol(check_files=False)
    for name in ("operations", "episodes", "visualization"):
        old = (ROOT / frozen["outputs"][name]).resolve()
        if path == old or path.is_relative_to(old) or old.is_relative_to(path):
            raise ValueError("recovery namespace overlaps original evidence")
    return path


def assert_frozen(amendment):
    protocol = original.read_protocol()
    if sha(original.PROTOCOL) != ORIGINAL_SHA:
        raise ValueError("original protocol changed")
    for path, digest in amendment.get("implementation_sha256", {}).items():
        if sha(ROOT / path) != digest:
            raise ValueError(f"operational implementation changed: {path}")
    completed = original.paths_for(protocol, 12001, "ungated")[0]
    if sha(completed) != COMPLETED_SHA:
        raise ValueError("original completed control changed")
    original.read_complete(protocol, 12001, "ungated")
    return protocol


def validate_queue(queue):
    cells = queue["cells"]
    if queue["assigned_total"] != 480 or [(c["seed"], c["variant"]) for c in cells] != original.schedule()[1:]:
        raise ValueError("queue is not the exact ordered 479 original unstarted cells")
    for cell in cells:
        setting = original.variants()[cell["variant"]]
        if cell["cell_id"] != cell_id(cell["seed"], cell["variant"]) or cell["model_seed"] != setting["model_seed"]:
            raise ValueError("queue identity/model changed")
        if cell.get("condition", cell.get("severity")) != setting["severity"]:
            raise ValueError("queue condition changed")
    return cells


def read_amendment(path=DEFAULT_AMENDMENT, *, check_files=True, require_remote=False):
    path = Path(path)
    amendment = yaml.safe_load(path.read_text())
    if (amendment["status"] != "FROZEN_READY_FOR_EXECUTION"
            or amendment["original_protocol"]["sha256"] != ORIGINAL_SHA
            or amendment["execution_freeze_commit"] != FREEZE
            or not amendment["interruption_commit"].startswith(INTERRUPTION)
            or amendment["completed_cell"]["sha256"] != COMPLETED_SHA
            or amendment["systemic_stop"]["maximum_native_missing"] != 2):
        raise ValueError("invalid recovery amendment identity/stop rule")
    _check_namespace(amendment["outputs"]["namespace"])
    if not (ROOT / amendment["outputs"]["visualization"]).resolve().is_relative_to(
            (ROOT / amendment["outputs"]["namespace"]).resolve()):
        raise ValueError("visualization must remain inside recovery namespace")
    if sha(ROOT / amendment["queue"]["path"]) != amendment["queue"]["sha256"]:
        raise ValueError("queue digest mismatch")
    validate_queue(json.loads((ROOT / amendment["queue"]["path"]).read_text()))
    commissioning = amendment["diagnostic_commissioning"]
    for prefix in ("manifest", "summary"):
        if sha(ROOT / commissioning[f"{prefix}_path"]) != commissioning[f"{prefix}_sha256"]:
            raise ValueError("commissioning binding changed")
    summary = json.loads((ROOT / commissioning["summary_path"]).read_text())
    if not summary["passed"] or summary["clean_worker_exits"] < 10 or summary["native_terminations"]:
        raise ValueError("diagnostic commissioning did not pass")
    if check_files:
        assert_frozen(amendment)
    amendment["_amendment_path"] = relative(path)
    amendment["_amendment_sha256"] = sha(path)
    amendment["_mode"] = "study"
    if require_remote:
        protocol = original.read_protocol()
        authority = original.require_pushed(protocol)
        head = authority["execution_commit"]
        subprocess.run(["git", "merge-base", "--is-ancestor", INTERRUPTION, head], cwd=ROOT, check=True)
        protected = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", INTERRUPTION], cwd=ROOT, text=True).splitlines())
        changed = set(subprocess.check_output(["git", "diff", "--name-only", INTERRUPTION], cwd=ROOT, text=True).splitlines())
        if protected & changed:
            raise ValueError("pre-interruption tracked evidence changed")
        bindings = [relative(path), amendment["queue"]["path"], *amendment["implementation_sha256"],
                    commissioning["manifest_path"], commissioning["summary_path"]]
        for source in bindings:
            committed = subprocess.check_output(["git", "show", f"{head}:{source}"], cwd=ROOT)
            if hashlib.sha256(committed).hexdigest() != sha(ROOT / source):
                raise ValueError(f"recovery authority not committed/pushed: {source}")
        amendment["_authority"] = authority
    return amendment


def read_commission_manifest(path):
    path = Path(path)
    manifest = json.loads(path.read_text())
    if manifest["classification"] != "NON_STUDY_DIAGNOSTIC" or manifest["original_protocol_sha256"] != ORIGINAL_SHA:
        raise ValueError("commissioning is not explicitly non-study")
    cells = manifest["cells"]
    keys = [(cell["seed"], cell["variant"]) for cell in cells]
    if len(cells) < 10 or len(set(keys)) != len(cells):
        raise ValueError("at least ten unique diagnostic fixtures required")
    study_seeds = {seed for seed, _ in original.schedule()}
    if any(type(seed) is not int or seed < 0 or seed in study_seeds or variant not in original.variants() for seed, variant in keys):
        raise ValueError("diagnostic cell uses unauthorized/non-reserved identity")
    settings = [original.variants()[variant] for _, variant in keys]
    if ({s["model_seed"] for s in settings} != {None, *original.MODELS}
            or {s["severity"] for s in settings if s["model_seed"] is not None} != set(original.CONDITIONS)):
        raise ValueError("commissioning does not cover ungated, all five checkpoints and three paths")
    audit = manifest["reserved_seed_audit"]
    if sha(ROOT / audit["path"]) != audit["sha256"]:
        raise ValueError("diagnostic seed audit mismatch")
    audited = json.loads((ROOT / audit["path"]).read_text())
    if (audited.get("approved_for_nonstudy_diagnostics") is not True or audited.get("status") != "PASS"
            or audited.get("confirmed_execution_collisions") != []
            or audited.get("confirmed_model_seed_collisions") != []
            or audited.get("unresolved_seed_candidates") != []
            or not {seed for seed, _ in keys} <= set(audited.get("reserved_diagnostic_seeds", []))):
        raise ValueError("diagnostic fixtures lack explicit collision-free seed clearance")
    _check_namespace(manifest["output_namespace"])
    amendment = {"_mode": "commission", "_manifest_path": relative(path), "_manifest_sha256": sha(path),
                 "_authority": {"execution_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()},
                 "outputs": {"namespace": manifest["output_namespace"],
                             "visualization": manifest["output_namespace"] + "/visualization"},
                 "implementation_sha256": manifest.get("implementation_sha256", {}),
                 "systemic_stop": {"maximum_native_missing": 1}, "commission_cells": cells}
    assert_frozen(amendment)
    return amendment


def _authority(amendment):
    return {"parent_commit": amendment["_authority"]["execution_commit"],
            "original_protocol_sha256": ORIGINAL_SHA,
            "amendment_sha256": amendment.get("_amendment_sha256"),
            "diagnostic_manifest_sha256": amendment.get("_manifest_sha256"),
            "mode": amendment["_mode"]}


def read_journal(path, *, cell=None):
    values = []
    with Path(path).open() as stream:
        for index, line in enumerate(stream):
            record = json.loads(line)
            if record["decision"]["decision_index"] != index or (cell and record["cell_id"] != cell):
                raise ValueError("prediction journal identity/order changed")
            values.append(record["decision"])
    return values


def read_complete(protocol, amendment, seed, variant):
    if amendment["_mode"] == "study" and (seed, variant) == (12001, "ungated"):
        if sha(original.paths_for(protocol, seed, variant)[0]) != COMPLETED_SHA:
            raise ValueError("preserved completed control changed")
        return original.read_complete(protocol, seed, variant)
    paths = paths_for(amendment, seed, variant)
    if not paths["completed"].exists():
        return None
    marker = json.loads(paths["completed"].read_text())
    claim = json.loads(paths["claims"].read_text())
    payload = json.loads(paths["episodes"].read_text())
    identity = cell_id(seed, variant)
    if (marker["cell_id"] != identity or claim["cell_id"] != identity
            or marker["result_sha256"] != sha(paths["episodes"])
            or marker["claim_sha256"] != sha(paths["claims"])
            or marker["prediction_journal_sha256"] != sha(paths["predictions"])
            or payload["fingerprint"] != original.fingerprint(protocol)
            or payload["recovery_authority"] != claim["recovery_authority"]
            or payload["result"]["worker_process_id"] != claim["worker_pid"]
            or payload["result"]["decisions"] != read_journal(paths["predictions"], cell=identity)):
        raise ValueError("recovery result/claim/completion/journal mismatch")
    expected_hash = amendment.get("_amendment_sha256") if amendment["_mode"] == "study" else amendment.get("_manifest_sha256")
    authority_key = "amendment_sha256" if amendment["_mode"] == "study" else "diagnostic_manifest_sha256"
    if claim["recovery_authority"][authority_key] != expected_hash:
        raise ValueError("saved cell belongs to a different operational freeze")
    return original.validate_row(payload["result"], seed, variant, protocol)


def classify_cell(protocol, amendment, seed, variant):
    paths = paths_for(amendment, seed, variant)
    malformed_completion = False
    try:
        row = read_complete(protocol, amendment, seed, variant)
    except (ValueError, KeyError, FileNotFoundError, json.JSONDecodeError):
        # A native fault may leave an incomplete marker or result. It is never
        # scored, but the parent's explicit, checksum-bound validation failure
        # must still permit assigned-population accounting and a durable STOP.
        if not paths["missing"].exists():
            raise
        row, malformed_completion = None, True
    if row is not None:
        return "COMPLETE"
    if paths["missing"].exists():
        record = json.loads(paths["missing"].read_text())
        if (record["cell_id"] != cell_id(seed, variant) or record["status"] not in STATUSES[1:3]
                or record["claim_sha256"] != sha(paths["claims"])
                or record["worker_exit_sha256"] != sha(paths["worker_exits"])):
            raise ValueError("technical-missing provenance changed")
        if malformed_completion and not json.loads(paths["worker_exits"].read_text())["completion_validation_error"]:
            raise ValueError("malformed completion lacks explicit parent validation failure")
        return record["status"]
    if paths["claims"].exists():
        raise RuntimeError("orphan claimed cell; no retry and no invented native diagnosis")
    return "UNSTARTED"


def _proc(pid):
    try:
        result = {}
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            for key in ("VmRSS", "VmHWM", "Threads"):
                if line.startswith(key + ":"):
                    result[key] = int(line.split()[1]) * (1024 if key != "Threads" else 1)
        return result
    except (FileNotFoundError, ProcessLookupError):
        return None


def _container_memory():
    result = {}
    for name in ("memory.current", "memory.peak", "memory.max", "memory.events"):
        path = Path("/sys/fs/cgroup") / name
        if path.exists():
            result[name] = path.read_text().strip()
    return result


def _gpu_snapshot():
    try:
        result = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_gpu_memory,gpu_uuid", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=10)
        return {"returncode": result.returncode, "process_memory_csv": result.stdout.strip(),
                "stderr": result.stderr.strip(), "scope": "device/process snapshot; MIG may report N/A"}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"unavailable": str(error)}


@contextmanager
def journaled_adapters(module, directory, journal_path, identity):
    """Append actual records after frozen inference, never alter model inputs."""
    journal_path = Path(journal_path)
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    with journal_path.open("x", encoding="utf-8") as journal:
        journal.flush()
        os.fsync(journal.fileno())
        fsync_directory(journal_path.parent)
        with original.passive_adapters(module, directory, call_offset=0):
            frame_factory = module.GateFrames

            def make_frames(legacy_directory):
                frames = frame_factory(legacy_directory)
                capture = frames.capture

                def record(raw, gate, decision):
                    # Persist before PNG bookkeeping, including an anomalous prediction.
                    journal.write(json.dumps({"cell_id": identity, "recorded_at": now(), "decision": decision},
                                             sort_keys=True, allow_nan=False) + "\n")
                    journal.flush()
                    os.fsync(journal.fileno())
                    return capture(raw, gate, decision)

                frames.capture = record
                return frames

            module.GateFrames = make_frames
            try:
                yield
            finally:
                module.GateFrames = frame_factory


def _matched_isolation(frozen, protocol, amendment, row):
    if amendment["_mode"] != "study" or row["model_seed"] is None:
        return {}, []
    seed, model = row["seed"], row["model_seed"]
    references = {"shared_ungated": "ungated"}
    if row["severity"] != "clean":
        references["same_model_clean"] = f"model_{model}_clean"
    available, unavailable = {}, []
    reference_rows = {}
    for label, variant in references.items():
        reference = read_complete(protocol, amendment, seed, variant)
        if reference is None:
            status = classify_cell(protocol, amendment, seed, variant)
            if status not in STATUSES[1:3]:
                raise ValueError("reference is not an earlier complete or technical-missing assignment")
            unavailable.append({"reference": label, "cell_id": cell_id(seed, variant), "status": status})
        else:
            reference_rows[label] = reference
            available[label] = frozen.isolation_pair(reference, row)
    if row["gate_rejection"] is None and "shared_ungated" in reference_rows:
        keys = ("action_sha256", "physics_qpos_sha256", "control_steps", "completed_steps", "recovery_attempts",
                "simulation_seconds", "success", "independent_full_task_success")
        mismatches = [key for key in keys if row[key] != reference_rows["shared_ungated"][key]]
        available["shared_ungated_complete_execution"] = {"passed": not mismatches, "mismatched_fields": mismatches}
    return available, unavailable


def scientific_integrity_failure(row):
    return bool(row["runner_exception"] or row["direct_object_write"]
                or any(not check["passed"] for check in row["matched_isolation"].values())
                or not row["isolation"]["all_gate_raw_inputs_unchanged"] or not row["isolation"]["all_gate_inputs_disjoint"])


def _worker(launch_path):
    """Private, single-use child entrypoint. No native imports before CLAIM."""
    faulthandler.enable(all_threads=True)
    launch_path = Path(launch_path)
    launch = json.loads(launch_path.read_text())
    mode = launch["mode"]
    seed, variant = launch["seed"], launch["variant"]
    # Reading only lightweight authority before announcing readiness is deliberate.
    amendment = ({"outputs": launch["outputs"], "_mode": mode})
    paths = paths_for(amendment, seed, variant)
    if paths["launches"].resolve() != launch_path.resolve():
        raise ValueError("worker launch is outside assigned namespace")
    child_start = {"at": now(), "pid": os.getpid(), "process": _proc(os.getpid()),
                   "container_memory": _container_memory()}
    dump_new(paths["ready"], {"worker_pid": os.getpid(), "cell_id": cell_id(seed, variant),
                              "launch_sha256": sha(launch_path), "child_start": child_start})
    if sys.stdin.readline().strip() != "CLAIM_DURABLE_GO":
        raise RuntimeError("parent did not publish claim; no native imports or evaluation")
    claim = json.loads(paths["claims"].read_text())
    if (claim["worker_pid"] != os.getpid() or claim["launch_sha256"] != sha(launch_path)
            or claim["cell_id"] != cell_id(seed, variant)):
        raise ValueError("worker/claim mismatch")
    if mode == "study":
        # The private child CLI must not bypass the independently verified push
        # gate; parent validation alone is not an execution capability.
        amendment = read_amendment(ROOT / launch["amendment_path"], require_remote=True)
    elif mode == "commission":
        amendment = read_commission_manifest(ROOT / launch["manifest_path"])
    else:
        raise ValueError("unknown worker mode")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if (head != claim["parent_commit"] or launch["parent_commit"] != claim["parent_commit"]
            or amendment["_authority"]["execution_commit"] != claim["parent_commit"]
            or claim["recovery_authority"] != _authority(amendment)):
        raise ValueError("execution authority changed before native initialization")
    if mode == "study" and (seed, variant) not in original.schedule()[1:]:
        raise ValueError("worker assigned completed/nonstudy cell")
    if mode == "commission" and {"seed": seed, "variant": variant} not in [
            {"seed": c["seed"], "variant": c["variant"]} for c in amendment["commission_cells"]]:
        raise ValueError("worker not registered in diagnostic manifest")
    protocol = assert_frozen(amendment)
    try:
        # A gated policy is fully constructed before the one environment exists.
        import torch
        import run_vla_closed_loop_contrast as frozen
        if os.environ.get("MUJOCO_GL") != "osmesa" or not torch.cuda.is_available():
            raise ValueError("frozen CUDA/OSMesa runtime unavailable")
        torch.cuda.reset_peak_memory_stats()
        gpu_before = {"allocated": torch.cuda.memory_allocated(), "reserved": torch.cuda.memory_reserved()}
        model = original.variants()[variant]["model_seed"]
        policy = (frozen.TorchVLAPlanner(ROOT / protocol["models"]["checkpoints"][model]["path"], device="cuda")
                  if model is not None else None)
        runtime = frozen.provenance("cuda")
        transform_protocol = yaml.safe_load((ROOT / protocol["contrast_implementation"]["source_protocol"]).read_text())
        directory = (ROOT / amendment["outputs"]["visualization"] / variant
                     if mode == "study" and seed == 12001 and model is not None else None)
        began = now()
        with journaled_adapters(frozen, directory, paths["predictions"], cell_id(seed, variant)):
            row = frozen.evaluate_episode(seed, variant, protocol, transform_protocol,
                                          ROOT / protocol["scene"]["path"], policy, "cuda")
        row.update(worker_process_id=os.getpid(), model_call_start_index_in_worker=0 if model is not None else None,
                   study_id=protocol["study_id"], checkpoint_sha256=protocol["models"]["checkpoints"][model]["sha256"] if model is not None else None,
                   legacy_diagnostic_episode_id=f"phase5-{variant}-{seed}")
        row["execution_reached_mask"] = original.execution_mask(row)
        row["matched_isolation"], row["matched_reference_unavailable"] = _matched_isolation(frozen, protocol, amendment, row)
        payload = {"schema_version": "mise.research.five-checkpoint-contrast-episode.v1", "fingerprint": original.fingerprint(protocol),
                   "created_at": began, "completed_at": now(), "authority": amendment["_authority"],
                   "recovery_authority": _authority(amendment), "classification": "STUDY" if mode == "study" else "NON_STUDY_DIAGNOSTIC",
                   "runtime": runtime, "result": row}
        dump_new(paths["episodes"], payload)
        original.validate_row(row, seed, variant, protocol)
        if row["decisions"] != read_journal(paths["predictions"], cell=cell_id(seed, variant)):
            raise ValueError("journal does not reproduce actual reached decisions")
        dump_new(paths["completed"], {"cell_id": cell_id(seed, variant), "seed": seed, "variant": variant,
                                     "worker_pid": os.getpid(), "completed_at": now(), "result_sha256": sha(paths["episodes"]),
                                     "claim_sha256": sha(paths["claims"]), "prediction_journal_sha256": sha(paths["predictions"]),
                                     "environment_closed_before_result_publication": True})
        torch.cuda.synchronize()
        ending = {"at": now(), "pid": os.getpid(), "process": _proc(os.getpid()), "container_memory": _container_memory(),
                  "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                  "cuda_device": torch.cuda.get_device_name(), "gpu_memory_before_bytes": gpu_before,
                  "gpu_memory_after_bytes": {"allocated": torch.cuda.memory_allocated(), "reserved": torch.cuda.memory_reserved()},
                  "gpu_peak_allocated_bytes": torch.cuda.max_memory_allocated(), "gpu_peak_reserved_bytes": torch.cuda.max_memory_reserved(),
                  "environment_closed": True, "exactly_one_evaluation_call": True}
        dump_new(paths["child_telemetry"], {"cell_id": cell_id(seed, variant), "start": child_start, "end": ending,
                                           "scientific_integrity_failure": scientific_integrity_failure(row)})
        print(json.dumps({"cell_id": cell_id(seed, variant), "complete": True, "success": row["success"],
                          "failure_category": row["failure_category"], "decision_count": row["decision_count"]}), flush=True)
        return 2 if scientific_integrity_failure(row) else 0
    except BaseException:
        if not paths["errors"].exists():
            dump_new(paths["errors"], {"cell_id": cell_id(seed, variant), "at": now(), "traceback": traceback.format_exc()})
        raise


def native_returncode(returncode):
    return type(returncode) is int and returncode < 0 and -returncode in NATIVE_SIGNALS


def resource_health_findings(before, after, pid):
    """Positive operational warnings only; unavailable metrics are not diagnoses."""
    findings = []

    def events(snapshot):
        rows = snapshot.get("container_memory", {}).get("memory.events", "").splitlines()
        result = {}
        for row in rows:
            fields = row.split()
            if len(fields) == 2 and fields[1].isdigit():
                result[fields[0]] = int(fields[1])
        return result

    first, second = events(before), events(after)
    for key in ("oom", "oom_kill", "oom_group_kill"):
        if key in first and key in second and second[key] > first[key]:
            findings.append({"finding": "container_memory_event_increased", "event": key,
                             "before": first[key], "after": second[key],
                             "causal_interpretation": "none; a positive container resource-health warning"})
    gpu = after.get("gpu", {})
    if pid is not None and gpu.get("returncode") == 0:
        for row in gpu.get("process_memory_csv", "").splitlines():
            fields = row.split(",")
            if fields and fields[0].strip().isdigit() and int(fields[0].strip()) == pid:
                findings.append({"finding": "reaped_worker_still_listed_in_gpu_process_snapshot", "worker_pid": pid,
                                 "row": row, "causal_interpretation": "none; process GPU cleanup not yet demonstrated"})
    return findings


def launch_worker(protocol, amendment, seed, variant):
    paths = paths_for(amendment, seed, variant)
    if any(path.exists() for path in paths.values()):
        raise FileExistsError("worker identity already used; never rerun or overwrite")
    setting = original.variants()[variant]
    launch = {"mode": amendment["_mode"], "seed": seed, "variant": variant, "outputs": amendment["outputs"],
              "amendment_path": amendment.get("_amendment_path"), "manifest_path": amendment.get("_manifest_path"),
              "parent_commit": amendment["_authority"]["execution_commit"], "created_at": now()}
    dump_new(paths["launches"], launch)
    paths["log"].parent.mkdir(parents=True, exist_ok=True)
    began, parent_started = time.monotonic(), now()
    before = {"container_memory": _container_memory(), "gpu": _gpu_snapshot()}
    peak_rss, last_alive, ready, claimed = 0, None, None, False
    child, returncode, go_sent, stage = None, None, False, "launch"
    parent_errors = []
    with paths["log"].open("x") as log:
        try:
            child = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()), "--worker-launch", str(paths["launches"])],
                                     cwd=ROOT, env={**os.environ, "MUJOCO_GL": "osmesa", "PYTHONFAULTHANDLER": "1"},
                                     stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True)
            stage = "await_readiness"
            while child.poll() is None and not paths["ready"].exists():
                if time.monotonic() - began > 60:
                    # No GO was sent: the child cannot have begun native work.
                    child.terminate()
                    raise TimeoutError("non-native child readiness deadline exceeded")
                time.sleep(.02)
            if paths["ready"].exists() and child.poll() is None:
                stage = "validate_readiness"
                # READY may still be flushing; GO remains withheld meanwhile.
                for _ in range(100):
                    try:
                        ready = json.loads(paths["ready"].read_text())
                        break
                    except json.JSONDecodeError:
                        time.sleep(.01)
                if ready is None or ready["worker_pid"] != child.pid or ready["launch_sha256"] != sha(paths["launches"]):
                    raise ValueError("child readiness/identity mismatch")
                checkpoint = protocol["models"]["checkpoints"][setting["model_seed"]] if setting["model_seed"] is not None else None
                claim = {"cell_id": cell_id(seed, variant), "seed": seed, "variant": variant, "model_seed": setting["model_seed"],
                         "condition": setting["severity"], "checkpoint": checkpoint, "worker_pid": child.pid,
                         "parent_pid": os.getpid(), "parent_commit": launch["parent_commit"], "start_timestamp": now(),
                         "protocol_sha256": ORIGINAL_SHA, "amendment_sha256": amendment.get("_amendment_sha256"),
                         "recovery_authority": _authority(amendment), "launch_sha256": sha(paths["launches"])}
                stage = "write_claim"
                dump_new(paths["claims"], claim)
                claimed = True
                stage = "send_go"
                child.stdin.write("CLAIM_DURABLE_GO\n")
                child.stdin.flush()
                go_sent = True
        except BaseException:
            parent_errors.append({"stage": stage, "traceback": traceback.format_exc()})
        finally:
            # Every launched child is reaped, including READY/CLAIM/GO failures.
            # Before GO, EOF aborts before native imports. After GO, do not kill
            # a valid ongoing episode: await its original bounded evaluator.
            claimed = claimed or paths["claims"].exists()
            if child is not None:
                try:
                    child.stdin.close()
                except (OSError, ValueError):
                    parent_errors.append({"stage": "close_go_pipe", "traceback": traceback.format_exc()})
                while child.poll() is None:
                    process = _proc(child.pid)
                    if process:
                        last_alive = process
                        peak_rss = max(peak_rss, process.get("VmRSS", 0), process.get("VmHWM", 0))
                    time.sleep(.25)
                returncode = child.wait()
            try:
                log.flush()
                os.fsync(log.fileno())
            except OSError:
                parent_errors.append({"stage": "flush_worker_log", "traceback": traceback.format_exc()})
    row, validation_error = None, None
    try:
        row = read_complete(protocol, amendment, seed, variant)
    except Exception:
        validation_error = traceback.format_exc()
    pid = child.pid if child is not None else None
    after = {"container_memory": _container_memory(), "gpu": _gpu_snapshot()}
    telemetry = {"cell_id": cell_id(seed, variant), "seed": seed, "variant": variant, "worker_pid": pid,
                 "parent_pid": os.getpid(), "parent_started_at": parent_started, "finished_at": now(),
                 "wall_seconds": time.monotonic() - began, "returncode": returncode,
                 "native_termination": native_returncode(returncode), "signal": -returncode if returncode is not None and returncode < 0 else None,
                 "claim_exists": claimed, "valid_completion": row is not None, "completion_validation_error": validation_error,
                 "starting_process": ready.get("child_start", {}).get("process") if ready else None,
                 "peak_observed_rss_bytes": peak_rss, "last_alive_process": last_alive,
                 "ending_process_after_exit": _proc(pid) if pid is not None else None, "resource_before": before,
                 "resource_after": after, "resource_health_findings": resource_health_findings(before, after, pid),
                 "log": relative(paths["log"]), "log_sha256": sha(paths["log"]),
                 "child_telemetry": relative(paths["child_telemetry"]) if paths["child_telemetry"].exists() else None,
                 "child_telemetry_sha256": sha(paths["child_telemetry"]) if paths["child_telemetry"].exists() else None,
                 "process_cleanup_verified": child is None or _proc(pid) is None,
                 "parent_error": parent_errors[0] if parent_errors else None, "parent_errors": parent_errors,
                 "go_sent": go_sent, "worker_launched": child is not None,
                 "scope": "operational resource lifecycle; not a deployment performance measurement"}
    dump_new(paths["worker_exits"], telemetry)
    if claimed and row is None:
        status = "TECHNICAL_MISSING_NATIVE_RUNTIME" if native_returncode(returncode) else "TECHNICAL_MISSING_OTHER"
        dump_new(paths["missing"], {"cell_id": cell_id(seed, variant), "status": status, "at": now(),
                                   "claim_sha256": sha(paths["claims"]), "worker_exit_sha256": sha(paths["worker_exits"]),
                                   "scientific_success": None, "gate_rejection": None,
                                   "retained_partial_result": relative(paths["episodes"]) if paths["episodes"].exists() else None,
                                   "prediction_journal": relative(paths["predictions"]) if paths["predictions"].exists() else None,
                                   "prediction_journal_sha256": sha(paths["predictions"]) if paths["predictions"].exists() else None})
    return telemetry, row


def stop_reason(telemetry, row, native_count, maximum_native):
    if telemetry.get("parent_error"):
        return "parent_orchestration_error"
    if telemetry.get("resource_health_findings"):
        return "positive_systemic_resource_health_warning"
    if telemetry["completion_validation_error"]:
        return "completion_or_hash_integrity_failure"
    if row is not None and scientific_integrity_failure(row):
        return "scientific_integrity_failure"
    if not telemetry["claim_exists"] or not telemetry["process_cleanup_verified"]:
        return "worker_lifecycle_not_verified"
    if native_count >= maximum_native:
        return "prospective_native_termination_limit_reached"
    if telemetry["returncode"] != 0 and not telemetry["native_termination"]:
        return "non_native_worker_error"
    if row is None and not telemetry["native_termination"]:
        return "missing_completion_without_native_termination"
    return None


def _accounting(protocol, amendment, cells):
    counts = Counter(classify_cell(protocol, amendment, seed, variant) for seed, variant in cells)
    return {status: counts[status] for status in STATUSES}


def collect(amendment, *, resume=False):
    protocol = assert_frozen(amendment)
    mode = amendment["_mode"]
    namespace = ROOT / amendment["outputs"]["namespace"]
    namespace.mkdir(parents=True, exist_ok=True)
    terminal_path = namespace / "terminal.json"
    if terminal_path.exists():
        raise RuntimeError("terminal state exists; STOP, do not resume without a new author decision")
    study = mode == "study"
    cells = original.schedule()[1:] if study else [(c["seed"], c["variant"]) for c in amendment["commission_cells"]]
    population = original.schedule() if study else cells
    if not resume and any(paths_for(amendment, seed, variant)["launches"].exists() for seed, variant in cells):
        raise FileExistsError("prior launches exist; explicit --resume only validates/skips recorded cells")
    stop, native_count = None, 0
    for seed, variant in cells:
        exit_path = paths_for(amendment, seed, variant)["worker_exits"]
        if exit_path.exists():
            previous = json.loads(exit_path.read_text())
            native_count += int(previous["native_termination"])
            row = read_complete(protocol, amendment, seed, variant)
            stop = stop_reason(previous, row, native_count, amendment["systemic_stop"]["maximum_native_missing"])
            if stop:
                break
    with (namespace / "execution.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Also acquire the original experiment's parent lock to exclude its CLI.
        legacy_lock = ROOT / protocol["outputs"]["operations"] / "execution.lock"
        with legacy_lock.open("a") as cross_process_lock:
            fcntl.flock(cross_process_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for seed, variant in cells:
                if stop:
                    break
                status = classify_cell(protocol, amendment, seed, variant)
                if status != "UNSTARTED":
                    continue
                # Before every new CLAIM: source/weights intact, parent healthy,
                # unchanged execution commit, no reuse of any claimed identity.
                assert_frozen(amendment)
                if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() != amendment["_authority"]["execution_commit"]:
                    raise ValueError("parent execution HEAD changed")
                telemetry, row = launch_worker(protocol, amendment, seed, variant)
                native_count += int(telemetry["native_termination"])
                stop = stop_reason(telemetry, row, native_count, amendment["systemic_stop"]["maximum_native_missing"])
                print(json.dumps({"cell_id": cell_id(seed, variant), "returncode": telemetry["returncode"],
                                  "status": classify_cell(protocol, amendment, seed, variant),
                                  "success": row["success"] if row else None,
                                  "first_rejected_phase": row["gate_rejection"]["expected_phase"] if row and row["gate_rejection"] else None,
                                  "native_termination_count": native_count, "stop_reason": stop}), flush=True)
    counts = _accounting(protocol, amendment, population)
    terminal = {"status": "PROSPECTIVE_STOP" if stop else "QUEUE_EXHAUSTED", "reason": stop, "at": now(),
                "assigned_total": 480 if study else len(cells), "counts": counts, "native_termination_count": native_count,
                "recovery_authority": _authority(amendment), "no_rerun_or_replacement": True,
                "no_further_execution_authorized": True}
    dump_new(terminal_path, terminal)
    if not study:
        exits = [json.loads(paths_for(amendment, seed, variant)["worker_exits"].read_text()) for seed, variant in cells
                 if paths_for(amendment, seed, variant)["worker_exits"].exists()]
        clean = sum(e["returncode"] == 0 and e["valid_completion"] and e["process_cleanup_verified"] for e in exits)
        summary = {"classification": "NON_STUDY_DIAGNOSTIC", "passed": not stop and clean == len(cells),
                   "workers_assigned": len(cells), "workers_attempted": len(exits), "clean_worker_exits": clean,
                   "native_terminations": native_count, "terminal": terminal, "manifest_sha256": amendment["_manifest_sha256"],
                   "worker_exit_files": [{"path": relative(paths_for(amendment, seed, variant)["worker_exits"]),
                                          "sha256": sha(paths_for(amendment, seed, variant)["worker_exits"])}
                                         for seed, variant in cells if paths_for(amendment, seed, variant)["worker_exits"].exists()],
                   "scientific_inference": "none; full fixture episodes commission lifecycle and immutable interfaces only",
                   "success_or_class_accuracy_required": False}
        dump_new(namespace / "summary.json", summary)
    return terminal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--validate-only", action="store_true")
    group.add_argument("--study", action="store_true")
    group.add_argument("--commission", action="store_true")
    group.add_argument("--worker-launch", help=argparse.SUPPRESS)
    parser.add_argument("--amendment", type=Path, default=DEFAULT_AMENDMENT)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.worker_launch:
        return _worker(args.worker_launch)
    if args.commission:
        if args.manifest is None:
            parser.error("--commission requires --manifest")
        amendment = read_commission_manifest(args.manifest)
    else:
        amendment = read_amendment(args.amendment, require_remote=args.study)
    if args.validate_only:
        print("Recovery authority, original hashes and immutable queue valid; no native execution.")
        return 0
    terminal = collect(amendment, resume=args.resume)
    return 0 if terminal["status"] == "QUEUE_EXHAUSTED" else 2


if __name__ == "__main__":
    sys.exit(main())
