#!/usr/bin/env python3
"""Metadata/static final gate. Reuses accepted commissioning; never executes it.

No model, checkpoint, snapshot or simulator is deserialized. Binary retention is
verified by streaming hashes only. The exact final Git commit is resolved after
publication from the unique commit adding the protocol, avoiding a self-hash.
"""
from __future__ import annotations
import argparse
import ast
import copy
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import subprocess

import yaml
from mise.reviewer_round2_d_authority import ROOT, FLAGS, repo_path, sha256, write_new

BASE = "4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/"
RECOVERY = PREFIX + "recovery_v2/"
FINAL = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
FREEZE = "eval/research/reviewer_round2_d_source_freeze_v3.json"
DRAFT = "eval/research/reviewer_round2_experiment_d_protocol_draft.yaml"
SUPERVISOR = "scripts/test_reviewer_round2_d_preexecution_v3.py"
VERIFICATION = "artifacts/research/reviewer_round2_experiment_d_preexecution_verification_v3.json"
CHECKER = "scripts/prepare_reviewer_round2_d_provenance_v2.py"
OLD_CHECKER = "scripts/prepare_reviewer_round2_d_provenance.py"
HARNESS = "scripts/useful_veto_harness.py"
AUTHORITY = "docs/research/reviewer-round2-experiment-d-provenance-authority-v3.txt"
STAFFING = "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"
STAGES = {
    "collection": ("eval/research/reviewer_round2_d_collection_commissioning_v1.yaml", PREFIX+"collection_commissioning.json"),
    "models": ("eval/research/reviewer_round2_d_models_commissioning_v2.yaml", RECOVERY+"training_smoke/commissioning_v2.json"),
    "d2": ("eval/research/reviewer_round2_d2_commissioning_v2.yaml", PREFIX+"d2_commissioning.json"),
    "static_audit": ("eval/research/reviewer_round2_d_static_audit_commissioning_v1.yaml", PREFIX+"static_audit/clean_9001_boundary_audit.json"),
}
spec = importlib.util.spec_from_file_location("immutable_d_v2_verification", ROOT/"scripts/verify_reviewer_round2_d_preexecution_v2.py")
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)
v1 = v2.v1
require, read_bound = v1.require, v1.read_bound


def bound(name):
    return {"path":name, "sha256":sha256(repo_path(name))}


def same_binding(actual, expected):
    return isinstance(actual, dict) and all(actual.get(k) == expected[k] for k in ("path", "sha256"))


def immutable(name):
    raw = subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
    require(repo_path(name).read_bytes() == raw, "Pre-existing evidence/source changed: "+name)
    return raw


def check_historical_changes():
    rows = subprocess.check_output(["git", "diff", "--name-status", BASE, "--"], cwd=ROOT, text=True).splitlines()
    require(all(row.split("\t",1)[0] == "A" for row in rows), "This metadata-only phase permits additions, not historical changes")


def git_binding():
    return {"scheme":"EXACT_GIT_COMMIT_INTRODUCING_PROTOCOL", "baseline_repository_head":BASE,
            "protocol_path":FINAL, "verification_path":VERIFICATION, "remote":"research", "remote_ref":"refs/heads/main",
            "resolution":"Unique Git commit adding protocol_path; exact protocol, verification and bound source/evidence bytes must be present in that commit; commit must equal local HEAD and live remote HEAD at handoff.",
            "literal_self_commit_hash_embedded":False, "scientific_authority_conferred":False}


def registered_tests():
    tree = ast.parse(repo_path(SUPERVISOR).read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id == "TESTS" for t in n.targets)]
    require(len(nodes) == 1, "One literal V3 test registry required")
    names = ast.literal_eval(nodes[0].value)
    require(len(names) == 16 and len(set(names)) == 16 and all(Path(n).name == n and n.startswith("test_") for n in names), "V3 registry must contain all 16 pure suites")
    return {"tests/"+name for name in names}


