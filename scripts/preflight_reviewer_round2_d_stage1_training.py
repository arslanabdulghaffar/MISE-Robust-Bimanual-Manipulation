"""One-shot training preflight: read-only inspection, then exclusive metadata publication.

No network, model, checkpoint or simulator is constructed/loaded. CUDA is queried
only for the already-authorized hardware capability check. Snapshot bytes are
stream-hashed, never deserialized. This report itself grants no execution permit.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from mise.reviewer_round2_d_stage1_authority import (
    ROOT, AUTHORITY, descriptor, read_authority, safe_path, sha256,
    verify_descriptor, verify_remote_binding,
)
from mise.reviewer_round2_d_stage1_ledger import require, write_new
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from recover_reviewer_round2_d_stage1_accounting_v1 import BEFORE, preservation_check
from preflight_reviewer_round2_d_stage1_recovered import task_processes

BASE = "552a74a1c8578c8c1fcd67883aa47c0cd8385c6b"
CONTINUATION = "eval/research/reviewer_round2_experiment_d_stage1_training_continuation_v1.yaml"
OUTPUT = "artifacts/research/reviewer_round2_experiment_d_stage1_training_preflight_v1.json"
DATA = "data/reviewer_round2_experiment_d_v1"
MODELS = "artifacts/models/reviewer_round2_experiment_d_v1"
MIN_FREE_BYTES = 245_000_000_000
EXPECTED_SOURCES = {f"source_{seed}" for seed in range(14001, 14131)}
REMOTE_SHA = "f4fb8565385c4a8748db9f6736e77452d65ad59c806f5f9a46863998de28ea99"
FREEZE_COMMIT = "7f4bd6a39867642389c92a22788e869940cf694c"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
SEALS = {
    "manifest": {"path": DATA + "/manifests/train_validation/records.json",
                 "sha256": "81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2", "bytes": 2042462},
    "audit": {"path": DATA + "/manifests/train_validation/seal_audit.json",
              "sha256": "ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2", "bytes": 976199},
    "stage1_validation": {"path": DATA + "/manifests/train_validation/stage1_audit.json",
                          "sha256": "28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277", "bytes": 745813},
}
PRETRAINED = Path("/root/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth")
PRETRAINED_SHA = "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"
PRETRAINED_BYTES = 46830571


def validate_initial_state(state, *, source_names, model_namespace_empty,
                           registry_absent, free_bytes, processes):
    """Pure metadata gate: reject every partial, subsequent or forbidden stage."""
    require(state.get("events") == 393 and state.get("last_sha256") == REMOTE_SHA,
            "Training requires the exact accepted 393-event ledger")
    require(state.get("active") is None and not state.get("stopped"), "Active/failed assignment blocks training")
    require(set(state.get("train", {})) == set(range(14001, 14101)) and
            all(r.get("status") == "GENERATED" for r in state["train"].values()),
            "Exactly 100 ordinary TRAIN terminals are required")
    require(set(state.get("validation", {})) == set(range(14101, 14131)), "Exactly 30 validation assignments required")
    require(all(state["validation"][s].get("status") == "GENERATED"
                for s in range(14101, 14131) if s != 14128), "Exactly 29 ordinary VALIDATION terminals required")
    recovered = state["validation"][14128]
    require(recovered.get("status") == recovery.RECOVERED and
            recovered.get("terminal_accounting") == recovery.SATISFIED and
            recovered.get("original_outer_exit_code") is None and
            recovered.get("original_outer_exit_status") == recovery.UNKNOWN and
            recovered.get("original_outer_reap_status") == recovery.UNKNOWN,
            "Source 14128 recovered UNKNOWN lifecycle changed")
    require(set(state.get("claims", {})) == EXPECTED_SOURCES | {"train_validation_seal"},
            "Unexpected/missing attempted assignment")
    require(all(not state.get(k) for k in ("fits", "final_test", "registry", "registry_remote", "final_seal", "export")),
            "A later stage or prior fit already exists")
    require(state.get("tv_seal") == SEALS, "Accepted train/validation seal descriptors changed")
    remote = state.get("tv_remote", {})
    require(remote.get("sequence") == 393 and remote.get("kind") == "REMOTE" and
            remote.get("target") == "tv_seal" and remote.get("remote_verification_commit") == FREEZE_COMMIT and
            remote.get("accounting_recovery_sha256") == ADOPTION_SHA, "Accepted recovery-aware remote barrier absent")
    require(set(source_names) == EXPECTED_SOURCES, "Source namespace differs; no final-test source may exist")
    require(model_namespace_empty is True and registry_absent is True, "Model namespace must be absent/empty; no registry")
    require(type(free_bytes) is int and free_bytes >= MIN_FREE_BYTES, "Frozen 245 GB retention threshold not met")
    require(processes == [], "Stale task-owned worker present")
    return {"train_ordinary_terminal_count": 100, "validation_ordinary_terminal_count": 29,
            "validation_recovered_accounting_count": 1, "validation_unknown_outer_lifecycle_count": 1,
            "active_assignment": None, "fits_started": 0, "final_test_sources_attempted": 0,
            "source_directory_count": 130, "execution_permit": False}


def validate_hardware(value):
    require(value.get("cuda_available") is True and value.get("bf16_supported") is True,
            "CUDA BF16 is required; no CPU/precision fallback")
    require(isinstance(value.get("device_name"), str) and bool(value["device_name"]), "CUDA identity absent")
    require(type(value.get("total_memory_bytes")) is int and value["total_memory_bytes"] > 0,
            "CUDA memory capacity unavailable")
    require(value.get("model_instantiated") is False and value.get("weights_loaded") is False,
            "Preflight cannot load scientific models/weights")
    return value


def inspect_hardware():
    """Capability-only import; no tensor allocation or model/weight loading."""
    import torch
    available = torch.cuda.is_available()
    require(available, "CUDA unavailable")
    device = torch.cuda.current_device()
    properties = torch.cuda.get_device_properties(device)
    return validate_hardware({"torch_version": torch.__version__, "cuda_runtime": torch.version.cuda,
        "cuda_available": available, "bf16_supported": torch.cuda.is_bf16_supported(),
        "device_index": device, "device_name": properties.name,
        "capability": list(torch.cuda.get_device_capability(device)), "total_memory_bytes": properties.total_memory,
        "allocated_memory_bytes": torch.cuda.memory_allocated(device),
        "reserved_memory_bytes": torch.cuda.memory_reserved(device),
        "model_instantiated": False, "weights_loaded": False})


def verify_source_bindings(manifest, *, root=ROOT, progress=None):
    """Hash observation-only source files; never enter test or outcome namespaces."""
    root = Path(root).resolve()
    sources = manifest.get("source_file_bindings", [])
    require(len(sources) == 130 and {r.get("source_seed") for r in sources} == set(range(14001, 14131)),
            "Only accepted train/validation source bindings are permitted")
    seen, total_bytes = set(), 0
    for index, source in enumerate(sources, 1):
        seed = source["source_seed"]
        require(source.get("split") == ("train" if seed <= 14100 else "validation"), "Source split changed")
        prefix = Path(DATA) / "sources" / f"source_{seed}"
        for binding in source.get("files", []):
            relative = Path(binding["path"])
            # Validate lexical scope before stat/open, including for nonexistent test data.
            require(relative.is_relative_to(prefix) and "sealed_outcomes" not in relative.parts,
                    "Source descriptor escaped its accepted observation-only cluster")
            require(str(relative) not in seen, "Duplicate source-file binding")
            verify_descriptor(binding, root=root)
            seen.add(str(relative)); total_bytes += binding["bytes"]
        if progress is not None and (index % 10 == 0 or index == 130):
            progress({"source_clusters_hashed": index, "source_clusters_total": 130,
                      "files_hashed": len(seen), "bytes_hashed": total_bytes})
    require(len(seen) == 2210, "Accepted source-file population changed")
    return {"source_clusters": 130, "files_hashed": len(seen), "bytes_hashed": total_bytes,
            "all_sha256_match": True, "snapshot_deserialization": False,
            "final_test_paths_opened": False, "sealed_outcomes_opened": False}


def verify_common_mask(manifest):
    from mise.learning.reviewer_round2_d_models import validate_boundary_records
    clean, excluded = validate_boundary_records(manifest["records"], training=True, scientific=True)
    require(len(clean) == 520 and Counter(r["split"] for r in clean) == {"train": 400, "validation": 120},
            "Accepted eligible record counts changed")
    require(excluded == manifest.get("common_excluded_record_ids") == [], "Common eligibility mask changed")
    identity = hashlib.sha256(json.dumps([r["record_id"] for r in clean]).encode()).hexdigest()
    return {"eligible_records": 520, "train_records": 400, "validation_records": 120,
            "excluded_records": 0, "common_record_ids_sha256": identity,
            "cell_common_mask_sha256": {c: identity for c in ("P0", "P1", "V0", "V1")}}


def namespace_snapshot(*, root=ROOT):
    """Only list source-directory names, never inspect prohibited final-test paths."""
    root = Path(root)
    names = {p.name for p in (root / DATA / "sources").iterdir()}
    model = safe_path(MODELS, root=root)
    empty = not model.exists() or (model.is_dir() and not any(model.iterdir()))
    return {"source_names": names, "model_namespace_empty": empty,
            "registry_absent": not (model / "model_selection_registry.json").exists()}


def audit():
    from mise.reviewer_round2_d_stage1_training_runtime import read_continuation
    continuation = read_continuation()
    authority, review, _ = read_authority(AUTHORITY)
    recovery.read_amendment(require_committed=True)
    require(sha256(ROOT / AUTHORITY) == recovery.AUTHORITY_SHA, "Authority changed")
    require(sha256(ROOT / recovery.AMENDMENT) == AMENDMENT_SHA and
            sha256(ROOT / recovery.ADOPTION) == ADOPTION_SHA, "Recovery input changed")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()
    require(remote == [head, "refs/heads/main"], "Local HEAD differs from live private research/main")
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=ROOT).returncode == 0,
            "HEAD does not descend from accepted training baseline")
    require(not subprocess.check_output(["git", "diff", "--name-only"], cwd=ROOT, text=True) and
            not subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=ROOT, text=True),
            "Tracked/index changes must be committed before training preflight")
    before = json.loads((ROOT / BEFORE).read_text())
    require(preservation_check(before), "Original source 14128/ledger changed")
    state = recovery.load_state(ROOT / recovery.LEDGER, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA,
                                review_protocol_sha256=recovery.REVIEW_SHA)
    capacity = os.statvfs(ROOT); free_bytes = capacity.f_bavail * capacity.f_frsize
    namespaces = namespace_snapshot()
    accounting = validate_initial_state(state, **namespaces, free_bytes=free_bytes, processes=task_processes())
    remote_seals = {key: verify_remote_binding(spec) for key, spec in SEALS.items()}
    manifest = json.loads((ROOT / SEALS["manifest"]["path"]).read_text())
    documents = [manifest] + [json.loads((ROOT / SEALS[key]["path"]).read_text()) for key in ("audit", "stage1_validation")]
    require(bool(manifest.get("accounting_recovery")) and
            all(d.get("accounting_recovery") == manifest["accounting_recovery"] for d in documents),
            "Seal recovery disclosures changed/differ")
    common_mask = verify_common_mask(manifest)
    source_audit = verify_source_bindings(manifest, progress=lambda v: print(json.dumps({"preflight_progress": v}), flush=True))
    require(PRETRAINED.is_file() and PRETRAINED.stat().st_size == PRETRAINED_BYTES and
            sha256(PRETRAINED) == PRETRAINED_SHA, "Required ImageNet initialization bytes changed/missing")
    original_bindings = []
    for binding in review["original_dataset_bindings"]:
        verify_descriptor(binding); original_bindings.append(descriptor(ROOT / binding["path"]))
    references = []
    for seed in (42, 123, 2026, 3407, 7777):
        binding = review["original_model_registry"][str(seed)]
        verify_descriptor(binding)
        references.append({"seed": seed, **descriptor(ROOT / binding["path"]), "purpose": "FROZEN_ORIGINAL_REFERENCE"})
    hardware = inspect_hardware()
    require(preservation_check(before), "Source 14128/original ledger changed during preflight")
    post_state = recovery.load_state(ROOT / recovery.LEDGER, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA,
                                     review_protocol_sha256=recovery.REVIEW_SHA)
    post_capacity = os.statvfs(ROOT)
    require(namespace_snapshot() == namespaces, "Namespace changed during preflight")
    require(post_state == state, "Stage ledger changed during preflight")
    validate_initial_state(post_state, **namespaces,
                           free_bytes=post_capacity.f_bavail * post_capacity.f_frsize, processes=task_processes())
    for binding in SEALS.values(): verify_descriptor(binding)
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == head and
            subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split() == remote,
            "Local/live remote HEAD changed during preflight")
    return {"schema": "mise.D.stage1.training-preflight.v1", "status": "PASS_BEFORE_FIT_1",
        "observed_utc": datetime.now(timezone.utc).isoformat(), "baseline_repository_head": BASE,
        "repository_head": head, "remote_head": remote[0], "authority_sha256": recovery.AUTHORITY_SHA,
        "recovery_amendment_sha256": AMENDMENT_SHA, "recovery_adoption_sha256": ADOPTION_SHA,
        "continuation": descriptor(ROOT / CONTINUATION), "pure_tests": continuation["pure_tests"],
        "training_seal": SEALS, "seal_live_remote_verification": remote_seals,
        "recovery_remote_event": descriptor(ROOT / recovery.LEDGER / "000393.json"),
        "historical_seal_freeze_commit": FREEZE_COMMIT, "recovery_disclosure": manifest["accounting_recovery"],
        "preservation_verified": True, "original_source14128_files_preserved": 20,
        "original_ledger_files_preserved": 894, "source_freeze": authority["source_freeze"],
        "source_bindings_verified": 217, "asset_bindings_verified": 13,
        "stage1_adapter_bindings_verified": len(authority["adapter_source_sha256"]),
        "package_versions_verified": review["versions"], "accounting": accounting,
        "common_mask": common_mask, "source_file_verification": source_audit,
        "original_d2_dataset_bindings": original_bindings, "original_d2_references": references,
        "original_d2_image_bytes": "NOT_REHASHED_BY_THIS_PREFLIGHT_FROZEN_LOADER_CHECKS_TRAIN_VALIDATION_IMAGES",
        "pretrained_initialization": {"path": str(PRETRAINED), "sha256": PRETRAINED_SHA, "bytes": PRETRAINED_BYTES},
        "hardware": hardware, "free_disk_bytes": free_bytes,
        "ending_free_disk_bytes": post_capacity.f_bavail * post_capacity.f_frsize,
        "minimum_free_disk_bytes": MIN_FREE_BYTES, "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED",
        "disk_capacity_is_shared_filesystem_not_quota_or_backup": True,
        "no_new_science": True, "model_instantiated": False, "weights_loaded": False,
        "scientific_training_started": False, "scientific_inference_calls": 0,
        "simulation_executed": False, "final_test_accessed": False, "scientific_effect_analysis": False,
        "before_after_state_and_namespace_unchanged": True, "execution_permit": False}


def main():
    require(len(sys.argv) == 1, "Fixed training preflight accepts no overrides")
    require(not (ROOT / OUTPUT).exists(), "Immutable preflight already exists; never overwrite")
    result = audit()
    binding = write_new(ROOT / OUTPUT, result)
    print(json.dumps(binding, indent=2, sort_keys=True))
    return binding


if __name__ == "__main__":
    main()
