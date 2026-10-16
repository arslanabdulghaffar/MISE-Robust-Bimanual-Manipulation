"""Additive D2-only preparation and execution gate. Imports no scientific runtime.

Preparation is never permission. The separate, as-yet-unapproved authority must
bind an explicit author decision and a current readiness attestation, and all
of those bytes must be on the live private research/main before execution.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = "c7afc27b8c5651ac149a0a45482b01ff37628179"
PREPARATION = "eval/research/reviewer_round2_d2_execution_preparation_v1.yaml"
AMENDMENT = "eval/research/reviewer_round2_d2_sequencing_amendment_v1.yaml"
AUTHORITY = "eval/research/reviewer_round2_d2_execution_authority_v1.yaml"
OUTPUT = "artifacts/research/reviewer_round2_experiment_d_v1/d2"
REVIEW = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
REVIEW_SHA = "71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2"
REGISTRY = "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json"
REGISTRY_SHA = "8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d"
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
FACTORS = (1.0, 0.5, 0.25)
OWNED_FILES = (
    "src/mise/reviewer_round2_d2_execution_authority_v1.py",
    "src/mise/reviewer_round2_d2_execution_runtime_v1.py",
    "scripts/run_reviewer_round2_d2_scientific_v1.py",
    "tests/test_reviewer_round2_d2_execution_v1.py",
)
BINDING_PATHS = {
    "review_protocol": REVIEW,
    "model_registry": REGISTRY,
    "registry_freeze_event": "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/000472.json",
    "final_provenance": "artifacts/research/reviewer_round2_experiment_d_stage1_final_provenance_v1.json",
    "commissioning_authority": "eval/research/reviewer_round2_d2_commissioning_v2.yaml",
    "commissioning_report": "artifacts/research/reviewer_round2_d_commissioning_v1/d2_commissioning.json",
    "seed_audit": "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/seed_audit_v3.json",
    "sequencing_amendment": AMENDMENT,
}
FALSE_FLAGS = (
    "execution_authorized", "training_authorized", "study_collection_authorized",
    "model_inference_authorized", "scientific_analysis_authorized",
    "final_test_model_inference_authorized", "contrast_grid_inference_authorized",
    "scientific_effect_analysis_authorized", "d3_projection_authorized",
    "experiment_c_authorized", "second_task_authorized", "annotation_access_authorized",
)
READINESS_FLAGS = (
    "runtime_restored", "checkpoint_integrity_verified", "off_host_backup_verified",
    "annotator_access_isolated", "annotation_service_unchanged", "resources_reserved",
    "scientific_namespace_empty_verified", "author_reviewed",
)
RUNTIME = {
    "python": "3.12.3",
    "packages": {"torch": "2.14.0", "torchvision": "0.29.0", "numpy": "2.4.4",
                 "Pillow": "12.2.0", "PyYAML": "6.0.3", "mujoco": "3.13.0"},
    "cuda_runtime": "13.0", "device": "cuda", "native_bf16_required": True,
    "renderer": "osmesa", "torch_threads": 1, "worker_deadline_seconds": 900,
    "minimum_free_bytes": 5_000_000_000, "parallel_workers": 1,
}
SUBMODULE = "vendor/SO-ARM100"
SUBMODULE_COMMIT = "eecbe3e0a9ebb23e25ad7b2759b03884c6660903"
ORIGINAL_HASHES = dict(zip(FIT_SEEDS, (
    "0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6",
    "8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347",
    "6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98",
    "aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5",
    "1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22",
)))
AUGMENTED_HASHES = dict(zip(FIT_SEEDS, (
    "a4a6e6b2048910ac1ee3f1b75a0bb132a6e322a7fe96c4a743656b6082066aab",
    "22333d00b36d76ed6a0a14866ea73fb62b4313d2ee9458c66711b071f7a56b98",
    "6c4dc062ec0be1e6c1004f537eafa6746ab5f518877c0929ee1b77b7ab328f6a",
    "40183b1794f7c0882d71c05a74de7c5a934822a928a964973472753a635d6f50",
    "62481e6bb3a2f3c546be65c15269bcdb491cfddc71d3da04d41def7f69ec3100",
)))


def require(condition, message):
    if not condition:
        raise PermissionError("D2_EXECUTION_STOP: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def path_in_root(name, root=ROOT):
    root = Path(root).resolve()
    value = Path(name)
    require(not value.is_absolute() and ".." not in value.parts and str(value) == str(name), "Noncanonical repository path")
    path = root
    for part in value.parts:
        path /= part
        require(not path.is_symlink(), "Symlink component forbidden")
    require(path.resolve().is_relative_to(root), "Path escaped repository")
    return path


def descriptor(name, root=ROOT):
    path = path_in_root(name, root)
    return {"path": name, "sha256": sha256(path), "bytes": path.stat().st_size}


def validate_descriptor(value):
    require(isinstance(value, dict) and set(value) == {"path", "sha256", "bytes"}, "Exact file descriptor required")
    path_in_root(value["path"])
    require(isinstance(value["sha256"], str) and len(value["sha256"]) == 64
            and set(value["sha256"]) <= set("0123456789abcdef")
            and type(value["bytes"]) is int and value["bytes"] > 0, "Invalid descriptor hash/size")
    return value


def read_bound(value, root=ROOT):
    validate_descriptor(value)
    path = path_in_root(value["path"], root)
    require(path.is_file() and stat.S_ISREG(path.stat().st_mode) and path.stat().st_nlink == 1, "Ordinary bound file required")
    raw = path.read_bytes()
    require(len(raw) == value["bytes"] and hashlib.sha256(raw).hexdigest() == value["sha256"], "Bound file changed: " + value["path"])
    return raw


def queue():
    return [{"environment_seed": seed, "fit_seed": fit, "panel": panel, "contrast": factor}
            for seed in range(15001, 15031) for fit in FIT_SEEDS
            for panel in ("original", "augmented") for factor in FACTORS]


def scope():
    return {"operation": "D2_SCIENTIFIC_CLOSED_LOOP", "assigned_episodes": 900,
            "environment_seeds": list(range(15001, 15031)), "fit_seeds": list(FIT_SEEDS),
            "panels": ["original", "augmented"], "contrast_factors": list(FACTORS),
            "order": "environment_ascending_then_fit_seed_list_order_then_original_augmented_then_contrast_list_order",
            "matrix_sha256": digest(queue()), "independent_unit": "environment_seed",
            "output_root": OUTPUT, "no_retry_or_resume": True,
            "controller_RGB_unchanged": True, "gate_RGB_only": True,
            "control_step_budget": 7500, "scientific_effect_analysis": False}


def expected_model(panel, fit_seed):
    prefix = "artifacts/models/vla_planner_multiseed" if panel == "original" else "artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented"
    hashes = ORIGINAL_HASHES if panel == "original" else AUGMENTED_HASHES
    return {"panel": panel, "fit_seed": fit_seed, "path": f"{prefix}/seed_{fit_seed}/checkpoint.pt", "sha256": hashes[fit_seed]}


def build_preparation(bindings, source_sha256, model_descriptors, runtime=None, readiness=None):
    """Build pending metadata only. This helper can never produce an approval."""
    result = {"schema": "mise.D2.execution-preparation.v1", "status": "PENDING_AUTHOR_APPROVAL",
              "baseline_repository_head": BASE, "scope": scope(), "bindings": deepcopy(bindings),
              "source_sha256": dict(source_sha256), "models": deepcopy(model_descriptors),
              "runtime": deepcopy(RUNTIME if runtime is None else runtime),
              "readiness": {key: False for key in READINESS_FLAGS},
              "permissions": {**{key: False for key in FALSE_FLAGS}, "d2_scientific_closed_loop_authorized": False},
              "approval": None, "readiness_attestation": None}
    if readiness is not None:
        result["readiness"] = deepcopy(readiness)
    validate_document(result, approved=False)
    return result


def validate_document(document, *, approved):
    require(isinstance(document, dict), "Authority must be a mapping")
    expected_keys = {"schema", "status", "baseline_repository_head", "scope", "bindings", "source_sha256", "models", "runtime", "readiness", "permissions", "approval", "readiness_attestation"}
    require(set(document) == expected_keys, "Unexpected or missing authority fields")
    require(document["schema"] == ("mise.D2.execution-authority.v1" if approved else "mise.D2.execution-preparation.v1")
            and document["status"] == ("APPROVED_D2_ONLY" if approved else "PENDING_AUTHOR_APPROVAL"), "Preparation is not execution authority")
    require(document["baseline_repository_head"] == BASE and canonical(document["scope"]) == canonical(scope()), "Frozen scope/baseline changed")
    permissions = document["permissions"]
    require(isinstance(permissions, dict) and all(type(value) is bool for value in permissions.values())
            and permissions == {**{key: False for key in FALSE_FLAGS}, "d2_scientific_closed_loop_authorized": approved}, "Only the D2-specific permission may be granted")
    require(canonical(document["runtime"]) == canonical(RUNTIME), "Frozen runtime/resource contract changed")
    require(set(document["readiness"]) == set(READINESS_FLAGS) and all(type(v) is bool for v in document["readiness"].values()), "Readiness attestation fields missing")
    bindings = document["bindings"]
    require(set(bindings) == set(BINDING_PATHS), "Exact scientific prerequisites required")
    for key, path in BINDING_PATHS.items():
        validate_descriptor(bindings[key])
        require(bindings[key]["path"] == path, "Binding namespace changed: " + key)
    require(bindings["review_protocol"]["sha256"] == REVIEW_SHA and bindings["model_registry"]["sha256"] == REGISTRY_SHA, "Frozen protocol/25-fit registry identity changed")
    models = document["models"]
    require(isinstance(models, list) and len(models) == 10, "Exactly ten D2 checkpoints required")
    expected = [expected_model(panel, fit) for fit in FIT_SEEDS for panel in ("original", "augmented")]
    for actual, model in zip(models, expected, strict=True):
        require(isinstance(actual, dict) and set(actual) == {*model, "bytes"}
                and {key: actual[key] for key in model} == model, "Frozen panel/checkpoint identity changed")
        validate_descriptor({key: actual[key] for key in ("path", "sha256", "bytes")})
    sources = document["source_sha256"]
    require(isinstance(sources, dict) and set(OWNED_FILES) <= set(sources), "Additive implementation bindings missing")
    for name, value in sources.items():
        path_in_root(name)
        require(isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef"), "Invalid source digest")
    if approved:
        require(all(document["readiness"].values()), "Readiness/isolation/backup approval incomplete")
        for key in ("approval", "readiness_attestation"):
            validate_descriptor(document[key])
            require(document[key]["path"].startswith("artifacts/research/reviewer_round2_d2_")
                    and document[key]["path"].endswith(".json"), "Approval/readiness archive outside D2 metadata namespace")
    else:
        require(document["approval"] is None and document["readiness_attestation"] is None, "Pending preparation cannot contain execution approval")
    return document


def environment_metadata():
    """Package metadata only: no torch, torchvision or MuJoCo import."""
    packages = {}
    for name in RUNTIME["packages"]:
        try:
            packages[name] = importlib.metadata.version(name).split("+", 1)[0]
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {"python": platform.python_version(), "packages": packages}


def host_environment():
    """Stable host inventory for a reviewed attestation; no runtime/model import."""
    import ctypes.util
    result = {**environment_metadata(), "hostname": platform.node(), "machine": platform.machine(),
              "kernel": platform.release(), "cpu_affinity_count": len(os.sched_getaffinity(0))}
    result["osmesa_library"] = ctypes.util.find_library("OSMesa")
    result["CUDA_VISIBLE_DEVICES"] = os.environ.get("CUDA_VISIBLE_DEVICES")
    result["NVIDIA_VISIBLE_DEVICES"] = os.environ.get("NVIDIA_VISIBLE_DEVICES")
    for name in ("cpu.max", "memory.max"):
        path = Path("/sys/fs/cgroup") / name
        result[name] = path.read_text().strip() if path.is_file() else None
    try:
        gpu = subprocess.run(["nvidia-smi", "--query-gpu=uuid,name,compute_cap,driver_version", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=15)
        result["gpu_inventory"] = gpu.stdout.strip() if gpu.returncode == 0 else None
        mig = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=15)
        result["gpu_mig_inventory"] = mig.stdout.strip() if mig.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        result["gpu_inventory"] = None
        result["gpu_mig_inventory"] = None
    return result


def _git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=45)
    require(result.returncode == 0, "Git/private research remote verification failed")
    return result.stdout


def verify_live_repository(root=ROOT):
    url = _git(root, "remote", "get-url", "research").decode().strip()
    if url.startswith("git@github.com:"):
        project = url.removeprefix("git@github.com:")
    else:
        parsed = urlsplit(url)
        require(parsed.scheme == "https" and parsed.hostname == "github.com", "Unexpected research remote host")
        project = parsed.path.lstrip("/")
    require(project.removesuffix(".git") == "arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation", "Wrong research repository")
    head = _git(root, "rev-parse", "HEAD").decode().strip()
    _git(root, "merge-base", "--is-ancestor", BASE, head)
    require(_git(root, "ls-remote", "--exit-code", "research", "refs/heads/main").decode().split()
            == [head, "refs/heads/main"], "HEAD must match independently queried live research/main")
    return head


def validate_approval(archive, preparation_sha, amendment_sha):
    require(isinstance(archive, dict) and archive.get("schema") == "mise.D2.author-approval.v1"
            and archive.get("explicit_approval") is True
            and archive.get("approved_operations") == ["D2_SCIENTIFIC_CLOSED_LOOP"]
            and archive.get("scope_sha256") == digest(scope())
            and archive.get("preparation_sha256") == preparation_sha
            and archive.get("sequencing_amendment_sha256") == amendment_sha,
            "Explicit approval does not bind this exact D2-only review")
    text = archive.get("source_text_utf8_exact")
    require(isinstance(text, str) and bool(text.strip())
            and archive.get("source_text_sha256") == hashlib.sha256(text.encode()).hexdigest(), "Exact author approval text/hash required")


def validate_attestation(attestation, preparation_sha, *, now=None):
    require(isinstance(attestation, dict) and attestation.get("schema") == "mise.D2.readiness-attestation.v1"
            and attestation.get("status") == "VERIFIED_FOR_D2"
            and attestation.get("preparation_sha256") == preparation_sha
            and isinstance(attestation.get("checks"), dict)
            and all(type(v) is bool for v in attestation["checks"].values())
            and attestation["checks"] == {key: True for key in READINESS_FLAGS}, "Readiness/backup/independence attestation incomplete")
    require(attestation.get("minimum_free_bytes") == RUNTIME["minimum_free_bytes"]
            and type(attestation.get("backup_capacity_bytes")) is int
            and attestation["backup_capacity_bytes"] >= RUNTIME["minimum_free_bytes"]
            and attestation.get("backup_location_type") in ("off_host", "separate_volume")
            and attestation.get("backup_access_verified") is True
            and attestation.get("existing_artifacts_preserved") is True
            and isinstance(attestation.get("backup_destination"), str) and bool(attestation["backup_destination"].strip())
            and isinstance(attestation.get("backup_evidence"), str) and bool(attestation["backup_evidence"].strip())
            and isinstance(attestation.get("annotator_access_isolation_evidence"), str)
            and bool(attestation["annotator_access_isolation_evidence"].strip()), "Measured backup and annotator-access isolation evidence required")
    try:
        timestamp = datetime.fromisoformat(attestation["verified_at_utc"])
        age = ((now or datetime.now(timezone.utc)) - timestamp).total_seconds()
    except (KeyError, ValueError, TypeError):
        raise PermissionError("D2_EXECUTION_STOP: Invalid readiness timestamp") from None
    require(0 <= age <= 48 * 3600, "Readiness attestation older than 48 hours or from future")
    require(isinstance(attestation.get("host_environment"), dict)
            and attestation.get("host_environment_sha256") == digest(attestation["host_environment"]),
            "Exact host/environment inventory binding required")


def validate_amendment(amendment):
    require(isinstance(amendment, dict) and amendment.get("schema") == "mise.D2.sequencing-amendment.v1"
            and amendment.get("status") == "PROPOSED_REQUIRES_AUTHOR_APPROVAL"
            and amendment.get("proposed_exception") == "D2_SCIENTIFIC_CLOSED_LOOP_ONLY_WHILE_D1_ANNOTATION_PENDING"
            and amendment.get("execution_authorized") is False
            and amendment.get("d1_annotation_freeze_before_inference") is True
            and amendment.get("d1_primary_analysis_requires_annotations") is True
            and amendment.get("d2_effect_analysis_authorized") is False
            and amendment.get("d3_projection_authorized") is False
            and amendment.get("queue_sha256") == digest(queue()), "D2-only sequencing exception or D1 restrictions changed")


def verify_bound_science(document, root=ROOT, *, verify_all_model_payloads=True):
    """Hash payload bytes, never deserialize checkpoints or view human answers."""
    blobs = {key: read_bound(item, root) for key, item in document["bindings"].items()}
    review = yaml.safe_load(blobs["review_protocol"])
    validate_amendment(yaml.safe_load(blobs["sequencing_amendment"]))
    frozen = {**review["source_sha256"], **review["asset_sha256"]}
    require(document["source_sha256"] == {**frozen, **{name: document["source_sha256"][name] for name in OWNED_FILES}}, "Frozen source/asset binding set changed")
    for name, value in document["source_sha256"].items():
        require(sha256(path_in_root(name, root)) == value, "Implementation/asset bytes changed: " + name)
    registry = json.loads(blobs["model_registry"])
    rows = registry.get("models", [])
    expected = {(cell, fit) for cell in ("P0", "P1", "V0", "V1", "D2_augmented") for fit in FIT_SEEDS}
    require(len(rows) == 25 and {(r.get("cell"), r.get("fit_seed")) for r in rows} == expected
            and registry.get("purpose") == "SCIENTIFIC" and registry.get("test_images_accessed") is False,
            "Complete immutable 25-fit registry required")
    if verify_all_model_payloads:
        for row in rows:
            for path_key, sha_key in (("checkpoint_path", "checkpoint_sha256"), ("training_provenance_path", "training_provenance_sha256")):
                require(sha256(path_in_root(row[path_key], root)) == row[sha_key], "Selected model/provenance bytes changed")
        for model in document["models"]:
            path = path_in_root(model["path"], root)
            require(path.is_file() and path.stat().st_size == model["bytes"] and sha256(path) == model["sha256"], "D2 checkpoint missing/mismatched")
    commissioning = json.loads(blobs["commissioning_report"])
    require(commissioning.get("status") == "PASS" and len(commissioning.get("workers", [])) == 6,
            "Successful six-worker commissioning required")
    for item in commissioning["workers"]:
        path = path_in_root(item["parent_exit"], root)
        require(sha256(path) == item["sha256"], "Commissioning lifecycle evidence changed")
        parent = json.loads(path.read_text())
        require(parent.get("exit_code") == 0 and parent.get("worker_reaped") is True
                and parent.get("completion_verified") is True, "Commissioning lifecycle incomplete")
    return blobs


def check_preparation(root=ROOT):
    """Read-only structural check. Reports inability to execute without a permit."""
    path = path_in_root(PREPARATION, root)
    document = validate_document(yaml.safe_load(path.read_text()), approved=False)
    metadata = environment_metadata()
    return {"schema": "mise.D2.preparation-check.v1", "status": "PENDING_AUTHOR_APPROVAL",
            "execution_authorized": False, "scope_sha256": digest(scope()),
            "preparation_sha256": sha256(path), "matrix_sha256": digest(queue()),
            "runtime_metadata": metadata,
            "frozen_package_versions_match": metadata == {"python": RUNTIME["python"], "packages": RUNTIME["packages"]},
            "approved_authority_exists": path_in_root(AUTHORITY, root).exists(),
            "payloads_or_human_responses_read": False, "scientific_workers_launched": 0}


def authorize_execution(root=ROOT):
    """Only production execution permit. There are no skip/override switches."""
    root = Path(root).resolve()
    authority_path = path_in_root(AUTHORITY, root)
    require(authority_path.is_file(), "Separate author-approved D2 execution authority is absent")
    document = validate_document(yaml.safe_load(authority_path.read_text()), approved=True)
    preparation_path = path_in_root(PREPARATION, root)
    preparation = validate_document(yaml.safe_load(preparation_path.read_text()), approved=False)
    for key in ("baseline_repository_head", "scope", "bindings", "source_sha256", "models", "runtime"):
        require(document[key] == preparation[key], "Approved scope differs from reviewed preparation: " + key)
    preparation_sha = sha256(preparation_path)
    approval = json.loads(read_bound(document["approval"], root))
    validate_approval(approval, preparation_sha, document["bindings"]["sequencing_amendment"]["sha256"])
    attestation = json.loads(read_bound(document["readiness_attestation"], root))
    validate_attestation(attestation, preparation_sha)
    host = host_environment()
    require(host == attestation["host_environment"], "Current host differs from author-reviewed readiness inventory")
    require(host.get("osmesa_library") and host.get("gpu_inventory"), "Frozen OSMesa renderer or CUDA hardware inventory unavailable")
    head = verify_live_repository(root)
    bound_names = {AUTHORITY, PREPARATION, *document["source_sha256"],
                   *(item["path"] for item in document["bindings"].values()),
                   document["approval"]["path"], document["readiness_attestation"]["path"]}
    for name in bound_names:
        if name.startswith(SUBMODULE + "/"):
            require(_git(root, "ls-tree", head, "--", SUBMODULE).decode().split()[:3]
                    == ["160000", "commit", SUBMODULE_COMMIT], "Frozen parent gitlink changed")
            subroot = path_in_root(SUBMODULE, root)
            require(_git(subroot, "rev-parse", "HEAD").decode().strip() == SUBMODULE_COMMIT, "Frozen submodule HEAD changed")
            relative = name.removeprefix(SUBMODULE + "/")
            committed = _git(subroot, "show", f"{SUBMODULE_COMMIT}:{relative}")
        else:
            committed = _git(root, "show", f"{head}:{name}")
        require(committed == path_in_root(name, root).read_bytes(), "Reviewed authority/source is not committed unchanged: " + name)
    verify_bound_science(document, root)
    require(environment_metadata() == {"python": RUNTIME["python"], "packages": RUNTIME["packages"]}, "Host Python/packages differ from frozen environment")
    require(shutil.disk_usage(root).free >= RUNTIME["minimum_free_bytes"], "Insufficient free execution storage")
    return {"document": document, "authority_sha256": sha256(authority_path), "head": head,
            "preparation_sha256": preparation_sha, "scope_sha256": digest(scope()), "root": str(root),
            "full_input_verification": {"all_25_selected_and_5_original_checkpoint_hashes_verified": True,
                                        "all_selected_training_provenance_hashes_verified": True,
                                        "registry_sha256": REGISTRY_SHA, "verified_at_utc": datetime.now(timezone.utc).isoformat()}}


def revalidate_worker(permit, cell):
    """Repeat live metadata/source/selected-model checks against parent preflight.

