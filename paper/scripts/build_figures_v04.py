#!/usr/bin/env python3
"""Reflow frozen publication evidence into physically sized SVG/PNG plates.

No old generator is imported or executed. No model, simulator, inference, or
experiment code is imported. All scientific inputs must match BASE byte for
byte. Only previously nonexistent-at-BASE v0.4 publication paths are writable.
Run from any directory with Python, numpy, matplotlib and Pillow installed.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
from matplotlib.text import Text
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BASE = "bbb4d8803c431d1048e3f014aab701ea78c98f79"
OUT = ROOT / "paper/figures/v0.4"
AUDIT = ROOT / "paper/figure-layout-audit-v0.4.json"
SCRIPT = Path(__file__).resolve()
SEEDS = [42, 123, 2026, 3407, 7777]
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#8A6500"]
BLUE, ORANGE, GREEN, GRAY = COLORS[0], COLORS[1], COLORS[2], "#606A73"
FIXED = "artifacts/research/vla_five_seed_reproducibility.json"
FRESH = "artifacts/research/vla_fresh_holdout_five_seed.json"
OOD = "artifacts/research/vla_ood_five_seed.json"
OLD = "paper/figures/v0.2/"
P4 = "artifacts/research/vla_closed_loop_50"
P5 = "artifacts/research/vla_closed_loop_contrast"
GDIR = "artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026"
DEPENDENCE = ("Five training seeds share their evaluation examples. Three commands per image and frames "
              "within a trajectory are dependent; model sample SD is descriptive, not a confidence interval. "
              "No frame/model pooling is used for inferential uncertainty.")
_bytes = {}
_json = {}
ASSETS = []


def digest(value):
    return hashlib.sha256(value).hexdigest()


def frozen(path):
    if path not in _bytes:
        actual = (ROOT / path).read_bytes()
        committed = subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=ROOT,
                                   check=True, capture_output=True).stdout
        if actual != committed:
            raise ValueError(f"Scientific input differs from frozen tree: {path}")
        _bytes[path] = actual
    return _bytes[path]


def read(path):
    if path not in _json:
        _json[path] = json.loads(frozen(path))
    return _json[path]


def source(path, fields, unit, transforms=None):
    return {"path": path, "sha256": digest(frozen(path)),
            "fields": fields if isinstance(fields, list) else [fields],
            "sample_units": unit, "transformations": transforms or []}


def writable(path):
    rel = path.relative_to(ROOT).as_posix()
    if not (rel.startswith("paper/figures/v0.4/") or path == AUDIT):
        raise ValueError(f"Out-of-scope output: {path}")
    existed = subprocess.run(["git", "cat-file", "-e", f"{BASE}:{rel}"], cwd=ROOT,
                             capture_output=True).returncode == 0
    if existed:
        raise ValueError(f"Refusing to alter frozen publication artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)


def dump(path, data):
    writable(path)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")


def configure():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5,
        "axes.titlesize": 9, "axes.labelsize": 8.5, "xtick.labelsize": 8,
        "ytick.labelsize": 8, "legend.fontsize": 8, "figure.titlesize": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": .65, "lines.linewidth": 1.2, "grid.linewidth": .4,
        "savefig.facecolor": "white", "svg.fonttype": "none",
        "svg.hashsalt": "mise-publication-v04", "axes.formatter.useoffset": False})


def canvas(width, height):
    return plt.figure(figsize=(width / 25.4, height / 25.4), dpi=150)


def title(ax, letter, value):
    ax.set_title(f"{letter}  {value}", loc="left", fontweight="bold", pad=6)


def percent(ax, ylabel="Success (%)"):
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=.25)
    ax.set_axisbelow(True)


def rates(ax, rows, labels, color=BLUE):
    y = np.array([r["rate"] for r in rows]) * 100
    lo = np.array([r["wilson95"][0] for r in rows]) * 100
    hi = np.array([r["wilson95"][1] for r in rows]) * 100
    errors = np.array([y-lo, hi-y])
    assert errors.min() >= -1e-10
    ax.errorbar(range(len(rows)), y, yerr=np.maximum(errors, 0), fmt="o", capsize=3,
                color=color, lw=1.1, markersize=4)
    ax.set_xticks(range(len(rows)), labels)
    ax.set_xlim(-.5, len(rows)-.5)
    percent(ax)


def matrix_labels(ax, array, cmap="Blues", fmt="d", vmin=0, vmax=None):
    image = ax.imshow(array, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto", interpolation="nearest")
    maximum = np.max(array) if vmax is None else vmax
    for row in range(array.shape[0]):
        for col in range(array.shape[1]):
            val = array[row, col]
            ax.text(col, row, format(val, fmt), ha="center", va="center", fontsize=8,
                    color="white" if val > maximum*.55 else "#202A32")
    return image


def transform_matrix(text):
    result = np.eye(3)
    for op, args in re.findall(r"(matrix|translate|scale|rotate)\s*\(([^)]*)\)", text or ""):
        a = [float(v) for v in re.findall(r"[-+]?(?:\d*\.)?\d+(?:[eE][-+]?\d+)?", args)]
        t = np.eye(3)
        if op == "matrix":
            t = np.array([[a[0], a[2], a[4]], [a[1], a[3], a[5]], [0, 0, 1.]])
        elif op == "translate":
            t[:2, 2] = [a[0], a[1] if len(a)>1 else 0]
        elif op == "scale":
            t[0, 0], t[1, 1] = a[0], a[1] if len(a)>1 else a[0]
        else:
            theta = np.deg2rad(a[0]); c, s = np.cos(theta), np.sin(theta)
            t[:2, :2] = [[c, -s], [s, c]]
        result = result @ t
    return result


def measure_svg(path, target_width):
    root = ET.fromstring(path.read_bytes())
    assert root.attrib["width"].endswith("pt") and root.attrib["height"].endswith("pt")
    width_pt = float(root.attrib["width"][:-2]); height_pt = float(root.attrib["height"][:-2])
    box = [float(x) for x in root.attrib["viewBox"].split()]
    scale = target_width / 25.4 * 72 / box[2]
    measurements = []
    def walk(node, parent=np.eye(3), inherited=None):
        matrix = parent @ transform_matrix(node.attrib.get("transform", ""))
        style = node.attrib.get("style", "")
        size = re.search(r"font-size:\s*([\d.]+)(?:px|pt)", style)
        if size is None:
            size = re.search(r"font:\s*(?:[^;]*?\s)?([\d.]+)(?:px|pt)(?:\s|/)", style)
        local = float(size.group(1)) if size else inherited
        if node.tag.rsplit("}",1)[-1] in {"text", "tspan"} and node.text and node.text.strip():
            if local is None:
                raise ValueError(f"Unknown SVG text size: {node.attrib}")
            effective = local * float(np.linalg.norm(matrix[:2, 1])) * scale
            measurements.append({"text": node.text, "source_font_size": local,
                                 "effective_font_pt": effective})
        for child in node:
            walk(child, matrix, local)
    walk(root)
    assert measurements
    minimum = min(r["effective_font_pt"] for r in measurements)
    assert minimum >= 8 - 1e-6, (path.name, minimum)
    assert abs(width_pt / 72 * 25.4 - target_width) < 1e-5
    assert height_pt / 72 * 25.4 <= 240
    return {"svg_width_pt": width_pt, "svg_height_pt": height_pt,
        "canvas_width_mm": width_pt/72*25.4, "canvas_height_mm": height_pt/72*25.4,
        "intended_width_mm": target_width, "minimum_effective_font_pt": minimum,
        "median_effective_font_pt": float(np.median([r["effective_font_pt"] for r in measurements])),
        "maximum_effective_font_pt": max(r["effective_font_pt"] for r in measurements),
        "text_elements": len(measurements), "all_text_at_least_8pt": True,
        "minimum_font_text_examples": [r["text"] for r in measurements if abs(r["effective_font_pt"]-minimum)<1e-6][:16],
        "counterfactual_at_90mm_minimum_pt": minimum*90/target_width,
        "approved_placement_widths_mm": [target_width],
        "measurement_method": "Recursive SVG transform matrices; norm of transformed font-height vector, then viewBox-to-physical-width scaling. No tight bounding-box export."}


def save(fig, name, width, family, disposition, caption, sources, panels, limits=None, data=None):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = fig.bbox
    clipped = []
    hidden_axis_text = {id(t) for ax in fig.axes if not ax.axison
                        for t in ax.get_xticklabels() + ax.get_yticklabels()}
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text().strip() or id(text) in hidden_axis_text:
            continue
        box = text.get_window_extent(renderer)
        if box.x0 < -.8 or box.y0 < -.8 or box.x1 > bounds.x1+.8 or box.y1 > bounds.y1+.8:
            clipped.append(text.get_text())
    if clipped:
        raise ValueError(f"Text outside canvas in {name}: {clipped}")
    output_hashes = {}
    for ext in ("svg", "png"):
        path = OUT / f"{name}.{ext}"; writable(path)
        metadata = {"Date": None, "Creator": "MISE frozen publication layout v0.4"} if ext == "svg" else {"Software": "MISE publication layout v0.4"}
        fig.savefig(path, format=ext, dpi=240, metadata=metadata)
        if ext == "svg":
            # Publication-only whitespace hygiene, before any output digest.
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
        output_hashes[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    plt.close(fig)
    measurement = measure_svg(OUT / f"{name}.svg", width)
    record = {"schema": "mise.publication.figure-provenance.v0.4", "asset": name,
        "family": family, "disposition": disposition, "frozen_research_head": BASE,
        "caption": caption, "sources": sources, "panels": panels,
        "limits": limits or [], "new_experiments": False, "old_generators_executed": False,
        "scientific_image_operations": "None: saved arrays displayed in full, without enhancement, cropping, or recoloring. Display scaling only.",
        "statistics": "Descriptive extraction of frozen values; saved Wilson intervals where indicated. No new inferential tests.",
        "generator": {"path": SCRIPT.relative_to(ROOT).as_posix(), "sha256": digest(SCRIPT.read_bytes())},
        "software": {"python": platform.python_version(), "numpy": np.__version__, "matplotlib": matplotlib.__version__},
        "layout": measurement, "outputs": output_hashes}
    if data is not None:
        record["extracted_plot_data"] = data
    manifest_path = OUT / f"{name}.provenance.json"
    dump(manifest_path, record)
    ASSETS.append({"asset": name, "family": family, "disposition": disposition,
        "caption": caption, "layout": measurement, "outputs": output_hashes,
        "provenance": {"path": manifest_path.relative_to(ROOT).as_posix(), "sha256": digest(manifest_path.read_bytes())}})
    print(f"{name}: {width:g} mm, minimum {measurement['minimum_effective_font_pt']:.2f} pt", flush=True)


def figure_a():
    path = OLD + "figure-a-recovery.data.json"; d = read(path)
    src = [source(path, ["recovery.variants", "robustness.rows"], "matched full-task episode within each separately sampled study"), source(OLD+"figure-a-recovery.provenance.json",["sources","statistics"],"frozen upstream extraction lineage")]
    variants = {r["variant"]: r for r in d["recovery"]["variants"]}
    normal = [r for r in d["robustness"]["rows"] if r["variant"] == "normal_rgb"]
    fallback = [r for r in d["robustness"]["rows"] if r["variant"] != "normal_rgb"]
    assert [r["successes"] for r in normal] == [91, 62, 31, 12]
    fig = canvas(180, 85); gs = fig.add_gridspec(1,2,left=.09,right=.98,bottom=.23,top=.83,wspace=.4)
    ax = fig.add_subplot(gs[0]); rates(ax,[variants[x] for x in ["none","blind_retry","adaptive"]],["No recovery","Blind retry","Adaptive"])
    title(ax,"a","Nominal scenes (100 matched seeds)")
    ax = fig.add_subplot(gs[1]); rates(ax,normal,["1","2","3","4"])
    ax.plot(range(4),[r["rate"]*100 for r in fallback],"s",mfc="none",mec=ORANGE,ms=7,label="Privileged fallback")
    ax.set_xlabel("Severity level (separate 100-seed block)"); title(ax,"b","Shifted scenes: RGB-only execution")
    ax.legend(loc="upper right",frameon=False)
    caption = ("Figure A. Recovery and shifted-scene success. (a) Marginal full-task success with saved 95% Wilson intervals on 100 matched nominal seeds (2001–2100); paired gains/losses and tests are in Table 2. (b) Each severity uses the same 100 seeds (3001–3100), a different block from (a). Filled circles show normal RGB execution and open squares the privileged-fallback diagnostic; their rates coincide. The diagnostic is not a deployable perception result. Severity levels are discrete scene-randomization regimes, not an interpolated physical scale. Both success axes start at zero; intervals describe environment episodes, not control steps.")
    save(fig,"figure-a-recovery",180,"A","main",caption,src,{"a":"recovery.variants[none,blind_retry,adaptive].{rate,wilson95}","b":"robustness.rows[*].{severity,variant,rate,wilson95}"})
    fig = canvas(180,135); gs=fig.add_gridspec(2,1,left=.22,right=.97,bottom=.21,top=.93,hspace=.85,height_ratios=[1,1.3])
    ax=fig.add_subplot(gs[0]); rates(ax,[variants[k] for k in ["direct_only","cautious_only","adaptive"]],["Direct only","Cautious only","Adaptive"]); title(ax,"a","Recovery-mode registry (100 matched seeds)")
    keys=["physical_handoff_only","spoon_placement","unreachable_grasp","rgb_visibility","fork_correction_exhausted","forbidden_collision","fork_placement_and_handoff"]
    counts=np.array([[r["exclusive_outcomes"][k] for k in keys] for r in normal])
    ax=fig.add_subplot(gs[1]); matrix_labels(ax,counts,vmax=41)
    ax.set_yticks(range(4),["Severity 1","Severity 2","Severity 3","Severity 4"])
    ax.set_xticks(range(7),["Handoff\nonly","Spoon\nplacement","Unreachable\ngrasp","RGB\nvisibility","Fork retry\nexhausted","Forbidden\ncollision","Fork +\nhandoff"],rotation=35,ha="right")
    title(ax,"b","Exclusive failure counts in normal RGB runs")
    save(fig,"figure-a-s1-recovery-detail",180,"A","supplement", "Supplementary Figure A-S1. (a) Saved marginal success and 95% Wilson intervals for direct-only, cautious-only, and adaptive recovery on the same 100 nominal seeds. (b) Every failed normal-RGB episode is assigned once to the frozen exclusive taxonomy at each severity; a combined fork-placement/handoff category is retained, not split or double-counted. Rows each contain 100 trials including successes omitted from this failure-only display; unknown failures are zero. These mechanisms and regime-specific outcomes are descriptive, not component-level causal effects.",src,{"a":"recovery.variants[direct_only,cautious_only,adaptive]", "b":"robustness.rows[variant=normal_rgb].exclusive_outcomes"}, data={"failure_categories":keys,"failure_counts":counts.tolist()})


def figure_b():
    path=OLD+"figure-b-handoff.data.json"; d=read(path)
    src=[source(path,["selected_handoff_taxonomy","readiness","dwell"],"selected seed-severity case; handoff-reaching episode, study-specific"),source(OLD+"figure-b-handoff.provenance.json",["sources","statistics"],"frozen upstream extraction lineage")]
    fig=canvas(180,105); gs=fig.add_gridspec(1,2,left=.1,right=.98,bottom=.25,top=.85,wspace=.65,width_ratios=[.9,1.1])
    ax=fig.add_subplot(gs[0]); vals=list(d["selected_handoff_taxonomy"]["counts"].values())
    ax.bar(range(3),vals,color=[ORANGE,BLUE,GRAY]); ax.set_xticks(range(3),["No B\nretention","Retained,\nuncertified","No dual\ngrasp"]); ax.set_ylabel("Selected failure cases");ax.set_ylim(0,45)
    for i,n in enumerate(vals): ax.text(i,n+1,str(n),ha="center",fontsize=8)
    title(ax,"a","50 cases / 28 unique seeds")
    ax=fig.add_subplot(gs[1]); pointdata=[]
    for si,s in enumerate(d["readiness"]["studies"]):
        for certified in (True,False):
            values=[p["feature_rad"] for p in s["points"] if p["certified_handoff"]==certified]
            x=si*2+(not certified)
            jitter=np.linspace(-.16,.16,len(values))
            ax.scatter(x+jitter,values,s=9,color=GREEN if certified else ORANGE,alpha=.7,linewidths=0)
            pointdata.append({"study":s["study"],"certified":certified,"values":values})
    ax.axhline(d["readiness"]["threshold"],color=BLUE,ls="--",label="Frozen threshold")
    ax.set_yscale("log"); ax.set_yticks([.0001,.001,.01,.1],["0.0001","0.001","0.01","0.1"]);ax.minorticks_off()
    ax.set_xticks(range(4),["Dev.\ncertified","Dev.\nnot cert.","Confirm.\ncertified","Confirm.\nnot cert."])
    ax.set_ylabel("Final-10 B-gripper SD (rad)");ax.legend(loc="lower left",frameon=False)
    title(ax,"b","Readiness feature (log scale)")
    save(fig,"figure-b1-handoff-readiness",180,"B","supplement","Supplementary Figure B1. (a) Frozen failure taxonomy for 50 selected seed–severity cases from 28 unique seeds; this selected subset is not a failure-rate denominator. (b) Final-10-sample actual B-gripper population SD (ddof=0) for handoff-reaching development (94/100) and fresh confirmation (93/100) episodes, separated by simulator certification. The frozen readiness threshold is 0.003489705660270892 rad (secure at or below threshold). Horizontal jitter separates points only and has no statistical meaning. Logarithmic vertical spacing is explicit; telemetry readiness is not image-only contact verification.",src,{"a":"selected_handoff_taxonomy.counts","b":"readiness.studies[*].points[*].{feature_rad,certified_handoff}; readiness.threshold"},data={"readiness_points":pointdata})
    fig=canvas(180,145); gs=fig.add_gridspec(2,2,left=.12,right=.98,bottom=.14,top=.91,hspace=.85,wspace=.6)
    confirm=d["readiness"]["studies"][1]; c=confirm["confusion"]
    ax=fig.add_subplot(gs[0,0]); matrix_labels(ax,np.array([[c["tp"],c["fn"]],[c["fp"],c["tn"]]]),vmax=56)
    ax.set_xticks([0,1],["Secure","Not secure"]);ax.set_yticks([0,1],["Certified","Not certified"]);ax.set_xlabel("Readiness prediction");title(ax,"a","Confirmation (93 reached)")
    ax=fig.add_subplot(gs[0,1]);rates(ax,[confirm["sensitivity"],confirm["specificity"]],["Sensitivity","Specificity"]);ax.set_ylabel("Rate (%)");title(ax,"b","Saved 95% Wilson intervals")
    ax=fig.add_subplot(gs[1,0]); labels=["Baseline","Always\ndwell","Gated\ndwell"]
    for s,color,shift in zip(d["dwell"]["studies"],[GRAY,BLUE],[-.08,.08]):
        rows=s["variants"];ax.plot(np.arange(3)+shift,[r["certified_handoff"]["rate"]*100 for r in rows],"o-",color=color,label=s["study"].capitalize())
    ax.set_xticks(range(3),labels);percent(ax,"Certified handoff (%)");ax.legend(frameon=False,loc="lower left");title(ax,"c","One-second dwell intervention")
    ax=fig.add_subplot(gs[1,1]); rescue=[];lost=[]
    for s in d["dwell"]["studies"]:
        pc=s["primary_comparison"];rescue.append(pc["transition_counts"][2]);lost.append(pc["transition_counts"][1])
    ax.bar(np.arange(2)-.16,rescue,width=.32,color=GREEN,label="Rescued");ax.bar(np.arange(2)+.16,lost,width=.32,color=ORANGE,label="Lost")
    ax.set_xticks(range(2),["Development\n20 reached","Confirmation\n93 reached"]);ax.set_ylabel("Paired handoff episodes");ax.set_ylim(0,9);ax.legend(frameon=False,ncols=2,loc="upper left");title(ax,"d","Gated dwell vs baseline")
    save(fig,"figure-b2-dwell-confirmation",180,"B","supplement","Supplementary Figure B2. (a,b) Frozen readiness confirmation retains 93 handoff-reaching episodes: rows are true simulator certification and columns predicted readiness; saved Wilson intervals are marginal sensitivity/specificity intervals. (c,d) The separate one-second dwell study includes 20 reached development cases and 93 reached confirmation cases (out of 100 confirmation trials). Lines summarize each study rather than pairing the different study populations. Gated dwell rescued 7 and lost 2 confirmation handoffs; exact two-sided McNemar p=0.1796875. The preregistered confirmatory criterion was not met, so this is not evidence that readiness gating improved handoff success. Detailed endpoints and tests are retained in the frozen research notes experiment-8c-dwell-development.md and experiment-8c-dwell-confirmation.md.",src,{"a,b":"readiness.studies[study=confirmation]","c,d":"dwell.studies[*].{variants,primary_comparison}"})


def model_link(ax, fixed, fresh, metric):
    for i,(a,b) in enumerate(zip(fixed["per_seed"],fresh["per_model_seed"])):
        ax.plot(np.array([0,1])+(i-2)*.025,[a["test"]["frame_command_metrics"][metric]*100,b["frame_command_metrics"][metric]*100],"o-",ms=3,lw=.8,color=COLORS[i],label=str(SEEDS[i]))
    ax.set_xticks([0,1],["Inspected fixed\n4 trajectories","Fresh holdout\n24 trajectories"]);ax.set_xlim(-.2,1.2);ax.grid(axis="y",alpha=.25)


def figure_c():
    fixed,fresh=read(FIXED),read(FRESH)
    src=[source(FIXED,["per_seed[*].{test,causal}","independent_represented_test_trajectories","test_split_previously_inspected"],"five trained models; four previously inspected test trajectories"),source(FRESH,["figure_data.panel_a_accuracy_heatmap","per_model_seed[*].{frame_command_metrics,causal}","trajectory_variation","source_outcomes"],"five models and 24 represented fresh trajectories; 10080 frame-command examples",["proportions multiplied by 100; trajectory means average five models, not five independent environment samples"])]
    heat=fresh["figure_data"]["panel_a_accuracy_heatmap"]; h=np.array(heat["accuracy_rows"])*100
    assert h.shape==(5,24) and 8024 not in heat["source_trajectory_seeds"]
    fig=canvas(180,125);gs=fig.add_gridspec(2,2,left=.12,right=.95,bottom=.14,top=.84,hspace=1.25,wspace=.55,height_ratios=[.8,1])
    ax=fig.add_subplot(gs[0,:]);im=ax.imshow(h,cmap="viridis",vmin=96.8,vmax=98,aspect="auto",interpolation="nearest")
    ax.set_xticks(range(24),heat["source_trajectory_seeds"],rotation=90);ax.set_yticks(range(5),SEEDS);ax.set_ylabel("Model seed")
    title(ax,"a","Fresh trajectory accuracy (%) — narrow scale 96.8–98.0")
    cb=fig.colorbar(im,ax=ax,pad=.02,fraction=.022);cb.set_ticks([96.8,97.4,98]);cb.ax.tick_params(labelsize=8)
    ax=fig.add_subplot(gs[1,0]);model_link(ax,fixed,fresh,"accuracy");ax.set_ylim(96,100.25);ax.set_ylabel("Accuracy (%)");title(ax,"b","Each point is one model")
    ax=fig.add_subplot(gs[1,1]);means=np.sort(h.mean(axis=0));ax.step(means,np.arange(1,25)/24,where="post",color=BLUE)
    ax.set_xlabel("Five-model trajectory mean accuracy (%)");ax.set_ylabel("Fraction of 24 trajectories");ax.set_ylim(0,1.05);ax.set_xlim(96.8,98);ax.set_xticks([96.8,97.4,98]);title(ax,"c","Variation across trajectories")
    fig.legend([Line2D([],[],color=c,marker="o",lw=.8,ms=3) for c in COLORS],[str(s) for s in SEEDS],loc="upper center",bbox_to_anchor=(.58,.995),ncols=5,frameon=False,title="Training seed")
    caption=("Figure C. Frozen five-seed classifier generalization. (a) Each heatmap cell is frame-command accuracy for one trained model on one of 24 represented fresh source trajectories; the restricted color scale is explicitly 96.8–98.0%. (b) Linked points compare the same models on the previously inspected fixed test (4 trajectories, 555 images, 1665 frame-command examples) and fresh holdout (24 trajectories, 3360 images, 10080 examples). Horizontal offsets separate overlapping models only; accuracy remains on a restricted 96–100.25% axis. (c) The empirical CDF uses 24 trajectory means, each averaged over five models, not 120 independent trajectories. Planned source 8024 failed independent task verification and contributed no classifier examples; no failed-source performance is inferred. Model variability and trajectory variability are distinct; exact model summaries are in Table 4. " + DEPENDENCE)
    save(fig,"figure-c-vla-generalization",180,"C","main",caption,src,{"a":"fresh.figure_data.panel_a_accuracy_heatmap","b":"fixed.per_seed[*].test.frame_command_metrics.accuracy; fresh.per_model_seed[*].frame_command_metrics.accuracy","c":"mean across heatmap rows then sorted empirical CDF"},[DEPENDENCE,"No fresh failed-source classifier population."],data={"heatmap_accuracy_percent":h.tolist(),"trajectory_seeds":heat["source_trajectory_seeds"]})
    fig=canvas(180,155);gs=fig.add_gridspec(2,2,left=.12,right=.98,bottom=.16,top=.89,hspace=.85,wspace=.5)
    for i,(key,label) in enumerate([("macro_recall","Macro recall (%)"),("macro_f1","Macro F1 (%)")]):
        ax=fig.add_subplot(gs[0,i]);model_link(ax,fixed,fresh,key);ax.set_ylabel(label);ax.set_ylim(94,100.5);title(ax,chr(97+i),label.replace(" (%)",""))
    keys=[("visual_test",["normal_full_task_accuracy","different_phase_image_accuracy"],["Original\nimage","Different-phase\nimage"]),("language_test",["matching_command_accuracy","blocked_command_accuracy","paired_command_switch_accuracy"],["Matching","Blocked","Paired\nswitch"])]
    for j,(group,metrics,labels) in enumerate(keys):
        ax=fig.add_subplot(gs[1,j]);
        for i,row in enumerate(fresh["per_model_seed"]):
            ax.plot(np.arange(len(metrics))+(i-2)*.035,[row["causal"][group][k]*100 for k in metrics],"o-",color=COLORS[i],lw=.8,ms=3)
        ax.set_xticks(range(len(metrics)),labels);percent(ax,"Original-label agreement (%)" if j==0 else "Diagnostic score (%)")
        title(ax,chr(99+j),"Bounded image swap" if j==0 else "Bounded command checks")
    fig.legend([Line2D([],[],color=c,marker="o",lw=.8,ms=3) for c in COLORS],[str(s) for s in SEEDS],loc="upper center",bbox_to_anchor=(.56,.995),ncols=5,frameon=False,title="Training seed")
    save(fig,"figure-c-s1-modality-detail",180,"C","supplement","Supplementary Figure C-S1. (a,b) Five linked training-seed values on the inspected fixed and fresh populations (restricted macro-metric vertical axes). (c) Fresh full-task-command image-swap diagnostic: scoring retains the original example label after replacement by a different-phase image, so the reduced score is original-label agreement, not accuracy against the replacement image's phase. (d) Matching commands target the source phase, incompatible blocked commands target WAIT, and paired-switch success requires both outputs correct for the same image. These checks are bounded to the recorded templated command/image populations. Model points are horizontally separated for visibility only. These diagnostics do not establish general language grounding, out-of-template planning, or open-ended causal understanding. " + DEPENDENCE,src,{"a,b":"per_model_seed / per_seed frame_command_metrics.{macro_recall,macro_f1}","c":"fresh.per_model_seed[*].causal.visual_test","d":"fresh.per_model_seed[*].causal.language_test"},[DEPENDENCE,"Swap scores retain original labels."])


def condition_values(row, key="accuracy", drop=False):
    return np.array([m["clean_minus_condition"][key] if drop else m["frame_command_metrics"][key] for m in row["per_model_seed"]])*100


def signed_cmap(low, high):
    return LinearSegmentedColormap.from_list("signed_asymmetric",[(0,BLUE),(-low/(high-low),"#F5F5F2"),(1,ORANGE)])


def condition_label(cid):
    for family,short in [("gaussian_blur","Blur"),("gaussian_noise","Noise"),("brightness","Bright."),("contrast","Contrast"),("occlusion","Occl."),("combined","Combined"),("jpeg","JPEG")]:
        if cid.startswith(family+"_"):
            return short+" "+cid.split("_")[-1]
    return cid.replace("language_","Language ").replace("set_","")


def figure_d():
    d=read(OOD); rows={r["condition"]["id"]:r for r in d["conditions"]}
    src=[source(OOD,["conditions[*].{condition,per_model_seed,model_seed_variation}","figure_data.panel_e_class_degradation","figure_data.panel_d_trajectory_accuracy_heatmap"],"same five models × 24 trajectories × 10080 dependent frame-command examples per condition",["all proportions multiplied by 100; signed drop = clean minus condition; model means not pooled samples"]),source("eval/research/vla_ood_protocol.yaml",["visual","language","combined"],"frozen corruption settings, applied at native 256×256 before classifier resize")]
    clean=condition_values(rows["clean"]);severities=["mild","moderate","strong"]
    families=[("brightness","Brightness factor"), ("contrast","Contrast factor"),("gaussian_blur","Blur radius (pixels)"),("gaussian_noise","Noise SD (8-bit levels)"),("jpeg","JPEG quality"),("occlusion","Occlusion area fraction")]
    fig=canvas(180,170);gs=fig.add_gridspec(3,2,left=.12,right=.97,bottom=.1,top=.9,hspace=.8,wspace=.45)
    for j,(family,xlabel) in enumerate(families):
        ax=fig.add_subplot(gs[j//2,j%2]);selected=[rows[f"{family}_{s}"] for s in severities]
        x=[r["condition"]["visual_value"] for r in selected]; y=np.array([condition_values(r) for r in selected])
        for i in range(5):ax.plot(x,y[:,i],"o-",color=COLORS[i],lw=.8,ms=3,alpha=.8)
        ax.plot(x,y.mean(axis=1),"o-",color="black",ms=3,lw=1.4);ax.axhline(clean.mean(),ls="--",color=GRAY,lw=.9)
        ax.set_xticks(x,[str(v) for v in x]);ax.set_xlim(x[0]-(x[-1]-x[0])*.1,x[-1]+(x[-1]-x[0])*.1)
        ax.set_ylim(38,101);ax.set_yticks([40,60,80,100]);ax.set_xlabel(xlabel);ax.set_ylabel("Accuracy (%)")
        title(ax,chr(97+j),family.replace("gaussian_","").capitalize());ax.grid(axis="y",alpha=.25)
    handles=[Line2D([],[],color=c,lw=1,label=str(s)) for s,c in zip(SEEDS,COLORS)]
    handles.extend([Line2D([],[],color="black",label="Model mean"),Line2D([],[],color=GRAY,ls="--",label="Clean mean")])
    fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.54,.997),ncols=4,frameon=False)
    save(fig,"figure-d1-visual-severity",180,"D","supplement","Supplementary Figure D1. Offline visual corruption accuracy for five frozen training seeds, their mean (black), and reused clean mean (dashed). Each native transform's actual settings are shown in increasing-severity order; decreasing factors/quality therefore run right-to-left numerically where appropriate. Brightness and contrast are factors, Gaussian blur is a pixel radius, noise is 8-bit intensity SD, JPEG is quality, and occlusion is a single gray square's nominal area fraction. Transformations precede 128×128 classifier resize. The common accuracy axis is restricted to 38–101%; lines connect only three preregistered levels, not a fitted response. These are offline classifications, not closed-loop success or evidence of general corruption robustness. "+DEPENDENCE,src,{"a–f":"conditions[id=<family>_<severity>].{condition.visual_value,per_model_seed[*].frame_command_metrics.accuracy}"},[DEPENDENCE])
    language=[r for r in d["conditions"] if r["condition"]["family"]=="language"]
    assert len(language)==3
    fig=canvas(180,110);gs=fig.add_gridspec(1,2,left=.11,right=.97,bottom=.36,top=.86,wspace=.55)
    ax=fig.add_subplot(gs[0]);y=np.array([clean]+[condition_values(r) for r in language])
    for i in range(5):ax.plot(range(4),y[:,i],"o-",color=COLORS[i],lw=.8,ms=3)
    ax.plot(range(4),y.mean(axis=1),"o-",color="black",ms=3);ax.set_xticks(range(4),["Clean","Set 1","Set 2","Set 3"]);ax.set_ylabel("Accuracy (%)");ax.set_ylim(55,101);ax.set_yticks([60,80,100]);title(ax,"a","Templated language shifts")
    ax.legend([Line2D([],[],color=c,lw=1) for c in COLORS],[str(s) for s in SEEDS],loc="upper left",bbox_to_anchor=(-.15,-.2),ncols=3,frameon=False,title="Training seed; black = mean")
    ax=fig.add_subplot(gs[1]);
    for family,color,label in [("brightness",BLUE,"Brightness only"),("combined",ORANGE,"Brightness + language set 2")]:
        y=np.array([condition_values(rows[f"{family}_{s}"],drop=True) for s in severities])
        for i in range(5):ax.plot(range(3),y[:,i],color=color,lw=.6,alpha=.28)
        ax.plot(range(3),y.mean(axis=1),"o-",color=color,ms=4,label=label)
    l2=condition_values(language[1],drop=True).mean();ax.axhline(l2,ls="--",color=GRAY,label="Language set 2 only")
    ax.set_xticks(range(3),["Mild","Moderate","Strong"]);ax.set_ylabel("Clean − condition accuracy (pp)");ax.legend(frameon=False,loc="upper left",bbox_to_anchor=(-.02,-.2));title(ax,"b","Matched descriptive losses")
    save(fig,"figure-d2-language-combined",180,"D","supplement","Supplementary Figure D2. (a) Five training-seed accuracies and their mean for the reused clean condition and three fixed paraphrase sets; these sets are categorical, not a continuous language-severity scale. (b) Matched clean-minus-condition accuracy losses: brightness only, the same brightness with language set 2, and language set 2 alone. Fine lines retain per-model variability. Positive values mean worse than clean. Matching does not establish additive or interacting causal mechanisms. All conditions reuse the same 24 represented trajectories; no unseen task or free-form-language success is claimed. "+DEPENDENCE,src,{"a":"conditions[family=language] and clean per_model_seed accuracy","b":"conditions[id=brightness_<severity>,combined_<severity>,language_2].per_model_seed[*].clean_minus_condition.accuracy"},[DEPENDENCE])
    classdata=d["figure_data"]["panel_e_class_degradation"]; ids=classdata["condition_ids"][1:]
    values=np.array(classdata["mean_clean_minus_condition_recall_rows"])[1:].T*100
    assert values.shape==(7,24) and values.min()>=-5 and values.max()<=90
    classes=["WAIT / blocked","Drawer + mug","Plate","Retrieve spoon","Handoff","Spoon right","Fork left"]
    fig=canvas(180,170);gs=fig.add_gridspec(2,1,left=.21,right=.88,bottom=.17,top=.92,hspace=.75)
    for j in range(2):
        ax=fig.add_subplot(gs[j]);im=ax.imshow(values[:,j*12:(j+1)*12],aspect="auto",interpolation="nearest",cmap=signed_cmap(-5,90),vmin=-5,vmax=90)
        ax.set_yticks(range(7),classes);ax.set_xticks(range(12),[condition_label(x) for x in ids[j*12:(j+1)*12]],rotation=55,ha="right");title(ax,chr(97+j),"Class recall loss — conditions "+str(j*12+1)+"–"+str((j+1)*12))
    cb=fig.colorbar(im,cax=fig.add_axes([.91,.31,.022,.48]));cb.set_label("Clean − condition recall (pp)");cb.set_ticks([-5,0,30,60,90])
    save(fig,"figure-d3-class-loss",180,"D","supplement","Supplementary Figure D3. Class-by-corruption mean recall loss across five models; all 24 non-clean conditions are retained in two readable blocks. Positive orange values indicate lost recall and negative blue values improved recall. The explicitly asymmetric scale is −5 to +90 percentage points with neutral zero; neither end clips a plotted value. Class supports per model are 3360, 1008, 912, 1344, 768, 1296, and 1392 frame-command examples for classes 0–6, respectively. These repeated examples are not independent statistical replicates. Bright. abbreviates brightness and Occl. occlusion; combined means brightness plus language set 2. Clean per-record predictions are unavailable, so error-transition or example-level paired tests are not inferred.",src,{"a,b":"figure_data.panel_e_class_degradation.mean_clean_minus_condition_recall_rows[1:] transposed ×100"},[DEPENDENCE,"Asymmetric signed scale; class supports differ."],data={"condition_ids":ids,"class_names":classes,"recall_loss_pp":values.tolist(),"color_limits_pp":[-5,90]})
    td=d["figure_data"]["panel_d_trajectory_accuracy_heatmap"];vals=np.array(td["five_model_mean_clean_minus_condition_rows"])[1:]*100
    assert vals.shape==(24,24) and vals.min()>=-1 and vals.max()<=40
    fig=canvas(180,155);ax=fig.add_axes([.27,.19,.57,.73]);im=ax.imshow(vals,aspect="auto",interpolation="nearest",cmap=signed_cmap(-1,40),vmin=-1,vmax=40)
    ax.set_yticks(range(24),[condition_label(x) for x in td["condition_ids"][1:]]);ax.set_xticks(range(24),td["trajectory_seeds"],rotation=90);ax.set_xlabel("Represented source trajectory (8024 has no examples)")
    title(ax,"","Five-model mean accuracy loss by trajectory")
    cb=fig.colorbar(im,cax=fig.add_axes([.87,.3,.018,.5]));cb.set_label("Clean − condition accuracy (pp)");cb.set_ticks([0,10,20,30,40])
    cb.ax.text(.5,-.08,"Min. −1",ha="center",va="top",transform=cb.ax.transAxes,fontsize=8)
    save(fig,"figure-d4-trajectory-loss",180,"D","supplement","Supplementary Figure D4. Five-model mean clean-minus-condition accuracy for every represented fresh trajectory under every non-clean offline condition. Source 8024 is not a missing heatmap measurement: it failed full-task verification and yielded no classifier examples. The signed color range is explicitly asymmetric (−1 to +40 percentage points), neutral at zero, and contains all values without clipping. Columns are 24 environment trajectories, rows reuse those trajectories, and five models are averaged within each cell; these 576 cells are not independent replicates. Corruption-family abbreviations match Supplementary Figure D3.",src,{"matrix":"figure_data.panel_d_trajectory_accuracy_heatmap.five_model_mean_clean_minus_condition_rows[1:] ×100"},[DEPENDENCE,"Asymmetric signed scale."],data={"condition_ids":td["condition_ids"][1:],"trajectory_seeds":td["trajectory_seeds"],"accuracy_loss_pp":vals.tolist(),"color_limits_pp":[-1,40]})


def figure_e():
    path=OLD+"figure-e-clean-closed-loop.provenance.json"; p=read(path);d=p["extracted_plot_data"]
    src=[source(path,"extracted_plot_data", "50 matched environment seeds × seven variants; five separately trained models",["paired cells counted directly from saved seed-by-variant outcome matrix"])]
    matrix=np.array(d["seed_by_variant_success"]);assert matrix.shape==(50,7) and np.all(matrix==matrix[:,0,None]) and matrix[:,0].sum()==47
    routes=np.array(d["phase_route_matrix_0eligible_1completed"]);assert np.all(routes==[0,1,1,1,0,1])
    fig=canvas(90,130);gs=fig.add_gridspec(2,1,left=.26,right=.94,bottom=.16,top=.87,hspace=1.1,height_ratios=[1.25,.7])
    ax=fig.add_subplot(gs[0]);matrix_labels(ax,np.array([[47,0],[0,3]]),vmax=47)
    ax.set_xticks([0,1],["Success","Failure"]);ax.set_yticks([0,1],["Success","Failure"]);ax.set_xlabel("Control outcome");ax.set_ylabel("Learned-gate outcome");title(ax,"a","Same 50 paired outcomes")
    ax=fig.add_subplot(gs[1]);ax.imshow(routes[:1],aspect="auto",cmap=ListedColormap([BLUE,GREEN]),vmin=0,vmax=1)
    for i,v in enumerate(routes[0]):ax.text(i,0,"E" if v==0 else "C",ha="center",va="center",color="white",fontsize=9)
    ax.set_xticks(range(6),range(1,7));ax.set_yticks([]);ax.set_xlabel("Eligible phase (all five models)");title(ax,"b","Common authorization route")
    fig.text(.51,.025,"E: eligible phase    C: latest completed",ha="center",fontsize=8)
    save(fig,"figure-e-clean-closed-loop",90,"E","main","Figure E. Clean closed-loop comparison on 50 matched environment seeds (9001–9050). (a) The displayed 2×2 table is common to each of the ten learned-model versus control comparisons: 47 joint successes, 3 joint physical failures, and no discordance. Controls are ungated and the structural expected-phase gate (artifact label oracle, not a privileged-perception or physical oracle); five learned checkpoints share this same environment block. The 50 environments are not 250 or 350 independent trials, and zero discordance does not establish equivalence. (b) Every learned model followed the same six-boundary authorization pattern: E accepts the eligible phase and C accepts the latest completed phase; each model recorded 100 E and 200 C decisions with no gate rejection. Detailed paired tests are in Table 5; full seed-level and latency detail are supplementary. Low-level control and independent task verification remained unchanged.",src,{"a":"extracted_plot_data.seed_by_variant_success, paired with ungated/oracle","b":"extracted_plot_data.phase_route_matrix_0eligible_1completed"},["No equivalence or noninferiority inference.","Shared environment seeds across models."],data={"paired_success_matrix":[[47,0],[0,3]],"authorization_pattern":routes[0].tolist()})
    fig=canvas(180,150);gs=fig.add_gridspec(1,2,left=.11,right=.98,bottom=.16,top=.9,wspace=.3)
    labels=["Ungated","Oracle","42","123","2026","3407","7777"]
    for j in range(2):
        ax=fig.add_subplot(gs[j]);sub=matrix[j*25:(j+1)*25];ax.imshow(sub,aspect="auto",interpolation="nearest",cmap=ListedColormap([ORANGE,GREEN]),vmin=0,vmax=1)
        ax.set_yticks(range(25),range(9001+j*25,9026+j*25));ax.set_xticks(range(7),labels,rotation=45,ha="right");ax.set_ylabel("Matched environment seed");title(ax,chr(97+j),f"Seeds {9001+j*25}–{9025+j*25}")
        for r,c in zip(*np.where(sub==0)):ax.text(c,r,"×",ha="center",va="center",fontsize=8,color="white")
        ax.set_xticks(np.arange(-.5,7,1),minor=True);ax.set_yticks(np.arange(-.5,25,1),minor=True);ax.grid(which="minor",color="white",lw=.4);ax.tick_params(which="minor",length=0)
    fig.text(.55,.965,"Green: independent success    Orange ×: physical failure",ha="center",fontsize=8.5)
    save(fig,"figure-e-s1-seed-outcomes",180,"E","supplement","Supplementary Figure E-S1. Complete matched clean-study outcome matrix, split into two 25-seed blocks solely for readability. Columns retain ungated, the structural expected-phase gate (artifact label oracle, not a perception or physical oracle), and all five checkpoint seeds. Physical failures at 9004, 9007, and 9043 occur in every column; all other 47 environments succeed in every column. Color and × symbols redundantly encode failure. Every episode is retained; shared rows cannot be pooled across checkpoints as independent environments.",src,{"matrix":"extracted_plot_data.seed_by_variant_success; variant_order"})
    fig=canvas(90,110);ax=fig.add_axes([.23,.2,.71,.64])
    for model,color in zip(d["latency"],COLORS):
        values=np.sort(d["latency"][model]["all_call_latency_ms"]);assert len(values)==300
        ax.step(values,np.arange(1,301)/300,where="post",color=color,label=model.replace("vla_",""),lw=.9)
    ax.set_xscale("log");ax.set_xticks([5,10,50,100,400],["5","10","50","100","400"]);ax.minorticks_off();ax.set_xlim(4,450);ax.set_ylim(0,1.01)
    ax.set_xlabel("Prediction latency (ms; log scale)");ax.set_ylabel("Empirical fraction of 300 calls/model");ax.legend(frameon=False,ncols=3,loc="upper center",bbox_to_anchor=(.5,1.23),title="Training seed")
    save(fig,"figure-e-s2-gate-latency",90,"E","supplement","Supplementary Figure E-S2. Empirical CDF of all 300 synchronized prediction calls per clean-study model, including preprocessing and initial calls, but excluding rendering and model loading. The logarithmic horizontal scale retains the slow first call (about 346 ms) rather than clipping or warming it away. Five curves describe separately run checkpoints in fixed run order, not randomized hardware comparisons. The 1500 calls share 50 environment seeds and are not independent episode replications. Latency is secondary implementation evidence, not success or safety evidence.",src,{"curves":"extracted_plot_data.latency[vla_<seed>].all_call_latency_ms"},["Fixed run order, no hardware causality claim.","All calls including first calls retained."])


def verified_image(path, file_hash, pixels_hash, dimensions):
    data=frozen(path);assert digest(data)==file_hash
    array=np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
    assert array.shape[:2]==tuple(dimensions[::-1]) and digest(array.tobytes())==pixels_hash
    return array,source(path,"complete original RGB pixel array","one saved, preregistered observation or visualization",["lossless pixel/hash verification; full-array display only"])


def figure_f():
    selected=[];src=[];variants=["vla_clean","vla_moderate","vla_strong"]
    population=read(P5+".json")
    counts={v:sum(row["success"] for row in population["variants"][v]["results"]) for v in variants}
    assert [counts[v] for v in variants]==[29,29,0]
    assert all(len(population["variants"][v]["results"])==30 for v in variants)
    src.append(source(P5+".json","variants[*].results[*].{seed,success,gate_rejection}","30 matched environment seeds, one checkpoint"))
    for variant in variants:
        path=f"{P5}_visualization/seed_9101/{variant}/manifest.json";m=read(path);f=m["frames"][3]
        image,s=verified_image(f["gate_path"],f["gate_file_sha256"],f["gate_rgb_sha256"],f["dimensions"])
        src += [source(path,"frames[index=3]", "one preregistered seed 9101 phase-4 boundary"),s]
        ep_path=f"{P5}_episodes/seed_9101_{variant}.json";episode=read(ep_path)["result"]
        assert episode["decisions"][3]==f["decision"]
        src.append(source(ep_path,["result.decisions","result.success","result.gate_rejection"],"one matched episode from the 30-seed contrast study"))
        selected.append((f,image,episode))
    decisions=[x[0]["decision"] for x in selected]
    assert [x["predicted_phase"] for x in decisions]==[3,3,2]
    assert all(x["expected_phase"]==4 and x["latest_completed_phase"]==3 for x in decisions)
    assert len({x[0]["raw_rgb_sha256"] for x in selected})==1
    assert [e["success"] for f,im,e in selected]==[True,True,False]
    seq=selected[2][2]["decisions"];assert [r["predicted_phase"] for r in seq]==[1,1,2,2]
    fig=canvas(180,117);gs=fig.add_gridspec(2,3,left=.035,right=.985,bottom=.13,top=.87,hspace=.65,height_ratios=[1.8,.55])
    labels=["Clean input","Moderate contrast ×0.5","Strong contrast ×0.25"]
    for j,(f,im,episode) in enumerate(selected):
        ax=fig.add_subplot(gs[0,j]);ax.imshow(im,interpolation="none");ax.set_axis_off();ax.set_title(labels[j],fontsize=9,fontweight="bold",pad=7)
        decision=f["decision"];action="ACCEPT: completed phase" if decision["accepted"] else "REJECT: illegal phase"
        ax.text(.5,-.055,f"Predicted {decision['predicted_phase']}  |  legal {{3, 4}}\n{action}",transform=ax.transAxes,ha="center",va="top",fontsize=8,color=GREEN if decision["accepted"] else ORANGE,linespacing=1.4)
    ax=fig.add_subplot(gs[1,:]);ax.set_axis_off()
    ax.text(0,.9,"Strong-input record:",fontsize=8.5,va="center",transform=ax.transAxes)
    for j,r in enumerate(seq):
        x=.32+j*.19;ax.text(x,.9,f"eligible {r['expected_phase']}\npredicted {r['predicted_phase']}",ha="center",va="center",fontsize=8,transform=ax.transAxes,color=ORANGE if j==3 else GRAY)
        if j<3:ax.annotate("",xy=(x+.135,.9),xytext=(x+.06,.9),xycoords="axes fraction",arrowprops={"arrowstyle":"->","color":GRAY,"lw":.8})
    fig.text(.5,.045,"Same raw phase-4 state: eligible 4, latest completed 3; stale estimate 2 is outside {3, 4}.",ha="center",fontsize=8.5)
    save(fig,"figure-f-contrast-boundary",180,"F","main","Figure F. Saved native 256×256 gate inputs at the common pre-handoff phase-4 boundary of preregistered seed 9101, model 2026, from the 30-environment contrast study. No image is cropped or enhanced. The clean and moderate (factor 0.5) inputs predict phase 3 and are accepted as latest-completed progress; the strong (0.25) input predicts 2, outside legal set {3,4}, and fails closed. The raw RGB source is identical across these matched boundaries; corruption affects only the learned gate input, not the controller camera. This particular clean/moderate episode succeeds and its strong counterpart is rejected. The strong prediction sequence 1,1,2,2 is a stale/lagging estimate, not a temporal decrease. Across the full population, clean and moderate succeed in 29/30 and strong in 0/30: 30 gate stops correspond to 29 additional failures because one clean episode already failed physically. Paired tests are in Table 5; this one preregistered qualitative example is not the population denominator.",src,{"images":"seed_9101/<variant>/manifest.frames[index=3].gate_path","rule":"frames[index=3].decision.{predicted_phase,expected_phase,latest_completed_phase,accepted,rejection_reason}","sequence":"seed_9101_vla_strong.result.decisions[*]"},["One checkpoint, one contrast family, 30 matched environments; no general VLA failure rate."],data={"phase4_decisions":decisions,"strong_phase_predictions":[1,1,2,2],"common_raw_rgb_sha256":selected[0][0]["raw_rgb_sha256"]})


def figure_g():
    path=GDIR+"/manifest.json";m=read(path);assert len(m["frames"])==8
    src=[source(path,"frames[*]", "complete eight-boundary stream of one preregistered seed/model episode")]
    images=[]
    for f in m["frames"]:
        im,s=verified_image(f["path"],f["sha256"],f["high_quality_rgb_pixels_sha256"],f["high_quality_dimensions"])
        images.append(im);src.append(s)
    assert np.array_equal(images[0],images[1])
    assert m["frames"][0]["snapshot_qpos_sha256"]==m["frames"][1]["snapshot_qpos_sha256"]
    ep_path=P4+"_episodes/seed_9001_vla_2026.json";episode=read(ep_path)["result"];assert episode["success"] and episode["independent_full_task_success"]
    src.append(source(ep_path,["result.success","result.independent_full_task_success","result.decisions","result.completed_steps"],"independent evaluation of the one depicted episode"))
    src.append(source("eval/research/vla_closed_loop_50_protocol.yaml","visualization","preregistered visualization seed/checkpoint"))
    fig=canvas(180,165)
    xs=[.035,.28,.525,.77];ys=[.58,.15];w=.195;h=w*180/165
    labels=["Initial captured state","Before P1: drawer + mug","Before P2: plate","Before P3: retrieval","Before P4: handoff","Before P5: spoon right","Before P6: fork left","Terminal evaluation"]
    intervals=["Authorization only","Executed 1 + 7","Executed 2","Executed 3","Executed 4","Executed 5 + recovery","Executed 6 + B park"]
    centers=[]
    for i,(f,im,label) in enumerate(zip(m["frames"],images,labels)):
        r,c=divmod(i,4);ax=fig.add_axes([xs[c],ys[r],w,h]);ax.imshow(im,interpolation="none");ax.set_axis_off()
        ax.set_title(f"{chr(97+i)}  {label.replace(': ', ':\n')}",fontsize=8.5,fontweight="bold",pad=8)
        decision=f["decision"]
        line=f"t = {f['simulation_seconds']:g} s"
        if decision:
            route="eligible" if decision["acceptance_reason"]=="eligible_phase" else "completed"
            line+=f"\npred. {decision['predicted_phase']} / eligible {decision['expected_phase']}\naccept {route}"
        else:line+="\nsame state as b" if i==0 else "\nindependently successful"
        ax.text(.5,-.055,line,transform=ax.transAxes,ha="center",va="top",fontsize=8,linespacing=1.35)
        centers.append((xs[c]+w/2,ys[r]+h/2))
    for i in range(7):
        if i==3:
            # Explicit row-wrap connector in the otherwise empty inter-row gutter.
            coords=[(.966,.66),(.984,.66),(.984,.44),(.017,.44),(.017,.256),(.032,.256)]
            for j,(a,b) in enumerate(zip(coords[:-1],coords[1:])):
                fig.add_artist(FancyArrowPatch(a,b,transform=fig.transFigure,arrowstyle="->" if j==4 else "-",mutation_scale=9,color=GRAY,lw=.8))
            fig.text(.5,.456,"d → e: retrieval executed (step 3); continue at next row",ha="center",fontsize=8)
        else:
            a=(centers[i][0]+w/2+.003,centers[i][1]);b=(centers[i+1][0]-w/2-.003,centers[i+1][1])
            fig.add_artist(FancyArrowPatch(a,b,transform=fig.transFigure,arrowstyle="->",mutation_scale=10,color=GRAY,lw=.8,linestyle="--" if i==0 else "-"))
    fig.text(.5,.956,"Complete saved task sequence — seed 9001, model 2026",ha="center",fontsize=10,fontweight="bold")
    fig.text(.5,.9,"Dashed a → b: same pixels, state and time (Δt = 0); authorization, not motion.",ha="center",fontsize=8)
    fig.text(.5,.045,"Solid connectors: recorded executor progression; not newly inferred dependency edges.",ha="center",fontsize=8)
    caption=("Figure G. Complete eight-boundary stream from preregistered seed 9001/model 2026, in recorded order, so the task progression can be inspected without opening the video. Stage and phase labels are outside the unchanged saved images. Panels b–g precede the labeled phase; they do not show that phase completed. Initial a and phase-1 b have identical pixels, qpos and time (0.6 s); the dashed connection means authorization only, not motion. Solid arrows, including d-to-e row wrap, indicate recorded executor progression. Between b and c, drawer opening and concurrent mug placement (steps 1 and 7) complete; subsequent intervals execute plate placement (2), spoon retrieval (3), handoff (4), spoon placement with bounded recovery (5), and fork placement plus arm-B parking (6). These are observed transitions, not new DAG edges or learned low-level actions. Predicted/eligible phase labels show constrained authorization, while deterministic skills execute motions and the final evaluator independently establishes success. Images are existing 768×768 offline visualizations from the original captured states, not the separate 256×256 gate inputs; this generator performs no simulation or new rendering. Eight frames contain seven distinct images. Fixed framing partially clips arm B and cannot verify contact retention; no unsaved moving-handoff state is invented. One preselected successful episode is qualitative evidence, not a success-rate sample.")
    save(fig,"figure-g-task-montage",180,"G","main",caption,src,{"panels a–h":"manifest.frames[0:8] in saved order","gate annotations":"frames[*].decision","terminal outcome":"episode.result.independent_full_task_success","connectors":"recorded completed_steps progression, not new dependency edges"},["No new simulation, rendering, camera changes, crop or image enhancement.","Partial clipping in original camera retained.","Initial and phase-1 frame are the same physical state."],data={"frames":[{"index":f["index"],"path":f["path"],"simulation_seconds":f["simulation_seconds"],"completed_steps":f["completed_steps"],"decision":f["decision"]} for f in m["frames"]],"outgoing_interval_labels":intervals})


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--families",default="ABCDEFG",help="Subset for layout development; complete manifest/audit only for ABCDEFG")
    args=parser.parse_args();configure()
    for family,fn in zip("ABCDEFG",[figure_a,figure_b,figure_c,figure_d,figure_e,figure_f,figure_g]):
        if family in args.families:fn()
    if set(args.families)==set("ABCDEFG"):
        assert len(ASSETS)==15 and sum(x["disposition"]=="main" for x in ASSETS)==5
        manifest={"schema":"mise.publication.figure-manifest.v0.4","frozen_research_head":BASE,
            "new_experiments":False,"formats":["svg","png"],"pdf_generated":False,
            "main_figures":5,"supplementary_plates":10,"plates":ASSETS,
            "prior_assets":"All v0.2/v0.3 assets remain unchanged archives; not fallback accepted layouts.",
            "placement":"Use each plate only at its declared physical width; 180 mm plates are not approved at 90 mm.",
            "approval_status":"Assistant layout review only; no author or journal approval claimed."}
        dump(OUT/"figure-manifest.json",manifest)
        audit={"schema":"mise.publication.figure-layout-audit.v0.4","frozen_research_head":BASE,
            "working_assumptions":{"single_column_mm":90,"double_column_mm":180,"maximum_height_mm":240,"minimum_ordinary_text_pt":8,
                "status":"PROVISIONAL working dimensions, not supplied journal requirements or author approval"},
            "generator":{"path":SCRIPT.relative_to(ROOT).as_posix(),"sha256":digest(SCRIPT.read_bytes())},
            "sources":[{"path":p,"sha256":digest(b)} for p,b in sorted(_bytes.items())],
            "assets":ASSETS,"new_experiments":False,"pdf_generated":False,
            "validation":{"all_sources_equal_frozen_git_bytes":True,"all_plates_minimum_font_8pt":True,"all_matplotlib_text_bounding_boxes_inside_canvas":True,
                "complete_G_eight_saved_frames":True,"G_initial_phase1_identity_verified":True,"F_native_pixels_verified":True},
            "visual_review_findings":{"method":"Assistant inspection of exported PNGs; exact SVG text-size and bounds checks are automated. Display proofs are not author or printer approval.",
                "A":"Zero-based outcome axes; paired tests delegated to tables; exclusive failures moved to A-S1.",
                "B":"Readiness and dwell split; explicit log scale and denominators; negative confirmation retained.",
                "C":"Narrow heatmap and metric scales labeled; model offsets solely display jitter; bounded swap diagnostics separated.",
                "D":"Four supplementary plates; actual transform settings; asymmetric signed scales explicitly labeled, with no clipped data.",
                "E":"Main common paired outcomes/authorization; full 50-seed matrix and first-call-inclusive latency secondary.",
                "F":"Full saved native inputs; stale estimate and legal set explicit; no claim of temporal decline.",
                "G":"Eight full saved frames, all seven connectors including row wrap; labels outside unchanged images; identity of first two frames explicit."},
            "limits":["SVG text measurement cannot guarantee font substitution or publisher rasterization behavior.","Any shrink below approved width requires another layout/font audit.","Physical-size PNG review depends on calibrated display/print scaling; no actual printer proof or journal template supplied.","No redesign of scientific content, no image enhancement, no new inferential results."]}
        dump(AUDIT,audit)


if __name__=="__main__":
    main()
