#!/usr/bin/env python3
"""Publish ten frozen labeled holdout JPEGs. No model, simulator or relabeling."""
from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import textwrap
from zipfile import ZipFile

from PIL import Image
import matplotlib.pyplot as plt
import numpy as np

from build_frame_grids_v05 import ROOT, OUT, REV, BASE, sha, rel, write_json


def main():
    records_path = ROOT / "data/vla_planner_fresh_holdout_v1/records.jsonl"
    assert sha(records_path) == "7eae270a74a9a2accd1bab4c9f6c0be02cc812ef19fdac6cdd293652039fd1d5"
    records = [json.loads(line) for line in records_path.read_text().splitlines()]
    source_rows = sorted([r for r in records if r["seed"] == 8001 and r["kind"] == "full_task"], key=lambda r:r["frame"])
    pairs = [(a,b) for a,b in zip(source_rows, source_rows[1:]) if a["source_phase"] != b["source_phase"]]
    assert len(pairs) == 5
    assert [(a["source_phase"],b["source_phase"]) for a,b in pairs] == [(1,2),(2,3),(3,4),(4,5),(5,6)]
    assert [(a["frame"],b["frame"]) for a,b in pairs] == [(200,210),(390,400),(670,680),(830,840),(1080,1090)]
    episode_path = ROOT / "data/full_task_vla_fresh_holdout_v1/episodes/test-8001.json"
    episode = json.loads(episode_path.read_text())
    assert episode["seed"] == 8001 and episode["success"] is True
    archived_episode = REV / "frame_sources/fresh_seed8001_episode_metadata.json"
    if archived_episode.exists():
        assert sha(archived_episode) == sha(episode_path)
    else:
        shutil.copyfile(episode_path, archived_episode)
    assert sha(archived_episode) == sha(episode_path)
    npz_path = episode_path.with_suffix(".npz")
    metadata_audit_path = ROOT / "artifacts/research/useful_veto_seed_metadata_supplement.json"
    metadata_audit = json.loads(metadata_audit_path.read_text())
    def source_entry(value):
        if isinstance(value, dict):
            if value.get("path") == rel(npz_path) and "member_inventory" in value:
                return value
            for child in value.values():
                found = source_entry(child)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for child in value:
                found = source_entry(child)
                if found is not None:
                    return found
        return None
    frozen_entry = source_entry(metadata_audit)
    assert frozen_entry is not None
    assert frozen_entry["companion_manifests"][0]["sha256"] == sha(archived_episode)
    member_archive = REV / "frame_sources/fresh_seed8001_metadata"
    member_archive.mkdir(parents=True, exist_ok=True)
    arrays, members = {}, []
    npz_digest = sha(npz_path)
    with ZipFile(npz_path) as archive:
        for name in ["observation.timestamp.npy", "observation_action_indices.npy", "task.step_id.npy", "task.phase.npy"]:
            frozen_member = next(r for r in frozen_entry["member_inventory"] if r["name"] == name)
            info = archive.getinfo(name)
            assert info.CRC == frozen_member["crc32"] and info.file_size == frozen_member["uncompressed_bytes"]
            assert info.compress_size == frozen_member["compressed_bytes"]
            data = archive.read(name)  # ZIP reader also checks member CRC.
            target = member_archive / name
            if target.exists():
                assert target.read_bytes() == data
            else:
                target.write_bytes(data)
            arrays[name] = np.load(io.BytesIO(data), allow_pickle=False)
            members.append({"member":name,"archived_path":rel(target),"sha256":sha(target),
                            "frozen_crc32":info.CRC,"bytes":len(data),"operation":"byte-identical ZIP member extraction; no array rewriting"})
    assert sha(npz_path) == npz_digest
    panels = []
    fig = plt.figure(figsize=(7.1, 9.1), facecolor="white")
    fig.text(.02,.985,"Figure S3 | What an active-phase label means",fontsize=12,weight="bold",va="top",color="#212529")
    fig.text(.02,.950,"Fresh held-out source 8001 • last / first retained sample at each label change",fontsize=8.5,va="top",color="#495057")
    fig.text(.02,.925,"Actual full-task targets and catalog commands; not runtime predictions or physical certificates",fontsize=8.3,va="top",color="#495057")
    for row, pair in enumerate(pairs):
        y = .737 - row*.176
        for col, record in enumerate(pair):
            index = row*2+col
            path = records_path.parent / record["image"]
            im = Image.open(path)
            assert record["label"] == record["source_phase"]
            frame = record["frame"]
            assert int(arrays["task.step_id.npy"][frame]) == record["source_phase"]
            x = .02 + col*.5
            ax = fig.add_axes([x,y,.22,.17165])
            ax.imshow(im, interpolation="none")
            ax.set_axis_off()
            text_x = x+.235
            title = f"({chr(97+index)}) Target {record['label']}"
            fig.text(text_x,y+.166,title,fontsize=10,weight="bold",va="top",color="#0B5C46")
            fig.text(text_x,y+.140,f"frame {record['frame']}\nsource phase {record['source_phase']}",fontsize=8.5,va="top",linespacing=1.35)
            fig.text(text_x,y+.093,"Exact command:",fontsize=8.5,va="top",color="#495057")
            command = "\n".join(textwrap.wrap(record["command"],width=20))
            fig.text(text_x,y+.070,command,fontsize=8.5,va="top",linespacing=1.3,color="#2B3FA8")
            panels.append({"panel_label":chr(97+index),"source_experiment":"fresh trajectory holdout; labeled illustration only",
                           "seed":8001,"episode_id":"test-8001","frame_index":record["frame"],
                           "frame_index_definition":"recorded-observation index; not video index, control step or gate-call index",
                           "control_step":int(arrays["observation_action_indices.npy"][frame]),
                           "control_step_definition":"recorded zero-based observation_action_indices value in original source NPZ",
                           "simulation_time":float(arrays["observation.timestamp.npy"][frame]),
                           "simulation_time_definition":"recorded elapsed simulation seconds since collector origin; NOT absolute simulator time",
                           "completed_ids":None,
                           "unavailable_fields_reason":"per-image completed-ID list and independent physical predicates are not saved in source records/arrays; not inferred",
                           "symbolic_phase":record["source_phase"],
                           "recorded_motion_phase":str(arrays["task.phase.npy"][frame]),"physical_state":None,
                           "physical_state_definition":"no per-image independent physical-validity label in this classifier dataset",
                           "supervised_target":record["label"],"exact_command":record["command"],
                           "kind":record["kind"],"split":record["split"],"source_record":record,
                           "source_file":rel(path),"sha256":sha(path),
                           "rgb_sha256":hashlib.sha256(im.convert("RGB").tobytes()).hexdigest(),
                           "dimensions_pixels":list(im.size),"image_operation":"none; original JPEG decoded for display, no crop or enhancement"})
    caption = ("Figure S3. Ten original labeled JPEGs from source 8001, the first registered fresh-holdout "
               "seed, show the last and first retained observations around each sampled active-phase change. "
               "Each pair is one row; frame is the recorded-observation index. Exact full_task catalog "
               "commands and targets are copied from records.jsonl; they are not replaced with canonical "
               "runtime text. These success-conditioned held-out images illustrate the training target "
               "construction, not newly used training examples or runtime predictions. Controller advancement "
               "updates the active ID before observing and applying the next action, and retained observations "
               "are ten indices apart. Adjacent targets can therefore accompany visually similar states. "
               "Labels do not certify physical completion, prerequisites or contact retention. Provenance "
               "includes exact recorded elapsed simulation times, action indices and motion phases from "
               "the original source arrays. Per-image completed-ID lists and independent physical predicates "
               "are unavailable and remain null; episode metadata separately records successful completion.")
    stem = "figs03_labeled_transitions"
    for ext in ["svg","pdf","png"]:
        metadata={"Date":None} if ext=="svg" else {"CreationDate":None,"ModDate":None} if ext=="pdf" else {}
        fig.savefig(OUT/f"{stem}.{ext}",facecolor="white",metadata=metadata,**({"dpi":300} if ext=="png" else {}))
    plt.close(fig)
    write_json(OUT/f"{stem}.provenance.json",{
        "asset":stem,"frozen_research_head":BASE,"caption":caption,"panel_count":10,
        "unique_frames_within_figure":len({p["rgb_sha256"] for p in panels}),"panels":panels,
        "selection_rule":"First registered fresh-holdout source seed (8001); last/first full_task record across each of five successive active-ID changes, in frame order.",
        "records_source":{"path":rel(records_path),"sha256":sha(records_path)},
        "episode_metadata":{"original_path":rel(episode_path),"archived_path":rel(archived_episode),"sha256":sha(archived_episode),"content":episode},
        "source_metadata_arrays":{"source_npz":rel(npz_path),"current_source_sha256":npz_digest,
                                  "frozen_central_directory_audit":{"path":rel(metadata_audit_path),"sha256":sha(metadata_audit_path)},
                                  "binding":"Selected members match CRC32 and compressed/uncompressed lengths in frozen audit. SHA-256 of extracted members archived for this publication; no historical executed-source attestation is inferred.",
                                  "members":members,"dense_images_actions_or_models_loaded":False},
        "source_image_modifications":False,"new_labels_or_predictions":False,
        "layout":{"width_mm":180.34,"height_mm":231.14,"image_width_mm":39.67,"panel_title_font_pt":10,"body_font_pt":8.5,"subtitle_font_pt":8.3}})
    (OUT/f"{stem}.caption.md").write_text(caption+"\n")
    inventory_path = REV / "frame_inventory_v05.json"
    inventory = json.loads(inventory_path.read_text())
    inventory["figures"] = [r for r in inventory["figures"] if r["name"] != stem]
    inventory["figures"].append({"name":stem,"frames":10,"caption":caption,"placement":"supplement"})
    inventory.update({"supervised_transition_frames":10,"frame_grid_count":5,
                      "main_frame_grid_count":4,"supplement_frame_grid_count":1})
    write_json(inventory_path,inventory)
    print(json.dumps({"status":"BUILT_ACTUAL_LABELED_TRANSITIONS","asset":stem,"frames":10,"source_seed":8001,"caption":caption},indent=2))


if __name__=="__main__":
    main()
