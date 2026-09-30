"""Operational routing only: invoke the unchanged frozen inference loop after recovery.

Before importing the original inference module, verify the combined physical and
observability seals, all declared input bytes/pixels, committed code/data, and a
matching live private research/main. Only three globals are temporarily routed:
NAMESPACE, verify_physical_seal, and normalize_records. Checkpoints, registry,
authorization, numerical gates, model calls, controls, and prediction loop remain
the original implementation. No retries or overwrite are introduced.

Only explicitly declared local diagnostic .snapshot.pkl.gz payloads may remain
outside Git. Their bytes/size and adjacent committed diagnostic metadata are
still mandatory; they are never deserialized or used to replay a source.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import importlib
import json
from pathlib import Path
import subprocess

import analyze_useful_veto_study as analysis
import useful_veto_recovery_accounting as accounting
from analyze_useful_veto_recovery import physical_projection


ROOT = Path(__file__).resolve().parents[1]
RECOVERY_RELATIVE = Path("artifacts/research/reviewer_useful_veto_recovery_v1")
ORIGINAL_RELATIVE = Path("artifacts/research/reviewer_useful_veto_v1")
PROTOCOL_RELATIVE = Path("eval/research/useful_veto_protocol_final.yaml")
AMENDMENT_RELATIVE = Path("eval/research/useful_veto_execution_recovery_amendment_v1.yaml")
PROTOCOL_SHA = "71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f"
IMPLEMENTATION_PATHS = (
    "scripts/infer_useful_veto_recovered_study.py",
    "scripts/useful_veto_recovery_accounting.py",
    "scripts/analyze_useful_veto_recovery.py",
    "scripts/infer_useful_veto_study.py",
    "scripts/analyze_useful_veto_study.py",
    "scripts/useful_veto_analysis.py",
)
AMENDMENT_REQUIRED_IMPLEMENTATIONS = (
    "scripts/infer_useful_veto_recovered_study.py",
    "scripts/useful_veto_recovery_accounting.py",
    "scripts/analyze_useful_veto_recovery.py",
    "scripts/useful_veto_recovery_common.py",
    "scripts/finish_useful_veto_recovery_analysis.py",
)


@dataclass(frozen=True)
class RecoveryInputs:
    root: Path
    namespace: Path
    protocol: Path
    seal_path: Path
    study: dict
    blind: dict
    references: dict
    verified_commit: str


def _sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def _read(path):
    value = json.loads(path.read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Non-finite JSON {value}")))
    if not isinstance(value, dict):
        raise RuntimeError("A sealed JSON object is required")
    return value


def _safe(root: Path, relative: str) -> Path:
    accounting.artifact_reference({"path": relative, "sha256": "0" * 64})
    path = root / relative
    if path.resolve() != path or not path.is_file():
        raise RuntimeError("Missing, symlinked, or noncanonical sealed artifact")
    return path


def _check_reference(root, reference):
    relative, expected = accounting.artifact_reference(reference)
    path = _safe(root, relative)
    if _sha(path) != expected:
        raise RuntimeError(f"Sealed artifact changed: {relative}")
    return path


def _git(root, *args):
    result = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout


def _verify_committed_and_pushed(root, references):
    """Read-only Git checks. Hash worktree bytes once against committed blob IDs."""
    head = _git(root, "rev-parse", "HEAD").decode().strip()
    if len(head) != 40 or any(c not in "0123456789abcdef" for c in head):
        raise RuntimeError("Expected full committed Git identity")
    raw = _git(root, "ls-tree", "-rz", "HEAD", "--", *sorted(references))
    entries = {}
    for line in raw.split(b"\0"):
        if not line:
            continue
        meta, name = line.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise RuntimeError("Inference inputs must be committed regular files")
        entries[name.decode()] = oid
    if set(entries) != set(references):
        raise RuntimeError("All seals, data and adapter dependencies must be committed before inference")
    for relative, expected_sha in references.items():
        path = _safe(root, relative)
        before = path.stat()
        git_hash = hashlib.sha1(b"blob " + str(before.st_size).encode() + b"\0")
        sha = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                git_hash.update(chunk)
                sha.update(chunk)
        after = path.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
            raise RuntimeError("Artifact changed during committed-byte validation")
        if git_hash.hexdigest() != entries[relative] or sha.hexdigest() != expected_sha:
            raise RuntimeError(f"Input is not committed unchanged at HEAD: {relative}")
    remote = _git(root, "ls-remote", "--exit-code", "research", "refs/heads/main").decode().splitlines()
    if len(remote) != 1 or remote[0].split() != [head, "refs/heads/main"]:
        raise RuntimeError("Recovered collection HEAD must equal live private research/main")
    if _git(root, "rev-parse", "HEAD").decode().strip() != head:
        raise RuntimeError("HEAD changed during recovery input authorization")
    return head


def _local_diagnostic_payloads(root, seal):
    """Narrow declared exception, never a blanket suffix/untracked-file waiver."""
    declared = seal.get("local_only_diagnostic_payloads", [])
    if not isinstance(declared, list):
        raise RuntimeError("Local-only payload declaration must be a list")
    files = seal["files"]
    excluded = set()
    prefix = RECOVERY_RELATIVE / "physical_states"
    for entry in declared:
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256", "bytes"}:
            raise RuntimeError("Local-only diagnostic declaration must bind path, sha256 and bytes")
        relative, expected = accounting.artifact_reference(entry)
        path = Path(relative)
        if not path.is_relative_to(prefix):
            raise RuntimeError("Only resumed study source diagnostics may remain local-only")
        parts = path.relative_to(prefix).parts
        allowed_sources = {f"source_{seed}" for seed in accounting.RESUMED_SOURCES}
        allowed_names = {f"source_boundary_{boundary}.snapshot.pkl.gz" for boundary in accounting.BOUNDARIES}
        if len(parts) != 2 or parts[0] not in allowed_sources or parts[1] not in allowed_names or relative in excluded:
            raise RuntimeError("Unapproved or duplicate local-only diagnostic payload")
        if files.get(relative) != expected or type(entry["bytes"]) is not int or entry["bytes"] < 1:
            raise RuntimeError("Local-only payload does not match sealed inventory/size")
        payload = _check_reference(root, entry)
        if payload.stat().st_size != entry["bytes"]:
            raise RuntimeError("Local-only diagnostic payload byte count changed")
        metadata_relative = relative.removesuffix(".pkl.gz") + ".json"
        if metadata_relative not in files:
            raise RuntimeError("Local-only diagnostic payload lacks independently sealed metadata")
        metadata = _read(_check_reference(root, {"path": metadata_relative, "sha256": files[metadata_relative]}))
        if (any(metadata.get(key) != entry[key] for key in ("path", "sha256", "bytes"))
                or metadata.get("purpose") != "diagnostic_provenance_only"
                or metadata.get("durable_before_branches") is not True
                or metadata.get("replay_authorized") is not False
                or metadata.get("payload_git_archival") is not False):
            raise RuntimeError("Diagnostic metadata changed or authorizes replay/incorrect archival")
        excluded.add(relative)
    payload_paths = {relative for relative in files if relative.endswith(".snapshot.pkl.gz")}
    if payload_paths != excluded:
        raise RuntimeError("Every diagnostic payload needs its exact prospective local-only declaration")
    return excluded


def normalize_recovered_records(study, annotations, predictions, manifest, *, expected_sources=analysis.STUDY_SOURCES):
    """Validation projection only: explicit technical slots are not physical labels."""
    physical, technical, audit = physical_projection(study, expected_sources=expected_sources)
    design, records, normalization = analysis.normalize_records(physical, annotations, predictions, manifest,
        expected_sources=expected_sources)
    missing = analysis.frozen.accounting(records, design)["missing_record_keys"]
    if sorted(missing) != sorted([list(accounting.slot_key(row)) for row in technical]):
        raise RuntimeError("Physical projection does not preserve explicit technical missingness")
    normalization["recovery_assigned_population"] = audit
    normalization["technical_missing_slots_not_physically_normalized"] = len(technical)
    return design, records, normalization


def verify_recovered_inputs(root: Path, protocol: Path) -> RecoveryInputs:
    """No inference-module/model import until this complete read-only gate passes."""
    import yaml
    root, protocol = root.resolve(), protocol.resolve()
    if protocol != root / PROTOCOL_RELATIVE:
        raise RuntimeError("Only the original frozen protocol is authorized")
    namespace = root / RECOVERY_RELATIVE
    if ((namespace / "inference").exists() or (namespace / "analysis_input_manifest.json").exists()
            or (root / ORIGINAL_RELATIVE / "inference").exists()):
        raise FileExistsError("Existing recovered inference output: no implicit retry")
    for output in ("useful_veto_study.json", "useful_veto_analysis.json", "useful_veto_uncertainty.json"):
        if (root / "artifacts/research" / output).exists():
            raise FileExistsError("Frozen canonical final outputs must be new, never overwritten")
    seal_path = namespace / "physical_collection_seal.json"
    observation_path = namespace / "observability_seal.json"
    seal, observed = _read(seal_path), _read(observation_path)
    protocol_sha = _sha(protocol)
    if protocol_sha != PROTOCOL_SHA:
        raise RuntimeError("Original frozen scientific protocol bytes changed")
    amendment_path = root / AMENDMENT_RELATIVE
    amendment = yaml.safe_load(amendment_path.read_text())
    amendment_ref = {"path": str(AMENDMENT_RELATIVE), "sha256": _sha(amendment_path)}
    if (seal.get("amendment") != amendment_ref
            or amendment.get("schema_version") != "mise.useful-veto.operational-recovery.v1"
            or amendment.get("mode") != "study"
            or amendment.get("status") != "COMMISSIONED_READY_FOR_NO_RERUN_STUDY"
            or amendment.get("operational_only") is not True or amendment.get("no_replay") is not True
            or amendment.get("source_seeds") != list(accounting.RESUMED_SOURCES)
            or amendment.get("output_namespace") != str(RECOVERY_RELATIVE)
            or amendment.get("original_protocol") != {"path": str(PROTOCOL_RELATIVE), "sha256": PROTOCOL_SHA}):
        raise RuntimeError("Recovery seal/amendment does not bind the frozen no-rerun operational authorization")
    implementations = amendment.get("implementation_sha256")
    if not isinstance(implementations, dict) or not set(AMENDMENT_REQUIRED_IMPLEMENTATIONS).issubset(implementations):
        raise RuntimeError("Amendment must prospectively bind every required recovery implementation")
    if (seal.get("status") != "sealed_before_model_inference" or seal.get("protocol_sha256") != protocol_sha
            or type(seal.get("source_clusters")) is not int or seal["source_clusters"] != 50
            or type(seal.get("assigned_state_slots")) is not int or seal["assigned_state_slots"] != 200
            or type(seal.get("model_inference_calls")) is not int or seal["model_inference_calls"] != 0):
        raise RuntimeError("Recovery physical seal does not certify the unchanged assigned population and zero inference")
    files = seal.get("files")
    if not isinstance(files, dict) or not files:
        raise RuntimeError("Complete sealed file inventory is required")
    references = {}
    for relative, expected in implementations.items():
        _check_reference(root, {"path": relative, "sha256": expected})
        references[relative] = expected
    for relative, expected in files.items():
        candidate = Path(relative)
        if not any(candidate.is_relative_to(prefix) for prefix in (RECOVERY_RELATIVE, ORIGINAL_RELATIVE)):
            raise RuntimeError("Recovered physical inventory escaped the two collection lineages")
        _check_reference(root, {"path": relative, "sha256": expected})
        references[relative] = expected
    local_only = _local_diagnostic_payloads(root, seal)
    for relative_directory in (ORIGINAL_RELATIVE / "physical_states", RECOVERY_RELATIVE / "physical_states"):
        directory = root / relative_directory
        actual = {str(path.relative_to(root)) for path in directory.rglob("*") if path.is_file()}
        declared = {relative for relative in files if Path(relative).is_relative_to(relative_directory)}
        if actual != declared:
            raise RuntimeError("Physical collection file set differs from the sealed two-lineage inventory")
    for name in ("study", "blind_manifest"):
        reference = seal.get(name, {})
        if files.get(reference.get("path")) != reference.get("sha256"):
            raise RuntimeError("Combined study/blind manifest is not bound in the physical seal")
    study_path = _check_reference(root, seal["study"])
    blind_path = _check_reference(root, seal["blind_manifest"])
    if study_path != namespace / "combined_manifest.json" or blind_path != namespace / "blinded_observability_manifest.json":
        raise RuntimeError("Unexpected recovered manifest routing")
    study, blind = _read(study_path), _read(blind_path)
    physical_projection(study)
    technical = {accounting.slot_key(row) for row in study["records"] if row["generation_status"] == accounting.TECHNICAL_MISSING}
    if not set(accounting.REQUIRED_TECHNICAL_KEYS).issubset(technical):
        raise RuntimeError("Original three source-11024 technical missing slots were changed")
    if (observed.get("status") != "sealed_before_model_inference"
            or observed.get("physical_collection_seal_sha256") != _sha(seal_path)
            or observed.get("protocol_sha256") != protocol_sha):
        raise RuntimeError("Observability seal does not bind this recovered collection/protocol")
    annotation_ref = observed.get("annotations", {})
    if files.get(annotation_ref.get("path")) != annotation_ref.get("sha256"):
        raise RuntimeError("Sealed annotations absent from physical inventory")
    annotations = _read(_check_reference(root, annotation_ref))
    if any(annotations.get(flag) is not False for flag in accounting.VISIBILITY_FLAGS):
        raise RuntimeError("Blinded annotation visibility flags must remain literal false")
    by_id = {row["annotation_id"]: row for row in annotations["records"]}
    images = blind.get("records", [])
    image_ids = [row["annotation_id"] for row in images]
    if len(by_id) != len(annotations["records"]) or len(set(image_ids)) != len(image_ids) or set(by_id) != set(image_ids) or observed.get("annotation_count") != len(by_id):
        raise RuntimeError("Exactly one annotation per available source/matched image is required")
    from PIL import Image
    for row in images:
        image = row["image"]
        if by_id[row["annotation_id"]].get("image") != image or by_id[row["annotation_id"]].get("boundary") != row["boundary"]:
            raise RuntimeError("Annotation/native image provenance changed")
        for field in ("visible_fault_cue", "target_structure_visibility", "image_grounded_rationale", "hidden_predicate_flags", "annotator_type"):
            if field not in by_id[row["annotation_id"]]:
                raise RuntimeError("Missing frozen observability field")
        if files.get(image.get("path")) != image.get("sha256") or image.get("dimensions") != [256, 256]:
            raise RuntimeError("Native image is absent from sealed inventory or changed dimensions")
        image_path = _check_reference(root, image)
        with Image.open(image_path) as source:
            if source.mode != "RGB" or source.size != (256, 256) or hashlib.sha256(source.tobytes()).hexdigest() != image.get("pixel_sha256"):
                raise RuntimeError("Sealed original native RGB pixels changed")
    document = yaml.safe_load(protocol.read_text())
    registry = document["model_registry"]
    manifest = {"schema_version": analysis.SCHEMA, "source_seeds": list(analysis.STUDY_SOURCES),
        "model_panels": {name: list(ids) for name, ids in analysis.PANELS.items()}, "models": registry,
        "protocol": {"path": str(PROTOCOL_RELATIVE), "sha256": protocol_sha}}
    normalize_recovered_records(study, annotations, {"records": {}}, manifest)
    for model in analysis.MULTIMODAL + analysis.IMAGE_ONLY:
        entry = registry[model]
        _check_reference(root, {"path": entry["checkpoint_path"], "sha256": entry["checkpoint_sha256"]})
    # Verify the original code/config/environment input bytes before importing
    # its module. Original authorize_study still independently enforces its full
    # source/submodule and scientific authorization contract inside infer().
    for relative, expected in document.get("source_sha256", {}).items():
        _check_reference(root, {"path": relative, "sha256": expected})
        references[relative] = expected
    for relative, expected in document.get("asset_sha256", {}).items():
        _check_reference(root, {"path": relative, "sha256": expected})
    numerical = document["numerical_preflight"]
    for path_key, sha_key in (("path", "sha256"), ("authorization_path", "authorization_sha256")):
        _check_reference(root, {"path": numerical[path_key], "sha256": numerical[sha_key]})
        references[numerical[path_key]] = numerical[sha_key]
    for path in (seal_path, observation_path, protocol, root / AMENDMENT_RELATIVE,
                 *(root / relative for relative in IMPLEMENTATION_PATHS)):
        relative = str(path.relative_to(root))
        _safe(root, relative)
        references[relative] = _sha(path)
    commit = _verify_committed_and_pushed(root, {path: value for path, value in references.items() if path not in local_only})
    return RecoveryInputs(root, namespace, protocol, seal_path, study, blind, references, commit)


def _sealed_projection(inputs: RecoveryInputs, protocol):
    if Path(protocol).resolve() != inputs.protocol:
        raise RuntimeError("Frozen protocol path changed after input validation")
    # Recheck the four authoritative documents after importing original code.
    for relative in (str(PROTOCOL_RELATIVE), str(inputs.seal_path.relative_to(inputs.root)),
                     str(RECOVERY_RELATIVE / "combined_manifest.json"),
                     str(RECOVERY_RELATIVE / "blinded_observability_manifest.json"),
                     str(RECOVERY_RELATIVE / "observability_seal.json")):
        if _sha(inputs.root / relative) != inputs.references[relative]:
            raise RuntimeError("Sealed recovery document changed before inference")
    return inputs.seal_path, deepcopy(inputs.study), deepcopy(inputs.blind)


def infer_recovered(protocol=ROOT / PROTOCOL_RELATIVE, acknowledged=False):
    if acknowledged is not True:
        raise PermissionError("Explicit authorized recovered-study acknowledgment required")
    inputs = verify_recovered_inputs(ROOT, Path(protocol))
    # Import happens only after all above gates; no learned module is loaded by
    # this wrapper's own import or by its pure/mocked tests.
    original = importlib.import_module("infer_useful_veto_study")
    names = ("NAMESPACE", "verify_physical_seal", "normalize_records")
    saved = {name: getattr(original, name) for name in names}
    try:
        original.NAMESPACE = inputs.namespace
        original.verify_physical_seal = lambda selected: _sealed_projection(inputs, selected)
        original.normalize_records = normalize_recovered_records
        return original.infer(inputs.protocol, acknowledged=True)
    finally:
        for name, value in saved.items():
            setattr(original, name, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / PROTOCOL_RELATIVE)
    parser.add_argument("--acknowledge-authorized-study", action="store_true")
    args = parser.parse_args()
    infer_recovered(args.protocol.resolve(), args.acknowledge_authorized_study)


if __name__ == "__main__":
    main()
