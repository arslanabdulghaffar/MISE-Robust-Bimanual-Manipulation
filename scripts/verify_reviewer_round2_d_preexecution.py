#!/usr/bin/env python3
"""Metadata-only final D preparation verifier; never authorizes an experiment.

Reads hashes, authority, lifecycle and commissioning provenance, never loads a
checkpoint, constructs an environment or computes a scientific outcome metric.
The report is append-only and scientific output directories must remain absent.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import subprocess

import yaml

from mise.reviewer_round2_d_authority import (
    ROOT, BASE, COMMISSION_ROOT, FLAGS, canonical_worker_output, repo_path,
    sha256, verify_completion, write_new,
)

FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1", "D2_augmented")
HEAD_KEYS = {"fusion.4.weight", "fusion.4.bias"}
TESTS = {
    "tests/test_reviewer_round2_experiment_d_design.py", "tests/test_reviewer_round2_d_preexecution_seeds.py",
    "tests/test_reviewer_round2_d_collection.py", "tests/test_reviewer_round2_d_models.py",
    "tests/test_reviewer_round2_d_analysis.py", "tests/test_seal_reviewer_round2_d_data.py",
    "tests/test_reviewer_round2_d_registry.py", "tests/test_verify_reviewer_round2_d_preexecution.py",
    "tests/test_prepare_reviewer_round2_d_provenance.py",
}
FINAL_PROTOCOL = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
SCIENTIFIC_ROOTS = {"data/reviewer_round2_experiment_d_v1",
                    "artifacts/models/reviewer_round2_experiment_d_v1",
                    "artifacts/research/reviewer_round2_experiment_d_v1"}
PROTECTED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
             "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}


def require(condition, message):
    if not condition:
        raise RuntimeError("PREEXECUTION_VERIFICATION_FAILED: " + message)


def hash_mapping(mapping):
    require(isinstance(mapping, dict) and bool(mapping), "Missing source/asset hash mapping")
    for name, expected in mapping.items():
        require(str(repo_path(name).relative_to(ROOT)) not in PROTECTED, "Protected unrelated file must not be hashed")
        require(sha256(repo_path(name)) == expected, f"Bound source/asset bytes changed: {name}")


def read_bound(descriptor, *, commissioning=False, yaml_document=False):
    require(isinstance(descriptor, dict) and {"path", "sha256"} <= descriptor.keys(), "Bound descriptor required")
    path = repo_path(descriptor["path"])
    require(str(path.relative_to(ROOT)) not in PROTECTED, "Protected unrelated file must not be opened")
    if commissioning:
        require(path.is_relative_to(COMMISSION_ROOT), "Commissioning artifact outside isolated namespace")
    require(sha256(path) == descriptor["sha256"], f"Descriptor bytes changed: {descriptor['path']}")
    raw = path.read_text()
    data = yaml.safe_load(raw) if yaml_document else json.loads(raw)
    require(sha256(path) == descriptor["sha256"], "Metadata changed while reading")
    return data


def verify_disabled(document):
    require(document.get("status") == "READY_FOR_AUTHOR_EXECUTION_REVIEW", "Final review-only status required")
    require(all(document.get(flag) is False for flag in set(FLAGS.values())), "All five scientific flags must be false")


def verify_seed_audit(audit):
    require(audit.get("base_commit") == BASE and
            audit.get("status") == "PASS_SCIENTIFIC_RESERVATIONS_AND_NONSTUDY_IDS_DISJOINT", "Seed audit did not pass at approved base")
    for field in ("scientific_prior_use_or_unresolved_reference_hits", "scientific_filename_hits",
                  "nonstudy_candidate_prior_reference_hits", "structured_parse_errors"):
        require(audit.get(field) == [], f"Seed audit unresolved issue: {field}")
    for field, expected in (("commissioning_collection_seeds", range(1000001,1000013)),
                            ("commissioning_d2_seeds", range(1000013,1000019)),
                            ("commissioning_synthetic_source_seeds", range(1000019,1000023))):
        require(audit.get(field) == list(expected), "Non-study reservation changed")
    require(audit.get("scientific_capacity_seeds") == list(range(14001,14201))+list(range(15001,15051)),
            "Scientific capacity reservation changed")
    require(audit.get("protected_paths_opened_or_hashed") is False, "Protected unrelated files were inspected")


def verify_tests(report, source_hashes):
    require(report.get("purpose") == "PURE_SYNTHETIC_VALIDATION" and report.get("status") == "PASS", "Pure tests did not pass")
    for field in ("scientific_data_loaded", "scientific_execution", "native_environment_construction", "model_training_or_inference"):
        require(report.get(field) is False, f"Pure test isolation not established: {field}")
    results = report.get("results", [])
    require(len(results) == len(TESTS) and {r.get("test") for r in results} == TESTS, "Final pure test suite incomplete or duplicated")
    total = 0
    for row in results:
        require(row.get("passed") is True and row.get("return_code") == 0 and
                type(row.get("count")) is int and row["count"] > 0, "A pure test file did not pass")
        name = row["test"]
        require(row.get("source_sha256") == source_hashes.get(name) == sha256(repo_path(name)),
                "Tests no longer match their passing source freeze")
        total += row["count"]
    require(report.get("test_count") == total, "Pure test count does not reconcile")
    return total


def verify_stage_authority(entry, final):
    authority = read_bound(entry["authority"], yaml_document=True)
    require(authority.get("purpose") == "NON_STUDY_COMMISSIONING" and
            authority.get("commissioning_authorized") is True, "Commissioning authority missing")
    require(all(authority.get(flag) is False for flag in set(FLAGS.values())), "Stage authority enables science")
    hashes = {**final["source_sha256"], **final["asset_sha256"]}
    for field in ("source_sha256", "asset_sha256"):
        hash_mapping(authority[field])
        require(all(hashes.get(path) == digest for path, digest in authority[field].items()),
                "Earlier commissioning authority disagrees with final source/asset freeze")
    for package, expected in authority.get("versions", {}).items():
        require(importlib.metadata.version(package) == expected == final.get("versions", {}).get(package),
                "Commissioning/final runtime version mismatch")
    require(authority.get("seed_audit") == final["seed_audit"], "Commissioning seed audit differs from final freeze")
    expected_ids = {"collection": list(range(1000001,1000013)), "d2": list(range(1000013,1000019)),
                    "synthetic": list(range(1000019,1000023))}
    require(authority.get("commissioning_seeds") == expected_ids, "Stage uses a different non-study population")
    return authority


def verify_workers(report, authority, descriptor, kind):
    require(report.get("purpose") == "NON_STUDY_COMMISSIONING" and report.get("status") == "PASS" and
            report.get("scientific_conclusions") is False, "Worker commissioning report failed")
    require(report.get("protocol") == descriptor["path"] and report.get("protocol_sha256") == descriptor["sha256"],
            "Worker commissioning report binds another authority")
    seeds = list(range(1000001,1000013)) if kind == "collection" else list(range(1000013,1000019))
    workers = report.get("workers", [])
    require([row.get("seed") for row in workers] == seeds, "Every assigned non-study worker must pass exactly once in order")
    for row in workers:
        seed = row["seed"]
        case = {} if kind == "collection" else authority["d2_cases"][str(seed)]
        directory = canonical_worker_output("commissioning", kind, seed, **case)
        parent_path = directory / "parent_exit.json"
        require(repo_path(row["parent_exit"]) == parent_path and row.get("operational_status") == "PASS", "Worker parent path/status mismatch")
        parent = read_bound({"path": row["parent_exit"], "sha256": row["sha256"]}, commissioning=True)
        claim = json.loads((directory / "claim.json").read_text())
        require(claim.get("status") == "ASSIGNED" and claim.get("no_retry") is True,
                "Original exclusive no-retry claim is missing")
        require(parent.get("seed") == seed and parent.get("status") == "GENERATED" and parent.get("exit_code") == 0 and
                parent.get("worker_reaped") is True and parent.get("completion_verified") is True and
                parent.get("no_retry") is True and parent.get("failure") is None, "Worker lacks successful normal reaped exit")
        identity = {"seed": seed, "mode": "commissioning", "purpose": "NON_STUDY_COMMISSIONING",
                    "protocol_sha256": descriptor["sha256"], **case}
        require(parent.get("verified") == verify_completion(directory, identity, kind), "Parent completion/result hash binding changed")
    return len(workers)


def verify_initialization(initialization):
    require(set(initialization) == {str(s) for s in FIT_SEEDS}, "All five fitting-seed initialization checks required")
    for row in initialization.values():
        require(row.get("shared_equal") is True and row.get("within_target_heads_equal") is True,
                "Shared initialization attestation failed")
        hashes = row["tensor_hashes"]
        require(set(hashes) == set(CELLS[:4]), "Four initialized D1 cells required")
        for cell in CELLS[:4]:
            require(HEAD_KEYS < hashes[cell].keys(), "Head and shared tensor hashes required")
            require(all(isinstance(h, str) and len(h) == 64 and all(c in "0123456789abcdef" for c in h)
                        for h in hashes[cell].values()), "Malformed tensor hash")
        shared = {k:v for k,v in hashes["P0"].items() if k not in HEAD_KEYS}
        require(all({k:v for k,v in panel.items() if k not in HEAD_KEYS} == shared for panel in hashes.values()),
                "Actual shared tensor hashes disagree")
        require(hashes["P0"] == hashes["P1"] and hashes["V0"] == hashes["V1"], "Within-target heads disagree")
        require(row.get("parameter_counts") == {"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338},
                "D1 head/parameter contract changed")


def verify_models(report, authority_descriptor):
    require(report.get("purpose") == "NON_STUDY_COMMISSIONING" and report.get("status") == "PASS_NON_STUDY_ONLY" and
            report.get("scientific_result") is False, "Model commissioning incomplete or scientific")
    verify_initialization(report["shared_initialization"])
    require(set(report.get("fits", {})) == set(CELLS) and set(report.get("inference", {})) == set(CELLS),
            "Five synthetic fitted families and inference checks required")
    for cell, row in report["fits"].items():
        checkpoint = repo_path(row["checkpoint"])
        require(checkpoint.is_relative_to(COMMISSION_ROOT) and row.get("status") == "complete" and
                sha256(checkpoint) == row["sha256"], "Synthetic fit checkpoint missing, changed or uncompleted")
        provenance = json.loads((checkpoint.parent / "training_provenance.json").read_text())
        require(provenance.get("status") == "complete" and provenance.get("purpose") == "NON_STUDY_COMMISSIONING" and
                provenance.get("scientific_result") is False and provenance.get("test_images_accessed") is False and
                provenance.get("cell") == cell and provenance.get("fit_seed") == 42 and provenance.get("epochs") == 12 and
                provenance.get("checkpoint_sha256") == row["sha256"] and
                provenance.get("protocol_sha256") == authority_descriptor["sha256"], "Synthetic training provenance mismatch")
        require(provenance.get("best_epoch") == row["best_epoch"] and 1 <= row["best_epoch"] <= 12 and
                provenance.get("optimizer_updates") == row["optimizer_updates"] and row["optimizer_updates"] > 0,
                "Synthetic training completion accounting mismatch")
        require([epoch.get("epoch") for epoch in provenance.get("epochs_recorded", [])] == list(range(1,13)),
                "Every synthetic fit must retain all twelve epoch records")
        inference = report["inference"][cell]
        require(inference.get("records") == 40 and
                repo_path(inference["output"]).is_relative_to(COMMISSION_ROOT) and
                sha256(repo_path(inference["output"])) == inference["sha256"], "Synthetic inference grid/schema artifact mismatch")
    return len(report["fits"])


def verify_inventory(inventory):
    require(inventory.get("schema") == "mise.D.artifact-inventory.v1", "Unknown artifact inventory schema")
    entries, seen = inventory.get("artifacts", []), set()
    require(entries, "Empty archival inventory")
    for row in entries:
        path = repo_path(row["path"])
        require(str(path.relative_to(ROOT)) not in PROTECTED, "Protected unrelated payload must not be inventoried")
        require(str(path) not in seen, "Duplicate archival payload")
        seen.add(str(path))
        require(row.get("payload_scope") in ("NON_STUDY_COMMISSIONING", "IMPLEMENTATION_PROVENANCE"),
                "Inventory must not relabel scientific payloads")
        if row["payload_scope"] == "NON_STUDY_COMMISSIONING":
            require(path.is_relative_to(COMMISSION_ROOT), "Non-study payload outside commissioning namespace")
        require(not any(path.is_relative_to(ROOT / root) for root in SCIENTIFIC_ROOTS), "Scientific artifact in preparation inventory")
        require(path.stat().st_size == row["bytes"] and sha256(path) == row["sha256"], "Archived payload hash/size mismatch")
    return len(entries)


def historical_changes():
    raw = subprocess.check_output(["git", "diff", "--name-status", BASE, "--"], cwd=ROOT, text=True)
    return [line for line in raw.splitlines() if line.split("\t",1)[0] != "A"]


def verify_document(document):
    verify_disabled(document)
    hash_mapping(document["source_sha256"])
    hash_mapping(document["asset_sha256"])
    require(document.get("versions"), "Final runtime versions required")
    for package, expected in document["versions"].items():
        require(importlib.metadata.version(package) == expected, f"Final runtime version changed: {package}")
    roots = {str(repo_path(value).relative_to(ROOT)) for value in document["scientific_output_roots"].values()}
    require(SCIENTIFIC_ROOTS <= roots, "All scientific collection/model/result roots must be declared")
    require(all(not (ROOT / root).exists() for root in roots), "Scientific output root exists before execution approval")
    require(not historical_changes(), "Historical tracked files differ from approved base; additions only")
    verify_seed_audit(read_bound(document["seed_audit"]))
    test_count = verify_tests(read_bound(document["pure_tests"]), document["source_sha256"])
    commissioning = document["commissioning"]
    require(set(commissioning) == {"collection", "models", "d2", "static_audit"}, "All four commissioning evidence descriptors required")
    counts = {}
    for stage, entry in commissioning.items():
        authority = verify_stage_authority(entry, document)
        allowed = {"collection": {"collection"}, "models": {"training", "inference"},
                   "d2": {"closed_loop"}, "static_audit": {"analysis"}}[stage]
        require(allowed <= set(authority.get("allowed_operations", [])), "Stage lacks its explicit non-study operations")
        report = read_bound(entry, commissioning=True)
        if stage in ("collection", "d2"):
            counts[stage] = verify_workers(report, authority, entry["authority"], stage)
        elif stage == "models":
            counts[stage] = verify_models(report, entry["authority"])
        else:
            require(report.get("schema") == "mise.D.existing-log.boundary-audit.v1" and
                    report.get("scope") == "EXISTING_LOG_TRANSCRIPTION_NO_NEW_INFERENCE" and
                    report.get("no_new_scientific_analysis") is True and
                    report.get("protocol_sha256") == entry["authority"]["sha256"], "Static transcription provenance mismatch")
            require(sha256(repo_path(report["source"])) == report["source_sha256"] == document["source_sha256"].get(report["source"]),
                    "Static historical source bytes changed")
    inventory_count = verify_inventory(read_bound(document["artifact_inventory"])) if document.get("artifact_inventory") else None
    return {"schema": "mise.D.preexecution-verification.v1", "status": "PASS", "scientific_execution_authorized": False,
            "test_count": test_count, "nonstudy_collection_workers_verified": counts["collection"],
            "nonstudy_d2_workers_verified": counts["d2"], "synthetic_model_fits_verified": counts["models"],
            "fitting_seed_initialization_panels_verified": 5, "archival_payloads_verified": inventory_count,
            "all_scientific_output_roots_absent": True, "historical_changes": [],
            "source_file_count": len(document["source_sha256"]), "asset_file_count": len(document["asset_sha256"]),
            "scope": "HASH_AUTHORITY_LIFECYCLE_AND_NONSTUDY_PROVENANCE_ONLY",
            "scientific_outcomes_aggregated": False, "checkpoint_payloads_loaded": False,
            "models_or_environments_constructed": False, "native_or_model_execution": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    protocol, output = repo_path(args.protocol), repo_path(args.output)
    require(protocol == ROOT / FINAL_PROTOCOL, "Exact user-requested final V1 protocol required")
    require(not output.exists(), "Never overwrite prior verification evidence")
    require(not any(output.is_relative_to(ROOT / root) for root in SCIENTIFIC_ROOTS), "Verification cannot create a scientific output root")
    initial = sha256(protocol)
    result = verify_document(yaml.safe_load(protocol.read_text()))
    require(sha256(protocol) == initial, "Protocol changed while verifying")
    write_new(output, {**result, "protocol": FINAL_PROTOCOL, "protocol_sha256": initial, "base_commit": BASE})
    print(json.dumps({"status": result["status"], "output": str(output.relative_to(ROOT)), "sha256": sha256(output)}, sort_keys=True))


if __name__ == "__main__":
    main()
