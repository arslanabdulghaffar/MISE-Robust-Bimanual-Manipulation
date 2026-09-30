#!/usr/bin/env python3
"""Build publication Figures C/D and Table 4 from frozen JSON, never inference.

Run: python3 paper/scripts/build_vla_assets_v02.py
Every input is checked against the declared frozen Git tree by the shared helper.
Only this version's new publication assets are written. No robotics imports.
"""
from __future__ import annotations

import json
import platform
from pathlib import Path

import matplotlib
import numpy as np
import yaml

from publication_common_v02 import (
    BASE_SHA, PALETTE, ROOT, VERSION, configure_style, frozen_bytes, load_json,
    save_figure, save_table, sha256, source, table_md,
)

configure_style()
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D

FIXED = "artifacts/research/vla_five_seed_reproducibility.json"
FRESH = "artifacts/research/vla_fresh_holdout_five_seed.json"
OOD = "artifacts/research/vla_ood_five_seed.json"
SPLIT_AUDIT = "artifacts/research/vla_split_audit.json"
FRESH_AUDIT = "artifacts/research/vla_fresh_holdout_audit.json"
OOD_PROTOCOL = "eval/research/vla_ood_protocol.yaml"
SEEDS = [42, 123, 2026, 3407, 7777]
METRICS = ["accuracy", "macro_recall", "macro_f1"]
SEVERITIES = ["mild", "moderate", "strong"]
FAMILIES = ["brightness", "contrast", "gaussian_blur", "gaussian_noise", "jpeg", "occlusion"]
MODEL_COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#8A6500"]
MODEL_MARKERS = ["o", "s", "^", "D", "v"]
FAMILY_LABELS = ["Brightness", "Contrast", "Blur", "Noise", "JPEG", "Occlusion"]
CLASS_LABELS = ["WAIT / blocked", "Drawer + mug", "Plate", "Retrieve spoon", "Handoff", "Spoon right", "Fork left"]
CAUSAL_KEYS = ["normal_full_task_accuracy", "different_phase_image_accuracy", "visual_causal_drop",
               "matching_command_accuracy", "blocked_command_accuracy", "paired_command_switch_accuracy"]
DEPENDENCE = (
    "Five frozen training seeds share the same test populations. Frames within a trajectory and "
    "the three commands per image are dependent. Model sample SD is descriptive, not a confidence "
    "interval; the 24 trajectory means are a separate variation axis. No frame-level tests or pooled "
    "model/frame confidence intervals are computed."
)


def close(actual, expected, context: str) -> None:
    if not np.allclose(actual, expected, atol=1e-12, rtol=1e-12):
        raise ValueError(f"Frozen aggregate mismatch: {context}")


def stats(values) -> dict:
    a = np.asarray(values, dtype=float)
    return {"n": len(a), "mean": float(a.mean()), "sample_standard_deviation": float(a.std(ddof=1)),
            "minimum": float(a.min()), "maximum": float(a.max())}


def causal_values(row: dict) -> dict:
    c = row["causal"]
    return {"normal_full_task_accuracy": c["visual_test"]["normal_full_task_accuracy"],
            "different_phase_image_accuracy": c["visual_test"]["different_phase_image_accuracy"],
            "visual_causal_drop": c["visual_test"]["causal_drop"],
            **{k: c["language_test"][k] for k in CAUSAL_KEYS[3:]}}


def validate_metrics(m: dict) -> None:
    c = np.asarray(m["confusion_matrix_true_rows_predicted_columns"], dtype=np.int64)
    assert c.shape == (7, 7) and c.sum() == m["examples"] and np.all(c >= 0)
    support = c.sum(axis=1)
    pred = c.sum(axis=0)
    recall = np.divide(c.diagonal(), support, out=np.zeros(7), where=support != 0)
    precision = np.divide(c.diagonal(), pred, out=np.zeros(7), where=pred != 0)
    f1 = np.divide(2 * precision * recall, precision + recall, out=np.zeros(7), where=precision + recall != 0)
    close(m["accuracy"], c.trace() / c.sum(), "confusion→accuracy")
    close(m["macro_recall"], recall.mean(), "confusion→macro recall")
    close(m["macro_f1"], f1.mean(), "confusion→macro F1")
    for i in range(7):
        for k, v in [("precision", precision[i]), ("recall", recall[i]), ("f1", f1[i]), ("support", support[i])]:
            close(m["per_class"][str(i)][k], v, f"class {i} {k}")


def check_summary(saved: dict, values, context: str) -> None:
    computed = stats(values)
    for k in ["mean", "sample_standard_deviation", "minimum", "maximum"]:
        close(saved[k], computed[k], f"{context}: {k}")


