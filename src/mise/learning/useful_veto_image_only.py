"""Guarded future six-class image-only reference; safe, Torch-free import.

This is a different-supervision phase reference, not a same-objective modality
ablation or trained validity detector. Construction and inference are separately
authorized. No network download is implemented. Contract tests need no tensors.
"""
from __future__ import annotations

import csv
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import io
import json
import math
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[3]
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
TRAIN_COUNTS = (440, 380, 560, 300, 534, 580)
VALIDATION_COUNTS = (110, 95, 140, 75, 142, 145)
TEST_COUNTS = (88, 76, 112, 60, 103, 116)
MAPPING_SHA256 = "e623a722b4e9c3bb09b7f2771ef06e90bbd709e49699e1491b54db3752270536"
RECORDS_SHA256 = "15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82"
METADATA_SHA256 = "41d004c068d78905ab3c8cf222205915a1da69962df5bb69f5aba6f7c2558e91"
MANIFEST_SHA256 = "8a33bb7700855cfce8937ef9aac378b754cab01355bbb71fb2de11e49d7764a9"
PRETRAINED_SHA256 = "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"
CHECKPOINT_SCHEMA = "mise.useful-veto.image-only-checkpoint.v1"
PHASE_SEMANTICS = "source_task.step_id_active_controller_phase_not_physical_validity"
EXPECTED_PARAMETERS = 11376198


@dataclass(frozen=True)
class ImageOnlyConfig:
    image_size: int = 128
    visual_dim: int = 256
    hidden_dim: int = 256
    classes: int = 6
    phase_offset: int = 1
    dropout: float = 0.1

    def to_dict(self):
        return asdict(self)


