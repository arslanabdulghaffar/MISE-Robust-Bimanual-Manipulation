"""Gate-only frozen contrast transforms, read-only camera audit, and evidence."""

from __future__ import annotations

import copy
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from vla_ood_common import transform_image


ROOT = Path(__file__).resolve().parents[1]


def rgb_sha256(image: np.ndarray) -> str:
    return hashlib.sha256(image.tobytes(order="C")).hexdigest()


def _native_rgb(image: np.ndarray) -> None:
    if not isinstance(image, np.ndarray) or image.shape != (256, 256, 3) or image.dtype != np.uint8:
        raise ValueError("expected unchanged native uint8 RGB image with shape (256, 256, 3)")


def prepare_gate_image(raw: np.ndarray, severity: str, phase3b_protocol: dict,
                       identity: str) -> tuple[np.ndarray, dict]:
    """Transform a separate native RGB copy using the exact Phase 3B function.

    The unchanged planner runtime performs its own frozen resize afterward.
    Even the clean observation is independent storage, leaving the camera array
    untouched and preventing gate processing from changing controller pixels.
    """
    _native_rgb(raw)
    if severity not in {"clean", "moderate", "strong"}:
        raise ValueError(f"unregistered contrast severity: {severity}")
    if not isinstance(identity, str) or not identity:
        raise ValueError("a nonempty observation identity is required")
    factor = None
    if severity != "clean":
        factor = phase3b_protocol["visual"]["contrast"][severity]
        expected = {"moderate": 0.5, "strong": 0.25}[severity]
        if isinstance(factor, bool) or factor != expected:
            raise ValueError(f"frozen Phase 3B {severity} contrast factor changed")
    before = raw.copy()
    condition = {
        "visual_family": None if severity == "clean" else "contrast",
        "visual_value": factor,
    }
    began = time.perf_counter()
    transformed = transform_image(Image.fromarray(raw.copy()), identity, condition, phase3b_protocol)
    gate = np.asarray(transformed, dtype=np.uint8).copy()
    wall_ms = (time.perf_counter() - began) * 1000.0
    _native_rgb(gate)
    raw_unchanged = bool(np.array_equal(raw, before))
    disjoint = not np.shares_memory(raw, gate)
    if not raw_unchanged or not disjoint:
        raise RuntimeError("gate transform failed camera-input isolation")
    if severity == "clean" and not np.array_equal(raw, gate):
        raise RuntimeError("clean gate input is not pixel-identical to the raw observation")
    return gate, {
        "severity": severity,
        "factor": factor,
        "raw_rgb_sha256": rgb_sha256(raw),
        "gate_rgb_sha256": rgb_sha256(gate),
        "raw_unchanged": raw_unchanged,
        "disjoint_arrays": disjoint,
        "transform_wall_ms": wall_ms,
    }


class ControllerRenderAudit:
    """Log controller camera reads without changing the returned array.

    Gate observations must use ``render_gate`` to bypass this trace. The public
    ``control_step_index`` is set by the runner before each controller advance.
    ``snapshot`` fingerprints a trace prefix using compact, sorted-key JSON.
    """

    def __init__(self, env):
        self.env = env
        self.original_render = env.render
        if getattr(self.original_render, "_mise_controller_render_audit", False):
            raise ValueError("a controller render audit is already installed")
        self.control_step_index = 0
        self.trace: list[dict] = []
        self._closed = False

        def audited_render(camera: str):
            image = self.original_render(camera)
            self.trace.append({
                "index": len(self.trace),
                "control_step_index": int(self.control_step_index),
                "camera": camera,
                "simulation_seconds": float(self.env.data.time),
                "rgb_sha256": rgb_sha256(image),
            })
            return image

        audited_render._mise_controller_render_audit = True
        self._wrapper = audited_render
        env.render = self._wrapper

    def render_gate(self, camera: str):
        if self._closed:
            raise RuntimeError("controller render audit has been closed")
        return self.original_render(camera)

    def snapshot(self) -> dict:
        canonical = json.dumps(self.trace, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return {
            "count": len(self.trace),
            "trace_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        }

    def close(self) -> None:
        if self._closed:
            return
        if self.env.render is not self._wrapper:
            raise RuntimeError("render callback changed while the audit was installed; refusing to overwrite it")
        self.env.render = self.original_render
        self._closed = True


def _portable_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return str(resolved)


def _save_png(path: Path, image: np.ndarray) -> str:
    with path.open("xb") as handle:
        Image.fromarray(image).save(handle, format="PNG")
    return hashlib.sha256(path.read_bytes()).hexdigest()


class GateFrames:
    """Preserve exact raw/gate pixels at the preregistered reached boundaries."""

    def __init__(self, directory: Path | None):
        self.directory = Path(directory) if directory is not None else None
        self.enabled = directory is not None
        self.frames: list[dict] = []
        self._finished = False

    def capture(self, raw: np.ndarray, gate: np.ndarray, decision: dict) -> None:
        if not self.enabled:
            return
        if self._finished:
            raise RuntimeError("gate-frame collection has already finished")
        _native_rgb(raw)
        _native_rgb(gate)
        phase = decision["expected_phase"]
        if type(phase) is not int or not 1 <= phase <= 6:
            raise ValueError("gate frame requires an eligible execution phase in 1 through 6")
        if "decision_index" in decision and decision["decision_index"] != len(self.frames):
            raise ValueError("gate-frame decisions must retain their original consecutive order")
        saved_decision = copy.deepcopy(decision)
        json.dumps(saved_decision, allow_nan=False)
        raw_copy, gate_copy = raw.copy(), gate.copy()
        raw_copy.setflags(write=False)
        gate_copy.setflags(write=False)
        self.frames.append({"raw": raw_copy, "gate": gate_copy, "decision": saved_decision})

    def finish(self, failure: str | None) -> list[dict]:
        if not self.enabled:
            return []
        if self._finished:
            raise RuntimeError("gate-frame collection has already finished")
        self._finished = True
        manifest = self.directory / "manifest.json"
        paths = []
        for index, frame in enumerate(self.frames):
            stem = f"decision_{index:02d}_phase_{frame['decision']['expected_phase']}"
            paths.append((self.directory / f"{stem}_raw.png", self.directory / f"{stem}_gate.png"))
        for path in [manifest, *(path for pair in paths for path in pair)]:
            if path.exists():
                raise FileExistsError(f"refusing to overwrite gate-image artifact: {path}")
        self.directory.mkdir(parents=True, exist_ok=True)
        records = []
        for index, (frame, (raw_path, gate_path)) in enumerate(zip(self.frames, paths)):
            records.append({
                "decision": copy.deepcopy(frame["decision"]),
                "index": index,
                "raw_path": _portable_path(raw_path),
                "raw_file_sha256": _save_png(raw_path, frame["raw"]),
                "gate_path": _portable_path(gate_path),
                "gate_file_sha256": _save_png(gate_path, frame["gate"]),
                "raw_rgb_sha256": rgb_sha256(frame["raw"]),
                "gate_rgb_sha256": rgb_sha256(frame["gate"]),
                "episode_failure": failure,
                "dimensions": [256, 256],
            })
        with manifest.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "schema_version": "mise.research.vla-closed-loop-contrast-gate-frames.v1",
                "episode_failure": failure,
                "frames": records,
            }, indent=2, sort_keys=True, allow_nan=False) + "\n")
        return records