def validate_test_metadata(report, expected):
    require(report.get("purpose") == "PURE_SYNTHETIC_VALIDATION" and report.get("status") == "PASS", "Pure/static tests did not pass")
    for key in ("scientific_data_loaded", "scientific_execution", "native_environment_construction", "model_training_or_inference"):
        require(report.get(key) is False, "Pure test isolation missing: "+key)
    rows = report.get("results", [])
    require(len(rows) == len(expected) and {r.get("test") for r in rows} == expected, "Pure test suites missing or duplicated")
    require(all(r.get("passed") is True and r.get("return_code") == 0 and type(r.get("count")) is int and r["count"] > 0 for r in rows), "Pure test pass/count mismatch")
    require(report.get("test_count") == sum(r["count"] for r in rows), "Pure test total inconsistent")
    return report["test_count"]


def verify_tests(report, sources):
    count = validate_test_metadata(report, registered_tests())
    old = json.loads(immutable(RECOVERY+"pure_tests_v2.json"))
    require(old.get("status") == "PASS" and old.get("test_count") == 223, "Accepted 223-test record changed")
    rows = {r["test"]:r for r in report["results"]}
    for previous in old["results"]:
        current = rows.get(previous["test"], {})
        require(current.get("count") == previous["count"] and current.get("source_sha256") == previous["source_sha256"], "An original test was omitted or changed")
    for name, row in rows.items():
        require(row.get("source_sha256") == sources.get(name) == sha256(repo_path(name)), "Test source hash changed: "+name)
    return count


def validate_seed_report(audit):
    require(audit.get("schema_version") == "mise.reviewer-round2.d-preexecution-seed-audit.v3"
            and audit.get("status") == "PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE" and audit.get("base_commit") == BASE,
            "Fresh current-baseline seed audit required")
    for key in ("structured_parse_errors","scientific_prior_use_or_unresolved_reference_hits","nonstudy_unapproved_reference_hits",
                "historical_filename_conflicts","scientific_output_roots_present","reallocated_seeds"):
        require(audit.get(key) == [], "Unresolved current seed-audit issue: "+key)
    require(audit.get("scientific_capacity_seeds") == list(range(14001,14201))+list(range(15001,15051)), "Seed capacities changed")
    expected = {"d1_train":list(range(14001,14101)), "d1_validation":list(range(14101,14131)),
                "d1_final_test":list(range(14131,14181)), "d1_unused_capacity":list(range(14181,14201)),
                "d2_environments":list(range(15001,15031)), "d2_unused_capacity":list(range(15031,15051))}
    require(audit.get("scientific_population") == expected, "Seed assignment changed")
    require(audit.get("accepted_collection_environment_count") == 12 and audit.get("accepted_d2_environment_count") == 6
            and audit.get("accepted_synthetic_fixture_identity_count") == 4 and audit.get("d2_ids_unused_at_committed_baseline") is False,
            "Accepted non-study use must not be misreported as unused")
    for key in ("unused_capacity_is_replacement","scientific_execution_authorized","models_or_simulators_imported","checkpoints_loaded",
                "prior_scientific_or_nonstudy_outcomes_analyzed","protected_paths_opened_or_hashed"):
        require(audit.get(key) is False, "Seed-audit scope changed: "+key)


