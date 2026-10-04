"""One fresh, bounded V2 synthetic commissioning process; no retry or science."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from mise.reviewer_round2_d_authority import ROOT, COMMISSION_ROOT, authorize, repo_path, sha256, write_new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    args = parser.parse_args()
    protocol = repo_path(args.protocol)
    document = json.loads(protocol.read_text())
    output = repo_path(document["authorized_output_root"])
    guard = authorize("training", mode="commissioning", protocol=protocol,
                      output=output, population="d1")
    parent = repo_path(document["parent_output_root"])
    if not parent.is_relative_to(COMMISSION_ROOT) or parent == COMMISSION_ROOT or parent.is_relative_to(output):
        raise PermissionError("Parent records require a separate contained non-study directory")
    if output.exists() or parent.exists():
        raise FileExistsError("Preserve prior attempt; no automatic retry or overwrite")
    weights = Path(document["pretrained_weights"]["path"])
    if sha256(weights) != document["pretrained_weights"]["sha256"]:
        raise PermissionError("Local pretrained initialization bytes changed")
    parent.mkdir(parents=True, exist_ok=False)
    command = [sys.executable, "-B", "scripts/commission_reviewer_round2_d_models_v2.py",
        "--protocol", str(protocol.relative_to(ROOT)), "--output", str(output.relative_to(ROOT)),
        "--pretrained-weights", str(weights), "--device", "cuda"]
    write_new(parent / "launch.json", {"purpose": "NON_STUDY_COMMISSIONING", "command": command,
        "protocol": str(protocol.relative_to(ROOT)), "protocol_sha256": guard["protocol_sha256"],
        "output": str(output.relative_to(ROOT)), "no_retry": True})
    started = time.monotonic()
    timed_out = False
    with (parent / "stdout.log").open("xb") as stdout, (parent / "stderr.log").open("xb") as stderr:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src") + ":" + str(ROOT / "scripts"), "PYTHONHASHSEED": "0"})
        try:
            code = process.wait(timeout=document["worker_wall_deadline_seconds"])
        except subprocess.TimeoutExpired:
            timed_out = True
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
            code = process.returncode
    result_path = output / "commissioning_v2.json"
    result, validation_error = None, None
    try:
        result = json.loads(result_path.read_text()) if result_path.is_file() else None
        if result is not None and (not isinstance(result, dict)
                or result.get("purpose") != "NON_STUDY_COMMISSIONING"
                or result.get("protocol_sha256") != guard["protocol_sha256"]):
            raise ValueError("Child report identity or protocol binding is invalid")
    except Exception as exc:
        validation_error = f"{type(exc).__name__}: {exc}"
    passed = (code == 0 and not timed_out and validation_error is None and isinstance(result, dict)
              and result.get("status") == "PASS_NON_STUDY_ONLY")
    report = {"purpose": "NON_STUDY_COMMISSIONING", "status": "PASS" if passed else "FAIL_STOP",
        "worker_pid": process.pid, "exit_code": code, "worker_reaped": True, "timed_out": timed_out,
        "wall_seconds": time.monotonic() - started, "protocol_sha256": guard["protocol_sha256"],
        "validation_error": validation_error,
        "result": {"path": str(result_path.relative_to(ROOT)), "sha256": sha256(result_path)} if result else None,
        "stdout": {"path": str((parent / "stdout.log").relative_to(ROOT)), "sha256": sha256(parent / "stdout.log")},
        "stderr": {"path": str((parent / "stderr.log").relative_to(ROOT)), "sha256": sha256(parent / "stderr.log")},
        "no_retry": True, "scientific_execution": False}
    write_new(parent / "exit.json", report)
    print(json.dumps({key: report[key] for key in ("status", "exit_code", "worker_reaped", "wall_seconds")}), flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
