#!/usr/bin/env python3
"""Explicit, one-assignment Stage 1 dispatcher; never run during repair.

No batch mode, arbitrary entrypoint, retries, inference, analysis or standalone
continuation is exposed. The private child mode requires its exact durable
outer claim. All scientific imports occur after the narrow authority gate.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from mise.reviewer_round2_d_stage1_ledger import (
    ROOT, COLLECTION, TRAINING, OPERATIONS, TERMINAL_SCHEMA, append_event,
    assignment_id, descriptor, load_state, read_bound, require, verify_terminal,
    write_new,
)
from mise.reviewer_round2_d_stage1_authority import (
    DATA, MODELS, LEDGER, authorize_operation, verify_remote_binding,
)

DISPATCH_OPERATIONS = tuple(sorted(OPERATIONS - {"D1_FINAL_TEST_SCHEDULE_CONTINUATION"}))


def canonical_output(operation, seed=None, cell=None, fit_seed=None):
    if operation in COLLECTION:
        return ROOT / DATA / "sources" / f"source_{seed}"
    if operation in TRAINING:
        part = f"d1/{cell}/seed_{fit_seed}" if operation == "D1_TRAINING" else f"d2_augmented/seed_{fit_seed}"
        return ROOT / MODELS / part
    paths = {"TRAIN_VALIDATION_SEAL": f"{DATA}/manifests/train_validation",
             "MODEL_SELECTION_REGISTRY": f"{MODELS}/model_selection_registry.json",
             "DATA_SEAL": f"{DATA}/manifests/final_test",
             "BLIND_ANNOTATION_EXPORT": f"{DATA}/annotations/public", "PROVENANCE_VERIFY": LEDGER}
    require(operation in paths, "Operation has no Stage 1 dispatcher")
    return ROOT / paths[operation]


def gate(args):
    return authorize_operation(args.operation, args.authority,
        output=canonical_output(args.operation, args.seed, args.cell, args.fit_seed),
        seed=args.seed, cell=args.cell, fit_seed=args.fit_seed, for_claim=not args.child)


def append(guard, payload):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return append_event(ROOT / LEDGER, payload, authority_sha256=guard["authority_sha256"],
                        protocol_sha256=guard["protocol_sha256"], review_protocol_sha256=guard["review_protocol_sha256"], repository_head=head)


def state_now(guard):
    return load_state(ROOT / LEDGER, guard["authority_sha256"], guard["protocol_sha256"], review_protocol_sha256=guard["review_protocol_sha256"])


def verify_live_inputs(guard, operation):
    """No fake success path: production always invokes actual read-only Git."""
    state = state_now(guard)
    if operation in TRAINING:
        for key in ("manifest", "audit", "stage1_validation"):
            verify_remote_binding(state["tv_seal"][key])
    elif operation in COLLECTION and COLLECTION[operation] == "final_test":
        verify_remote_binding(state["registry"]["registry"])
    return state


def verify_remote_barrier(guard):
    state = state_now(guard)
    target = "tv_seal" if not state["tv_remote"] else "registry"
    bindings = []
    for name, item in state[target].items():
        if isinstance(item, dict) and "path" in item and "sha256" in item:
            bindings.append({"name": name, "descriptor": item, "verification": verify_remote_binding(item)})
    commits = {row["verification"]["commit"] for row in bindings}
    require(len(commits) == 1, "Remote/local HEAD changed during barrier verification")
    return append(guard, {"kind": "REMOTE", "operation": "PROVENANCE_VERIFY", "target": target,
                          "bindings": bindings, "remote_verification_commit": next(iter(commits))})


def _metadata_result(guard, outputs, assignment_dir):
    return write_new(assignment_dir / "result.json", {"schema": "mise.D.stage1.dispatch-result.v1",
        "operation": guard["operation"], "authority_sha256": guard["authority_sha256"],
        "protocol_sha256": guard["protocol_sha256"], "status": "PASS", "purpose": "SCIENTIFIC",
        "outputs": outputs, "scientific_effect_analysis": False})


def invoke_child(args, guard):
    """Fixed dispatch table; never accept a module/script from CLI input."""
    state = verify_live_inputs(guard, args.operation)
    identity = assignment_id(args.operation, seed=args.seed, cell=args.cell, fit_seed=args.fit_seed)
    claim = state["active"]
    require(claim and claim["assignment_id"] == identity and claim["operation"] == args.operation,
            "Child requires its existing exact outer assignment claim")
    require(claim.get("started", {}).get("pid") == os.getpid(), "Child is not the durably registered process")
    require(claim.get("command") == [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]], "Child arguments differ from durable command")
    assignment_dir = ROOT / LEDGER / "assignments" / identity
    output = canonical_output(args.operation, args.seed, args.cell, args.fit_seed)
    if args.operation in COLLECTION:
        # Adapted parent retains the frozen inner claim/close/completion/reap
        # ordering. Its fixed child entrypoint is the versioned Stage 1 shim.
        from mise.reviewer_round2_d_stage1_bridge import load_frozen_module
        module = load_frozen_module("collect_reviewer_round2_d1")
        module.run(argparse.Namespace(mode="scientific", protocol=args.authority,
                   seed=args.seed, output=str(output), worker=False))
    elif args.operation in TRAINING:
        from mise.reviewer_round2_d_stage1_bridge import load_frozen_module
        name = "train_reviewer_round2_d1" if args.operation == "D1_TRAINING" else "train_reviewer_round2_d2_augmented"
        module = load_frozen_module(name)
        manifest = state["tv_seal"]["manifest"]["path"] if args.operation == "D1_TRAINING" else "data/vla_planner_v1/records.jsonl"
        argv = ["--protocol", args.authority, "--mode", "scientific", "--manifest", str(ROOT / manifest),
                "--output", str(output), "--pretrained-weights", args.pretrained_weights,
                "--fit-seed", str(args.fit_seed), "--device", args.device]
        if args.operation == "D1_TRAINING":
            argv += ["--cell", args.cell]
        module.main(argv)
    elif args.operation in ("TRAIN_VALIDATION_SEAL", "DATA_SEAL"):
        from validate_reviewer_round2_d_stage1_seal import main
        stage = "train_validation" if args.operation == "TRAIN_VALIDATION_SEAL" else "final_test"
        outputs = main(["--authority", args.authority, "--stage", stage, "--output", str(output)])
        _metadata_result(guard, outputs, assignment_dir)
    elif args.operation == "MODEL_SELECTION_REGISTRY":
        from validate_reviewer_round2_d_stage1_registry import run
        outputs = run(args.authority, output, state["tv_seal"], [row["parent_exit"] for row in state["fits"]])
        _metadata_result(guard, outputs, assignment_dir)
    elif args.operation == "BLIND_ANNOTATION_EXPORT":
        from export_reviewer_round2_d_stage1_annotations import main
        exported = main(["--authority", args.authority, "--observation-seal", str(ROOT / state["final_seal"]["stage1_validation"]["path"]),
                         "--public-output", str(output), "--private-output", str(ROOT / DATA / "annotations/private")])
        _metadata_result(guard, {"export_provenance": exported}, assignment_dir)
    else:
        raise PermissionError("No child dispatch for this operation")


def collect_evidence(operation, output, assignment_dir):
    if operation in COLLECTION:
        completion = json.loads((output / "completion.json").read_text())
        return {"claim": descriptor(output / "claim.json"), "completion": descriptor(output / "completion.json"),
                "records": completion["records"], "worker_parent_exit": descriptor(output / "parent_exit.json")}
    if operation in TRAINING:
        return {"training_plan": descriptor(output / "training_plan.json"),
                "training_provenance": descriptor(output / "training_provenance.json"),
                "checkpoint": descriptor(output / "checkpoint.pt"),
                "epochs": [descriptor(output / f"epoch_{epoch:02d}.json") for epoch in range(1, 13)]}
    result = descriptor(assignment_dir / "result.json")
    evidence = {"result": result}
    if operation == "DATA_SEAL":
        receipt = verify_new_outcome_seal(read_bound(result))
        evidence["outcome_acceptance"] = write_new(assignment_dir / "outcome_acceptance.json", receipt)
    return evidence


def verify_new_outcome_seal(result, *, root=ROOT):
    """Only initial DATA_SEAL acceptance consumes B; export replay never does."""
    require(result.get("operation") == "DATA_SEAL", "Outcome verification is restricted to initial DATA_SEAL")
    from mise.reviewer_round2_d_stage1_seals import build_outcome_seal
    outputs = result["outputs"]
    manifest = read_bound(outputs["manifest"], root=root)
    actual = read_bound(outputs["outcome_seal"], root=root)
    expected = build_outcome_seal(root=root, manifest=manifest, authority_sha256=result["authority_sha256"])
    require(actual == {**expected, "observation_manifest": outputs["manifest"]}, "New outcome seal differs from exact source-bound reconstruction")
    return {"schema": "mise.D.stage1.outcome-initial-acceptance.v1", "status": "PASS",
            "authority_sha256": result["authority_sha256"], "outcome_seal": outputs["outcome_seal"],
            "observation_manifest": outputs["manifest"], "verification_scope": "DATA_SEAL_INITIAL_ACCEPTANCE_ONLY",
            "scientific_effect_analysis": False}


def failure_evidence(operation, output, assignment_dir):
    """Preserve even pre-plan failures; no metric aggregation or binary loads."""
    names = ("claim.json", "started.json", "parent_exit.json", "failure.json", "technical_timeout.json") if operation in COLLECTION else ("training_plan.json", "training_failure.json", "training_provenance.json") if operation in TRAINING else ()
    evidence = {name.replace(".json", ""): descriptor(output / name) for name in names if (output / name).is_file()}
    if operation in TRAINING:
        epochs = []
        last = None
        for epoch in range(1, 13):
            path = output / f"epoch_{epoch:02d}.json"
            if path.is_file():
                item = descriptor(path)
                try:
                    row = json.loads(path.read_text())
                    valid = row.get("epoch") == epoch
                except (ValueError, TypeError, AttributeError):
                    valid = False
                epochs.append({"artifact": item, "epoch_identity_valid": valid, "epoch": epoch if valid else None})
                if valid:
                    last = epoch
        checkpoints = [descriptor(path) for path in
            [output / "checkpoint.pt", *(output / f"checkpoint_epoch_{epoch:02d}.pt" for epoch in range(1, 13))]
            if path.is_file()]
        evidence["partial_training_state"] = {"status": "PRESERVED_NOT_A_COMPLETE_FIT", "last_durable_epoch": last,
            "epoch_metadata": epochs, "checkpoint_artifacts": checkpoints,
            "checkpoint_payloads_deserialized": False, "checkpoint_format_validated": False}
    for name in ("stdout.log", "stderr.log"):
        if (assignment_dir / name).is_file():
            evidence[name] = descriptor(assignment_dir / name)
    return evidence


def supervise(args, guard):
    state = verify_live_inputs(guard, args.operation)
    require(state["active"] is None, "Unfinished claim must not be relaunched")
    identity = assignment_id(args.operation, seed=args.seed, cell=args.cell, fit_seed=args.fit_seed)
    output = canonical_output(args.operation, args.seed, args.cell, args.fit_seed)
    require(not output.exists(), "Output already exists; never reuse or replace a failed assignment")
    if args.operation in TRAINING:
        require(args.pretrained_weights is not None, "Frozen pretrained weights path required")
    # Pipe publication is operational synchronization only. It does not consume
    # any scientific RNG or permit the child to pass its gate before START.
    read_fd, release_fd = os.pipe()
    command = [sys.executable, str(Path(__file__).resolve()), "--operation", args.operation, "--authority", args.authority,
               "--child", "--release-fd", str(read_fd)]
    for flag, value in (("--seed", args.seed), ("--cell", args.cell), ("--fit-seed", args.fit_seed)):
        if value is not None:
            command += [flag, str(value)]
    if args.operation in TRAINING:
        command += ["--pretrained-weights", args.pretrained_weights, "--device", args.device]
    input_seals = state["tv_seal"] if args.operation in TRAINING or args.operation in ("DATA_SEAL", "MODEL_SELECTION_REGISTRY") else {}
    claim = {"kind": "CLAIM", "operation": args.operation, "assignment_id": identity, "seed": args.seed,
             "cell": args.cell, "fit_seed": args.fit_seed, "output": str(output.relative_to(ROOT)),
             "command": command, "input_seals": input_seals, "no_retry": True}
    try:
        append(guard, claim)  # durable BEFORE mkdir/Popen/import/model initialization
    except BaseException:
        os.close(read_fd); os.close(release_fd)
        raise
    assignment_dir = ROOT / LEDGER / "assignments" / identity
    process, code, error = None, 127, None
    started = time.monotonic()
    try:
        assignment_dir.mkdir(parents=True, exist_ok=False)
        with (assignment_dir / "stdout.log").open("xb") as stdout, (assignment_dir / "stderr.log").open("xb") as stderr:
            process = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                env={**os.environ, "PYTHONHASHSEED": "0", "MUJOCO_GL": "osmesa"}, start_new_session=True,
                pass_fds=(read_fd,))
            append(guard, {"kind": "START", "operation": args.operation, "assignment_id": identity, "pid": process.pid})
            os.write(release_fd, b"1")
            # Frozen collection parent enforces its registered deadline. Fits
            # retain their frozen 12-epoch contract; no invented adaptive budget.
            code = process.wait()
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        if process is not None:
            import signal
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            code = process.returncode
    finally:
        os.close(read_fd)
        os.close(release_fd)
    parent = {"schema": TERMINAL_SCHEMA, "operation": args.operation, "assignment_id": identity,
              "seed": args.seed, "cell": args.cell, "fit_seed": args.fit_seed,
              "authority_sha256": guard["authority_sha256"], "protocol_sha256": guard["protocol_sha256"],
              "review_protocol_sha256": guard["review_protocol_sha256"], "output": str(output.relative_to(ROOT)),
              "command": command, "input_seals": input_seals, "child_pid": None if process is None else process.pid,
              "exit_code": None if process is None else code, "worker_reaped": process is not None and process.poll() is not None,
              "process_not_started": process is None, "wall_seconds": time.monotonic() - started,
              "no_retry": True, "error": error, "evidence": {}}
    if code == 0 and error is None:
        try:
            parent["status"] = "GENERATED" if args.operation in COLLECTION else "COMPLETE"
            parent["evidence"] = collect_evidence(args.operation, output, assignment_dir)
            # Verify before publication; failed validation cannot produce a
            # successful durable terminal or unlock a subsequent assignment.
            candidate = write_new(assignment_dir / "candidate_terminal.json", parent)
            verify_terminal(state_now(guard)["active"], candidate)
        except BaseException as exc:
            parent.update(status="INTEGRITY_FAILURE", coordinator_exit_code=125,
                          error=f"{type(exc).__name__}: {exc}", evidence=failure_evidence(args.operation, output, assignment_dir))
    else:
        parent["status"] = "INTEGRITY_FAILURE" if code == 0 else "FAILED"
        parent["evidence"] = failure_evidence(args.operation, output, assignment_dir)
        if args.operation in COLLECTION and (output / "parent_exit.json").is_file():
            inner = json.loads((output / "parent_exit.json").read_text())
            if inner.get("status") in ("TECHNICAL_MISSING", "INTEGRITY_FAILURE"):
                parent["status"] = inner["status"]
    terminal = write_new(assignment_dir / "parent_exit.json", parent)
    append(guard, {"kind": "TERMINAL", "operation": args.operation, "assignment_id": identity, "parent_exit": terminal})
    require(parent["status"] in ("COMPLETE", "GENERATED"), "Assignment failed; evidence preserved, STOP with no retry")
    return terminal


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--operation", choices=DISPATCH_OPERATIONS, required=True)
    result.add_argument("--authority", required=True)
    result.add_argument("--seed", type=int)
    result.add_argument("--cell", choices=("P0", "P1", "V0", "V1", "D2_augmented"))
    result.add_argument("--fit-seed", type=int, choices=(42, 123, 2026, 3407, 7777))
    result.add_argument("--pretrained-weights")
    result.add_argument("--device", default="cuda")
    result.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    result.add_argument("--release-fd", type=int, help=argparse.SUPPRESS)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    if args.child:
        require(args.release_fd is not None and args.release_fd >= 3, "Child requires a parent release channel")
        try:
            require(os.read(args.release_fd, 1) == b"1", "Parent did not publish durable process start")
        finally:
            os.close(args.release_fd)
    else:
        require(args.release_fd is None, "Only registered child uses a release channel")
    guard = gate(args)  # Before any stage files, imports, claims or processes.
    if args.child:
        require(args.operation != "PROVENANCE_VERIFY", "Remote verification has no child")
        invoke_child(args, guard)
        return None
    result = verify_remote_barrier(guard) if args.operation == "PROVENANCE_VERIFY" else supervise(args, guard)
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    main()
