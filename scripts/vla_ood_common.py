"""Frozen inputs and deterministic, label-preserving Phase 3B transformations."""

from __future__ import annotations

import hashlib
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageEnhance, ImageFilter

from mise.learning.vla_planner import MAX_TOKENS, VOCAB, tokenize, words

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "eval/research/vla_ood_protocol.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump_new(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def example_id(row: dict) -> str:
    return f"test-{row['seed']}/frame-{row['frame']:05d}/{row['kind']}"


def command_for(row: dict, language_set: str | None, paraphrases: dict) -> str:
    if language_set is None:
        return row["command"]
    templates = paraphrases["sets"][str(language_set)]
    if row["kind"] == "full_task":
        return templates["full_task"]
    if row["kind"] == "matching_skill":
        phase = row["source_phase"]
    elif row["kind"] == "blocked_skill":
        phase = row["requested_phase"]
    else:
        raise ValueError(f"unknown command kind: {row['kind']}")
    return templates["skills"][str(phase)]


def conditions(protocol: dict) -> list[dict]:
    rows = []
    for key in protocol["language"]["sets"]:
        rows.append({"id": f"language_{key}", "family": "language", "severity": None,
                     "language_set": key, "visual_family": None, "visual_value": None})
    for family in protocol["conditions"]["visual_families"]:
        for severity in protocol["conditions"]["visual_severities"]:
            rows.append({"id": f"{family}_{severity}", "family": family, "severity": severity,
                         "language_set": None, "visual_family": family,
                         "visual_value": protocol["visual"][family][severity]})
    for severity in protocol["combined"]["severity_levels"]:
        rows.append({"id": f"combined_{severity}", "family": "combined", "severity": severity,
                     "language_set": "2", "visual_family": "brightness",
                     "visual_value": protocol["visual"]["brightness"][severity]})
    return rows


def transform_image(image: Image.Image, path: str, condition: dict, protocol: dict) -> Image.Image:
    """Apply only camera-space corruption, with a family/path-specific RNG."""
    family = condition["visual_family"]
    value = condition["visual_value"]
    image = image.convert("RGB")
    if family is None:
        return image
    seed_text = f"{protocol['visual']['fixed_seed']}|{path}|{family}"
    seed = int.from_bytes(hashlib.sha256(seed_text.encode("utf-8")).digest()[:8], "big")
    rng = np.random.Generator(np.random.PCG64(seed))
    if family == "brightness":
        return ImageEnhance.Brightness(image).enhance(value)
    if family == "contrast":
        return ImageEnhance.Contrast(image).enhance(value)
    if family == "gaussian_blur":
        return image.filter(ImageFilter.GaussianBlur(radius=value))
    if family == "gaussian_noise":
        pixels = np.asarray(image).astype(np.float64)
        corrupted = np.rint(np.clip(pixels + rng.standard_normal(pixels.shape) * value, 0, 255)).astype(np.uint8)
        return Image.fromarray(corrupted)
    if family == "jpeg":
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=int(value), subsampling=2, optimize=False)
        buffer.seek(0)
        with Image.open(buffer) as decoded:
            return decoded.convert("RGB")
    if family == "occlusion":
        width, height = image.size
        side = round(np.sqrt(value) * min(width, height))
        cx, cy = rng.uniform(0.15, 0.85, size=2)
        left = int(np.clip(round(cx * width - side / 2), 0, width - side))
        top = int(np.clip(round(cy * height - side / 2), 0, height - side))
        pixels = np.asarray(image).copy()
        pixels[top:top + side, left:left + side] = 128
        return Image.fromarray(pixels)
    raise ValueError(f"unfrozen visual family: {family}")


