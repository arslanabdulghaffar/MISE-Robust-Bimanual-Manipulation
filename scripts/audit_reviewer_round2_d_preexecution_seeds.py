#!/usr/bin/env python3
"""Static current/history seed audit and non-study reservation; no experiment.

Only standard-library and safe YAML metadata parsing are used. Existing audit,
protocol, paper and scientific artifacts are never rewritten. This executable
does not import a simulator/model or authorize a scientific worker.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "0fe3dedf446e3175a6bf484730be5427989383be"
DESIGN_PARENT = "000e0356926a20afac124aafaa574efbb5c46c91"
LEGACY = "scripts/audit_reviewer_round2_resources.py"
AUDIT_PATH = "artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json"
RESERVATION_PATH = "eval/research/reviewer_round2_d_nonstudy_seed_reservation.json"
SCIENTIFIC = frozenset(range(14001, 14201)) | frozenset(range(15001, 15051))
COLLECTION_IDS = tuple(range(1000001, 1000013))
D2_IDS = tuple(range(1000013, 1000019))
SYNTHETIC_IDS = tuple(range(1000019, 1000023))
SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".md", ".py", ".txt", ".log", ".toml", ".xml"}
PROTECTED = frozenset({"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"})
SEED_ID = re.compile(r"(?i)(?:seed|source|train|test|validation)[_: /=-]*(\d{1,9})(?![\d.])")
RANGE = re.compile(r"(?<![\w.])(\d{3,9})\s*(?:–|—|\.\.|through|to|-)\s*(\d{3,9})(?![\w.])")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def scientific_collision(values: set[int], approved_design_blob: bool = False) -> set[int]:
    """Only exact hash-bound approved design blobs are reservation exemptions."""
    return set() if approved_design_blob else set(values) & SCIENTIFIC


def validate_commission_ids(collection: tuple[int, ...], d2: tuple[int, ...], synthetic: tuple[int, ...], historical: set[int]) -> None:
    ids = collection + d2 + synthetic
    if len(collection) != 12 or len(d2) != 6 or len(synthetic) != 4 or len(set(ids)) != 22:
        raise ValueError("Exactly 12 collection, 6 D2 and 4 synthetic distinct non-study seeds required")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in ids):
        raise ValueError("Seed IDs must be integers, not Boolean values")
    if set(ids) & (historical | SCIENTIFIC):
        raise ValueError("Non-study identities collide with historical/scientific seeds")


def load_approved_extractor():
    raw = (ROOT / LEGACY).read_bytes()
    if raw != git("show", f"{BASE}:{LEGACY}"):
        raise RuntimeError("Approved historical metadata extractor changed")
    spec = importlib.util.spec_from_file_location("d_approved_static_seed_extractor", ROOT / LEGACY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.extract_seed_values


def tree(commit: str) -> dict[str, dict]:
    rows = {}
    for line in git("ls-tree", "-r", "--long", commit).decode().splitlines():
        fields, path = line.split("\t", 1)
        mode, kind, oid, size = fields.split()
        if kind == "blob":
            rows[path] = {"path": path, "blob": oid, "bytes": int(size)}
    return rows


def scan() -> tuple[dict, dict]:
    if git("rev-parse", "HEAD").decode().strip() != BASE:
        raise RuntimeError("Expected approved implementation-basis HEAD 0fe3ded")
    current = tree(BASE)
    added = git("diff", "--name-only", "--diff-filter=A", DESIGN_PARENT, BASE).decode().splitlines()
    if len(added) != 12:
        raise RuntimeError("Approved design commit must contain exactly its 12 new files")
    design_files = {path: current[path]["blob"] for path in added}
    extract = load_approved_extractor()
    history = {}
    for line in git("rev-list", "--objects", BASE).decode().splitlines():
        fields = line.split(" ", 1)
        if len(fields) == 2:
            oid, path = fields
            if path not in PROTECTED and Path(path).suffix in SUFFIXES:
                history[oid] = path
    # Include every current filename even if Git chose another historical name
    # for a byte-identical blob. Historical text blobs are read once by identity.
    all_seed_values: set[int] = set()
    prior_seed_values: set[int] = set()
    current_filename_hits = []
    for path, row in current.items():
        values = {int(value) for value in SEED_ID.findall(path)}
        all_seed_values.update(values)
        approved = design_files.get(path) == row["blob"]
        if not approved:
            prior_seed_values.update(values)
        hit = scientific_collision(values, approved)
        if hit:
            current_filename_hits.append({"path": path, "seeds": sorted(hit)})
    inventory = []
    errors = []
    structured_counts = {"json": 0, "yaml": 0, "yml": 0}
    scientific_hits = []
    approved_mentions = []
    commissioning_hits = []
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert proc.stdin is not None and proc.stdout is not None
    for oid, path in sorted(history.items()):
        proc.stdin.write((oid + "\n").encode()); proc.stdin.flush()
        header = proc.stdout.readline().decode().split()
        raw = proc.stdout.read(int(header[2])); proc.stdout.read(1)
        if header[1] != "blob":
            continue
        text = raw.decode("utf-8", errors="replace")
        values = {int(value) for value in SEED_ID.findall(path)}
        seed_lines = 0
        for line in text.splitlines():
            if "seed" not in line.lower() and not SEED_ID.search(line):
                continue
            seed_lines += 1
            values.update(int(value) for value in SEED_ID.findall(line))
            for a_text, b_text in RANGE.findall(line):
                a, b = int(a_text), int(b_text)
                if 0 <= b - a <= 20000:
                    values.update(range(a, b + 1))
        suffix = Path(path).suffix
        if suffix in {".json", ".yaml", ".yml"}:
            try:
                docs = [json.loads(text)] if suffix == ".json" else list(yaml.safe_load_all(text))
                for doc in docs:
                    values.update(extract(doc))
                structured_counts[suffix[1:]] += 1
            except (ValueError, TypeError, yaml.YAMLError) as error:
                errors.append({"path": path, "blob": oid, "error": str(error)})
        elif suffix == ".jsonl":
            # JSONL is seed-inspected linewise above; structured parsing is only
            # needed for seed-bearing records and never runs scientific code.
            for number, line in enumerate(text.splitlines(), 1):
                if "seed" in line.lower():
                    try:
                        values.update(extract(json.loads(line)))
                    except (ValueError, TypeError) as error:
                        errors.append({"path": path, "blob": oid, "line": number, "error": str(error)})
        approved = design_files.get(path) == oid
        all_seed_values.update(values)
        if not approved:
            prior_seed_values.update(values)
        hits = scientific_collision(values, approved)
        if hits:
            scientific_hits.append({"path": path, "blob": oid, "seed_values": sorted(hits), "classification": "STOP_UNRESOLVED_PRIOR_SCIENTIFIC_SEED_REFERENCE"})
        elif approved and values & SCIENTIFIC:
            approved_mentions.append({"path": path, "blob": oid, "seed_values": sorted(values & SCIENTIFIC), "classification": "EXACT_APPROVED_DESIGN_RESERVATION_NOT_EXECUTION"})
        commission = values & set(COLLECTION_IDS + D2_IDS + SYNTHETIC_IDS)
        if commission:
            commissioning_hits.append({"path": path, "blob": oid, "seed_values": sorted(commission)})
        inventory.append({"path": path, "blob": oid, "bytes": len(raw), "sha256": digest(raw), "seed_bearing_lines": seed_lines, "seed_values": sorted(values), "approved_design_blob": approved})
    proc.stdin.close(); proc.wait()
    # Do not move scientific IDs or commissioning IDs after finding a collision.
    # The output remains a failed audit requiring explicit review.
    no_collision = not (scientific_hits or current_filename_hits or commissioning_hits or errors)
    if no_collision:
        validate_commission_ids(COLLECTION_IDS, D2_IDS, SYNTHETIC_IDS, prior_seed_values)
    audit = {
        "schema_version": "mise.reviewer-round2.d-preexecution-seed-audit.v1",
        "status": "PASS_SCIENTIFIC_RESERVATIONS_AND_NONSTUDY_IDS_DISJOINT" if no_collision else "STOP_SEED_COLLISION_OR_INCOMPLETE_COVERAGE",
        "base_commit": BASE, "historical_parent_before_D_design": DESIGN_PARENT,
        "scope": "All current committed filenames and all reachable historical text/configuration blobs at approved HEAD; exact 12 approved design blobs are reservation-only exemptions, not evidence of use. No undocumented external use can be ruled out.",
        "reachable_commit_count": int(git("rev-list", "--count", BASE)), "current_committed_file_count": len(current), "history_text_blob_count": len(inventory), "history_text_bytes": sum(row["bytes"] for row in inventory),
        "approved_design_reservation_files": [current[path] for path in added],
        "approved_design_reservation_mentions": approved_mentions,
        "scientific_capacity_seeds": sorted(SCIENTIFIC),
        "scientific_prior_use_or_unresolved_reference_hits": scientific_hits,
        "scientific_filename_hits": current_filename_hits,
        "nonstudy_candidate_prior_reference_hits": commissioning_hits,
        "all_prior_seed_references_excluding_exact_approved_D_design": sorted(prior_seed_values),
        "structured_counts": structured_counts, "structured_parse_errors": errors,
        "commissioning_collection_seeds": list(COLLECTION_IDS), "commissioning_d2_seeds": list(D2_IDS), "commissioning_synthetic_source_seeds": list(SYNTHETIC_IDS),
        "commissioning_selection_rule": "First22 positive integers after1000000, a new million block beyond retained nonstudy ID997199; checked against current/history metadata rather than assumed unused.",
        "protected_paths": sorted(PROTECTED), "protected_paths_opened_or_hashed": False,
        "scientific_execution_authorized": False, "scientific_collection_performed": False, "scientific_inference_performed": False, "models_or_simulators_imported": False,
        "inventory": inventory,
    }
    reservation = {
        "schema_version": "mise.reviewer-round2.d-nonstudy-reservation.v1",
        "base_commit": BASE,
        "status": "RESERVED_FOR_NONSTUDY_COMMISSIONING_ONLY" if no_collision else "BLOCKED_SEED_AUDIT",
        "seed_audit_path": AUDIT_PATH,
        "seed_audit_sha256": digest((json.dumps(audit, indent=2, sort_keys=True) + "\n").encode()),
        "collection_workers": [{"worker_index": i + 1, "environment_seed": seed, "study_role": "NONSTUDY_COLLECTION_COMMISSIONING", "scientific_split": None} for i, seed in enumerate(COLLECTION_IDS)],
        "d2_workers": [{"worker_index": i + 1, "environment_seed": seed, "study_role": "NONSTUDY_D2_COMMISSIONING", "scientific_split": None, "panel": "original" if i < 3 else "commissioning_augmented", "contrast": [1.0, 0.5, 0.25][i % 3]} for i, seed in enumerate(D2_IDS)],
        "synthetic_training_sources": [{"source_index": i + 1, "source_seed": seed, "study_role": "SYNTHETIC_TRAINING_COMMISSIONING", "environment_construction": False, "scientific_split": None} for i, seed in enumerate(SYNTHETIC_IDS)],
        "scientific_capacity_forbidden": sorted(SCIENTIFIC),
        "scientific_training_collection_inference_analysis_authorized": False,
        "worker_execution_requires_pure_tests_and_runtime_authority": True,
        "outcomes_may_support_scientific_claims": False,
        "replacement_or_retry_authorized": False,
    }
    return audit, reservation


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write-new", action="store_true", help="Exclusively create the two new audit/reservation artifacts")
    mode.add_argument("--check", action="store_true", help="Read-only reproduce and compare both saved artifacts")
    args = parser.parse_args()
    if args.write_new and any((ROOT / path).exists() for path in (AUDIT_PATH, RESERVATION_PATH)):
        raise SystemExit("New audit/reservation output already exists; never overwrite")
    audit, reservation = scan()
    if args.write_new:
        for path, value in [(AUDIT_PATH, audit), (RESERVATION_PATH, reservation)]:
            destination = ROOT / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("x") as handle:
                handle.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
    if args.check:
        for path, value in [(AUDIT_PATH, audit), (RESERVATION_PATH, reservation)]:
            if json.loads((ROOT / path).read_text()) != value:
                raise SystemExit(f"Saved seed audit/reservation differs from current reconstruction: {path}")
    print(json.dumps({key: audit[key] for key in ["status", "reachable_commit_count", "history_text_blob_count", "history_text_bytes", "scientific_prior_use_or_unresolved_reference_hits", "scientific_filename_hits", "nonstudy_candidate_prior_reference_hits", "structured_parse_errors", "commissioning_collection_seeds", "commissioning_d2_seeds", "commissioning_synthetic_source_seeds"]}, indent=2))
    if audit["status"].startswith("STOP"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
