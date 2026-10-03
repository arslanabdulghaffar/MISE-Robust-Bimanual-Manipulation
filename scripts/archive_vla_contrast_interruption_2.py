"""Archive interruption 2 without importing or executing scientific code.

Default: read-only provenance/count validation. --archive exclusively creates four
new JSON records after all validation succeeds. No execution, result repair,
classification of the orphan's cause, or scientific estimator is implemented.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import yaml


ROOT = Path(__file__).resolve().parents[1]
HEAD = "b3c070a8c31e52455bab77a18ca3ad83473af8cb"
PREFIX = "artifacts/research/vla_five_checkpoint_contrast_interruption_2"
NAMESPACE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v2"
V1 = "artifacts/research/vla_five_checkpoint_contrast_recovery_v1"
ORIGINAL = "artifacts/research/vla_five_checkpoint_contrast_v1"
ORIGINAL_EPISODES = ORIGINAL + "_episodes"
QUEUE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v2_queue.json"
QUEUE_SHA = "effc64cfe6fbeadb41561bd8022a9e87cfd2be77e825e4fb596b3d587be8af83"
PROTOCOL = "eval/research/vla_five_checkpoint_contrast_protocol_final.yaml"
PROTOCOL_SHA = "f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2"
AMENDMENT = "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v2.yaml"
AMENDMENT_SHA = "352d216effc42cc33ddeecd5a6e7065a382dc5c0f90906d7d4fcba0515bca121"
LEGACY_EXIT = ORIGINAL + "/operations/worker_exit_12001_1790816702408455219.json"
ORPHAN = "seed_12014_ungated"
MODELS = (42, 123, 2026, 3407, 7777)
CONDITIONS = ("clean", "moderate", "strong")
PROTECTED = (
    "p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui",
)
KINDS = {
    "result": ("episodes", ".json"), "claim": ("claims", ".json"),
    "completion": ("completed", ".json"), "predictions": ("predictions", ".jsonl"),
    "worker_exit": ("worker_exits", ".json"), "launch": ("launches", ".json"),
    "ready": ("ready", ".json"), "child_telemetry": ("child_telemetry", ".json"),
    "log": ("logs", ".log"), "parent_validation": ("parent_validation", ".json"),
    "missing": ("missing", ".json"), "error": ("errors", ".json"),
    "comparison_failure": ("comparison_failures", ".json"),
}
COMPLETE_KINDS = set(KINDS) - {"missing", "error", "comparison_failure"}
ORPHAN_KINDS = {"claim", "launch", "ready", "log"}
OLD_OUTPUTS = {
    "artifacts/research/vla_five_checkpoint_contrast_study.json": "ca5e52b094e1bf4046a1ff4002ec01bfc3ee8d1d73b3d7a05dfaf12a6125a7be",
    "artifacts/research/vla_five_checkpoint_contrast_analysis.json": "7aeec607ff71977ff77320107f14819c691fd2dfd2c883599e19af39f40fd82f",
    "artifacts/research/vla_five_checkpoint_contrast_publication_data.json": "e4ea78854a8c58e2f23bbf6659c452b42dc0c652687448f5806d876ab314a9c8",
    V1 + "/reconciliation_audit.json": "cb99265630d0008e43dc2a7fc188cb4cfa108fdbfa5e292297a08948b6a3bfd5",
    V1 + "/final_independent_audit.json": "c7da36346b647422bd5480ae56ca0f656b94dec6f623a3233e69f97e2564b319",
}


def require(value, message):
    if not value:
        raise ValueError(message)


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def byte_ref(path, data):
    return {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


class Evidence:
    """Immutable input inventory; protected unrelated paths are never opened."""

    def __init__(self, root):
        self.root = root
        self.inventory = {}

    def path(self, relative):
        path = Path(relative)
        require(not path.is_absolute() and ".." not in path.parts and relative not in PROTECTED,
                "Unsafe or protected evidence path")
        target = self.root / path
        require(not any(part.is_symlink() for part in [target, *target.parents] if part != self.root.parent),
                "Symlink in evidence path")
        return target

    def ref(self, relative, expected=None):
        target = self.path(relative)
        require(target.is_file(), f"Missing evidence: {relative}")
        if relative not in self.inventory:
            digest = hashlib.sha256()
            size = 0
            with target.open("rb") as source:
                while block := source.read(1024 * 1024):
                    digest.update(block)
                    size += len(block)
            self.inventory[relative] = {"path": relative, "sha256": digest.hexdigest(), "bytes": size}
        ref = self.inventory[relative]
        if expected is not None:
            require(expected.get("path") == relative and expected.get("sha256") == ref["sha256"],
                    f"SHA256/path mismatch: {relative}")
            require("bytes" not in expected or expected["bytes"] == ref["bytes"], f"Byte length mismatch: {relative}")
        return copy.deepcopy(ref)

    def json(self, relative, expected=None):
        self.ref(relative, expected)
        return json.loads(self.path(relative).read_text())

    def bound(self, reference):
        return self.ref(reference["path"], reference)

    def nested_refs(self, value):
        if isinstance(value, dict):
            if isinstance(value.get("path"), str) and isinstance(value.get("sha256"), str):
                self.bound(value)
            for item in value.values():
                self.nested_refs(item)
        elif isinstance(value, list):
            for item in value:
                self.nested_refs(item)

    def recheck(self):
        fresh = Evidence(self.root)
        for ref in self.inventory.values():
            fresh.bound(ref)


def registry(protocol):
    variants = [("ungated", None, "clean")] + [
        (f"model_{model}_{condition}", model, condition) for model in MODELS for condition in CONDITIONS]
    return [{"assignment_index": index, "cell_id": f"seed_{seed}_{variant}", "seed": seed,
             "variant": variant, "model_seed": model, "severity": condition, "condition": condition,
             "checkpoint": copy.deepcopy(protocol["models"]["checkpoints"][model]) if model is not None else None,
             "checkpoint_sha256": protocol["models"]["checkpoints"][model]["sha256"] if model is not None else None}
            for index, (seed, (variant, model, condition)) in enumerate(
                (seed, variant) for seed in range(12001, 12031) for variant in variants)]


def validate_registry(protocol, queue):
    expected = registry(protocol)
    require(queue["assigned_total"] == 480 and queue["completed_count"] == 2 and queue["remaining_count"] == 478,
            "Original queue counts changed")
    require(queue["assigned_cells"] == expected and queue["remaining_cells"] == queue["cells"] == expected[2:],
            "Original assignment registry duplicated, reordered, omitted, or altered")
    require(expected[208]["cell_id"] == ORPHAN, "Orphan index changed")
    return expected


def validate_partition(assigned, completed, orphan, unstarted):
    require(len(assigned) == 480 and len(completed) == 208 and len(orphan) == 1 and len(unstarted) == 271,
            "Interruption accounting differs from author-approved 208/1/271")
    identifiers = [row["cell_id"] for row in assigned]
    require(len(set(identifiers)) == 480, "Duplicate assignment")
    require(completed == identifiers[:208] and orphan == identifiers[208:209] == [ORPHAN]
            and unstarted == identifiers[209:], "Interruption partition reordered, omitted, replaced, or reclassified")


def cell_paths(cell_id, namespace=NAMESPACE):
    return {kind: f"{namespace}/{folder}/{cell_id}{suffix}" for kind, (folder, suffix) in KINDS.items()}


def identity(document, assignment, keys):
    require(all(document.get(key) == assignment[key] for key in keys), f"Cell identity mismatch: {assignment['cell_id']}")


def validate_journal(evidence, reference, assignment, row):
    data = evidence.path(reference["path"]).read_bytes()
    records = [json.loads(line) for line in data.splitlines()]
    require(not data or data.endswith(b"\n"), "Truncated completed journal")
    require(all(record["cell_id"] == assignment["cell_id"] and record.get("recorded_at") for record in records),
            "Prediction journal identity/timestamp mismatch")
    require([record["decision"] for record in records] == row["decisions"], "Journal/result content differs")
    require(assignment["model_seed"] is not None or not records, "Ungated cell acquired predictions")


def validate_completed(evidence, assignment, refs, protocol, *, new):
    docs = {kind: evidence.json(ref["path"], ref) for kind, ref in refs.items()
            if kind in {"result", "claim", "completion", "worker_exit", "launch", "ready", "child_telemetry", "parent_validation"}}
    payload, claim, marker = (docs[key] for key in ("result", "claim", "completion"))
    row = payload["result"]
    identity(row, assignment, ("seed", "variant", "model_seed", "severity", "checkpoint_sha256"))
    identity(claim, assignment, ("seed", "variant"))
    identity(marker, assignment, ("seed", "variant"))
    require(type(row["seed"]) is int and row["study_id"] == protocol["study_id"], "Scientific assignment changed")
    require(payload["fingerprint"] == {"protocol_sha256": PROTOCOL_SHA, "source_sha256": protocol["source_sha256"],
                                         "scene_sha256": protocol["scene"]["sha256"]}, "Frozen fingerprint changed")
    require(marker["claim_sha256"] == refs["claim"]["sha256"] and marker["result_sha256"] == refs["result"]["sha256"]
            and marker["environment_closed_before_result_publication"] is True, "Completion hash/lifecycle mismatch")
    claim_protocol = claim.get("protocol_sha256", claim.get("fingerprint", {}).get("protocol_sha256"))
    require(claim_protocol == PROTOCOL_SHA, "Claim protocol changed")
    if "predictions" in refs:
        require(marker["prediction_journal_sha256"] == refs["predictions"]["sha256"], "Completed journal hash changed")
        validate_journal(evidence, refs["predictions"], assignment, row)
    else:
        require(assignment["model_seed"] is None and row["decisions"] == [], "Learned cell lacks journal")
    if new:
        event, parent, ready, child, launch = (docs[key] for key in ("worker_exit", "parent_validation", "ready", "child_telemetry", "launch"))
        identity(claim, assignment, ("cell_id", "model_seed", "condition", "checkpoint"))
        for item in (event, parent, ready, child):
            require(item["cell_id"] == assignment["cell_id"], "New lifecycle identity mismatch")
        require(payload["classification"] == "STUDY" and payload["authority"]["execution_commit"] == HEAD
                and payload["recovery_authority"] == claim["recovery_authority"], "Result execution authority mismatch")
        validate_launch_claim(assignment, claim, launch, ready, refs)
        require(parent["passed"] is True and parent["status"] == "COMPLETE"
                and parent["scientific_endpoint_available"] is True and parent["raw_evidence_retained"] is True
                and parent["no_rerun"] is True and parent["partial_json_parse_errors"] == {}, "Saved parent validation is not PASS")
        require(parent["artifacts"] == {key: value for key, value in refs.items() if key != "parent_validation"},
                "Saved parent artifact inventory differs")
        validation = parent["validation"]
        require(validation["passed"] is True and validation["raw_record_modified"] is False
                and validation["historical_raw_record"] is False
                and validation["cell_id"] == assignment["cell_id"]
                and validation["raw_recorded_matched_isolation"] == row["matched_isolation"]
                and validation["derived_matched_isolation"] == row["matched_isolation"], "Saved comparison provenance differs")
        evidence.nested_refs(validation)
        require(type(event["returncode"]) is int and event["returncode"] == 0
                and event["native_termination"] is False and event["signal"] is None
                and event["process_cleanup_verified"] is True and event["ending_process_after_exit"] is None
                and event["valid_completion"] is True and event["worker_launched"] is True
                and event["go_sent"] is True and event["claim_exists"] is True
                and event["parent_error"] is None and event["parent_errors"] == []
                and event["resource_health_findings"] == [] and event["completion_validation_error"] is None,
                "New completed worker is not clean/reaped")
        require(event["worker_pid"] == marker["worker_pid"] == ready["worker_pid"] == claim["worker_pid"]
                == child["start"]["pid"] == child["end"]["pid"] == row["worker_process_id"]
                and event["parent_pid"] == claim["parent_pid"], "PID lineage differs")
        for key in ("log", "child_telemetry"):
            require(event[key] == refs[key]["path"] and event[key + "_sha256"] == refs[key]["sha256"], "Exit hash binding differs")
        require(child["end"]["environment_closed"] is True and child["end"]["exactly_one_evaluation_call"] is True
                and child["scientific_integrity_failure"] is False, "Native lifecycle validation differs")
    return docs


def validate_launch_claim(assignment, claim, launch, ready, refs):
    authority = {"parent_commit": HEAD, "original_protocol_sha256": PROTOCOL_SHA,
                 "amendment_sha256": AMENDMENT_SHA, "diagnostic_manifest_sha256": None, "mode": "study"}
    identity(claim, assignment, ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint"))
    identity(launch, assignment, ("seed", "variant"))
    require(claim["recovery_authority"] == authority and claim["parent_commit"] == HEAD
            and claim["amendment_sha256"] == AMENDMENT_SHA and claim["protocol_sha256"] == PROTOCOL_SHA,
            "Claim authority differs")
    require(launch["parent_commit"] == HEAD and launch["mode"] == "study"
            and launch["amendment_path"] == AMENDMENT and launch["manifest_path"] is None,
            "Launch authority differs")
    require(claim["launch_sha256"] == ready["launch_sha256"] == refs["launch"]["sha256"]
            and ready["cell_id"] == assignment["cell_id"] and ready["worker_pid"] == claim["worker_pid"]
            and type(claim["worker_pid"]) is int and claim["worker_pid"] > 0
            and ready["child_start"]["pid"] == claim["worker_pid"], "Claim/READY lineage differs")


def validate_orphan(assignment, refs, docs):
    require(assignment["cell_id"] == ORPHAN and set(refs) == ORPHAN_KINDS,
            "Orphan is reclassified or has synthetic/new exit, completion, or partial output")
    validate_launch_claim(assignment, docs["claim"], docs["launch"], docs["ready"], refs)
    return {**copy.deepcopy(assignment), "status": "CLAIMED_INCOMPLETE", "termination_cause": "unknown",
            "worker_exit_record_present": False, "completion_marker_present": False, "scientific_result_present": False,
            "rerun_allowed": False, "scientific_outcome": None, "artifacts": refs,
            "parent_pid": docs["claim"]["parent_pid"], "worker_pid": docs["claim"]["worker_pid"],
            "claim_timestamp": docs["claim"]["start_timestamp"], "child_start": docs["ready"]["child_start"],
            "root_cause": "ROOT CAUSE UNRESOLVED", "parent_exit": None, "child_exit": None,
            "external_session_event": None, "scheduler_event": None, "os_container_event": None,
            "absence_scope": "No saved exit/terminal record establishes a termination mechanism; null is not evidence of no event."}


def assert_unstarted_absent(identifiers, present_paths):
    ids = set(identifiers)
    for path in present_paths:
        for match in re.finditer(r"seed_\d+_(?:ungated|model_\d+_(?:clean|moderate|strong))(?=[/.]|$)", path):
            require(match.group() not in ids, f"Unstarted cell has execution evidence: {path}")


def namespace_paths(root, relative):
    paths = []
    for target in sorted((root / relative).rglob("*")):
        require(not target.is_symlink(), f"Symlink in namespace: {target}")
        if target.is_file():
            paths.append(target.relative_to(root).as_posix())
    return paths


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def build_archive(root=ROOT, initial_observation=None):
    require(initial_observation is not None, "Root's before-write Git observation is required")
    require(initial_observation["local_head"] == initial_observation["private_remote_head"] == HEAD,
            "Initial local/private-remote HEAD differs")
    require(initial_observation["git_status_porcelain"] == ["?? " + name for name in PROTECTED],
            "Initial Git status differs from the six protected unrelated paths")
    local, remote = git(root, "rev-parse", "HEAD"), git(root, "ls-remote", "research", "refs/heads/main").split()[0]
    require(local == remote == HEAD, "Execution/archival base HEAD changed")
    evidence = Evidence(root)
    for source in ("scripts/archive_vla_contrast_interruption_2.py", "tests/test_vla_contrast_interruption_2.py",
                   "docs/research/experiment-b-interruption-2-author-approval.txt", PREFIX + "_initial_state.json"):
        evidence.ref(source)
    require(evidence.json(PREFIX + "_initial_state.json") == initial_observation,
            "Initial observation differs from the saved root record")
    queue = evidence.json(QUEUE, {"path": QUEUE, "sha256": QUEUE_SHA})
    evidence.ref(PROTOCOL, {"path": PROTOCOL, "sha256": PROTOCOL_SHA})
    evidence.ref(AMENDMENT, {"path": AMENDMENT, "sha256": AMENDMENT_SHA})
    protocol = yaml.safe_load(evidence.path(PROTOCOL).read_text())
    amendment = yaml.safe_load(evidence.path(AMENDMENT).read_text())
    assigned = validate_registry(protocol, queue)
    for mapping in (protocol["source_sha256"], protocol["scene"]["assets_sha256"], amendment["implementation_sha256"], OLD_OUTPUTS):
        for path, digest in mapping.items():
            evidence.ref(path, {"path": path, "sha256": digest})
    evidence.nested_refs(protocol["models"]["checkpoints"])
    evidence.bound(protocol["scene"])
    evidence.bound(amendment["prior_amendment"])
    evidence.nested_refs(queue["completed_cells"])
    require(git(root / protocol["scene"]["submodule"]["path"], "rev-parse", "HEAD")
            == protocol["scene"]["submodule"]["commit"], "Frozen vendor revision changed")
    absent_outputs = [value for key, value in amendment["outputs"].items() if key not in ("namespace", "visualization")]
    absent_outputs.append(NAMESPACE + "/terminal.json")
    require(not any(evidence.path(path).exists() for path in absent_outputs), "Final outputs or synthetic terminal appeared")
    namespace = namespace_paths(root, NAMESPACE)
    require(len(namespace) == 2225, "Frozen interruption namespace file count differs")
    for path in namespace:
        evidence.ref(path)
    completed, new_exits, expected_paths = [], [], set()
    for index, assignment in enumerate(assigned[:208]):
        if index < 2:
            record = queue["completed_cells"][index]
            refs = {("predictions" if key == "prediction_journal" else key): evidence.bound(value)
                    for key, value in record.items() if key in {"result", "claim", "completion", "launch", "prediction_journal", "worker_exit", "child_telemetry", "log"}}
            if index == 0:
                refs["worker_exit"] = evidence.ref(LEGACY_EXIT)
                legacy = evidence.json(LEGACY_EXIT)
                refs["worker_log"] = evidence.ref(legacy["log"], {"path": legacy["log"], "sha256": legacy["log_sha256"]})
            docs = validate_completed(evidence, assignment, refs, protocol, new=False)
            if index == 0:
                require(docs["worker_exit"]["returncode"] == -11
                        and docs["worker_exit"]["finished_at"] > docs["completion"]["completed_at"],
                        "Historical post-completion native exit changed")
            else:
                require(docs["result"]["result"]["matched_isolation"] == record["historical_matched_isolation"]
                        and docs["result"]["result"]["matched_isolation"]["shared_ungated"]["passed"] is False,
                        "Historical integrity-failure flag changed")
        else:
            paths = cell_paths(assignment["cell_id"])
            refs = {kind: evidence.ref(path) for kind, path in paths.items() if evidence.path(path).exists()}
            require(set(refs) == COMPLETE_KINDS, "New completion artifact set differs")
            docs = validate_completed(evidence, assignment, refs, protocol, new=True)
            expected_paths.update(ref["path"] for ref in refs.values())
            new_exits.append(docs["worker_exit"])
        completed.append({**copy.deepcopy(assignment), "status": "COMPLETE", "rerun_allowed": False,
                          "segment": "PRESERVED_PRE_V2" if index < 2 else "V2_NEW_COMPLETION",
                          "artifacts": refs, "completed_at": docs["completion"]["completed_at"],
                          "prediction_journal_applicable": assignment["model_seed"] is not None,
                          "worker_exit_returncode": docs["worker_exit"]["returncode"],
                          "historical_post_completion_native_exit": index == 0,
                          "saved_parent_validation_passed": True if index >= 2 else None})
    orphan_paths = cell_paths(ORPHAN)
    orphan_refs = {kind: evidence.ref(path) for kind, path in orphan_paths.items() if evidence.path(path).exists()}
    orphan_docs = {key: evidence.json(ref["path"]) for key, ref in orphan_refs.items() if key != "log"}
    orphan = validate_orphan(assigned[208], orphan_refs, orphan_docs)
    expected_paths.update(ref["path"] for ref in orphan_refs.values())
    lock = NAMESPACE + "/execution.lock"
    require(evidence.ref(lock)["bytes"] == 0, "Operational lock no longer empty")
    expected_paths.add(lock)
    visual = [path for path in namespace if path.startswith(NAMESPACE + "/visualization/seed_12001/")]
    expected_paths.update(visual)
    require(set(namespace) == expected_paths, "Unassigned/duplicate execution artifact in V2 namespace")
    unstarted = assigned[209:]
    all_cell_paths = sum((namespace_paths(root, name) for name in (ORIGINAL, ORIGINAL_EPISODES, V1, NAMESPACE)), [])
    assert_unstarted_absent([row["cell_id"] for row in unstarted], all_cell_paths)
    assert_unstarted_absent([row["cell_id"] for row in assigned[2:]],
                            [path for path in all_cell_paths if not path.startswith(NAMESPACE + "/")])
    assert_unstarted_absent([row["cell_id"] for row in assigned[:2]], namespace)
    completed_ids = [row["cell_id"] for row in completed]
    unstarted_ids = [row["cell_id"] for row in unstarted]
    validate_partition(assigned, completed_ids, [ORPHAN], unstarted_ids)
    require(len(new_exits) == len({item["worker_pid"] for item in new_exits}) == 206, "Repeated/missing V2 worker identity")
    require(orphan["worker_pid"] not in {item["worker_pid"] for item in new_exits}, "Orphan reused a completed worker PID")
    evidence.recheck()
    timestamp = datetime.now(timezone.utc).isoformat()
    common = {"original_protocol": evidence.ref(PROTOCOL), "original_assignment_queue": evidence.ref(QUEUE),
              "v2_amendment": evidence.ref(AMENDMENT), "execution_commit": HEAD,
              "initial_observation": evidence.ref(PREFIX + "_initial_state.json"),
              "author_approval": evidence.ref("docs/research/experiment-b-interruption-2-author-approval.txt"),
              "archival_implementation": evidence.ref("scripts/archive_vla_contrast_interruption_2.py"),
              "archival_tests": evidence.ref("tests/test_vla_contrast_interruption_2.py"),
              "scope": "COUNTS_AND_PROVENANCE_ONLY; no scientific outcomes aggregated or recomputed"}
    manifest = {"schema_version": "mise.research.contrast-interruption-2-completed.v1", **common,
                "completed": 208, "retained_pre_v2": 2, "new_v2_completed": 206, "cells": completed}
    untouched = {"schema_version": "mise.research.contrast-interruption-2-unstarted.v1", **common,
                 "status": "AUTHOR_REVIEW_ONLY_NOT_EXECUTION_READY", "execution_authorized": False,
                 "unstarted": 271, "definition": "Original frozen assigned_cells[209:] exactly, without redraw or reordering",
                 "cell_ids": unstarted_ids, "cells": unstarted, "orphan_excluded": ORPHAN,
                 "all_original_v1_v2_execution_artifacts_absent": True}
    inventory = {"schema_version": "mise.research.contrast-interruption-2-inventory.v1", **common,
                 "observed_at": timestamp, "v2_namespace_file_count": 2225,
                 "v2_namespace_files": [evidence.inventory[path] for path in namespace],
                 "verified_input_files": [evidence.inventory[path] for path in sorted(evidence.inventory)],
                 "exact_v2_archive_stage_paths": [path for path in namespace if path != lock],
                 "not_staged": [{**evidence.ref(lock), "reason": "Empty runtime lock, not scientific evidence; hash and size retained in inventory; original left untouched"}],
                 "final_output_absence_verified": absent_outputs,
                 "protected_unrelated_files_not_opened_or_hashed": list(PROTECTED)}
    outputs = {PREFIX + "_completed_manifest.json": manifest, PREFIX + "_unstarted_queue.json": untouched,
               PREFIX + "_evidence_inventory.json": inventory}
    refs = {name: byte_ref(path, encoded(value)) for name, (path, value) in zip(
        ("completed_manifest", "unstarted_queue", "evidence_inventory"), outputs.items())}
    first_launch = evidence.json(completed[2]["artifacts"]["launch"]["path"])
    main = {"schema_version": "mise.research.contrast-interruption-2.v1", "status": "INTERRUPTED_NOT_COMPLETE", **common,
            "archived_at": timestamp, "assigned_total": 480, "completed": 208, "claimed_incomplete": 1, "unstarted": 271,
            "completed_cell_ids": completed_ids, "claimed_incomplete_cell_ids": [ORPHAN], "unstarted_cell_ids": unstarted_ids,
            "new_clean_worker_exits": 206, "new_recorded_native_terminations": 0,
            "historical_original_post_completion_exit": {"returncode": -11, "record": evidence.ref(LEGACY_EXIT),
                                                        "included_in_new_exit_count": False},
            "orphan": orphan, "manifest_refs": refs,
            "initial_repository_observation": initial_observation,
            "repository_at_archival_validation": {"local_head": local, "private_remote_head": remote, "private_remote": "research/main"},
            "execution_segment": {"start_timestamp": first_launch["created_at"], "start_basis": "First V2 launch.created_at",
                                  "last_clean_exit_timestamp": new_exits[-1]["finished_at"],
                                  "last_completed_cell_id": completed_ids[-1],
                                  "last_known_claim_timestamp": orphan["claim_timestamp"], "last_known_claim_cell_id": ORPHAN,
                                  "end_timestamp": None, "end_basis": "No durable parent/child exit or terminal record; true end is unknown"},
            "root_cause": "ROOT CAUSE UNRESOLVED", "termination_cause": "unknown",
            "integrity": {"all_208_completed_provenance_valid": True, "two_retained_result_hashes_unchanged": True,
                          "historical_integrity_failure_flag_unchanged": True, "all_206_saved_parent_validations_pass": True,
                          "all_frozen_sources_checkpoints_scene_assets_unchanged": True, "no_duplicate_or_omitted_assignment": True,
                          "all_271_unstarted_execution_artifacts_absent": True, "all_2225_v2_raw_files_inventoried": True,
                          "old_counts_only_outputs_unchanged": True, "v2_final_outputs_absent": True,
                          "input_hashes_rechecked_before_output": True},
            "scientific_analysis_run": False, "scientific_outcome_aggregates_computed": False,
            "study_cells_executed_by_archiver": 0, "reruns": 0, "replacements": 0,
            "experiment_c_executed": False, "manuscript_revised": False, "W9_status": "UNRESOLVED",
            "execution_authorized": False, "recovery_amendment_status_required": "DRAFT_NOT_EXECUTION_READY",
            "forbidden_actions": ["study execution", "orphan retry", "completion rerun", "replacement", "final scientific analysis"]}
    outputs[PREFIX + ".json"] = main
    return outputs


def exclusive_write_all(root, outputs):
    """No existing output is overwritten, including in an interrupted prior archive."""
    require(all(not (root / path).exists() and not (root / path).is_symlink() for path in outputs),
            "Archive output already exists; never overwrite or silently regenerate")
    buffers = {path: encoded(value) for path, value in outputs.items()}
    for path, data in buffers.items():
        target = root / path
        require(target.parent.is_dir(), "Archive parent directory must already exist")
        with target.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    parent_fd = os.open(str((root / next(iter(outputs))).parent), os.O_RDONLY)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="Exclusively create NEW interruption-only JSON records")
    parser.add_argument("--initial-observation", type=Path, required=True, help="Root's before-write Git observation JSON")
    args = parser.parse_args()
    observation = json.loads(args.initial_observation.read_text())
    outputs = build_archive(initial_observation=observation)
    if args.archive:
        exclusive_write_all(ROOT, outputs)
    print(json.dumps({"status": "ARCHIVED" if args.archive else "VERIFIED_READ_ONLY", "assigned_total": 480,
                      "completed": 208, "claimed_incomplete": 1, "unstarted": 271,
                      "scientific_analysis_run": False, "study_cells_executed": 0,
                      "outputs": [byte_ref(path, encoded(value)) for path, value in outputs.items()]}, indent=2))


if __name__ == "__main__":
    main()
