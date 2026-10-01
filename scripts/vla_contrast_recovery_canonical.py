"""Prospective V2 representation comparisons; never modify scientific operands.

Only list/tuple representation and serialization-equivalent numpy scalars are
normalized. Numeric equality is exact (no tolerance, rounding or coercion).
Mapping order is immaterial; sequence order and scalar JSON types are not.
Protocol identity is path plus SHA256; asserted sizes are independently checked.
"""
from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NORMALIZATION = "list/tuple sequences and serialization-equivalent numpy scalars only; mapping keys sorted; exact JSON scalar types and values"


def _scalar(value):
    if type(value).__module__.split(".")[0] == "numpy":
        import numpy as np
        if not isinstance(value, np.generic) or getattr(value, "shape", None) != () or not hasattr(value, "item"):
            raise ValueError("Only serialization-equivalent numpy scalars are supported")
        converted = value.item()
        if type(converted) not in (bool, int, float, str, type(None)):
            raise ValueError("Numpy scalar has no native JSON scalar representation")
        return converted
    return value


def canonicalize(value):
    """Return an immutable tagged tree; do not mutate or numerically coerce input."""
    value = _scalar(value)
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("JSON mapping keys must be strings")
        return ("mapping", tuple((key, canonicalize(value[key])) for key in sorted(value)))
    if type(value) in (list, tuple):
        return ("sequence", tuple(canonicalize(item) for item in value))
    if value is None:
        return ("null", None)
    if type(value) is bool:
        return ("bool", value)
    if type(value) is int:
        return ("int", value)
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Nonfinite numbers are not canonical JSON")
        return ("float", value)
    if type(value) is str:
        return ("string", value)
    raise ValueError(f"Unsupported representation: {type(value).__module__}.{type(value).__qualname__}")


def canonical_json(value):
    """Create an independent JSON-like copy with exact values and sequence order."""
    canonicalize(value)  # Validate before constructing any comparison view.
    value = _scalar(value)
    if isinstance(value, Mapping):
        return {key: canonical_json(value[key]) for key in sorted(value)}
    if type(value) in (tuple, list):
        return [canonical_json(item) for item in value]
    return value


def raw_snapshot(value):
    """Type-aware JSON-safe evidence, including the original tuple/list distinction."""
    typename = f"{type(value).__module__}.{type(value).__qualname__}"
    if isinstance(value, Mapping):
        canonicalize(value)
        return {"type": typename, "items": [[key, raw_snapshot(item)] for key, item in value.items()]}
    if type(value) in (tuple, list):
        return {"type": typename, "items": [raw_snapshot(item) for item in value]}
    return {"type": typename, "value": canonical_json(value)}


def compare_metadata(left, right):
    """Return durable raw and tagged-canonical operands for every comparison."""
    cleft, cright = canonicalize(left), canonicalize(right)
    return {"passed": cleft == cright,
            "raw_left": raw_snapshot(left), "raw_right": raw_snapshot(right),
            "canonical_left": canonical_json(cleft), "canonical_right": canonical_json(cright),
            "normalization": NORMALIZATION, "no_numeric_tolerance": True}


def _verified_reference(reference, root):
    if not isinstance(reference, dict) or set(reference) not in ({"path", "sha256"}, {"path", "sha256", "bytes"}):
        raise ValueError("Reference requires exactly path,sha256 and optional bytes")
    name, digest = reference["path"], reference["sha256"]
    if not isinstance(name, str) or not name or Path(name).is_absolute() or Path(name).as_posix() != name or ".." in Path(name).parts:
        raise ValueError("Reference path must be a canonical repository-relative path")
    if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("Invalid SHA256 assertion")
    root = Path(root).resolve()
    path = root / name
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError("Reference missing, symlinked or outside repository")
    for parent in path.parents:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("Reference traverses a symlink")
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        raise ValueError(f"Reference SHA256 mismatch: {name}")
    if "bytes" in reference and (type(reference["bytes"]) is not int or reference["bytes"] != len(data)):
        raise ValueError(f"Reference byte-length mismatch: {name}")
    return {"identity": {"path": name, "sha256": actual}, "actual_bytes": len(data),
            "asserted_bytes": reference.get("bytes"), "bytes_assertion_supplied": "bytes" in reference,
            "sha256_verified": True, "bytes_assertion_verified": True if "bytes" in reference else None}


def protocol_identity(reference, root=ROOT):
    """Validate file/hash/optional size, then return identity; invalid assertions raise."""
    return _verified_reference(reference, root)["identity"]


def compare_protocol_references(left, right, root=ROOT):
    """Compare validated identities without silently discarding a size assertion."""
    a, b = _verified_reference(left, root), _verified_reference(right, root)
    return {"passed": a["identity"] == b["identity"], "left": a, "right": b,
            "raw_left": dict(left), "raw_right": dict(right),
            "identity_keys": ["path", "sha256"], "independent_file_and_optional_byte_verification": True}
