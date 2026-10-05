"""Append-only Stage 1 authority/preflight preparation, never scientific execution."""
from __future__ import annotations
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import yaml

from mise.reviewer_round2_d_stage1_authority import (
    ROOT, BASE, REVIEW, REVIEW_SHA256, AUTHORITY, LEDGER, DATA, MODELS, RESULTS,
    FIT_ORDER, HISTORICAL_FLAGS, PERMISSIONS, DENIALS, descriptor, sha256,
    require, validate_authority_document, validate_permission, read_authority, ADAPTER_SOURCES,
)
from mise.reviewer_round2_d_stage1_bridge import FROZEN_SOURCES, transform_frozen_source

PREFIX = "artifacts/research/reviewer_round2_experiment_d_stage1_"
SEED_REPORT = PREFIX + "seed_preflight_v2.json"
TEST_REPORT = PREFIX + "pure_tests_v2.json"
PREFLIGHT = PREFIX + "preflight_v2.json"
FREEZE = "eval/research/reviewer_round2_d_source_freeze_v3.json"
OLD_AUDIT = "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/seed_audit_v3.json"
OLD_AUDIT_SHA = "998fa78485f9fa1851fb585dde696e6f2f78952cd0a4ce379a3f964ce45d9080"
OLD_BASE = "4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8"
APPROVAL = "docs/research/reviewer-round2-experiment-d-stage1-interface-repair-approval-v2.txt"
STAGE1_APPROVAL = "docs/research/reviewer-round2-experiment-d-stage1-author-approval-v1.txt"
BLOCKED = PREFIX + "preflight_blocked_v1.json"
VERIFICATION = "artifacts/research/reviewer_round2_experiment_d_preexecution_verification_v3.json"
PROTECTED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
             "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}
NEW_SOURCES = tuple("""
src/mise/reviewer_round2_d_stage1_authority.py
src/mise/reviewer_round2_d_stage1_bridge.py
src/mise/reviewer_round2_d_stage1_frozen_models.py
src/mise/reviewer_round2_d_stage1_ledger.py
src/mise/reviewer_round2_d_stage1_seals.py
src/mise/reviewer_round2_d_stage1_annotations.py
scripts/collect_reviewer_round2_d_stage1_source.py
scripts/run_reviewer_round2_d_stage1.py
scripts/export_reviewer_round2_d_stage1_annotations.py
scripts/validate_reviewer_round2_d_stage1_seal.py
scripts/validate_reviewer_round2_d_stage1_registry.py
scripts/prepare_reviewer_round2_d_stage1_interface_v2.py
scripts/test_reviewer_round2_d_stage1_interface_v2.py
tests/test_reviewer_round2_d_stage1_authority.py
tests/test_reviewer_round2_d_stage1_ordering.py
tests/test_reviewer_round2_d_stage1_seals.py
tests/test_reviewer_round2_d_stage1_annotation_export.py
tests/test_reviewer_round2_d_stage1_preflight.py
""".split())


def read(name):
    require(name not in PROTECTED, "Protected unrelated file")
    return yaml.safe_load((ROOT / name).read_text())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def exact_population(document):
    d1, d2 = document["population"]["d1"], document["population"]["d2"]
    require(d1["splits"] == {"train": list(range(14001, 14101)), "validation": list(range(14101, 14131)),
                           "final_test": list(range(14131, 14181))}, "D1 split/capacity drift")
    require(d2["environment_seeds"] == list(range(15001, 15031)), "D2 assignment drift")
    require(d1.get("assigned_sources") == 180 and d1.get("candidate_capacity_range") == [14001, 14200]
            and d1.get("unassigned_capacity_not_replacements") == list(range(14181, 14201)), "D1 unassigned capacity changed")
    require(d2.get("candidate_capacity_range") == [15001, 15050]
            and d2.get("unassigned_capacity_not_replacements") == list(range(15031, 15051)), "D2 unassigned capacity changed")
    assigned = sum(d1["splits"].values(), [])
    require(len(assigned) == len(set(assigned)) == 180 and not set(assigned) & set(d2["environment_seeds"]), "Split/seed collision")
    return {"D1_assigned": 180, "D1_train": 100, "D1_validation": 30, "D1_final_test": 50,
            "D2_environments": 30, "D1_unused_capacity": list(range(14181, 14201)),
            "D2_unused_capacity": list(range(15031, 15051)), "replacement_allowed": False,
            "assigned_split_collisions": 0}


