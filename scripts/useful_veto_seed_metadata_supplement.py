"""Close known NPZ/SQLite metadata scope without loading research array payloads.

Consumes the saved seed-audit inventory: no filesystem-wide rescan. NPZ dense
members and pickle/object arrays are never decoded. SQLite is read-only and
immutable; only schema, row counts, seed/episode/context/reference metadata are
queried. JSON companion hashes are checked against the previous frozen audit.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone

import audit_useful_veto_seed_reservation as reservation

BASE_AUDIT = "artifacts/research/useful_veto_seed_reservation_audit.json"
MAX_SCALAR_MEMBER_BYTES = 8192
MAX_HEADER_BYTES = 4096


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def scalar_seed(stream) -> int:
    """Read only bounded NPY metadata/header + one integer; never execute pickle."""
    magic = stream.read(8)
    if magic[:6] != b"\x93NUMPY" or magic[6:] not in {b"\x01\x00", b"\x02\x00", b"\x03\x00"}:
        raise ValueError("unsupported NPY magic/version")
    width = 2 if magic[6] == 1 else 4
    size_raw = stream.read(width)
    if len(size_raw) != width:
        raise ValueError("truncated NPY header length")
    size = struct.unpack("<H" if width == 2 else "<I", size_raw)[0]
    if size > MAX_HEADER_BYTES:
        raise ValueError("seed header exceeds frozen size limit")
    header = ast.literal_eval(stream.read(size).decode("utf-8" if magic[6] == 3 else "latin1"))
    if not isinstance(header, dict) or type(header.get("shape")) is not tuple or header["shape"] not in ((), (1,)):
        raise ValueError("seed member is not a scalar/singleton; array payload not read")
    dtype = header.get("descr")
    match = re.fullmatch(r"([<>=|])([iu])([1248])", dtype) if isinstance(dtype, str) else None
    if match is None:
        raise ValueError("seed dtype is not an integer scalar; object/pickle payload never read")
    byte_order, signed, length = match.groups()
    length = int(length)
    if byte_order == "|" and length != 1:
        raise ValueError("invalid integer byte-order metadata")
    data = stream.read(length)
    if len(data) != length or stream.read(1):
        raise ValueError("truncated or unexpectedly nonscalar seed member")
    order = sys.byteorder if byte_order in {"=", "|"} else "little" if byte_order == "<" else "big"
    return int.from_bytes(data, order, signed=signed == "i")


def is_seed_member(name: str) -> bool:
    stem = name[:-4] if name.lower().endswith(".npy") else name
    return bool(re.search(r"(?:^|[._/])(?:source_|environment_|env_|episode_|model_|training_)?seed(?:$|[._/])", stem.lower()))


def scan_npz(path: Path) -> dict:
    members, seeds, gaps = [], [], []
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            item = {"name": member.filename, "uncompressed_bytes": member.file_size,
                    "compressed_bytes": member.compress_size, "crc32": member.CRC}
            if member.is_dir():
                item["inspection"] = "directory_metadata_only"
            elif is_seed_member(member.filename):
                if member.file_size > MAX_SCALAR_MEMBER_BYTES:
                    gaps.append({"member": member.filename, "reason": "seed member exceeds bounded scalar size"})
                    item["inspection"] = "oversize_seed_member_not_decoded"
                else:
                    try:
                        with archive.open(member) as stream:
                            value = scalar_seed(stream)
                        seeds.append({"member": member.filename, "seed": value})
                        item["inspection"] = "bounded_integer_scalar_only"
                    except (ValueError, SyntaxError, UnicodeError) as exc:
                        gaps.append({"member": member.filename, "reason": str(exc)})
                        item["inspection"] = "unsupported_seed_metadata_not_decoded"
            elif member.filename.lower().endswith(".npy") and Path(member.filename).stem.lower() in {"metadata", "meta", "context", "config", "episode_id"}:
                gaps.append({"member": member.filename, "reason": "opaque metadata NPY; no object/pickle decoding authorized"})
                item["inspection"] = "opaque_metadata_member_not_decoded"
            else:
                item["inspection"] = "central_directory_metadata_only_payload_not_opened"
            members.append(item)
    return {"member_inventory": members, "member_metadata_sha256": sha256(canonical(members)),
            "scalar_seed_members": seeds, "metadata_gaps": gaps,
            "dense_arrays_loaded": False, "pickle_or_object_arrays_loaded": False}


def audit(root: Path, base_path: Path) -> dict:
    base_bytes = base_path.read_bytes()
    base = json.loads(base_bytes)
    inventory = base["skipped_payloads"]["non_manifest_payload_not_opened"]["metadata_store_paths"]
    npz_paths = sorted(path for path in inventory if path.endswith(".npz"))
    sqlite_paths = sorted(path for path in inventory if path.endswith(".sqlite3"))
    manifest = {row["path"]: row for row in base["inspected_file_manifest"] if "!" not in row["path"]}
    cache, errors, gaps, reserved = {}, [], [], []
    npz_results, sqlite_results = [], []

    def resolve(relative: str) -> Path:
        if relative in reservation.EXCLUDED or Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise ValueError("path outside authorized inventory scope")
        path = root / relative
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError("symlink or path outside repository scope")
        return path

    def load_manifest(relative: str) -> dict:
        if relative not in cache:
            raw = resolve(relative).read_bytes()
            if sha256(raw) != manifest[relative]["sha256"]:
                raise ValueError(f"manifest changed since base inventory: {relative}")
            cache[relative] = json.loads(raw)
        return cache[relative]

    def environment_seed(relative: str) -> dict:
        doc = load_manifest(relative)
        values = sorted({field["value"] for field in reservation.seed_fields(doc, relative)
                         if field["kind"] in {"environment", "environment_or_source_reference"}})
        return {"path": relative, "sha256": manifest[relative]["sha256"], "environment_seed_candidates": values}

    run_index = {}
    for relative in manifest:
        if Path(relative).name == "run.json":
            run_index.setdefault(Path(relative).parent.name, []).append(relative)

    for relative in npz_paths:
        try:
            result = scan_npz(resolve(relative))
            candidates = [str(Path(relative).with_suffix(".json")),
                          str(Path(relative).parent.parent / "attempts" / (Path(relative).stem + ".json"))]
            companions = [item for item in candidates if item in manifest]
            if not companions:
                gaps.append({"path": relative, "reason": "no indexed JSON companion for dense-array episode"})
            links = []
            for companion in companions:
                link = environment_seed(companion)
                doc = load_manifest(companion)
                episode_file = doc.get("episode_file", doc.get("path"))
                if episode_file:
                    location = Path(episode_file)
                    if not location.is_absolute():
                        location = root / location if str(location).startswith("data/") else root / Path(relative).parent.parent / location
                    link["explicit_episode_path_matches"] = location.resolve() == resolve(relative).resolve()
                else:
                    link["explicit_episode_path_matches"] = False
                if not link["explicit_episode_path_matches"] or len(link["environment_seed_candidates"]) != 1:
                    gaps.append({"path": relative, "reason": "NPZ companion lacks unique explicit seed/file binding", "companion": companion})
                links.append(link)
                for value in link["environment_seed_candidates"]:
                    if value in reservation.TARGETS:
                        reserved.append({"path": relative, "source": companion, "kind": "environment_companion", "seed": value})
            for field in result["scalar_seed_members"]:
                if field["seed"] in reservation.TARGETS:
                    reserved.append({"path": relative, "source": field["member"], "kind": "npz_scalar_seed", "seed": field["seed"]})
            for gap in result["metadata_gaps"]:
                gaps.append({"path": relative, **gap})
            result.update(path=relative, companion_manifests=links)
            npz_results.append(result)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            errors.append({"path": relative, "reason": f"{type(exc).__name__}: {exc}"})

    for relative in sqlite_paths:
        try:
            path = resolve(relative)
            before = sha256(path.read_bytes())
            journals = [str(candidate.relative_to(root)) for suffix in ("-wal", "-shm", "-journal")
                        if (candidate := path.with_name(path.name + suffix)).exists()]
            if journals:
                gaps.append({"path": relative, "reason": "immutable base-file read cannot guarantee inclusion of journal/WAL contents", "sidecars": journals})
            tables = []
            with sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as connection:
                for name, sql in connection.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
                    if name.startswith("sqlite_"):
                        continue
                    columns = [row[1] for row in connection.execute(f"PRAGMA table_info({quote_identifier(name)})")]
                    selected = [column for column in columns if "seed" in column.lower() or column.lower() in {"episode_id", "parent_episode_id", "context", "observation_ref"}]
                    total = connection.execute(f"SELECT COUNT(*) FROM {quote_identifier(name)}").fetchone()[0]
                    if total and not selected:
                        gaps.append({"path": relative, "table": name, "reason": "nonempty table without interpretable history metadata columns"})
                    rows = [dict(zip(selected, values)) for values in connection.execute(
                        f"SELECT {','.join(quote_identifier(column) for column in selected)} FROM {quote_identifier(name)}").fetchall()] if selected else []
                    links = {}
                    for row in rows:
                        if any(isinstance(value, bytes) for value in row.values()):
                            gaps.append({"path": relative, "table": name, "reason": "opaque binary history metadata"})
                            continue
                        for key, value in row.items():
                            parsed = value
                            if key == "context" and isinstance(value, str):
                                try:
                                    parsed = json.loads(value)
                                except ValueError:
                                    pass
                            for field in reservation.seed_fields({key: parsed}, relative):
                                if field["value"] in reservation.TARGETS:
                                    reserved.append({"path": relative, "table": name, "kind": field["kind"], "seed": field["value"], "location": field["location"]})
                            if isinstance(value, str):
                                for match in reservation.TARGET_PATTERN.finditer(value):
                                    reserved.append({"path": relative, "table": name, "kind": "lexical_metadata_candidate", "seed": int(match.group()), "column": key})
                        episode = row.get("episode_id")
                        if episode is not None and episode not in links:
                            candidates = run_index.get(str(episode), [])
                            linked = [environment_seed(candidate) for candidate in candidates]
                            values = sorted({value for item in linked for value in item["environment_seed_candidates"]})
                            links[episode] = {"episode_id": episode, "run_manifests": linked, "environment_seed_candidates": values}
                            if len(values) != 1:
                                gaps.append({"path": relative, "table": name, "episode_id": episode, "reason": "episode identity lacks a unique indexed environment seed"})
                            for value in values:
                                if value in reservation.TARGETS:
                                    reserved.append({"path": relative, "table": name, "episode_id": episode, "kind": "linked_run_environment", "seed": value})
                    tables.append({"name": name, "schema_sql": sql, "columns": columns, "selected_metadata_columns": selected,
                        "row_count": total, "metadata_rows_read": len(rows), "selected_metadata_sha256": sha256(canonical(rows)),
                        "episode_identity_links": list(links.values())})
            after = sha256(path.read_bytes())
            if before != after:
                gaps.append({"path": relative, "reason": "database changed during read-only capture"})
            sqlite_results.append({"path": relative, "sha256_before": before, "sha256_after": after,
                "unchanged_during_capture": before == after, "readonly_uri_parameters": "mode=ro&immutable=1",
                "journal_sidecars_present": journals, "tables": tables})
        except (OSError, ValueError, KeyError, sqlite3.Error, TypeError) as exc:
            errors.append({"path": relative, "reason": f"{type(exc).__name__}: {exc}"})

    return {"schema_version": "mise.useful-veto.seed-metadata-supplement.v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "base_audit_path": str(base_path.relative_to(root)),
        "base_audit_sha256": sha256(base_bytes), "base_audit_unchanged": True,
        "inventory_source": "only the saved base-audit metadata_store_paths; no filesystem-wide rescan",
        "expected_npz_files": len(npz_paths), "inspected_npz_files": len(npz_results),
        "expected_sqlite_databases": len(sqlite_paths), "inspected_sqlite_databases": len(sqlite_results),
        "npz_member_count": sum(len(item["member_inventory"]) for item in npz_results),
        "npz_scalar_seed_member_count": sum(len(item["scalar_seed_members"]) for item in npz_results),
        "sqlite_metadata_rows": sum(table["metadata_rows_read"] for item in sqlite_results for table in item["tables"]),
        "sqlite_unique_episode_identities": len({link["episode_id"] for item in sqlite_results for table in item["tables"] for link in table["episode_identity_links"]}),
        "companion_json_manifests_rechecked_against_base_hashes": len(cache),
        "npz_metadata": npz_results, "sqlite_metadata": sqlite_results,
        "reserved_seed_matches": reserved, "inspection_errors": errors, "remaining_inspectable_local_history_gaps": gaps,
        "known_local_metadata_reservation_scope_complete": not errors and not gaps and len(npz_results) == len(npz_paths) and len(sqlite_results) == len(sqlite_paths),
        "reservation_supported_after_supplement": bool(base["reservation_supported_by_available_local_manifests"]) and not errors and not gaps and not reserved,
        "study_execution_authorized": False, "simulation_training_or_inference_performed": False,
        "dense_npz_arrays_loaded": False, "pickle_or_checkpoint_payloads_loaded": False,
        "database_writes_performed": False, "explicit_user_exclusions_never_opened": sorted(reservation.EXCLUDED),
        "authorized_current_commissioning": "New 99101/99102 useful-veto commissioning files were classified separately in the base audit; this supplement inspects only its saved historical NPZ/SQLite paths.",
        "capture_limits": [
            "NPZ central-directory metadata and bounded integer seed-named members only; dense image/action/state arrays and object/pickle arrays are not loaded. Episode identity is bound through hash-verified JSON companions, not guessed from filename alone.",
            "SQLite schema, row counts, seed/episode/context/reference metadata only; research outcome and timing columns are not queried. Immutable reads inspect the base file; any WAL/journal presence or concurrent change is reported as a gap.",
            "A hash-verified run-manifest mapping identifies stored recovery episode UUIDs. No numerical environment identity is invented for an unresolved UUID.",
            "This closes available known local metadata scope, not unavailable external/private history, deleted/unmanifested episodes, or opaque checkpoint internals. Checkpoint weights are not treated as execution-history stores.",
            "No study, Experiment B, Experiment C, training, model inference, or simulator execution occurred in this metadata audit."
        ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base-audit", default=BASE_AUDIT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output exists; supplement never overwrites an artifact")
    root = args.root.resolve()
    report = audit(root, root / args.base_audit)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), "npz": report["inspected_npz_files"],
        "sqlite": report["inspected_sqlite_databases"], "metadata_rows": report["sqlite_metadata_rows"],
        "reserved_seed_matches": report["reserved_seed_matches"], "errors": report["inspection_errors"],
        "gaps": report["remaining_inspectable_local_history_gaps"],
        "reservation_supported": report["reservation_supported_after_supplement"]}, allow_nan=False))


if __name__ == "__main__":
    main()
