"""Publish the originally authorized Experiment-A analysis, after sealed inference.

Operational I/O only. All metrics/missingness decisions delegate to the tested
versioned adapter around the unchanged frozen statistical implementation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import time

from analyze_useful_veto_recovery import analyze_recovered
from useful_veto_recovery_common import (
    NAMESPACE, PROTOCOL, PROTOCOL_SHA, ROOT, atomic_write, git, relative,
    repository_path, require, sha256, verify_bindings,
)


def finish(acknowledged=False):
    require(acknowledged is True, "Explicit authorized-analysis acknowledgment required")
    import yaml
    require(sha256(PROTOCOL) == PROTOCOL_SHA, "Original scientific protocol changed")
    protocol = yaml.safe_load(PROTOCOL.read_text())
    verify_bindings(protocol["source_sha256"])
    verify_bindings(protocol["asset_sha256"])
    amendment = ROOT / "eval/research/useful_veto_execution_recovery_amendment_v1.yaml"
    amendment_document = yaml.safe_load(amendment.read_text())
    require(amendment_document["original_protocol"] == {"path": relative(PROTOCOL), "sha256": PROTOCOL_SHA},
            "Recovery amendment does not bind the original scientific protocol")
    require(amendment_document["status"] == "COMMISSIONED_READY_FOR_NO_RERUN_STUDY", "Recovery amendment not commissioned")
    verify_bindings(amendment_document["implementation_sha256"])
    seal_path = NAMESPACE / "physical_collection_seal.json"
    seal = json.loads(seal_path.read_text())
    require(seal["status"] == "sealed_before_model_inference" and seal["protocol_sha256"] == PROTOCOL_SHA,
            "Physical seal status/protocol changed")
    require(seal["amendment"] == {"path": relative(amendment), "sha256": sha256(amendment)},
            "Physical seal amendment binding changed")
    require(seal["model_inference_calls"] == 0 and seal["assigned_state_slots"] == 200
            and seal["source_clusters"] == 50, "Invalid pre-inference seal accounting")
    verify_bindings(seal["files"])
    manifest_path = NAMESPACE / "analysis_input_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    require(manifest["protocol"] == {"path": relative(PROTOCOL), "sha256": PROTOCOL_SHA}
            and manifest["models"] == protocol["model_registry"], "Analysis protocol/model registry changed")
    require(set(manifest["input_artifacts"]) == {"study", "observability", "predictions"}, "Missing analysis input binding")
    inputs = {}
    for name, artifact in manifest["input_artifacts"].items():
        path = repository_path(artifact["path"])
        require(sha256(path) == artifact["sha256"], f"Analysis input changed: {name}")
        inputs[name] = json.loads(path.read_text())
    sealed_study_path = repository_path(seal["study"]["path"])
    require(sha256(sealed_study_path) == seal["study"]["sha256"], "Sealed combined study changed")
    sealed_study = json.loads(sealed_study_path.read_text())
    require(all(inputs["study"].get(key) == value for key, value in sealed_study.items()),
            "Post-inference study changed a sealed physical/accounting field")
    require(inputs["predictions"]["physical_seal_sha256"] == sha256(seal_path), "Predictions refer to another physical seal")
    observation_path = NAMESPACE / "observability_seal.json"
    observation = json.loads(observation_path.read_text())
    require(observation["status"] == "sealed_before_model_inference"
            and observation["protocol_sha256"] == PROTOCOL_SHA
            and observation["physical_collection_seal_sha256"] == sha256(seal_path)
            and observation["annotations"] == manifest["input_artifacts"]["observability"],
            "Analysis annotations differ from the pre-inference observability seal")
    require(inputs["predictions"]["observability_seal_sha256"] == sha256(observation_path),
            "Predictions refer to another observability seal")
    require(inputs["study"]["physical_collection_seal_sha256"] == sha256(seal_path)
            and inputs["study"]["observability_seal_sha256"] == sha256(observation_path),
            "Canonical study seal references changed")
    inference_plan_path = NAMESPACE / "inference/plan.json"
    inference_plan = json.loads(inference_plan_path.read_text())
    inference_commit = inference_plan["freeze_commit"]
    require(inference_plan["private_research_main_verified_before_inference"] == inference_commit,
            "Inference was not authorized against a pushed commit")
    import hashlib
    for path in (seal_path, observation_path, amendment):
        sealed_blob = subprocess.check_output(["git", "show", f"{inference_commit}:{relative(path)}"], cwd=ROOT)
        require(hashlib.sha256(sealed_blob).hexdigest() == sha256(path), "Seal/amendment was not committed unchanged before inference")
    head = git("rev-parse", "HEAD")
    require(git("ls-remote", "--exit-code", "research", "refs/heads/main").split() == [head, "refs/heads/main"],
            "Current research HEAD is not pushed")
    require(not (NAMESPACE / "inference/inference_failure.json").exists(), "Partial inference requires explicit author direction")
    outputs = [ROOT / "artifacts/research/useful_veto_analysis.json",
               ROOT / "artifacts/research/useful_veto_uncertainty.json", NAMESPACE / "publication_data.json"]
    require(not any(path.exists() for path in outputs), "Final result outputs already exist; no overwrite")
    plan = {"schema_version": "mise.useful-veto.recovery-analysis-plan.v1", "commit": head,
        "original_protocol_sha256": PROTOCOL_SHA, "amendment_sha256": sha256(amendment),
        "physical_seal_sha256": sha256(seal_path), "manifest_sha256": sha256(manifest_path),
        "inputs": manifest["input_artifacts"], "implementation_sha256": sha256(Path(__file__)),
        "assigned_source_clusters": 50, "assigned_slots": 200, "new_experiments": False,
        "no_imputation_or_alternative_estimand": True, "no_retry_or_overwrite": True}
    atomic_write(NAMESPACE / "analysis_plan.json", plan)
    began = time.monotonic()
    results = analyze_recovered(inputs["study"], inputs["observability"], inputs["predictions"], manifest)
    runtime = time.monotonic() - began
    for path, result in zip(outputs, results):
        result["provenance"] = {**plan, "analysis_runtime_seconds": runtime}
        atomic_write(path, result)
    print(json.dumps({"outputs": [relative(path) for path in outputs], "runtime_seconds": runtime,
        "uncertainty_status": results[1]["status"],
        "primary": results[0]["multimodal_primary"]["primary_paired_difference_vs_control"]}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acknowledge-authorized-analysis", action="store_true")
    args = parser.parse_args()
    finish(args.acknowledge_authorized_analysis)
