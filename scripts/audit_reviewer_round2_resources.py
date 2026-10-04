#!/usr/bin/env python3
"""Read-only historical metadata audit; emits NEW design metadata, never outcomes.

Uses Python's standard library plus safe YAML metadata parsing. No simulator,
model, tensor, GPU, scientific estimator, or legacy module is imported. The base
commit is immutable so repeated audits cannot contaminate historical execution.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import yaml

BASE = "000e0356926a20afac124aafaa574efbb5c46c91"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/research/reviewer_round2_experiment_d_seed_audit.json"
SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".md", ".csv", ".txt", ".log", ".py", ".toml", ".xml"}
SEED_ID = re.compile(r"(?i)(?:seed|source|train|test|validation)[_: /=-]*(\d{1,7})(?![\d.])")
INT = re.compile(r"(?<![\w.])(\d{1,7})(?![\w.])")
SEED_RANGE = re.compile(r"(?<![\w.])(\d{3,7})\s*(?:–|—|\.\.|through|to|-)\s*(\d{3,7})(?![\w.])")
PROTECTED = ["p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def compact(values: set[int]) -> list[list[int]]:
    spans: list[list[int]] = []
    for value in sorted(values):
        if spans and value == spans[-1][1] + 1:
            spans[-1][1] = value
        else:
            spans.append([value, value])
    return spans


def extract_seed_values(node: object, seed_context: bool = False) -> set[int]:
    """Extract structured seed lists/maps/ranges without inferring from outcomes.

    Range endpoints are inclusive. Numeric dictionary keys in seed containers
    represent IDs; unrelated scalar metrics inside per-seed records do not.
    Nested registry lists inherit seed context. YAML aliases/cycles are bounded.
    """
    values: set[int] = set()
    visited: set[tuple[int, bool]] = set()

    def integer(value: object) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return None

    def visit(value: object, context: bool) -> None:
        if isinstance(value, (dict, list, tuple)):
            marker = (id(value), context)
            if marker in visited:
                return
            visited.add(marker)
        if isinstance(value, dict):
            normalized = {str(k).lower().replace("-", "_"): v for k, v in value.items()}
            for key, atom in value.items():
                key_text = str(key).lower().replace("-", "_")
                key_number = integer(key)
                if context and key_number is not None:
                    values.add(key_number)
                key_is_seed = "seed" in key_text
                nested_registry = context and isinstance(atom, (dict, list, tuple)) and key_number is None
                visit(atom, key_is_seed or nested_registry)
            for key, first in normalized.items():
                if not (context or "seed" in key):
                    continue
                for start_word, end_word in [("first", "last"), ("start", "end"), ("min", "max")]:
                    words = key.split("_")
                    if start_word not in words:
                        continue
                    counterpart = "_".join(end_word if word == start_word else word for word in words)
                    a, b = integer(first), integer(normalized.get(counterpart))
                    if a is not None and b is not None and 0 <= b - a <= 20000:
                        values.update(range(a, b + 1))
        elif isinstance(value, (list, tuple)):
            for atom in value:
                visit(atom, context)
        elif context:
            number = integer(value)
            if number is not None:
                values.add(number)

    visit(node, seed_context)
    return values


def scanner_fixture_checks() -> list[str]:
    """Pure fixtures: neither study data nor simulator/model modules are used."""
    checks = []
    fixtures = [
        ("yaml_multiline_source_seeds", "source_seeds:\n  - 17001\n  - 17002\n", {17001, 17002}),
        ("yaml_nested_first_last", "seed_registry:\n  train:\n    first: 17001\n    last: 17004\n", set(range(17001, 17005))),
        ("yaml_start_end", "population:\n  seed_start: 18001\n  seed_end: 18003\n", {18001, 18002, 18003}),
        ("yaml_numeric_keys", "seed_records:\n  19001:\n    steps: 20000\n  '19002':\n    steps: 20001\n", {19001, 19002}),
        ("yaml_nested_seed_lists", "seed_registry:\n  train: [[21001, 21002], [21003]]\n  validation: [21004]\n", {21001, 21002, 21003, 21004}),
        ("yaml_alias_cycle", "seed_registry: &registry\n  seeds: [22001]\n  alias: *registry\n", {22001}),
    ]
    for name, raw, expected in fixtures:
        assert extract_seed_values(yaml.safe_load(raw)) == expected, name
        checks.append(name)
    assert extract_seed_values({"source_seeds": [23001, "23002"], "physical_count": 24000}) == {23001, 23002}
    checks.append("json_shared_extractor")
    return checks


def main() -> None:
    pure_fixture_checks = scanner_fixture_checks()
    rows = []
    for row in git("ls-tree", "-r", "--long", BASE).splitlines():
        info, path = row.split("\t", 1)
        mode, kind, blob, size = info.split()
        if kind != "blob":
            continue
        rows.append({"path": path, "blob": blob, "bytes": int(size)})
    selected = [r for r in rows if Path(r["path"]).suffix in SUFFIXES]
    assert not set(PROTECTED) & {r["path"] for r in selected}
    excluded_values: set[int] = set()
    semantic_values: set[int] = set()
    for row in rows:
        semantic_values.update(int(x) for x in SEED_ID.findall(row["path"]))
    excluded_values.update(semantic_values)
    range_rows = []
    inventory = []
    parse_errors = []
    structured_parsed_counts = {"json": 0, "yaml": 0, "yml": 0}
    yaml_parsed_paths = []
    seed_document_rows = []
    # Batched Git reads guarantee committed bytes, not a concurrently edited file.
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert proc.stdin is not None and proc.stdout is not None
    for row in selected:
        proc.stdin.write((row["blob"] + "\n").encode()); proc.stdin.flush()
        header = proc.stdout.readline().decode().split()
        raw = proc.stdout.read(int(header[2])); proc.stdout.read(1)
        text = raw.decode("utf-8", errors="replace")
        path = row["path"]
        found = {int(x) for x in SEED_ID.findall(path)}
        seed_line_count = 0
        for line in text.splitlines():
            if "seed" not in line.lower() and not SEED_ID.search(line):
                continue
            seed_line_count += 1
            found.update(int(x) for x in SEED_ID.findall(line))
            # Conservative number exclusion on seed-related prose/code lines.
            excluded_values.update(int(x) for x in INT.findall(line))
            for first, last in SEED_RANGE.findall(line):
                a, b = int(first), int(last)
                if 0 <= b - a <= 20000:
                    found.update(range(a, b + 1))
                    range_rows.append({"path": path, "first": a, "last": b})
        suffix = Path(path).suffix
        if suffix in {".json", ".yaml", ".yml"}:
            try:
                documents = [json.loads(text)] if suffix == ".json" else list(yaml.safe_load_all(text))
                for document in documents:
                    found.update(extract_seed_values(document))
                structured_parsed_counts[suffix[1:]] += 1
                if suffix != ".json":
                    yaml_parsed_paths.append(path)
            except (ValueError, TypeError, yaml.YAMLError) as error:
                parse_errors.append({"path": path, "error": str(error)})
        semantic_values.update(found)
        excluded_values.update(found)
        inventory.append({**row, "sha256": digest(raw), "seed_related_lines": seed_line_count, "seed_identifier_or_typed_values": sorted(found)})
        if seed_line_count and (path.startswith("eval/") or ("manifest" in path or "seed_audit" in path or "seed_reservation" in path) or path.startswith("paper/")):
            seed_document_rows.append(path)
    proc.stdin.close(); proc.wait()
    # Metadata used for arithmetic is checked against the SHA256 computed from
    # the committed Git blob above before it is parsed or used. Cache exact bytes.
    inventory_by_path = {row["path"]: row for row in inventory}
    timing_payload_verifications: dict[str, dict] = {}
    verified_cache: dict[str, object] = {}

    def verified_json(path: str) -> object:
        if path not in verified_cache:
            baseline = inventory_by_path[path]
            raw = (ROOT / path).read_bytes()
            current_digest = digest(raw)
            if current_digest != baseline["sha256"]:
                raise RuntimeError(f"Timing/metadata payload changed from base commit: {path}")
            timing_payload_verifications[path] = {"path": path, "baseline_blob": baseline["blob"], "baseline_sha256": baseline["sha256"], "working_sha256": current_digest, "byte_identical_to_committed_blob": True}
            verified_cache[path] = json.loads(raw)
        return verified_cache[path]
    # Allocation policy: next non-overlapping thousand-block after the completed
    # primary A/B population 12001..12030, excluding ALL scanned references, even
    # drafts/commissioning/fit seeds. This is not an outcome-selected range.
    block = 13001
    while set(range(block, block + 200)) & excluded_values:
        block += 1000
    d1 = list(range(block, block + 200))
    next_block = block + 1000
    while set(range(next_block, next_block + 50)) & excluded_values:
        next_block += 1000
    d2 = list(range(next_block, next_block + 50))
    records = []
    for family, prefix in [("vla", "artifacts/models/vla_planner_multiseed"), ("image_only", "artifacts/models/reviewer_useful_veto_v1/image_only")]:
        for seed in [42, 123, 2026, 3407, 7777]:
            p = f"{prefix}/seed_{seed}/training_provenance.json"
            d = verified_json(p); p0 = d["provenance"]
            recipe = p0.get("recipe", {})
            records.append({"family": family, "seed": seed, "path": p, "sha256": timing_payload_verifications[p]["baseline_sha256"], "seconds": d.get("training_wall_seconds", p0.get("training_wall_seconds")), "gpu": p0.get("gpu", p0.get("gpu_model")), "parameter_count": p0["parameter_count"], "epochs": recipe.get("epochs", p0.get("epochs")), "batch_size": recipe.get("batch_size", p0.get("batch_size")), "optimizer_updates": d.get("optimizer_updates"), "train_records_or_images": p0.get("train_images", sum(p0.get("train_only_class_counts", []))), "checkpoint_sha256": d.get("checkpoint_sha256", p0.get("checkpoint_sha256"))})
    a_sources = []
    a_parent = []
    a_continuations = []
    a_generation = []
    for r in rows:
        if re.fullmatch(r"artifacts/research/reviewer_useful_veto_recovery_v1/physical_states/source_\d+/source_\d+\.json", r["path"]):
            d = verified_json(r["path"])
            a_sources.append({"path": r["path"], "seed": d["seed"], "wall_seconds": d.get("wall_seconds"), "snapshots": [{"boundary": b["boundary"], "bytes": b.get("diagnostic_snapshot", {}).get("bytes")} for b in d.get("boundaries", [])]})
        if re.fullmatch(r"artifacts/research/reviewer_useful_veto_recovery_v1/physical_states/source_\d+/completion.json", r["path"]):
            d = verified_json(r["path"])
            prefix = str(Path(r["path"]).parent) + "/"
            continuation_paths = [p for p in inventory_by_path if p.startswith(prefix) and p.endswith("_continuation.json")]
            continuation_seconds = sum(verified_json(p).get("wall_seconds", 0) for p in continuation_paths)
            a_parent.append({"path": r["path"], "seed": d["seed"], "wall_seconds": d["telemetry"]["elapsed_seconds"], "continuation_seconds": continuation_seconds, "residual_without_continuation_seconds": d["telemetry"]["elapsed_seconds"] - continuation_seconds})
        if re.fullmatch(r"artifacts/research/reviewer_useful_veto_recovery_v1/physical_states/source_\d+/seed_\d+_boundary_[35]_.*_continuation.json", r["path"]):
            d = verified_json(r["path"])
            a_continuations.append({"path": r["path"], "wall_seconds": d.get("wall_seconds")})
        if re.fullmatch(r"artifacts/research/reviewer_useful_veto_recovery_v1/physical_states/source_\d+/seed_\d+_boundary_[35]_.*_state.json", r["path"]):
            d = verified_json(r["path"])
            a_generation.append({"path": r["path"], "wall_seconds": d.get("generation_wall_seconds")})
    b_workers = []
    b_parent = []
    for r in rows:
        if re.fullmatch(r"artifacts/research/vla_five_checkpoint_contrast_recovery_v[124]/episodes/seed_\d+_.*\.json", r["path"]):
            d = verified_json(r["path"])
            b_workers.append({"path": r["path"], "seconds": d.get("result", {}).get("wall_seconds"), "created_at": d.get("created_at"), "completed_at": d.get("completed_at")})
        if re.fullmatch(r"artifacts/research/vla_five_checkpoint_contrast_recovery_v[124]/worker_exits/seed_\d+_.*\.json", r["path"]):
            d = verified_json(r["path"])
            if d.get("returncode") == 0 and d.get("valid_completion"):
                b_parent.append({"path": r["path"], "seconds": d.get("wall_seconds")})
    def timing_summary(items: list[dict], key: str) -> dict:
        vals = [x[key] for x in items if isinstance(x[key], (int, float))]
        return {"count": len(vals), "sum_seconds": sum(vals), "min_seconds": min(vals), "arithmetic_mean_seconds": sum(vals) / len(vals), "max_seconds": max(vals)}
    snapshot_sizes = [b["bytes"] for r in a_sources for b in r["snapshots"] if isinstance(b["bytes"], int)]
    checkpoint_sizes = [r["bytes"] for r in rows if re.fullmatch(r"artifacts/models/(?:vla_planner_multiseed|reviewer_useful_veto_v1/image_only)/seed_\d+/checkpoint.pt", r["path"])]
    # Storage sums are committed metadata file sizes, not model deserialization.
    a_files = [r for r in rows if r["path"].startswith("artifacts/research/reviewer_useful_veto_recovery_v1/physical_states/")]
    b_files = [r for r in rows if re.match(r"artifacts/research/vla_five_checkpoint_contrast_recovery_v[124]/", r["path"])]
    a_residual = timing_summary(a_parent, "residual_without_continuation_seconds")
    vla_times = timing_summary([r for r in records if r["family"] == "vla"], "seconds")
    b_full_length = [r for r in b_parent if "_clean.json" in r["path"] or "_moderate.json" in r["path"]]
    b_full = timing_summary(b_full_length, "seconds")
    a_cont = timing_summary(a_continuations, "wall_seconds")
    b_all = timing_summary(b_parent, "seconds")
    collection_hours = [180 * a_residual["min_seconds"] / 3600, 180 * a_residual["arithmetic_mean_seconds"] * 1.25 / 3600, 180 * a_residual["max_seconds"] * 2 / 3600]
    d3_hours = [200 * a_cont["arithmetic_mean_seconds"] * .75 / 3600, 200 * a_cont["arithmetic_mean_seconds"] * 1.25 / 3600, 200 * a_cont["max_seconds"] * 2 / 3600]
    d1_fit_hours = [20 * vla_times[key] * (156 / 792) * factor / 3600 for key, factor in [("min_seconds", 1), ("arithmetic_mean_seconds", 1.25), ("max_seconds", 2)]]
    d2_fit_hours = [5 * vla_times[key] * factor / 3600 for key, factor in [("min_seconds", 1), ("arithmetic_mean_seconds", 1.25), ("max_seconds", 2)]]
    closed_900_hours = [900 * b_full["min_seconds"] / 3600, 900 * b_full["arithmetic_mean_seconds"] * 1.25 / 3600, 900 * b_all["max_seconds"] / 3600]
    training_allocation = [.5, 1, 2.5]
    inference_allocation = [.1, .4, 1]
    analysis_allocation = [.05, .25, 1]
    totals = [sum(component[i] for component in [collection_hours, d3_hours, closed_900_hours, training_allocation, inference_allocation, analysis_allocation]) for i in range(3)]
    output = {
        "schema_version": "mise.reviewer-round2.static-resource-seed-audit.v1", "status": "CANDIDATE_RESERVATION_NO_EXECUTION_AUTHORITY", "base_commit": BASE,
        "scope": "All committed eligible text at the v0.5 HEAD, including every committed protocol, manifest, historical registry and paper seed reference; filenames scanned too. JSON and safe-loaded YAML/YML seed lists/maps/ranges parsed with a shared recursive extractor, including multiline/nested registries and inclusive first/last/start/end/min/max ranges; seed-related prose/code lines and explicit ranges conservatively excluded. No external/unrecorded use can be ruled out.",
        "scientific_execution": False, "outcomes_used_for_intervention_selection": False, "protected_paths_opened_or_hashed": False,
        "protected_exclusions": PROTECTED, "committed_file_count": len(rows), "text_file_count": len(selected), "text_bytes": sum(r["bytes"] for r in selected), "structured_parse_errors": parse_errors,
        "metadata_parser_dependencies": ["Python_standard_library", "PyYAML_safe_load_all"], "pyyaml_version": yaml.__version__, "structured_parsed_counts": structured_parsed_counts, "yaml_parsed_paths": yaml_parsed_paths, "yaml_parse_errors": [row for row in parse_errors if Path(row["path"]).suffix in {".yaml", ".yml"}], "pure_scanner_fixture_checks_passed": pure_fixture_checks,
        "timing_payload_verification_count": len(timing_payload_verifications), "timing_payload_verifications": [timing_payload_verifications[path] for path in sorted(timing_payload_verifications)], "timing_payloads_all_byte_identical_to_baseline_before_use": True,
        "all_committed_research_protocols": [r["path"] for r in rows if r["path"].startswith("eval/research/")],
        "seed_bearing_protocol_manifest_registry_manuscript_paths": sorted(set(seed_document_rows)),
        "all_typed_or_identifier_seed_values": sorted(semantic_values), "all_conservatively_excluded_number_ranges": compact(excluded_values), "explicit_seed_context_ranges": range_rows,
        "allocation_policy": "Choose first collision-free 200-seed block starting x001 in successive thousand-blocks above prior primary A/B block ending 12030; then first separate collision-free 50-seed block starting at next thousand-block. Exclude fitting, smoke, draft and reference seeds conservatively as well as executed sources.",
        "d1_candidate_capacity_200": d1, "d1_preferred_180": {"train": d1[:100], "validation": d1[100:130], "final_test": d1[130:180], "unassigned_optional_capacity_not_replacements": d1[180:]},
        "d2_candidate_capacity_50": d2, "d2_preferred_30": d2[:30], "d2_optional_additional_20_not_replacements": d2[30:], "candidate_collisions": sorted((set(d1) | set(d2)) & excluded_values),
        "ten_training_provenance_records": records, "training_timing_summaries": {family: timing_summary([r for r in records if r["family"] == family], "seconds") for family in ["vla", "image_only"]},
        "recovered_a_source_metadata": a_sources, "recovered_a_source_timing": timing_summary(a_sources, "wall_seconds"),
        "recovered_a_parent_metadata": a_parent, "recovered_a_parent_timing": timing_summary(a_parent, "wall_seconds"), "recovered_a_parent_residual_without_continuations": a_residual,
        "recovered_a_generation_timing": timing_summary(a_generation, "wall_seconds"), "recovered_a_continuation_timing": timing_summary(a_continuations, "wall_seconds"),
        "b_worker_metadata": b_workers, "b_worker_timing": timing_summary(b_workers, "seconds"),
        "b_parent_lifecycle_metadata": b_parent, "b_parent_lifecycle_timing": timing_summary(b_parent, "seconds"),
        "b_parent_clean_moderate_lifecycle_timing": b_full,
        "storage": {"a_physical_metadata_and_images_bytes": sum(r["bytes"] for r in a_files), "a_physical_metadata_and_images_file_count": len(a_files), "a_diagnostic_snapshot_sizes_count": len(snapshot_sizes), "a_diagnostic_snapshot_bytes_min": min(snapshot_sizes), "a_diagnostic_snapshot_bytes_mean": sum(snapshot_sizes) / len(snapshot_sizes), "a_diagnostic_snapshot_bytes_max": max(snapshot_sizes), "ten_checkpoint_bytes": checkpoint_sizes, "b_worker_namespace_tracked_bytes": sum(r["bytes"] for r in b_files)},
        "precision_planning_not_outcome_analysis": [{"n_test_sources": n, "worst_case_95_percent_normal_rate_half_width_pp": 100 * 1.96 * math.sqrt(0.25 / n), "zero_events_exact_one_sided_95_percent_upper_rate_percent": 100 * (1 - 0.05 ** (1 / n))} for n in [30, 40, 50, 60]],
        "resource_planning_not_benchmarks": {"scenario_order": ["LOW", "EXPECTED", "HIGH"], "collection_180_hours": collection_hours, "d3_200_continuations_hours": d3_hours, "d1_20_fits_core_hours": d1_fit_hours, "d2_5_fits_core_hours": d2_fit_hours, "all_25_fits_allocated_hours": training_allocation, "boundary_35000_calls_allocated_hours": inference_allocation, "d2_900_episodes_hours": closed_900_hours, "d2_1500_episodes_hours": [h * 5 / 3 for h in closed_900_hours], "analysis_allocated_hours_unbenchmarked": analysis_allocation, "sequential_total_900_case_hours": totals, "primary_storage_GB": [85, 95, 110], "source_snapshots_180_GB": 180 * 2 * sum(snapshot_sizes) / len(snapshot_sizes) / 1e9, "off_host_backup_GB_additional": [85, 95, 110], "formula_and_assumptions_document": "docs/research/reviewer-round2-experiment-d-resource-audit.md", "not_included": ["development_and_pure_test_work", "author_review_waits", "commissioning_not_yet_authorized", "outages_and_native_crash_recovery", "extra_branch_snapshots", "dense_three_camera_video"]},
        "inventory": inventory,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: output[key] for key in ["text_file_count", "text_bytes", "structured_parse_errors", "d1_preferred_180", "d2_preferred_30", "candidate_collisions", "training_timing_summaries", "recovered_a_source_timing", "b_worker_timing", "storage"]}, indent=2))


if __name__ == "__main__":
    main()
