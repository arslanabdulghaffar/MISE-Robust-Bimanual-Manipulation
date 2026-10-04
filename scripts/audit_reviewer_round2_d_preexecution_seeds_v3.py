#!/usr/bin/env python3
"""Full committed-history seed audit after accepted non-study commissioning.

Static stdlib + safe YAML metadata only. Historical V2 is imported unchanged for
parsing and lifecycle checks, never invoked as its old-baseline scan. Every
reachable path/blob identity is rescanned; no commit or D prefix is exempted.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8"
PREVIOUS = "eb409ac1fd7b27116512f2ca32d2883b9d1cde5c"
OLD = "scripts/audit_reviewer_round2_d_preexecution_seeds_v2.py"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1"
RECOVERY = PREFIX + "/recovery_v2"
MODEL = RECOVERY + "/training_smoke"
AUDIT_PATH = RECOVERY + "/seed_audit_v3.json"
STATUS = "PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE"
SCIENCE_ROOTS = ("data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1",
                 "artifacts/research/reviewer_round2_experiment_d_v1")
FLAGS = ("execution_authorized", "training_authorized", "study_collection_authorized",
         "model_inference_authorized", "scientific_analysis_authorized")
CELLS = ("P0", "P1", "V0", "V1", "D2_augmented")
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
# These exact approved files are specifications/summary metadata, not runtime
# source observations. Their exemption requires the exact approved Git blob.
NEW_SPECIFICATIONS = tuple("""
artifacts/research/reviewer_round2_experiment_d_preexecution_verification_v2.json
docs/research/reviewer-round2-experiment-d-recovery-authority-v2.txt
docs/research/reviewer-round2-experiment-d-recovery-v2.md
eval/research/reviewer_round2_d2_commissioning_v2.yaml
eval/research/reviewer_round2_d_models_commissioning_v2.yaml
eval/research/reviewer_round2_d_source_freeze_v2.json
scripts/audit_reviewer_round2_d_preexecution_seeds_v2.py
scripts/commission_reviewer_round2_d_models.py
scripts/commission_reviewer_round2_d_models_v2.py
scripts/prepare_reviewer_round2_d_protocol_v2.py
scripts/prepare_reviewer_round2_d_recovery_authority.py
scripts/run_reviewer_round2_d_model_commissioning_v2.py
scripts/test_reviewer_round2_d_preexecution.py
scripts/verify_reviewer_round2_d_preexecution_v2.py
tests/test_reviewer_round2_d_commissioning_path_repair.py
tests/test_reviewer_round2_d_models_v2_witness.py
tests/test_reviewer_round2_d_preexecution_seeds_v2.py
tests/test_verify_reviewer_round2_d_preexecution_v2.py
""".split())
NEW_SUMMARIES = (PREFIX + "/d2_commissioning.json",) + tuple(RECOVERY + "/" + name for name in (
    "artifact_inventory_v2.json", "model_parent/exit.json", "model_parent/launch.json",
    "model_parent/stderr.log", "model_parent/stdout.log", "operational_integrity_v2.json",
    "provenance_preparation_failure_v2.json", "pure_tests_v2.json", "seed_audit_refresh_after_d2_v2.json",
    "seed_audit_v2.json"))
APPROVED_MODIFICATIONS = frozenset(("scripts/commission_reviewer_round2_d_models.py",
                                   "scripts/test_reviewer_round2_d_preexecution.py"))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def require(value, message):
    if not value:
        raise RuntimeError("SEED_AUDIT_V3_STOP: " + message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_previous():
    path = ROOT / OLD
    require(path.read_bytes() == git("show", f"{BASE}:{OLD}"), "Historical V2 auditor changed")
    spec = importlib.util.spec_from_file_location("d_seed_audit_v2_preserved", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def d2_paths():
    return {f"{PREFIX}/d2/seed_{seed}_{'original' if index < 3 else 'augmented'}_fit_42_contrast_"
            f"{str((1., .5, .25)[index % 3]).replace('.', 'p')}/{name}": seed
            for index, seed in enumerate(range(1000013, 1000019))
            for name in ("claim.json", "completion.json", "episode.json", "parent_exit.json",
                         "started.json", "stderr.log", "stdout.log")}


def model_paths():
    result = {f"{MODEL}/{cell}/{name}" for cell in CELLS
              for name in [*(f"epoch_{epoch:02d}.json" for epoch in range(1, 13)),
                           "training_plan.json", "training_provenance.json"]}
    result |= {f"{MODEL}/inference_{cell}.json" for cell in CELLS}
    result |= {f"{MODEL}/{name}" for name in ("commissioning_v2.json", "model_commissioning.json",
               "synthetic_fixtures/boundary_manifest.json", "synthetic_fixtures/progress_manifest.json",
               "witness/live_events.jsonl", "witness/live_witness.json")}
    result |= {f"{MODEL}/witness/initialization_seed_{seed}.json" for seed in FIT_SEEDS}
    result |= {f"{MODEL}/synthetic_fixtures/synthetic-{seed}-{boundary}-{assignment}.png"
               for seed in (1000019, 1000020) for boundary in (3, 5) for assignment in ("sham", "disturbance")}
    result |= {f"{MODEL}/synthetic_fixtures/synthetic-{seed}-progress-{phase}.png"
               for seed in (1000021, 1000022) for phase in range(1, 7)}
    return result


def validate_change_set(changes):
    expected_additions = (set(NEW_SPECIFICATIONS) - APPROVED_MODIFICATIONS) | set(NEW_SUMMARIES) | set(d2_paths()) | model_paths()
    actual_additions = {path for status, path in changes if status == "A"}
    actual_modifications = {path for status, path in changes if status == "M"}
    require(all(status in ("A", "M") for status, _ in changes), "Unexpected historical deletion/rename")
    require(actual_additions == expected_additions, "Recovery commit additions differ from explicit reviewed paths: " +
            repr(sorted(actual_additions ^ expected_additions)))
    require(actual_modifications == APPROVED_MODIFICATIONS, "Recovery modification scope differs")


def classify(path, oid, values, exemptions, accepted, science, nonstudy):
    if (path, oid) in exemptions:
        return {"classification": exemptions[path, oid], "scientific_conflicts": [], "nonstudy_conflicts": []}
    if (path, oid) in accepted:
        kind, owners = accepted[path, oid]
        return {"classification": kind, "scientific_conflicts": sorted(set(values) & science),
                "nonstudy_conflicts": sorted((set(values) & nonstudy) - set(owners))}
    return {"classification": "OTHER_HISTORICAL_REFERENCE", "scientific_conflicts": sorted(set(values) & science),
            "nonstudy_conflicts": sorted(set(values) & nonstudy)}


def baseline_reader(current):
    def read(path, expected=None):
        require(path in current, "Evidence not committed at accepted baseline: " + path)
        raw = git("show", f"{BASE}:{path}")
        require((ROOT / path).read_bytes() == raw, "Committed evidence changed: " + path)
        require(expected is None or sha(raw) == expected, "Bound evidence hash mismatch: " + path)
        return raw, {"path": path, "blob": current[path]["blob"], "sha256": sha(raw), "bytes": len(raw)}
    return read


def validate_synthetic_manifest(document, kind):
    expected_schema = "mise.D.boundary.records.v1" if kind == "boundary" else "mise.D.synthetic.progress.records.v1"
    seeds, count = ({1000019, 1000020}, 8) if kind == "boundary" else ({1000021, 1000022}, 36)
    require(document.get("purpose") == "NON_STUDY_COMMISSIONING" and document.get("schema") == expected_schema,
            "Synthetic manifest identity mismatch")
    rows = document.get("records", [])
    require(len(rows) == count and {row.get("source_seed") for row in rows} == seeds,
            "Synthetic manifest population mismatch")
    require(all(row.get("synthetic_fixture") is True for row in rows), "Non-synthetic row in accepted random fixtures")
    require(len({row.get("record_id") for row in rows}) == count, "Duplicate synthetic record identity")
    return rows


def accepted_recovery(v2, current, read):
    # V2 lifecycle validation is intentionally still bound to its genuine eb409ac
    # authority. It checks the exact six reserved workers without reading scores.
    d2 = v2.verify_current_authorized_d2()
    require(d2["status"] == "PASS_EXACT_AUTHOR_APPROVED_POST_BASELINE_D2_USE", "Accepted D2 population incomplete")
    for path in d2_paths():
        read(path)
    envelope_raw, envelope_binding = read(MODEL + "/commissioning_v2.json")
    envelope = json.loads(envelope_raw)
    require(envelope.get("status") == "PASS_NON_STUDY_ONLY" and envelope.get("purpose") == "NON_STUDY_COMMISSIONING"
            and envelope.get("training_fits") == 5 and envelope.get("inference_calls") == 200
            and envelope.get("scientific_result") is False and envelope.get("scientific_data_roots_absent") is True,
            "Accepted model envelope changed")
    parent_raw, parent_binding = read(RECOVERY + "/model_parent/exit.json")
    parent = json.loads(parent_raw)
    require(parent.get("status") == "PASS" and parent.get("exit_code") == 0 and parent.get("worker_reaped") is True
            and parent.get("timed_out") is False and parent.get("no_retry") is True
            and parent.get("scientific_execution") is False and parent.get("result") ==
            {"path": envelope_binding["path"], "sha256": envelope_binding["sha256"]}, "Accepted model parent changed")
    for kind in ("boundary", "progress"):
        raw, _ = read(f"{MODEL}/synthetic_fixtures/{kind}_manifest.json")
        for row in validate_synthetic_manifest(json.loads(raw), kind):
            require(row["native_image"] in model_paths(), "Synthetic PNG escaped exact accepted fixture paths")
            read(row["native_image"], row["native_image_sha256"])
    # All exact accepted model metadata/fixture blobs must exist unchanged. No
    # checkpoints are read or loaded, and no losses/predictions are interpreted.
    for path in model_paths():
        read(path)
    return {"d2_lifecycle": d2, "model_envelope": envelope_binding, "model_parent": parent_binding,
            "accepted_d2_environment_seeds": sorted(v2.D2), "accepted_synthetic_fixture_ids": sorted(v2.SYNTHETIC),
            "synthetic_fits": 5, "synthetic_inference_calls": 200,
            "synthetic_ids_are_environment_seeds": False, "commissioning_rerun_authorized": False,
            "outcomes_interpreted": False}


def scan():
    require(git("rev-parse", "HEAD").decode().strip() == BASE, "Expected current approved baseline 4ba2a2a")
    require(not git("diff", "--name-only", BASE, "--").strip(), "Existing tracked files changed during metadata-only phase")
    v2 = load_previous()
    changes = [line.split("\t", 1) for line in git("diff", "--name-status", PREVIOUS, BASE).decode().splitlines()]
    validate_change_set(changes)
    current, previous, design = v2.tree(BASE), v2.tree(PREVIOUS), v2.tree(v2.DESIGN)
    read = baseline_reader(current)
    paths = git("diff", "--name-only", "--diff-filter=A", v2.DESIGN_PARENT, v2.DESIGN).decode().splitlines()
    require(len(paths) == 12, "Original design package changed")
    exemptions = {(p, design[p]["blob"]): "EXACT_APPROVED_DESIGN_RESERVATION" for p in paths}
    for p in v2.IMPLEMENTATION_SPECIFICATIONS + v2.SUMMARY_METADATA:
        exemptions[p, previous[p]["blob"]] = "EXACT_APPROVED_PREVIOUS_SPECIFICATION_OR_SUMMARY"
    exemptions[v2.FIRST_PNG, previous[v2.FIRST_PNG]["blob"]] = "PRESERVED_RANDOM_FIXTURE_NOT_ENVIRONMENT_USE"
    for p in NEW_SPECIFICATIONS + NEW_SUMMARIES:
        read(p)
        exemptions[p, current[p]["blob"]] = "EXACT_APPROVED_RECOVERY_SPECIFICATION_OR_SUMMARY"
    old_accepted, collection = v2.accepted_lifecycle(previous)
    accepted = {key: ("ACCEPTED_NONSTUDY_COLLECTION_EXECUTION", {owner}) for key, owner in old_accepted.items()}
    recovery = accepted_recovery(v2, current, read)
    for p, owner in d2_paths().items():
        accepted[p, current[p]["blob"]] = ("ACCEPTED_NONSTUDY_D2_EXECUTION", {owner})
    for p in model_paths():
        accepted[p, current[p]["blob"]] = ("ACCEPTED_SYNTHETIC_RANDOM_FIXTURE_COMMISSIONING", v2.SYNTHETIC)
    extract = v2.load_extractor()
    commits = git("rev-list", BASE).decode().splitlines()
    history = {}
    for commit in commits:
        for path, entry in v2.tree(commit).items():
            history[path, entry["blob"]] = entry
    errors, scientific_hits, nonstudy_hits, filename_conflicts, inventory, mentions = [], [], [], [], [], []
    unique, structured = {}, {"json": 0, "yaml": 0, "yml": 0, "jsonl_seed_bearing": 0}
    nonstudy = v2.COLLECTION | v2.D2 | v2.SYNTHETIC
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for (path, oid), entry in sorted(history.items()):
            filename_values = {int(value) for value in v2.SEED.findall(path)}
            result = classify(path, oid, filename_values, exemptions, accepted, v2.SCIENCE, nonstudy)
            if result["scientific_conflicts"] or result["nonstudy_conflicts"]:
                filename_conflicts.append({**entry, **result})
            suffix = Path(path).suffix
            if suffix not in v2.SUFFIXES:
                continue
            key = oid, suffix
            if key not in unique:
                process.stdin.write((oid + "\n").encode()); process.stdin.flush()
                header = process.stdout.readline().decode().split()
                raw = process.stdout.read(int(header[2])); process.stdout.read(1)
                try:
                    values = v2.parse_seed_values("payload" + suffix, raw, extract)
                    if suffix[1:] in structured:
                        structured[suffix[1:]] += 1
                    if suffix == ".jsonl" and b"seed" in raw.lower():
                        structured["jsonl_seed_bearing"] += 1
                except (ValueError, TypeError, yaml.YAMLError) as error:
                    values = set(); errors.append({"path": path, "blob": oid, "error": str(error)})
                unique[key] = {"values": values, "sha256": sha(raw), "bytes": len(raw)}
            content = unique[key]
            values = filename_values | content["values"]
            result = classify(path, oid, values, exemptions, accepted, v2.SCIENCE, nonstudy)
            row = {**entry, "sha256": content["sha256"], "seed_values": sorted(values), **result}
            inventory.append(row)
            if result["scientific_conflicts"]: scientific_hits.append(row)
            if result["nonstudy_conflicts"]: nonstudy_hits.append(row)
            if values & (v2.SCIENCE | nonstudy):
                mentions.append({"path": path, "blob": oid, "seed_values": sorted(values & (v2.SCIENCE | nonstudy)),
                                 "classification": result["classification"]})
    finally:
        process.stdin.close(); process.wait()
    occupied = [p for p in SCIENCE_ROOTS if (ROOT / p).exists()]
    passed = not (errors or scientific_hits or nonstudy_hits or filename_conflicts or occupied)
    return {"schema_version": "mise.reviewer-round2.d-preexecution-seed-audit.v3", "base_commit": BASE,
            "status": STATUS if passed else "STOP_COLLISION_OR_INCOMPLETE_COVERAGE",
            "scope": "All committed filenames and every reachable historical commit-tree path/blob identity at 4ba2a2a; full Git text/configuration parse with stdlib and safe YAML. Exact approved reservation/summary blobs are not execution. Accepted commissioning is explicitly used, not claimed unused. External or unrelated uncommitted history is not available.",
            "previous_baseline": PREVIOUS, "reviewed_recovery_commit_changes": changes,
            "reachable_commit_count": len(commits), "current_committed_file_count": len(current),
            "historical_path_blob_count": len(history), "history_text_path_blob_count": len(inventory),
            "history_unique_text_blob_count": len({oid for oid, suffix in unique}),
            "history_unique_text_bytes": sum({oid: entry["bytes"] for (oid, suffix), entry in unique.items()}.values()),
            "structured_counts": structured, "structured_parse_errors": errors,
            "scientific_prior_use_or_unresolved_reference_hits": scientific_hits,
            "nonstudy_unapproved_reference_hits": nonstudy_hits, "historical_filename_conflicts": filename_conflicts,
            "scientific_output_roots_present": occupied, "scientific_capacity_seeds": sorted(v2.SCIENCE),
            "scientific_population": {"d1_train": list(range(14001, 14101)), "d1_validation": list(range(14101, 14131)),
                "d1_final_test": list(range(14131, 14181)), "d1_unused_capacity": list(range(14181, 14201)),
                "d2_environments": list(range(15001, 15031)), "d2_unused_capacity": list(range(15031, 15051))},
            "unused_capacity_is_replacement": False, "reallocated_seeds": [],
            "accepted_collection": collection, "accepted_recovery": recovery,
            "accepted_collection_environment_count": 12, "accepted_d2_environment_count": 6,
            "accepted_synthetic_fixture_identity_count": 4, "d2_ids_unused_at_committed_baseline": False,
            "exact_approved_reference_exemptions": [{"path": p, "blob": oid, "classification": kind}
                for (p, oid), kind in sorted(exemptions.items())],
            "accepted_runtime_path_blob_bindings": [{"path": p, "blob": oid, "classification": kind,
                "allowed_nonstudy_source_ids": sorted(owners)} for (p, oid), (kind, owners) in sorted(accepted.items())],
            "protected_paths": sorted(v2.PROTECTED), "protected_paths_opened_or_hashed": False,
            "scientific_execution_authorized": False, "models_or_simulators_imported": False,
            "checkpoints_loaded": False, "prior_scientific_or_nonstudy_outcomes_analyzed": False,
            "reservation_and_execution_mentions": mentions, "inventory": inventory}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write-new", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / AUDIT_PATH
    require(not args.write_new or not path.exists(), "Never overwrite an audit")
    report = scan()
    require(report["status"] == STATUS, "Collision or coverage gap: " + json.dumps({k: report[k] for k in
            ("structured_parse_errors", "scientific_prior_use_or_unresolved_reference_hits",
             "nonstudy_unapproved_reference_hits", "historical_filename_conflicts", "scientific_output_roots_present")}))
    if args.write_new:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write((json.dumps(report, indent=2, sort_keys=True) + "\n").encode()); stream.flush(); os.fsync(stream.fileno())
    if args.check:
        require(json.loads(path.read_text()) == report, "Saved V3 audit differs from full reconstruction")
    print(json.dumps({k: report[k] for k in ("status", "base_commit", "reachable_commit_count",
          "history_unique_text_blob_count", "history_unique_text_bytes", "structured_counts",
          "structured_parse_errors", "scientific_prior_use_or_unresolved_reference_hits",
          "nonstudy_unapproved_reference_hits", "historical_filename_conflicts",
          "accepted_collection_environment_count", "accepted_d2_environment_count",
          "accepted_synthetic_fixture_identity_count", "scientific_output_roots_present")}, indent=2))


if __name__ == "__main__":
    main()
