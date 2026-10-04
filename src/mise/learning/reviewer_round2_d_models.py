"""Isolated Experiment-D models, data contracts and guarded production paths.

D1 estimates SUPERVISION TARGET + REQUIRED OUTPUT/READOUT BUNDLE, never a
label-only causal effect. This module imports no Torch, simulator or CUDA at
module load. Scientific operations require a separately authorized protocol.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import time

ROOT = Path(__file__).resolve().parents[3]
COMMISSION_ROOT = ROOT / "artifacts/research/reviewer_round2_d_commissioning_v1"
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1")
CONTRAST_GRID = (1.0, 0.8, 0.5, 0.375, 0.25)
COMMAND = "Set the table."
PRETRAINED_SHA256 = "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"
ORIGINAL_RECORDS_SHA256 = "15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82"
ORIGINAL_COUNTS = (2794, 880, 760, 1120, 600, 1068, 1160)
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
HEAD_KEYS = ("fusion.4.weight", "fusion.4.bias")
SCHEMA = "mise.D.checkpoint.v1"
INTERPRETATION = "SUPERVISION TARGET + REQUIRED OUTPUT/READOUT BUNDLE"
REGISTRY_PATH = ROOT / "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json"
SELECTION_D1 = "earliest_strict_minimum_clean_validation_mean_unweighted_cross_entropy"
SELECTION_D2 = "earliest_strict_best_validation_macro_recall"
ORIGINAL_CHECKPOINTS = {
    42: "0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6",
    123: "8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347",
    2026: "6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98",
    3407: "aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5",
    7777: "1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22",
}


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path, expected):
    if file_sha256(path) != expected:
        raise ValueError(f"File hash changed: {path}")


def write_new(path, value):
    from mise.reviewer_round2_d_authority import write_new as durable_write
    return durable_write(path, value)


@dataclass(frozen=True)
class ModelPermit:
    operation: str
    mode: str
    protocol: Path
    output: Path
    population: str
    protocol_sha256: str


def model_authority(operation, *, mode, protocol, output, population):
    """First runtime action: common authority runs before data or model imports."""
    from mise.reviewer_round2_d_authority import authorize
    protocol, output = Path(protocol).resolve(), Path(output).resolve()
    authorize(operation, mode=mode, protocol=protocol, output=output,
              seed=None, population=population)
    return ModelPermit(operation, mode, protocol, output, population, file_sha256(protocol))


def revalidate(permit, operation=None):
    if not isinstance(permit, ModelPermit):
        raise PermissionError("Explicit model authorization required")
    if operation is not None and permit.operation != operation:
        raise PermissionError("Wrong model operation authorization")
    if file_sha256(permit.protocol) != permit.protocol_sha256:
        raise PermissionError("Authorization protocol changed")
    from mise.reviewer_round2_d_authority import authorize
    authorize(permit.operation, mode=permit.mode, protocol=permit.protocol,
              output=permit.output, seed=None, population=permit.population)


def stream_seed(seed, stream):
    if seed not in FIT_SEEDS or type(seed) is not int:
        raise ValueError("Fitting seed outside the frozen five-fit panel")
    key = f"mise-D-init-v1|{seed}|{stream}".encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big") % (2 ** 63)


def augmentation_draw(fit_seed, epoch, image_identity):
    if fit_seed not in FIT_SEEDS or not 1 <= epoch <= 12:
        raise ValueError("Unknown augmentation fit or epoch")
    if len(image_identity) != 64 or any(x not in "0123456789abcdef" for x in image_identity):
        raise ValueError("Sealed decoded RGB SHA-256 required")
    key = f"mise-D-photo-v1|{fit_seed}|{epoch}|{image_identity}".encode()
    rng = random.Random(int.from_bytes(hashlib.sha256(key).digest()[:8], "big"))
    applies = rng.random() < 0.8
    factors = {"brightness": rng.uniform(.8, 1.2), "contrast": rng.uniform(.7, 1.3),
               "saturation": rng.uniform(.8, 1.2)}
    order = list(factors)
    rng.shuffle(order)
    return {"apply": applies, "factors": factors, "order": order}


def decoded_hash(image):
    """Native decoded RGB bytes, dimensions fixed to 256 square by the contract."""
    if image.mode != "RGB" or image.size != (256, 256):
        raise ValueError("Native 256x256 RGB required")
    return hashlib.sha256(image.tobytes()).hexdigest()


def preprocess(image, *, augment=None, contrast=1.0):
    """PIL native RGB -> photometric -> bilinear128 -> float32 ImageNet."""
    import numpy as np
    from PIL import Image, ImageEnhance
    decoded_hash(image)
    if contrast not in CONTRAST_GRID:
        raise ValueError("Contrast outside frozen response grid")
    if augment is not None and contrast != 1.0:
        raise ValueError("Training augmentation and test contrast must not mix")
    if augment is not None and augment["apply"]:
        operators = {"brightness": ImageEnhance.Brightness, "contrast": ImageEnhance.Contrast,
                     "saturation": ImageEnhance.Color}
        for operation in augment["order"]:
            image = operators[operation](image).enhance(augment["factors"][operation])
    if contrast != 1.0:
        image = ImageEnhance.Contrast(image).enhance(contrast)
    values = np.asarray(image.resize((128, 128), Image.Resampling.BILINEAR), dtype=np.float32)
    values = values.transpose(2, 0, 1) / 255.0
    return (values - np.asarray(MEAN, dtype=np.float32)[:, None, None]) / np.asarray(STD, dtype=np.float32)[:, None, None]


def progress_authorization(prediction, eligible_phase, completed_ids):
    if type(prediction) is not int or prediction not in range(7):
        raise ValueError("Seven-class progress prediction required")
    if type(eligible_phase) is not int or eligible_phase not in range(1, 7):
        raise ValueError("Eligible phase must be in 1..6")
    if any(type(x) is not int or x < 1 for x in completed_ids):
        raise ValueError("Completed IDs must be positive integers")
    latest = max((x for x in completed_ids if 1 <= x <= 6), default=None)
    route = "eligible_phase" if prediction == eligible_phase else (
        "completed_phase_progress" if latest is not None and prediction == latest else "rejected")
    return {"accepted": route != "rejected", "route": route,
            "legal_set": sorted({eligible_phase, latest} - {None}), "latest_completed_phase": latest}


def readout(prediction, cell, eligible_phase, completed_ids):
    if cell in ("V0", "V1"):
        if type(prediction) is not int or prediction not in (0, 1):
            raise ValueError("Binary prediction required")
        return {"predicted_phase": None, "predicted_validity": "VALID_CONTINUATION" if prediction else "INVALID_CONTINUATION",
                "accepted": prediction == 1, "route": "NOT_APPLICABLE", "legal_set": None,
                "latest_completed_phase": max((x for x in completed_ids if 1 <= x <= 6), default=None)}
    if cell not in ("P0", "P1", "D2_augmented", "original_nonaugmented"):
        raise ValueError("Unknown D model family")
    return {"predicted_phase": prediction, "predicted_validity": None,
            **progress_authorization(prediction, eligible_phase, completed_ids)}


def validate_boundary_records(records, *, training=False, scientific=False):
    """Metadata only. A common exclusion mask applies identically to all cells."""
    if not records:
        raise ValueError("Empty boundary record manifest")
    required = {"record_id", "split", "source_seed", "source_trajectory", "snapshot_identity",
                "descendant_identity", "boundary", "assignment", "native_image", "native_image_sha256",
                "decoded_rgb_sha256", "progress_target", "physical_validity", "eligible_phase", "completed_ids"}
    forbidden = {"eventual_task_success", "schedule_only_continuation", "continuation", "recovery_outcome", "future_outcome"}
    seen_ids, lineage, identities, slots = set(), {}, {}, set()
    clean, excluded = [], []
    for source in records:
        row = dict(source)
        if not {"record_id", "source_seed", "split", "boundary", "assignment"}.issubset(row) or forbidden.intersection(row):
            raise ValueError("Boundary accounting schema incomplete or continuation outcome exposed")
        generation = row.get("generation_status", "GENERATED")
        if generation == "INTEGRITY_FAILURE":
            raise RuntimeError("Global integrity STOP; no model use of the corpus")
        if generation not in ("GENERATED", "BOUNDARY_UNREACHED", "TECHNICAL_MISSING"):
            raise ValueError("All assigned slots must have terminal accounting before model use")
        slot = (row["source_seed"], row["boundary"], row["assignment"])
        if row["record_id"] in seen_ids or slot in slots:
            raise ValueError("Duplicate record or assigned branch slot")
        seen_ids.add(row["record_id"]); slots.add(slot)
        split = row["split"]
        if split not in ("train", "validation", "final_test") or (training and split == "final_test"):
            raise ValueError("Trainer must not read final-test records")
        if row["boundary"] not in (3, 5):
            raise ValueError("Only B3/B5 belong to the boundary corpus")
        if row["assignment"] not in ("sham", "disturbance"):
            raise ValueError("Unknown branch assignment")
        if row.get("command", COMMAND) != COMMAND or type(row["source_seed"]) is not int:
            raise ValueError("Canonical command and integer source identity required")
        if scientific:
            expected = "train" if 14001 <= row["source_seed"] <= 14100 else "validation" if 14101 <= row["source_seed"] <= 14130 else "final_test" if 14131 <= row["source_seed"] <= 14180 else None
            if split != expected:
                raise ValueError("Scientific source assignment mismatch or capacity seed used")
        elif 14001 <= row["source_seed"] <= 14200 or 15001 <= row["source_seed"] <= 15050:
            raise ValueError("Scientific identities forbidden in commissioning")
        for field in ("source_seed", "source_trajectory", "snapshot_identity", "descendant_identity", "native_image_sha256", "decoded_rgb_sha256"):
            if row.get(field) is None:
                continue
            key = (field, row[field])
            if key in identities and identities[key] != split:
                raise ValueError(f"Cross-split leakage: {field}")
            identities[key] = split
        if generation != "GENERATED":
            excluded.append(row["record_id"])
            continue
        if not required.issubset(row):
            raise ValueError("Generated state lacks image/label/provenance schema")
        if row["descendant_identity"] in lineage:
            raise ValueError("Duplicate descendant identity")
        lineage[row["descendant_identity"]] = row["record_id"]
        if row["progress_target"] != row["boundary"] or row["eligible_phase"] != row["boundary"]:
            raise ValueError("Boundary progress labels must remain active phase3/5 even when invalid")
        if row["physical_validity"] not in ("VALID", "INVALID", "INDETERMINATE"):
            raise ValueError("Unknown physical truth; assignment is not truth")
        if training and row["physical_validity"] == "INDETERMINATE":
            excluded.append(row["record_id"])
        else:
            clean.append(row)
    if training:
        for split in ("train", "validation"):
            rows = [r for r in clean if r["split"] == split]
            if {r["progress_target"] for r in rows} != {3, 5} or {r["physical_validity"] for r in rows} != {"VALID", "INVALID"}:
                raise ValueError("Both progress and validity targets required in each training/validation split")
    return clean, excluded


def validate_data_seal(manifest, audit, *, stage, protocol_sha256, manifest_sha256):
    """Pure seal-schema checks; caller separately verifies referenced file bytes."""
    if (audit.get("schema") != "mise.D.data-seal.audit.v1" or audit.get("purpose") != "SCIENTIFIC"
            or audit.get("stage") != stage or audit.get("status") != "PASS_FIXED_ASSIGNMENT_INTEGRITY"
            or audit.get("protocol_sha256") != protocol_sha256
            or audit.get("all_assigned_slots_accounted") is not True
            or audit.get("sealed_outcomes_read") is not False or audit.get("cross_split_identity_collisions") != 0):
        raise PermissionError("Scientific boundary data require a passing canonical metadata seal")
    if (manifest.get("partition") != stage or manifest.get("protocol_sha256") != protocol_sha256
            or manifest.get("sealed_outcomes_read") is not False or manifest.get("model_inference_calls") != 0
            or audit.get("manifest", {}).get("sha256") != manifest_sha256
            or not manifest.get("source_file_bindings")):
        raise PermissionError("Data partition, provenance or seal hash changed")
    expected = f"data/reviewer_round2_experiment_d_v1/manifests/{stage}/records.json"
    if audit["manifest"].get("path") != expected:
        raise PermissionError("Data seal points outside the canonical manifest stage")
    return True


def load_boundary_manifest(path, permit, *, training=False):
    revalidate(permit)
    path = Path(path).resolve()
    if permit.mode == "commissioning" and not path.is_relative_to(COMMISSION_ROOT.resolve()):
        raise PermissionError("Commissioning cannot read scientific datasets")
    data = json.loads(path.read_text())
    purpose = "NON_STUDY_COMMISSIONING" if permit.mode == "commissioning" else "SCIENTIFIC"
    if data.get("schema") != "mise.D.boundary.records.v1" or data.get("purpose") != purpose:
        raise ValueError("Manifest schema/purpose mismatch")
    seal_binding = {}
    if permit.mode == "scientific":
        stage = "train_validation" if training else "final_test"
        canonical = ROOT / f"data/reviewer_round2_experiment_d_v1/manifests/{stage}/records.json"
        if path != canonical.resolve():
            raise PermissionError("Unsealed/alternative scientific boundary manifest is forbidden")
        audit_path = path.parent / "seal_audit.json"
        audit = json.loads(audit_path.read_text())
        validate_data_seal(data, audit, stage=stage, protocol_sha256=permit.protocol_sha256, manifest_sha256=file_sha256(path))
        # Revalidate every collector source binding once, including snapshot
        # bytes, without unpickling or opening the separate continuation vault.
        # This conservative I/O is part of source verification, not training.
        for source_binding in data["source_file_bindings"]:
            for spec in source_binding["files"]:
                target = (ROOT / spec["path"]).resolve()
                if not target.is_relative_to((ROOT / "data/reviewer_round2_experiment_d_v1").resolve()) or "sealed_outcomes" in target.parts:
                    raise PermissionError("Scientific source binding escaped the observation-only corpus")
                if target.stat().st_size != spec["bytes"]:
                    raise ValueError("Source binding size changed")
                verify_file(target, spec["sha256"])
        seal_binding = {"data_seal_sha256": file_sha256(audit_path), "partition": stage}
    rows, excluded = validate_boundary_records(data["records"], training=training, scientific=permit.mode == "scientific")
    if permit.mode == "commissioning":
        import yaml
        allowed_seeds = set(yaml.safe_load(permit.protocol.read_text())["commissioning_seeds"]["synthetic"])
        if any(row["source_seed"] not in allowed_seeds for row in data["records"]):
            raise PermissionError("Model commissioning accepts registered synthetic records only")
    else:
        if not path.is_relative_to((ROOT / "data/reviewer_round2_experiment_d_v1").resolve()):
            raise PermissionError("Scientific boundary manifest must remain in D collection namespace")
        seeds = range(14001, 14131) if training else range(14131, 14181)
        expected = {(seed, boundary, assignment) for seed in seeds for boundary in (3, 5) for assignment in ("sham", "disturbance")}
        if {(r["source_seed"], r["boundary"], r["assignment"]) for r in data["records"]} != expected:
            raise ValueError("All assigned split slots, including missing states, must be accounted")
    for row in rows:
        image = (ROOT / row["native_image"]).resolve()
        allowed = COMMISSION_ROOT.resolve() if permit.mode == "commissioning" else (ROOT / "data/reviewer_round2_experiment_d_v1").resolve()
        if not image.is_relative_to(allowed):
            raise PermissionError("Image escaped population namespace")
        row["resolved_image"] = str(image)
    missing = [{k: r.get(k) for k in ("record_id", "source_seed", "boundary", "assignment", "generation_status", "split")}
               for r in data["records"] if r.get("generation_status", "GENERATED") != "GENERATED"]
    if training and permit.mode == "scientific" and data.get("common_excluded_record_ids") != excluded:
        raise ValueError("Common eligibility mask differs from sealed data contract")
    return rows, {"manifest_sha256": file_sha256(path), **seal_binding, "common_excluded_record_ids": excluded, "missing_records": missing,
                  "common_record_ids_sha256": hashlib.sha256(json.dumps([r["record_id"] for r in rows]).encode()).hexdigest()}


def _torch(permit):
    revalidate(permit)
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    if os.environ["CUBLAS_WORKSPACE_CONFIG"] != ":4096:8":
        raise ValueError("Frozen cuBLAS workspace required")
    import torch
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    return torch


def tensor_hashes(state):
    """Exact named tensor content hashes, including dtype/shape and BN buffers."""
    return {name: hashlib.sha256(str(t.dtype).encode() + str(tuple(t.shape)).encode() + t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
            for name, t in sorted(state.items())}


def _load_pretrained(model, pretrained, torch):
    verify_file(pretrained, PRETRAINED_SHA256)
    from torchvision.models import resnet18
    # Preserve model-initialization RNG: constructing this transport module must
    # not shift D2's historical head/dropout stream.
    with torch.random.fork_rng(devices=[]):
        network = resnet18(weights=None)
    network.load_state_dict(torch.load(pretrained, map_location="cpu", weights_only=True), strict=True)
    model.visual_backbone.load_state_dict(torch.nn.Sequential(*list(network.children())[:-1]).state_dict(), strict=True)


def build_d1_panel(permit, fit_seed, pretrained):
    """One shared initialization copied into four actual networks, hash verified."""
    torch = _torch(permit)
    from mise.learning.vla_planner import VLAPlanner, VLAPlannerConfig
    import copy
    with torch.random.fork_rng(devices=[]):
        # All tensors here are CPU tensors. Unlike torch.manual_seed, this
        # does not also perturb CUDA generators outside the CPU-only fork.
        torch.default_generator.manual_seed(stream_seed(fit_seed, "shared"))
        base = VLAPlanner(VLAPlannerConfig(), pretrained_backbone=False)
        _load_pretrained(base, pretrained, torch)
        panel = {}
        for family, classes in (("P", 7), ("V", 2)):
            torch.default_generator.manual_seed(stream_seed(fit_seed, f"head-{family}"))
            head = torch.nn.Linear(256, classes)
            for suffix in ("0", "1"):
                model = copy.deepcopy(base)
                model.config = VLAPlannerConfig(classes=classes)
                model.fusion[4] = copy.deepcopy(head)
                panel[family + suffix] = model
    hashes = {cell: tensor_hashes(model.state_dict()) for cell, model in panel.items()}
    shared = {k: v for k, v in hashes["P0"].items() if k not in HEAD_KEYS}
    if any({k: v for k, v in h.items() if k not in HEAD_KEYS} != shared for h in hashes.values()):
        raise RuntimeError("Shared initialization differs")
    if hashes["P0"] != hashes["P1"] or hashes["V0"] != hashes["V1"]:
        raise RuntimeError("Within-target head initialization differs")
    counts = {c: sum(p.numel() for p in m.parameters()) for c, m in panel.items()}
    if counts != {"P0": 11415623, "P1": 11415623, "V0": 11414338, "V1": 11414338}:
        raise RuntimeError("D1 architecture parameter count changed")
    return panel, {"shared_equal": True, "within_target_heads_equal": True,
                   "tensor_hashes": hashes, "parameter_counts": counts, "interpretation": INTERPRETATION}


def build_d2(permit, seed, pretrained):
    """Original VLA initialization/order; only loader photometry is changed."""
    torch = _torch(permit)
    import numpy as np
    from mise.learning.vla_planner import VLAPlanner, VLAPlannerConfig
    if seed not in FIT_SEEDS:
        raise ValueError("Unknown fitting seed")
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    model = VLAPlanner(VLAPlannerConfig(), pretrained_backbone=False)
    _load_pretrained(model, pretrained, torch)
    return model, {"tensor_hashes": tensor_hashes(model.state_dict()), "parameter_count": sum(p.numel() for p in model.parameters()),
                   "initialization": "historical_seed_and_module_order_local_hash_verified_ImageNet_weights"}


class DropoutStream:
    """Isolate D1 dropout from model/head, loader and augmentation RNG streams."""
    def __init__(self, torch, seed, device):
        self.torch = torch
        self.devices = [torch.device(device).index or 0] if str(device).startswith("cuda") else []
        with torch.random.fork_rng(devices=self.devices):
            torch.default_generator.manual_seed(stream_seed(seed, "dropout"))
            if self.devices:
                torch.cuda.default_generators[self.devices[0]].manual_seed(stream_seed(seed, "dropout"))
            self.cpu = torch.get_rng_state()
            self.cuda = torch.cuda.get_rng_state(self.devices[0]) if self.devices else None

    @contextmanager
    def activate(self):
        torch = self.torch
        with torch.random.fork_rng(devices=self.devices):
            torch.set_rng_state(self.cpu)
            if self.devices:
                torch.cuda.set_rng_state(self.cuda, self.devices[0])
            try:
                yield
            finally:
                self.cpu = torch.get_rng_state()
                if self.devices:
                    self.cuda = torch.cuda.get_rng_state(self.devices[0])


class RecordDataset:
    def __init__(self, rows, cell, fit_seed, *, training):
        self.rows, self.cell, self.seed, self.training = rows, cell, fit_seed, training
        self.epoch = 1

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        import torch
        from PIL import Image
        from mise.learning.vla_planner import tokenize
        row = self.rows[index]
        verify_file(row["resolved_image"], row["native_image_sha256"])
        with Image.open(row["resolved_image"]) as source:
            image = source.convert("RGB")
            digest = decoded_hash(image)
            if digest != row["decoded_rgb_sha256"]:
                raise ValueError("Decoded image hash changed")
            aug = augmentation_draw(self.seed, self.epoch, digest) if self.training and self.cell in ("P1", "V1", "D2_augmented") else None
            values = preprocess(image, augment=aug)
        target = int(row["physical_validity"] == "VALID") if self.cell.startswith("V") else row["progress_target"]
        tokens, mask = tokenize(row.get("command", COMMAND))
        return {"image": torch.from_numpy(values), "tokens": torch.tensor(tokens, dtype=torch.long),
                "mask": torch.tensor(mask, dtype=torch.float32), "label": torch.tensor(target, dtype=torch.long)}


def _seed_worker(_):
    import numpy as np
    import torch
    seed = torch.initial_seed() % (2 ** 32)
    random.seed(seed); np.random.seed(seed)


def _validate(model, loader, device, torch, classes):
    model.eval(); count = 0; loss = 0.0
    confusion = [[0] * classes for _ in range(classes)]
    with torch.inference_mode():
        for batch in loader:
            labels = batch["label"].to(device)
            logits = model(*(batch[k].to(device) for k in ("image", "tokens", "mask")))
            loss += float(torch.nn.functional.cross_entropy(logits, labels, reduction="sum").cpu())
            count += len(labels)
            for y, p in zip(labels.cpu().tolist(), logits.argmax(-1).cpu().tolist()):
                confusion[y][p] += 1
    support = [sum(r) for r in confusion]
    return {"mean_unweighted_cross_entropy": loss / count,
            "macro_recall": sum(confusion[i][i] / n for i, n in enumerate(support) if n) / sum(n > 0 for n in support),
            "target_support": support, "total": count}


def select_checkpoint(score, best, *, family):
    if not math.isfinite(score):
        raise ValueError("Nonfinite checkpoint score")
    return score < best if family == "d1" else score > best if family == "d2" else (_ for _ in ()).throw(ValueError("Unknown family"))


def train_records(permit, rows, *, cell, fit_seed, pretrained, device, data_binding):
    revalidate(permit, "training")
    if cell not in (*CELLS, "D2_augmented") or fit_seed not in FIT_SEEDS:
        raise ValueError("Unknown cell/fit seed")
    if permit.output.exists():
        raise FileExistsError("Never overwrite an existing D fit or failed attempt")
    if permit.mode == "commissioning":
        import yaml
        allowed_seeds = set(yaml.safe_load(permit.protocol.read_text())["commissioning_seeds"]["synthetic"])
        if any(r.get("synthetic_fixture") is not True or r.get("source_seed") not in allowed_seeds
               or not Path(r["resolved_image"]).resolve().is_relative_to(COMMISSION_ROOT.resolve()) for r in rows):
            raise PermissionError("Commissioning training requires generated fixtures and registered non-study identities")
    else:
        expected = ROOT / "artifacts/models/reviewer_round2_experiment_d_v1" / (
            f"d1/{cell}/seed_{fit_seed}" if cell in CELLS else f"d2_augmented/seed_{fit_seed}")
        if permit.output != expected.resolve():
            raise PermissionError("Scientific fit output differs from registered cell/seed namespace")
    if permit.mode == "scientific" and not str(device).startswith("cuda"):
        raise ValueError("Scientific frozen training requires CUDA BF16")
    torch = _torch(permit)
    if str(device).startswith("cuda"):
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            raise RuntimeError("CUDA BF16 unavailable; no silent fallback")
        torch.cuda.set_device(torch.device(device).index or 0)
    is_d1 = cell in CELLS
    if is_d1:
        panel, initialization = build_d1_panel(permit, fit_seed, pretrained)
        model = panel[cell]; del panel
    else:
        model, initialization = build_d2(permit, fit_seed, pretrained)
    model.to(device)
    from torch.utils.data import DataLoader
    batch_size = 32 if is_d1 else 128
    workers = 2 if permit.mode == "scientific" else 0
    loaders, datasets = {}, {}
    for split in ("train", "validation"):
        subset = [r for r in rows if r["split"] == split]
        if not subset:
            raise ValueError("Empty train/validation split")
        datasets[split] = RecordDataset(subset, cell, fit_seed, training=split == "train")
        loader_seed = stream_seed(fit_seed, f"batch-{split}") if is_d1 else fit_seed + int(split == "validation")
        loaders[split] = DataLoader(datasets[split], batch_size=batch_size, shuffle=split == "train", num_workers=workers,
                                    pin_memory=str(device).startswith("cuda"), drop_last=False,
                                    generator=torch.Generator().manual_seed(loader_seed), worker_init_fn=_seed_worker)
    weights = None
    if not is_d1:
        counts = Counter(r["progress_target"] for r in rows if r["split"] == "train")
        if permit.mode == "scientific" and tuple(counts.get(i, 0) for i in range(7)) != ORIGINAL_COUNTS:
            raise ValueError("D2 corrected train-only class counts changed")
        if set(counts) != set(range(7)):
            raise ValueError("D2 needs all seven targets")
        weights = torch.tensor([1 / counts[i] for i in range(7)], dtype=torch.float32)
        weights = (weights / weights.mean()).to(device)
    criterion = torch.nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0002, weight_decay=.0001,
                                 betas=(.9, .999), eps=1e-8, fused=str(device).startswith("cuda"))
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=12, eta_min=0)
    dropout = DropoutStream(torch, fit_seed, device) if is_d1 else None
    import numpy as np
    import PIL
    import torchvision
    provenance = {"schema": "mise.D.training.v1", "purpose": "NON_STUDY_COMMISSIONING" if permit.mode == "commissioning" else "SCIENTIFIC",
                  "cell": cell, "fit_seed": fit_seed, "epochs": 12, "batch_size": batch_size,
                  "workers": workers, "device": str(device), "initialization": initialization,
                  "data_binding": data_binding, "pretrained_sha256": PRETRAINED_SHA256,
                  "protocol_sha256": permit.protocol_sha256, "implementation_sha256": file_sha256(__file__),
                  "versions": {"python": platform.python_version(), "torch": str(torch.__version__), "torchvision": str(torchvision.__version__),
                               "numpy": np.__version__, "pillow": PIL.__version__, "cuda": torch.version.cuda},
                  "scientific_result": permit.mode == "scientific", "test_images_accessed": False,
                  "gradient_clip_global_norm": 1.0, "dropout_probability": 0.1,
                  "checkpoint_selection": SELECTION_D1 if is_d1 else SELECTION_D2}
    permit.output.mkdir(parents=True, exist_ok=False)
    write_new(permit.output / "training_plan.json", provenance)
    started = time.monotonic(); best = math.inf if is_d1 else -math.inf
    best_path = None; history = []; updates = 0
    try:
        for epoch in range(1, 13):
            revalidate(permit, "training")
            datasets["train"].epoch = epoch
            model.train(); samples = 0; total_loss = 0.0
            for batch in loaders["train"]:
                optimizer.zero_grad(set_to_none=True)
                labels = batch["label"].to(device)
                values = [batch[k].to(device, non_blocking=True) for k in ("image", "tokens", "mask")]
                from contextlib import nullcontext
                with dropout.activate() if dropout else nullcontext():
                    with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=str(device).startswith("cuda")):
                        loss = criterion(model(*values), labels)
                if not bool(torch.isfinite(loss)):
                    raise RuntimeError("Nonfinite training loss")
                loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); optimizer.step()
                samples += len(labels); total_loss += float(loss.detach().cpu()) * len(labels); updates += 1
            scheduler.step()
            validation = _validate(model, loaders["validation"], device, torch, 2 if cell.startswith("V") else 7)
            score = validation["mean_unweighted_cross_entropy"] if is_d1 else validation["macro_recall"]
            row = {"epoch": epoch, "train_loss": total_loss / samples, "validation": validation,
                   "optimizer_updates": updates, "wall_seconds": time.monotonic() - started}
            history.append(row); write_new(permit.output / f"epoch_{epoch:02d}.json", row)
            if select_checkpoint(score, best, family="d1" if is_d1 else "d2"):
                best = score; best_path = permit.output / f"checkpoint_epoch_{epoch:02d}.pt"
                payload = {"schema": SCHEMA, "purpose": provenance["purpose"], "cell": cell, "fit_seed": fit_seed,
                           "config": model.config.to_dict(), "model": model.state_dict(), "epoch": epoch,
                           "validation": validation, "data_binding": data_binding, "interpretation": INTERPRETATION,
                           "implementation_sha256": provenance["implementation_sha256"]}
                with best_path.open("xb") as stream:
                    torch.save(payload, stream)
        expected_updates = 12 * math.ceil(len(datasets["train"]) / batch_size)
        if best_path is None or updates != expected_updates:
            raise RuntimeError("Incomplete optimizer/checkpoint contract")
        with best_path.open("rb") as source, (permit.output / "checkpoint.pt").open("xb") as target:
            shutil.copyfileobj(source, target)
        report = {**provenance, "status": "complete", "optimizer_updates": updates, "epochs_recorded": history,
                  "best_epoch": int(best_path.stem.rsplit("_", 1)[1]), "checkpoint_sha256": file_sha256(permit.output / "checkpoint.pt"),
                  "training_wall_seconds": time.monotonic() - started}
        write_new(permit.output / "training_provenance.json", report)
        return report
    except Exception as exc:
        write_new(permit.output / "training_failure.json", {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "outputs_preserved": True})
        raise


def load_d2_rows(path, permit):
    """Only the original D2 train/validation records, or synthetic commissioning."""
    revalidate(permit, "training")
    path = Path(path).resolve()
    if permit.mode == "commissioning":
        if not path.is_relative_to(COMMISSION_ROOT.resolve()):
            raise PermissionError("Commissioning D2 cannot access real scientific training data")
        d = json.loads(path.read_text())
        if d.get("schema") != "mise.D.synthetic.progress.records.v1" or d.get("purpose") != "NON_STUDY_COMMISSIONING":
            raise ValueError("Synthetic progress manifest required")
        rows = d["records"]
        import yaml
        ids = yaml.safe_load(permit.protocol.read_text())["commissioning_seeds"]["synthetic"]
        if len(ids) != 4:
            raise ValueError("Four registered synthetic identities required")
        expected_split_seed = {"train": ids[2], "validation": ids[3]}
        if not rows or len({r["record_id"] for r in rows}) != len(rows):
            raise ValueError("Empty or duplicate synthetic progress records")
        if any(r.get("synthetic_fixture") is not True or r.get("source_seed") != expected_split_seed.get(r.get("split")) for r in rows):
            raise PermissionError("D2 commissioning records are not registered synthetic train/validation identities")
    else:
        if path != (ROOT / "data/vla_planner_v1/records.jsonl").resolve():
            raise ValueError("D2 must preserve the exact original corpus")
        verify_file(path, ORIGINAL_RECORDS_SHA256)
        original = [json.loads(line) for line in path.read_text().splitlines() if line]
        rows = [{"record_id": f"{r['image']}|{r['kind']}", "split": r["split"], "native_image": r["image"],
                 "progress_target": r["label"], "command": r["command"], "source_seed": r["seed"]}
                for r in original if r["split"] in ("train", "validation")]
    from PIL import Image
    image_splits = {}
    for row in rows:
        if row["split"] not in ("train", "validation") or row["progress_target"] not in range(7):
            raise ValueError("D2 training manifest contains test or unsupported targets")
        image = ((ROOT if permit.mode == "commissioning" else path.parent) / row["native_image"]).resolve()
        root = COMMISSION_ROOT if permit.mode == "commissioning" else path.parent
        if not image.is_relative_to(root.resolve()):
            raise PermissionError("D2 image escaped population")
        digest = file_sha256(image)
        with Image.open(image) as source:
            pixels = decoded_hash(source.convert("RGB"))
        if permit.mode == "commissioning" and (row.get("native_image_sha256") != digest or row.get("decoded_rgb_sha256") != pixels):
            raise ValueError("Synthetic image seal mismatch")
        for identity in (digest, pixels):
            if identity in image_splits and image_splits[identity] != row["split"]:
                raise ValueError("D2 exact train/validation image overlap")
            image_splits[identity] = row["split"]
        row.update(resolved_image=str(image), native_image_sha256=digest, decoded_rgb_sha256=pixels)
    return rows, {"manifest_sha256": file_sha256(path), "record_ids_sha256": hashlib.sha256(json.dumps([r["record_id"] for r in rows]).encode()).hexdigest()}


def validate_registry_entries(entries):
    """Pure metadata validator: complete fixed panel, never best-seed selection."""
    expected = {(cell, seed) for cell in (*CELLS, "D2_augmented") for seed in FIT_SEEDS}
    keys = [(r["cell"], r["fit_seed"]) for r in entries]
    if len(keys) != 25 or len(set(keys)) != 25 or set(keys) != expected:
        raise ValueError("All 20 D1 plus five D2 fits are required before test access")
    d1_bindings, d2_bindings = set(), set()
    for row in entries:
        if type(row["selected_epoch"]) is not int or not 1 <= row["selected_epoch"] <= 12:
            raise ValueError("Selected epoch outside the frozen budget")
        criterion = SELECTION_D1 if row["cell"] in CELLS else SELECTION_D2
        if row["checkpoint_selection"] != criterion or row.get("purpose") != "SCIENTIFIC":
            raise ValueError("Selection criterion changed or commissioning fit substituted")
        if any(len(row[field]) != 64 or any(x not in "0123456789abcdef" for x in row[field])
               for field in ("checkpoint_sha256", "training_provenance_sha256")):
            raise ValueError("Complete checkpoint and provenance hashes required")
        binding = row["data_binding"]
        if row["cell"] in CELLS:
            d1_bindings.add((binding["manifest_sha256"], binding["common_record_ids_sha256"]))
        else:
            if binding["manifest_sha256"] != ORIGINAL_RECORDS_SHA256:
                raise ValueError("D2 scientific fit did not use the original immutable records")
            d2_bindings.add((binding["manifest_sha256"], binding["record_ids_sha256"]))
    if len(d1_bindings) != 1 or len(d2_bindings) != 1:
        raise ValueError("Fitted models disagree on the common training population")
    return entries


def validate_model_registry(document):
    if document.get("schema") != "mise.D.model-selection-registry.v1" or document.get("purpose") != "SCIENTIFIC":
        raise ValueError("Scientific model-selection registry required")
    validate_registry_entries(document["models"])
    for row in document["models"]:
        expected = "artifacts/models/reviewer_round2_experiment_d_v1/" + (
            f"d1/{row['cell']}/seed_{row['fit_seed']}" if row["cell"] in CELLS else f"d2_augmented/seed_{row['fit_seed']}")
        if row.get("checkpoint_path") != expected + "/checkpoint.pt" or row.get("training_provenance_path") != expected + "/training_provenance.json":
            raise ValueError("Registry paths do not match fixed cell/fit identity")
    if document.get("test_images_accessed") is not False or document.get("new_model_selection_performed") is not False:
        raise ValueError("Registry cannot select models using test information")
    return True


def seal_model_selection_registry(permit):
    """Future scientific metadata seal, without loading networks or scoring tests.

