"""Read-only live preflight followed by exclusive metadata publication; no science."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

from mise.reviewer_round2_d_stage1_authority import ROOT, AUTHORITY, read_authority, descriptor
from mise.reviewer_round2_d_stage1_ledger import require, write_new
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from recover_reviewer_round2_d_stage1_accounting_v1 import BEFORE, preservation_check

BASE = "ec9478ada15f004e5e317e49a37ccd59b3b60c02"
CONTINUATION = "eval/research/reviewer_round2_experiment_d_stage1_recovered_continuation_v1.yaml"
OUTPUT = "artifacts/research/reviewer_round2_experiment_d_stage1_recovered_live_preflight_v1.json"
MIN_FREE_BYTES = 245_000_000_000
EXPECTED_SOURCES = {f"source_{seed}" for seed in range(14001, 14129)}


def validate_initial_state(state, *, source_names, models_absent, seals_absent,
                           annotations_absent, free_bytes, task_processes):
    """Pure initial-condition gate; never a scientific runtime permit."""
    require(state.get("events") == 383 and state.get("last_sha256") == recovery.PREFIX_HEAD,
            "Continuation requires the exact adopted initial ledger prefix")
    require(state.get("active") is None and not state.get("stopped"), "An active/failed assignment blocks resumption")
    require(set(state["train"]) == set(range(14001, 14101)) and
            all(row.get("status") == "GENERATED" for row in state["train"].values()), "All 100 ordinary train terminals required")
    require(set(state["validation"]) == set(range(14101, 14129)), "Exactly 28 validation assignments must be accounted")
    require(all(state["validation"][seed].get("status") == "GENERATED" for seed in range(14101, 14128)),
            "Exactly 27 ordinary validation terminals required")
    row = state["validation"][14128]
    require(row.get("status") == recovery.RECOVERED and row.get("terminal_accounting") == recovery.SATISFIED
            and row.get("original_outer_exit_code") is None
            and row.get("original_outer_exit_status") == row.get("original_outer_reap_status") == recovery.UNKNOWN,
            "Source14128 recovery/UNKNOWN lifecycle changed")
    require(set(state["claims"]) == EXPECTED_SOURCES, "Extra/missing attempted assignments")
    require(not state.get("fits") and not state.get("final_test") and
            all(not state.get(key) for key in ("tv_seal", "tv_remote", "registry", "registry_remote", "final_seal", "export")),
            "An unauthorized later stage already exists")
    require(set(source_names) == EXPECTED_SOURCES, "Unexpected scientific source output; 14129/14130 must be absent")
    require(models_absent is True and seals_absent is True and annotations_absent is True,
            "Models/seals/annotations must remain absent before resumption")
    require(type(free_bytes) is int and free_bytes >= MIN_FREE_BYTES, "Frozen 245GB retention threshold not met")
    require(task_processes == [], "A stale task-owned process remains running")
    return {"train_ordinary_terminal_count": 100, "validation_ordinary_terminal_count": 27,
            "validation_recovered_accounting_count": 1, "validation_unknown_outer_lifecycle_count": 1,
            "validation_unattempted": [14129, 14130], "active_assignment": None,
            "fits_started": 0, "final_test_sources_attempted": 0, "execution_permit": False}


def task_processes():
    """Current process presence only; no historical exit inference."""
    markers = ("run_reviewer_round2_d_stage1", "collect_reviewer_round2_d1.py",
               "collect_reviewer_round2_d_stage1_source.py", "reviewer_round2_d_collection",
               "train_reviewer_round2_d1.py", "train_reviewer_round2_d2_augmented.py",
               "run_reviewer_round2_d2_closed_loop.py")
    found = []
    for directory in Path("/proc").iterdir():
        if not directory.name.isdigit():
            continue
        try:
            argv = (directory / "cmdline").read_bytes().split(b"\0")
        except FileNotFoundError:
            continue
        command = [x.decode(errors="replace") for x in argv if x]
        # Match argv tokens, not parent shell text which might quote a script.
        matches = [Path(token).name for token in command if "\n" not in token and " " not in token
                   and any(Path(token).name.startswith(marker) for marker in markers)]
        if matches:
            found.append({"pid": int(directory.name), "entrypoint": matches[0]})
    return sorted(found, key=lambda row: row["pid"])


def audit():
    from mise.reviewer_round2_d_stage1_recovered_runtime import read_continuation
    continuation = read_continuation()
    authority, _, _ = read_authority(AUTHORITY)
    recovery.read_amendment(require_committed=True)
    before = json.loads((ROOT / BEFORE).read_text())
    require(preservation_check(before), "14128 and original ledger preservation failed")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()
    require(remote == [head, "refs/heads/main"], "Local HEAD differs from live research/main")
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT).returncode == 0,
            "HEAD does not descend from accepted recovery")
    require(not subprocess.check_output(["git", "diff", "--name-only"], cwd=ROOT, text=True) and
            not subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=ROOT, text=True),
            "Tracked/index changes must be committed before collection")
    state = recovery.load_state(ROOT / recovery.LEDGER, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA,
                                review_protocol_sha256=recovery.REVIEW_SHA)
    source_root = ROOT / "data/reviewer_round2_experiment_d_v1/sources"
    capacity = os.statvfs(ROOT)
    free_bytes = capacity.f_bavail * capacity.f_frsize
    processes = task_processes()
    accounting = validate_initial_state(state, source_names={p.name for p in source_root.iterdir()},
        models_absent=not (ROOT / "artifacts/models/reviewer_round2_experiment_d_v1").exists(),
        seals_absent=not (ROOT / "data/reviewer_round2_experiment_d_v1/manifests").exists(),
        annotations_absent=not (ROOT / "data/reviewer_round2_experiment_d_v1/annotations").exists(),
        free_bytes=free_bytes, task_processes=processes)
    require(not any(n == "torch" or n.startswith("torch.") or n == "mujoco" or n.startswith("mujoco.")
                    for n in sys.modules), "Preflight imported a scientific model/simulator")
    return {"schema": "mise.D.stage1.recovered-live-preflight.v1", "status": "PASS_BEFORE_SOURCE_14129",
            "observed_utc": datetime.now(timezone.utc).isoformat(), "baseline_repository_head": BASE,
            "repository_head": head, "remote_head": remote[0],
            "authority_sha256": recovery.AUTHORITY_SHA, "review_protocol_sha256": recovery.REVIEW_SHA,
            "recovery_amendment_sha256": descriptor(ROOT / recovery.AMENDMENT)["sha256"],
            "recovery_adoption_sha256": descriptor(ROOT / recovery.ADOPTION)["sha256"],
            "continuation": descriptor(ROOT / CONTINUATION), "pure_tests": continuation["pure_tests"],
            "authority": descriptor(ROOT / AUTHORITY), "source_freeze": authority["source_freeze"],
            "preservation_inventory": descriptor(ROOT / BEFORE), "preservation_verified": True,
            "original_source14128_files_preserved": 20, "original_ledger_files_preserved": 894,
            "accounting": accounting, "task_processes": processes,
            "free_disk_bytes": free_bytes, "minimum_free_disk_bytes": MIN_FREE_BYTES,
            "retention_threshold_source": "scripts/prepare_reviewer_round2_d_stage1_interface_v2.py",
            "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED", "no_cleanup_authorized": True,
            "no_new_science": True, "model_or_simulator_loaded": False,
            "training_authorized_in_this_resumption": False}


def main():
    require(len(sys.argv) == 1, "Fixed live preflight accepts no overrides")
    require(not (ROOT / OUTPUT).exists(), "Live preflight report is immutable; never overwrite")
    result = audit()
    binding = write_new(ROOT / OUTPUT, result)
    print(json.dumps(binding, indent=2, sort_keys=True))
    return binding


if __name__ == "__main__":
    main()