def load_and_validate():
    fixed, fresh, ood = (load_json(p) for p in [FIXED, FRESH, OOD])
    split_audit, fresh_audit = (load_json(p) for p in [SPLIT_AUDIT, FRESH_AUDIT])
    protocol = yaml.safe_load(frozen_bytes(OOD_PROTOCOL))
    assert fixed["model_seeds"] == fresh["training_seeds"] == ood["training_seeds"] == SEEDS
    assert fixed["test_split_previously_inspected"] is True
    assert fixed["independent_represented_test_trajectories"] == 4
    assert fixed["frame_command_test_examples"] == 1665
    assert fresh["represented_holdout_trajectories"] == ood["represented_holdout_trajectories"] == 24
    assert fresh["fresh_unique_images"] == ood["unique_images"] == 3360
    assert fresh["fresh_frame_command_examples"] == ood["examples_per_condition_per_model"] == 10080
    assert fresh["planned_source_trajectories"] == 25
    assert fresh_audit["exact_overlap_free"] is True
    assert all(not overlaps for overlaps in fresh_audit["overlap_with_original_all_splits"].values())
    assert all(not overlaps for group in split_audit["overlap"].values() for overlaps in group.values())
    failed = [r for r in fresh["source_outcomes"] if not r["success"]]
    assert len(failed) == 1 and failed[0]["seed"] == 8024 and failed[0]["represented_vla_examples"] == 0
    trajectories = [s for s in range(8001, 8026) if s != 8024]
    h = fresh["figure_data"]["panel_a_accuracy_heatmap"]
    assert h["training_seeds"] == SEEDS and h["source_trajectory_seeds"] == trajectories
    assert np.asarray(h["accuracy_rows"]).shape == (5, 24)
    for i, (old, new) in enumerate(zip(fixed["per_seed"], fresh["per_model_seed"])):
        assert old["seed"] == new["training_seed"] == SEEDS[i]
        assert old["checkpoint_sha256"] == new["checkpoint_sha256"]
        for row, metrics in [(old["test"], old["test"]["frame_command_metrics"]), (new, new["frame_command_metrics"])]:
            validate_metrics(metrics)
            all_c = np.zeros((7, 7), dtype=np.int64)
            for per_traj in row["per_trajectory"].values():
                validate_metrics(per_traj)
                all_c += np.asarray(per_traj["confusion_matrix_true_rows_predicted_columns"])
            close(all_c, metrics["confusion_matrix_true_rows_predicted_columns"], "trajectory sums")
        assert sorted(map(int, new["per_trajectory"])) == trajectories
        close(h["accuracy_rows"][i], [new["per_trajectory"][str(s)]["accuracy"] for s in trajectories], "heatmap")
        cv = causal_values(new)
        close(cv["visual_causal_drop"], cv["normal_full_task_accuracy"] - cv["different_phase_image_accuracy"], "visual drop")
    for k in METRICS + CAUSAL_KEYS:
        values = [r["frame_command_metrics"][k] if k in METRICS else causal_values(r)[k] for r in fresh["per_model_seed"]]
        check_summary(fresh["model_seed_variation"][k], values, f"fresh {k}")
        old_key = "test_" + k if k in METRICS else k
        old_values = [r["test"]["frame_command_metrics"][k] if k in METRICS else causal_values(r)[k] for r in fixed["per_seed"]]
        check_summary(fixed["across_model_seed"][old_key], old_values, f"fixed {k}")
    means = np.asarray(h["accuracy_rows"]).mean(axis=0)
    close(means, [fresh["trajectory_variation"]["model_mean_accuracy_by_trajectory"][str(s)] for s in trajectories], "trajectory means")
    check_summary(fresh["trajectory_variation"]["across_independent_trajectory_mean_accuracy"], means, "trajectory stats")
    assert fresh["trajectory_variation"]["perfect_for_all_five_models"]["successes"] == 0
    assert ood["excluded_failed_source_seed"] == 8024 and ood["new_model_condition_evaluations"] == 120
    assert ood["clean_baseline_sha256"] == sha256(ROOT / FRESH)
    assert ood["protocol_sha256"] == sha256(ROOT / OOD_PROTOCOL)
    conditions = {r["condition"]["id"]: r for r in ood["conditions"]}
    assert len(conditions) == 25
    ids = ood["figure_data"]["panel_d_trajectory_accuracy_heatmap"]["condition_ids"]
    assert ids == ood["figure_data"]["panel_e_class_degradation"]["condition_ids"] == list(conditions)
    assert ood["figure_data"]["panel_d_trajectory_accuracy_heatmap"]["trajectory_seeds"] == trajectories
    class_rows, trajectory_rows = [], []
    for cid, condition in conditions.items():
        rows = condition["per_model_seed"]
        assert [r["training_seed"] for r in rows] == SEEDS
        for i, row in enumerate(rows):
            validate_metrics(row["frame_command_metrics"])
            assert row["checkpoint_sha256"] == fresh["per_model_seed"][i]["checkpoint_sha256"]
            for k in METRICS:
                close(row["clean_minus_condition"][k], fresh["per_model_seed"][i]["frame_command_metrics"][k] - row["frame_command_metrics"][k], f"{cid} drop {k}")
        for k in METRICS:
            check_summary(condition["model_seed_variation"][k], [r["frame_command_metrics"][k] for r in rows], f"OOD {cid} {k}")
            check_summary(condition["clean_minus_condition"][k], [r["clean_minus_condition"][k] for r in rows], f"OOD drop {cid} {k}")
        class_drop = []
        for j in range(7):
            differences = [fresh["per_model_seed"][i]["frame_command_metrics"]["per_class"][str(j)]["recall"] - r["frame_command_metrics"]["per_class"][str(j)]["recall"] for i, r in enumerate(rows)]
            check_summary(condition["per_class"][str(j)]["clean_minus_condition"]["recall"], differences, f"{cid} class {j}")
            class_drop.append(float(np.mean(differences)))
        class_rows.append(class_drop)
        trajectory_rows.append([float(np.mean([fresh["per_model_seed"][i]["per_trajectory"][str(s)]["accuracy"] - r["per_trajectory"][str(s)]["accuracy"] for i, r in enumerate(rows)])) for s in trajectories])
        c = condition["condition"]
        if c["visual_family"]:
            close(c["visual_value"], protocol["visual"][c["visual_family"]][c["severity"]], f"{cid} native setting")
    close(class_rows, ood["figure_data"]["panel_e_class_degradation"]["mean_clean_minus_condition_recall_rows"], "class heatmap")
    close(trajectory_rows, ood["figure_data"]["panel_d_trajectory_accuracy_heatmap"]["five_model_mean_clean_minus_condition_rows"], "trajectory heatmap")
    return fixed, fresh, ood, split_audit, fresh_audit, protocol


def base_provenance(caption: str, sources: list, panels: dict, limits: list) -> dict:
    script = Path(__file__).resolve()
    helper = script.with_name("publication_common_v02.py")
    return {"caption": caption, "sources": sources, "panels": panels, "limits": limits,
            "generator": {"path": script.relative_to(ROOT).as_posix(), "sha256": sha256(script),
                          "helper_path": helper.relative_to(ROOT).as_posix(), "helper_sha256": sha256(helper)},
            "software": {"python": platform.python_version(), "numpy": np.__version__, "matplotlib": matplotlib.__version__},
            "style": {"font": "DejaVu Sans", "minimum_font_points": 9, "svg_text_editable": True,
                      "pdf_fonttype": 42, "png_dpi": 240},
            "statistical_unit_warning": DEPENDENCE,
            "validation": "Frozen byte equality; independent confusion-matrix metric recomputation; model mean/sample SD; checkpoint identity; source counts; heatmap cells and signed drops cross-checked in memory."}