Common authority deliberately uses TRAINING here: inference/final-test access
must subsequently require this registry to be committed unchanged, not vice
versa. Only already selected canonical checkpoints are sealed; no reselection.
"""
    revalidate(permit, "training")
    if permit.mode != "scientific" or permit.output != REGISTRY_PATH.resolve():
        raise PermissionError("Scientific selection seal has one registered destination")
    if permit.output.exists():
        raise FileExistsError("A model-selection registry is immutable; no resealing")
    entries = []
    for cell in (*CELLS, "D2_augmented"):
        for seed in FIT_SEEDS:
            directory = ROOT / "artifacts/models/reviewer_round2_experiment_d_v1" / (
                f"d1/{cell}/seed_{seed}" if cell in CELLS else f"d2_augmented/seed_{seed}")
            provenance_path = directory / "training_provenance.json"
            source = json.loads(provenance_path.read_text())
            if source.get("status") != "complete" or source.get("cell") != cell or source.get("fit_seed") != seed:
                raise ValueError("Missing, incomplete or mismatched fitted-model provenance")
            checkpoint = directory / "checkpoint.pt"
            verify_file(checkpoint, source["checkpoint_sha256"])
            if source.get("epochs") != 12 or source.get("test_images_accessed") is not False:
                raise ValueError("Scientific training budget or no-test contract changed")
            entries.append({"cell": cell, "fit_seed": seed, "purpose": source["purpose"],
                            "checkpoint_path": str(checkpoint.relative_to(ROOT)), "checkpoint_sha256": source["checkpoint_sha256"],
                            "selected_epoch": source["best_epoch"], "checkpoint_selection": source["checkpoint_selection"],
                            "training_provenance_path": str(provenance_path.relative_to(ROOT)),
                            "training_provenance_sha256": file_sha256(provenance_path), "data_binding": source["data_binding"]})
    validate_registry_entries(entries)
    report = {"schema": "mise.D.model-selection-registry.v1", "purpose": "SCIENTIFIC", "selected_fit_count": 25,
              "models": entries, "test_images_accessed": False, "new_model_selection_performed": False,
              "scientific_inference_authority_conferred": False, "must_be_committed_before_final_test_access": True,
              "protocol_sha256": permit.protocol_sha256}
    validate_model_registry(report)
    write_new(permit.output, report)
    return report


class DRuntime:
    """Guarded RGB/text network; controller metadata belongs only to readout."""
    def __init__(self, permit, checkpoint, expected_sha256, *, device="cuda", original=False):
        revalidate(permit, "inference")
        checkpoint = Path(checkpoint).resolve()
        if original:
            if expected_sha256 not in ORIGINAL_CHECKPOINTS.values():
                raise PermissionError("Original reference must be one of the five frozen checkpoints")
        elif permit.mode == "commissioning" and not checkpoint.is_relative_to(COMMISSION_ROOT.resolve()):
            raise PermissionError("Non-study inference cannot load scientific D fits")
        elif permit.mode == "scientific" and not checkpoint.is_relative_to((ROOT / "artifacts/models/reviewer_round2_experiment_d_v1").resolve()):
            raise PermissionError("Scientific D checkpoint escaped registered model namespace")
        verify_file(checkpoint, expected_sha256)
        torch = _torch(permit)
        payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
        from mise.learning.vla_planner import VLAPlanner, VLAPlannerConfig
        if original:
            if "training_provenance" not in payload or payload["config"]["classes"] != 7:
                raise ValueError("Expected frozen original VLA checkpoint")
            self.cell = "original_nonaugmented"
            self.fit_seed = payload["training_provenance"]["seed"]
            if ORIGINAL_CHECKPOINTS.get(self.fit_seed) != expected_sha256:
                raise PermissionError("Original model ID/hash mismatch")
        else:
            if payload.get("schema") != SCHEMA or payload.get("cell") not in (*CELLS, "D2_augmented"):
                raise ValueError("Unknown D checkpoint schema/cell")
            if permit.mode == "scientific" and payload.get("purpose") != "SCIENTIFIC":
                raise PermissionError("Commissioning checkpoint is not a scientific fit")
            if permit.mode == "commissioning" and payload.get("purpose") != "NON_STUDY_COMMISSIONING":
                raise PermissionError("Scientific D checkpoint cannot enter non-study inference")
            self.cell, self.fit_seed = payload["cell"], payload["fit_seed"]
        expected_classes = 2 if self.cell.startswith("V") else 7
        if payload["config"] != VLAPlannerConfig(classes=expected_classes).to_dict() or self.fit_seed not in FIT_SEEDS:
            raise ValueError("Checkpoint architecture or fit panel changed")
        self.model = VLAPlanner(VLAPlannerConfig(**payload["config"]), pretrained_backbone=False)
        self.model.load_state_dict(payload["model"], strict=True)
        self.model.to(device).eval()
        self.torch, self.device, self.permit = torch, device, permit
        self.checkpoint_sha256 = expected_sha256

    def predict(self, rgb, command=COMMAND, *, contrast=1.0):
        revalidate(self.permit, "inference")
        if command != COMMAND:
            raise ValueError("Runtime text must remain canonical")
        from PIL import Image
        from mise.learning.vla_planner import tokenize
        image = rgb if isinstance(rgb, Image.Image) else Image.fromarray(rgb)
        values = preprocess(image, contrast=contrast)
        tokens, mask = tokenize(command)
        torch = self.torch
        began = time.perf_counter()
        if str(self.device).startswith("cuda"):
            torch.cuda.synchronize(self.device)
        with torch.inference_mode(), torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=str(self.device).startswith("cuda")):
            logits = self.model(torch.from_numpy(values[None]).to(self.device),
                                torch.tensor([tokens], device=self.device), torch.tensor([mask], device=self.device))
            probs = torch.softmax(logits.float(), dim=-1)[0]
            if not bool(torch.isfinite(probs).all()):
                raise RuntimeError("Nonfinite prediction")
            prediction = int(probs.argmax().item())
        if str(self.device).startswith("cuda"):
            torch.cuda.synchronize(self.device)
        return {"prediction": prediction, "phase": prediction if not self.cell.startswith("V") else None,
                "confidence": float(probs[prediction].item()), "latency_ms": (time.perf_counter() - began) * 1000,
                "latency_scope": "synchronized_tensor_transfer_forward_softmax_decode_excludes_preprocessing_authority_model_load"}


def infer_boundary(permit, manifest, checkpoint, expected_sha256, *, device="cuda", original=False):
    revalidate(permit, "inference")
    if permit.output.exists():
        raise FileExistsError("Inference output exists; no silent repeat")
    rows, binding = load_boundary_manifest(manifest, permit)
    if permit.mode == "scientific" and any(r["split"] != "final_test" for r in rows):
        raise ValueError("Scientific boundary response inference uses final-test records only")
    runtime = DRuntime(permit, checkpoint, expected_sha256, device=device, original=original)
    from PIL import Image
    decisions = []
    for row in rows:
        verify_file(row["resolved_image"], row["native_image_sha256"])
        with Image.open(row["resolved_image"]) as source:
            image = source.convert("RGB")
            if decoded_hash(image) != row["decoded_rgb_sha256"]:
                raise ValueError("Boundary image pixels changed")
            for contrast in CONTRAST_GRID:
                prediction = runtime.predict(image, contrast=contrast)
                decisions.append({"record_id": row["record_id"], "source_seed": row["source_seed"], "boundary": row["boundary"],
                                  "assignment": row["assignment"], "cell": runtime.cell, "fit_seed": runtime.fit_seed,
                                  "contrast": contrast, "eligible_phase": row["eligible_phase"], "completed_ids": row["completed_ids"],
                                  "image_sha256": row["native_image_sha256"], "decoded_rgb_sha256": row["decoded_rgb_sha256"],
                                  "checkpoint_sha256": expected_sha256, "command": COMMAND, **prediction,
                                  **readout(prediction["prediction"], runtime.cell, row["eligible_phase"], row["completed_ids"])})
    result = {"schema": "mise.D.boundary.predictions.v1", "purpose": "NON_STUDY_COMMISSIONING" if permit.mode == "commissioning" else "SCIENTIFIC",
              **binding, "model": {"cell": runtime.cell, "fit_seed": runtime.fit_seed, "checkpoint_sha256": expected_sha256,
                                    "checkpoint_path": str(checkpoint)}, "records": decisions}
    write_new(permit.output, result)
    return result