RECIPE = {
    "epochs": 12, "batch_size": 128, "learning_rate": 0.0002,
    "weight_decay": 0.0001, "betas": [0.9, 0.999], "epsilon": 1e-8,
    "optimizer": "AdamW", "fused": True, "scheduler": "CosineAnnealingLR",
    "T_max": 12, "eta_min": 0.0, "gradient_clip_norm": 1.0,
    "gradient_scaler": False, "gradient_accumulation": False,
    "training_autocast": "CUDA_bfloat16", "validation_autocast": False,
    "workers": 2, "drop_last": False, "pin_memory": True,
    "train_shuffle": True, "validation_shuffle": False,
    "train_class_counts": list(TRAIN_COUNTS), "validation_class_counts": list(VALIDATION_COUNTS),
    "batches_per_epoch": 22, "total_optimizer_updates": 264,
    "class_weights": "inverse_train_counts_normalized_to_mean_one",
    "selection": "maximum_validation_macro_recall_strict_greater_earliest_tie",
    "preprocessing": "RGB_PIL_bilinear128_float32_div255_ImageNet_mean_std_no_augmentation",
    "mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225],
    "all_weights_trainable": True, "cublas_workspace_config": ":4096:8",
    "no_test_selection": True,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_hash(path: Path, expected: str) -> str:
    actual = sha256(path)
    if actual != expected:
        raise ValueError(f"Frozen input hash mismatch: {path}")
    return actual


@dataclass(frozen=True)
class Authorization:
    protocol_path: str
    protocol_sha256: str
    operation: str


def authorize(protocol_path: Path, *, acknowledged: bool, operation: str) -> Authorization:
    """Must run before importing Torch, loading weights or constructing models."""
    if operation not in ("training", "model_inference"):
        raise ValueError("Unknown authorization operation")
    if acknowledged is not True:
        raise PermissionError(f"Separate explicit {operation} acknowledgement is required")
    import yaml
    path = Path(protocol_path).resolve()
    raw = path.read_bytes()
    protocol = yaml.safe_load(raw)
    if not isinstance(protocol, dict) or protocol.get(f"{operation}_authorized") is not True:
        raise PermissionError(f"Protocol does not authorize {operation}; no model code was imported")
    if protocol.get("schema_version") != "mise.research.useful-veto.v1":
        raise ValueError("Unexpected useful-veto protocol schema")
    return Authorization(str(path), hashlib.sha256(raw).hexdigest(), operation)


def revalidate(authorization: Authorization, *, operation=None) -> None:
    if not isinstance(authorization, Authorization):
        raise PermissionError("An explicit protocol authorization is required")
    if operation is not None and authorization.operation != operation:
        raise PermissionError("Authorization has the wrong operation")
    current = authorize(Path(authorization.protocol_path), acknowledged=True, operation=authorization.operation)
    if current != authorization:
        raise PermissionError("Authorization protocol changed after verification")


def phase_to_index(phase: int) -> int:
    if type(phase) is not int or not 1 <= phase <= 6:
        raise ValueError("Image-only target must be an integer phase in 1..6")
    return phase - 1


def index_to_phase(index: int) -> int:
    if type(index) is not int or not 0 <= index < 6:
        raise ValueError("Six-class prediction index must be in 0..5")
    return index + 1


def decode_logits(logits) -> int:
    """Pure contract helper; six supplied numbers, not a model evaluation."""
    if len(logits) != 6 or any(isinstance(value, bool) or not math.isfinite(float(value)) for value in logits):
        raise ValueError("Exactly six finite numeric logits are required")
    return index_to_phase(max(range(6), key=lambda index: float(logits[index])))


def gate_accepts(phase: int, eligible_phase: int, completed_ids) -> bool:
    """External unchanged two-route rule; never a network input."""
    if type(phase) is not int or not 0 <= phase <= 6:
        raise ValueError("Gate phase must be an integer class 0..6")
    phase_to_index(eligible_phase)
    completed_ids = list(completed_ids)
    if any(type(value) is not int or value < 1 for value in completed_ids):
        raise ValueError("Completed IDs must be positive integer IDs")
    completed = [value for value in completed_ids if 1 <= value <= 6]
    latest = max(completed) if completed else None
    return phase == eligible_phase or (latest is not None and phase == latest)


def normalize_mapping_rows(rows, manifest) -> list[dict]:
    """Pure semantic/split checks; no image read or model import."""
    episodes = {row["episode_id"]: row for row in manifest["episodes"]}
    normalized, seen_images, seen_frames, pixel_groups = [], set(), set(), {}
    for source in rows:
        row = dict(source)
        for name in ("source_seed", "source_frame", "physical_phase_label", "chosen_image_only_target"):
            row[name] = int(row[name])
        phase = row["chosen_image_only_target"]
        row["target_index"] = phase_to_index(phase)
        if row["physical_phase_label"] != phase or row["physical_phase_semantics"] != PHASE_SEMANTICS:
            raise ValueError("Physical source-phase mapping changed")
        spec = episodes.get(row["source_trajectory"])
        if spec is None or row["split"] != spec["split"] or row["source_seed"] != spec["seed"]:
            raise ValueError("Original trajectory split/seed changed")
        source_id = (row["source_trajectory"], row["source_frame"])
        if row["unique_image"] in seen_images or source_id in seen_frames:
            raise ValueError("Duplicate image or source frame in deduplicated mapping")
        seen_images.add(row["unique_image"])
        seen_frames.add(source_id)
        kinds = json.loads(row["all_original_kinds"])
        labels = json.loads(row["all_original_multimodal_labels"])
        commands = json.loads(row["all_original_command_variants"])
        if len(kinds) != 3 or set(kinds) != {"full_task", "matching_skill", "blocked_skill"} or len(labels) != 3 or len(commands) != 3:
            raise ValueError("Original command/label triplet is incomplete")
        if any(label != (0 if kind == "blocked_skill" else phase) for kind, label in zip(kinds, labels)):
            raise ValueError("Original multimodal label conflicts with the source phase")
        for name in ("decoded_rgb_sha256", "model_input_rgb128_sha256"):
            key = (name, row[name])
            if key in pixel_groups:
                raise ValueError("Exact duplicate model/source pixels require a new mapping audit")
            pixel_groups[key] = source_id
        normalized.append(row)
    return normalized


def class_counts(rows, *, split="train") -> tuple[int, ...]:
    if any(row["split"] != split for row in rows):
        raise ValueError("Class counts may not mix training and held-out rows")
    counts = Counter(phase_to_index(row["chosen_image_only_target"]) for row in rows)
    return tuple(counts.get(index, 0) for index in range(6))


def normalized_inverse_weights(counts) -> tuple[float, ...]:
    if len(counts) != 6 or any(type(count) is not int or count <= 0 for count in counts):
        raise ValueError("All six train-only classes need positive integer support")
    values = [1.0 / count for count in counts]
    mean = sum(values) / 6
    return tuple(value / mean for value in values)


def load_frozen_mapping(mapping_path: Path, manifest_path: Path) -> dict[str, list]:
    verify_hash(mapping_path, MAPPING_SHA256)
    verify_hash(manifest_path, MANIFEST_SHA256)
    with Path(mapping_path).open(newline="", encoding="utf-8") as stream:
        rows = normalize_mapping_rows(list(csv.DictReader(stream)), json.loads(Path(manifest_path).read_text()))
    splits = {split: [row for row in rows if row["split"] == split] for split in ("train", "validation", "test")}
    if sum(map(len, splits.values())) != len(rows):
        raise ValueError("Unknown mapping split")
    expected = {"train": (TRAIN_COUNTS, 20), "validation": (VALIDATION_COUNTS, 5), "test": (TEST_COUNTS, 4)}
    for split, (counts, trajectories) in expected.items():
        if class_counts(splits[split], split=split) != counts or len({row["source_trajectory"] for row in splits[split]}) != trajectories:
            raise ValueError(f"Frozen {split} population changed")
    return splits


def checkpoint_metadata(seed: int, epoch: int, validation: dict, provenance: dict) -> dict:
    if type(seed) is not int or seed not in FIT_SEEDS or type(epoch) is not int or not 1 <= epoch <= 12:
        raise ValueError("Unexpected fit seed or selected epoch")
    return {"schema_version": CHECKPOINT_SCHEMA, "config": ImageOnlyConfig().to_dict(),
            "fit_seed": seed, "epoch": epoch, "validation": validation,
            "phase_labels": [1, 2, 3, 4, 5, 6], "target_semantics": PHASE_SEMANTICS,
            "mapping_sha256": MAPPING_SHA256, "pretrained_sha256": PRETRAINED_SHA256,
            "train_only_class_counts": list(TRAIN_COUNTS), "recipe": RECIPE,
            "training_provenance": provenance}


def validate_checkpoint_metadata(payload: dict) -> None:
    checks = {
        "schema_version": CHECKPOINT_SCHEMA, "config": ImageOnlyConfig().to_dict(),
        "phase_labels": [1, 2, 3, 4, 5, 6], "target_semantics": PHASE_SEMANTICS,
        "mapping_sha256": MAPPING_SHA256, "pretrained_sha256": PRETRAINED_SHA256,
        "train_only_class_counts": list(TRAIN_COUNTS), "recipe": RECIPE,
    }
    for key, expected in checks.items():
        if payload.get(key) != expected:
            raise ValueError(f"Image-only checkpoint contract mismatch: {key}")
    if type(payload.get("fit_seed")) is not int or payload["fit_seed"] not in FIT_SEEDS:
        raise ValueError("Checkpoint fit seed is outside the fixed five-model panel")
    if type(payload.get("epoch")) is not int or not 1 <= payload["epoch"] <= 12:
        raise ValueError("Checkpoint epoch outside the frozen recipe")


def build_network(authorization: Authorization, *, pretrained_path: Path | None):
    """Lazy construction only after an authorization; never downloads weights."""
    revalidate(authorization)
    if authorization.operation == "training":
        if pretrained_path is None:
            raise ValueError("Training requires the frozen local ImageNet weights")
        verify_hash(pretrained_path, PRETRAINED_SHA256)
    elif pretrained_path is not None:
        raise ValueError("Runtime loads its complete checkpoint, not a new pretrained backbone")
    import torch
    from torch import nn
    from torchvision.models import resnet18

    class ImageOnlyNetwork(nn.Module):
        def __init__(self):
            super().__init__()
            self.config = ImageOnlyConfig()
            backbone = resnet18(weights=None)
            if pretrained_path is not None:
                backbone.load_state_dict(torch.load(pretrained_path, map_location="cpu", weights_only=True), strict=True)
            self.visual_backbone = nn.Sequential(*list(backbone.children())[:-1])
            self.visual_projection = nn.Sequential(nn.Linear(512, 256), nn.GELU(), nn.LayerNorm(256))
            self.head = nn.Sequential(nn.Linear(256, 256), nn.GELU(), nn.Dropout(0.1), nn.LayerNorm(256), nn.Linear(256, 6))

        def forward(self, image):
            return self.head(self.visual_projection(self.visual_backbone(image).flatten(1)))

    network = ImageOnlyNetwork()
    if sum(parameter.numel() for parameter in network.parameters()) != EXPECTED_PARAMETERS:
        raise ValueError("Image-only parameter count differs from the defined architecture")
    return network


def preprocess_rgb(image):
    import numpy as np
    from PIL import Image
    rgb = np.asarray(image)
    if rgb.dtype != np.uint8 or rgb.shape != (256, 256, 3):
        raise ValueError("Use unchanged native256x256 uint8 RGB")
    resized = Image.fromarray(rgb).resize((128, 128), Image.Resampling.BILINEAR)
    values = np.asarray(resized, dtype=np.float32).transpose(2, 0, 1) / 255.0
    mean = np.array(RECIPE["mean"], dtype=np.float32)[:, None, None]
    std = np.array(RECIPE["std"], dtype=np.float32)[:, None, None]
    return (values - mean) / std


class ImageOnlyDataset:
    """Map-style duck-typed dataset; construction itself does not read images."""
    def __init__(self, records, data_root: Path):
        self.records, self.root = records, Path(data_root).resolve()

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        row = self.records[index]
        path = (self.root / row["unique_image"]).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Dataset image escaped its frozen root")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["image_file_sha256"]:
            raise ValueError("Training/validation image bytes changed")
        import numpy as np
        from PIL import Image
        import torch
        with Image.open(io.BytesIO(raw)) as source:
            image = source.convert("RGB")
            pixels = np.asarray(image)
            pixel_hash = hashlib.sha256(str(image.size).encode() + b"\0" + image.tobytes()).hexdigest()
            resized_hash = hashlib.sha256(image.resize((128, 128), Image.Resampling.BILINEAR).tobytes()).hexdigest()
        if pixel_hash != row["decoded_rgb_sha256"] or resized_hash != row["model_input_rgb128_sha256"]:
            raise ValueError("Decoded/resized pixel bytes differ from the frozen mapping")
        return {"image": torch.from_numpy(preprocess_rgb(pixels)),
                "label": torch.tensor(phase_to_index(row["chosen_image_only_target"]), dtype=torch.long)}


class ImageOnlyRuntime:
    """Canonical image-only gate interface: predict(image), never predict(text)."""
    def __init__(self, checkpoint: Path, *, expected_sha256: str, protocol_path: Path,
                 acknowledge_authorized_inference: bool = False, device="cuda"):
        authorization = authorize(protocol_path, acknowledged=acknowledge_authorized_inference, operation="model_inference")
        if device != "cuda" and not (device.startswith("cuda:") and device[5:].isdigit()):
            raise ValueError("Frozen runtime requires CUDA; other precision needs an amendment")
        verify_hash(checkpoint, expected_sha256)
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("The frozen CUDA BF16 runtime is unavailable")
        if device != "cuda":
            torch.cuda.set_device(device)
        if not torch.cuda.is_bf16_supported():
            raise RuntimeError("The frozen CUDA BF16 runtime is unavailable")
        payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
        validate_checkpoint_metadata(payload)
        self.model = build_network(authorization, pretrained_path=None)
        self.model.load_state_dict(payload["model"], strict=True)
        self.model.to(device).eval()
        self.device, self.authorization, self.torch = device, authorization, torch
        self.checkpoint_epoch, self.fit_seed = payload["epoch"], payload["fit_seed"]

    def predict(self, image):
        revalidate(self.authorization, operation="model_inference")
        torch = self.torch
        torch.cuda.synchronize(self.device)
        started = time.perf_counter()
        with torch.inference_mode():
            tensor = torch.from_numpy(preprocess_rgb(image)[None]).to(self.device, non_blocking=True)
            with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
                logits = self.model(tensor)
            probabilities = torch.softmax(logits.float(), dim=-1)[0]
            index = int(probabilities.argmax().item())
            phase = index_to_phase(index)
            confidence = float(probabilities[index].item())
        torch.cuda.synchronize(self.device)
        return {"phase": phase, "confidence": confidence, "latency_ms": (time.perf_counter() - started) * 1000,
                "latency_scope": "synchronized_preprocessing_transfer_forward_softmax_decode_excludes_render_model_loading_authorization_check"}
