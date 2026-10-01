"""Read-only native image evidence validation for Experiment B.

No simulator or learned-model import. Only the frozen image-transform function
is compiled from its hash-bound source, avoiding that module's tokenizer import.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import yaml

MODELS = (42, 123, 2026, 3407, 7777)
FACTORS = {"clean": None, "moderate": .5, "strong": .25}
SEEDS = tuple(range(12001, 12031))
TRANSFORM_SOURCE = "scripts/vla_ood_common.py"
MANIFEST_SCHEMA = "mise.research.vla-closed-loop-contrast-gate-frames.v1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe_path(root, relative):
    require(isinstance(relative, str) and not Path(relative).is_absolute()
            and ".." not in Path(relative).parts, "Nonportable/outside image path")
    path = root / relative
    require(path.resolve().is_relative_to(root.resolve()), "Image path escapes repository")
    require(not path.is_symlink(), "Image evidence must not be a symbolic link")
    return path


def frozen_transform(protocol, root):
    """Compile the exact original pure function, not the model-importing module."""
    path = safe_path(root, TRANSFORM_SOURCE)
    require(sha(path) == protocol["source_sha256"][TRANSFORM_SOURCE], "Frozen transform source changed")
    source = path.read_text()
    functions = [node for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name == "transform_image"]
    require(len(functions) == 1, "Frozen transform function missing/ambiguous")
    require(not any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(functions[0])),
            "Frozen transform unexpectedly imports another module")
    namespace = {"Image": Image, "ImageEnhance": ImageEnhance, "ImageFilter": ImageFilter,
                 "np": np, "io": io, "hashlib": hashlib}
    executable = ast.Module(body=functions, type_ignores=[])
    exec(compile(executable, str(path), "exec"), namespace)
    return namespace["transform_image"], hashlib.sha256(ast.get_source_segment(source, functions[0]).encode()).hexdigest()


def validate_visualization(protocol, rows, root: Path) -> dict:
    """Validate all selected evidence, reject omissions/extras; never write files.

    ``rows`` is the full list of 480 already-validated episode results. Images
    are inspected only for preselected source 12001; future/unreached boundaries
    must not acquire evidence. Any mismatch raises ValueError, never excludes a row.
    """
    root = Path(root)
    selection = protocol["visualization"]
    require(selection["preregistered_environment_seed"] == 12001
            and selection["model_seeds"] == list(MODELS)
            and selection["gate_conditions"] == list(FACTORS)
            and selection["max_visualization_PNGs"] == 180,
            "Preregistered visualization selection changed")
    settings = {"ungated": (None, "clean"), **{
        f"model_{model}_{condition}": (model, condition)
        for model in MODELS for condition in FACTORS}}
    expected = {(seed, variant) for seed in SEEDS for variant in settings}
    indexed = {}
    require(len(rows) == len(expected), "Visual audit requires complete 480-episode population")
    for row in rows:
        key = (row["seed"], row["variant"])
        require(type(row["seed"]) is int and key in expected and key not in indexed,
                "Duplicate/unassigned episode in visual audit")
        require((row["model_seed"], row["severity"]) == settings[row["variant"]],
                "Visual episode identity disagrees with frozen variant")
        indexed[key] = row
        if row["seed"] != 12001 or row["variant"] == "ungated":
            require(row["visualization_frames"] == [], "Unselected episode has saved visual evidence")
    require(set(indexed) == expected, "Visual population incomplete")

    original_path = protocol["contrast_implementation"]["source_protocol"]
    original_file = safe_path(root, original_path)
    require(sha(original_file) == protocol["source_sha256"][original_path], "Original contrast protocol changed")
    original = yaml.safe_load(original_file.read_text())
    require(original["visual"]["contrast"]["moderate"] == .5
            and original["visual"]["contrast"]["strong"] == .25, "Original contrast strengths changed")
    transform, function_sha = frozen_transform(protocol, root)
    namespace_relative = protocol["outputs"]["visualization"]
    namespace = safe_path(root, namespace_relative)
    require(namespace.is_dir(), "Preselected visual namespace missing")
    required_files, manifests, images, raw_hashes = set(), {}, [], {}
    for variant, (model, severity) in settings.items():
        if model is None:
            continue
        row = indexed[(12001, variant)]
        relative = f"{namespace_relative}/{variant}/manifest.json"
        path = safe_path(root, relative)
        required_files.add(relative)
        manifest = json.loads(path.read_text())
        require(manifest["schema_version"] == MANIFEST_SCHEMA
                and manifest["episode_failure"] == row["failure"]
                and manifest["frames"] == row["visualization_frames"],
                f"{variant}: manifest/episode mismatch")
        frames, decisions = manifest["frames"], row["decisions"]
        require([frame["decision"] for frame in frames] == decisions,
                f"{variant}: evidence does not match every reached decision exactly")
        require([d["expected_phase"] for d in decisions] == list(range(1, len(decisions) + 1))
                and len(decisions) <= 6, f"{variant}: noncanonical reached boundary prefix")
        rejected = [d for d in decisions if not d["accepted"]]
        require(not rejected or (len(rejected) == 1 and rejected[0] == decisions[-1]),
                f"{variant}: image evidence after rejection")
        require(row["gate_rejection"] == (rejected[0] if rejected else None),
                f"{variant}: rejection/evidence mismatch")
        raw_hashes[variant] = {}
        for index, frame in enumerate(frames):
            decision = decisions[index]
            require(type(frame["index"]) is int and frame["index"] == index
                    and decision["decision_index"] == index and frame["dimensions"] == [256, 256]
                    and frame["episode_failure"] == row["failure"], f"{variant}: invalid frame metadata")
            phase = decision["expected_phase"]
            image_transform = decision["image_transform"]
            require(image_transform["severity"] == severity and image_transform["factor"] == FACTORS[severity]
                    and image_transform["raw_unchanged"] is True and image_transform["disjoint_arrays"] is True
                    and decision["raw_unchanged_after_inference"] is True,
                    f"{variant}: image transform/isolation metadata changed")
            arrays = {}
            for kind in ("raw", "gate"):
                expected_path = f"{namespace_relative}/{variant}/decision_{index:02d}_phase_{phase}_{kind}.png"
                require(frame[f"{kind}_path"] == expected_path, f"{variant}: image name/path differs from boundary")
                image_path = safe_path(root, expected_path)
                digest = sha(image_path)
                require(digest == frame[f"{kind}_file_sha256"], f"{variant}: image file hash mismatch")
                require(expected_path not in required_files, "Duplicate image file identity")
                required_files.add(expected_path)
                with Image.open(image_path) as picture:
                    require(picture.format == "PNG" and picture.mode == "RGB" and picture.size == (256, 256),
                            f"{variant}: not original native RGB256 PNG")
                    arrays[kind] = np.array(picture)
                require(arrays[kind].dtype == np.uint8, "Unexpected native pixel dtype")
                pixels = hashlib.sha256(arrays[kind].tobytes(order="C")).hexdigest()
                require(pixels == frame[f"{kind}_rgb_sha256"] == image_transform[f"{kind}_rgb_sha256"],
                        f"{variant}: native pixels differ from decision")
                images.append({"path": expected_path, "sha256": digest, "rgb_sha256": pixels,
                               "dimensions": [256, 256], "variant": variant, "phase": phase, "kind": kind})
            condition = {"visual_family": None if severity == "clean" else "contrast",
                         "visual_value": FACTORS[severity]}
            expected_pixels = np.asarray(transform(Image.fromarray(arrays["raw"]), frame["raw_path"], condition, original))
            require(np.array_equal(arrays["gate"], expected_pixels), f"{variant}: not exact frozen contrast pixels")
            raw_hashes[variant][phase] = frame["raw_rgb_sha256"]
        manifests[variant] = {"path": relative, "sha256": sha(path), "reached_boundaries": len(frames)}

    present = set()
    for path in namespace.rglob("*"):
        require(not path.is_symlink(), "Symbolic link in selected image namespace")
        if path.is_file():
            present.add(str(path.relative_to(root)))
    require(present == required_files,
            f"Missing/extra visualization files: missing={sorted(required_files-present)}, extra={sorted(present-required_files)}")
    comparisons = 0
    streams = list(raw_hashes)
    for left_index, left in enumerate(streams):
        for right in streams[left_index + 1:]:
            for phase in raw_hashes[left].keys() & raw_hashes[right].keys():
                require(raw_hashes[left][phase] == raw_hashes[right][phase],
                        f"Matched raw image mismatch: {left}/{right}/phase{phase}")
                comparisons += 1
    return {"passed": True, "fixed_environment_seed": 12001, "selected_streams": len(manifests),
            "manifests": manifests, "verified_images": images, "image_count": len(images),
            "exact_inventory": sorted(required_files), "common_reached_raw_hash_comparisons": comparisons,
            "common_reached_raw_hashes_identical": True, "future_boundary_images_imputed": False,
            "original_transform_source": {"path": TRANSFORM_SOURCE, "sha256": sha(root / TRANSFORM_SOURCE),
                                          "function_source_sha256": function_sha},
            "original_protocol": {"path": original_path, "sha256": sha(original_file)},
            "verification_only": "decode unchanged saved PNGs and compare exact frozen transform; no inference/rendering"}