def validate_scientific_contract(document, draft):
    """Pure comparison against the immutable approved design, not a new design."""
    v1.verify_disabled(document)
    require(document.get("baseline_repository_head") == BASE and document.get("repository_binding") == git_binding(), "Exact containing-commit binding required")
    expected_population = copy.deepcopy(draft["population"])
    expected_population["reservation_status"] = "REFRESHED_DISJOINT_ASSIGNED_NOT_EXECUTION_AUTHORITY"
    expected_population["historical_scan"] = RECOVERY+"seed_audit_v3.json"
    p = expected_population["d1"]
    p["assigned_sources"] = p.pop("assigned_sources_recommended")
    p.pop("alternative_allocations")
    require(document.get("population") == expected_population, "Population, split, capacity or no-replacement rule changed")
    for key in ("author_correction", "historical_protection", "held_out_disturbance", "contrast_response",
                "deployment_aligned_metrics", "leakage_controls", "image_only"):
        require(document.get(key) == draft[key], "Approved scientific contract changed: "+key)
    for key in ("d1", "d2"):
        expected = copy.deepcopy(draft[key])
        expected["training"].update(gradient_clip_global_norm=1.0, validation_precision="FP32_clean")
        if key == "d2":
            expected["training"]["training_precision"] = "CUDA_BF16"
            expected["deployment_adapter_validation"] = "PASSED_SIX_RESERVED_NONSTUDY_FRESH_WORKERS"
        require(document.get(key) == expected, "Approved training/model/deployment contract changed: "+key)
    require(document["d1"]["planned_fits"] + document["d2"]["augmented_fits"] == 25, "Exactly 25 future fits required")
    augmentation = copy.deepcopy(draft["augmentation"])
    augmentation.update(future_library_version_freeze_required=False, library_versions_frozen_in="versions")
    require(document.get("augmentation") == augmentation, "Augmentation policy or RNG changed")
    primary = copy.deepcopy(draft["primary_analysis"])
    primary["minimum_qualifying_pairs"] = primary.pop("minimum_qualifying_pairs_proposed")
    require(document.get("primary_analysis") == primary, "Primary endpoint, >=30 pair gate, missingness or bootstrap changed")
    source = copy.deepcopy(draft["source_collection_design"])
    source["snapshot_model_execution_validation"] = "PASSED_RESERVED_NONSTUDY_COMMISSIONING"
    require(document.get("source_collection_design") == source, "B3/B5 mechanics or continuation scope changed")
    accounting = copy.deepcopy(draft["accounting"])
    accounting["wall_deadline_semantics"] = "Technical missingness and global stop, not a physical failure; no retry or replacement."
    require(document.get("accounting") == accounting, "Missingness/lifecycle accounting changed")
    d3 = copy.deepcopy(draft["d3"])
    d3.update(accepted_outcome_reuse_requires_future_identical_trajectory_validation=False,
              accepted_outcome_reuse_requires_bound_identical_trajectory_validation=True,
              trajectory_validation=document["trajectory_equivalence_proof"],
              trajectory_equivalence_validation=document["trajectory_equivalence_proof"],
              trajectory_validation_scope="Four non-study twin continuations plus hash-bound schedule-only source audit; not global determinism or scientific outcome evidence.")
    require(document.get("d3") == d3, "D3 one-shot projection or no-later-model scope changed")
    staffing = document.get("observability", {}).get("staffing", {})
    require(staffing == {"confirmed":False, "annotator_ids":[], "adjudicator_id":None, "status":STAFFING}, "Human staffing must remain unresolved")
    for key,value in draft["observability"].items():
        if key != "b5_scope":
            require(document["observability"].get(key) == value, "Annotation contract changed: "+key)
    require(document.get("observability_primary_scientific_readiness") == STAFFING,
            "Operational readiness must not imply primary scientific readiness")
    gate = document["observability"].get("stage_gate", {})
    require(gate.get("primary_analysis_requires_two_independent_humans_and_blinded_adjudication") is True
            and gate.get("collection_or_training_authorized_by_READY") is False
            and gate.get("later_collection_training_requires_separate_author_decision") is True,
            "Human-dependent primary analysis and later authorization stage gates missing")


