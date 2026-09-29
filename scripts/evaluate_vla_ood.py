"""Evaluate preregistered OOD conditions on the frozen fresh VLA holdout.

This runner never repeats clean inference. Each new condition is saved once,
with predictions in the exact order of the immutable fresh records. Resume
validates complete condition files, including their metrics and image hashes.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import PIL
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from evaluate_vla_planner_causal import MEAN, STD, preprocess
from evaluate_vla_planner_test import classification_metrics
from mise.learning.vla_planner import (
    MAX_TOKENS,
    VOCAB,
    VLAPlanner,
    VLAPlannerConfig,
    tokenize,
    words,
)
from vla_ood_common import (
    PROTOCOL,
    ROOT,
    command_for,
    conditions,
    dump_new,
    example_id,
    load_inputs,
    sha256,
    transform_image,
)


OUTPUT = ROOT / "artifacts/research/vla_ood_per_condition"
SCHEMA = "mise.research.vla-ood-condition.v1"


def json_digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def require_pushed_protocol(protocol: dict) -> dict:
    """Require both preregistration files to exist unchanged on research/main."""
    paths = [PROTOCOL, ROOT / protocol["language"]["companion"]]
    relative = [str(path.relative_to(ROOT)) for path in paths]

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    git("ls-files", "--error-unmatch", "--", *relative)
    subprocess.run(
        ["git", "diff", "--exit-code", "HEAD", "--", *relative],
        cwd=ROOT, check=True, stdout=subprocess.DEVNULL,
    )
    remote_commit = git("rev-parse", "research/main")
    freezes = {}
    for path, relative_path in zip(paths, relative):
        freeze_commit = git("log", "-1", "--format=%H", "HEAD", "--", relative_path)
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", freeze_commit, remote_commit],
            cwd=ROOT, check=True,
        )
        remote_blob = subprocess.check_output(
            ["git", "show", f"{remote_commit}:{relative_path}"], cwd=ROOT,
        )
        if hashlib.sha256(remote_blob).hexdigest() != sha256(path):
            raise ValueError(f"preregistration differs from research/main: {relative_path}")
        freezes[relative_path] = freeze_commit
    return {"research_main_commit": remote_commit, "file_freeze_commits": freezes}


def normalized_image(array: np.ndarray) -> np.ndarray:
    image = array.astype(np.float32).transpose(2, 0, 1) / 255.0
    return (image - MEAN) / STD


def build_image_cache(
    records: list[dict], condition: dict, protocol: dict,
) -> tuple[dict[str, np.ndarray], str, float]:
    start = time.monotonic()
    root = ROOT / protocol["population"]["dataset"]
    size = protocol["inference"]["image_size"]
    cache = {}
    digest = hashlib.sha256()
    for path in dict.fromkeys(row["image"] for row in records):
        with Image.open(root / path) as source:
            image = source.convert("RGB")
        if image.size != (256, 256):
            raise ValueError(f"unexpected native image dimensions: {path}: {image.size}")
        transformed = transform_image(image, path, condition, protocol)
        if transformed.mode != "RGB" or transformed.size != image.size:
            raise ValueError(f"transform changed image mode or dimensions: {path}")
        resized = transformed.resize((size, size), Image.Resampling.BILINEAR)
        array = np.asarray(resized, dtype=np.uint8).copy()
        array.setflags(write=False)
        cache[path] = array
        encoded_path = path.encode("utf-8")
        digest.update(len(encoded_path).to_bytes(8, "big"))
        digest.update(encoded_path)
        digest.update(array.tobytes(order="C"))
    return cache, digest.hexdigest(), time.monotonic() - start


def canonical_checks(records: list[dict], protocol: dict) -> dict:
    """Check preprocessing equivalence without evaluating any clean examples."""
    inference = protocol["inference"]
    if (
        inference["image_size"] != 128 or inference["batch_size"] != 128
        or inference["shuffle"] is not False or inference["cuda_autocast"] != "bfloat16"
        or inference["normalization_mean"] != [0.485, 0.456, 0.406]
        or inference["normalization_std"] != [0.229, 0.224, 0.225]
        or MAX_TOKENS != 24
    ):
        raise ValueError("frozen inference settings changed")
    paths = list(dict.fromkeys(row["image"] for row in records))
    selected = [paths[0], paths[len(paths) // 2], paths[-1]]
    root = ROOT / protocol["population"]["dataset"]
    for path in selected:
        with Image.open(root / path) as source:
            resized = source.convert("RGB").resize((128, 128), Image.Resampling.BILINEAR)
        actual = normalized_image(np.asarray(resized, dtype=np.uint8))
        if not np.array_equal(actual, preprocess(root / path, 128)):
            raise ValueError(f"cached preprocessing differs from canonical preprocessing: {path}")
    for command in dict.fromkeys(row["command"] for row in records):
        ids, mask = tokenize(command)
        tokens = words(command)
        if len(tokens) > MAX_TOKENS:
            raise ValueError("canonical command requires token truncation")
        expected = [VOCAB.get(word, VOCAB["<unk>"]) for word in tokens]
        expected += [VOCAB["<pad>"]] * (MAX_TOKENS - len(tokens))
        if ids != expected or sum(mask) != len(tokens):
            raise ValueError("canonical tokenizer equivalence check failed")
    return {
        "canonical_image_preprocess_exactly_equal": True,
        "checked_image_paths": selected,
        "canonical_unique_commands_checked": len({row["command"] for row in records}),
        "unchanged_tokenizer_max_tokens": MAX_TOKENS,
        "frozen_vocabulary_sha256": json_digest(VOCAB),
        "clean_model_inference_performed": False,
    }


class CachedDataset(Dataset):
    def __init__(self, records: list[dict], commands: list[str], images: dict[str, np.ndarray]):
        self.records = records
        self.images = images
        encoded = {}
        for command in dict.fromkeys(commands):
            if len(words(command)) > MAX_TOKENS:
                raise ValueError(f"OOD command requires forbidden truncation: {command}")
            ids, mask = tokenize(command)
            encoded[command] = (
                torch.tensor(ids, dtype=torch.long),
                torch.tensor(mask, dtype=torch.float32),
            )
        self.tokens = [encoded[command] for command in commands]

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int):
        row = self.records[index]
        ids, mask = self.tokens[index]
        return (
            torch.from_numpy(normalized_image(self.images[row["image"]])),
            ids, mask, int(row["label"]),
        )


def trajectory_metrics(predictions: list[int], records: list[dict]) -> dict:
    indices = defaultdict(list)
    for index, row in enumerate(records):
        indices[int(row["seed"])].append(index)
    per_trajectory = {}
    for seed, selected in sorted(indices.items()):
        predicted = [predictions[index] for index in selected]
        labels = [int(records[index]["label"]) for index in selected]
        failures = Counter(label for prediction, label in zip(predicted, labels) if prediction != label)
        per_trajectory[str(seed)] = {
            **classification_metrics(predicted, labels, 7),
            "trajectory_id": f"test-{seed}",
            "record_count": len(selected),
            "all_examples_correct": not failures,
            "failures_by_true_class": {str(label): failures[label] for label in range(7)},
        }
    return per_trajectory


@torch.inference_mode()
def evaluate_seed(seed: int, protocol: dict, records: list[dict], dataset: CachedDataset, device: str) -> dict:
    checkpoint = ROOT / protocol["models"]["directory_pattern"].format(seed=seed)
    expected_hash = protocol["models"]["checkpoint_sha256"][seed]
    if sha256(checkpoint) != expected_hash:
        raise ValueError(f"checkpoint hash mismatch: seed {seed}")
    torch.cuda.synchronize(device)
    start = time.monotonic()
    payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
    config = VLAPlannerConfig(**payload["config"])
    if config.image_size != 128 or config.classes != 7 or config.max_tokens != MAX_TOKENS:
        raise ValueError(f"checkpoint configuration changed: seed {seed}")
    model = VLAPlanner(config, pretrained_backbone=False)
    model.load_state_dict(payload["model"])
    model.to(device).eval()
    loader = DataLoader(dataset, batch_size=128, shuffle=False, num_workers=2, pin_memory=True)
    predictions, observed_labels = [], []
    for image, ids, mask, labels in loader:
        with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
            logits = model(
                image.to(device, non_blocking=True),
                ids.to(device, non_blocking=True),
                mask.to(device, non_blocking=True),
            )
        predictions.extend(logits.argmax(-1).cpu().tolist())
        observed_labels.extend(labels.tolist())
    torch.cuda.synchronize(device)
    wall = time.monotonic() - start
    labels = [int(row["label"]) for row in records]
    if observed_labels != labels:
        raise ValueError("inference record ordering changed")
    result = {
        "training_seed": seed,
        "checkpoint_sha256": expected_hash,
        "checkpoint_epoch": payload["epoch"],
        "frame_command_metrics": classification_metrics(predictions, labels, 7),
        "per_trajectory": trajectory_metrics(predictions, records),
        "predictions": predictions,
        "runtime_seconds": wall,
    }
    del model, payload, loader
    torch.cuda.empty_cache()
    if sha256(checkpoint) != expected_hash:
        raise ValueError(f"checkpoint changed during inference: seed {seed}")
    return result


def provenance(device: str) -> dict:
    properties = torch.cuda.get_device_properties(device)
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "logical_cpu_count": os.cpu_count(),
        "numpy": np.__version__,
        "pillow": PIL.__version__,
        "torch": torch.__version__,
        "torchvision": importlib.metadata.version("torchvision"),
        "cuda": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version(),
        "device": device,
        "gpu_name": properties.name,
        "gpu_total_memory_bytes": properties.total_memory,
        "gpu_compute_capability": [properties.major, properties.minor],
        "torch_num_threads": torch.get_num_threads(),
        "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "cudnn_deterministic": torch.backends.cudnn.deterministic,
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
        "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,
        "loader_num_workers": 2,
        "image_cache_dtype": "uint8_HWC_RGB_128x128",
        "image_cache_hash_format": "first_occurrence_path_order:8byte_big_endian_UTF8_path_length,path_bytes,C_order_uint8_pixels",
        "evaluator_sha256": sha256(Path(__file__)),
        "common_implementation_sha256": sha256(ROOT / "scripts/vla_ood_common.py"),
    }


def validate_completed(path: Path, expected: dict, protocol: dict, records: list[dict]) -> None:
    saved = json.loads(path.read_text())
    for key in (
        "schema_version", "status", "condition", "protocol_sha256", "records_sha256",
        "image_cache_sha256", "commands_sha256", "ordered_example_ids_sha256",
    ):
        if saved.get(key) != expected[key]:
            raise ValueError(f"cannot resume mismatched {key}: {path}")
    for key in ("evaluator_sha256", "common_implementation_sha256"):
        if saved.get("provenance", {}).get(key) != expected["provenance"][key]:
            raise ValueError(f"cannot resume after changing {key}: {path}")
    seeds = list(protocol["models"]["checkpoint_sha256"])
    if [row.get("training_seed") for row in saved.get("per_seed", [])] != seeds:
        raise ValueError(f"cannot resume incomplete or reordered model results: {path}")
    labels = [int(row["label"]) for row in records]
    for result in saved["per_seed"]:
        seed = result["training_seed"]
        if result.get("checkpoint_sha256") != protocol["models"]["checkpoint_sha256"][seed]:
            raise ValueError(f"cannot resume checkpoint mismatch: {path}: {seed}")
        predicted = result.get("predictions", [])
        if len(predicted) != len(records) or any(type(value) is not int or not 0 <= value < 7 for value in predicted):
            raise ValueError(f"cannot resume invalid ordered predictions: {path}: {seed}")
        if result.get("frame_command_metrics") != classification_metrics(predicted, labels, 7):
            raise ValueError(f"cannot resume invalid frame metrics: {path}: {seed}")
        if result.get("per_trajectory") != trajectory_metrics(predicted, records):
            raise ValueError(f"cannot resume invalid trajectory metrics: {path}: {seed}")
        if not isinstance(result.get("runtime_seconds"), (float, int)) or result["runtime_seconds"] <= 0:
            raise ValueError(f"cannot resume invalid inference runtime: {path}: {seed}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", help="Evaluate one preregistered condition instead of all 24")
    parser.add_argument("--resume", action="store_true", help="Skip only fully validated completed conditions")
    parser.add_argument("--device", default="cuda", help="CUDA device; frozen inference uses bfloat16")
    args = parser.parse_args()
    protocol, records, _baseline = load_inputs()
    freeze = require_pushed_protocol(protocol)
    selected = conditions(protocol)
    if args.condition is not None:
        selected = [condition for condition in selected if condition["id"] == args.condition]
        if not selected:
            raise ValueError(f"condition is not preregistered: {args.condition}")
    if not args.device.startswith("cuda") or not torch.cuda.is_available():
        raise ValueError("frozen OOD evaluation requires CUDA with bfloat16 support")
    with torch.cuda.device(args.device):
        if not torch.cuda.is_bf16_supported():
            raise ValueError("selected CUDA device does not support frozen bfloat16 inference")
    # Detect existing outputs before any inference; --resume never replaces them.
    if not args.resume:
        existing = [OUTPUT / f"{condition['id']}.json" for condition in selected if (OUTPUT / f"{condition['id']}.json").exists()]
        if existing:
            raise FileExistsError(f"refusing to overwrite existing results: {existing}")
    checks = canonical_checks(records, protocol)
    environment = provenance(args.device)
    paraphrases = json.loads((ROOT / protocol["language"]["companion"]).read_text())
    identifiers = [example_id(row) for row in records]
    if len(set(identifiers)) != len(records):
        raise ValueError("ordered example identifiers are not unique")
    clean_cache = None
    for condition in selected:
        output = OUTPUT / f"{condition['id']}.json"
        if condition["visual_family"] is None and clean_cache is not None:
            images, image_digest, _ = clean_cache
            transform_wall = 0.0
        else:
            images, image_digest, transform_wall = build_image_cache(records, condition, protocol)
            if condition["visual_family"] is None:
                clean_cache = images, image_digest, transform_wall
        commands = [command_for(row, condition["language_set"], paraphrases) for row in records]
        result = {
            "schema_version": SCHEMA,
            "status": "complete",
            "condition": condition,
            "protocol_sha256": sha256(PROTOCOL),
            "records_sha256": protocol["population"]["fresh_records_sha256"],
            "image_cache_sha256": image_digest,
            "commands_sha256": json_digest(commands),
            "ordered_example_ids_sha256": json_digest(identifiers),
            "examples": len(records),
            "unique_images": len(images),
            "independent_represented_trajectories": len({row["seed"] for row in records}),
            "image_transform_wall_seconds": transform_wall,
            "canonical_checks": checks,
            "provenance": environment,
            "protocol_freeze": freeze,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "per_seed": [],
        }
        if output.exists():
            validate_completed(output, result, protocol, records)
            print(json.dumps({"condition": condition["id"], "status": "validated_existing_complete"}), flush=True)
            continue
        dataset = CachedDataset(records, commands, images)
        for seed in protocol["models"]["checkpoint_sha256"]:
            evaluated = evaluate_seed(seed, protocol, records, dataset, args.device)
            result["per_seed"].append(evaluated)
            print(json.dumps({
                "condition": condition["id"], "training_seed": seed,
                "accuracy": evaluated["frame_command_metrics"]["accuracy"],
                "runtime_seconds": evaluated["runtime_seconds"],
            }), flush=True)
        dump_new(output, result)
        del dataset
        print(json.dumps({"condition": condition["id"], "status": "saved", "output": str(output.relative_to(ROOT))}), flush=True)


if __name__ == "__main__":
    main()
