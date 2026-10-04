"""Fail-closed Experiment-D authority and append-only publication primitives.

No model or simulator imports. Commissioning is a distinct, bounded authority,
never a switch which enables the scientific assignments.
"""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = "0fe3dedf446e3175a6bf484730be5427989383be"
COMMISSION_ROOT = ROOT / "artifacts/research/reviewer_round2_d_commissioning_v1"
SCIENTIFIC_RANGES = set(range(14001, 14201)) | set(range(15001, 15051))
FLAGS = {"collection": "study_collection_authorized", "training": "training_authorized",
         "inference": "model_inference_authorized", "closed_loop": "execution_authorized",
         "analysis": "scientific_analysis_authorized"}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def repo_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / path
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT) or ".." in path.parts:
        raise PermissionError("Path must be within this repository without traversal")
    return resolved


def write_new(path, value):
    """Exclusive, fsynced publication; never overwrite a prior artifact."""
    path = repo_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = value if isinstance(value, bytes) else (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    descriptor = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return {"path": str(path.relative_to(ROOT)), "sha256": sha256(path), "bytes": len(raw)}


def verify_hashes(hashes):
    if not isinstance(hashes, dict) or not hashes:
        raise PermissionError("Nonempty source/hash binding required")
    for name, expected in hashes.items():
        if sha256(repo_path(name)) != expected:
            raise PermissionError(f"Bound bytes changed: {name}")


def canonical_worker_output(mode, kind, seed, *, panel=None, fit_seed=None, contrast=None):
    if kind == "collection":
        root = COMMISSION_ROOT / "collection" if mode == "commissioning" else ROOT / "data/reviewer_round2_experiment_d_v1/sources"
        return root / f"source_{seed}"
    if kind == "d2":
        root = COMMISSION_ROOT / "d2" if mode == "commissioning" else ROOT / "artifacts/research/reviewer_round2_experiment_d_v1/d2"
        return root / f"seed_{seed}_{panel}_fit_{fit_seed}_contrast_{str(float(contrast)).replace('.', 'p')}"
    raise ValueError("Unknown worker kind")


def verify_claim(directory, expected):
    claim = json.loads((Path(directory) / "claim.json").read_text())
    if any(claim.get(k) != v for k, v in expected.items()):
        raise PermissionError("Parent claim does not match this worker's identity/authority")
    return claim


def verify_completion(directory, expected, kind):
    """Parent-only validation after process reaping, not marker-exists trust."""
    directory = Path(directory)
    verify_claim(directory, expected)
    completion = json.loads((directory / "completion.json").read_text())
    if completion.get("status") != "COMPLETE" or completion.get("environment_closed") is not True:
        raise RuntimeError("Completion lacks successful environment cleanup")
    if any(completion.get(k) != v for k, v in expected.items()):
        raise RuntimeError("Completion identity/authority differs from claim")
    descriptor = completion["records" if kind == "collection" else "episode"]
    path = repo_path(descriptor["path"])
    if path.parent != directory or sha256(path) != descriptor["sha256"]:
        raise RuntimeError("Completed result path/hash mismatch")
    result = json.loads(path.read_text())
    if result.get("purpose") != expected["purpose"] or result.get("protocol_sha256") != expected["protocol_sha256"]:
        raise RuntimeError("Result purpose/protocol mismatch")
    if kind == "collection":
        if result.get("source_seed") != expected["seed"] or result.get("environment_close_completed_before_publication") is not True:
            raise RuntimeError("Source result identity/cleanup mismatch")
        rows = result["records"]
        if len(rows) != 4 or {(r["boundary"], r["assignment"]) for r in rows} != {(b,a) for b in (3,5) for a in ("sham","disturbance")}:
            raise RuntimeError("Result does not account every assigned branch")
        if any(r.get("source_seed") != expected["seed"] for r in rows):
            raise RuntimeError("Result mixes source identities")
    else:
        if any(result.get(k) != expected[k] for k in ("seed", "panel", "fit_seed", "contrast")):
            raise RuntimeError("D2 result cell mismatch")
        if result.get("environment_closed_before_publication") is not True:
            raise RuntimeError("D2 cleanup not validated")
    return {"completion_sha256": sha256(directory / "completion.json"), "result": descriptor}


def verify_model_selection_seal(document):
    """Future test-access barrier. No model is loaded and no metric is computed."""
    descriptor = document.get("model_selection_registry")
    if not isinstance(descriptor, dict) or descriptor.get("path") != "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json":
        raise PermissionError("All 25 selected fits must be sealed before final-test access")
    path = repo_path(descriptor["path"])
    raw = path.read_bytes()
    if subprocess.check_output(["git", "show", f"HEAD:{descriptor['path']}"], cwd=ROOT) != raw:
        raise PermissionError("Model selection seal must be committed unchanged before test access")
    registry = json.loads(raw)
    from mise.learning.reviewer_round2_d_models import validate_model_registry
    validate_model_registry(registry)
    for row in registry["models"]:
        if sha256(repo_path(row["checkpoint_path"])) != row["checkpoint_sha256"]:
            raise PermissionError("Selected checkpoint differs from committed seal")
        if sha256(repo_path(row["training_provenance_path"])) != row["training_provenance_sha256"]:
            raise PermissionError("Training provenance differs from committed selection seal")


def authorize(operation, *, mode, protocol, output, seed=None, population=None):
    if operation not in FLAGS or mode not in ("commissioning", "scientific"):
        raise PermissionError("Unknown authority request")
    path, destination = repo_path(protocol), repo_path(output)
    document = yaml.safe_load(path.read_text())
    if not isinstance(document, dict):
        raise PermissionError("An explicit protocol is required")
    if mode == "commissioning":
        if (document.get("purpose") != "NON_STUDY_COMMISSIONING"
                or document.get("commissioning_authorized") is not True
                or operation not in document.get("allowed_operations", [])):
            raise PermissionError("Separate non-study commissioning authority required")
        if any(document.get(flag) is not False for flag in set(FLAGS.values()) | {"execution_authorized"}):
            raise PermissionError("Commissioning may not enable scientific flags")
        if not destination.is_relative_to(COMMISSION_ROOT) or destination == COMMISSION_ROOT:
            raise PermissionError("Commissioning output must use its isolated namespace")
        groups = document.get("commissioning_seeds", {})
        all_seeds = {s for ids in groups.values() for s in ids}
        if not all_seeds or all_seeds & SCIENTIFIC_RANGES:
            raise PermissionError("Commissioning seed registry overlaps scientific capacity")
        if seed is not None:
            group = "collection" if operation == "collection" else "d2" if operation == "closed_loop" else "synthetic"
            if type(seed) is not int or seed not in groups.get(group, []):
                raise PermissionError("Identity outside the explicit commissioning allocation")
    else:
        if document.get("status") != "FROZEN_AUTHORIZED_FOR_SCIENTIFIC_EXECUTION":
            raise PermissionError("Scientific execution is not authorized by a preparation/review protocol")
        if document.get("execution_authorized") is not True or document.get(FLAGS[operation]) is not True:
            raise PermissionError("Scientific operation authorization is false")
        if destination.is_relative_to(COMMISSION_ROOT):
            raise PermissionError("Scientific output cannot enter commissioning evidence")
        outputs = document.get("scientific_output_roots", {})
        roots = [repo_path(p) for p in outputs.values()]
        if not roots or not any(destination.is_relative_to(p) and destination != p for p in roots):
            raise PermissionError("Unregistered scientific output namespace")
        if seed is not None:
            pop = document["population"][population or ("d2" if operation == "closed_loop" else "d1")]
            seeds = pop.get("environment_seeds", sum(pop.get("splits", {}).values(), []))
            if type(seed) is not int or seed not in seeds:
                raise PermissionError("Seed outside assigned scientific population")
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        rel = str(path.relative_to(ROOT))
        if subprocess.check_output(["git", "show", f"{head}:{rel}"], cwd=ROOT) != path.read_bytes():
            raise PermissionError("Scientific authority must be committed unchanged")
        remote = subprocess.check_output(["git", "ls-remote", "research", "refs/heads/main"], cwd=ROOT, text=True).split()
        if remote != [head, "refs/heads/main"]:
            raise PermissionError("Scientific authority HEAD must match live research/main")
        if operation in ("inference", "closed_loop") or (operation == "collection" and seed is not None and 14131 <= seed <= 14180):
            verify_model_selection_seal(document)
    verify_hashes(document.get("source_sha256"))
    if document.get("asset_sha256"):
        verify_hashes(document["asset_sha256"])
    for package, expected in document.get("versions", {}).items():
        if importlib.metadata.version(package) != expected:
            raise PermissionError(f"Frozen library version changed: {package}")
    audit = document.get("seed_audit")
    if not audit or sha256(repo_path(audit["path"])) != audit["sha256"]:
        raise PermissionError("Seed-audit binding missing or changed")
    return {"document": document, "protocol": str(path.relative_to(ROOT)),
            "protocol_sha256": sha256(path), "mode": mode,
            "purpose": "NON_STUDY_COMMISSIONING" if mode == "commissioning" else "SCIENTIFIC",
            "operation": operation, "output": str(destination.relative_to(ROOT)),
            "seed": seed, "population": population}
