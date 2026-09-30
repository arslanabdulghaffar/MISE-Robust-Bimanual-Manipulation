"""Study-seed adapter around the immutable useful-veto commissioning harness.

Construction requires a committed, pushed execution protocol. The inherited
controller, evaluator, stepping, outcome and serialization science is unchanged.
Snapshots are trusted local pickle bytes, never untrusted external input.
"""
from __future__ import annotations

from dataclasses import dataclass
import gzip
import hashlib
import io
import os
from pathlib import Path
import re
import subprocess

import useful_veto_harness as frozen

ROOT = Path(__file__).resolve().parents[1]
STUDY_SEEDS = tuple(range(11001, 11051))


@dataclass(frozen=True)
class StudyAuthorization:
    protocol_path: str
    protocol_sha256: str
    freeze_commit: str
    research_main_at_authorization: str
    source_seeds: tuple[int, ...]
    source_sha256: tuple[tuple[str, str], ...]
    asset_sha256: tuple[tuple[str, str], ...]
    submodules: tuple[tuple[str, str], ...]


def _sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def _repository_path(relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError("Source paths must be nonempty repository-relative strings")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
        raise ValueError("Source paths must be canonical repository-relative paths")
    resolved = (ROOT / path).resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ValueError("Source path escaped the repository")
    return resolved


def _read_protocol(protocol_path):
    import yaml
    path = Path(protocol_path).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError("Study protocol must reside inside the repository")
    raw = path.read_bytes()
    document = yaml.safe_load(raw)
    if not isinstance(document, dict):
        raise PermissionError("An explicit execution-ready study protocol is required")
    if document.get("schema_version") != "mise.research.useful-veto.v1":
        raise ValueError("Unexpected useful-veto protocol schema")
    if document.get("status") != "FROZEN_READY_FOR_EXECUTION" or document.get("execution_authorized") is not True:
        raise PermissionError("Study execution is not frozen and authorized")
    seeds = document.get("source_seeds")
    if not isinstance(seeds, list) or any(type(seed) is not int for seed in seeds) or tuple(seeds) != STUDY_SEEDS:
        raise ValueError("Study source_seeds must be exactly the ordered block 11001–11050")
    sources = document.get("source_sha256")
    if not isinstance(sources, dict) or not sources:
        raise ValueError("A nonempty frozen source/configuration/scene fingerprint is required")
    for relative, expected in sources.items():
        _repository_path(relative)
        if not isinstance(expected, str) or re.fullmatch(r"[0-9a-f]{64}", expected) is None:
            raise ValueError("Every source fingerprint must be a lowercase SHA-256")
    assets = document.get("asset_sha256")
    submodules = document.get("submodules")
    if not isinstance(assets, dict) or not assets:
        raise ValueError("A nonempty frozen submodule asset fingerprint is required")
    if not isinstance(submodules, dict) or not submodules:
        raise ValueError("Registered submodule commits are required for the frozen assets")
    for relative, entry in submodules.items():
        _repository_path(relative)
        if (not isinstance(entry, dict) or set(entry) != {"commit"}
                or not isinstance(entry["commit"], str)
                or re.fullmatch(r"[0-9a-f]{40}", entry["commit"]) is None):
            raise ValueError("Every submodule must bind exactly one lowercase 40-hex commit")
    for relative, expected in assets.items():
        _repository_path(relative)
        if not isinstance(expected, str) or re.fullmatch(r"[0-9a-f]{64}", expected) is None:
            raise ValueError("Every asset fingerprint must be a lowercase SHA-256")
        if sum(relative.startswith(module + "/") for module in submodules) != 1:
            raise ValueError("Every frozen asset must belong to exactly one registered submodule")
    if any(not any(asset.startswith(module + "/") for asset in assets) for module in submodules):
        raise ValueError("Every registered submodule must have a bound asset")
    return path, raw, document


def _git(*arguments):
    # No fetch, index refresh, commit, or remote write. Disable optional locks.
    return subprocess.check_output(["git", *arguments], cwd=ROOT,
                                   env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})


