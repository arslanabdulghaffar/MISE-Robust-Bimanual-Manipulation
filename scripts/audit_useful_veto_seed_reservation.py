"""Read-only typed seed reservation audit, including ignored local manifests.

No simulator, model, pickle, NumPy archive, or checkpoint is imported/loaded.
Outputs JSON on stdout only; the caller archives the report in a NEW file.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
import zipfile

import yaml

ROOTS = ("artifacts", "data", "eval")
STUDY = frozenset(range(11001, 11051))
COMMISSIONING = frozenset(range(99101, 99111))
TARGETS = STUDY | COMMISSIONING
TARGET_PATTERN = re.compile(r"(?<![A-Za-z0-9.])(?:110(?:0[1-9]|[1-4][0-9]|50)|991(?:0[1-9]|10))(?![A-Za-z0-9])")
STRUCTURED = frozenset({".json", ".jsonl", ".yaml", ".yml", ".csv"})
TEXT = frozenset({".log", ".txt"})
EXCLUDED = frozenset({"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui"})
SELF_OUTPUT = "artifacts/research/useful_veto_seed_reservation_audit.json"
MAX_ARCHIVE_TEXT_BYTES = 64 * 1024 * 1024


def context(path: str) -> str:
    inner = path.split("!", 1)[-1]
    if "useful_veto_commissioning" in inner or "useful_veto_snapshot_audit" in inner:
        return "authorized_current_commissioning"
    if any(part.startswith("useful_veto") for part in Path(inner).parts):
        return "current_useful_veto_design_or_metadata"
    if inner.startswith("eval/") or "/eval/" in inner:
        return "protocol_or_seed_configuration_reference"
    if "!" in path:
        return "archived_metadata"
    return "historical_local_metadata"


def seed_kind(key: str, location: str, path: str) -> str:
    key, location, path = key.lower(), location.lower(), path.lower()
    if any(word in key for word in ("bootstrap", "resampling", "pseudo_random")):
        return "analysis_rng"
    if any(word in key for word in ("training_seed", "train_seed", "fit_seed", "model_seed")):
        return "model_training"
    if any(word in key for word in ("environment", "source", "episode", "commissioning")):
        return "environment"
    if key.startswith(("per_seed", "by_seed")):
        return "environment_or_source_reference"
    if Path(path.split("!", 1)[-1]).name == "accepted_policy.json" and key == "seeds":
        return "environment"
    if "bootstrap" in location or "resampl" in location:
        return "analysis_rng"
    if "/models/" in "/" + path and not any(word in location for word in ("source", "episode", "dataset", "environment")):
        return "model_training"
    parent = location.rsplit(".", 2)[-2] if "." in location else ""
    if any(word in parent for word in ("training", "fit_seeds", "model_seeds")):
        return "model_training"
    if key == "seed" or key.endswith("_seed") or any(word in key for word in ("seed_ids", "seed_range", "seed_list", "seeds")) or path.endswith("eval/seeds.yaml"):
        return "environment_or_source_reference"
    return "unresolved_seed_semantics"


def integer_values(value):
    if type(value) is int:
        yield value
    elif isinstance(value, str) and re.fullmatch(r"\d+", value.strip()):
        yield int(value)
    elif isinstance(value, list):
        for child in value:
            yield from integer_values(child)


def seed_fields(node, path: str, location: str = "$", inherited: str | None = None):
    """Yield typed integer fields, numeric seed-key maps and explicit ranges.

    Do not mistake seed counts, prose numbers, confidence counts, or image IDs
    for seed identity. Seed ranges containing reserved values are expanded only
    for reservation intersection; arbitrarily large arrays are not generated.
    """
    if isinstance(node, dict):
        for raw_key, value in node.items():
            key = str(raw_key)
            lower = key.lower()
            loc = f"{location}.{key}"
            numeric_seed_key = inherited is not None and key.isdigit()
            if numeric_seed_key:
                yield {"location": loc, "kind": inherited, "value": int(key), "encoding": "numeric_seed_map_key"}
            is_seed = "seed" in lower or (path.endswith("eval/seeds.yaml") and key == "required")
            is_count = any(token in lower for token in ("count", "number_of", "n_seeds", "num_seeds"))
            if is_seed and not is_count:
                kind = seed_kind(key, loc, path)
                numbers = list(integer_values(value))
                for number in numbers:
                    yield {"location": loc, "kind": kind, "value": number, "encoding": "integer_field"}
                if "range" in lower and len(numbers) == 2 and numbers[0] <= numbers[1]:
                    for number in sorted(TARGETS):
                        if numbers[0] < number < numbers[1]:
                            yield {"location": loc, "kind": kind, "value": number, "encoding": "inclusive_range_interior"}
                if isinstance(value, str):
                    span = re.fullmatch(r"\s*(\d+)\s*(?:-|–|\.\.|to)\s*(\d+)\s*", value)
                    if span:
                        lo, hi = map(int, span.groups())
                        for number in sorted(TARGETS):
                            if lo <= number <= hi:
                                yield {"location": loc, "kind": kind, "value": number, "encoding": "text_range"}
                yield from seed_fields(value, path, loc, kind)
            else:
                if inherited and lower in {"train", "training", "validation", "val", "test", "heldout", "holdout"}:
                    for number in integer_values(value):
                        yield {"location": loc, "kind": inherited, "value": number, "encoding": "nested_seed_split_list"}
                # A seed-key map's nested confusion-matrix row IDs and other
                # integer-keyed metrics are NOT additional seed identities.
                yield from seed_fields(value, path, loc, None)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            if isinstance(value, (dict, list)):
                yield from seed_fields(value, path, f"{location}[{index}]", inherited)


def documents(text: str, suffix: str):
    if suffix == ".json":
        yield "$", json.loads(text)
    elif suffix in {".yaml", ".yml"}:
        for index, document in enumerate(yaml.safe_load_all(text)):
            yield f"document[{index}]", document
    elif suffix == ".jsonl":
        for line, raw in enumerate(text.splitlines(), 1):
            if raw.strip():
                yield f"line[{line}]", json.loads(raw)
    elif suffix == ".csv":
        for line, row in enumerate(csv.DictReader(io.StringIO(text)), 2):
            yield f"line[{line}]", row


def audit(root: Path) -> dict:
    summaries = []
    errors = []
    target_hits = []
    lexical_hits = []
    all_values = defaultdict(set)
    skipped = defaultdict(list)
    inventory = Counter()
    archive_members = []
    excluded_current = []
    total_fields = Counter()
    historical_path_hits = []

    def inspect_bytes(path: str, raw: bytes, suffix: str):
        text = raw.decode("utf-8-sig")
        classification = context(path)
        file_counts = Counter()
        values = defaultdict(set)
        refs = []
        if suffix in STRUCTURED:
            for prefix, document in documents(text, suffix):
                for field in seed_fields(document, path, prefix):
                    file_counts[field["kind"]] += 1
                    total_fields[field["kind"]] += 1
                    values[field["kind"]].add(field["value"])
                    all_values[field["kind"]].add(field["value"])
                    if field["value"] in TARGETS:
                        record = {"path": path, "context": classification, **field}
                        refs.append(field)
                        target_hits.append(record)
        raw_targets = sorted({int(match.group()) for match in TARGET_PATTERN.finditer(text)})
        typed_targets = {record["value"] for record in refs}
        if raw_targets:
            lexical_hits.append({"path": path, "context": classification, "target_values": raw_targets,
                "not_resolved_as_typed_seed_fields": sorted(set(raw_targets) - typed_targets),
                "interpretation": "lexical presence alone is not a historical environment execution"})
        summaries.append({"path": path, "context": classification, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "typed_seed_field_counts": dict(file_counts),
            "unique_seed_count_by_kind": {kind: len(ids) for kind, ids in values.items()},
            "parse_status": "parsed" if suffix in STRUCTURED else "text_lexical_only"})

    for name in ROOTS:
        directory = root / name
        if not directory.is_dir():
            errors.append({"path": name, "reason": "scope root absent"})
            continue
        for parent, dirs, files in os.walk(directory, followlinks=False, onerror=lambda exc: errors.append({"path": str(exc.filename), "reason": str(exc)})):
            dirs.sort()
            for dirname in list(dirs):
                child = Path(parent) / dirname
                if child.is_symlink():
                    skipped["symlink_not_followed"].append(child.relative_to(root).as_posix())
                    dirs.remove(dirname)
            for file in sorted(files):
                path = Path(parent) / file
                relative = path.relative_to(root).as_posix()
                if relative in EXCLUDED:
                    skipped["explicit_user_exclusion"].append(relative)
                    continue
                if relative == SELF_OUTPUT:
                    skipped["audit_output_excluded_from_own_input"].append(relative)
                    continue
                suffix = path.suffix.lower()
                inventory[suffix] += 1
                if suffix in STRUCTURED | TEXT | {".zip"} and path.is_symlink():
                    skipped["symlink_not_followed"].append(relative)
                    continue
                # Current outputs are inventoried but not needed as historical
                # seed evidence; protects a live writer from a spurious parse gap.
                if context(relative) in {"authorized_current_commissioning", "current_useful_veto_design_or_metadata"}:
                    excluded_current.append({"path": relative, "context": context(relative)})
                    continue
                path_targets = sorted({int(match.group()) for match in TARGET_PATTERN.finditer(relative)})
                if path_targets and context(relative) == "historical_local_metadata":
                    historical_path_hits.append({"path": relative, "target_values": path_targets,
                        "interpretation": "reserved integer in historical payload path; requires manual semantic resolution"})
                try:
                    if suffix in STRUCTURED | TEXT:
                        inspect_bytes(relative, path.read_bytes(), suffix)
                    elif suffix == ".zip":
                        with zipfile.ZipFile(path) as archive:
                            for member in archive.infolist():
                                if member.is_dir():
                                    continue
                                member_path = f"{relative}!{member.filename}"
                                ext = Path(member.filename).suffix.lower()
                                entry = {"path": member_path, "uncompressed_bytes": member.file_size, "suffix": ext}
                                if any(member.filename == excluded or member.filename.endswith("/" + excluded) for excluded in EXCLUDED):
                                    entry["inspection"] = "explicit_user_exclusion_not_read"
                                elif ext in STRUCTURED | TEXT and member.file_size <= MAX_ARCHIVE_TEXT_BYTES:
                                    inspect_bytes(member_path, archive.read(member), ext)
                                    entry["inspection"] = "structured_or_text_member_read"
                                elif ext in STRUCTURED | TEXT:
                                    entry["inspection"] = "metadata_exceeds_frozen_64MiB_limit"
                                    errors.append({"path": member_path, "reason": entry["inspection"]})
                                else:
                                    entry["inspection"] = "member_name_size_only_no_binary_or_source_execution"
                                archive_members.append(entry)
                    else:
                        skipped["non_manifest_payload_not_opened"].append(relative)
                except (OSError, UnicodeError, ValueError, yaml.YAMLError, zipfile.BadZipFile, RuntimeError) as exc:
                    errors.append({"path": relative, "reason": f"{type(exc).__name__}: {exc}"})

    historical_hits = [hit for hit in target_hits if hit["context"] in {"historical_local_metadata", "archived_metadata"}]
    environment_hits = [hit for hit in historical_hits if hit["kind"] in {"environment", "environment_or_source_reference"}]
    ambiguous_typed = [hit for hit in historical_hits if hit["kind"] == "unresolved_seed_semantics"]
    ambiguous_lexical = [hit for hit in lexical_hits if hit["context"] in {"historical_local_metadata", "archived_metadata"} and hit["not_resolved_as_typed_seed_fields"]]
    complete = not errors and not skipped.get("symlink_not_followed")
    return {
        "schema_version": "mise.useful-veto.seed-reservation-audit.v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_research_commit": "ce3fbcf", "scope_roots": list(ROOTS),
        "scope_includes_ignored_untracked_and_tracked_files": True,
        "git_index_consulted": False, "model_or_checkpoint_binary_loaded": False,
        "simulation_training_or_inference_performed": False,
        "study_seed_reservation": sorted(STUDY), "commissioning_seed_reservation": sorted(COMMISSIONING),
        "explicit_user_exclusions_never_opened": sorted(EXCLUDED),
        "typed_seed_semantics": {"environment": "explicit environment/source/episode/commissioning fields",
            "environment_or_source_reference": "generic seed identities in non-training context; conservative candidate environment identity, not proof of execution",
            "model_training": "explicit training/model/fit fields or model-artifact context",
            "analysis_rng": "bootstrap/resampling RNG fields, not simulated environments",
            "unresolved_seed_semantics": "not silently classified; any reserved hit requires manual resolution"},
        "counts": {"filesystem_files_by_suffix": dict(sorted(inventory.items())),
            "inspected_manifest_and_text_files_including_archive_members": len(summaries),
            "archive_members_inventoried": len(archive_members),
            "current_useful_veto_outputs_excluded_from_historical_collision_check": len(excluded_current),
            "typed_seed_fields": dict(total_fields), "parse_or_coverage_failures": len(errors),
            "historical_environment_candidate_hits": len(environment_hits),
            "historical_ambiguous_typed_target_hits": len(ambiguous_typed),
            "historical_unresolved_lexical_target_files": len(ambiguous_lexical)},
        "unique_seed_values_by_kind": {kind: sorted(ids) for kind, ids in all_values.items()},
        "reserved_target_typed_hits": target_hits, "reserved_target_lexical_presence": lexical_hits,
        "historical_environment_candidate_hits": environment_hits,
        "historical_ambiguous_typed_target_hits": ambiguous_typed,
        "historical_unresolved_lexical_target_files": ambiguous_lexical,
        "historical_reserved_integer_path_candidates": historical_path_hits,
        "coverage_failures": errors, "inspected_file_manifest": summaries,
        "current_useful_veto_outputs_inventory_not_historical_evidence": excluded_current,
        "archive_member_inventory": archive_members,
        "skipped_payloads": {reason: {"count": len(paths), "suffix_counts": dict(Counter(Path(path).suffix for path in paths)),
            "metadata_store_paths": [path for path in paths if Path(path).suffix in {".sqlite3", ".npz", ".gz", ".tar", ".zip"}],
            "first_20_examples": paths[:20],
            "ordered_full_path_list_sha256": hashlib.sha256("\n".join(paths).encode()).hexdigest()}
            for reason, paths in skipped.items()},
        "coverage_complete_for_declared_available_local_manifest_scope": complete,
        "reservation_supported_by_available_local_manifests": complete and not environment_hits and not ambiguous_typed and not ambiguous_lexical and not historical_path_hits,
        "study_execution_authorized": False,
        "scope_limitations": [
            "This audit concerns locally available structured manifests and text logs under artifacts/data/eval, regardless of Git tracking. It is not a proof about unavailable external/private history.",
            "Model/checkpoint, pickle, NPZ, image/video, SQLite database, and other non-manifest binary payloads are inventoried by path only and not decoded. Associated available manifests are scanned.",
            "ZIP central-directory member names/sizes and structured/text members are inspected without extracting or loading model binaries; other archive formats are not decoded.",
            "Current useful-veto design/commissioning outputs are listed separately and excluded from historical collision assessment. Authorized commissioning reservation reuse is expected, not preexisting-history contamination.",
            "Protocol/configuration references are distinguished from historical observations; reserved integers in generic prose are surfaced for manual resolution rather than assumed to be executed seeds.",
            "Untyped prose and binary-only/unmanifested episodes cannot establish complete historical absence. No public/private external provenance closure is claimed.",
            "All six explicitly excluded unrelated files remain outside inspection, including matching archive members. No study/Experiment B/Experiment C execution is authorized by a collision audit."
        ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="exclusively create a NEW report; existing output is never overwritten")
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("output already exists; never overwrite a seed audit")
    report = audit(args.root.resolve())
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        print(json.dumps({"output": str(args.output), "counts": report["counts"],
            "reservation_supported_by_available_local_manifests": report["reservation_supported_by_available_local_manifests"]}, allow_nan=False))
    else:
        print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