def namespaces_absent():
    result = {name: not os.path.lexists(ROOT / name) for name in (DATA, MODELS, RESULTS)}
    require(all(result.values()), "Scientific namespaces must remain absent during interface repair")
    return result


def baseline_check():
    head = git("rev-parse", "HEAD").decode().strip()
    require(head == BASE, "Preparation must start at approved 11efa90 baseline")
    require(git("ls-remote", "research", "refs/heads/main").decode().split() == [head, "refs/heads/main"], "Remote baseline mismatch")
    # Additions are permissible; modifications/deletions to ANY prior tracked
    # file are not. This includes old failed evidence and all A/B sources.
    for line in git("diff", "--name-status", BASE).decode().splitlines():
        require(line.startswith("A\t"), "Frozen tracked file changed: " + line)
    namespaces_absent()
    require(sha256(ROOT / REVIEW) == REVIEW_SHA256, "Review protocol changed")
    freeze = read(FREEZE)
    require(len(freeze["source_sha256"]) == 217 and len(freeze["asset_sha256"]) == 13, "Source population changed")
    for group in (freeze["source_sha256"], freeze["asset_sha256"]):
        for name, expected in group.items():
            require(name not in PROTECTED and sha256(ROOT / name) == expected, "Frozen binding changed: " + name)
    return freeze


def new_source_bindings():
    require(len(NEW_SOURCES) == len(set(NEW_SOURCES)) and not set(NEW_SOURCES) & PROTECTED, "Invalid interface source registry")
    require(NEW_SOURCES == ADAPTER_SOURCES, "Authority and preflight adapter registries disagree")
    return {name: sha256(ROOT / name) for name in NEW_SOURCES}