The parent created this private receipt only after full 30-checkpoint hashing.
The inherited pipe binds its hash. Unselected scientific payloads are not
reopened 900 times; the selected immutable checkpoint is checked for every cell.
"""
    root = Path(permit["root"])
    require(cell in queue(), "Worker outside assigned matrix")
    document = validate_document(permit["document"], approved=True)
    require(sha256(path_in_root(AUTHORITY, root)) == permit["authority_sha256"]
            and yaml.safe_load(path_in_root(AUTHORITY, root).read_text()) == document
            and sha256(path_in_root(PREPARATION, root)) == permit["preparation_sha256"]
            and permit["scope_sha256"] == digest(scope()), "Parent permit no longer matches immutable authority")
    proof = permit.get("full_input_verification", {})
    require(proof.get("all_25_selected_and_5_original_checkpoint_hashes_verified") is True
            and proof.get("all_selected_training_provenance_hashes_verified") is True
            and proof.get("registry_sha256") == REGISTRY_SHA, "Full initial model verification receipt missing")
    validate_approval(json.loads(read_bound(document["approval"], root)), permit["preparation_sha256"],
                      document["bindings"]["sequencing_amendment"]["sha256"])
    attestation = json.loads(read_bound(document["readiness_attestation"], root))
    validate_attestation(attestation, permit["preparation_sha256"])
    host = host_environment()
    require(host == attestation["host_environment"] and host.get("osmesa_library") and host.get("gpu_inventory"), "Worker host/renderer no longer matches readiness attestation")
    require(verify_live_repository(root) == permit["head"], "Published HEAD changed during execution")
    verify_bound_science(document, root, verify_all_model_payloads=False)
    require(environment_metadata() == {"python": RUNTIME["python"], "packages": RUNTIME["packages"]}
            and shutil.disk_usage(root).free >= RUNTIME["minimum_free_bytes"], "Worker runtime/storage readiness changed")
    model = next(item for item in document["models"] if item["panel"] == cell["panel"] and item["fit_seed"] == cell["fit_seed"])
    path = path_in_root(model["path"], root)
    require(path.stat().st_size == model["bytes"] and sha256(path) == model["sha256"], "Selected checkpoint changed")
    return permit