def common_sources():
    return [source(FIXED, ["per_seed[].{seed,checkpoint_sha256,test.frame_command_metrics,causal}",
                          "across_model_seed", "test_split_previously_inspected", "independent_represented_test_trajectories", "frame_command_test_examples"],
                   "5 model seeds on the same 4 represented source trajectories; 555 images and 1665 dependent frame-command examples", ["fraction × 100 for percentages; sample SD × 100 gives pp"]),
            source(FRESH, ["per_model_seed[].{training_seed,checkpoint_sha256,frame_command_metrics,per_trajectory,causal}",
                           "model_seed_variation", "trajectory_variation", "figure_data.panel_a_accuracy_heatmap", "source_outcomes",
                           "planned_source_trajectories", "represented_holdout_trajectories", "fresh_unique_images", "fresh_frame_command_examples"],
                   "5 model seeds on the same 24 represented fresh trajectories; 3360 images and 10080 dependent frame-command examples", ["fraction × 100; trajectories kept separate from training seeds"]),
            source(SPLIT_AUDIT, ["splits.test", "overlap", "integrity_flags", "limitations"], "planned/represented source trajectories and exact image identities"),
            source(FRESH_AUDIT, ["exact_overlap_free", "overlap_with_original_all_splits", "represented_seed_ids", "source_outcomes"], "fresh sources compared with all original splits"),
            source("eval/research/vla_reproducibility_five_seed_protocol.yaml", ["entire frozen protocol"], "corrected objective, five training seeds, inspected split"),
            source("eval/research/vla_fresh_holdout_protocol.yaml", ["entire frozen protocol"], "fresh trajectory collection and frozen evaluation"),
            source("docs/research/vla-reproducibility-audit.md", ["contamination diagnosis and corrected training procedure"], "historical provenance; no legacy checkpoint metrics included")]


def model_legend():
    return [Line2D([], [], color=c, marker=m, linestyle="-", markersize=5, label=str(s))
            for c, m, s in zip(MODEL_COLORS, MODEL_MARKERS, SEEDS)]


def axis_grid(ax):
    ax.grid(axis="y", color="#D1D5DB", linewidth=.6, alpha=.65)
    ax.set_axisbelow(True)


