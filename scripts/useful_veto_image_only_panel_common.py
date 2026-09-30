"""Torch-free guards and accounting for the authorized image-only fixed panel."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
from types import SimpleNamespace

from mise.learning import useful_veto_image_only as frozen
import preflight_useful_veto_v2 as preflight

ROOT = frozen.ROOT
PANEL_SCHEMA = "mise.useful-veto.image-only-panel.v1"
IMPLEMENTATIONS = (
    "scripts/useful_veto_image_only_panel_common.py",
    "scripts/run_useful_veto_image_only_panel.py",
    "scripts/evaluate_useful_veto_image_only_panel.py",
    "tests/test_useful_veto_image_only_panel_contract.py",
)
MODEL_ROOT = ROOT / "artifacts/models/reviewer_useful_veto_v1/image_only"
PANEL_PATH = ROOT / "artifacts/research/useful_veto_image_only_panel.json"


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def relative(path):
    return str(Path(path).resolve().relative_to(ROOT))


def committed_hashes(paths, revision="HEAD"):
    """Every executed/configured byte must already exist in the chosen commit."""
    head = subprocess.check_output(["git", "rev-parse", "--verify", revision], cwd=ROOT, text=True).strip()
    result = {}
    for path in sorted({relative(path) for path in paths}):
        blob = subprocess.check_output(["git", "show", f"{head}:{path}"], cwd=ROOT)
        actual = frozen.sha256(ROOT / path)
        if digest(blob) != actual:
            raise ValueError(f"Uncommitted or changed configuration/source: {path}")
        result[path] = actual
    return head, result


def validate_preflight_report(report, authorization_sha256):
    if report.get("schema_version") != preflight.SCHEMA or report.get("passed") is not True or report.get("status") != "complete":
        raise PermissionError("A complete successful v2 preflight is required; failed reports never authorize fitting")
    if report.get("authorization_sha256") != authorization_sha256 or report.get("pretrained_sha256") != frozen.PRETRAINED_SHA256:
        raise ValueError("Preflight authorization/pretrained binding mismatch")
    replicas = report.get("replicas", [])
    if len(replicas) != 2 or [row.get("replica") for row in replicas] != [0, 1]:
        raise ValueError("Both prescribed independent preflight replicas are required")
    comparisons = preflight.require_identical_replicas(*replicas)
    if comparisons != report.get("deterministic_comparison_sha256"):
        raise ValueError("Saved deterministic comparison does not reproduce")
    for row in replicas:
        if row.get("authorization_sha256") != authorization_sha256:
            raise ValueError("Worker authorization binding mismatch")
    if any(report.get(key) != 0 for key in ("study_states_used", "dataset_images_used", "comparator_training_runs", "simulator_runs")):
        raise ValueError("Preflight was not synthetic-only")
    return replicas[0]["environment"]


def verify_gate(args, *, operation, acknowledged):
    """No Torch import, model initialization or image reads precede this guard."""
    authorization = frozen.authorize(args.protocol, acknowledged=acknowledged, operation=operation)
    _, _, document, sources = preflight.authorize_preflight(SimpleNamespace(
        protocol=args.protocol, acknowledge_authorized_preflight=acknowledged,
        pretrained_weights=args.pretrained_weights, device=args.device))
    if Path(args.preflight).resolve() != (ROOT / document["gates"]["preflight_report"]).resolve():
        raise ValueError("Use the exact author-bound successful preflight path")
    report = read(args.preflight)
    environment = validate_preflight_report(report, authorization.protocol_sha256)
    if environment["device"] != args.device:
        raise ValueError("Requested CUDA selection differs from the successful preflight")
    for rel, expected in report["source_sha256"].items():
        frozen.verify_hash(ROOT / rel, expected)
        sources[rel] = expected
    for worker in report["replicas"]:
        for rel, expected in worker["source_sha256"].items():
            frozen.verify_hash(ROOT / rel, expected)
            sources[rel] = expected
    for rel, expected in {
        "data/vla_planner_v1/records.jsonl": frozen.RECORDS_SHA256,
        "data/vla_planner_v1/metadata.json": frozen.METADATA_SHA256,
        "data/full_task_v1/manifest.json": frozen.MANIFEST_SHA256,
        "artifacts/research/useful_veto_unique_image_targets.csv": frozen.MAPPING_SHA256,
    }.items():
        frozen.verify_hash(ROOT / rel, expected)
        sources[rel] = expected
    paths = [ROOT / rel for rel in sources] + [args.protocol, args.preflight] + [ROOT / rel for rel in IMPLEMENTATIONS]
    head, committed = committed_hashes(paths)
    return {"authorization": authorization, "document": document, "preflight": report,
        "environment": environment, "verified_HEAD": head, "committed_source_sha256": committed,
        "binding": {"authorization_path": relative(args.protocol), "authorization_sha256": authorization.protocol_sha256,
            "preflight_path": relative(args.preflight), "preflight_sha256": frozen.sha256(args.preflight),
            "environment_sha256": digest(packed(environment)), "source_sha256": committed,
            "fit_seeds": list(frozen.FIT_SEEDS), "recipe": frozen.RECIPE}}


def verify_live_environment(gate, device):
    """Authorized caller only; rechecks the complete committed preflight environment."""
    if os.environ.get("CUBLAS_WORKSPACE_CONFIG", ":4096:8") != ":4096:8":
        raise RuntimeError("Frozen cuBLAS workspace changed")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    import numpy as np
    import torch
    import torchvision
    from PIL import __version__ as pillow_version
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; no fallback")
    if device != "cuda":
        torch.cuda.set_device(device)
    properties = torch.cuda.get_device_properties(device)
    listing = subprocess.check_output(["nvidia-smi", "-L"], text=True, timeout=30)
    driver = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid,driver_version", "--format=csv,noheader"], text=True, timeout=30)
    capability = torch.cuda.get_device_capability(device)
    identity = preflight.query_driver_identity(torch.cuda.current_device())
    uuid = str(getattr(properties, "uuid", "unavailable"))
    preflight.verify_device_identity(gate["document"], name=properties.name, device_uuid=uuid,
        listing=listing, capability=capability, driver_identity=identity)
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("Frozen BF16 execution is unavailable")
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    live = {"python": platform.python_version(), "numpy": str(np.__version__), "torch": str(torch.__version__),
        "torchvision": str(torchvision.__version__), "Pillow": pillow_version, "cuda_runtime": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version(), "device": device, "device_name": properties.name,
        "device_uuid": uuid, "compute_capability": list(capability), "total_memory_bytes": properties.total_memory,
        "multiprocessor_count": properties.multi_processor_count, "cuda_driver_identity": identity,
        "nvidia_smi_device_listing": listing, "nvidia_smi_driver_listing": driver,
        "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "CUBLAS_WORKSPACE_CONFIG": os.environ["CUBLAS_WORKSPACE_CONFIG"],
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "cudnn_deterministic": torch.backends.cudnn.deterministic, "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "matmul_allow_tf32_unchanged_default": torch.backends.cuda.matmul.allow_tf32,
        "cudnn_allow_tf32_unchanged_default": torch.backends.cudnn.allow_tf32,
        "float32_matmul_precision_unchanged_default": torch.get_float32_matmul_precision(),
        "cpu_threads": torch.get_num_threads(), "cpu_interop_threads": torch.get_num_interop_threads()}
    if packed(live) != packed(gate["environment"]):
        changed = sorted(key for key in set(live) | set(gate["environment"]) if live.get(key) != gate["environment"].get(key))
        raise RuntimeError(f"Committed preflight environment changed: {changed}; STOP")
    return torch


def confusion_metrics(confusion):
    if len(confusion) != 6 or any(len(row) != 6 for row in confusion):
        raise ValueError("Expected six-class true-row/predicted-column confusion matrix")
    if any(type(count) is not int or count < 0 for row in confusion for count in row):
        raise ValueError("Confusion entries must be nonnegative integers")
    support = [sum(row) for row in confusion]
    total = sum(support)
    if total == 0:
        raise ValueError("No held-out examples")
    per_class = {}
    for i in range(6):
        tp, predicted = confusion[i][i], sum(row[i] for row in confusion)
        precision, recall = (tp/predicted if predicted else 0.0), (tp/support[i] if support[i] else 0.0)
        per_class[str(i+1)] = {"support": support[i], "predicted_count": predicted, "precision": precision,
            "recall": recall, "f1": 2*precision*recall/(precision+recall) if precision+recall else 0.0}
    return {"accuracy": sum(confusion[i][i] for i in range(6))/total,
        "macro_recall": sum(row["recall"] for row in per_class.values())/6,
        "macro_f1": sum(row["f1"] for row in per_class.values())/6, "total": total,
        "per_class": per_class, "confusion_rows_true_columns_predicted_phases_1to6": confusion,
        "zero_division": 0, "class_order": [1, 2, 3, 4, 5, 6]}


def validate_training_validation(value):
    metrics = confusion_metrics(value["confusion_rows_true_columns_predicted_phases_1to6"])
    if tuple(sum(row) for row in value["confusion_rows_true_columns_predicted_phases_1to6"]) != frozen.VALIDATION_COUNTS:
        raise ValueError("Validation population changed")
    expected = {key: metrics[key] for key in ("accuracy", "macro_recall", "total", "confusion_rows_true_columns_predicted_phases_1to6")}
    expected["per_class_recall"] = {key: row["recall"] for key, row in metrics["per_class"].items()}
    if value != expected:
        raise ValueError("Saved validation metric does not reproduce from its confusion counts")
    return metrics


def validate_fit_document(document, seed, gate):
    if document.get("status") != "complete" or document.get("optimizer_updates") != 264 or document.get("test_evaluation_performed") is not False:
        raise ValueError("Incomplete/altered image-only fit; no silent resume")
    provenance = document["provenance"]
    expected = {"fit_seed": seed, "protocol_sha256": gate["authorization"].protocol_sha256,
        "recipe": frozen.RECIPE, "mapping_sha256": frozen.MAPPING_SHA256,
        "pretrained_sha256": frozen.PRETRAINED_SHA256, "records_sha256": frozen.RECORDS_SHA256,
        "metadata_sha256_provenance_only": frozen.METADATA_SHA256, "source_manifest_sha256": frozen.MANIFEST_SHA256,
        "parameter_count": frozen.EXPECTED_PARAMETERS, "train_images": 2794, "validation_images": 707,
        "train_generator_seed": seed, "validation_generator_seed": seed+1,
        "deterministic_algorithms": True, "cudnn_deterministic": True, "cudnn_benchmark": False,
        "no_test_images_loaded_or_evaluated": True}
    env = gate["environment"]
    expected.update({key: env[other] for key, other in (("python", "python"), ("numpy", "numpy"),
        ("torch", "torch"), ("torchvision", "torchvision"), ("cuda", "cuda_runtime"), ("gpu", "device_name"), ("device", "device"))})
    if any(provenance.get(key) != value for key, value in expected.items()):
        raise ValueError(f"Seed {seed}: training provenance/recipe/environment mismatch")
    required_sources = {"scripts/train_useful_veto_image_only.py", "src/mise/learning/useful_veto_image_only.py",
                        "docs/research/useful-veto-comparator-design.md"}
    if set(provenance["source_sha256"]) != required_sources:
        raise ValueError("Training implementation source ledger is incomplete")
    for path, value in provenance["source_sha256"].items():
        if gate["binding"]["source_sha256"].get(path) != value:
            raise ValueError("Fit implementation differs from the committed preflight configuration")
    epochs = document["epochs"]
    if len(epochs) != 12:
        raise ValueError("All twelve epoch records are required")
    best, selected, improvements = -1.0, None, []
    for epoch, row in enumerate(epochs, 1):
        if row["epoch"] != epoch or row["optimizer_updates"] != 22*epoch:
            raise ValueError("Epoch order/update count changed")
        if not math.isfinite(row["train_loss"]) or row["train_loss"] < 0:
            raise ValueError("Invalid training loss")
        validate_training_validation(row["validation"])
        score = row["validation"]["macro_recall"]
        if score > best:
            best, selected = score, epoch
            improvements.append(epoch)
    if (document["best_epoch"] != selected or document["best_validation_macro_recall"] != best
            or document["selected_epoch_checkpoint"] != f"checkpoint_epoch_{selected:02d}.pt"):
        raise ValueError("Checkpoint is not the earliest strict-best validation selection")
    if not math.isfinite(document["training_wall_seconds"]) or document["training_wall_seconds"] < 0:
        raise ValueError("Invalid training timing")
    return improvements


def verify_fit(seed, gate, *, root=MODEL_ROOT):
    directory = Path(root) / f"seed_{seed}"
    if not directory.exists():
        return None
    if not (directory / "training_provenance.json").is_file() or (directory / "training_failure.json").exists():
        raise ValueError(f"Interrupted/failed seed {seed} output preserved; STOP, never silently resume")
    document = read(directory / "training_provenance.json")
    improvements = validate_fit_document(document, seed, gate)
    # This proof must also cover completed fits accepted after a restart and
    # fits used by the evaluator, not only a just-finished trainer subprocess.
    training_head = document["provenance"].get("local_training_HEAD")
    if not isinstance(training_head, str) or re.fullmatch(r"[0-9a-f]{40}", training_head) is None:
        raise ValueError("Fit must record an exact local training commit, not a moving Git reference")
    verified_head, historical_sources = committed_hashes(
        [ROOT / path for path in gate["binding"]["source_sha256"]], training_head)
    if verified_head != training_head or historical_sources != gate["binding"]["source_sha256"]:
        raise ValueError("Recorded training commit does not bind the complete frozen source/environment configuration")
    if read(directory / "training_plan.json") != {key: value for key, value in document["provenance"].items() if key != "parameter_count"}:
        raise ValueError("Pre-training plan differs from the completed fit provenance")
    if {path.name for path in directory.glob("checkpoint_epoch_*.pt")} != {f"checkpoint_epoch_{epoch:02d}.pt" for epoch in improvements}:
        raise ValueError("Improving-epoch checkpoint inventory changed")
    for row in document["epochs"]:
        if read(directory / f"epoch_{row['epoch']:02d}.json") != row:
            raise ValueError("Epoch file and final training provenance disagree")
    checkpoint = directory / "checkpoint.pt"
    checkpoint_sha = frozen.verify_hash(checkpoint, document["checkpoint_sha256"])
    if frozen.sha256(directory / document["selected_epoch_checkpoint"]) != checkpoint_sha:
        raise ValueError("Canonical checkpoint is not the selected immutable epoch checkpoint")
    return {"seed": seed, "path": relative(checkpoint), "sha256": checkpoint_sha,
        "training_provenance_path": relative(directory / "training_provenance.json"),
        "training_provenance_sha256": frozen.sha256(directory / "training_provenance.json"),
        "best_epoch": document["best_epoch"], "validation": document["epochs"][document["best_epoch"]-1]["validation"],
        "training_wall_seconds": document["training_wall_seconds"], "parameter_count": frozen.EXPECTED_PARAMETERS,
        "training_local_HEAD": training_head}


def verify_panel(panel, entries, gate):
    if (panel.get("schema_version") != PANEL_SCHEMA or panel.get("status") != "complete"
            or panel.get("sealed_before_held_out_inference") is not True
            or panel.get("fit_seeds") != list(frozen.FIT_SEEDS)
            or panel.get("binding") != gate["binding"] or panel.get("checkpoints") != entries):
        raise ValueError("Fixed five-checkpoint seal does not match verified complete fits/configuration")
    if len(entries) != 5 or any(entry is None for entry in entries):
        raise ValueError("All five complete checkpoints are required before held-out evaluation")


def describe(values):
    return {"mean": statistics.mean(values), "sample_sd": statistics.stdev(values),
            "min": min(values), "max": max(values), "count": len(values)}