def authorize_study(protocol_path, *, acknowledged=False):
    """Verify a pushed freeze once, without constructing any environment.

    Each declared source must match both its current bytes and the freeze tree.
    This function performs the only remote query. Later construction/restoration
    rechecks the protocol bytes and seed, not the changing remote branch tip.
    """
    if acknowledged is not True:
        raise PermissionError("Explicit authorized-study acknowledgement is required")
    path, raw, document = _read_protocol(protocol_path)
    head = _git("rev-parse", "HEAD").decode().strip()
    if re.fullmatch(r"[0-9a-f]{40}", head) is None:
        raise RuntimeError("Unexpected local Git HEAD")
    relative = path.relative_to(ROOT.resolve()).as_posix()
    if _git("show", f"{head}:{relative}") != raw:
        raise PermissionError("Study protocol bytes are not committed unchanged at HEAD")
    for source, expected in sorted(document["source_sha256"].items()):
        if _sha256(_repository_path(source).read_bytes()) != expected:
            raise ValueError(f"Frozen working-tree source mismatch: {source}")
        if _sha256(_git("show", f"{head}:{source}")) != expected:
            raise PermissionError(f"Frozen source is not committed unchanged at HEAD: {source}")
    for module, entry in sorted(document["submodules"].items()):
        commit = entry["commit"]
        expected_link = f"160000 commit {commit}\t{module}\0".encode()
        if _git("ls-tree", "-z", head, "--", module) != expected_link:
            raise PermissionError(f"Frozen parent tree does not bind the registered submodule commit: {module}")
        module_path = str(_repository_path(module))
        if _git("-C", module_path, "rev-parse", "HEAD").decode().strip() != commit:
            raise PermissionError(f"Actual submodule HEAD differs from its registered commit: {module}")
        for asset, expected in sorted(document["asset_sha256"].items()):
            if not asset.startswith(module + "/"):
                continue
            if _sha256(_repository_path(asset).read_bytes()) != expected:
                raise ValueError(f"Frozen working-tree asset mismatch: {asset}")
            inside = asset[len(module) + 1:]
            if _sha256(_git("-C", module_path, "show", f"{commit}:{inside}")) != expected:
                raise PermissionError(f"Frozen asset differs from its registered submodule blob: {asset}")
    lines = _git("ls-remote", "--exit-code", "research", "refs/heads/main").decode().splitlines()
    if len(lines) != 1 or lines[0].split() != [head, "refs/heads/main"]:
        raise PermissionError("Local freeze HEAD must equal live private research/main before study execution")
    if _git("rev-parse", "HEAD").decode().strip() != head or path.read_bytes() != raw:
        raise PermissionError("Local freeze changed while authorizing the study")
    authorization = StudyAuthorization(
        str(path), _sha256(raw), head, head, STUDY_SEEDS,
        tuple(sorted(document["source_sha256"].items())),
        tuple(sorted(document["asset_sha256"].items())),
        tuple(sorted((module, entry["commit"]) for module, entry in document["submodules"].items())))
    revalidate_study(authorization)
    return authorization


