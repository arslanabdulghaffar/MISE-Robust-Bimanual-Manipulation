"""Print static Experiment-D source-freeze or final review protocol metadata.

Never executes a model, simulator or estimator, never writes a protocol, and
never enables a scientific flag. Save the emitted document as a new file.
"""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import yaml
from mise.reviewer_round2_d_authority import ROOT, BASE, FLAGS, sha256

PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/"
FREEZE = "eval/research/reviewer_round2_d_source_freeze_v1.json"
STAGES = {
    "collection": ("eval/research/reviewer_round2_d_collection_commissioning_v1.yaml", PREFIX + "collection_commissioning.json"),
    "models": ("eval/research/reviewer_round2_d_models_commissioning_v1.yaml", PREFIX + "training_smoke/model_commissioning.json"),
    "d2": ("eval/research/reviewer_round2_d2_commissioning_v1.yaml", PREFIX + "d2_commissioning.json"),
    "static_audit": ("eval/research/reviewer_round2_d_static_audit_commissioning_v1.yaml", PREFIX + "static_audit/clean_9001_boundary_audit.json"),
}


def bound(name):
    return {"path": name, "sha256": sha256(ROOT / name)}


def read(name):
    return yaml.safe_load((ROOT / name).read_text())


def source_freeze():
    changed = subprocess.check_output(["git", "diff", "--name-status", BASE, "--"], cwd=ROOT, text=True)
    if any(row.split("\t", 1)[0] != "A" for row in changed.splitlines()):
        raise RuntimeError("Historical tracked file changed")
    paths, assets, versions = set(), None, None
    for authority_path, _ in STAGES.values():
        authority = read(authority_path)
        if authority["purpose"] != "NON_STUDY_COMMISSIONING" or any(authority.get(flag) is not False for flag in set(FLAGS.values())):
            raise RuntimeError("Non-study authority required")
        for name, digest in authority["source_sha256"].items():
            if sha256(ROOT / name) != digest:
                raise RuntimeError("Commissioned source changed: " + name)
        if assets is not None and (assets != authority["asset_sha256"] or versions != authority["versions"]):
            raise RuntimeError("Commissioning asset/runtime freezes disagree")
        assets, versions = authority["asset_sha256"], authority["versions"]
        paths.update(authority["source_sha256"])
        paths.add(authority_path)
    for directory, patterns in (("scripts", ("*reviewer_round2_d*.py",)),
                                ("tests", ("*reviewer_round2_d*.py", "test_reviewer_round2_experiment_d_design.py")),
                                ("src/mise", ("reviewer_round2_d*.py",)),
                                ("src/mise/learning", ("reviewer_round2_d*.py",))):
        for pattern in patterns:
            paths.update(str(p.relative_to(ROOT)) for p in (ROOT / directory).glob(pattern))
    paths.add("scripts/reviewer_round2_experiment_d_design_checks.py")
    paths.add("docs/research/reviewer-round2-experiment-d-implementation-authority.txt")
    return {"schema": "mise.D.implementation-source-freeze.v1", "purpose": "NON_STUDY_COMMISSIONING",
        "baseline_repository_head": BASE, **{flag: False for flag in set(FLAGS.values())},
        "source_sha256": {name: sha256(ROOT / name) for name in sorted(paths)},
        "asset_sha256": assets, "versions": versions, "python_version": platform.python_version()}