def validate_proof(proof, document, freeze):
    require(proof.get("schema") == "mise.D.trajectory-equivalence.v1" and proof.get("checker_version") == 2
            and proof.get("purpose") == "NON_STUDY_COMMISSIONING" and proof.get("passed") is True,
            "New V2 checker proof did not pass")
    for key,value in (("static_metadata_only",True), ("scientific_analysis",False), ("new_model_or_simulator_execution",False),
                      ("global_determinism_established",False), ("scientific_trajectories_tested",False), ("task_outcomes_aggregated",False),
                      ("checkpoint_or_snapshot_loaded",False), ("checker_actual_immutable_source_passed",True)):
        require(proof.get(key) is value, "Static proof scope changed: "+key)
    require(proof.get("source_sha256") == freeze["source_sha256"] and proof.get("asset_sha256") == freeze["asset_sha256"], "Proof source/asset freeze differs")
    require(all(proof.get("checks",{}).get(name) is True for name in
                ("identical_actions","identical_physics","identical_clock","identical_evaluator","no_later_model_calls")), "Static/twin proof incomplete")
    require(proof.get("source_seed") == 1000003 and proof.get("branch_count") == 4, "Proof must reuse the four accepted non-study twins")
    expected = {
        "source_freeze":document["implementation_source_freeze"], "test_report":document["pure_tests"],
        "seed_audit":document["seed_audit"], "preserved_failure":document["failed_provenance_v2_evidence"],
        "checker":{"path":CHECKER,"sha256":freeze["source_sha256"][CHECKER]},
        "old_checker":{"path":OLD_CHECKER,"sha256":freeze["source_sha256"][OLD_CHECKER]},
        "immutable_authorizer":{"path":HARNESS,"sha256":freeze["source_sha256"][HARNESS]},
        "collection_commissioning":document["commissioning"]["collection"],
        "model_v2_commissioning":document["commissioning"]["models"],
        "d2_commissioning":document["commissioning"]["d2"],
        "model_parent_exit":document["model_parent_exit"],
        "preservation_audit":document["preservation_and_contracts"],
    }
    require(all(same_binding(proof.get(key), value) for key,value in expected.items()), "Static proof descriptor binding changed")


def verify_proof_reconstruction(proof, freeze):
    # Re-evaluate the immutable authorizer AST and the four existing comparison
    # records. This metadata-only reconstruction cannot create new trajectories,
    # deserialize checkpoints/snapshots, or trust a saved PASS flag by itself.
    import prepare_reviewer_round2_d_provenance_v2 as checker
    reconstructed = checker.prepare_proof(freeze, source_freeze=FREEZE,
        test_report=RECOVERY+"pure_tests_v3.json", seed_audit=RECOVERY+"seed_audit_v3.json")
    require(reconstructed == proof, "Saved proof differs from actual immutable-source metadata reconstruction")


