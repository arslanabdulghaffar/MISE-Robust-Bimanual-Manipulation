"""D source parent/worker. Scientific queues remain author-disabled."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from mise.reviewer_round2_d_authority import (ROOT, authorize, repo_path, sha256, write_new,
    canonical_worker_output, verify_claim, verify_completion)


def run(args):
    directory = repo_path(args.output)
    guard = authorize("collection", mode=args.mode, protocol=args.protocol, output=directory,
                      seed=args.seed, population="d1")
    document = guard["document"]
    if directory != canonical_worker_output(args.mode, "collection", args.seed):
        raise PermissionError("Source requires its one canonical output/claim; alternate paths cannot replay it")
    identity = {"seed": args.seed, "mode": args.mode, "purpose": guard["purpose"],
                "protocol_sha256": guard["protocol_sha256"]}
    if args.mode == "scientific":
        splits = document["population"]["d1"]["splits"]
        split = next(name for name, seeds in splits.items() if args.seed in seeds)
        budget, compare = 7500, False
    else:
        case = document["collection_cases"][str(args.seed)]
        split, budget, compare = case["split"], case["control_budget"], case["compare_continuation"]
    if not args.worker:
        directory.mkdir(parents=True, exist_ok=False)
        write_new(directory / "claim.json", {**identity, "status": "ASSIGNED", "no_retry": True})
        command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--mode", args.mode,
                   "--protocol", args.protocol, "--output", str(directory), "--seed", str(args.seed)]
        started = time.monotonic()
        with (directory / "stdout.log").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
            worker = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                      env={**os.environ, "MUJOCO_GL": "osmesa", "PYTHONHASHSEED": "0"})
            try:
                code = worker.wait(timeout=document["worker_wall_deadline_seconds"])
            except subprocess.TimeoutExpired:
                worker.terminate()
                try:
                    worker.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    worker.kill(); worker.wait()
                code = worker.returncode
                write_new(directory / "technical_timeout.json", {"status": "TECHNICAL_MISSING", "cause": "registered_wall_deadline", "no_retry": True})
        success, failure, verified = False, None, None
        if code == 0:
            try:
                verified = verify_completion(directory, identity, "collection")
                success = True
            except Exception as exc:
                failure = {"status": "INTEGRITY_FAILURE", "error": str(exc)}
        elif (directory / "failure.json").is_file():
            failure = json.loads((directory / "failure.json").read_text())
        write_new(directory / "parent_exit.json", {"seed": args.seed, "exit_code": code,
            "status": "GENERATED" if success else (failure or {}).get("status", "TECHNICAL_MISSING"), "wall_seconds": time.monotonic()-started,
            "worker_reaped": True, "completion_verified": success, "verified": verified, "failure": failure, "no_retry": True})
        if not success:
            raise RuntimeError("D collection worker failed; preserve evidence and STOP, no replay")
        return
    if not directory.is_dir() or not (directory / "claim.json").is_file():
        raise PermissionError("Worker requires exclusive parent claim")
    verify_claim(directory, identity)
    write_new(directory / "started.json", {"seed": args.seed, "pid": os.getpid(), "purpose": guard["purpose"]})
    try:
        from reviewer_round2_d_collection import collect_source
        result = collect_source(guard, directory, split=split, budget=budget, compare_continuation=compare)
        result["protocol_sha256"] = guard["protocol_sha256"]
        manifest = write_new(directory / "records.json", result)
        write_new(directory / "completion.json", {**identity, "status": "COMPLETE", "records": manifest,
            "environment_closed": True, "scientific": args.mode == "scientific"})
    except BaseException as exc:
        write_new(directory / "failure.json", {"status": "INTEGRITY_FAILURE" if isinstance(exc, (RuntimeError, ValueError, AssertionError, PermissionError)) else "TECHNICAL_MISSING",
            "error": f"{type(exc).__name__}: {exc}", "no_retry": True})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("commissioning", "scientific"), required=True)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--worker", action="store_true")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