def final_protocol():
    freeze = read(FREEZE)
    if freeze != source_freeze():
        raise RuntimeError("Current sources disagree with final source freeze")
    doc = read("eval/research/reviewer_round2_experiment_d_protocol_draft.yaml")
    doc.update(schema_version="mise.research.reviewer-round2-experiment-d.protocol.v1",
        status="READY_FOR_AUTHOR_EXECUTION_REVIEW", baseline_repository_head=BASE,
        authority_scope="Implementation and non-study commissioning completed; scientific author approval NOT granted.",
        source_sha256=freeze["source_sha256"], asset_sha256=freeze["asset_sha256"], versions=freeze["versions"],
        implementation_source_freeze=bound(FREEZE),
        implementation_authority=bound("docs/research/reviewer-round2-experiment-d-implementation-authority.txt"),
        seed_audit=bound("artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json"),
        pure_tests=bound(PREFIX + "pure_tests_final.json"),
        artifact_inventory=bound(PREFIX + "artifact_inventory.json"),
        trajectory_equivalence_proof=bound(PREFIX + "trajectory_equivalence.json"),
        worker_wall_deadline_seconds=900,
        scientific_output_roots={"collection": "data/reviewer_round2_experiment_d_v1",
            "models": "artifacts/models/reviewer_round2_experiment_d_v1",
            "results": "artifacts/research/reviewer_round2_experiment_d_v1"},
        model_selection_registry={"path": "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json",
            "status": "NOT_CREATED_SCIENTIFIC_TRAINING_NOT_AUTHORIZED", "must_be_committed_before_test_access": True},
        analysis_input_seals=[],
        commissioning={stage: {**bound(report), "authority": bound(authority)} for stage, (authority, report) in STAGES.items()})
    for flag in set(FLAGS.values()):
        doc[flag] = False
    for stage in ("collection", "models", "d2"):
        report = read(STAGES[stage][1])
        if report["status"] != ("PASS_NON_STUDY_ONLY" if stage == "models" else "PASS"):
            raise RuntimeError("Required commissioning stage has not passed: " + stage)
    old = read("eval/research/useful_veto_protocol_final.yaml")
    doc["original_model_registry"] = {str(seed): {"path": old["model_registry"][f"vla_{seed}"]["checkpoint_path"],
        "sha256": old["model_registry"][f"vla_{seed}"]["checkpoint_sha256"], "purpose": "FROZEN_ORIGINAL_REFERENCE"}
        for seed in (42, 123, 2026, 3407, 7777)}
    doc["original_dataset_bindings"] = [bound(name) for name in
        ("data/vla_planner_v1/records.jsonl", "data/vla_planner_v1/metadata.json", "data/full_task_v1/manifest.json")]
    doc["population"]["reservation_status"] = "REFRESHED_DISJOINT_ASSIGNED_NOT_EXECUTION_AUTHORITY"
    doc["population"]["historical_scan"] = doc["seed_audit"]["path"]
    d1pop = doc["population"]["d1"]
    d1pop["assigned_sources"] = d1pop.pop("assigned_sources_recommended")
    d1pop.pop("alternative_allocations")
    doc["source_collection_design"]["snapshot_model_execution_validation"] = "PASSED_RESERVED_NONSTUDY_COMMISSIONING"
    doc["observability"]["staffing"] = {"confirmed": False, "annotator_ids": [], "adjudicator_id": None,
        "status": "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED"}
    doc["observability"]["b5_scope"] = "Separate visibility/history/privileged/undetermined strata; isolated current loss may be visibly annotated, history loss never inferred from still RGB."
    doc["augmentation"]["future_library_version_freeze_required"] = False
    doc["augmentation"]["library_versions_frozen_in"] = "versions"
    doc["d1"]["training"]["gradient_clip_global_norm"] = 1.0
    doc["d1"]["training"]["validation_precision"] = "FP32_clean"
    doc["d2"]["training"].update(gradient_clip_global_norm=1.0, validation_precision="FP32_clean", training_precision="CUDA_BF16")
    doc["d2"]["deployment_adapter_validation"] = "PASSED_SIX_RESERVED_NONSTUDY_FRESH_WORKERS"
    doc["primary_analysis"]["minimum_qualifying_pairs"] = doc["primary_analysis"].pop("minimum_qualifying_pairs_proposed")
    doc["d3"]["accepted_outcome_reuse_requires_future_identical_trajectory_validation"] = False
    doc["d3"]["accepted_outcome_reuse_requires_bound_identical_trajectory_validation"] = True
    doc["d3"]["trajectory_validation"] = doc["trajectory_equivalence_proof"]
    doc["accounting"]["wall_deadline_semantics"] = "Technical missingness and global stop, not a physical failure; no retry or replacement."
    doc["resources"]["commissioning_document"] = "docs/research/reviewer-round2-experiment-d-commissioning.md"
    doc["resources"]["estimate_caveat"] = "Earlier design estimates retained; repeated snapshot-hash I/O per scientific fit adds overhead; no D2 duration extrapolation from fixture checkpoints."
    doc["pure_validation"] = {"runner": "scripts/test_reviewer_round2_d_preexecution.py", "report": doc["pure_tests"],
        "scientific_data_loaded": False, "native_environments_constructed": False, "passing_tests_is_execution_authorization": False}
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
    doc.pop("stop_after_design_commit_push", None)
    doc["stop_after_preparation_commit_push"] = True
    return doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("source_freeze", "final_protocol"), required=True)
    args = parser.parse_args()
    print(json.dumps(source_freeze() if args.stage == "source_freeze" else final_protocol(), indent=2, sort_keys=True))