def verify_document(document):
    check_historical_changes()
    v2.scientific_roots_absent()
    draft = yaml.safe_load(immutable(DRAFT))
    validate_scientific_contract(document, draft)
    v1.hash_mapping(document["source_sha256"]); v1.hash_mapping(document["asset_sha256"])
    require(set(document.get("scientific_output_roots", {}).values()) == v1.SCIENTIFIC_ROOTS, "Scientific output namespace changed")
    for package,version in document["versions"].items():
        require(importlib.metadata.version(package) == version, "Frozen runtime package changed")
    require(document["implementation_source_freeze"]["path"] == FREEZE, "Canonical V3 source freeze required")
    freeze = read_bound(document["implementation_source_freeze"])
    require(freeze.get("schema") == "mise.D.implementation-source-freeze.v3" and freeze.get("baseline_repository_head") == BASE
            and freeze.get("source_sha256") == document["source_sha256"] and freeze.get("asset_sha256") == document["asset_sha256"]
            and freeze.get("versions") == document["versions"] and all(freeze.get(flag) is False for flag in FLAGS.values()), "Source freeze contract differs")
    require(document["pure_tests"]["path"] == RECOVERY+"pure_tests_v3.json", "Canonical new pure/static report required")
    test_count = verify_tests(read_bound(document["pure_tests"]), document["source_sha256"])
    require(document["seed_audit"]["path"] == RECOVERY+"seed_audit_v3.json", "Canonical fresh seed audit required")
    validate_seed_report(read_bound(document["seed_audit"]))
    require(document["trajectory_equivalence_proof"]["path"] == RECOVERY+"trajectory_equivalence_v3.json", "Canonical new proof required")
    proof = read_bound(document["trajectory_equivalence_proof"])
    validate_proof(proof, document, freeze)
    verify_proof_reconstruction(proof, freeze)
    for key, name in (("failed_v1_evidence",PREFIX+"model_commissioning_failure_v1.json"),
                      ("failed_provenance_v2_evidence",RECOVERY+"provenance_preparation_failure_v2.json")):
        require(same_binding(document[key], bound(name)), "Historical failure descriptor changed")
        immutable(name)
    failed_model = read_bound(document["failed_v1_evidence"])
    require(failed_model["execution_accounting"]["initialization_status"] == "NOT_DURABLY_ATTESTED"
            and failed_model["execution_accounting"]["nonstudy_training_fits_completed"] == 0, "Failed model attempt reinterpreted")
    failed_proof = read_bound(document["failed_provenance_v2_evidence"])
    require(failed_proof.get("status") == "BLOCKED_FROZEN_STATIC_CALL_ALLOWLIST" and failed_proof.get("exit_code") == 1,
            "Failed old checker attempt reinterpreted")
    immutable(OLD_CHECKER); immutable(HARNESS)
    stages = document["commissioning"]
    require(set(stages) == set(STAGES), "Accepted commissioning stage set changed")
    for stage,(authority_name,report_name) in STAGES.items():
        entry = stages[stage]
        require(same_binding(entry,bound(report_name)) and same_binding(entry.get("authority"),bound(authority_name)), "Accepted commissioning descriptor changed")
        immutable(authority_name); immutable(report_name)
        auth = read_bound(entry["authority"],yaml_document=True)
        require(auth.get("purpose") == "NON_STUDY_COMMISSIONING" and auth.get("commissioning_authorized") is True
                and all(auth.get(flag) is False for flag in FLAGS.values()), "Accepted authority enables science")
        require(all(document["source_sha256"].get(path) == digest == sha256(repo_path(path)) for path,digest in auth["source_sha256"].items()), "Accepted commissioning source changed")
        v1.hash_mapping(auth["asset_sha256"])
        for key in ("seed_audit","pure_tests"):
            if key in auth:
                immutable(auth[key]["path"]); read_bound(auth[key])
        if stage in ("collection","d2"):
            v1.verify_workers(read_bound(entry,commissioning=True), auth, entry["authority"], stage)
        elif stage == "models":
            model_gate = v2.verify_model_gate(entry,entry["authority"],document["model_parent_exit"])
        else:
            static = read_bound(entry,commissioning=True)
            require(static.get("no_new_scientific_analysis") is True, "Accepted static audit scope changed")
    integrity_name = RECOVERY+"operational_integrity_v2.json"
    immutable(integrity_name)
    integrity = read_bound(document["accepted_operational_integrity"])
    require(document["accepted_operational_integrity"]["path"] == integrity_name and integrity.get("status") == "PASS_TASK_OWNED_WORKERS_ONLY"
            and len(integrity.get("d2_workers",[])) == 6 and all(row.get("checks",{}).get("native_controller_rgb") is True
            and row["checks"].get("contrast_on_disjoint_copy_actual_calls") is True for row in integrity["d2_workers"]), "Accepted controller RGB isolation incomplete")
    old_inventories = {}
    for name in (PREFIX+"artifact_inventory.json", RECOVERY+"artifact_inventory_v2.json"):
        inventory = json.loads(immutable(name))
        old_inventories[name] = v1.verify_inventory(inventory)
    require(document["artifact_inventory"]["path"] == RECOVERY+"artifact_inventory_v3.json", "New inventory required")
    inventory = read_bound(document["artifact_inventory"])
    require(same_binding(inventory.get("source_freeze"),document["implementation_source_freeze"])
            and inventory.get("source_sha256") == freeze["source_sha256"], "New inventory freeze mismatch")
    inventory_count = v1.verify_inventory(inventory)
    return {"schema":"mise.D.preexecution-verification.v3", "status":"PASS", "base_commit":BASE,
            "operational_readiness":"PASS", "repository_binding":git_binding(),
            "git_handoff":"REQUIRES_POSTCOMMIT_CONTAINING_COMMIT_AND_REMOTE_HEAD_CHECK",
            "observability_primary_scientific_readiness":STAFFING,
            "preserved_model_V1_failure":"FAILED_BEFORE_FIT_OR_INFERENCE", "preserved_V1_initialization":"NOT_DURABLY_ATTESTED",
            "preserved_provenance_V2_failure":"BLOCKED_FROZEN_STATIC_CALL_ALLOWLIST", "new_V2_checker":"PASS_ACTUAL_IMMUTABLE_SOURCE",
            "metadata_provenance_proof":"PASS_STATIC_ONLY", "collection_workers_reused_not_rerun":12,
            "model_V2_commissioning_reused":model_gate, "D2_workers_reused_not_rerun":6, "controller_RGB_isolation":"ACCEPTED_PASS_REUSED",
            "original_pure_tests_preserved":223, "pure_static_test_count":test_count, "seed_audit":"PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE",
            "source_freeze":document["implementation_source_freeze"], "source_count":len(freeze["source_sha256"]),
            "asset_count":len(freeze["asset_sha256"]), "historical_inventories_verified":old_inventories,
            "new_inventory_payloads_verified":inventory_count, "READY_protocol_status":document["status"],
            "scientific_authorization_flags":{flag:False for flag in FLAGS.values()}, "scientific_outputs_absent":True,
            "scientific_collection_training_inference_D2_analysis_ran":False, "models_or_environments_constructed_by_verifier":False}