def seed_preflight():
    baseline_check()
    require(sha256(ROOT / OLD_AUDIT) == OLD_AUDIT_SHA, "Historical seed audit changed")
    audit = read(OLD_AUDIT)
    require(audit["status"] == "PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE", "Historical audit not PASS")
    delta = []
    for line in git("diff", "--name-status", OLD_BASE, BASE).decode().splitlines():
        status, name = line.split("\t", 1)
        require(status == "A" and name not in PROTECTED and not any(name.startswith(p + "/") for p in (DATA, MODELS, RESULTS)), "Unexpected scientific/historical delta")
        raw = git("show", f"{BASE}:{name}")
        require((ROOT / name).read_bytes() == raw, "Delta bytes changed")
        # The exact 23 reviewed additions comprise provenance preparation and
        # the blocked Stage1 preflight, not claims/outputs. Bind every byte.
        delta.append({"path": name, "blob": git("rev-parse", f"{BASE}:{name}").decode().strip(),
                      "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
    require(len(delta) == 23, "Reviewed two-commit delta differs")
    return {"schema": "mise.D.stage1.seed-preflight.v2", "status": "PASS_HASH_BOUND_HISTORY_DELTA_AND_FIXED_RESERVATIONS",
            "baseline_repository_head": BASE, "historical_audit": descriptor(OLD_AUDIT), "historical_base": OLD_BASE,
            "history_scope": "Preserved full V3 history audit plus exact 23-file two-commit metadata/code/test delta; not a rerun of the original full-history scanner",
            "committed_delta": delta, "new_interface_specifications": new_source_bindings(),
            "new_interface_scope": "Explicit source/test list only; definitions and temporary synthetic fixtures, not scientific use",
            "population": exact_population(read(REVIEW)), "scientific_namespaces_absent": namespaces_absent(),
            "source_claims_created": 0, "scientific_states_created": 0,
            "known_nested_split_fields_checked_explicitly": True, "unrelated_files_opened_or_hashed": False,
            "seed_collision_status": "NO_COLLISION_IN_RETAINED_HASH_BOUND_HISTORY_OR_FIXED_SPLITS; no claim about undocumented external runs"}


def authority_document():
    baseline_check()
    seed = read(SEED_REPORT)
    require(seed["new_interface_specifications"] == new_source_bindings(), "New source changed since seed preflight")
    tests = read(TEST_REPORT)
    require(tests.get("status") == "PASS" and all(r["passed"] for r in tests["results"]), "Pure tests have not passed")
    for row in tests["results"]:
        require(sha256(ROOT / row["test"]) == row["source_sha256"], "Test changed after recorded run")
    doc = {"schema": "mise.D.stage1.authority.v2", "status": "STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW",
           "baseline_repository_head": BASE, "review_protocol": descriptor(REVIEW), "source_freeze": descriptor(FREEZE),
           "stage1_author_approval": descriptor(STAGE1_APPROVAL), "interface_repair_approval": descriptor(APPROVAL),
           "repair_approval_original_attachment_sha256": "a24f0faddf0c24e72fc5573063f018458bd8027a9a2b0c9c950f4db818caeabb",
           "repair_approval_archive_normalization": "CRLF to LF and terminal newline only; wording preserved",
           "preexecution_verification": descriptor(VERIFICATION), "historical_seed_audit": descriptor(OLD_AUDIT),
           "seed_preflight": descriptor(SEED_REPORT), "pure_tests": descriptor(TEST_REPORT), "blocked_V1_preserved": descriptor(BLOCKED),
           "adapter_source_sha256": new_source_bindings(), "permissions": {**{v: True for v in PERMISSIONS.values()}, **{v: False for v in DENIALS.values()}},
           "allowed_operations": list(PERMISSIONS), "denied_operations": list(DENIALS), **{flag: False for flag in HISTORICAL_FLAGS},
           "stage_ledger_root": LEDGER, "fit_order": [{"cell": cell, "fit_seed": seed} for cell, seed in FIT_ORDER],
           "scientific_execution_in_this_repair_phase": False, "runtime_requires_later_author_resume_instruction": True,
           "staffing_status": "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED",
           "authority_identity": "Immutable across every future Stage1 stage; progress stored only in append-only ledger",
           "continuation_rule": "Only embedded once within its claimed final-test source; no standalone replay",
           "publication_binding": "Exact introducing commit and all bound bytes must be committed; live local HEAD must match private research/main at every runtime barrier",
           "repair_scope": "Pure/synthetic tests and read-only resources only; scientific run not exercised by this repair approval"}
    validate_authority_document(doc)
    return doc


def resource_observation():
    """CUDA properties/memory only; no network/model/environment created."""
    import torch
    require(torch.cuda.is_available() and torch.cuda.device_count() == 1, "Expected accessible single CUDA device")
    props = torch.cuda.get_device_properties(0)
    free_gpu, total_gpu = torch.cuda.mem_get_info(0)
    filesystem = os.statvfs(ROOT)
    memmax = (Path("/sys/fs/cgroup") / "memory.max").read_text().strip()
    memcurrent = int((Path("/sys/fs/cgroup") / "memory.current").read_text())
    require(memmax != "max", "Record explicit container memory limit")
    available = filesystem.f_bavail * filesystem.f_frsize
    require(available >= 245_000_000_000, "110GB high estimate + 110GB recovery +25GB headroom unavailable")
    task_workers = []
    names = {"collect_reviewer_round2_d1.py", "collect_reviewer_round2_d_stage1_source.py", "run_reviewer_round2_d_stage1.py",
             "train_reviewer_round2_d1.py", "train_reviewer_round2_d2_augmented.py", "run_reviewer_round2_d2_closed_loop.py"}
    # Record task-owned IDs only, never dump unrelated process command lines.
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit() and int(entry.name) != os.getpid():
            try:
                tokens = (entry / "cmdline").read_bytes().split(b"\0")
            except (OSError, PermissionError):
                continue
            matches = [Path(t.decode(errors="replace")).name for t in tokens if t and Path(t.decode(errors="replace")).name in names]
            if matches:
                task_workers.append({"pid": int(entry.name), "entrypoint": matches[0]})
    require(not task_workers, "Stale task-owned worker exists")
    return {"repository_available_bytes": available, "container_memory_max_bytes": int(memmax),
            "container_memory_current_bytes": memcurrent, "container_memory_headroom_bytes": int(memmax) - memcurrent,
            "gpu": {"name": props.name, "uuid": str(getattr(props, "uuid", "UNAVAILABLE")), "free_bytes": free_gpu, "total_bytes": total_gpu},
            "CUDA_probe": "properties_and_memory_only_no_model_no_inference", "stale_task_workers": task_workers,
            "planned_local_capacity_bytes": 245_000_000_000, "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED",
            "capacity_qualification": "Observed shared-filesystem availability, not a quota reservation or independently verified backup"}


def preflight():
    freeze = baseline_check()
    document, review, path = read_authority(AUTHORITY, require_remote=False)
    require(document["adapter_source_sha256"] == new_source_bindings(), "Adapter registry mismatch")
    tests = read(TEST_REPORT)
    require(tests["status"] == "PASS", "Tests not passing")
    proof = []
    for name, source in FROZEN_SOURCES.items():
        _, row = transform_frozen_source(name, (ROOT / source).read_text())
        proof.append(row)
    decisions = {}
    for operation in [*PERMISSIONS, *DENIALS]:
        try:
            validate_permission(document, operation)
            decisions[operation] = "ALLOWED_SUBJECT_TO_DURABLE_STAGE_BARRIERS"
        except PermissionError:
            decisions[operation] = "DENIED"
    require(all(decisions[n] == "DENIED" for n in DENIALS), "A denied operation became available")
    require(document["scientific_analysis_authorized"] is False and decisions["BLIND_ANNOTATION_EXPORT"].startswith("ALLOWED"), "Blind export/analysis separation failed")
    resources = resource_observation()
    return {"schema": "mise.D.stage1.interface-preflight.v2", "status": "STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW",
            "observed_utc": datetime.now(timezone.utc).isoformat(), "baseline_repository_head": BASE, "live_remote_at_preflight": BASE,
            "authority": descriptor(AUTHORITY), "review_protocol": descriptor(REVIEW), "source_freeze": descriptor(FREEZE),
            "historical_sources_verified": len(freeze["source_sha256"]), "asset_hashes_verified": len(freeze["asset_sha256"]),
            "adapter_sources": new_source_bindings(), "blocked_V1_preserved": descriptor(BLOCKED),
            "pure_test_report": descriptor(TEST_REPORT), "total_pure_regression_tests": tests["test_count"],
            "seed_preflight": descriptor(SEED_REPORT), "population": exact_population(review),
            "scientific_namespaces_absent": namespaces_absent(), "operation_decisions": decisions,
            "frozen_AST_interface_routing_proofs": proof, "resources": resources,
            "historical_protocol_flags": {f: review[f] for f in HISTORICAL_FLAGS},
            "staffing_status": document["staffing_status"], "scientific_sources_attempted": 0,
            "scientific_fits_started": 0, "scientific_inference_calls": 0, "D2_scientific_episodes": 0,
            "D3_projections": 0, "scientific_analysis": 0, "manuscript_changes": 0,
            "scientific_environments_states_images_labels_checkpoints_created": 0,
            "git_handoff": "Requires read-only --stage handoff after commit/push; no self-referential literal containing SHA"}


def handoff():
    head = git("rev-parse", "HEAD").decode().strip()
    require(git("ls-remote", "research", "refs/heads/main").decode().split() == [head, "refs/heads/main"], "Live handoff remote mismatch")
    introducing = git("log", "--diff-filter=A", "--format=%H", "--", AUTHORITY).decode().splitlines()
    require(introducing == [head], "Authority must be introduced by exact handoff HEAD")
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT).returncode == 0, "Handoff ancestry mismatch")
    doc, review, path = read_authority(AUTHORITY)
    names = set(NEW_SOURCES) | {AUTHORITY, PREFLIGHT, SEED_REPORT, TEST_REPORT, APPROVAL, STAGE1_APPROVAL, BLOCKED, REVIEW, FREEZE, VERIFICATION, OLD_AUDIT}
    names.update(read(FREEZE)["source_sha256"])
    for name in names:
        require(git("show", f"{head}:{name}") == (ROOT / name).read_bytes(), "Uncommitted bound file: " + name)
    report = read(PREFLIGHT)
    require(report["authority"]["sha256"] == sha256(path) and report["status"] == doc["status"], "Preflight/authority disagreement")
    namespaces_absent()
    return {"status": "PASS", "final_repository_head": head, "remote_head": head, "remote_verified": True,
            "committed_files_verified": len(names), "scientific_namespaces_absent": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("seed-audit", "authority", "preflight", "handoff"), required=True)
    args = parser.parse_args()
    functions = {"seed-audit": seed_preflight, "authority": authority_document, "preflight": preflight, "handoff": handoff}
    # Print only; the authoring workflow saves each NEW file with apply_patch.
    # No scientific output root or runtime stage ledger is created here.
    value = functions[args.stage]()
    print(yaml.safe_dump(value, sort_keys=False) if args.stage == "authority" else json.dumps(value, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
