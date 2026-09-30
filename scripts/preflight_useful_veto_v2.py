"""Authorized synthetic-only CUDA preflight; imports no Torch in the coordinator.

Two fresh subprocesses exercise the frozen image-only implementation. This is
not a comparator fit, held-out evaluation, simulator run, or study inference.
Every failure is terminal; an existing report is never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import tempfile
import time
import traceback

from mise.learning import useful_veto_image_only as frozen
from train_useful_veto_image_only import seed_worker

ROOT = frozen.ROOT
SCHEMA = "mise.useful-veto.synthetic-cuda-preflight.v2"
FIXTURE_SEED = 2026
FIXTURE_LENGTH = 234
FIXTURE_SPEC = {
    "kind": "synthetic_native_RGB_only_no_dataset_or_study_images",
    "count": FIXTURE_LENGTH, "native_dimensions": [256, 256, 3],
    "formula": "R=(x+3*y+17*i)%256;G=(5*x+y+31*i)%256;B=((x//8)^(y//8)^i)%256",
    "target_index": "i modulo 6; these are synthetic classes, not physical annotations",
    "seed": FIXTURE_SEED, "batch_sizes": [128, 106], "workers": 2,
    "optimizer_steps": 2, "scheduler_steps_after_synthetic_fixture_epoch": 1,
    "not_a_scientific_fit": True,
}


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def error_record(exc, stage):
    return {"stage": stage, "type": type(exc).__name__, "message": str(exc),
            "traceback": traceback.format_exc(), "action": "STOP; no retry or recipe fallback"}


def authorize_preflight(args):
    # Run before Torch import, nvidia-smi, model construction or input loading.
    training = frozen.authorize(args.protocol, acknowledged=args.acknowledge_authorized_preflight,
                                operation="training")
    inference = frozen.authorize(args.protocol, acknowledged=args.acknowledge_authorized_preflight,
                                 operation="model_inference")
    import yaml
    document = yaml.safe_load(Path(args.protocol).read_bytes())
    expected = {"preflight_authorized": True, "execution_authorized": False,
                "preflight_fixture_scope": "synthetic_only"}
    for key, value in expected.items():
        if type(document.get(key)) is not type(value) or document[key] != value:
            raise PermissionError(f"Preflight scope mismatch: {key}")
    for key in ("expected_device_name_contains", "expected_physical_gpu_uuid", "expected_mig_uuid"):
        if not isinstance(document.get(key), str) or not document[key]:
            raise ValueError(f"Explicit device identity required: {key}")
    if not (args.device == "cuda" or re.fullmatch(r"cuda:\d+", args.device)):
        raise ValueError("Preflight requires the frozen CUDA device; no CPU fallback")
    resume = document["resume_authority"]
    for name in ("previous_preflight", "previous_preflight_script", "previous_authorization"):
        frozen.verify_hash(ROOT / resume[name], resume[name + "_sha256"])
    basis = document["scientific_basis"]
    sources = {}
    for name in ("protocol", "comparator_design", "model", "trainer"):
        path = (ROOT / basis[name]).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Scientific source path escaped the repository")
        sources[basis[name]] = frozen.verify_hash(path, basis[f"{name}_sha256"])
    if basis["pretrained_sha256"] != frozen.PRETRAINED_SHA256:
        raise ValueError("Authorization changed the frozen pretrained source")
    if Path(args.pretrained_weights).resolve() != Path(basis["pretrained_weights"]).resolve():
        raise ValueError("Local pretrained path differs from the authorization")
    frozen.verify_hash(args.pretrained_weights, frozen.PRETRAINED_SHA256)
    if basis["fit_seeds"] != list(frozen.FIT_SEEDS):
        raise ValueError("Authorization changed the fixed five-model panel")
    frozen.revalidate(training, operation="training")
    frozen.revalidate(inference, operation="model_inference")
    if training.protocol_sha256 != inference.protocol_sha256:
        raise PermissionError("Authorization changed during validation")
    return training, inference, document, sources


def normalized_uuid(value):
    return str(value).strip().lower().removeprefix("gpu-").removeprefix("mig-")


def query_driver_identity(ordinal):
    """Read identifiers only: no tensor, kernel or simulation.

    cuDeviceGetUuid_v2 identifies the selected MIG compute instance. The
    legacy symbol / runtime properties can expose the parent GPU UUID.
    API contract: https://docs.nvidia.com/cuda/archive/12.2.2/cuda-driver-api/group__CUDA__DEVICE.html
    """
    import ctypes
    import uuid as uuid_module
    if type(ordinal) is not int or ordinal < 0:
        raise ValueError("CUDA ordinal must be a nonnegative integer")
    class CUuuid(ctypes.Structure):
        _fields_ = [("bytes", ctypes.c_ubyte * 16)]
    driver = ctypes.CDLL("libcuda.so.1")
    signatures = {
        "cuInit": [ctypes.c_uint],
        "cuDeviceGet": [ctypes.POINTER(ctypes.c_int), ctypes.c_int],
        "cuDeviceGetUuid": [ctypes.POINTER(CUuuid), ctypes.c_int],
        "cuDeviceGetUuid_v2": [ctypes.POINTER(CUuuid), ctypes.c_int],
        "cuDriverGetVersion": [ctypes.POINTER(ctypes.c_int)],
    }
    def call(name, *args):
        function = getattr(driver, name)
        function.argtypes, function.restype = signatures[name], ctypes.c_int
        status = function(*args)
        if status != 0:
            raise RuntimeError(f"{name} returned CUDA error {status}; no identity fallback")
    call("cuInit", 0)
    device, version = ctypes.c_int(), ctypes.c_int()
    call("cuDeviceGet", ctypes.byref(device), ordinal)
    call("cuDriverGetVersion", ctypes.byref(version))
    result = {"ordinal": ordinal, "driver_version": version.value}
    for name, key in (("cuDeviceGetUuid", "legacy_uuid"), ("cuDeviceGetUuid_v2", "mig_uuid")):
        value = CUuuid()
        call(name, ctypes.byref(value), device.value)
        result[key] = str(uuid_module.UUID(bytes=bytes(value.bytes)))
    return result


def verify_device_identity(document, *, name, device_uuid, listing, capability, driver_identity):
    """Pure comparison against the author-bound physical GPU and MIG instance."""
    if document["expected_device_name_contains"].casefold() not in name.casefold():
        raise RuntimeError(f"Unexpected CUDA device name: {name}")
    if list(capability) != [9, 0]:
        raise RuntimeError(f"Expected Hopper compute capability 9.0, got {capability}")
    parent, found = None, False
    for line in listing.splitlines():
        if line.startswith("GPU "):
            match = re.search(r"UUID:\s*(GPU-[^)\s]+)", line)
            parent = match.group(1) if match else None
        elif "UUID:" in line and "MIG" in line:
            if document["expected_mig_uuid"] in line and parent == document["expected_physical_gpu_uuid"]:
                found = True
    if not found:
        raise RuntimeError("Expected MIG instance is not listed beneath the expected physical GPU")
    if normalized_uuid(driver_identity["mig_uuid"]) != normalized_uuid(document["expected_mig_uuid"]):
        raise RuntimeError("cuDeviceGetUuid_v2 does not identify the authorized MIG compute instance")
    if normalized_uuid(driver_identity["legacy_uuid"]) != normalized_uuid(document["expected_physical_gpu_uuid"]):
        raise RuntimeError("Legacy CUDA UUID does not identify the authorized parent GPU")
    if normalized_uuid(device_uuid) not in {normalized_uuid(driver_identity["legacy_uuid"]),
                                            normalized_uuid(driver_identity["mig_uuid"])}:
        raise RuntimeError("Torch UUID agrees with neither independently verified driver identity")
    return True


def require_identical_replicas(left, right):
    if left.get("passed") is not True or right.get("passed") is not True:
        raise RuntimeError("Both independent synthetic workers must pass")
    if not left.get("checks") or not right.get("checks"):
        raise RuntimeError("Worker check ledger is empty")
    if any(value is not True for report in (left, right) for value in report["checks"].values()):
        raise RuntimeError("A synthetic worker check failed")
    fields = ("deterministic_payload", "environment", "source_sha256", "authorization_sha256")
    mismatched = [key for key in fields if key not in left or key not in right or packed(left[key]) != packed(right[key])]
    if mismatched:
        raise RuntimeError(f"Fresh-process deterministic comparison failed: {mismatched}")
    return {key: digest(packed(left[key])) for key in fields}


def synthetic_rgb(index):
    import numpy as np
    if type(index) is not int or not 0 <= index < FIXTURE_LENGTH:
        raise ValueError("Synthetic fixture index outside its fixed range")
    y, x = np.indices((256, 256), dtype=np.int32)
    return np.stack(((x + 3*y + 17*index) % 256, (5*x + y + 31*index) % 256,
                     ((x//8) ^ (y//8) ^ index) % 256), axis=-1).astype(np.uint8)


class SyntheticDataset:
    def __len__(self):
        return FIXTURE_LENGTH

    def __getitem__(self, index):
        import numpy as np
        import torch
        return {"image": torch.from_numpy(frozen.preprocess_rgb(synthetic_rgb(int(index)))),
                "label": int(index) % 6, "index": int(index),
                "worker_rng_probe": [random.randrange(2**30), int(np.random.randint(2**30))]}


def tensor_record(tensor, torch):
    value = tensor.detach().cpu().contiguous()
    raw = value.reshape(-1).view(torch.uint8).numpy().tobytes()
    return {"shape": list(value.shape), "dtype": str(value.dtype), "sha256": digest(raw), "bytes": len(raw)}


def tree_record(value, torch):
    if torch.is_tensor(value):
        return tensor_record(value, torch)
    if isinstance(value, dict):
        if len({str(key) for key in value}) != len(value):
            raise ValueError("Ambiguous serialized dictionary keys")
        return {str(key): tree_record(item, torch) for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))}
    if isinstance(value, (list, tuple)):
        return [tree_record(item, torch) for item in value]
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    raise ValueError(f"Unsupported/non-finite fixture state value: {type(value).__name__}")


def tree_digest(value, torch):
    return digest(packed(tree_record(value, torch)))


def assert_finite(tensors, torch, label):
    if any(not bool(torch.isfinite(value).all().item()) for value in tensors):
        raise RuntimeError(f"Non-finite {label}")


def evaluation_fingerprints(model, batch, torch):
    model.eval()
    with torch.inference_mode():
        fp32 = model(batch)
        with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
            bf16 = model(batch)
    if fp32.dtype != torch.float32 or bf16.dtype != torch.bfloat16:
        raise RuntimeError("Evaluation precision differs from the frozen two execution modes")
    assert_finite((fp32, bf16), torch, "evaluation outputs")
    return {"FP32_no_autocast": tensor_record(fp32, torch), "CUDA_BF16": tensor_record(bf16, torch)}


def worker(args):
    began, stage = time.monotonic(), "authorization_before_torch_import"
    report = {"schema_version": SCHEMA, "kind": "synthetic_hardware_fixture_not_research_results",
              "replica": args.worker, "passed": False, "fixture": FIXTURE_SPEC, "checks": {},
              "environment_partial": {"python": platform.python_version()}}
    try:
        authorization, inference, document, sources = authorize_preflight(args)
        report["authorization_sha256"] = authorization.protocol_sha256
        report["source_sha256"] = {**sources, str(Path(__file__).relative_to(ROOT)): frozen.sha256(Path(__file__))}
        if os.environ.get("CUBLAS_WORKSPACE_CONFIG", ":4096:8") != ":4096:8":
            raise RuntimeError("Do not change the frozen cuBLAS workspace recipe")
        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
        stage = "torch_numpy_torchvision_import"
        import numpy as np
        report["environment_partial"]["numpy"] = str(np.__version__)
        import torch
        report["environment_partial"].update({"torch": str(torch.__version__), "cuda_runtime": torch.version.cuda})
        import torchvision
        report["environment_partial"]["torchvision"] = str(torchvision.__version__)
        from PIL import __version__ as pillow_version
        from torch.utils.data import DataLoader
        report["checks"]["torch_import"] = True
        stage = "cuda_and_bound_H100_MIG_identity"
        report["environment_partial"]["cuda_available"] = torch.cuda.is_available()
        if not report["environment_partial"]["cuda_available"]:
            raise RuntimeError("CUDA is unavailable; no fallback")
        if args.device != "cuda":
            torch.cuda.set_device(args.device)
        device = torch.device(args.device)
        properties = torch.cuda.get_device_properties(device)
        listing = subprocess.check_output(["nvidia-smi", "-L"], text=True, timeout=30)
        driver = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid,driver_version", "--format=csv,noheader"], text=True, timeout=30)
        capability = torch.cuda.get_device_capability(device)
        uuid = str(getattr(properties, "uuid", "unavailable"))
        report["environment_partial"].update({"device": args.device, "device_name": properties.name,
            "device_uuid": uuid, "compute_capability": list(capability),
            "total_memory_bytes": properties.total_memory, "nvidia_smi_device_listing": listing,
            "nvidia_smi_driver_listing": driver})
        driver_identity = query_driver_identity(torch.cuda.current_device())
        report["environment_partial"]["cuda_driver_identity"] = driver_identity
        verify_device_identity(document, name=properties.name, device_uuid=uuid, listing=listing,
                               capability=capability, driver_identity=driver_identity)
        if not torch.cuda.is_bf16_supported():
            raise RuntimeError("Native CUDA BF16 is unavailable; no precision change")
        torch.use_deterministic_algorithms(True)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        random.seed(FIXTURE_SEED)
        np.random.seed(FIXTURE_SEED)
        torch.manual_seed(FIXTURE_SEED)
        torch.cuda.manual_seed_all(FIXTURE_SEED)
        report["environment"] = {"python": platform.python_version(), "numpy": str(np.__version__),
            "torch": str(torch.__version__), "torchvision": str(torchvision.__version__), "Pillow": pillow_version,
            "cuda_runtime": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
            "device": args.device, "device_name": properties.name, "device_uuid": uuid,
            "compute_capability": list(capability), "total_memory_bytes": properties.total_memory,
            "multiprocessor_count": properties.multi_processor_count, "cuda_driver_identity": driver_identity,
            "nvidia_smi_device_listing": listing, "nvidia_smi_driver_listing": driver,
            "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES"),
            "CUBLAS_WORKSPACE_CONFIG": os.environ["CUBLAS_WORKSPACE_CONFIG"],
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "cudnn_benchmark": torch.backends.cudnn.benchmark,
            "matmul_allow_tf32_unchanged_default": torch.backends.cuda.matmul.allow_tf32,
            "cudnn_allow_tf32_unchanged_default": torch.backends.cudnn.allow_tf32,
            "float32_matmul_precision_unchanged_default": torch.get_float32_matmul_precision(),
            "cpu_threads": torch.get_num_threads(), "cpu_interop_threads": torch.get_num_interop_threads()}
        report["checks"]["authorized_H100_MIG_and_BF16"] = True
        stage = "model_initialization_from_local_pinned_weights"
        model = frozen.build_network(authorization, pretrained_path=args.pretrained_weights).to(device)
        parameters = list(model.parameters())
        if sum(p.numel() for p in parameters) != frozen.EXPECTED_PARAMETERS:
            raise RuntimeError("Unexpected parameter count")
        if not all(p.requires_grad and p.dtype == torch.float32 for p in parameters):
            raise RuntimeError("All trainable master parameters must remain FP32")
        initial_state = tree_digest(model.state_dict(), torch)
        initial_parameters = tree_digest(dict(model.named_parameters()), torch)
        optimizer = torch.optim.AdamW(parameters, lr=0.0002, weight_decay=0.0001,
                                     betas=(0.9, 0.999), eps=1e-8, fused=True)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=12, eta_min=0)
        weights = torch.tensor([1.0/count for count in frozen.TRAIN_COUNTS], dtype=torch.float32)
        weights = (weights / weights.mean()).to(device)
        criterion = torch.nn.CrossEntropyLoss(weight=weights)
        loader = DataLoader(SyntheticDataset(), batch_size=128, shuffle=True, num_workers=2,
            pin_memory=True, drop_last=False, generator=torch.Generator().manual_seed(FIXTURE_SEED),
            worker_init_fn=seed_worker)
        steps = []
        model.train()
        stage = "two_synthetic_BF16_fused_AdamW_steps"
        for batch in loader:
            images, labels = batch["image"].to(device, non_blocking=True), batch["label"].to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
                logits = model(images)
                loss = criterion(logits, labels)
            if list(logits.shape) != [len(labels), 6] or logits.dtype != torch.bfloat16:
                raise RuntimeError("Synthetic forward violates six-class BF16 contract")
            assert_finite((logits, loss), torch, "training outputs/loss")
            loss.backward()
            if any(p.grad is None for p in parameters):
                raise RuntimeError("A trainable parameter did not receive a gradient")
            assert_finite((p.grad for p in parameters), torch, "gradients")
            norm = torch.nn.utils.clip_grad_norm_(parameters, 1.0)
            if not bool(torch.isfinite(norm).item()):
                raise RuntimeError("Gradient clipping produced a non-finite norm")
            optimizer.step()
            assert_finite(parameters, torch, "updated parameters")
            steps.append({"batch_size": len(labels), "indices": batch["index"].tolist(),
                "worker_rng_probe_sha256": tree_digest(batch["worker_rng_probe"], torch),
                "preprocessed_input": tensor_record(batch["image"], torch),
                "targets": tensor_record(batch["label"], torch), "logits": tensor_record(logits, torch),
                "loss": float(loss.detach().cpu()), "gradient_norm_before_clip": float(norm.detach().cpu())})
        if [step["batch_size"] for step in steps] != [128, 106]:
            raise RuntimeError("Synthetic fixture failed to exercise frozen full/final batch shapes")
        scheduler.step()
        final_state = tree_digest(model.state_dict(), torch)
        if tree_digest(dict(model.named_parameters()), torch) == initial_parameters:
            raise RuntimeError("Optimizer steps did not change trainable parameters")
        report["checks"]["finite_six_class_forward_gradients_and_nonzero_optimizer_updates"] = True
        stage = "FP32_and_BF16_eval_save_weights_only_reload"
        probe = torch.stack([torch.from_numpy(frozen.preprocess_rgb(synthetic_rgb(i))) for i in range(6)]).to(device)
        before = evaluation_fingerprints(model, probe, torch)
        payload = frozen.checkpoint_metadata(FIXTURE_SEED, 1,
            {"kind": "synthetic_fixture_not_scientific_validation", "macro_recall": None},
            {"synthetic_only": True, "not_a_study_checkpoint": True, "authorization_sha256": authorization.protocol_sha256})
        payload["model"] = model.state_dict()
        with tempfile.TemporaryDirectory(prefix="mise-useful-veto-preflight-checkpoint-") as directory:
            checkpoint = Path(directory) / "synthetic_fixture.pt"
            with checkpoint.open("xb") as stream:
                torch.save(payload, stream)
            checkpoint_sha = frozen.sha256(checkpoint)
            restored = torch.load(checkpoint, map_location="cpu", weights_only=True)
            frozen.validate_checkpoint_metadata(restored)
            if packed({k: v for k, v in restored.items() if k != "model"}) != packed({k: v for k, v in payload.items() if k != "model"}):
                raise RuntimeError("Checkpoint reload changed validation or provenance metadata")
            if tree_digest(restored["model"], torch) != final_state:
                raise RuntimeError("Saved/reloaded parameter or buffer bytes differ")
            reloaded = frozen.build_network(inference, pretrained_path=None).to(device)
            reloaded.load_state_dict(restored["model"], strict=True)
            after = evaluation_fingerprints(reloaded, probe, torch)
            if before != after:
                raise RuntimeError("Reload changed same-precision FP32/BF16 outputs")
            stage = "frozen_no_text_runtime_on_synthetic_native_RGB"
            native = synthetic_rgb(0)
            runtime = frozen.ImageOnlyRuntime(checkpoint, expected_sha256=checkpoint_sha,
                protocol_path=args.protocol, acknowledge_authorized_inference=True, device=args.device)
            with torch.inference_mode(), torch.amp.autocast(device_type="cuda", dtype=torch.bfloat16):
                single_logits = reloaded(torch.from_numpy(frozen.preprocess_rgb(native)[None]).to(device))
            probabilities = torch.softmax(single_logits.float(), dim=-1)[0]
            expected_index = int(probabilities.argmax().item())
            expected_prediction = {"phase": frozen.index_to_phase(expected_index), "confidence": float(probabilities[expected_index].item())}
            predictions = [runtime.predict(native) for _ in range(2)]
            if any({key: row[key] for key in expected_prediction} != expected_prediction for row in predictions):
                raise RuntimeError("Frozen runtime phase/confidence differs from repeated BF16 reference")
            if any(not math.isfinite(row["latency_ms"]) or row["latency_ms"] < 0 for row in predictions):
                raise RuntimeError("Runtime synchronized latency is invalid")
            report["runtime_latency_ms_not_used_for_determinism"] = [row["latency_ms"] for row in predictions]
            report["temporary_checkpoint_sha256_not_required_identical_across_serializations"] = checkpoint_sha
        frozen.revalidate(authorization, operation="training")
        frozen.revalidate(inference, operation="model_inference")
        report["checks"].update({"parameter_count_and_all_FP32_weights_trainable": True,
            "FP32_validation_and_BF16_inference_finite": True, "weights_only_strict_reload": True,
            "saved_checkpoint_metadata_identity": True,
            "saved_parameter_and_BN_buffer_identity": True, "same_precision_reload_output_identity": True,
            "no_text_runtime_phase_offset_confidence_and_repeated_output": True})
        report["deterministic_payload"] = {"fixture_sha256": digest(packed(FIXTURE_SPEC)),
            "parameter_count": frozen.EXPECTED_PARAMETERS, "initial_model_state_sha256": initial_state,
            "steps": steps, "updated_model_state_sha256": final_state,
            "optimizer_state_sha256": tree_digest(optimizer.state_dict(), torch),
            "scheduler_state": tree_record(scheduler.state_dict(), torch),
            "evaluation_outputs": before, "native_runtime_prediction": expected_prediction,
            "native_input_rgb_sha256": digest(native.tobytes()),
            "terminal_cpu_rng": tensor_record(torch.get_rng_state(), torch),
            "terminal_cuda_rng": tensor_record(torch.cuda.get_rng_state(device), torch)}
        report["passed"] = True
    except Exception as exc:
        report["failure"] = error_record(exc, stage)
    report["wall_seconds"] = time.monotonic() - began
    write_new(args.output, report)
    return 0 if report["passed"] else 1


def coordinate(args):
    if args.output.exists():
        raise FileExistsError("Preflight report already exists; preserve it and STOP")
    began, stage = time.monotonic(), "authorization_before_worker_launch"
    report = {"schema_version": SCHEMA, "kind": "synthetic_hardware_fixture_not_research_results",
        "passed": False, "status": "failed", "fixture": FIXTURE_SPEC, "replicas": [],
        "study_states_used": 0, "dataset_images_used": 0, "comparator_training_runs": 0,
        "simulator_runs": 0, "preflight_optimizer_steps_per_replica": 2,
        "limitations": ["Two small deterministic synthetic replicas are not a proof of all-run reproducibility.",
            "No phase accuracy, physical monitoring efficacy, held-out metric, or study result is estimated.",
            "Checkpoint archive byte hashes need not repeat; tensor, buffer, optimizer and output equality must repeat."],
        "execution_authorized": False, "source_sha256": {str(Path(__file__).relative_to(ROOT)): frozen.sha256(Path(__file__))}}
    try:
        authorization, _, document, sources = authorize_preflight(args)
        report.update({"authorization_path": str(Path(args.protocol).resolve()),
            "authorization_sha256": authorization.protocol_sha256,
            "author_attachment_sha256": document["authority"]["attachment_sha256"],
            "verified_research_head": document["authority"]["verified_research_head"],
            "pretrained_sha256": frozen.PRETRAINED_SHA256})
        report["source_sha256"].update(sources)
        with tempfile.TemporaryDirectory(prefix="mise-useful-veto-preflight-workers-") as directory:
            for replica in (0, 1):
                stage = f"fresh_process_replica_{replica}"
                output = Path(directory) / f"replica_{replica}.json"
                command = [sys.executable, str(Path(__file__).resolve()), "--worker", str(replica),
                    "--protocol", str(Path(args.protocol).resolve()), "--pretrained-weights", str(Path(args.pretrained_weights).resolve()),
                    "--device", args.device, "--output", str(output), "--acknowledge-authorized-preflight"]
                print(f"Starting independent synthetic preflight replica {replica}", flush=True)
                completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600)
                if output.exists():
                    report["replicas"].append(json.loads(output.read_text()))
                report.setdefault("worker_processes", []).append({"replica": replica, "returncode": completed.returncode,
                    "stdout_tail": completed.stdout[-4000:], "stderr_tail": completed.stderr[-8000:]})
                if completed.returncode != 0 or not output.exists():
                    raise RuntimeError(f"Synthetic worker {replica} failed; no further replica or fitting is permitted")
                print(f"Synthetic preflight replica {replica} passed", flush=True)
        stage = "exact_fresh_process_comparison"
        report["deterministic_comparison_sha256"] = require_identical_replicas(*report["replicas"])
        frozen.revalidate(authorization, operation="training")
        report["passed"], report["status"] = True, "complete"
    except Exception as exc:
        report["failure"] = error_record(exc, stage)
    report["wall_seconds"] = time.monotonic() - began
    write_new(args.output, report)
    print(json.dumps({"preflight_passed": report["passed"], "output": str(args.output),
                      "next_action": "Review and freeze preflight evidence before fitting" if report["passed"] else "STOP"}), flush=True)
    return 0 if report["passed"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "eval/research/useful_veto_training_authorization_v2.yaml")
    parser.add_argument("--pretrained-weights", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--acknowledge-authorized-preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/research/useful_veto_preflight_v2.json")
    parser.add_argument("--worker", type=int, choices=(0, 1), help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.output = args.output.resolve()
    if args.output.exists():
        parser.error("Output exists; preserve it and STOP, never overwrite a preflight report")
    return worker(args) if args.worker is not None else coordinate(args)


if __name__ == "__main__":
    raise SystemExit(main())
