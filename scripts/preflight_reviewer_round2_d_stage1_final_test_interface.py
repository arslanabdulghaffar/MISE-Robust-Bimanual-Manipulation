"""Read-only, checkpoint-free interface preflight; never collection authority.

The CLI exclusively publishes one small metadata report. Its audit performs no
model, simulator, corpus, annotation, ledger, or scientific-result write. A
development audit without the manifest is explicitly NOT a readiness report.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from mise import reviewer_round2_d_stage1_final_test_runtime as runtime
from mise import reviewer_round2_d_stage1_authority as authority
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from mise import reviewer_round2_d_stage1_final_test_replay as replay
from mise import reviewer_round2_d_stage1_ledger as ledger
from preflight_reviewer_round2_d_stage1_recovered import task_processes

OUTPUT = "artifacts/research/reviewer_round2_experiment_d_final_test_interface_preflight_v1.json"
MIN_FREE_BYTES = 245_000_000_000
DATA = "data/reviewer_round2_experiment_d_v1"
RESULTS = "artifacts/research/reviewer_round2_experiment_d_v1"
EXPECTED_SOURCES = {f"source_{seed}" for seed in range(14001, 14131)}
FORBIDDEN_NAMES = frozenset({"predictions", "inference", "contrast_inference", "effects",
    "analysis", "d1_effect_analysis", "d2_effect_analysis", "d3", "d3_projections", "d2", "d2_closed_loop"})
STAFFING = "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"
DEVELOPMENT_STATUS = "DEVELOPMENT_PREFLIGHT_MANIFEST_NOT_VERIFIED"
HISTORICAL_EXPORTER = "src/mise/reviewer_round2_d_stage1_annotations.py"
HISTORICAL_EXPORTER_SHA = "b7541faf5786fc2052b31b1c1e8b01328f7cc4059868ec39d6e3c902b60051ba"
ANNOTATION_V2 = "src/mise/reviewer_round2_d_stage1_annotations_v2.py"
ANNOTATION_TEST = "tests/test_reviewer_round2_d_stage1_annotations_v2.py"
require = runtime.require


def memory_accounting(meminfo, memory_max, memory_current, memory_events):
    """Pure host/cgroup-v2 accounting; no invented scientific memory threshold."""
    fields = {line.split(":", 1)[0]: line.split(":", 1)[1].strip()
              for line in meminfo.splitlines() if ":" in line}
    available = fields.get("MemAvailable", "").split()
    require(len(available) == 2 and available[1] == "kB", "Host memory availability unknown")
    host_available = int(available[0]) * 1024
    maximum = None if memory_max.strip() == "max" else int(memory_max.strip())
    current = int(memory_current.strip())
    events = dict((line.split()[0], int(line.split()[1])) for line in memory_events.splitlines() if line.strip())
    require(host_available > 0 and current >= 0 and (maximum is None or maximum > current),
            "No positive host/container memory headroom")
    require(all(value >= 0 for value in events.values()), "Invalid cgroup memory event counters")
    remaining = None if maximum is None else maximum - current
    return {"cgroup_version": 2, "host_available_bytes": host_available,
            "container_limit_bytes": maximum, "container_current_bytes": current,
            "container_headroom_bytes": remaining,
            "effective_available_bytes": host_available if remaining is None else min(host_available, remaining),
            "memory_events": events, "capacity_is_not_a_runtime_guarantee": True,
            "threshold_policy": "positive_host_and_container_headroom_only_no_new_scientific_cutoff"}


def inspect_memory():
    return memory_accounting(Path("/proc/meminfo").read_text(),
        Path("/sys/fs/cgroup/memory.max").read_text(),
        Path("/sys/fs/cgroup/memory.current").read_text(),
        Path("/sys/fs/cgroup/memory.events").read_text())


def namespace_snapshot(*, root=ROOT):
    """List names only; no image/state/model payloads are opened."""
    root = Path(root)
    source_names = {path.name for path in (root / DATA / "sources").iterdir()}
    forbidden = []
    for relative in (DATA + "/manifests/final_test", DATA + "/annotations",
                     RESULTS + "/stage1_ledger/assignments/data_seal",
                     RESULTS + "/stage1_ledger/assignments/blind_annotation_export"):
        if os.path.lexists(root / relative): forbidden.append(relative)
    for relative in (DATA, RESULTS):
        for directory, directories, files in os.walk(root / relative, followlinks=False):
            for name in directories + files:
                if name.lower() in FORBIDDEN_NAMES or any(token in name.lower()
                    for token in ("prediction", "contrast_inference", "d3_projection", "effect_analysis")):
                    forbidden.append(str((Path(directory) / name).relative_to(root)))
    return {"source_names": sorted(source_names), "forbidden_paths": sorted(set(forbidden))}


def validate_initial_state(state, *, source_names, forbidden_paths, free_bytes, processes, memory):
    """Pure exact pre-source-14131 state check, not a runtime permission grant."""
    require(state.get("events") == 472 and state.get("last_sha256") == replay.PREFIX_SHA,
            "Expected exact accepted 472-event prefix")
    require(state.get("active") is None and state.get("stopped") is False,
            "Active or stopped scientific assignment")
    require(set(state.get("train", {})) == set(range(14001, 14101))
            and all(row.get("status") == "GENERATED" for row in state["train"].values()),
            "Exactly 100 ordinary TRAIN terminals required")
    require(set(state.get("validation", {})) == set(range(14101, 14131))
            and all(state["validation"][seed].get("status") == "GENERATED"
                    for seed in range(14101, 14131) if seed != 14128),
            "Exactly 29 ordinary and one recovered VALIDATION terminals required")
    recovered = state["validation"][14128]
    require(recovered.get("status") == recovery.RECOVERED
            and recovered.get("terminal_accounting") == recovery.SATISFIED
            and recovered.get("original_outer_exit_code") is None
            and recovered.get("original_outer_exit_status") == recovery.UNKNOWN
            and recovered.get("original_outer_reap_status") == recovery.UNKNOWN,
            "Source 14128 UNKNOWN outer lifecycle must remain explicit")
    require([(row.get("cell"), row.get("fit_seed")) for row in state.get("fits", [])] == list(ledger.FIT_ORDER),
            "All 25 fits must remain complete in frozen order")
    expected_claims = EXPECTED_SOURCES | {f"fit_{cell}_{seed}" for cell, seed in ledger.FIT_ORDER}
    expected_claims |= {"train_validation_seal", "model_selection_registry"}
    require(set(state.get("claims", {})) == expected_claims, "Unexpected or missing durable assignment")
    require(all(not state.get(key) for key in ("final_test", "final_seal", "export")),
            "Final-test work has already begun")
    registry = state.get("registry") or {}
    require(registry.get("model_count") == 25 and registry.get("original_reference_count") == 5
            and registry.get("registry", {}).get("sha256") == runtime.REGISTRY_SHA,
            "Frozen complete registry descriptor changed")
    remote = state.get("registry_remote") or {}
    require(remote.get("sequence") == 472 and remote.get("remote_verification_commit") == runtime.FREEZE_COMMIT,
            "Accepted registry remote barrier changed")
    report = state.get("final_test_replay") or {}
    require(report.get("status") == "PASS" and report.get("historical_prefix_events") == 472
            and report.get("checkpoint_payload_opens") == 0
            and report.get("registry_current_head_exact_bytes_verified") is True
            and report.get("repository_head") == report.get("remote_head")
            and isinstance(report.get("repository_head"), str) and len(report["repository_head"]) == 40,
            "Checkpoint-free live-remote historical replay was not verified")
    require(set(source_names) == EXPECTED_SOURCES and forbidden_paths == [],
            "Final-test/capacity/annotation/prediction namespace exists")
    require(type(free_bytes) is int and free_bytes >= MIN_FREE_BYTES, "Frozen 245 GB retention threshold not met")
    require(processes == [], "Stale task-owned worker remains")
    require(memory.get("effective_available_bytes", 0) > 0, "Effective memory headroom unavailable")
    return {"train_ordinary_terminal_count": 100, "validation_ordinary_terminal_count": 29,
            "validation_recovered_accounting_count": 1, "validation_unknown_outer_lifecycle_count": 1,
            "ordinary_completed_fit_count": 25, "original_reference_count": 5,
            "final_test_sources_attempted": 0, "final_test_seeds_unattempted": list(runtime.SEEDS),
            "capacity_seeds_used": [], "active_assignment": None, "source_directory_count": 130,
            "final_test_namespaces_absent": True, "execution_permit": False}


def runtime_denial_check():
    checked = []
    for operation in runtime.ALLOWED:
        keywords = {"seed": 14131} if operation in runtime.ALLOWED[:2] else {}
        if operation == "D1_FINAL_TEST_SCHEDULE_CONTINUATION": keywords["embedded_continuation"] = True
        try:
            runtime.authorize_operation(operation, runtime.AUTHORITY, output="NO_EXECUTION_PREFLIGHT", **keywords)
        except PermissionError as error:
            require("IMPLEMENTATION_ONLY_PENDING_AUTHOR_EXECUTION_APPROVAL" in str(error),
                    "Runtime denial was not the implementation-only execution gate")
            checked.append(operation)
        else:
            require(False, "A live runtime operation incorrectly granted authority")
    return {"all_runtime_entries_denied": True, "operations": checked, "execution_permit": False}


def final_verifier_incomplete_check():
    from mise.reviewer_round2_d_stage1_final_provenance import verify_final_state
    try:
        verify_final_state(publish=False)
    except (PermissionError, ValueError) as error:
        require("Final sidecar requires completed seal/export" in str(error)
                or "Final stage is incomplete" in str(error),
                "Final verifier failed for an unexpected reason")
        return {"current_incomplete_state_rejected": True, "reason": str(error), "publish": False}
    require(False, "Final verifier accepted the uncollected state")


def annotation_interface_check(manifest):
    """Source/rubric/test evidence only; never build or export a live package."""
    from mise import reviewer_round2_d_stage1_annotations as original
    from mise import reviewer_round2_d_stage1_annotations_v2 as versioned
    historical = authority.descriptor(ROOT / HISTORICAL_EXPORTER)
    require(historical["sha256"] == HISTORICAL_EXPORTER_SHA, "Historical exporter changed")
    require(versioned.rubric_document is original.rubric_document
            and versioned.json_bytes(versioned.rubric_document()) == original.json_bytes(original.rubric_document()),
            "Frozen scientific annotation rubric changed")
    test_evidence = None
    if manifest is not None:
        report = json.loads((ROOT / manifest["pure_tests"]["path"]).read_text())
        matches = [row for row in report["results"] if row["test"] == ANNOTATION_TEST]
        require(len(matches) == 1 and matches[0]["passed"] is True and matches[0]["return_code"] == 0
                and matches[0]["count"] >= 37, "Null-template pure-test evidence missing or incomplete")
        test_evidence = {key: matches[0][key] for key in ("test", "source_sha256", "count", "passed", "return_code")}
    return {"historical_exporter": historical, "historical_exporter_unchanged": True,
            "versioned_exporter": authority.descriptor(ROOT / ANNOTATION_V2),
            "template_schema": versioned.TEMPLATE_SCHEMA,
            "annotation_status": versioned.UNANSWERED,
            "null_response_fields": list(versioned.RESPONSE_FIELDS), "rater_id": None,
            "independent_blinded": False,
            "semantics": "NULL means no human response; undetermined/uncertain are completed human choices",
            "rubric_unchanged": True, "pure_test_evidence": test_evidence,
            "no_actual_template_or_package_exported": True, "staffing_status": STAFFING}


def _git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=ROOT, text=True).strip()


def audit(*, require_committed=False, require_manifest=True):
    """Read-only audit; install negative capabilities before substantive checks."""
    runtime.install_review_isolation()
    manifest = runtime.read_manifest(require_committed=require_committed) if require_manifest else None
    require(not require_committed or require_manifest, "Committed readiness requires the manifest")
    document, review, authority_path = authority.read_authority(runtime.AUTHORITY, require_remote=True)
    require(authority.sha256(authority_path) == runtime.AUTHORITY_SHA, "Frozen authority hash changed")
    head = _git("rev-parse", "HEAD")
    require(_git("ls-remote", "--exit-code", "research", "refs/heads/main").split()
            == [head, "refs/heads/main"], "Local and live remote HEAD differ")
    require(not _git("diff", "--name-only") and not _git("diff", "--cached", "--name-only"),
            "Tracked historical/index changes require review")
    state = replay.load_state(ROOT / recovery.LEDGER, runtime.AUTHORITY_SHA, runtime.AUTHORITY_SHA,
        review_protocol_sha256=runtime.REVIEW_SHA, verify_remote=True)
    namespaces = namespace_snapshot()
    disk = os.statvfs(ROOT)
    free_bytes = disk.f_bavail * disk.f_frsize
    memory = inspect_memory()
    accounting = validate_initial_state(state, **namespaces, free_bytes=free_bytes,
                                       processes=task_processes(), memory=memory)
    denials = runtime_denial_check()
    final_negative = final_verifier_incomplete_check()
    annotation_interface = annotation_interface_check(manifest)
    remote_report = json.loads((ROOT / replay.REMOTE_REPORT).read_text())
    selected = remote_report["all_25_selected_checkpoint_descriptors"]
    references = remote_report["five_frozen_original_reference_descriptors"]
    require(len(selected) == 25 and len(references) == 5, "Authenticated descriptor count changed")
    after = replay.load_state(ROOT / recovery.LEDGER, runtime.AUTHORITY_SHA, runtime.AUTHORITY_SHA,
        review_protocol_sha256=runtime.REVIEW_SHA, verify_remote=True)
    require(after == state and namespace_snapshot() == namespaces, "State or namespace changed during preflight")
    end_disk = os.statvfs(ROOT)
    end_free = end_disk.f_bavail * end_disk.f_frsize
    end_memory = inspect_memory()
    validate_initial_state(after, **namespaces, free_bytes=end_free, processes=task_processes(), memory=end_memory)
    require(_git("rev-parse", "HEAD") == head and _git("ls-remote", "--exit-code", "research", "refs/heads/main").split()
            == [head, "refs/heads/main"], "Local/live remote HEAD changed during preflight")
    if manifest is not None:
        require(runtime.read_manifest(require_committed=require_committed) == manifest,
                "Bound implementation or pure test report changed during preflight")
    return {"schema": "mise.D.stage1.final-test-interface-preflight.v1",
        "status": runtime.STATUS if manifest is not None else DEVELOPMENT_STATUS,
        "observed_utc": datetime.now(timezone.utc).isoformat(), "baseline_repository_head": runtime.BASE,
        "repository_head": head, "remote_head": head,
        "interface_manifest": authority.descriptor(ROOT / runtime.MANIFEST) if manifest is not None else None,
        "interface_manifest_verified": manifest is not None, "interface_files_committed": require_committed,
        "authority_sha256": runtime.AUTHORITY_SHA, "review_protocol_sha256": runtime.REVIEW_SHA,
        "registry": {"path": replay.REGISTRY, "sha256": replay.REGISTRY_SHA, "bytes": replay.REGISTRY_BYTES},
        "registry_freeze_commit": runtime.FREEZE_COMMIT,
        "registry_remote_event": authority.descriptor(ROOT / recovery.LEDGER / "000472.json"),
        "registry_remote_event_sequence": 472, "all_25_selected_checkpoint_descriptors": selected,
        "five_frozen_original_reference_descriptors": references,
        "checkpoint_integrity_scope": "Previously remotely frozen descriptors verified; scientific payloads NOT opened or rehashed",
        "recovery_amendment_sha256": replay.AMENDMENT_SHA, "recovery_adoption_sha256": replay.ADOPTION_SHA,
        "source14128_outer_exit_status": recovery.UNKNOWN, "source14128_outer_reap_status": recovery.UNKNOWN,
        "source14128_preservation_scope": "Committed recovery metadata and descriptors preserved; scientific state payloads not rehashed",
        "source_freeze": document["source_freeze"], "source_bindings_verified": 217, "asset_bindings_verified": 13,
        "stage1_adapter_bindings_verified": len(document["adapter_source_sha256"]),
        "package_versions_verified": review["versions"], "accounting": accounting,
        "checkpoint_free_replay": state["final_test_replay"], "runtime_denial_check": denials,
        "annotation_interface": annotation_interface,
        "final_verifier_negative_check": final_negative, "free_disk_bytes": free_bytes,
        "ending_free_disk_bytes": end_free, "minimum_free_disk_bytes": MIN_FREE_BYTES,
        "memory": memory, "ending_memory": end_memory, "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED",
        "disk_capacity_is_shared_filesystem_not_quota_or_backup": True, "staffing_status": STAFFING,
        "before_after_state_and_namespace_unchanged": True,
        **{flag: False for flag in runtime.FLAGS},
        "scientific_checkpoint_payloads_opened": 0, "checkpoint_deserializations": 0,
        "model_initializations": 0, "scientific_training_runs_in_this_preflight": 0,
        "scientific_inference_calls": 0, "mujoco_scientific_executions": 0,
        "scientific_effect_analyses": 0, "final_test_states_created": 0,
        "human_or_ai_annotations_performed": False, "execution_permit": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdout-only", action="store_true", help="Read-only audit, no report publication")
    parser.add_argument("--require-committed", action="store_true", help="Require exact committed interface bytes")
    args = parser.parse_args(argv)
    if not args.stdout_only:
        require(not os.path.lexists(ROOT / OUTPUT), "Immutable preflight report already exists")
    result = audit(require_committed=args.require_committed)
    require(result["status"] == runtime.STATUS and result["interface_manifest_verified"],
            "Development audits cannot be published as readiness evidence")
    if args.stdout_only:
        print(json.dumps(result, indent=2, sort_keys=True))
        return result
    binding = ledger.write_new(ROOT / OUTPUT, result)
    print(json.dumps(binding, indent=2, sort_keys=True))
    return binding


if __name__ == "__main__":
    main()