def language_audit(protocol: dict, fresh: list[dict]) -> dict:
    paraphrases = json.loads((ROOT / protocol["language"]["companion"]).read_text())
    original = [json.loads(line) for line in (ROOT / protocol["population"]["original_records"]).read_text().splitlines()]
    by_split = {split: {row["command"] for row in original if row["split"] == split}
                for split in ("train", "validation", "test")}
    fresh_commands = {row["command"] for row in fresh}
    canonical = set().union(*by_split.values(), fresh_commands)
    def representation(command: str, ordered: bool) -> tuple:
        ids, mask = tokenize(command)
        active = [token for token, included in zip(ids, mask) if included]
        return tuple(active if ordered else sorted(active))
    canonical_ordered = {representation(command, True) for command in canonical}
    canonical_bags = {representation(command, False) for command in canonical}
    entries = []
    all_templates = []
    for set_id, templates in paraphrases["sets"].items():
        for key, command in [("full_task", templates["full_task"]), *templates["skills"].items()]:
            tokens = words(command)
            entries.append({
                "set": set_id, "template": key, "command": command, "tokens": tokens,
                "token_count": len(tokens), "unknown_tokens": [w for w in tokens if w not in VOCAB],
                "unknown_token_fraction": sum(w not in VOCAB for w in tokens) / len(tokens),
                "truncated": len(tokens) > MAX_TOKENS,
                "overlap_by_original_split": {split: command in commands for split, commands in by_split.items()},
                "overlap_fresh_canonical": command in fresh_commands,
                "ordered_token_collision_with_canonical": representation(command, True) in canonical_ordered,
                "token_multiset_collision_with_canonical": representation(command, False) in canonical_bags,
            })
            all_templates.append(command)
    if len(set(all_templates)) != 21 or any(row["truncated"] or row["overlap_fresh_canonical"]
        or any(row["overlap_by_original_split"].values()) for row in entries):
        raise ValueError("paraphrase overlap, duplicate, or truncation violation")
    # This mapping is checked independently of predictions and preserves labels.
    mapping_counts = {}
    for set_id in protocol["language"]["sets"]:
        mapped = [command_for(row, set_id, paraphrases) for row in fresh]
        mapping_counts[set_id] = dict(sorted(Counter(mapped).items()))
    return {"templates": entries, "exact_overlap_count": 0,
            "unique_ordered_token_representations": len({representation(s, True) for s in all_templates}),
            "unique_token_multisets": len({representation(s, False) for s in all_templates}),
            "mapped_command_counts_per_set": mapping_counts,
            "interpretation": "Novel words map to the unchanged UNK embedding; mean pooling discards word order."}


def load_inputs() -> tuple[dict, list[dict], dict]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    if protocol["status"] != "frozen_before_ood_outcomes":
        raise ValueError("OOD protocol not frozen")
    population = protocol["population"]
    root = ROOT / population["dataset"]
    checks = {
        root / "records.jsonl": population["fresh_records_sha256"],
        root / "metadata.json": population["fresh_metadata_sha256"],
        ROOT / population["image_hash_manifest"]: population["image_hash_manifest_sha256"],
        ROOT / population["original_records"]: population["original_records_sha256"],
        ROOT / population["clean_baseline"]: population["clean_baseline_sha256"],
        ROOT / protocol["language"]["companion"]: protocol["language"]["companion_sha256"],
        ROOT / protocol["models"]["implementation"]: protocol["models"]["implementation_sha256"],
        ROOT / protocol["inference"]["metric_implementation"]: protocol["inference"]["metric_implementation_sha256"],
    }
    for path, expected in checks.items():
        if sha256(path) != expected:
            raise ValueError(f"frozen input changed: {path}")
    for seed, expected in protocol["models"]["checkpoint_sha256"].items():
        path = ROOT / protocol["models"]["directory_pattern"].format(seed=seed)
        if sha256(path) != expected:
            raise ValueError(f"checkpoint changed: {seed}")
    image_manifest = json.loads((ROOT / population["image_hash_manifest"]).read_text())
    for entry in image_manifest["fresh_image_hash_manifest"]:
        if sha256(root / entry["path"]) != entry["image_sha256"]:
            raise ValueError(f"fresh image changed: {entry['path']}")
    records = [json.loads(line) for line in (root / "records.jsonl").read_text().splitlines()]
    if len(records) != population["examples"] or any(row["split"] != "test" for row in records):
        raise ValueError("fresh holdout population mismatch")
    if sorted({row["seed"] for row in records}) != population["represented_seeds"]:
        raise ValueError("fresh trajectory population mismatch")
    if len({row["image"] for row in records}) != population["unique_images"]:
        raise ValueError("fresh unique-image population mismatch")
    if len({example_id(row) for row in records}) != len(records):
        raise ValueError("example identifiers not unique")
    for row in records:
        if row["kind"] == "blocked_skill":
            if row["label"] != 0 or row["source_phase"] == row["requested_phase"]:
                raise ValueError("blocked source semantics changed")
        elif row["label"] != row["source_phase"]:
            raise ValueError("execution source semantics changed")
    language_audit(protocol, records)
    baseline = json.loads((ROOT / population["clean_baseline"]).read_text())
    return protocol, records, baseline


if __name__ == "__main__":
    protocol, records, baseline = load_inputs()
    report = {"schema_version": "mise.research.vla-ood-input-audit.v1",
              "protocol_sha256": sha256(PROTOCOL),
              "fresh_records_sha256": protocol["population"]["fresh_records_sha256"],
              "verified_image_count": protocol["population"]["unique_images"],
              "represented_trajectories": len(protocol["population"]["represented_seeds"]),
              "language": language_audit(protocol, records)}
    output = ROOT / "artifacts/research/vla_ood_input_audit.json"
    dump_new(output, report)
    print(f"Wrote {output}; 21 paraphrases, zero exact overlap, no token truncation")