def figure_c(fixed, fresh):
    fig = plt.figure(figsize=(13.6, 10.6), layout="constrained")
    gs = fig.add_gridspec(4, 3, height_ratios=[.16, 1.05, 1.1, 1.05], hspace=.12, wspace=.09)
    header = fig.add_subplot(gs[0, :])
    header.set_axis_off()
    header.legend(handles=model_legend(), title="Training seed (panels b, d, e)", ncol=5, loc="center", frameon=False, title_fontsize=9)
    ax = fig.add_subplot(gs[1, :])
    h = fresh["figure_data"]["panel_a_accuracy_heatmap"]
    im = ax.imshow(100 * np.asarray(h["accuracy_rows"]), aspect="auto", cmap="cividis", vmin=96.8, vmax=98.0)
    ax.set_yticks(range(5), SEEDS)
    ax.set_xticks(range(24), h["source_trajectory_seeds"], rotation=60, ha="right")
    ax.set_ylabel("Training seed")
    ax.set_xlabel("Fresh source trajectory seed · 8024 failed collection; 0 classifier examples (not a cell)")
    ax.set_title("a  Fresh frame-command accuracy by model and trajectory", loc="left", fontweight="bold")
    cb = fig.colorbar(im, ax=ax, pad=.015, fraction=.027, ticks=[96.8, 97.2, 97.6, 98.0])
    cb.set_label("Accuracy (%) · narrow scale")
    for j, (key, title) in enumerate(zip(METRICS, ["Accuracy", "Macro recall", "Macro F1"])):
        ax = fig.add_subplot(gs[2, j])
        for i, (old, new) in enumerate(zip(fixed["per_seed"], fresh["per_model_seed"])):
            x = np.asarray([0., 1.]) + (i - 2) * .035
            ax.plot(x, [100 * old["test"]["frame_command_metrics"][key], 100 * new["frame_command_metrics"][key]],
                    color=MODEL_COLORS[i], marker=MODEL_MARKERS[i], linewidth=1.1, markersize=5, alpha=.9)
        ax.set_xticks([0, 1], ["Inspected fixed\n4 trajectories", "Fresh\n24 trajectories"])
        ax.set_xlim(-.25, 1.25)
        ax.set_ylim(95.9, 100.4)
        ax.set_yticks([96, 97, 98, 99, 100])
        ax.set_ylabel(f"{title} (%)")
        ax.set_title(f"b{j+1}  {title}: five linked models", loc="left", fontweight="bold")
        value = fresh["model_seed_variation"][key]
        ax.text(.05, .10, f"Fresh: {100*value['mean']:.3f}%\nModel SD: {100*value['sample_standard_deviation']:.3f} pp", transform=ax.transAxes, fontsize=9)
        axis_grid(ax)
    ax = fig.add_subplot(gs[3, 0])
    values = 100 * np.asarray(list(fresh["trajectory_variation"]["model_mean_accuracy_by_trajectory"].values()))
    x = np.sort(values)
    ax.step(np.r_[96.75, x, 97.9], np.r_[0, np.arange(1, 25)/24, 1], where="post", color=PALETTE["evaluation"], linewidth=2)
    ax.scatter(values, -.025 + .008 * (np.arange(24) % 3), marker="|", color=PALETTE["evaluation"], s=100, clip_on=False)
    ax.set_xlim(96.75, 97.9)
    ax.set_ylim(-.06, 1.04)
    ax.set_yticks([0, .25, .5, .75, 1])
    ax.set_xlabel("Five-model mean trajectory accuracy (%)")
    ax.set_ylabel("Empirical cumulative fraction")
    ax.set_title("c  Trajectory variation (24 units)", loc="left", fontweight="bold")
    ts = fresh["trajectory_variation"]["across_independent_trajectory_mean_accuracy"]
    ax.text(.04, .93, f"Mean: {100*ts['mean']:.3f}%\nTrajectory SD: {100*ts['sample_standard_deviation']:.3f} pp\nAll-example-perfect: 0/24", transform=ax.transAxes, va="top", fontsize=9)
    axis_grid(ax)
    ax = fig.add_subplot(gs[3, 1])
    for i, row in enumerate(fresh["per_model_seed"]):
        c = causal_values(row)
        ax.plot(np.asarray([0, 1]) + (i - 2)*.035, [100*c[k] for k in CAUSAL_KEYS[:2]], marker=MODEL_MARKERS[i],
                color=MODEL_COLORS[i], markersize=5, linewidth=1)
    ax.set_xticks([0, 1], ["Original\nphase image", "Different-phase\nimage"])
    ax.set_ylim(-3, 104)
    ax.set_xlim(-.25, 1.25)
    ax.set_ylabel("Broad-command accuracy (%)")
    ax.set_title("d  Bounded image intervention", loc="left", fontweight="bold")
    ax.text(.06, .15, "Same broad command\n3,360 images / model", transform=ax.transAxes, ha="left", fontsize=9)
    ax.text(.96, .84, f"Mean drop:\n{100*fresh['model_seed_variation']['visual_causal_drop']['mean']:.3f} pp", transform=ax.transAxes, ha="right", fontsize=9)
    axis_grid(ax)
    ax = fig.add_subplot(gs[3, 2])
    for i, row in enumerate(fresh["per_model_seed"]):
        c = causal_values(row)
        ax.plot(np.arange(3) + (i - 2)*.035, [100*c[k] for k in CAUSAL_KEYS[3:]], marker=MODEL_MARKERS[i],
                color=MODEL_COLORS[i], markersize=5, linewidth=1)
    ax.set_xticks(range(3), ["Matching", "Blocked", "Both correct\n(same image)"])
    ax.set_xlim(-.3, 2.3)
    ax.set_ylim(95.9, 100.0)
    ax.set_ylabel("Instruction diagnostic accuracy (%)")
    ax.set_title("e  Bounded instruction intervention", loc="left", fontweight="bold")
    ax.text(.5, .93, "3,360 fixed instruction pairs / model\nZoomed y-axis; not open-ended language", transform=ax.transAxes, ha="center", va="top", fontsize=9)
    axis_grid(ax)
    fig.suptitle("Figure C · Reproducibility and fresh-trajectory generalization", fontweight="bold")
    caption = (
        "Five corrected frozen models evaluated on the same inspected fixed split (4 represented trajectories, "
        "555 images, 1,665 frame-command examples) and fresh holdout (24 represented trajectories, 3,360 images, "
        "10,080 examples). (a) The 5×24 accuracy matrix uses a labeled narrow 96.8–98.0% color scale; planned "
        "source 8024 failed independent source-task verification and contributes zero classifier examples. "
        "(b1–b3) Linked model points show accuracy, macro recall, and macro F1; small deterministic horizontal "
        "offsets separate coincident points without changing values. (c) Each ECDF unit is one trajectory's "
        "five-model mean; this variation is not training-seed SD. (d) Prespecified different-phase images under "
        "the same broad command reduce mean accuracy from 96.411% to 3.244%. (e) Same-image matching, blocked, "
        "and paired instruction diagnostics use fixed templates. These bounded interventions do not establish "
        "arbitrary instruction understanding, execution success, or general causal scene understanding."
    )
    panels = {
        "a": {"source": FRESH, "selectors": ["figure_data.panel_a_accuracy_heatmap.{accuracy_rows,training_seeds,source_trajectory_seeds}", "source_outcomes[seed=8024]"], "transform": "100×fraction; no interpolation; five rows and 24 columns", "color_limits_percent": [96.8, 98.0]},
        "b1-b3": {"sources": [FIXED, FRESH], "selectors": ["per_seed[].test.frame_command_metrics.{accuracy,macro_recall,macro_f1}", "per_model_seed[].frame_command_metrics.{accuracy,macro_recall,macro_f1}"], "transform": "join frozen model seeds; multiply by 100; deterministic x offsets only", "uncertainty": "sample SD across 5 models (ddof=1), not CI"},
        "c": {"source": FRESH, "selectors": ["trajectory_variation.model_mean_accuracy_by_trajectory", "trajectory_variation.across_independent_trajectory_mean_accuracy", "trajectory_variation.perfect_for_all_five_models"], "transform": "100×fraction; empirical CDF with all 24 values (ties retained); deterministic rug offset; unweighted mean/sample SD across 24 trajectory means"},
        "d-e": {"source": FRESH, "selectors": ["per_model_seed[].causal.visual_test.{normal_full_task_accuracy,different_phase_image_accuracy,causal_drop,samples}", "per_model_seed[].causal.language_test.{matching_command_accuracy,blocked_command_accuracy,paired_command_switch_accuracy,same_image_pairs}"], "transform": "100×fraction; 5 per-model points; no new counterfactual evaluations"},
    }
    save_figure(fig, "figure-c-vla-generalization", base_provenance(caption, common_sources(), panels,
        [DEPENDENCE, "The corrected fixed test was previously inspected; it is not untouched confirmation.",
         "No failed-source frame is recoded as correct or incorrect; collection denominator is 25, classifier trajectory denominator is 24.",
         "The historical legacy checkpoint objective used global class counts; only corrected five-seed models are shown.",
         "Clean per-record predictions were not retained; no individual error-transition inference is made."]))
    plt.close(fig)


