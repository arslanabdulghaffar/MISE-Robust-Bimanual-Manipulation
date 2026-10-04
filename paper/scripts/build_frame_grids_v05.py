#!/usr/bin/env python3
"""Extract archived video frames and lay out v0.5 illustrations; no simulation.

The only transformations of scientific pixels are lossless decoding to PNG and
uniform display scaling. Existing records are never written. Selected local-only
historical source bytes are archived unchanged under the new v0.5 namespace.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

import imageio_ffmpeg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

plt.rcParams["svg.hashsalt"] = "mise-v05-real-frames"
plt.rcParams["pdf.fonttype"] = 42

ROOT = Path(__file__).resolve().parents[2]
BASE = "16166b661d4d593e43d005cb24e2e7f35fc6487f"
OUT = ROOT / "paper/figures/v05"
REV = ROOT / "paper/revision_v05"
ORIGINAL = ROOT / "artifacts/submission-runs/seed-1001/119f0c7b9331"
ARCHIVE = REV / "frame_sources/seed1001_run119f0c7b9331"
SELECTION = ("First successful, unassisted, nominal full-task recording in the "
             "predeclared historical ten-seed demonstration order 1001–1010; "
             "one recorded attempt for seed 1001. Detailed event-phase selection "
             "is deterministic and not based on appearance. This is a historical "
             "deterministic-executor illustration, not an A/B or learned-gate episode.")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def rel(path):
    return path.relative_to(ROOT).as_posix()


def archived_source():
    manifest = read(ORIGINAL / "manifest.json")
    canonical = read(ROOT / "docs/evidence/ten-seed-demo.json")
    first = canonical["runs"][0]
    assert first["seed"] == 1001 and first["run_id"] == "119f0c7b9331"
    assert canonical["attempt_counts"]["1001"] == 1
    assert canonical["required_seeds"] == list(range(1001, 1011))
    summary = read(ORIGINAL / "summary.json")
    assert summary["full_task_success"] is True and summary["assisted"] is False
    assert summary["evaluation"]["full_task_success"] is True
    assert summary["recovery_attempts"] == 1
    assert sha(ORIGINAL / "top.mp4") == first["source_sha256"]
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    files = []
    for name in ["top.mp4", "run.json", "summary.json", "trace.jsonl", "manifest.json"]:
        source, target = ORIGINAL / name, ARCHIVE / name
        digest = sha(source)
        if name != "manifest.json":
            assert digest == manifest["files_sha256"][name], name
        if target.exists():
            assert sha(target) == digest, "Refusing to overwrite archived source"
        else:
            shutil.copyfile(source, target)
        assert sha(source) == sha(target) == digest
        files.append({"original_path": rel(source), "archived_path": rel(target),
                      "sha256": digest, "bytes": source.stat().st_size,
                      "archival_operation": "byte-identical copy; no modification"})
    rows = [json.loads(s) for s in (ARCHIVE / "trace.jsonl").read_text().splitlines()]
    observations, completed, control = [], [], 0
    for row in rows:
        payload = row["payload"]
        if row["type"] == "action":
            control = payload["action_sequence"]
        if row["type"] == "visual_step_verified":
            step = payload["step"]
            if step not in completed:
                completed.append(step)
        if row["type"] == "observation":
            # Trace frame_index is one-based and denotes frames already emitted.
            index = payload["frame_index"]["top"] - 1
            observations.append({"frame_index": index, "event": row,
                                 "control_step": control,
                                 "completed_ids": [v for v in [1, 7, 2, 3, 4, 5, 6] if v in completed]})
    assert [x["frame_index"] for x in observations] == list(range(len(observations)))
    reader = imageio_ffmpeg.read_frames(str(ARCHIVE / "top.mp4"))
    metadata = next(reader)
    size = tuple(metadata["size"])
    frames = [Image.frombytes("RGB", size, data) for data in reader]
    assert len(frames) == len(observations) == 278
    events = [r for r in rows if r["type"] not in {"action", "observation"}]
    return manifest, summary, files, observations, frames, events, metadata


def phase_at(observations, phase, fraction=.5):
    candidates = [r for r in observations if r["event"]["payload"]["phase"] == phase]
    assert candidates, phase
    return candidates[math.floor(fraction * (len(candidates) - 1))]


def video_panel(observation, frames, label, caption, manifest):
    idx = observation["frame_index"]
    path = OUT / "frames" / f"seed1001_top_{idx:04d}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[idx].save(path)
    row = observation["event"]
    return {"panel_label": label, "caption": caption,
            "source_experiment": "historical ten-seed full-task demonstration archive",
            "seed": 1001, "episode_id": "119f0c7b9331", "checkpoint": None,
            "frame_index": idx, "frame_index_convention": "zero-based decoded video; trace index minus one",
            "control_step": observation["control_step"],
            "control_step_definition": "last recorded action_sequence at observation event",
            "simulation_time": row["simulation_time"],
            "video_time_seconds": idx / 2.0,
            "symbolic_phase": row["payload"]["phase"],
            "active_step_id": row["payload"].get("step_id"),
            "completed_ids": observation["completed_ids"],
            "completed_ids_definition": "preceding visual_step_verified event IDs, in canonical completion order",
            "physical_state": {"per_frame_privileged_predicates": None,
                               "availability": "not present in historical observation event; not inferred from pixels",
                               "joint_positions": row["payload"].get("joint_positions")},
            "trace_sequence": row["sequence"], "source_file": rel(ARCHIVE / "top.mp4"),
            "source_file_sha256": sha(ARCHIVE / "top.mp4"),
            "source_controller_sha256": manifest["sources_sha256"]["src/mise/full_task.py"],
            "decoded_frame_file": rel(path), "sha256": sha(path),
            "rgb_sha256": hashlib.sha256(frames[idx].tobytes()).hexdigest(),
            "dimensions_pixels": list(frames[idx].size),
            "image_operation": "video decoding only; full uncropped frame; no enhancement/interpolation"}


def grid(name, title, subtitle, panels, cols, caption, extra):
    rows = math.ceil(len(panels) / cols)
    width, height = 7.1, rows * 2.14 + .82
    fig, axes = plt.subplots(rows, cols, figsize=(width, height), squeeze=False)
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=.014, right=.986, bottom=.25/height, top=1-.71/height,
                        hspace=.32, wspace=.04)
    for ax, panel in zip(axes.flat, panels):
        im = Image.open(ROOT / panel["decoded_frame_file"])
        ax.imshow(im, interpolation="none")
        ax.set_axis_off()
        ax.text(0, 1.04, f"({panel['panel_label']}) {panel['caption']}",
                transform=ax.transAxes, fontsize=8.5, weight="bold", va="bottom")
        ax.text(0, -.032, f"t = {panel['simulation_time']:.1f} s", transform=ax.transAxes,
                fontsize=8.5, color="#495057", va="top")
    for ax in list(axes.flat)[len(panels):]:
        ax.set_axis_off()
    fig.text(.015, 1-.14/height, title, fontsize=11, weight="bold", va="top", color="#212529")
    fig.text(.015, 1-.37/height, subtitle, fontsize=8.4, va="top", color="#495057")
    for ext in ["svg", "pdf", "png"]:
        kw = {"dpi": 300} if ext == "png" else {}
        metadata = {"Date": None} if ext == "svg" else {"CreationDate": None, "ModDate": None} if ext == "pdf" else {}
        fig.savefig(OUT / f"{name}.{ext}", facecolor="white", metadata=metadata, **kw)
    plt.close(fig)
    write_json(OUT / f"{name}.provenance.json", {
        "asset": name, "frozen_research_head": BASE, "caption": caption,
        "panel_count": len(panels), "unique_frames_within_figure": len({p["rgb_sha256"] for p in panels}),
        "panels": panels, "source_files_unchanged": True,
        "layout": {"columns": cols, "rows": rows, "size_inches": [width, height],
                   "crop": "none; unchanged full frame in every panel", "minimum_font_pt": 8.4,
                   "panel_title_font_pt": 8.5}, **extra})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest, summary, files, obs, frames, events, metadata = archived_source()
    nominal = [
        ("initialize_full_task", 0, "Initial state"),
        ("parallel_drawer_and_mug", .20, "Parallel: early"),
        ("parallel_drawer_and_mug", .40, "Parallel: middle"),
        ("parallel_drawer_and_mug", .75, "Parallel: late"),
        ("approach_plate_rim", .5, "Plate approach"),
        ("release_plate", 1, "Plate release"),
        ("approach_spoon", .5, "Spoon approach"),
        ("grasp_spoon", 1, "Spoon grasp cmd."),
        ("present_spoon", .5, "Present for handoff"),
        ("receiver_approach", .5, "Receiver approach"),
        ("receiver_grasp", 1, "Receiver grasp cmd."),
        ("receiver_retention", 1, "Retention interval"),
        ("recovery_release_spoon", 1, "Corrected release"),
        ("approach_fork", .5, "Fork approach"),
        ("release_fork", 1, "Fork release"),
        ("completed", 1, "Final state: success")]
    handoff = [
        ("stage_spoon_alignment", .5, "Alignment staging"),
        ("align_spoon_vertical", .5, "Donor alignment"),
        ("present_spoon", .5, "Donor presentation"),
        ("lower_spoon_handoff", .5, "Lower to handoff"),
        ("receiver_staging", .5, "Receiver staging"),
        ("receiver_approach", .5, "Receiver approach"),
        ("receiver_align", .5, "Receiver alignment"),
        ("receiver_grasp", 1, "Receiver grasp command"),
        ("donor_release", 1, "Donor release command"),
        ("donor_retract", .5, "Donor withdrawal"),
        ("receiver_retention", 1, "Retention interval"),
        ("carry_spoon_right", 0, "Continuation")]
    recovery = [
        ("lower_spoon_right", .5, "Nominal placement"),
        ("release_spoon", 1, "Nominal release"),
        ("park_after_spoon", 1, "Before verification"),
        ("recovery_approach_spoon", 0, "Correction triggered"),
        ("recovery_descend_spoon", .5, "Corrective descent"),
        ("recovery_regrasp_spoon", 1, "Regrasp command"),
        ("recovery_lift_spoon", .5, "Corrective lift"),
        ("recovery_carry_spoon", .5, "Corrective carry"),
        ("recovery_release_spoon", 1, "Corrective release"),
        ("recovery_park_arm_B", 1, "Retreat"),
        ("approach_fork", 0, "Reverified; continue"),
        ("completed", 1, "Final state: success")]
    specs = [
        ("fig09_nominal_sequence", "Figure 9 | Complete nominal-condition episode", nominal, 4,
         "Figure 9. Sixteen archived frames from historical seed 1001, run 119f0c7b9331, "
         "the first successful episode in the frozen 1001–1010 demonstration order. All panels "
         "belong to one nominal-condition deterministic-executor episode; nominal condition "
         "does not mean recovery-free. Drawer opening and mug manipulation occur concurrently. "
         "Panel m follows the logged spoon-placement correction shown in Figure 11. The terminal "
         "independent evaluator records full task success and one recovery attempt. These are "
         "256×256 decoded overhead frames, not synthesized intermediate states or final learned-gate "
         "study frames. Command-phase labels do not independently certify physical contact."),
        ("fig10_handoff_sequence", "Figure 10 | Handoff micro-sequence", handoff, 3,
         "Figure 10. Twelve archived overhead frames from the same historical seed-1001 episode, "
         "selected deterministically within successive recorded controller phases. Labels identify "
         "commanded phases, not contact labels inferred from appearance. The final episode evaluator "
         "reports handoff_complete and B_retains; per-frame contact certification is not recorded. "
         "The 2 Hz, 256×256 source limits visibility of dual contact and the instant of transfer. "
         "No missing contact state is invented. This illustration is distinct from readiness and "
         "dwell statistical populations and from the corrected learned-gate studies."),
        ("fig11_recovery_sequence", "Figure 11 | Deterministic placement recovery", recovery, 3,
         "Figure 11. Twelve archived frames from the first successful recovery-bearing episode in "
         "the frozen historical demonstration order, seed 1001. At 96.3 s the recorded RGB verification "
         "detects spoon_outside_goal and selects arm_B_direct_table_regrasp, attempt 1 of a maximum "
         "2. Correction is followed by visual reverification and recovery_succeeded at 109.8 s, "
         "then fork manipulation and independently scored final success. Panel c precedes the "
         "verification event; panel d is the first saved observation after its trigger. The exact "
         "event instant is not rendered as an invented image. This historical registry implementation "
         "is descriptive, not an additional recovery experiment or evidence of learned recovery.")]
    reports = []
    for name, title, spec, cols, caption in specs:
        panels = [video_panel(phase_at(obs, phase, fraction), frames, chr(97+i), label, manifest)
                  for i, (phase, fraction, label) in enumerate(spec)]
        assert len({p["frame_index"] for p in panels}) == len(panels)
        assert len({p["rgb_sha256"] for p in panels}) == len(panels)
        extra = {"selection_rule": SELECTION, "phase_selection": [
            {"phase": p, "fraction": f, "rule": "floor(fraction × (number of recorded observations in phase − 1))"}
            for p, f, _ in spec], "source_archive": files,
            "episode_terminal_evaluation": summary["evaluation"],
            "recovery_events": [e for e in events if e["type"] in {"failure_detected", "recovery_selected", "recovery_succeeded"}],
            "source_video_metadata": metadata,
            "limitations": ["Historical executor revision differs from final A/B frozen controller.",
                            "No learned gate/checkpoint in this illustration.",
                            "256×256 overhead image at 2 Hz; no per-frame privileged contact predicates."]}
        grid(name, title, "Historical seed 1001 • real saved overhead frames • deterministic executor", panels, cols, caption, extra)
        reports.append({"name": name, "frames": len(panels), "caption": caption})

    combined_path = ROOT / "artifacts/research/reviewer_useful_veto_recovery_v1/combined_manifest.json"
    combined = read(combined_path)
    records = [r for r in combined["records"] if r["seed"] == 11001 and r["boundary"] == 3]
    assert len(records) == 2
    sham = next(r for r in records if r["assignment"] == "equal_duration_sham")
    disturbed = next(r for r in records if r["assignment"] == "physical_disturbance")
    inference = []
    for model_seed in [42, 123, 2026, 3407, 7777]:
        prediction_path = ROOT / f"artifacts/research/reviewer_useful_veto_recovery_v1/inference/vla_{model_seed}.json"
        predictions = read(prediction_path)
        selected = {r["annotation_id"]: predictions["records"][r["annotation_id"]] for r in records}
        assert all(p["accepted"] is True for p in selected.values())
        inference.append({"path": rel(prediction_path), "sha256": sha(prediction_path),
                          "checkpoint": predictions["checkpoint"], "records": selected})
    assert sham["generation"]["camera_monitor"]["accepted"] is True
    assert disturbed["generation"]["camera_monitor"]["accepted"] is False
    panels = []
    for index, (record, source, label) in enumerate([
            (sham, True, "Source: valid"),
            (sham, False, "Sham: valid"),
            (disturbed, False, "Disturbance: invalid")]):
        image = record["source_native_rgb" if source else "native_rgb"]
        path = ROOT / image["path"]
        assert sha(path) == image["sha256"]
        state = record["source_state" if source else "state_at_authorization"]
        physical = record["source_predicates"] if source else record["generation"]["after"]
        panels.append({"panel_label": chr(97+index), "caption": label,
                       "source_experiment": "Experiment A useful-veto intervention",
                       "seed": 11001, "episode_id": "source_11001_boundary_3",
                       "annotation_id": record["annotation_id"], "frame_index": None,
                       "frame_index_availability": "standalone archived boundary image; no video index",
                       "control_step": state["control_step"], "simulation_time": state["time"],
                       "symbolic_phase": "pre-retrieval B3", "completed_ids": state["completed_steps"],
                       "physical_state": physical, "source_file": image["path"],
                       "sha256": image["sha256"], "rgb_sha256": image["pixel_sha256"],
                       "decoded_frame_file": image["path"], "dimensions_pixels": image["dimensions"],
                       "authorization_contract": record["authorization_contract"],
                       "image_operation": "none; original PNG unchanged"})
    caption = ("Figure 12. Three real boundary images from the first original Experiment-A source seed, "
               "11001, at B3. Panel a is the common pre-intervention valid state; panels b and c are "
               "parallel equal-duration branches, not sequential states of one branch. The sham "
               "retains drawer validity, whereas disturbance removes the drawer-open prerequisite "
               "while completed symbolic IDs remain [1,7,2]. All five learned gates accept both "
               "observed authorization states. The deterministic B3 drawer monitor accepts the sham "
               "and rejects the disturbed state. Physical status derives from archived predicates, "
               "not visual annotation; one example does not supply the population denominator. "
               "Only saved before/after images are available; no motion between them is fabricated.")
    grid("fig12_invalid_state", "Figure 12 | Progress history versus physical validity",
         "Experiment A • seed 11001 • common source branches to sham or disturbance", panels, 3, caption,
         {"selection_rule": "First original source seed (11001); boundary B3, both frozen assignments.",
          "source_manifest": {"path": rel(combined_path), "sha256": sha(combined_path)},
          "learned_gate_predictions": inference,
          "deterministic_drawer_monitor": {r["assignment"]: r["generation"]["camera_monitor"] for r in records},
          "branch_relationship": "a→b and a→c; b→c is NOT a temporal transition",
          "limitations": ["Three saved boundary images, not a continuous intervention movie.",
                          "No exact image-series index stored; explicit null retained."]})
    reports.append({"name": "fig12_invalid_state", "frames": 3, "caption": caption})
    write_json(REV / "frame_inventory_v05.json", {
        "status": "REAL_ARCHIVED_FRAMES_AVAILABLE", "no_experiment_or_simulator_execution": True,
        "selection_rule": SELECTION, "source_archive": files, "figures": reports,
        "historical_controller_sha256": manifest["sources_sha256"]["src/mise/full_task.py"],
        "source_video_frame_count": len(frames), "nominal_frames": 16, "handoff_frames": 12,
        "recovery_frames": 12, "invalid_state_frames": 3,
        "gaps": ["Final clean/VLA study has boundary-only pictures; expanded moving sequences use a separately disclosed historical deterministic recording.",
                 "No per-frame physical contact labels in historical video; command labels do not certify dual contact/retention.",
                 "Source 256×256 and 2 Hz limit fine-grasp interpretation."]})
    text = ["# v0.5 archived frame inventory and selection audit", "",
            "No experiment, model, simulator, or new scene rendering was executed. Existing videos were decoded only.", "",
            SELECTION, "",
            "The original manifest, run, summary, trace and top-camera video have been copied byte-for-byte into `frame_sources/seed1001_run119f0c7b9331/`. Every copy is SHA-256 checked against its source and (except the manifest itself) the original manifest. The canonical public ten-seed manifest independently binds the selected video hash. Historical full-task controller SHA-256: `" + manifest["sources_sha256"]["src/mise/full_task.py"] + "`.", "",
            "| Figure | Saved frames | Resolution | Status |", "|---|---:|---|---|"]
    text += [f"| {r['name']} | {r['frames']} | 256 × 256 | Available; provenance complete |" for r in reports]
    text += ["", "## Scientific and visibility boundaries", "",
             "The 16-frame nominal grid is a nominal-condition episode with one deterministic recovery, not a recovery-free demonstration. Every selected frame has a distinct index and distinct decoded pixels within its own grid. Figure 10 expands the handoff interval; Figure 11 expands recovery. Intentional reuse between a full-episode overview and its micro-sequences is disclosed and does not add observations to any quantitative study.", "",
             "Frames come from the original video, not the interpolated/accelerated compact demonstration. Phase events determine selection; no aesthetic ranking is used. All frames are uncropped and uniformly scaled. Original low resolution and camera clipping are retained. Labels indicate commanded phases, not inferred contacts. Per-frame privileged physical state is unavailable and is explicitly null in provenance. The terminal independent evaluator confirms episode success; this does not certify every selected intermediate image.", "",
             "Experiment A Figure 12 uses the first original source seed 11001 and a common B3 source with two parallel branches. Three images are available, not an 8–12-frame intervention movie. Its exact physical predicates and control steps are archived. The historical full-motion sequences must not be described as final Experiment A/B or corrected VLA-run frames.", "",
             "## Captions for manuscript integration", ""]
    for r in reports:
        text += [r["caption"], "", f"![{r['caption']}](../figures/v05/{r['name']}.png)", ""]
    (REV / "FRAME_INVENTORY_AND_GAPS.md").write_text("\n".join(text) + "\n")
    print(json.dumps({"status": "BUILT_REAL_FRAME_GRIDS", "figures": reports}, indent=2))


if __name__ == "__main__":
    main()
