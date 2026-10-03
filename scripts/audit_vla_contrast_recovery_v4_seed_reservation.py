"""Read-only, outcome-blind reservation checks for non-study V4 commissioning.

Raw historical text is searched only for the two proposed seed identifiers;
scientific result JSON and prediction journals are never decoded. Configuration
seed ranges are checked separately. No model, simulator or estimator import.
Print a new audit on stdout; do not overwrite any artifact.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "5409abdfe775d84707371bc7ed78fc71571ed1b4"
SEEDS = (994001, 994002)
ROOTS = ("artifacts", "data", "docs", "eval", "scripts", "tests", "paper", "configs", "bench", "src", "assets")
SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".md", ".py", ".txt", ".toml", ".xml", ".log"}
EXCLUDED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
            "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}
NEW_PHASE_FILES = {
    "scripts/audit_vla_contrast_recovery_v4_seed_reservation.py",
    "scripts/run_vla_five_checkpoint_contrast_recovery_v4.py",
    "scripts/vla_contrast_recovery_v4_admission.py",
    "scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py",
    "tests/test_vla_five_checkpoint_contrast_recovery_v4_runner.py",
    "tests/test_vla_contrast_recovery_v4_admission.py",
    "tests/test_analyze_vla_five_checkpoint_contrast_recovery_v4.py",
    "docs/research/experiment-b-recovery-v4-production-author-approval.txt",
    "docs/research/vla-five-checkpoint-contrast-recovery-v5-readiness.md",
    "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml",
    "eval/research/vla_five_checkpoint_contrast_recovery_v4_commission.json",
    "artifacts/research/vla_five_checkpoint_contrast_recovery_v4_seed_audit.json",
    "artifacts/research/vla_five_checkpoint_contrast_recovery_v4_mock_orphan.json",
}
PATTERN = re.compile(rb"(?<![A-Za-z0-9.])99400[12](?![A-Za-z0-9.])")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def config_ranges(value, location="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            loc = f"{location}.{key}"
            if "seed" in str(key).lower() and "range" in str(key).lower():
                bounds = child if isinstance(child, list) else None
                if isinstance(child, str):
                    match = re.fullmatch(r"\s*(\d+)\s*(?:-|–|\.\.|to)\s*(\d+)\s*", child)
                    bounds = [int(x) for x in match.groups()] if match else None
                if bounds and len(bounds) == 2 and all(type(x) is int for x in bounds):
                    for seed in SEEDS:
                        if bounds[0] <= seed <= bounds[1]:
                            yield {"location": loc, "seed": seed, "bounds": bounds}
            yield from config_ranges(child, loc)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from config_ranges(child, f"{location}[{index}]")


def audit():
    if git("rev-parse", "HEAD").decode().strip() != BASE:
        raise ValueError("seed reservation baseline changed")
    tracked = set(git("ls-tree", "-r", "--name-only", BASE).decode().splitlines())
    roots = [name for name in ROOTS if (ROOT / name).is_dir()]
    command = ["rg", "--files", "--hidden", "--no-ignore", "-g", "!**/.git/**", "-g", "!**/node_modules/**",
               "-g", "!**/__pycache__/**", "-g", "!**/.venv/**", "-g", "!**/venv/**", *roots]
    paths = sorted(set(subprocess.check_output(command, cwd=ROOT, text=True).splitlines()))
    candidates, filenames, range_hits, prospective = [], [], [], []
    digest = hashlib.sha256()
    file_count = byte_count = configuration_count = 0
    for relative in paths:
        if relative in EXCLUDED or Path(relative).suffix not in SUFFIXES:
            continue
        if relative in NEW_PHASE_FILES and relative not in tracked:
            prospective.append(relative)
            continue
        path = ROOT / relative
        if path.is_symlink():
            raise ValueError(f"unresolved symlink in reservation scope: {relative}")
        raw = path.read_bytes()
        ref = {"path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        digest.update(json.dumps(ref, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        file_count += 1
        byte_count += len(raw)
        if PATTERN.search(relative.encode()):
            filenames.append(relative)
        if PATTERN.search(raw):
            # Do not expose lines, outcome values, or prediction fields.
            candidates.append(ref)
        if relative.startswith(("eval/", "configs/")) and path.suffix in {".yaml", ".yml", ".json"}:
            document = json.loads(raw) if path.suffix == ".json" else yaml.safe_load(raw)
            configuration_count += 1
            range_hits.extend({"path": relative, **hit} for hit in config_ranges(document))
    refs = git("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads", "refs/remotes").decode().splitlines()
    revisions = sorted({line.split()[1] for line in refs})
    objects = git("rev-list", "--objects", *revisions, "--", *roots).decode().splitlines()
    selected = []
    for line in objects:
        oid, _, relative = line.partition(" ")
        if relative and relative not in EXCLUDED and Path(relative).suffix in SUFFIXES:
            selected.append((oid, relative))
    history_hits, history_ranges = [], []
    history_hash = hashlib.sha256()
    history_bytes = 0
    child = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid, relative in selected:
            child.stdin.write((oid + "\n").encode())
            child.stdin.flush()
            header = child.stdout.readline().decode().strip().split()
            if len(header) != 3 or header[0] != oid or header[1] != "blob":
                raise ValueError("unresolved historical object")
            size = int(header[2])
            raw = child.stdout.read(size)
            if len(raw) != size or child.stdout.read(1) != b"\n":
                raise ValueError("truncated historical object")
            history_bytes += size
            history_hash.update(f"{oid} {relative} {size}\n".encode())
            if PATTERN.search(raw) or PATTERN.search(relative.encode()):
                history_hits.append({"git_blob": oid, "path": relative, "bytes": size})
            if relative.startswith(("eval/", "configs/")) and Path(relative).suffix in {".yaml", ".yml", ".json"}:
                document = json.loads(raw) if Path(relative).suffix == ".json" else yaml.safe_load(raw)
                history_ranges.extend({"git_blob": oid, "path": relative, **hit} for hit in config_ranges(document))
        child.stdin.close()
        if child.wait() != 0:
            raise ValueError("historical object reader failed")
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait()
    passed = not (candidates or filenames or range_hits or history_hits or history_ranges)
    return {
        "schema_version": "mise.research.contrast-recovery-v4-seed-reservation.v1",
        "status": "PASS" if passed else "UNRESOLVED_CANDIDATES_DO_NOT_EXECUTE",
        "base_research_commit": BASE, "reserved_diagnostic_seeds": list(SEEDS),
        "approved_for_nonstudy_diagnostics": passed,
        "approval_scope": "Freshness only for non-study commissioning; no study execution authority.",
        "confirmed_execution_collisions": [], "confirmed_model_seed_collisions": [],
        "unresolved_seed_candidates": candidates + history_hits + range_hits + history_ranges,
        "filename_candidates": filenames,
        "working_tree": {"files": file_count, "bytes": byte_count, "inventory_sha256": digest.hexdigest(),
                         "inventory_encoding": "SHA256 of per-file compact sorted-key JSON plus newline, sorted path order",
                         "configuration_range_documents": configuration_count},
        "reachable_history": {"refs": refs, "text_objects": len(selected), "bytes": history_bytes,
                              "inventory_sha256": history_hash.hexdigest(),
                              "inventory_encoding": "SHA256 of each git_blob + space + path + space + bytes + newline, rev-list order"},
        "scope": {"roots": roots, "suffixes": sorted(SUFFIXES), "protected_exclusions": sorted(EXCLUDED),
                  "prospective_new_files_excluded": prospective},
        "raw_text_search": "Exact delimited994001/994002 identity candidates only; no result/prediction JSON decoding or scientific aggregation.",
        "configuration_ranges": "Only eval/configs JSON/YAML decoded to inspect seed-range identity metadata.",
        "scientific_result_or_prediction_values_decoded": False,
        "models_or_simulators_imported": False,
        "study_execution_authorized": False,
        "limitations": ["Binary payload contents and unreachable/deleted external history are not searched.",
                        "A lexical candidate is unresolved, not automatically classified as an execution collision; any candidate blocks clearance."]}


if __name__ == "__main__":
    report = audit()
    print(json.dumps(report, indent=2, sort_keys=True))
    sys.exit(0 if report["status"] == "PASS" else 2)
