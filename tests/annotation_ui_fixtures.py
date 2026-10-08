"""Synthetic-only UI fixtures: no research source, outcome, or identity access.

All generated pixels and responses stay in an explicit external temporary root.
The synthetic identities below do not register or impersonate actual humans.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import tempfile
import zlib

from mise import reviewer_round2_d_stage1_annotations_v2 as frozen


def write_json(path: Path, value: object) -> None:
    path.write_bytes(frozen.json_bytes(value))


def synthetic_png(index: int = 0) -> bytes:
    """Construct native-size RGB test pixels without a simulator or image model."""
    def chunk(kind: bytes, value: bytes) -> bytes:
        return struct.pack(">I", len(value)) + kind + value + struct.pack(
            ">I", zlib.crc32(kind + value) & 0xFFFFFFFF)

    rgb = bytes(((index * 13 + 30) % 256, (index * 7 + 60) % 256,
                 (index * 17 + 90) % 256))
    # A simple stripe makes display visible while containing no scientific scene.
    rows = b"".join(b"\x00" + (rgb if y < 160 else b"\xd9\xe8\xf2") * 256
                    for y in range(256))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 256, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def make_fixture(root: Path) -> dict:
    """Create two independently ordered 200-item *synthetic* public packages.

    Configuration is deliberately not created here: the application's real
    configuration API is exercised separately by tests and browser smoke setup.
    """
    root = Path(root).resolve()
    temporary = Path(tempfile.gettempdir()).resolve()
    repository = Path(__file__).resolve().parents[1]
    if (root == temporary or not root.is_relative_to(temporary)
            or root.is_relative_to(repository)):
        raise ValueError("Synthetic UI fixtures require an external temporary root")
    root.mkdir(parents=True, exist_ok=True)
    public = root / "synthetic-public"
    packages = {}
    opaque_ids = [hashlib.sha256(f"SYNTHETIC-UI-ITEM-{i}".encode()).hexdigest()
                  for i in range(200)]
    for role, number in (("A", 1), ("B", 2)):
        package = public / f"annotator_{number}"
        images = package / "images"
        images.mkdir(parents=True)
        indices = sorted(range(200), key=lambda i: hashlib.sha256(
            f"SYNTHETIC-INDEPENDENT-ORDER-{role}-{i}".encode()).digest())
        manifest = {"schema": "mise.D.blind.annotation.package.v1", "records": []}
        for i in indices:
            opaque = opaque_ids[i]
            (images / (opaque + ".png")).write_bytes(synthetic_png(i))
            manifest["records"].append({
                "opaque_id": opaque, "native_RGB": f"images/{opaque}.png",
                "boundary_definition": frozen.frozen.BOUNDARY_DEFINITIONS[
                    3 if i % 2 == 0 else 5]})
        write_json(package / "manifest.json", manifest)
        write_json(package / "rubric.json", frozen.rubric_document())
        write_json(package / "annotation-template.json", frozen.template_document(
            manifest, frozen.digest(frozen.json_bytes(manifest))))
        packages[role] = package
    return {"root": root, "public_root": public, "packages": packages,
            "workspace": root / "synthetic-private-workspace",
            "config_path": root / "synthetic-private-workspace" / "config.json",
            "rater_ids": {"A": "SYNTHETIC-NOT-A-HUMAN-A", "B": "SYNTHETIC-NOT-A-HUMAN-B"},
            "passwords": {"A": "Synthetic-only-A-secret-9281", "B": "Synthetic-only-B-secret-6482"}}


def complete_row(opaque_id: str, **overrides) -> dict:
    """A software fixture, never a scientific annotation or an actual judgment."""
    result = {"opaque_id": opaque_id, "category": "OBSERVABILITY_UNDETERMINED",
              "cue": "uncertain", "target_visibility": "uncertain",
              "rationale": "SYNTHETIC SOFTWARE TEST ONLY; not a human image judgment."}
    result.update(overrides)
    return result


def public_bytes(fixture: dict) -> dict[str, bytes]:
    """Snapshot only the two synthetic public directories for immutability tests."""
    return {str(path.relative_to(fixture["public_root"])): path.read_bytes()
            for package in fixture["packages"].values()
            for path in package.rglob("*") if path.is_file()}