def short_condition(cid: str) -> str:
    if cid.startswith("language_"):
        return "L" + cid[-1]
    prefix = {"brightness": "B", "contrast": "C", "gaussian_blur": "Bl", "gaussian_noise": "N", "jpeg": "J", "occlusion": "O", "combined": "L2+B"}
    family, severity = cid.rsplit("_", 1)
    return prefix[family] + {"mild": "1", "moderate": "2", "strong": "3"}[severity]


def condition_values(row):
    return 100 * np.asarray([r["frame_command_metrics"]["accuracy"] for r in row["per_model_seed"]])


def signed_drop_map(vmin, vmax):
    # A single linear, signed scale: zero is neutral; improvements are never clipped.
    zero = -vmin / (vmax - vmin)
    cmap = LinearSegmentedColormap.from_list("signed_blue_orange", [(0, "#0072B2"), (zero, "#FFFFFF"), (1, "#A94300")], N=4096)
    return cmap, Normalize(vmin=vmin, vmax=vmax)


def figure_d(fresh, ood, protocol):
    conditions = {r["condition"]["id"]: r for r in ood["conditions"]}
    fig = plt.figure(figsize=(14.3, 17.8), layout="constrained")
    gs = fig.add_gridspec(6, 1, height_ratios=[.18, 1., 1., 1.12, 1.35, 2.25], hspace=.12)
    curve_grids = [gs[i].subgridspec(1, 3, wspace=.12) for i in [1, 2]]
    controls_grid = gs[3].subgridspec(1, 3, wspace=.12)
    header = fig.add_subplot(gs[0])
    header.set_axis_off()
    clean = conditions["clean"]["model_seed_variation"]["accuracy"]["mean"] * 100
    xlabels = ["Dimming factor", "Contrast factor", "Blur radius (native px)", "Noise σ (8-bit levels)", "JPEG quality", "Square patch area (%)"]
    for j, family in enumerate(FAMILIES):
        ax = fig.add_subplot(curve_grids[j//3][0, j%3])
        rows = [conditions[f"{family}_{severity}"] for severity in SEVERITIES]
        x = np.asarray([r["condition"]["visual_value"] for r in rows])
        if family == "occlusion":
            x = x * 100
        ys = np.asarray([condition_values(r) for r in rows])
        for i in range(5):
            ax.plot(x, ys[:, i], color=MODEL_COLORS[i], marker=MODEL_MARKERS[i], markersize=4, linewidth=.85, alpha=.75)
        ax.plot(x, ys.mean(axis=1), color="#202020", linewidth=2.1, marker="o", markersize=4, zorder=10)
        ax.axhline(clean, color=PALETTE["muted"], linestyle="--", linewidth=.9)
        ax.set_xticks(x, [f"{v:g}\n{s}" for v, s in zip(x, SEVERITIES)])
        if x[-1] < x[0]:
            ax.invert_xaxis()
        ax.set_xlabel(xlabels[j])
        ax.set_ylim(38, 101)
        ax.set_yticks([40, 60, 80, 100])
        ax.set_ylabel("Accuracy (%)")
        ax.set_title(f"a{j+1}  {FAMILY_LABELS[j]}", loc="left", fontweight="bold")
        axis_grid(ax)
    ax = fig.add_subplot(controls_grid[0, 0])
    lang_ids = ["clean", "language_1", "language_2", "language_3"]
    ys = np.asarray([condition_values(conditions[cid]) for cid in lang_ids])
    for i in range(5):
        ax.plot(range(4), ys[:, i], color=MODEL_COLORS[i], marker=MODEL_MARKERS[i], markersize=4, linewidth=.85)
    ax.plot(range(4), ys.mean(axis=1), color="#202020", marker="o", linewidth=2.1, markersize=4)
    ax.set_xticks(range(4), ["Clean", "Set 1", "Set 2", "Set 3"])
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(70, 101)
    ax.set_xlabel("Three fixed paraphrase sets (categorical)")
    ax.set_title("b  Language-only response", loc="left", fontweight="bold")
    axis_grid(ax)
    ax = fig.add_subplot(controls_grid[0, 1:])
    series = [("Brightness only", [f"brightness_{s}" for s in SEVERITIES], PALETTE["learned"], "o"),
              ("Language set 2 only", ["language_2"]*3, PALETTE["evaluation"], "s"),
              ("Brightness + language set 2", [f"combined_{s}" for s in SEVERITIES], PALETTE["failure"], "^")]
    for label, ids, color, marker in series:
        ds = np.asarray([[100*r["clean_minus_condition"]["accuracy"] for r in conditions[cid]["per_model_seed"]] for cid in ids])
        offset = {"o": -.1, "s": 0, "^": .1}[marker]
        for i in range(5):
            ax.plot(np.arange(3)+offset, ds[:, i], color=color, alpha=.26, linewidth=.8)
            ax.scatter(np.arange(3)+offset+(i-2)*.013, ds[:, i], marker=marker, color=color, alpha=.55, s=16)
        ax.plot(np.arange(3)+offset, ds.mean(axis=1), marker=marker, color=color, linewidth=2, label=label, markersize=5)
    ax.axhline(0, color=PALETTE["muted"], linestyle="--", linewidth=.9, label="Reused clean reference")
    ax.set_xticks(range(3), ["Mild · factor 0.85", "Moderate · factor 0.65", "Strong · factor 0.45"])
    ax.set_ylabel("Clean − condition accuracy (pp)")
    ax.set_xlabel("Matched brightness settings; negative values are improvements")
    ax.set_title("c  Matched language / visual / combined controls", loc="left", fontweight="bold")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax.set_ylim(-2, 30)
    axis_grid(ax)
    class_data = ood["figure_data"]["panel_e_class_degradation"]
    ids = class_data["condition_ids"][1:]
    class_values = 100*np.asarray(class_data["mean_clean_minus_condition_recall_rows"])[1:].T
    ax = fig.add_subplot(gs[4])
    cmap, norm = signed_drop_map(-5, 90)
    im = ax.imshow(class_values, aspect="auto", cmap=cmap, norm=norm)
    supports = [conditions["clean"]["per_class"][str(i)]["support_per_model"] for i in range(7)]
    ax.set_yticks(range(7), [f"{label} (n={n:,})" for label, n in zip(CLASS_LABELS, supports)])
    ax.set_xticks(range(24), [short_condition(cid) for cid in ids])
    ax.set_xlabel("L1–L3: language sets; B: brightness; C: contrast; Bl: blur; N: noise; J: JPEG; O: occlusion; L2+B: combined\nWithin each visual/combined family: 1 mild, 2 moderate, 3 strong")
    ax.axhline(.5, color="#202020", linewidth=1.4)
    for bound in np.arange(2.5, 24, 3):
        ax.axvline(bound, color="#9CA3AF", linewidth=.8)
    for y, x in np.argwhere(np.abs(class_values) >= 10):
        v = class_values[y, x]
        ax.text(x, y, f"{v:.0f}", ha="center", va="center", fontsize=9, color="white" if v > 55 else "#222222")
    ax.set_title("d  Class-specific recall loss · five-model mean · signed linear color scale", loc="left", fontweight="bold")
    cb = fig.colorbar(im, ax=ax, fraction=.022, pad=.015, ticks=[-5, 0, 20, 40, 60, 80, 90])
    cb.set_label("Clean − condition recall (pp)")
    td = ood["figure_data"]["panel_d_trajectory_accuracy_heatmap"]
    assert td["condition_ids"][1:] == ids
    tv = 100*np.asarray(td["five_model_mean_clean_minus_condition_rows"])[1:]
    ax = fig.add_subplot(gs[5])
    cmap, norm = signed_drop_map(-1, 40)
    im = ax.imshow(tv, aspect="auto", cmap=cmap, norm=norm)
    ax.set_xticks(range(24), td["trajectory_seeds"], rotation=60, ha="right")
    labels = ["Language 1", "Language 2", "Language 3"]
    for name in FAMILY_LABELS + ["Combined"]:
        labels.extend([f"{name} · {s}" for s in SEVERITIES])
    ax.set_yticks(range(24), labels)
    for bound in np.arange(2.5, 24, 3):
        ax.axhline(bound, color="#9CA3AF", linewidth=.8)
    ax.set_xlabel("Same 24 fresh source trajectories as Figure C · 8024 has no represented examples")
    ax.set_title("e  Trajectory-specific accuracy loss · five-model means, not pooled trials", loc="left", fontweight="bold")
    cb = fig.colorbar(im, ax=ax, fraction=.022, pad=.015, ticks=[-1, 10, 20, 30, 40])
    cb.set_label("Clean − condition accuracy (pp)")
    handles = model_legend() + [Line2D([], [], color="#202020", linewidth=2.1, label="Five-model mean"),
                                Line2D([], [], color=PALETTE["muted"], linestyle="--", label="Reused clean mean")]
    header.legend(handles=handles, loc="center", ncol=7, frameon=False,
                  title="Training seeds for panels a–b; thin traces = individual models", title_fontsize=10)
    fig.suptitle("Figure D · Offline perturbation response of the frozen classifier", fontweight="bold")
    caption = (
        "Offline evaluation reuses 24 fresh trajectories (3,360 images; 10,080 correlated frame-command examples) "
        "and five checkpoints across 24 new conditions, plus the saved clean reference. (a1–a6) Five thin model "
        "traces and a thick arithmetic mean show native-parameter severity responses; severity increases from "
        "left to right within each family and is not a common physical scale. Perturbations act on decoded "
        "256×256 RGB before the frozen 128×128 resize; brightness is dimming, occlusion is one gray square, "
        "and patch area is nominal. (b) Fixed language paraphrase sets are categorical. (c) Matched brightness, "
        "language-set-2, and combined controls show signed accuracy loss; thin traces/points retain five-model "
        "variation and do not imply additive causal attribution. (d) Seven-class recall loss averaged over "
        "models, with WAIT separated and per-model class support shown; labels mark absolute losses ≥10 pp. "
        "(e) Accuracy loss in the same ordered 24 trajectories as Figure C. Both heatmaps preserve negative "
        "losses (improvements) on explicit linear signed scales. Clean per-record predictions are absent: "
        "these are aggregate differences, not counts of newly induced individual errors. No robustness test "
        "uses frames or the five models as independent environment trials."
    )
    sources = [source(OOD, ["conditions[].{condition,per_model_seed,model_seed_variation,clean_minus_condition,per_class,provenance}",
                           "figure_data.panel_e_class_degradation.{condition_ids,class_names,mean_clean_minus_condition_recall_rows}",
                           "figure_data.panel_d_trajectory_accuracy_heatmap.{condition_ids,trajectory_seeds,five_model_mean_clean_minus_condition_rows}",
                           "new_model_condition_evaluations", "examples_per_condition_per_model", "excluded_failed_source_seed"],
                      "5 training seeds × 25 conditions on the SAME 24 trajectories; 120 new model-condition evaluations", ["fractions ×100", "signed clean minus condition; arithmetic means across 5 models", "exclude the all-zero reused-clean row only from both heatmaps"]),
               source(FRESH, ["model_seed_variation", "per_model_seed[].{frame_command_metrics,per_trajectory}", "source_outcomes"], "reused clean baseline, not new evaluation"),
               source(OOD_PROTOCOL, ["visual", "language", "combined", "conditions", "metrics"], "native parameters; severity order; frozen design"),
               source("scripts/vla_ood_common.py", ["transform_image", "conditions"], "read-only implementation provenance; not imported or executed")]
    panels = {
        "a1-a6": {"selector": "conditions[condition.family in visual_families].{condition.visual_value,per_model_seed[].frame_command_metrics.accuracy}", "x_parameters": {family: {"parameter": protocol["visual"][family]["parameter"], "values_mild_moderate_strong": [protocol["visual"][family][s] for s in SEVERITIES]} for family in FAMILIES}, "transforms": ["occlusion x multiplied by 100 for percent nominal area", "dimming/contrast/JPEG x axes reversed, with actual numeric spacing retained", "all other x axes use numeric spacing", "all six y axes 38–101%", "gray clean reference from reused baseline"]},
        "b": {"selector": "conditions[condition.id in clean,language_1,language_2,language_3].per_model_seed[].frame_command_metrics.accuracy", "transform": "fraction×100; categories equally spaced; lines guide the eye, not continuous language severity"},
        "c": {"selector": "conditions[condition.id in brightness_{mild,moderate,strong},language_2,combined_{mild,moderate,strong}].per_model_seed[].clean_minus_condition.accuracy", "transform": "signed fraction×100; language_2 repeated as the SAME matched control, not three new evaluations; deterministic small x offsets reveal models", "interpretation": "descriptive contrasts, no additive causal decomposition"},
        "d": {"selector": "figure_data.panel_e_class_degradation.mean_clean_minus_condition_recall_rows[1:]", "transform": "transpose to 7×24; fraction×100; no clipping; native class order 0..6; annotate |drop|≥10 pp rounded to integer", "color_limits_pp": [-5, 90], "scale": "linear; zero neutral; negative blue; positive orange", "support_selector": "conditions[condition.id=clean].per_class[class_id].support_per_model"},
        "e": {"selector": "figure_data.panel_d_trajectory_accuracy_heatmap.five_model_mean_clean_minus_condition_rows[1:]", "transform": "fraction×100; 24 conditions×24 trajectories, retained frozen ordering", "color_limits_pp": [-1, 40], "scale": "linear; zero neutral; negative blue; positive orange"},
    }
    provenance = base_provenance(caption, sources, panels, [DEPENDENCE, "Clean is reused; 120 new evaluations are not 120 independent datasets.",
        "No clean per-record arrays: no newly induced error counts or transition diagram.", "Perturbation-level scope only, not real-world or broad OOD robustness.",
        "The combined setting pairs brightness only with language set 2; it does not represent arbitrary compositions.",
        "Exact-image/trajectory disjointness does not prove perceptual distributional independence."])
    provenance["referenced_condition_artifacts"] = [{"condition_id": r["condition"]["id"], **r["provenance"]} for r in ood["conditions"]]
    provenance["displayed_condition_summary_full_precision"] = [{"condition": r["condition"], "metrics": r["model_seed_variation"], "clean_minus_condition": r["clean_minus_condition"]} for r in ood["conditions"]]
    save_figure(fig, "figure-d-offline-ood", provenance)
    plt.close(fig)


def table_4(fixed, fresh, split_audit, fresh_audit):
    rows = []
    for population, data in [("inspected_fixed", fixed["per_seed"]), ("fresh", fresh["per_model_seed"])]:
        for r in data:
            m = r["test"]["frame_command_metrics"] if population == "inspected_fixed" else r["frame_command_metrics"]
            seed = r["seed"] if population == "inspected_fixed" else r["training_seed"]
            rows.append({"population": population, "training_seed": seed, "checkpoint_sha256": r["checkpoint_sha256"],
                         **{k: m[k] for k in METRICS}, **causal_values(r),
                         "visual_images": r["causal"]["visual_test"]["samples"],
                         "instruction_same_image_pairs": r["causal"]["language_test"]["same_image_pairs"]})
    summaries = {p: {k: stats([r[k] for r in rows if r["population"] == p]) for k in METRICS+CAUSAL_KEYS}
                 for p in ["inspected_fixed", "fresh"]}
    test = split_audit["splits"]["test"]
    population = [{"population": "inspected_fixed", "planned_trajectories": test["planned_trajectory_count"],
                   "represented_trajectories": test["represented_trajectory_count"], "unique_images": test["unique_image_paths"],
                   "dependent_frame_command_examples": test["example_count"], "previously_inspected": True,
                   "represented_trajectory_seeds": test["represented_seed_ids"], "unrepresented_planned_trajectory_ids": sorted(set(test["planned_trajectory_ids"])-set(test["represented_trajectory_ids"]))},
                  {"population": "fresh", "planned_trajectories": fresh["planned_source_trajectories"],
                   "represented_trajectories": fresh["represented_holdout_trajectories"], "unique_images": fresh["fresh_unique_images"],
                   "dependent_frame_command_examples": fresh["fresh_frame_command_examples"], "previously_inspected_at_protocol_freeze": False,
                   "represented_trajectory_seeds": fresh_audit["represented_seed_ids"],
                   "failed_source_outcomes": [r for r in fresh["source_outcomes"] if not r["success"]]}]
    data = {"schema": "mise.publication.table-4.v02", "version": VERSION, "frozen_research_head": BASE_SHA,
            "units": {"accuracy_and_intervention_metrics": "proportion; multiply by 100 for printed percent", "sample_standard_deviation": "proportion across 5 models (ddof=1); multiply by 100 for pp", "visual_causal_drop": "normal full-task image accuracy minus different-phase image accuracy, in proportion units"},
            "model_seeds": SEEDS, "populations": population, "per_model_rows": rows, "across_model_seed": summaries,
            "trajectory_variation_separate_unit": fresh["trajectory_variation"],
            "split_audit": {"original_integrity_flags": split_audit["integrity_flags"], "original_overlap": split_audit["overlap"],
                            "fresh_exact_overlap_free": fresh_audit["exact_overlap_free"], "fresh_overlap_with_original_all_splits": fresh_audit["overlap_with_original_all_splits"]},
            "limitations": [DEPENDENCE, "Fixed test was previously inspected, not untouched confirmation.",
                            "Legacy contaminated-checkpoint results excluded; corrected models use train-only objective statistics.",
                            "Intervention pairs are prespecified and do not establish open-ended language understanding.",
                            "All-example-perfect classification is not robot-task completion."]}
    md = "# Table 4. Corrected five-seed reproducibility and fresh holdout\n\n"
    md += "## A. Test populations and dependence\n\n"
    md += table_md(["Population", "Planned / represented trajectories", "Unique images", "Frame-command examples", "Models", "Scope"],
                   [["Corrected inspected fixed test", "5 / 4", "555", "1,665", "Same five seeds", "Previously inspected; planned seed 62001 unrepresented"],
                    ["Fresh trajectory holdout", "25 / 24", "3,360", "10,080", "Same five seeds", "Failed source 8024 retained in collection accounting; zero classifier examples"]])
    md += "\n\nAll exact image-hash, path, trajectory-seed, and recorded image-command overlap checks are zero; fresh sources are compared with every original split. These checks do not exclude visually similar trajectories. Legacy contaminated-checkpoint scores are excluded. The corrected models use train-only objective statistics. Five models do not create five new test populations; each image contributes three dependent commands.\n\n"
    md += "## B. Classifier metrics and image intervention\n\nAll entries are percentages; mean ± sample SD uses five training seeds (SD shown in percentage points, not a confidence interval). Main-table metrics are rounded to three decimals; the accompanying JSON retains full precision.\n\n"
    headers = ["Population / training seed", "Accuracy", "Macro recall", "Macro F1", "Original phase image¹", "Different-phase image¹"]
    keys = METRICS + CAUSAL_KEYS[:2]
    table_rows = [["Inspected fixed: each of 42, 123, 2026, 3407, 7777", *[f"{100*rows[0][k]:.3f}" for k in keys]]]
    table_rows += [[f"Fresh / {r['training_seed']}", *[f"{100*r[k]:.3f}" for k in keys]] for r in rows if r["population"] == "fresh"]
    for p, label in [("inspected_fixed", "Inspected fixed / model mean ± SD"), ("fresh", "Fresh / model mean ± SD")]:
        table_rows.append([label, *[f"{100*summaries[p][k]['mean']:.3f} ± {100*summaries[p][k]['sample_standard_deviation']:.3f}" for k in keys]])
    md += table_md(headers, table_rows)
    md += "\n\n¹Same broad command; the original image is replaced by another execution-phase image. This dedicated intervention uses 555 images/model on the fixed test and 3,360 images/model on fresh data, not 1,665 or 10,080 independent pairs.\n\n"
    md += "## Supplement to Table 4. Full bounded intervention metrics\n\n"
    skeys = CAUSAL_KEYS
    srows = [[f"{'Inspected' if r['population']=='inspected_fixed' else 'Fresh'} / {r['training_seed']}", *[f"{100*r[k]:.3f}" for k in skeys]] for r in rows]
    for p, label in [("inspected_fixed", "Inspected / model mean ± SD"), ("fresh", "Fresh / model mean ± SD")]:
        srows.append([label, *[f"{100*summaries[p][k]['mean']:.3f} ± {100*summaries[p][k]['sample_standard_deviation']:.3f}" for k in skeys]])
    md += table_md(["Population / seed", "Original phase (%)", "Different phase (%)", "Visual drop (pp)", "Matching command (%)", "Blocked command (%)", "Both correct (%)"], srows)
    t = fresh["trajectory_variation"]["across_independent_trajectory_mean_accuracy"]
    perfect = fresh["trajectory_variation"]["perfect_for_all_five_models"]
    md += (f"\n\nInstruction columns use the same image under matching versus incompatible fixed instructions: 555 or 3,360 image pairs per model; ‘both correct’ requires both labels correct. These are bounded template interventions, not arbitrary language understanding.\n\n"
           f"Separate trajectory unit: the 24 five-model-mean fresh trajectory accuracies average {100*t['mean']:.6f}% with trajectory sample SD {100*t['sample_standard_deviation']:.6f} pp (range {100*t['minimum']:.6f}–{100*t['maximum']:.6f}%). Every model has 0/24 all-example-perfect trajectories; the shared all-five-perfect criterion is also 0/24 (saved Wilson 95% interval {100*perfect['wilson_95_lower']:.3f}–{100*perfect['wilson_95_upper']:.3f}%). This is classification perfection, not robot-task success. No frame-based significance test or pooled model/frame confidence interval is reported.\n\n"
           "Sources and exact selectors are in `table-4-vla.provenance.json`; model metrics, interventions, denominator hierarchy, split checks, and trajectory variation are retained in `table-4-vla.json`. The fresh macro-F1 SD is 0.012458 pp (0.012 to three decimals), correcting the older prose-only 0.013 rounding.\n")
    caption = "Corrected inspected-split reproducibility and fresh holdout for the same five frozen training seeds. Three classifier metrics and a bounded image-intervention pair are shown in the main table; all intervention metrics and full precision are retained in the supplement/JSON. Model and trajectory variation remain separate; planned failed-source episodes are retained in accounting."
    provenance = base_provenance(caption, common_sources(), {
        "A": {"selectors": ["vla_split_audit.splits.test", "vla_fresh_holdout_five_seed.{planned_source_trajectories,represented_holdout_trajectories,fresh_unique_images,fresh_frame_command_examples,source_outcomes}"], "transform": "counts unchanged; missing planned fixed source IDs obtained by set difference"},
        "B_and_supplement": {"selectors": ["vla_five_seed_reproducibility.per_seed[].{seed,test.frame_command_metrics,causal}", "vla_fresh_holdout_five_seed.per_model_seed[].{training_seed,frame_command_metrics,causal}"], "transform": "100×fraction for printed percent/pp; mean and sample SD (ddof=1) across the 5 models; independent in-memory checks against saved summaries", "rounding": "3 decimals in Markdown; original Python/JSON float precision in JSON"},
        "trajectory_footnote": {"selector": "vla_fresh_holdout_five_seed.trajectory_variation", "transform": "saved 24-trajectory summary and saved Wilson perfect-classification interval; no new hypothesis test"}}, data["limitations"])
    save_table("table-4-vla", md, data, provenance)


def main():
    fixed, fresh, ood, split_audit, fresh_audit, protocol = load_and_validate()
    figure_c(fixed, fresh)
    figure_d(fresh, ood, protocol)
    table_4(fixed, fresh, split_audit, fresh_audit)
    print("Validated frozen source metrics; wrote Figure C, Figure D, and Table 4 (version 0.2). No inference or simulation.")


if __name__ == "__main__":
    main()
