"""Evaluate frozen panels only after physical and blinded-observability seals."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time

import yaml

from mise.learning.useful_veto_image_only import gate_accepts, sha256, verify_hash
from analyze_useful_veto_study import (
    FIT_SEEDS, IMAGE_ONLY, MODELS, MULTIMODAL, PANELS, SCHEMA, STUDY_SOURCES,
    TEXT_CONTROL, normalize_records,
)
from useful_veto_harness import ROOT, digest, write_new
from useful_veto_study_harness import authorize_study

NAMESPACE = ROOT / "artifacts/research/reviewer_useful_veto_v1"


def decision_context(raw, phase):
    boundary = raw["boundary"]
    completed = raw["state_at_authorization"]["completed_steps"]
    latest = max(value for value in completed if 1 <= value <= 6)
    legal = sorted({boundary, latest})
    if latest != boundary - 1 or raw["state_at_authorization"]["active_step"] != boundary:
        raise RuntimeError("Sealed controller bookkeeping differs from the frozen boundary contract")
    return {"phase": phase, "eligible_phase": boundary, "latest_completed_phase": latest,
        "legal_set": legal, "accepted": gate_accepts(phase, boundary, completed),
        "route": "eligible_phase" if phase == boundary else "latest_completed_phase" if phase == latest else None}


def input_manifest(protocol, models):
    return {"schema_version": SCHEMA, "source_seeds": list(STUDY_SOURCES),
        "model_panels": {name: list(ids) for name, ids in PANELS.items()}, "models": models,
        "protocol": {"path": str(protocol.relative_to(ROOT)), "sha256": sha256(protocol)}}


def verify_physical_seal(protocol):
    directory = NAMESPACE / "physical_states"
    seal_path = directory / "physical_collection_seal.json"
    seal = json.loads(seal_path.read_text())
    if seal["status"] != "sealed_before_model_inference" or seal["protocol_sha256"] != sha256(protocol):
        raise RuntimeError("Physical seal is absent or bound to another protocol")
    if (directory / "collection_failure.json").exists():
        raise RuntimeError("Collection has a failure record; no inference permitted")
    expected_paths = set(seal["files"]) | {str(seal_path.relative_to(ROOT))}
    actual_paths = {str(path.relative_to(ROOT)) for path in directory.rglob("*") if path.is_file()}
    if actual_paths != expected_paths:
        raise RuntimeError("Physical collection file set changed after sealing")
    for relative, expected in seal["files"].items():
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(directory):
            raise ValueError("Physical-seal path escaped collection")
        verify_hash(path, expected)
    return seal_path, json.loads((directory / "generation_summary.json").read_text()), json.loads((directory / "blinded_observability_manifest.json").read_text())


def seal_observability(protocol, annotations, acknowledged):
    authorize_study(protocol, acknowledged=acknowledged)
    seal_path, study, blind = verify_physical_seal(protocol)
    document = json.loads(annotations.read_text())
    for flag in ("model_prediction_visibility", "downstream_outcome_visibility",
                 "privileged_truth_visibility", "assignment_visibility"):
        if document.get(flag) is not False:
            raise RuntimeError(f"Blinded annotation declaration must be literal false: {flag}")
    by_id = {row["annotation_id"]: row for row in document["records"]}
    if len(by_id) != len(document["records"]) or set(by_id) != {row["annotation_id"] for row in blind["records"]}:
        raise RuntimeError("Every native source and matched image requires exactly one blind annotation")
    for image_row in blind["records"]:
        annotation = by_id[image_row["annotation_id"]]
        for field in ("visible_fault_cue", "target_structure_visibility", "image_grounded_rationale", "hidden_predicate_flags", "annotator_type"):
            if field not in annotation:
                raise ValueError(f"Missing frozen observability field: {field}")
        if annotation["boundary"] != image_row["boundary"] or annotation.get("image") != image_row["image"]:
            raise RuntimeError("Blind annotation image provenance does not match sealed native capture")
    models = yaml.safe_load(protocol.read_text())["model_registry"]
    # Frozen normalizer checks truth/visibility conflicts before any inference;
    # empty predictions are missing, never fabricated decisions or efficacy.
    normalize_records(study, document, {"records": {}}, input_manifest(protocol, models))
    output = NAMESPACE / "observability_seal.json"
    write_new(output, {"status": "sealed_before_model_inference",
        "physical_collection_seal_sha256": sha256(seal_path),
        "annotations": {"path": str(annotations.relative_to(ROOT)), "sha256": sha256(annotations)},
        "annotation_count": len(by_id), "protocol_sha256": sha256(protocol),
        "annotator_limitation": "AI-assisted blinded visual inspection; not an independent human inter-rater study"})


def infer(protocol, acknowledged):
    authorization = authorize_study(protocol, acknowledged=acknowledged)
    seal_path, study, _ = verify_physical_seal(protocol)
    observation_seal_path = NAMESPACE / "observability_seal.json"
    observed = json.loads(observation_seal_path.read_text())
    if observed["status"] != "sealed_before_model_inference" or observed["physical_collection_seal_sha256"] != sha256(seal_path) or observed["protocol_sha256"] != sha256(protocol):
        raise RuntimeError("Observability seal does not bind this collection/protocol")
    annotation_path = ROOT / observed["annotations"]["path"]
    verify_hash(annotation_path, observed["annotations"]["sha256"])
    annotations = json.loads(annotation_path.read_text())
    protocol_document = yaml.safe_load(protocol.read_text())
    model_registry = protocol_document["model_registry"]
    manifest = input_manifest(protocol, model_registry)
    normalize_records(study, annotations, {"records": {}}, manifest)
    generated = [row for row in study["records"] if row["generation_status"] == "generated"]
    directory = NAMESPACE / "inference"
    directory.mkdir(parents=True, exist_ok=False)
    write_new(directory / "plan.json", {**manifest, "physical_collection_seal_sha256": sha256(seal_path),
        "freeze_commit": authorization.freeze_commit,
        "private_research_main_verified_before_inference": authorization.research_main_at_authorization,
        "observability_seal_sha256": sha256(observation_seal_path), "generated_states": len(generated),
        "command": "Set the table.", "no_threshold_tuning_retries_or_selection": True})
    began = time.monotonic()
    records = {row["annotation_id"]: {} for row in generated}
    journal = (directory / "predictions.journal.jsonl").open("x", encoding="utf-8")
    try:
        # All checkpoint bytes are verified before loading any model.
        for model in MULTIMODAL + IMAGE_ONLY:
            verify_hash(ROOT / model_registry[model]["checkpoint_path"], model_registry[model]["checkpoint_sha256"])
        if os.environ.get("CUBLAS_WORKSPACE_CONFIG", ":4096:8") != ":4096:8":
            raise RuntimeError("Frozen cuBLAS workspace configuration changed")
        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
        import numpy as np
        from PIL import Image
        preflight_binding = protocol_document["numerical_preflight"]
        preflight_path = ROOT / preflight_binding["path"]
        training_authorization_path = ROOT / preflight_binding["authorization_path"]
        verify_hash(preflight_path, preflight_binding["sha256"])
        verify_hash(training_authorization_path, preflight_binding["authorization_sha256"])
        preflight = json.loads(preflight_path.read_text())
        if preflight.get("passed") is not True or preflight.get("status") != "complete":
            raise RuntimeError("Final protocol did not bind a successful numerical preflight")
        from useful_veto_image_only_panel_common import verify_live_environment
        environment_gate = {"document": yaml.safe_load(training_authorization_path.read_text()),
                            "environment": preflight["replicas"][0]["environment"]}
        torch = verify_live_environment(environment_gate, "cuda")
        write_new(directory / "verified_live_environment.json", environment_gate["environment"])
        from mise.learning.vla_runtime import TorchVLAPlanner
        from mise.learning.useful_veto_image_only import ImageOnlyRuntime
        images = {}
        for raw in generated:
            image_path = ROOT / raw["native_rgb"]["path"]
            verify_hash(image_path, raw["native_rgb"]["sha256"])
            with Image.open(image_path) as source:
                if source.mode != "RGB" or source.size != (256, 256):
                    raise RuntimeError("Model input is not sealed native RGB")
                rgb = np.asarray(source).copy()
            if rgb.dtype != np.uint8 or digest(rgb.tobytes()) != raw["native_rgb"]["pixel_sha256"]:
                raise RuntimeError("Native pixels changed after physical sealing")
            images[raw["annotation_id"]] = rgb
        for model_id in MULTIMODAL + IMAGE_ONLY:
            entry = model_registry[model_id]
            checkpoint = ROOT / entry["checkpoint_path"]
            model_began = time.monotonic()
            if model_id in MULTIMODAL:
                runtime = TorchVLAPlanner(checkpoint, device="cuda")
            else:
                runtime = ImageOnlyRuntime(checkpoint, expected_sha256=entry["checkpoint_sha256"],
                    protocol_path=protocol, acknowledge_authorized_inference=True, device="cuda")
            panel_rows = {}
            for raw in generated:
                image = images[raw["annotation_id"]]
                torch.cuda.synchronize()
                started = time.perf_counter()
                prediction = runtime.predict(image, "Set the table.") if model_id in MULTIMODAL else runtime.predict(image)
                torch.cuda.synchronize()
                elapsed = (time.perf_counter() - started) * 1000
                # Persist each returned raw prediction before interpretation or
                # the next model call; a partial model is never silently lost.
                journal.write(json.dumps({"model_id": model_id, "annotation_id": raw["annotation_id"],
                    "prediction": prediction, "synchronized_latency_ms": elapsed,
                    "checkpoint_sha256": entry["checkpoint_sha256"],
                    "image_sha256": raw["native_rgb"]["sha256"]}, sort_keys=True, allow_nan=False) + "\n")
                journal.flush()
                os.fsync(journal.fileno())
                row = {"status": "observed", **decision_context(raw, prediction["phase"]),
                    "confidence": prediction["confidence"], "latency_ms": elapsed,
                    "latency_scope": "synchronized_predict_call_includes_preprocessing_transfer_forward_softmax_decode_and_any_runtime_authorization_check_excludes_render_model_load",
                    "original_runtime_latency_ms": prediction["latency_ms"],
                    "checkpoint_sha256": entry["checkpoint_sha256"], "image_sha256": raw["native_rgb"]["sha256"],
                    "state_sha256": raw["state_sha256"]}
                panel_rows[raw["annotation_id"]] = row
                records[raw["annotation_id"]][model_id] = row
            write_new(directory / f"{model_id}.json", {"model_id": model_id, "checkpoint": entry,
                "records": panel_rows, "wall_seconds": time.monotonic() - model_began})
            del runtime
            torch.cuda.empty_cache()
            print(f"inference complete model={model_id} states={len(panel_rows)}", flush=True)
        for raw in generated:
            target = records[raw["annotation_id"]]
            for model_id, phase in ((TEXT_CONTROL, 6), ("always_continue", raw["boundary"])):
                target[model_id] = {"status": "observed", **decision_context(raw, phase),
                    "confidence": None, "latency_ms": None, "non_fitted_control": True}
            camera = raw["generation"]["camera_monitor"]
            if raw["boundary"] == 5:
                target["deterministic_drawer"] = {"status": "not_applicable", "reason": "no deployed current-retention monitor"}
            else:
                if camera.get("available") is not True or type(camera.get("accepted")) is not bool:
                    raise RuntimeError("Sealed camera observation lacks its frozen decision")
                target["deterministic_drawer"] = {"status": "observed", **camera, "phase": None,
                    "confidence": None, "latency_ms": None, "observation_timing": "sealed_before_learned_inference"}
        predictions = {"schema_version": "mise.useful-veto.predictions.v1", "records": records,
            "physical_seal_sha256": sha256(seal_path), "observability_seal_sha256": sha256(observation_seal_path),
            "wall_seconds": time.monotonic() - began}
        normalize_records(study, annotations, predictions, manifest)
        write_new(directory / "predictions.json", predictions)
        study_output = ROOT / "artifacts/research/useful_veto_study.json"
        write_new(study_output, {**study, "protocol": manifest["protocol"],
            "model_registry": model_registry, "physical_collection_seal_sha256": sha256(seal_path),
            "observability_seal_sha256": sha256(observation_seal_path),
            "predictions": {"path": str((directory / "predictions.json").relative_to(ROOT)), "sha256": sha256(directory / "predictions.json")},
            "inference_wall_seconds": predictions["wall_seconds"]})
        manifest["input_artifacts"] = {key: {"path": str(path.relative_to(ROOT)), "sha256": sha256(path)}
            for key, path in (("study", study_output), ("observability", annotation_path), ("predictions", directory / "predictions.json"))}
        write_new(NAMESPACE / "analysis_input_manifest.json", manifest)
    except Exception as exc:
        write_new(directory / "inference_failure.json", {"error": f"{type(exc).__name__}: {exc}",
            "raw_completed_predictions": "inference/predictions.journal.jsonl; absent model/state pairs remain missing, never retried implicitly",
            "action": "STOP; preserve all completed predictions; no silent retry or output overwrite"})
        raise
    finally:
        journal.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("seal-observability", "infer"))
    parser.add_argument("--protocol", type=Path, default=ROOT / "eval/research/useful_veto_protocol_final.yaml")
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--acknowledge-authorized-study", action="store_true")
    args = parser.parse_args()
    protocol = args.protocol.resolve()
    if args.operation == "seal-observability":
        if args.annotations is None:
            parser.error("--annotations required for observability sealing")
        seal_observability(protocol, args.annotations.resolve(), args.acknowledge_authorized_study)
    else:
        infer(protocol, args.acknowledge_authorized_study)


if __name__ == "__main__":
    main()
