"""Print provenance-V3 metadata only; never write files or authorize science.

The source-freeze stage requires the four fixed commissioning authorities. The
final-protocol stage additionally requires the completed, hash-bound operational
gates. Run only after the coordinator releases metadata preparation. All five
scientific flags remain false, including in READY-for-author-review output.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess

import yaml

from mise.reviewer_round2_d_authority import ROOT, FLAGS, sha256

BASE = "4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/"
RECOVERY = PREFIX + "recovery_v2/"
FREEZE = "eval/research/reviewer_round2_d_source_freeze_v3.json"
DRAFT = "eval/research/reviewer_round2_experiment_d_protocol_draft.yaml"
FINAL = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
FAILED_V1 = PREFIX + "model_commissioning_failure_v1.json"
IMPLEMENTATION_AUTHORITY = "docs/research/reviewer-round2-experiment-d-implementation-authority.txt"
RECOVERY_AUTHORITY = "docs/research/reviewer-round2-experiment-d-recovery-authority-v2.txt"
PROVENANCE_AUTHORITY = "docs/research/reviewer-round2-experiment-d-provenance-authority-v3.txt"
ALLOWED_MODIFIED = set()
SCIENTIFIC_ROOTS = {"collection":"data/reviewer_round2_experiment_d_v1",
                    "models":"artifacts/models/reviewer_round2_experiment_d_v1",
                    "results":"artifacts/research/reviewer_round2_experiment_d_v1"}
STAGES = {
    "collection": ("eval/research/reviewer_round2_d_collection_commissioning_v1.yaml", PREFIX + "collection_commissioning.json"),
    "models": ("eval/research/reviewer_round2_d_models_commissioning_v2.yaml", RECOVERY + "training_smoke/commissioning_v2.json"),
    "d2": ("eval/research/reviewer_round2_d2_commissioning_v2.yaml", PREFIX + "d2_commissioning.json"),
    "static_audit": ("eval/research/reviewer_round2_d_static_audit_commissioning_v1.yaml", PREFIX + "static_audit/clean_9001_boundary_audit.json"),
}
PROTECTED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
             "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}


def require(value, message):
    if not value:
        raise RuntimeError("D_PROTOCOL_V3_PREPARATION_FAILED: " + message)


def bound(name):
    return {"path":name, "sha256":sha256(ROOT / name)}


def read(name):
    return yaml.safe_load((ROOT / name).read_text())


def read_bound(descriptor):
    name = descriptor["path"]
    path = (ROOT / name).resolve()
    require(path.is_relative_to(ROOT) and name not in PROTECTED, "Descriptor outside approved repository scope")
    require(sha256(path) == descriptor["sha256"], "Descriptor changed: " + name)
    return yaml.safe_load(path.read_text())


def immutable_baseline(name):
    expected = subprocess.check_output(["git","show",f"{BASE}:{name}"],cwd=ROOT)
    require((ROOT / name).read_bytes() == expected, "Historical baseline bytes changed: " + name)


def check_repository():
    require(subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip() == BASE,
            "Preparation must begin from the approved 4ba2a2a baseline")
    changed = subprocess.check_output(["git","diff","--name-status",BASE,"--"],cwd=ROOT,text=True)
    for row in changed.splitlines():
        status, name = row.split("\t",1)
        require(status == "A" or (status == "M" and name in ALLOWED_MODIFIED), "Unapproved historical tracked change: " + row)
    require(not any((ROOT / path).exists() for path in SCIENTIFIC_ROOTS.values()), "Scientific output/data root exists")
    for name in (DRAFT, FAILED_V1, STAGES["collection"][0], STAGES["collection"][1],
                 STAGES["static_audit"][0], STAGES["static_audit"][1]):
        immutable_baseline(name)


def source_freeze():
    check_repository()
    sources, assets, versions = {}, None, None
    for authority_path, _ in STAGES.values():
        authority = read(authority_path)
        require(authority.get("purpose") == "NON_STUDY_COMMISSIONING"
                and authority.get("commissioning_authorized") is True,
                "Non-study commissioning authority required: " + authority_path)
        require(all(authority.get(flag) is False for flag in set(FLAGS.values())), "Scientific authorization enabled")
        current_assets, current_versions = authority["asset_sha256"], authority["versions"]
        require(assets is None or (assets == current_assets and versions == current_versions), "Authority asset/runtime freezes disagree")
        assets, versions = current_assets, current_versions
        for name, expected in authority["source_sha256"].items():
            require(name not in PROTECTED, "Unrelated protected file in source freeze")
            require(sha256(ROOT / name) == expected, "Commissioned source bytes changed: " + name)
            require(name not in sources or sources[name] == expected, "Commissioning authorities disagree on source: " + name)
            sources[name] = expected
        sources[authority_path] = sha256(ROOT / authority_path)
    for name, expected in assets.items():
        require(name not in PROTECTED and sha256(ROOT / name) == expected, "Frozen asset changed: " + name)
    paths = {"scripts/reviewer_round2_experiment_d_design_checks.py", IMPLEMENTATION_AUTHORITY, RECOVERY_AUTHORITY, PROVENANCE_AUTHORITY}
    for directory, patterns in (("scripts",("*reviewer_round2_d*.py",)),
                                ("tests",("*reviewer_round2_d*.py","test_reviewer_round2_experiment_d_design.py")),
                                ("src/mise",("reviewer_round2_d*.py",)),
                                ("src/mise/learning",("reviewer_round2_d*.py",))):
        for pattern in patterns:
            paths.update(str(path.relative_to(ROOT)) for path in (ROOT / directory).glob(pattern))
    for name in sorted(paths):
        require(name not in PROTECTED, "Protected file in D source enumeration")
        current = sha256(ROOT / name)
        require(name not in sources or sources[name] == current, "Current D code differs from completed authority: " + name)
        sources[name] = current
    return {"schema":"mise.D.implementation-source-freeze.v3", "purpose":"NON_STUDY_COMMISSIONING",
            "baseline_repository_head":BASE, **{flag:False for flag in set(FLAGS.values())},
            "source_sha256":dict(sorted(sources.items())), "asset_sha256":assets,
            "versions":versions, "python_version":platform.python_version(),
            "approved_historical_modification_allowlist":sorted(ALLOWED_MODIFIED),
            "historical_v1_failure_preserved":bound(FAILED_V1)}


def operational_gates(freeze):
    """Validate metadata without reading losses, predictions or physical outcomes."""
    for stage in ("collection","models","d2"):
        report = read(STAGES[stage][1])
        require(report.get("status") == ("PASS_NON_STUDY_ONLY" if stage == "models" else "PASS"),
                "Required commissioning stage has not passed: " + stage)
    envelope = read(STAGES["models"][1])
    require(envelope.get("schema") == "mise.D.model-commissioning.v2"
            and envelope.get("purpose") == "NON_STUDY_COMMISSIONING"
            and envelope.get("protocol_sha256") == sha256(ROOT / STAGES["models"][0])
            and envelope.get("training_fits") == 5 and envelope.get("inference_calls") == 200,
            "V2 model envelope binding/accounting incomplete")
    model = read_bound(envelope["model_report"])
    require(model.get("status") == "PASS_NON_STUDY_ONLY" and model.get("purpose") == "NON_STUDY_COMMISSIONING",
            "Original model orchestrator did not complete successfully")
    parent = read(RECOVERY + "model_parent/exit.json")
    require(parent.get("status") == "PASS" and parent.get("exit_code") == 0 and parent.get("worker_reaped") is True
            and parent.get("result") == bound(STAGES["models"][1]), "V2 model process lacks normal reaped exit")
    live = read_bound(envelope["augmentation_witness"])
    require(live.get("status") == "PASS_NON_STUDY_ONLY" and live.get("purpose") == "NON_STUDY_COMMISSIONING"
            and live.get("protocol_sha256") == envelope["protocol_sha256"], "Live augmentation witness not complete/bound")
    proof = read(RECOVERY + "trajectory_equivalence_v3.json")
    require(proof.get("schema") == "mise.D.trajectory-equivalence.v1" and proof.get("passed") is True
            and proof.get("purpose") == "NON_STUDY_COMMISSIONING" and proof.get("source_sha256") == freeze["source_sha256"],
            "D3 proof does not bind exact final source freeze")
    require(all(proof.get("checks",{}).get(name) is True for name in
                ("identical_actions","identical_physics","identical_clock","identical_evaluator","no_later_model_calls")),
            "D3 operational proof incomplete")
    audit = read(RECOVERY + "seed_audit_v3.json")
    require(audit.get("status") == "PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE", "Refreshed seed audit has not passed")
    tests = read(RECOVERY + "pure_tests_v3.json")
    require(tests.get("status") == "PASS" and tests.get("results")
            and all(row.get("passed") is True and row.get("return_code") == 0 for row in tests["results"]), "Pure/regression tests have not passed")
    for row in tests["results"]:
        require(freeze["source_sha256"].get(row["test"]) == row["source_sha256"] == sha256(ROOT / row["test"]),
                "Passing test source changed after report")
    failure = read(FAILED_V1)
    require(failure.get("execution_accounting",{}).get("initialization_status") == "NOT_DURABLY_ATTESTED"
            and failure["execution_accounting"].get("nonstudy_training_fits_started") == 0
            and failure["execution_accounting"].get("nonstudy_inference_calls") == 0,
            "Failed V1 historical interpretation changed")


def final_protocol():
    freeze = read(FREEZE)
    require(freeze == source_freeze(), "Current sources disagree with V3 source freeze")
    operational_gates(freeze)
    from verify_reviewer_round2_d_preexecution_v3 import git_binding
    # Begin from the immutable approved scientific design. Promotions below are
    # the same concrete allocation/implementation contracts as the V1 preparer;
    # only operational evidence bindings and recovery provenance are new.
    doc = read(DRAFT)
    doc.update(schema_version="mise.research.reviewer-round2-experiment-d.protocol.v1",
        status="READY_FOR_AUTHOR_EXECUTION_REVIEW", baseline_repository_head=BASE,
        authority_scope="Implementation and non-study commissioning completed; scientific author approval NOT granted.",
        source_sha256=freeze["source_sha256"], asset_sha256=freeze["asset_sha256"], versions=freeze["versions"],
        implementation_source_freeze=bound(FREEZE), implementation_authority=bound(IMPLEMENTATION_AUTHORITY),
        recovery_authority=bound(RECOVERY_AUTHORITY), provenance_authority=bound(PROVENANCE_AUTHORITY),
        repository_binding=git_binding(), seed_audit=bound(RECOVERY + "seed_audit_v3.json"),
        pure_tests=bound(RECOVERY + "pure_tests_v3.json"), artifact_inventory=bound(RECOVERY + "artifact_inventory_v3.json"),
        trajectory_equivalence_proof=bound(RECOVERY + "trajectory_equivalence_v3.json"),
        model_parent_exit=bound(RECOVERY + "model_parent/exit.json"), failed_v1_evidence=bound(FAILED_V1),
        failed_provenance_v2_evidence=bound(RECOVERY+"provenance_preparation_failure_v2.json"),
        accepted_operational_integrity=bound(RECOVERY+"operational_integrity_v2.json"),
        preservation_and_contracts=bound(RECOVERY+"preservation_and_contracts_v3.json"),
        worker_wall_deadline_seconds=900, scientific_output_roots=dict(SCIENTIFIC_ROOTS),
        model_selection_registry={"path":"artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json",
            "status":"NOT_CREATED_SCIENTIFIC_TRAINING_NOT_AUTHORIZED", "must_be_committed_before_test_access":True},
        analysis_input_seals=[],
        commissioning={stage:{**bound(report),"authority":bound(authority)} for stage,(authority,report) in STAGES.items()})
    for flag in set(FLAGS.values()): doc[flag] = False
    old = read("eval/research/useful_veto_protocol_final.yaml")
    doc["original_model_registry"] = {str(seed):{"path":old["model_registry"][f"vla_{seed}"]["checkpoint_path"],
        "sha256":old["model_registry"][f"vla_{seed}"]["checkpoint_sha256"],"purpose":"FROZEN_ORIGINAL_REFERENCE"}
        for seed in (42,123,2026,3407,7777)}
    doc["original_dataset_bindings"] = [bound(name) for name in
        ("data/vla_planner_v1/records.jsonl","data/vla_planner_v1/metadata.json","data/full_task_v1/manifest.json")]
    doc["population"]["reservation_status"] = "REFRESHED_DISJOINT_ASSIGNED_NOT_EXECUTION_AUTHORITY"
    doc["population"]["historical_scan"] = doc["seed_audit"]["path"]
    d1pop = doc["population"]["d1"]
    d1pop["assigned_sources"] = d1pop.pop("assigned_sources_recommended")
    d1pop.pop("alternative_allocations")
    doc["source_collection_design"]["snapshot_model_execution_validation"] = "PASSED_RESERVED_NONSTUDY_COMMISSIONING"
    doc["observability"]["staffing"] = {"confirmed":False,"annotator_ids":[],"adjudicator_id":None,
        "status":"OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"}
    doc["observability"]["stage_gate"] = {"primary_analysis_requires_two_independent_humans_and_blinded_adjudication":True,
        "collection_or_training_authorized_by_READY":False, "later_collection_training_requires_separate_author_decision":True}
    doc["observability"]["b5_scope"] = "Separate visibility/history/privileged/undetermined strata; isolated current loss may be visibly annotated, history loss never inferred from still RGB."
    doc["augmentation"]["future_library_version_freeze_required"] = False
    doc["augmentation"]["library_versions_frozen_in"] = "versions"
    doc["d1"]["training"]["gradient_clip_global_norm"] = 1.0
    doc["d1"]["training"]["validation_precision"] = "FP32_clean"
    doc["d2"]["training"].update(gradient_clip_global_norm=1.0,validation_precision="FP32_clean",training_precision="CUDA_BF16")
    doc["d2"]["deployment_adapter_validation"] = "PASSED_SIX_RESERVED_NONSTUDY_FRESH_WORKERS"
    doc["primary_analysis"]["minimum_qualifying_pairs"] = doc["primary_analysis"].pop("minimum_qualifying_pairs_proposed")
    doc["d3"]["accepted_outcome_reuse_requires_future_identical_trajectory_validation"] = False
    doc["d3"]["accepted_outcome_reuse_requires_bound_identical_trajectory_validation"] = True
    doc["d3"]["trajectory_validation"] = doc["trajectory_equivalence_proof"]
    doc["d3"]["trajectory_equivalence_validation"] = doc["trajectory_equivalence_proof"]
    doc["d3"]["trajectory_validation_scope"] = "Four non-study twin continuations plus hash-bound schedule-only source audit; not global determinism or scientific outcome evidence."
    doc["accounting"]["wall_deadline_semantics"] = "Technical missingness and global stop, not a physical failure; no retry or replacement."
    doc["resources"]["commissioning_document"] = "docs/research/reviewer-round2-experiment-d-preexecution-v3.md"
    doc["resources"]["historical_commissioning_document"] = "docs/research/reviewer-round2-experiment-d-commissioning.md"
    doc["resources"]["estimate_caveat"] = "Earlier design estimates retained; repeated snapshot-hash I/O per scientific fit adds overhead; no D2 duration extrapolation from fixture checkpoints."
    doc["pure_validation"] = {"runner":"scripts/test_reviewer_round2_d_preexecution_v3.py","report":doc["pure_tests"],
        "scientific_data_loaded":False,"native_environments_constructed":False,"passing_tests_is_execution_authorization":False}
    doc["preexecution_stop_conditions"] = [
        "any scientific seed collision", "snapshot equality failure", "unmatched sham/disturbance clocks",
        "B5 additive rather than absolute target", "truth inferred from assignment", "split leakage",
        "nondeterministic augmentation or unmatched P1/V1 draws", "shared initialization mismatch",
        "controller RGB transformed", "unexpected evaluator/scorer/source/asset/version change",
        "any historical A/B artifact modification", "unresolved commissioning integrity failure",
        "cleanup/reaped parent proof missing", "scientific author approval absent",
        "observability staffing/annotation incomplete blocks observability-dependent primary",
        "fewer than30 qualifying B3 pairs or incomplete50-source B3 accounting withholds primary",
        "selected25fit seal incomplete or uncommitted blocks final-test access",
        "unsealed scientific analysis inputs or unknown paired outcomes",
    ]
    doc["author_review_required"] = ["verified operational record", "explicit later scientific execution authority",
        "two independent human annotators and blinded adjudicator", "large-payload backup and resource plan",
        "input seals and stage ordering; no post-test selection or additional fits"]
    doc["operational_readiness"] = "COMMISSIONING_GATES_PASSED_REQUIRES_AUTHOR_EXECUTION_REVIEW"
    doc["observability_primary_scientific_readiness"] = "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"
    doc["provenance_repair_accounting"] = {"prior_checker_failure_preserved":True,"checker_version":2,
        "metadata_only":True,"commissioning_reused_without_rerun":True}
    doc["recovery_accounting"] = {"collection_reused_not_rerun":True,"collection_workers":12,
        "failed_v1_status":"FAILED_BEFORE_FIT_OR_INFERENCE","failed_v1_initialization":"NOT_DURABLY_ATTESTED",
        "v2_model_fits":5,"v2_model_inference_calls":200,"d2_nonstudy_workers":6,
        "scientific_execution_authorized":False}
    doc.pop("stop_after_design_commit_push",None)
    doc["stop_after_preparation_commit_push"] = True
    # Final complete metadata gate; this verifier imports no model/simulator and
    # checks hashes/lifecycle/retention, never computes scientific results.
    from verify_reviewer_round2_d_preexecution_v3 import verify_document
    verification = verify_document(doc)
    require(verification.get("status") == "PASS", "Full V3 pre-execution metadata verification has not passed")
    return doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",required=True,choices=("source_freeze","final_protocol"))
    args = parser.parse_args()
    print(json.dumps(source_freeze() if args.stage == "source_freeze" else final_protocol(),indent=2,sort_keys=True,allow_nan=False))

