"""Versioned, explicit Stage 1 permissions; no simulator or model imports.

The immutable review protocol stays disabled. This module checks a separate
authority, exact source bytes, live Git publication and durable stage barriers.
Pure policy functions do not confer a runtime permit.
"""
from __future__ import annotations

from enum import Enum
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = "11efa90b98d57268807b8f9e80c52f0d1882589a"
REVIEW = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
REVIEW_SHA256 = "71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2"
AUTHORITY = "eval/research/reviewer_round2_experiment_d_execution_stage1_authority_v2.yaml"
DATA = "data/reviewer_round2_experiment_d_v1"
MODELS = "artifacts/models/reviewer_round2_experiment_d_v1"
RESULTS = "artifacts/research/reviewer_round2_experiment_d_v1"
LEDGER = RESULTS + "/stage1_ledger"
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1")
FIT_ORDER = tuple((cell, seed) for seed in FIT_SEEDS for cell in CELLS) + tuple(("D2_augmented", seed) for seed in FIT_SEEDS)
HISTORICAL_FLAGS = ("execution_authorized", "training_authorized", "study_collection_authorized",
                    "model_inference_authorized", "scientific_analysis_authorized")
ADAPTER_SOURCES = tuple("""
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


class Operation(str, Enum):
    D1_TRAIN_COLLECTION = "D1_TRAIN_COLLECTION"
    D1_VALIDATION_COLLECTION = "D1_VALIDATION_COLLECTION"
    TRAIN_VALIDATION_SEAL = "TRAIN_VALIDATION_SEAL"
    D1_TRAINING = "D1_TRAINING"
    D2_AUGMENTED_TRAINING = "D2_AUGMENTED_TRAINING"
    MODEL_SELECTION_REGISTRY = "MODEL_SELECTION_REGISTRY"
    D1_FINAL_TEST_COLLECTION = "D1_FINAL_TEST_COLLECTION"
    D1_FINAL_TEST_SCHEDULE_CONTINUATION = "D1_FINAL_TEST_SCHEDULE_CONTINUATION"
    BLIND_ANNOTATION_EXPORT = "BLIND_ANNOTATION_EXPORT"
    DATA_SEAL = "DATA_SEAL"
    PROVENANCE_VERIFY = "PROVENANCE_VERIFY"
    D1_FINAL_TEST_MODEL_INFERENCE = "D1_FINAL_TEST_MODEL_INFERENCE"
    D1_CONTRAST_RESPONSE_INFERENCE = "D1_CONTRAST_RESPONSE_INFERENCE"
    D2_SCIENTIFIC_CLOSED_LOOP = "D2_SCIENTIFIC_CLOSED_LOOP"
    D1_EFFECT_ANALYSIS = "D1_EFFECT_ANALYSIS"
    D2_EFFECT_ANALYSIS = "D2_EFFECT_ANALYSIS"
    D3_MODEL_POLICY_PROJECTION = "D3_MODEL_POLICY_PROJECTION"
    MANUSCRIPT_REVISION = "MANUSCRIPT_REVISION"
    EXPERIMENT_C = "EXPERIMENT_C"
    SECOND_TASK = "SECOND_TASK"


PERMISSIONS = {
    "D1_TRAIN_COLLECTION": "train_collection_authorized",
    "D1_VALIDATION_COLLECTION": "validation_collection_authorized",
    "TRAIN_VALIDATION_SEAL": "train_validation_seal_authorized",
    "D1_TRAINING": "d1_training_authorized",
    "D2_AUGMENTED_TRAINING": "d2_augmented_training_authorized",
    "MODEL_SELECTION_REGISTRY": "model_registry_authorized",
    "D1_FINAL_TEST_COLLECTION": "final_test_collection_authorized_after_registry_freeze",
    "D1_FINAL_TEST_SCHEDULE_CONTINUATION": "final_test_schedule_continuation_authorized",
    "BLIND_ANNOTATION_EXPORT": "blind_annotation_export_authorized",
    "DATA_SEAL": "final_test_data_seal_authorized",
    "PROVENANCE_VERIFY": "provenance_verification_authorized",
}
DENIALS = {
    "D1_FINAL_TEST_MODEL_INFERENCE": "final_test_model_inference_authorized",
    "D1_CONTRAST_RESPONSE_INFERENCE": "contrast_grid_inference_authorized",
    "D2_SCIENTIFIC_CLOSED_LOOP": "d2_scientific_closed_loop_authorized",
    "D1_EFFECT_ANALYSIS": "scientific_effect_analysis_authorized",
    "D2_EFFECT_ANALYSIS": "scientific_effect_analysis_authorized",
    "D3_MODEL_POLICY_PROJECTION": "d3_projection_authorized",
    "MANUSCRIPT_REVISION": "manuscript_revision_authorized",
    "EXPERIMENT_C": "experiment_c_authorized",
    "SECOND_TASK": "second_task_authorized",
}


def require(ok, message):
    if not ok:
        raise PermissionError("STAGE1_DENIED: " + message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_path(value, *, root=ROOT):
    root = Path(root).resolve()
    path = Path(value)
    require(".." not in path.parts, "Path traversal")
    path = path if path.is_absolute() else root / path
    require(path.resolve().is_relative_to(root), "Path outside repository")
    # No output aliases: existing symlink components could conflate namespaces.
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current /= part
        require(not current.is_symlink(), "Symlink path component")
    return path


def descriptor(path, *, root=ROOT):
    path = safe_path(path, root=root)
    return {"path": str(path.relative_to(Path(root).resolve())), "sha256": sha256(path), "bytes": path.stat().st_size}


def verify_descriptor(binding, *, root=ROOT):
    require(isinstance(binding, dict) and isinstance(binding.get("path"), str), "Missing descriptor")
    path = safe_path(binding["path"], root=root)
    require(path.is_file() and sha256(path) == binding.get("sha256"), "Descriptor hash changed: " + binding["path"])
    if "bytes" in binding:
        require(path.stat().st_size == binding["bytes"], "Descriptor size changed")
    return path


def operation_name(operation):
    try:
        return Operation(operation).value
    except (ValueError, TypeError):
        raise PermissionError("STAGE1_DENIED: Unknown operation") from None


def validate_permission(document, operation):
    """Pure capability check. Never consult a broad generic execution flag."""
    name = operation_name(operation)
    require(name not in DENIALS, "Operation forbidden in Stage 1: " + name)
    permissions = document.get("permissions", {})
    require(permissions.get(PERMISSIONS[name]) is True, "Explicit permission absent: " + name)
    require(all(permissions.get(flag) is False for flag in set(DENIALS.values())), "A forbidden permission was enabled")
    require(document.get("scientific_analysis_authorized") is False, "Analysis stays forbidden, including during export")
    return name


def validate_authority_document(document):
    require(document.get("schema") == "mise.D.stage1.authority.v2", "Unknown authority schema")
    require(document.get("status") == "STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW", "Authority not ready for review")
    require(document.get("baseline_repository_head") == BASE, "Unapproved repair baseline")
    require(document.get("review_protocol", {}).get("path") == REVIEW and
            document["review_protocol"].get("sha256") == REVIEW_SHA256, "Frozen review protocol identity changed")
    require(document.get("allowed_operations") == list(PERMISSIONS), "Closed allowed operation registry changed")
    require(document.get("denied_operations") == list(DENIALS), "Closed denied operation registry changed")
    require(set(document.get("permissions", {})) == set(PERMISSIONS.values()) | set(DENIALS.values()), "Permission registry incomplete or expanded")
    require(all(document.get(flag) is False for flag in HISTORICAL_FLAGS), "Generic flag fallback is forbidden")
    for name in PERMISSIONS:
        validate_permission(document, name)
    require(document.get("fit_order") == [{"cell": c, "fit_seed": s} for c, s in FIT_ORDER], "Fit order changed")
    require(document.get("stage_ledger_root") == LEDGER, "Stage ledger namespace changed")
    require(document.get("staffing_status") == "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED", "Staffing cannot be invented")
    require(document.get("scientific_execution_in_this_repair_phase") is False, "Repair phase cannot execute science")
    return document


def validate_assignment(operation, output, *, seed=None, cell=None, fit_seed=None, root=ROOT):
    name = operation_name(operation)
    destination = safe_path(output, root=root)
    relative = str(destination.relative_to(Path(root).resolve()))
    groups = {"D1_TRAIN_COLLECTION": range(14001, 14101), "D1_VALIDATION_COLLECTION": range(14101, 14131),
              "D1_FINAL_TEST_COLLECTION": range(14131, 14181), "D1_FINAL_TEST_SCHEDULE_CONTINUATION": range(14131, 14181)}
    if name in groups:
        require(type(seed) is int and seed in groups[name], "Wrong collection split/seed or unassigned capacity")
        require(relative == f"{DATA}/sources/source_{seed}", "Noncanonical source output")
    elif name in ("D1_TRAINING", "D2_AUGMENTED_TRAINING"):
        require(type(fit_seed) is int and fit_seed in FIT_SEEDS, "Unknown fit seed")
        require(cell in CELLS if name == "D1_TRAINING" else cell == "D2_augmented", "Wrong model cell")
        expected = f"{MODELS}/d1/{cell}/seed_{fit_seed}" if name == "D1_TRAINING" else f"{MODELS}/d2_augmented/seed_{fit_seed}"
        require(relative == expected, "Noncanonical fit output")
    elif name == "TRAIN_VALIDATION_SEAL":
        require(relative == f"{DATA}/manifests/train_validation", "Noncanonical train/validation seal")
    elif name == "MODEL_SELECTION_REGISTRY":
        require(relative == f"{MODELS}/model_selection_registry.json", "Noncanonical model registry")
    elif name == "DATA_SEAL":
        require(relative == f"{DATA}/manifests/final_test", "Noncanonical final-test seal")
    elif name == "BLIND_ANNOTATION_EXPORT":
        require(relative == f"{DATA}/annotations/public" or relative.startswith(f"{DATA}/annotations/public/"), "Noncanonical public annotation namespace")
    elif name == "PROVENANCE_VERIFY":
        require(relative in {LEDGER, f"{DATA}/manifests/train_validation", f"{MODELS}/model_selection_registry.json",
                            "artifacts/research/reviewer_round2_experiment_d_stage1_preflight_v2.json"}, "Unregistered provenance destination")
    else:
        raise PermissionError("STAGE1_DENIED: No runtime destination for this operation")
    return destination


def verify_remote_binding(binding, expected_sha256=None, *, root=ROOT):
    """Live read-only verification. No production fake-remote success switch."""
    root = Path(root).resolve()
    if isinstance(binding, dict):
        path = verify_descriptor(binding, root=root)
        expected_sha256 = binding["sha256"]
    else:
        path = safe_path(binding, root=root)
        require(expected_sha256 is not None, "Exact expected hash required")
        require(sha256(path) == expected_sha256, "Remote-barrier input hash differs")
    relative = str(path.relative_to(root))
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    raw = subprocess.check_output(["git", "show", f"{head}:{relative}"], cwd=root)
    require(hashlib.sha256(raw).hexdigest() == expected_sha256 and raw == path.read_bytes(), "Exact bytes not committed at HEAD")
    remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=root, text=True).split()
    require(remote == [head, "refs/heads/main"], "Live private research/main is not local HEAD")
    return {"status": "PASS", "commit": head, "repository_head": head, "remote_head": head,
            "path": relative, "sha256": expected_sha256, "exact_bytes_verified": True}


def read_authority(authority_path, *, root=ROOT, require_remote=True):
    path = safe_path(authority_path, root=root)
    require(str(path.relative_to(Path(root).resolve())) == AUTHORITY, "One immutable Stage 1 authority path required")
    document = validate_authority_document(yaml.safe_load(path.read_text()))
    protocol_path = verify_descriptor(document["review_protocol"], root=root)
    protocol = yaml.safe_load(protocol_path.read_text())
    require(all(protocol.get(flag) is False for flag in HISTORICAL_FLAGS), "Historical review flags changed")
    require(document["source_freeze"]["path"] == protocol["implementation_source_freeze"]["path"] and
            document["source_freeze"]["sha256"] == protocol["implementation_source_freeze"]["sha256"], "Source freeze differs from immutable review")
    freeze_path = verify_descriptor(document["source_freeze"], root=root)
    freeze = json.loads(freeze_path.read_text())
    require(len(freeze["source_sha256"]) == 217 and len(freeze["asset_sha256"]) == 13, "Frozen source/asset population changed")
    require(freeze["source_sha256"] == protocol["source_sha256"] and freeze["asset_sha256"] == protocol["asset_sha256"],
            "Frozen source/asset registry differs from review")
    require(set(document["adapter_source_sha256"]) == set(ADAPTER_SOURCES), "Incomplete/unregistered Stage 1 adapter source set")
    for group in (freeze["source_sha256"], freeze["asset_sha256"], document["adapter_source_sha256"]):
        require(bool(group), "Empty source binding")
        for name, expected in group.items():
            require(sha256(safe_path(name, root=root)) == expected, "Bound source/asset changed: " + name)
    for key in ("stage1_author_approval", "interface_repair_approval", "preexecution_verification", "historical_seed_audit", "seed_preflight", "pure_tests", "blocked_V1_preserved"):
        verify_descriptor(document[key], root=root)
    for name, expected in protocol["versions"].items():
        require(importlib.metadata.version(name) == expected, "Frozen package version changed: " + name)
    if require_remote:
        verify_remote_binding(path, sha256(path), root=root)
        require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=root, capture_output=True).returncode == 0,
                "Authority does not descend from repair baseline")
    return document, protocol, path


def authorize_operation(operation, authority_path, *, output, seed=None, cell=None, fit_seed=None,
                        root=ROOT, check_order=True, embedded_continuation=False, for_claim=False):
    """Runtime gate; called before any scientific input/model/environment access."""
    name = operation_name(operation)
    require(name not in DENIALS, "Operation forbidden in Stage 1: " + name)
    document, review, path = read_authority(authority_path, root=root)
    validate_permission(document, name)
    destination = validate_assignment(name, output, seed=seed, cell=cell, fit_seed=fit_seed, root=root)
    require(check_order or name == "PROVENANCE_VERIFY", "Scientific ordering cannot be disabled")
    if name == "D1_FINAL_TEST_SCHEDULE_CONTINUATION":
        require(embedded_continuation, "No standalone continuation/replay")
    if name == "D1_FINAL_TEST_COLLECTION":
        validate_permission(document, "D1_FINAL_TEST_SCHEDULE_CONTINUATION")
    authority_hash = sha256(path)
    from mise.reviewer_round2_d_stage1_ledger import load_state, validate_stage_order, assignment_id
    state = load_state(Path(root) / LEDGER, authority_hash, authority_hash, root=Path(root), review_protocol_sha256=REVIEW_SHA256)
    if check_order:
        validate_stage_order(name, state, seed=seed, cell=cell, fit_seed=fit_seed)
    if name != "PROVENANCE_VERIFY" and not for_claim:
        expected_op = "D1_FINAL_TEST_COLLECTION" if name == "D1_FINAL_TEST_SCHEDULE_CONTINUATION" else name
        identity = assignment_id(expected_op, seed=seed, cell=cell, fit_seed=fit_seed)
        require(state.get("active") and state["active"].get("assignment_id") == identity,
                "Runtime requires its durable outer coordinator claim")
    # A stored REMOTE event is evidence of ordering, not a substitute for a
    # fresh live check. Every later runtime access verifies exact current bytes.
    if name in ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY"):
        require(state.get("tv_seal"), "Train/validation seal absent")
        for binding in state["tv_seal"].values():
            if isinstance(binding, dict) and "path" in binding and "sha256" in binding:
                verify_remote_binding(binding, root=root)
    if name in ("D1_FINAL_TEST_COLLECTION", "D1_FINAL_TEST_SCHEDULE_CONTINUATION", "DATA_SEAL", "BLIND_ANNOTATION_EXPORT"):
        require(state.get("registry") and state["registry"].get("registry"), "Complete registry absent")
        binding = state["registry"]["registry"]
        verify_remote_binding(binding, root=root)
        from mise.reviewer_round2_d_stage1_seals import validate_complete_registry
        validate_complete_registry(json.loads(verify_descriptor(binding, root=root).read_text()),
                                   protocol=review, authority_sha256=authority_hash)
    combined = {**review, "stage1_authority": document, "stage1_authority_sha256": authority_hash,
                "stage_ledger_root": LEDGER}
    return {"document": combined, "authority_document": document, "authority_sha256": authority_hash,
            "protocol_sha256": authority_hash, "review_protocol_sha256": REVIEW_SHA256,
            "protocol": str(path.relative_to(Path(root).resolve())), "mode": "scientific", "purpose": "SCIENTIFIC",
            "operation": name, "output": str(destination.relative_to(Path(root).resolve())),
            "seed": seed, "population": "d2" if name == "D2_AUGMENTED_TRAINING" else "d1", "state": state,
            "execution_permit": not for_claim}
