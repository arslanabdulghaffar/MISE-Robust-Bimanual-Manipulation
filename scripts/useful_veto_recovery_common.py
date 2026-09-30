"""Versioned operational recovery utilities; no simulator/model imports at module load.

Atomic publication uses a same-filesystem exclusive hard link, not os.replace:
the latter could overwrite a surviving artifact. Pickles are diagnostic only.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = ROOT / "artifacts/research/reviewer_useful_veto_recovery_v1"
OLD_NAMESPACE = ROOT / "artifacts/research/reviewer_useful_veto_v1"
PROTOCOL = ROOT / "eval/research/useful_veto_protocol_final.yaml"
PROTOCOL_SHA = "71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f"
STUDY_SEEDS = tuple(range(11025, 11051))
COMMISSIONING_SEEDS = tuple(range(99101, 99111))
CONDITIONS = ("equal_duration_sham", "physical_disturbance")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def relative(path):
    return Path(path).resolve().relative_to(ROOT.resolve()).as_posix()


def repository_path(name):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts, "Noncanonical evidence path")
    result = (ROOT / path).resolve()
    require(result.is_relative_to(ROOT.resolve()), "Evidence path escaped repository")
    return result


def sha256(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fsync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def atomic_write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fsync_directory(path.parent.parent)
    require(not path.exists() and not path.is_symlink(), f"Refusing overwrite: {path}")
    payload = value if isinstance(value, bytes) else json_bytes(value) + b"\n"
    fd, name = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        # Atomic no-replace publication; a competing writer raises FileExistsError.
        os.link(temporary, path)
        fsync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)
        fsync_directory(path.parent)
    return {"path": relative(path), "sha256": sha256(path)}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}).decode().strip()


def native_verify(image):
    from PIL import Image
    path = repository_path(image["path"])
    require(sha256(path) == image["sha256"], "Native PNG file hash mismatch")
    with Image.open(path) as frame:
        require(frame.mode == "RGB" and frame.size == (256, 256), "Native image format changed")
        require(hashlib.sha256(frame.tobytes()).hexdigest() == image["pixel_sha256"],
                "Native pixel hash mismatch")
    require(image["dimensions"] == [256, 256], "Native dimensions metadata changed")


def verify_bindings(bindings):
    for name, expected in sorted(bindings.items()):
        require(sha256(repository_path(name)) == expected, f"Frozen file changed: {name}")


def verify_no_predictions():
    for namespace in (OLD_NAMESPACE, NAMESPACE):
        require(not (namespace / "inference").exists(), "Study inference already exists")
    for name in ("useful_veto_study.json", "useful_veto_analysis.json", "useful_veto_uncertainty.json"):
        require(not (ROOT / "artifacts/research" / name).exists(), "Study results already exist")


def validate_authority(amendment_path, protocol_path, *, mode, seed, acknowledged):
    import yaml
    require(acknowledged is True, "Explicit recovery acknowledgement required")
    require(mode in {"commissioning", "study"}, "Unknown recovery mode")
    require(type(seed) is int and seed in (COMMISSIONING_SEEDS if mode == "commissioning" else STUDY_SEEDS),
            "Seed not authorized for this recovery mode")
    path = Path(amendment_path).resolve()
    relative(path)
    document = yaml.safe_load(path.read_text())
    require(document["schema_version"] == "mise.useful-veto.operational-recovery.v1", "Wrong authority schema")
    require(document["operational_only"] is True and document["no_replay"] is True,
            "Scientific amendment or replay is not authorized")
    require(document["mode"] == mode, "Authority does not permit this execution mode")
    require(document["source_seeds"] == list(COMMISSIONING_SEEDS if mode == "commissioning" else STUDY_SEEDS),
            "Recovery seed reservation changed")
    require(Path(protocol_path).resolve() == PROTOCOL and sha256(PROTOCOL) == PROTOCOL_SHA,
            "Original frozen protocol changed")
    require(document["original_protocol"]["sha256"] == PROTOCOL_SHA, "Amendment protocol binding changed")
    require(document["output_namespace"] == relative(NAMESPACE), "Unexpected recovery namespace")
    frozen = yaml.safe_load(PROTOCOL.read_text())
    verify_bindings(frozen["source_sha256"])
    verify_bindings(frozen["asset_sha256"])
    verify_bindings({entry["checkpoint_path"]: entry["checkpoint_sha256"]
                     for entry in frozen.get("model_registry", {}).values() if "checkpoint_path" in entry})
    verify_bindings(document["implementation_sha256"])
    verify_bindings(document["preserved_evidence_sha256"])
    preservation = repository_path(document["preservation_manifest"]["path"])
    require(sha256(preservation) == document["preservation_manifest"]["sha256"], "Preservation inventory changed")
    preserved = json.loads(preservation.read_text())
    verify_bindings(preserved["files"])
    actual_old = {relative(item) for item in OLD_NAMESPACE.rglob("*") if item.is_file()}
    require(actual_old == set(preserved["files"]), "Original interrupted collection file set changed")
    verify_no_predictions()
    head = git("rev-parse", "HEAD")
    if mode == "study":
        require(document["status"] == "COMMISSIONED_READY_FOR_NO_RERUN_STUDY", "Commissioning not sealed")
        require(git("ls-remote", "--exit-code", "research", "refs/heads/main").split() == [head, "refs/heads/main"],
                "Recovery HEAD must equal live private research/main")
        bound_paths = [relative(path), relative(preservation), *document["implementation_sha256"], *document["preserved_evidence_sha256"]]
        for name in bound_paths:
            committed = subprocess.check_output(["git", "show", f"{head}:{name}"], cwd=ROOT)
            require(hashlib.sha256(committed).hexdigest() == sha256(repository_path(name)),
                    f"Recovery binding is not committed: {name}")
        verification = repository_path(document["commissioning_verification"]["path"])
        require(sha256(verification) == document["commissioning_verification"]["sha256"], "Commissioning report changed")
        require(json.loads(verification.read_text())["passed"] is True, "Commissioning failed")
    else:
        require(document["status"] == "AUTHORIZED_OPERATIONAL_COMMISSIONING_ONLY", "Wrong commissioning status")
    return {"document": document, "provenance": {"amendment": {"path": relative(path), "sha256": sha256(path)},
        "protocol_sha256": PROTOCOL_SHA, "head": head, "mode": mode, "seed": seed}}


def authorize_worker(amendment_path, protocol_path, *, mode, seed, acknowledged):
    guard = validate_authority(amendment_path, protocol_path, mode=mode, seed=seed, acknowledged=acknowledged)
    directory = NAMESPACE / ("commissioning" if mode == "commissioning" else "physical_states") / f"source_{seed}"
    claim = json.loads((directory / "claim.json").read_text())
    token = os.environ.get("MISE_RECOVERY_WORKER_TOKEN", "")
    require(token and hashlib.sha256(token.encode()).hexdigest() == claim["worker_token_sha256"], "Invalid parent claim token")
    require(claim["parent_pid"] == os.getppid() and claim["seed"] == seed and claim["mode"] == mode,
            "Worker is not the claimed parent's fresh child")
    require(claim["authority"] == guard["provenance"]["amendment"], "Worker authority differs from claimed authority")
    require(not (directory / "worker_started.json").exists(), "This source worker already started; replay prohibited")
    if mode == "study":
        from useful_veto_study_harness import authorize_study
        guard["study_authorization"] = authorize_study(PROTOCOL, acknowledged=True)
    return guard


def candidate_verify(directory, seed):
    directory = Path(directory).resolve()
    candidate = directory / "candidate_manifest.json"
    document = json.loads(candidate.read_text())
    require(document["seed"] == seed and document["model_inference_calls"] == 0, "Candidate identity/inference violation")
    files = document["files"]
    actual = {relative(path) for path in directory.rglob("*") if path.is_file()}
    require(actual == set(files) | {relative(candidate)}, "Partial/unregistered candidate files")
    for name, expected in files.items():
        path = repository_path(name)
        require(path.is_relative_to(directory) and not path.is_symlink(), "Candidate file escaped source directory")
        require(sha256(path) == expected, f"Candidate child hash mismatch: {name}")
    rows = []
    for boundary in (3, 5):
        for assignment in CONDITIONS:
            state_path = directory / f"seed_{seed}_boundary_{boundary}_{assignment}_state.json"
            row = json.loads(state_path.read_text())
            require((row["seed"], row["boundary"], row["assignment"]) == (seed, boundary, assignment), "State identity changed")
            require(row["generation_status"] in {"generated", "boundary_unreached"}, "Failed state presented as complete")
            if row["generation_status"] == "generated":
                require(hashlib.sha256(json_bytes(row["state_at_authorization"])).hexdigest() == row["state_sha256"], "State digest mismatch")
                native_verify(row["native_rgb"])
                native_verify(row["source_native_rgb"])
                continuation = json.loads((directory / f"seed_{seed}_boundary_{boundary}_{assignment}_continuation.json").read_text())
                require(continuation["status"] == "observed" and continuation["used_for_validity_label"] is False,
                        "Missing/invalid continuation presented as complete")
            rows.append(row)
    require(len(rows) == 4, "Each completed source must account for exactly four slots")
    source_path = directory / f"source_{seed}.json"
    source = json.loads(source_path.read_text())
    require(source["seed"] == seed, "Source summary identity mismatch")
    require(document["source_file"] == {"path": relative(source_path), "sha256": sha256(source_path)},
            "Candidate source reference differs from verified source summary")
    by_key = {(row["boundary"], row["assignment"]): row for row in document["records"]}
    require(len(by_key) == 4 and len(document["records"]) == 4, "Candidate record population mismatch")
    boundaries = {row["boundary"]: row for row in source["boundaries"]}
    for row in rows:
        path = directory / f"seed_{seed}_boundary_{row['boundary']}_{row['assignment']}_state.json"
        expected = {**row, "sealed_state": {"path": relative(path), "sha256": sha256(path)}}
        if row["generation_status"] == "generated":
            continuation_path = directory / f"seed_{seed}_boundary_{row['boundary']}_{row['assignment']}_continuation.json"
            expected["schedule_only_continuation"] = json.loads(continuation_path.read_text())
            original = boundaries[row["boundary"]]
            require(row["source_state"] == original["state"] and row["source_predicates"] == original["predicates"]
                    and row["source_native_rgb"] == original["native_rgb"], "Source/branch provenance mismatch")
            snapshot = original["diagnostic_snapshot"]
            require(snapshot["sha256"] == row["source_snapshot_sha256"] == original["snapshot_sha256"],
                    "Diagnostic snapshot binding mismatch")
            require(sha256(repository_path(snapshot["path"])) == snapshot["sha256"]
                    and repository_path(snapshot["path"]).stat().st_size == snapshot["bytes"],
                    "Durable diagnostic snapshot changed")
        require(by_key[(row["boundary"], row["assignment"])] == expected, "Candidate/child state or continuation discrepancy")
    return document
