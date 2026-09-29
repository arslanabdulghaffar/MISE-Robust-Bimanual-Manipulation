"""Research-only authorization accounting and isolated boundary visualization."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def gate_semantics(predicted_phase: int, expected_phase: int, completed_steps: list[int]) -> dict:
    """Mirror the frozen controller's canonical execution-phase authorization."""
    completed = [int(phase) for phase in completed_steps if 1 <= int(phase) <= 6]
    latest = max(completed) if completed else None
    predicted, expected = int(predicted_phase), int(expected_phase)
    reason = None
    if predicted != 0 and predicted == expected:
        reason = "eligible_phase"
    elif predicted != 0 and latest is not None and predicted == latest:
        reason = "completed_phase_progress"
    return {
        "accepted": reason is not None,
        "acceptance_reason": reason,
        "latest_completed_phase": latest,
        "rejection_reason": None if reason else ("class_zero_wait" if predicted == 0 else "illegal_phase"),
    }


class _SnapshotRenderer:
    """Own a distinct visualization model, data object, and render context."""

    def __init__(self, env):
        self._mj = env._mj
        self.model = copy.copy(env.model)
        if self.model is env.model:
            raise ValueError("visualization requires a separate copied model")
        self.model.vis.global_.offwidth = 768
        self.model.vis.global_.offheight = 768
        self.data = self._mj.MjData(self.model)
        self.options = copy.copy(env._render_options)
        self.renderer = self._mj.Renderer(self.model, height=768, width=768)

    def render(self, qpos: np.ndarray) -> np.ndarray:
        qpos = np.asarray(qpos)
        if qpos.shape != self.data.qpos.shape or not np.isfinite(qpos).all():
            raise ValueError("invalid visualization qpos snapshot")
        self.data.qpos[:] = qpos
        self._mj.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera="top", scene_option=self.options)
        rgb = self.renderer.render().copy()
        if rgb.shape != (768, 768, 3) or rgb.dtype != np.uint8:
            raise ValueError("unexpected high-resolution RGB render format")
        return rgb

    def close(self) -> None:
        self.renderer.close()


def render_snapshot(env, qpos: np.ndarray) -> np.ndarray:
    """Render one offline snapshot without writing to the live model or data."""
    renderer = _SnapshotRenderer(env)
    try:
        return renderer.render(qpos)
    finally:
        renderer.close()


def _hash_bytes(array: np.ndarray) -> str:
    return hashlib.sha256(array.tobytes(order="C")).hexdigest()


def _save_png_exclusive(path: Path, rgb: np.ndarray) -> str:
    with path.open("xb") as handle:
        Image.fromarray(rgb).save(handle, format="PNG")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _portable_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return str(resolved)


class BoundaryFrames:
    """Collect read-only snapshots now, and render them only after execution.

    Construct with ``None`` to disable all snapshots and visualization work.
    The caller selects the one preregistered episode and supplies the exact RGB
    observation already used by its gate; this class never requests a live render.
    """

    def __init__(self, env, output_directory: Path | None):
        self.env = env
        self.output_directory = Path(output_directory) if output_directory is not None else None
        self.enabled = output_directory is not None
        self.snapshots: list[dict] = []
        self._finished = False

    def capture(self, label: str, controller, decision: dict | None = None,
                raw_rgb: np.ndarray | None = None) -> None:
        if not self.enabled:
            return
        if self._finished:
            raise RuntimeError("boundary visualization has already finished")
        if not isinstance(label, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", label):
            raise ValueError("boundary label must be a safe lowercase identifier")
        if any(snapshot["metadata"]["label"] == label for snapshot in self.snapshots):
            raise ValueError(f"duplicate visualization boundary: {label}")
        qpos = self.env.data.qpos.copy()
        qpos.setflags(write=False)
        raw = None
        if raw_rgb is not None:
            raw = np.asarray(raw_rgb)
            if raw.shape != (256, 256, 3) or raw.dtype != np.uint8:
                raise ValueError("gate observation must be the exact uint8 RGB256 image")
            raw = raw.copy()
            raw.setflags(write=False)
        active = controller.active_step
        metadata = {
            "index": len(self.snapshots),
            "label": label,
            "simulation_seconds": float(self.env.data.time),
            "active_step": int(active.id) if active is not None else None,
            "active_step_details": {
                name: getattr(active, name, None)
                for name in ("id", "skill", "arm", "object", "target")
            } if active is not None else None,
            "completed_steps": [int(step) for step in controller.completed_steps],
            "controller_phase": controller.phase,
            "decision": copy.deepcopy(decision),
            "snapshot_qpos_sha256": _hash_bytes(qpos),
            "snapshot_qpos_dtype": str(qpos.dtype),
            "snapshot_qpos_values": qpos.tolist(),
            "gate_rgb_pixels_sha256": _hash_bytes(raw) if raw is not None else None,
        }
        self.snapshots.append({"qpos": qpos, "raw_rgb": raw, "metadata": metadata})

    def finish(self, failure: str | None) -> list[dict]:
        if not self.enabled:
            return []
        if self._finished:
            raise RuntimeError("boundary visualization has already finished")
        self._finished = True
        if not self.snapshots:
            return []
        manifest = self.output_directory / "manifest.json"
        if manifest.exists():
            raise FileExistsError(f"refusing to overwrite visualization artifact: {manifest}")
        paths = []
        for snapshot in self.snapshots:
            metadata = snapshot["metadata"]
            stem = f"{metadata['index']:02d}_{metadata['label']}"
            high = self.output_directory / f"{stem}_overhead768.png"
            raw = self.output_directory / f"{stem}_gate256.png" if snapshot["raw_rgb"] is not None else None
            paths.append((high, raw))
            for path in (high, raw):
                if path is not None and path.exists():
                    raise FileExistsError(f"refusing to overwrite visualization artifact: {path}")
        self.output_directory.mkdir(parents=True, exist_ok=True)
        rendered = []
        renderer = _SnapshotRenderer(self.env)
        try:
            for snapshot, (high_path, raw_path) in zip(self.snapshots, paths):
                rgb = renderer.render(snapshot["qpos"])
                row = copy.deepcopy(snapshot["metadata"])
                high_hash = _save_png_exclusive(high_path, rgb)
                native_hash = _save_png_exclusive(raw_path, snapshot["raw_rgb"]) if raw_path is not None else None
                row.update({
                    "episode_failure": failure,
                    "high_quality_frame": str(high_path),
                    "high_quality_frame_sha256": high_hash,
                    "path": _portable_path(high_path),
                    "sha256": high_hash,
                    "high_quality_rgb_pixels_sha256": _hash_bytes(rgb),
                    "high_quality_dimensions": [768, 768],
                    "gate_observation_frame": str(raw_path) if raw_path is not None else None,
                    "gate_observation_frame_sha256": native_hash,
                    "native_path": _portable_path(raw_path) if raw_path is not None else None,
                    "native_sha256": native_hash,
                    "rendering": "offline_copied_model_and_data_no_live_state_write",
                })
                rendered.append(row)
        finally:
            renderer.close()
        with manifest.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "schema_version": "mise.research.vla-closed-loop-boundary-frames.v1",
                "episode_failure": failure,
                "frames": rendered,
            }, indent=2, sort_keys=True, allow_nan=False) + "\n")
        return rendered