def revalidate_study(authorization, *, seed=None):
    """Recheck immutable protocol identity/scope before construction or restore."""
    if type(authorization) is not StudyAuthorization:
        raise PermissionError("A verified StudyAuthorization is required")
    path, raw, document = _read_protocol(authorization.protocol_path)
    if str(path) != authorization.protocol_path or _sha256(raw) != authorization.protocol_sha256:
        raise PermissionError("Authorized study protocol bytes changed")
    if authorization.source_seeds != STUDY_SEEDS or tuple(document["source_seeds"]) != authorization.source_seeds:
        raise PermissionError("Authorized study seed block changed")
    if tuple(sorted(document["source_sha256"].items())) != authorization.source_sha256:
        raise PermissionError("Authorized source fingerprint changed")
    if tuple(sorted(document["asset_sha256"].items())) != authorization.asset_sha256:
        raise PermissionError("Authorized asset fingerprint changed")
    if tuple(sorted((module, entry["commit"]) for module, entry in document["submodules"].items())) != authorization.submodules:
        raise PermissionError("Authorized submodule commit fingerprint changed")
    if authorization.freeze_commit != authorization.research_main_at_authorization or re.fullmatch(r"[0-9a-f]{40}", authorization.freeze_commit) is None:
        raise PermissionError("Study authorization lacks a matched local/remote freeze identity")
    if seed is not None and (type(seed) is not int or seed not in STUDY_SEEDS):
        raise ValueError("Only authorized study seeds 11001–11050 are permitted")


class StudySession(frozen.Session):
    # Do not call the commissioning constructor with a temporary seed or mutate
    # its module-level allowlist. Only this constructor's seed/episode ID differ.
    def __init__(self, seed, *, authorization, pause_targets=()):
        revalidate_study(authorization, seed=seed)
        if seed is None:
            raise ValueError("A concrete authorized study seed is required")
        if not set(pause_targets) <= set(frozen.BOUNDARIES):
            raise ValueError("Only study boundaries 3 and 5 may pause")
        self.seed, self.control_steps = seed, 0
        self.env = frozen.create_full_env(seed, scene_path=frozen.SCENE)
        self.evaluator = frozen.FullTaskEvaluator(self.env)
        self.controller = frozen.FullTaskController(
            self.env, frozen.RuleBasedPlanner().plan("Set the table."), recovery_mode="adaptive",
            memory_write=False, episode_id=f"useful-veto-study-{seed}",
            step_authorizer=self.authorize)
        self.pause_targets = set(pause_targets)
        self.paused_boundary = None
        self.boundaries = []
        self.trace = []
        self.direct_write_violations = []
        self.object_addresses = []
        for name in ("plate", "mug", "fork", "spoon"):
            address = int(self.env.model.joint(f"{name}_free").qposadr[0])
            self.object_addresses.extend(range(address, address + 7))


def restore_study(payload, expected_sha256, *, authorization):
    """Restore trusted study bytes with all frozen RNG/version/alias checks.

    No forward dynamics, rendering, evaluator update, constructor, state reset,
    reseeding, or physics step occurs here. Preserve the existing contact state.
    """
    revalidate_study(authorization)
    if frozen.digest(payload) != expected_sha256:
        raise ValueError("Snapshot hash mismatch; refusing to deserialize")
    saved = frozen._StateUnpickler(io.BytesIO(gzip.decompress(payload))).load()
    if saved["schema"] != "mise.useful-veto.complete-state.v1" or saved["mujoco"] != frozen.mujoco.__version__:
        raise ValueError("Snapshot implementation/version mismatch")
    session = saved["session"]
    if type(session) is not StudySession:
        raise ValueError("Expected a saved StudySession, not a reseeded commissioning session")
    revalidate_study(authorization, seed=session.seed)
    if session.seed is None:
        raise ValueError("Restored study seed is missing")
    frozen.random.setstate(saved["python_rng"])
    frozen.np.random.set_state(saved["numpy_rng"])
    if session.controller.env is not session.env or session.evaluator.evaluator.model is not session.env.model:
        raise RuntimeError("Restored model/environment aliases are not preserved")
    if session.controller._motion.env is not session.env or session.env.randomizer.model is not session.env.model:
        raise RuntimeError("Restored motion/randomizer aliases are not preserved")
    if any(ik.model is not session.env.model for ik in session.controller._motion.ik.values()):
        raise RuntimeError("Restored IK model alias is not preserved")
    if session.controller._step_authorizer.__self__ is not session:
        raise RuntimeError("Restored authorizer is bound to the wrong session")
    # Intentionally no mj_forward: retain exact saved solver/contact outputs.
    return session