def verify_git_containing_commit(*, require_remote=False):
    """Postcommit handoff check, read-only; no circular literal self-commit SHA."""
    additions = subprocess.check_output(["git","log","--diff-filter=A","--format=%H","--",FINAL],cwd=ROOT,text=True).splitlines()
    require(len(additions) == 1, "Protocol must have one exact Git introducing commit")
    commit = additions[0]
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    require(head == commit, "Handoff HEAD must be the protocol's exact containing commit")
    require(subprocess.run(["git","merge-base","--is-ancestor",BASE,commit],cwd=ROOT).returncode == 0, "Final commit is not descended from approved baseline")
    protocol = yaml.safe_load(repo_path(FINAL).read_text())
    require(protocol.get("repository_binding") == git_binding(), "Protocol containing-commit contract changed")
    names = set(protocol["source_sha256"]) | {FINAL, VERIFICATION}
    for key in ("implementation_source_freeze","pure_tests","seed_audit","trajectory_equivalence_proof","artifact_inventory",
                "failed_v1_evidence","failed_provenance_v2_evidence","model_parent_exit","accepted_operational_integrity","provenance_authority",
                "preservation_and_contracts"):
        names.add(protocol[key]["path"])
    for entry in protocol["commissioning"].values():
        names.update((entry["path"],entry["authority"]["path"]))
    for name in sorted(names):
        require(subprocess.check_output(["git","show",f"{commit}:{name}"],cwd=ROOT) == repo_path(name).read_bytes(), "Containing commit does not bind current bytes: "+name)
    verification = json.loads(repo_path(VERIFICATION).read_text())
    require(verification.get("status") == "PASS" and same_binding(verification.get("protocol"),bound(FINAL)), "Committed final verification does not bind protocol")
    remote = None
    if require_remote:
        rows = subprocess.check_output(["git","ls-remote","research","refs/heads/main"],cwd=ROOT,text=True).split()
        require(rows == [commit,"refs/heads/main"], "Live research/main differs from exact containing commit")
        remote = commit
    return {"status":"PASS", "final_repository_head":commit, "remote_head":remote,
            "remote_verified":require_remote, "committed_bindings_checked":len(names), "baseline_repository_head":BASE}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol",default=FINAL)
    parser.add_argument("--output")
    parser.add_argument("--verify-containing-commit",action="store_true")
    parser.add_argument("--require-remote",action="store_true")
    args = parser.parse_args()
    if args.verify_containing_commit:
        require(args.output is None and args.protocol == FINAL, "Commit verification is read-only and uses the canonical protocol")
        print(json.dumps(verify_git_containing_commit(require_remote=args.require_remote),sort_keys=True))
        return
    require(not args.require_remote and args.output is not None, "Normal verification needs an append-only output")
    path, output = repo_path(args.protocol), repo_path(args.output)
    require(str(path.relative_to(ROOT)) == FINAL and str(output.relative_to(ROOT)) == VERIFICATION and not output.exists(), "Canonical new verification destination required")
    report = verify_document(yaml.safe_load(path.read_text()))
    write_new(output,{**report,"READY_protocol_created":True,"protocol":bound(FINAL)})
    print(json.dumps({"status":"PASS","output":str(output.relative_to(ROOT)),"sha256":sha256(output)}))


if __name__ == "__main__":
    main()
