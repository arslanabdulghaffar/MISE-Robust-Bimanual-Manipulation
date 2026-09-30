"""Build publication E/F/G and Tables 5/6 from immutable saved evidence only.

No robotics module, simulator, checkpoint, inference runtime, or experiment
runner is imported. Image composition was explicitly authorized for Phase 7.
Run: python3 paper/scripts/build_closed_loop_assets_v02.py
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np
import PIL
from PIL import Image, ImageEnhance
import yaml

from publication_common_v02 import (
    ROOT, BASE_SHA, VERSION, PALETTE, configure_style, frozen_bytes,
    paired, save_figure, save_table, table_md, wilson,
)

configure_style()
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, Rectangle
from matplotlib.ticker import ScalarFormatter

P4 = "artifacts/research/vla_closed_loop_50"
P5 = "artifacts/research/vla_closed_loop_contrast"
G_DIR = "artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026"
F_DIR = "artifacts/research/vla_closed_loop_contrast_visualization/seed_9101"
P4_PROTOCOL = "eval/research/vla_closed_loop_50_protocol.yaml"
P5_PROTOCOL = "eval/research/vla_closed_loop_contrast_protocol.yaml"
SELF = "paper/scripts/build_closed_loop_assets_v02.py"
HELPER = "paper/scripts/publication_common_v02.py"
LABELS = {
    "ungated": "Ungated", "oracle": "Structural",
    **{f"vla_{s}": f"VLA {s}" for s in (42, 123, 2026, 3407, 7777)},
    "vla_clean": "Clean", "vla_moderate": "Moderate\n0.5", "vla_strong": "Strong\n0.25",
}
MODEL_COLORS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#6B7280"]
ROUTES = ["eligible_phase", "completed_phase_progress", "rejected"]
_BYTES: dict[str, bytes] = {}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def raw(path: str) -> bytes:
    if path not in _BYTES:
        _BYTES[path] = frozen_bytes(path)
    return _BYTES[path]


def read(path: str):
    return json.loads(raw(path))


def src(path: str, fields, unit: str, transformations=None) -> dict:
    return {"path": path, "sha256": digest(raw(path)), "fields": fields,
            "sample_units": unit, "transformations": transformations or []}


def provenance(caption, sources, panel_fields, statistics, limitations, **extra):
    return {
        "caption": caption, "sources": sources, "panel_field_map": panel_fields,
        "statistics": statistics, "limitations": limitations,
        "generator": {"path": SELF, "sha256": digest((ROOT / SELF).read_bytes()),
                      "helper_path": HELPER, "helper_sha256": digest((ROOT / HELPER).read_bytes())},
        "software": {"python": platform.python_version(), "numpy": np.__version__,
                     "matplotlib": matplotlib.__version__, "Pillow": PIL.__version__},
        **extra,
    }


def assert_close(actual, expected):
    if not np.allclose(actual, expected, rtol=1e-11, atol=1e-12):
        raise AssertionError((actual, expected))


def episode_sources(aggregate):
    return [src(e["path"], ["seed", "variant", "result.success", "result.failure_category",
                "result.decisions[*].{expected_phase,predicted_phase,accepted,acceptance_reason,inference_latency_ms}",
                "result.gate_rejection", "result.completed_steps", "result.recovery_attempts"],
                "one environment×variant episode; decisions nested within episode")
            for e in aggregate["episode_files"]]


def load_study(stem):
    aggregate, analysis = read(stem + ".json"), read(stem + "_analysis.json")
    assert analysis["source_result_sha256"] == digest(raw(stem + ".json"))
    rows = {v: [] for v in analysis["variant_order"]}
    wrappers = {}
    for entry in aggregate["episode_files"]:
        assert digest(raw(entry["path"])) == entry["sha256"]
        wrapper = read(entry["path"])
        result = wrapper["result"]
        assert result["seed"] == wrapper["seed"] and result["variant"] == wrapper["variant"]
        rows[wrapper["variant"]].append(result)
        wrappers[(wrapper["seed"], wrapper["variant"])] = wrapper
    assert len(wrappers) == analysis["episodes_verified"]
    for variant, episodes in rows.items():
        episodes.sort(key=lambda r: r["seed"])
        assert [r["seed"] for r in episodes] == analysis["seeds"]
        summary = analysis["variants"][variant]
        n, k = len(episodes), sum(r["success"] for r in episodes)
        assert n == summary["episodes"] and k == summary["full_task_successes"]
        assert_close(wilson(k, n), summary["full_task_wilson95"])
        assert sum(r["gate_rejection"] is not None for r in episodes) == summary["gate_rejection_episodes"]
        decisions = [d for r in episodes for d in r["decisions"]]
        count = Counter(d["acceptance_reason"] if d["accepted"] else "rejected" for d in decisions)
        assert {r: count[r] for r in ROUTES} == summary["decisions"]["counts"]
        latency = [d["inference_latency_ms"] for d in decisions if d["inference_latency_ms"] is not None]
        saved = summary["decisions"]["inference_latency_ms"]
        assert len(latency) == saved["n"]
        if latency:
            assert_close([np.mean(latency), *np.percentile(latency, [50, 95]), max(latency)],
                         [saved["mean"], saved["p50"], saved["p95"], saved["maximum"]])
    for saved in analysis["paired_comparisons"].values():
        if "VLA_variant" in saved:
            ref, candidate = saved["control_variant"], saved["VLA_variant"]
            names = ["both_succeed", "control_only_succeeds", "VLA_only_succeeds", "both_fail"]
            effect = "effect_percentage_points_VLA_minus_control"
        else:
            ref, candidate = saved["clean_variant"], saved["corrupted_variant"]
            names = ["both_succeed", "clean_only_succeeds", "corrupted_only_succeeds", "both_fail"]
            effect = "effect_percentage_points_corrupted_minus_clean"
        calc = paired(rows[ref], rows[candidate])
        assert calc["transition_counts"] == [saved["transition_counts"][n] for n in names]
        assert_close(calc["exact_two_sided_mcnemar_p"], saved["exact_two_sided_mcnemar_p"])
        assert_close(calc["candidate_minus_reference_pp"], saved[effect])
    family = sorted(analysis["paired_comparisons"].values(), key=lambda d: d["exact_two_sided_mcnemar_p"])
    running_max = 0.
    for rank, saved in enumerate(family):
        running_max = max(running_max, min(1., (len(family)-rank)*saved["exact_two_sided_mcnemar_p"]))
        holm_key = next(k for k in saved if k.startswith("Holm_adjusted_p_"))
        assert_close(running_max, saved[holm_key])
    return aggregate, analysis, rows, wrappers


def study_sources(stem, aggregate, protocol):
    return [src(stem + "_analysis.json", ["variants.*", "paired_comparisons.*", "figure_data.*",
                "statistics", "direct_object_write_audit", "visualization"],
                "matched environment seed, separated by study; model fits descriptive"),
            src(stem + ".json", ["episode_files[*].{path,sha256}", "protocol_sha256"],
                "episode inventory, not independent observations"),
            src(protocol, ["population", "variants", "statistics", "authorization", "visualization"],
                "frozen study design")] + episode_sources(aggregate)


def verified_rgb(path, file_sha, pixel_sha, dimensions):
    assert digest(raw(path)) == file_sha
    with Image.open(io.BytesIO(raw(path))) as image:
        assert image.mode == "RGB" and image.size == tuple(dimensions)
        rgb = np.asarray(image).copy()
    assert digest(rgb.tobytes()) == pixel_sha
    return rgb


def pixel_source(path, file_sha, pixel_sha, dimensions, role):
    result = src(path, ["complete lossless RGB pixel array"], "one saved visualization boundary")
    assert result["sha256"] == file_sha
    result.update({"rgb_pixels_sha256": pixel_sha, "dimensions": dimensions, "role": role,
                   "pixel_operations": "none; no crop, enhancement, normalization, or simulator rerender"})
    return result


def load_contrast_frames(wrappers):
    sources, manifests, selected, checks = [], {}, {}, []
    source_protocol = yaml.safe_load(raw("eval/research/vla_ood_protocol.yaml"))
    contrast_protocol = yaml.safe_load(raw(P5_PROTOCOL))["contrast"]
    assert digest(raw(contrast_protocol["source_protocol"])) == contrast_protocol["source_protocol_sha256"]
    assert digest(raw(contrast_protocol["implementation"])) == contrast_protocol["implementation_sha256"]
    for variant, factor, n in [("vla_clean", None, 6), ("vla_moderate", .5, 6), ("vla_strong", .25, 4)]:
        severity = variant.removeprefix("vla_")
        assert contrast_protocol[severity]["visual_value"] == factor
        if factor is not None:
            assert source_protocol["visual"]["contrast"][severity] == factor
        path = f"{F_DIR}/{variant}/manifest.json"
        manifest = read(path)
        assert len(manifest["frames"]) == n
        sources.append(src(path, ["frames[*].{decision,raw_path,gate_path,raw_file_sha256,gate_file_sha256,raw_rgb_sha256,gate_rgb_sha256}",
                                  "episode_failure"], "one preselected visualization episode per variant"))
        manifests[variant] = manifest
        for f in manifest["frames"]:
            idx = f["index"]
            assert f["decision"] == wrappers[(9101, variant)]["result"]["decisions"][idx]
            assert f["decision"]["image_transform"]["factor"] == factor
            image_arrays = []
            for role in ("raw", "gate"):
                pixels = verified_rgb(f[f"{role}_path"], f[f"{role}_file_sha256"],
                                      f[f"{role}_rgb_sha256"], [256, 256])
                image_arrays.append(pixels)
                sources.append(pixel_source(f[f"{role}_path"], f[f"{role}_file_sha256"],
                                            f[f"{role}_rgb_sha256"], [256, 256], role))
            original, gate = image_arrays
            expected = original if factor is None else np.asarray(ImageEnhance.Contrast(Image.fromarray(original)).enhance(factor))
            assert np.array_equal(gate, expected)
            if idx == 3:
                selected[variant] = (f, gate)
            checks.append({"variant": variant, "index": idx, "file_and_pixel_hashes_match": True,
                           "original_contrast_pixels_match": True, "factor": factor})
    for idx in range(6):
        present = [m["frames"][idx] for m in manifests.values() if len(m["frames"]) > idx]
        assert len({f["raw_rgb_sha256"] for f in present}) == 1
    sources += [src("eval/research/vla_ood_protocol.yaml", ["visual.contrast"],
                    "inherited fixed native RGB contrast factors"),
                src("scripts/vla_ood_common.py", ["transform_image: ImageEnhance.Contrast.enhance"],
                    "original transform definition; not invoked through a robotics runtime")]
    return selected, sources, checks


def load_task_frames(wrappers):
    path = G_DIR + "/manifest.json"
    manifest = read(path)
    assert len(manifest["frames"]) == 8 and manifest["episode_failure"] is None
    episode = wrappers[(9001, "vla_2026")]["result"]
    assert episode["success"]
    sources = [src(path, ["frames[*].{path,sha256,high_quality_rgb_pixels_sha256,native_path,native_sha256,gate_rgb_pixels_sha256,simulation_seconds,completed_steps,controller_phase,decision,snapshot_qpos_values,snapshot_qpos_sha256}"],
                   "eight preselected boundary snapshots from one successful episode"),
               src(P4 + "_episodes/seed_9001_vla_2026.json", ["result.decisions", "result.success", "result.evaluation", "result.completed_steps", "result.recovery_attempts"],
                   "one preselected qualitative episode, not a success-rate sample"),
               src(P4_PROTOCOL, ["visualization"], "pre-outcome visual selection")]
    images = []
    for f in manifest["frames"]:
        images.append(verified_rgb(f["path"], f["sha256"], f["high_quality_rgb_pixels_sha256"], [768, 768]))
        sources.append(pixel_source(f["path"], f["sha256"], f["high_quality_rgb_pixels_sha256"], [768, 768], "saved high-quality visualization, not gate input"))
        assert digest(np.asarray(f["snapshot_qpos_values"], dtype=f["snapshot_qpos_dtype"]).tobytes()) == f["snapshot_qpos_sha256"]
        if f["decision"] is not None:
            assert f["decision"] == episode["decisions"][f["index"] - 1]
            verified_rgb(f["native_path"], f["native_sha256"], f["gate_rgb_pixels_sha256"], [256, 256])
            sources.append(pixel_source(f["native_path"], f["native_sha256"], f["gate_rgb_pixels_sha256"], [256, 256], "native gate observation; verified but not displayed"))
    a, b = manifest["frames"][:2]
    assert np.array_equal(images[0], images[1]) and a["simulation_seconds"] == b["simulation_seconds"]
    assert a["snapshot_qpos_sha256"] == b["snapshot_qpos_sha256"]
    assert len({digest(im.tobytes()) for im in images}) == 7
    return manifest, images, sources


def panel_title(ax, letter, title):
    ax.set_title(f"{letter}  {title}", loc="left", fontweight="bold", pad=10)


def figure_e(aggregate, analysis, rows):
    variants = analysis["variant_order"]
    models = [v for v in variants if v.startswith("vla_")]
    fig = plt.figure(figsize=(14.5, 9.0))
    grid = fig.add_gridspec(2, 3, width_ratios=[1.35, 1.05, 1.1], height_ratios=[1, 1.03],
                          left=.07, right=.98, top=.89, bottom=.105, wspace=.42, hspace=.44)
    matrix_ax = fig.add_subplot(grid[:, 0])
    matrix = np.array([[int(rows[v][i]["success"]) for v in variants] for i in range(50)])
    assert matrix.tolist() == analysis["figure_data"]["outcome_matrix"]["success_rows"]
    matrix_ax.imshow(matrix, cmap=ListedColormap([PALETTE["failure"], PALETTE["evaluation"]]),
                     vmin=0, vmax=1, aspect="auto", interpolation="nearest")
    matrix_ax.set_xticks(range(7), [LABELS[v].replace(" ", "\n") for v in variants], fontsize=8)
    matrix_ax.set_yticks(range(50), analysis["seeds"], fontsize=6.5)
    matrix_ax.set_ylabel("Matched environment seed (ascending; all 50 retained)")
    matrix_ax.axvline(1.5, color="white", lw=3)
    matrix_ax.set_xticks(np.arange(-.5, 7, 1), minor=True)
    matrix_ax.set_yticks(np.arange(-.5, 50, 1), minor=True)
    matrix_ax.grid(which="minor", color="white", lw=.55)
    matrix_ax.tick_params(which="minor", length=0)
    for i, seed in enumerate(analysis["seeds"]):
        if seed in (9004, 9007, 9043):
            matrix_ax.get_yticklabels()[i].set_color(PALETTE["failure"])
            matrix_ax.get_yticklabels()[i].set_fontweight("bold")
            for col in range(7):
                matrix_ax.text(col, i, "×", color="white", ha="center", va="center", fontsize=7)
    panel_title(matrix_ax, "a", "Same physical outcomes")
    matrix_ax.legend(handles=[Patch(color=PALETTE["evaluation"], label="Physical success"),
                             Patch(color=PALETTE["failure"], label="Physical-score failure")],
                     loc="upper left", bbox_to_anchor=(-.02, -.075), frameon=False, fontsize=8)

    routes_ax = fig.add_subplot(grid[0, 1])
    route_matrix = []
    for model in models:
        row = []
        for phase in range(1, 7):
            counts = analysis["variants"][model]["decisions"]["expected_phase_breakdown"][str(phase)]["counts"]
            assert sum(counts.values()) == 50 and 50 in counts.values()
            row.append(0 if counts["eligible_phase"] == 50 else 1)
        route_matrix.append(row)
    routes_ax.imshow(route_matrix, vmin=0, vmax=1, aspect="auto", interpolation="nearest",
                     cmap=ListedColormap([PALETTE["learned"], PALETTE["deterministic"]]))
    for i, row in enumerate(route_matrix):
        for j, value in enumerate(row):
            routes_ax.text(j, i, "E\n50" if value == 0 else "C\n50", ha="center", va="center",
                           fontsize=9, color="white" if value == 0 else "black")
    routes_ax.set_xticks(range(6), range(1, 7))
    routes_ax.set_yticks(range(5), [m.split("_")[1] for m in models])
    routes_ax.set_xlabel("Eligible phase")
    routes_ax.set_ylabel("Model-training seed")
    panel_title(routes_ax, "b", "Authorization route / count")
    routes_ax.text(0, -.24, "E: eligible phase   C: completed progress\nPer model: 100 E + 200 C; 0 rejections", transform=routes_ax.transAxes,
                   fontsize=8.5, va="top")

    rate_ax = fig.add_subplot(grid[0, 2])
    for i, variant in enumerate(variants):
        item = analysis["variants"][variant]
        rate = 100 * item["full_task_success_rate"]
        lo, hi = np.array(item["full_task_wilson95"]) * 100
        color = PALETTE["learned"] if variant.startswith("vla_") else PALETTE["muted"]
        rate_ax.errorbar(rate, i, xerr=[[rate-lo], [hi-rate]], fmt="o", color=color,
                         capsize=3, lw=1.4, ms=5)
    rate_ax.set_yticks(range(7), [LABELS[v] for v in variants], fontsize=8.5)
    rate_ax.invert_yaxis()
    rate_ax.set_xlim(0, 103)
    rate_ax.set_xlabel("Full-task success (%)\nMarginal Wilson 95% interval")
    rate_ax.grid(axis="x", alpha=.18)
    panel_title(rate_ax, "c", "47/50 for every variant")
    rate_ax.text(0, -.25, "Ten learned-versus-control pairs:\n0 discordances; raw / Holm p = 1\nNo equivalence claim", transform=rate_ax.transAxes,
                 fontsize=8.5, va="top")

    latency_ax = fig.add_subplot(grid[1, 1:])
    latency_data = {}
    for model, color in zip(models, MODEL_COLORS):
        values = np.array([d["inference_latency_ms"] for r in rows[model] for d in r["decisions"]])
        order = np.sort(values)
        latency_ax.step(order, np.arange(1, len(order)+1)/len(order), where="post", color=color,
                        lw=1.6, label=model.split("_")[1])
        p50, p95 = np.percentile(values, [50, 95])
        latency_ax.plot([p50], [.5], "o", color=color, ms=3)
        latency_ax.plot([p95], [.95], "|", color=color, ms=9, mew=1.3)
        latency_data[model] = {"all_call_latency_ms": values.tolist(), "p50": float(p50), "p95": float(p95)}
    first = rows["vla_42"][0]["decisions"][0]["inference_latency_ms"]
    assert_close(first, 345.99251113831997)
    latency_ax.annotate(f"First call retained\nmodel 42: {first:.3f} ms", xy=(first, 1),
                        xytext=(26, .64), arrowprops={"arrowstyle": "->", "color": PALETTE["learned"]},
                        fontsize=9, color=PALETTE["learned"])
    latency_ax.set_xscale("log")
    latency_ax.set_xlim(4, 450)
    latency_ax.set_ylim(0, 1.045)
    latency_ax.set_xticks([4, 5, 7, 10, 30, 100, 350])
    latency_ax.xaxis.set_major_formatter(ScalarFormatter())
    latency_ax.set_xlabel("Synchronized prediction latency (ms; log scale)")
    latency_ax.set_ylabel("Empirical cumulative fraction")
    latency_ax.grid(alpha=.18)
    latency_ax.legend(title="Training seed; 300 calls each", ncol=3, frameon=False, loc="lower right", fontsize=8)
    panel_title(latency_ax, "d", "All actual learned-gate calls (n = 1,500)")
    fig.suptitle("E  Clean matched integration: compatibility, not added task-success benefit", x=.07, ha="left", y=.98)
    fig.text(.07, .94, "50 shared environments × 7 variants  |  Five frozen models  |  Failure seeds: 9004, 9007, 9043", fontsize=10)
    fig.text(.44, .036, "Timing includes preprocessing and first calls; excludes rendering and loading.\nFixed run order; repeated calls are descriptive, not independent environments.", fontsize=8.5)
    caption = ("Figure E. Clean matched integration. (a) All 50 environments in ascending seed order and seven variants; the same three "
               "physical-evaluator failures occur in every column. (b) Per-phase authorization routes: each cell contains 50 decisions; "
               "E denotes eligible-phase acceptance and C completed-progress acceptance. Each learned model has 100 E and 200 C decisions, "
               "with no rejections. (c) Every variant succeeds on 47/50 environments; bars are marginal Wilson 95% intervals, not intervals "
               "for paired differences. All ten learned-versus-control pairs have zero discordance and raw/Holm p=1, which does not establish "
               "equivalence or added benefit. (d) ECDFs retain all 300 synchronized calls per model, including the 345.993-ms first call. "
               "Dots and ticks denote p50 and p95; preprocessing is included, rendering/model loading excluded. Fixed ordering and nested "
               "calls prevent causal timing comparisons.")
    save_figure(fig, "figure-e-clean-closed-loop", provenance(caption,
        study_sources(P4, aggregate, P4_PROTOCOL),
        {"a": "figure_data.outcome_matrix checked against all 350 result.success rows",
         "b": "variants.<model>.decisions.expected_phase_breakdown.<phase>.counts",
         "c": "variants.<variant>.full_task_success_rate/full_task_wilson95; paired_comparisons",
         "d": "result.decisions[*].inference_latency_ms in all 250 learned episodes; no trimming"},
        {"success_intervals": "saved Wilson 95%, independently recomputed", "paired_tests": "saved exact two-sided McNemar; Holm family of 10",
         "latency": "sort all 300 actual calls per model; ECDF rank/n; numpy linear percentiles; log display axis"},
        ["50 independent matched environments, not 350 or 250", "No equivalence, clean benefit, or continuous motor-policy claim"],
        extracted_plot_data={"seed_by_variant_success": matrix.tolist(), "variant_order": variants,
                             "phase_route_matrix_0eligible_1completed": route_matrix, "latency": latency_data}))
    plt.close(fig)


def figure_f(aggregate, analysis, wrappers):
    selected, image_sources, checks = load_contrast_frames(wrappers)
    variants = ["vla_clean", "vla_moderate", "vla_strong"]
    fig = plt.figure(figsize=(13.6, 9.6))
    grid = fig.add_gridspec(2, 3, left=.065, right=.975, top=.865, bottom=.17,
                          height_ratios=[1.18, .9], wspace=.36, hspace=.43)
    for j, variant in enumerate(variants):
        f, rgb = selected[variant]
        ax = fig.add_subplot(grid[0, j])
        ax.imshow(rgb, interpolation="none")
        ax.set_axis_off()
        condition = ["Clean identity", "Moderate contrast ×0.5", "Strong contrast ×0.25"][j]
        ax.set_title(f"{chr(97+j)}  {condition}", loc="left", fontweight="bold", pad=10)
        d = f["decision"]
        detail = f"Predicted {d['predicted_phase']}  |  Expected {d['expected_phase']}  |  Latest {d['latest_completed_phase']}"
        route = "ACCEPT: completed progress" if d["accepted"] else "REJECT: illegal phase (before handoff)"
        ax.text(.5, -.04, detail + "\n" + route, ha="center", va="top", transform=ax.transAxes,
                fontsize=9, linespacing=1.55, color=PALETTE["failure"] if not d["accepted"] else "black")

    success_ax = fig.add_subplot(grid[1, 0])
    order = analysis["variant_order"]
    for i, variant in enumerate(order):
        data = analysis["variants"][variant]
        y = 100 * data["full_task_success_rate"]
        lo, hi = np.array(data["full_task_wilson95"]) * 100
        color = PALETTE["failure"] if variant == "vla_strong" else PALETTE["evaluation"]
        success_ax.errorbar(i, y, yerr=[[y-lo], [hi-y]], fmt="o", color=color, capsize=5, ms=7)
        success_ax.text(i, 73 if y else 19, f"{data['full_task_successes']}/30", ha="center", fontsize=9, color=color)
    success_ax.set_xticks(range(4), [LABELS[v] for v in order], fontsize=8)
    success_ax.set_ylim(-5, 109)
    success_ax.set_ylabel("Full-task success (%)")
    success_ax.grid(axis="y", alpha=.18)
    panel_title(success_ax, "d", "Matched physical outcome")
    success_ax.text(0, -.24, "Whiskers: marginal Wilson 95% intervals\nDifferent seed block from Figure E", transform=success_ax.transAxes, fontsize=8.5, va="top")

    reject_ax = fig.add_subplot(grid[1, 1])
    rates = [100*analysis["variants"][v]["gate_rejection_episodes"]/30 for v in variants]
    reject_ax.bar(range(3), rates, color=[PALETTE["learned"], PALETTE["deterministic"], PALETTE["failure"]], width=.55)
    for i, rate in enumerate(rates):
        reject_ax.text(i, rate + 4, f"{int(rate*30/100)}/30", ha="center", fontsize=10)
    reject_ax.set_xticks(range(3), [LABELS[v] for v in variants], fontsize=8)
    reject_ax.set_ylim(0, 118)
    reject_ax.set_yticks([0, 25, 50, 75, 100])
    reject_ax.set_ylabel("Episodes with gate rejection (%)")
    reject_ax.grid(axis="y", alpha=.18)
    reject_ax.set_axisbelow(True)
    panel_title(reject_ax, "e", "30 stops ≠ 30 added failures")
    reject_ax.text(0, -.24, "Strong: 30 stops, 29 additional task failures\nClean already fails on seed 9111", transform=reject_ax.transAxes, fontsize=8.5, va="top")

    state_ax = fig.add_subplot(grid[1, 2])
    state_ax.set_axis_off()
    panel_title(state_ax, "f", "Strong: the first illegal transition")
    state_ax.text(.01, .91, "Eligible phase", fontsize=9, fontweight="bold")
    state_ax.text(.01, .65, "Predicted phase", fontsize=9, fontweight="bold")
    strong_decisions = wrappers[(9101, "vla_strong")]["result"]["decisions"]
    for i in range(6):
        x = .04 + i*.155
        observed = i < len(strong_decisions)
        color = PALETTE["failure"] if i == 3 else PALETTE["learned"] if observed else PALETTE["light"]
        state_ax.add_patch(Rectangle((x, .73), .115, .12, transform=state_ax.transAxes, facecolor=color, edgecolor="none"))
        state_ax.text(x+.0575, .79, str(i+1), ha="center", va="center", color="white" if observed else PALETTE["muted"], fontsize=11)
        state_ax.text(x+.0575, .54, str(strong_decisions[i]["predicted_phase"]) if observed else "—", ha="center", va="center", fontsize=12)
    state_ax.text(.02, .34, "At phase 4: legal predictions = {3, 4}\nObserved 2 ∉ {3, 4} → STOP", fontsize=10,
                  color=PALETTE["failure"], fontweight="bold", linespacing=1.7)
    state_ax.text(.02, .13, "Latest completed = 3; mug node 7 excluded\nPhases 5–6 unreached, not misclassified\nNo physical handoff executed after stop", fontsize=8.5, linespacing=1.6)
    fig.suptitle("F  A gate-only contrast intervention blocks a registered transition", x=.065, ha="left", y=.98)
    fig.text(.065, .94, "One prespecified checkpoint (2026)  |  30 matched environments (9101–9130)  |  Saved example: seed 9101, phase 4", fontsize=10)
    raw_sha = selected["vla_clean"][0]["raw_rgb_sha256"]
    fig.text(.065, .905, f"Exact native RGB256 inputs; common raw pixels SHA-256 {raw_sha[:16]}…  |  No recoloring, cropping, or enhancement", fontsize=9, color=PALETTE["muted"])
    fig.text(.065, .026, "Strong − clean: −96.667 pp; exact paired p = 3.725×10⁻⁹, Holm(two) p = 7.451×10⁻⁹.  Moderate p = 1 is not equivalence.", fontsize=9)
    caption = ("Figure F. Targeted contrast boundary for checkpoint 2026 on 30 matched environments, a separate seed block from Figure E. "
               "(a–c) Exact saved native 256×256 RGB gate inputs at seed 9101's common pre-handoff boundary; clean and moderate predict completed "
               "phase 3 and are accepted, while strong predicts 2 when the expected phase is 4 and latest completed phase is 3. Geometry and "
               "raw pixels agree; no new simulator images, enhancement, or crops are used. (d) Task successes with marginal Wilson 95% "
               "intervals. (e) Strong causes 30 episode-level gate stops but 29 additional failures relative to clean, since 9111 already fails "
               "physical certification under clean. (f) Strong stops before handoff; later phases are unreached, not classification errors. "
               "Matched strong-minus-clean effect is −96.667 pp, exact McNemar p=3.725290298461914e−9 and Holm(two) p=7.450580596923828e−9. "
               "Gate-only corruption is not controller-perception corruption, physical-handoff failure, or five-model closed-loop OOD evidence.")
    save_figure(fig, "figure-f-contrast-boundary", provenance(caption,
        study_sources(P5, aggregate, P5_PROTOCOL) + image_sources,
        {"a-c": "three manifests frames[3] (decision_index 3, expected_phase 4); complete gate_path pixels",
         "d": "variants.*.full_task_success_rate/full_task_wilson95",
         "e": "variants.<gated>.gate_rejection_episodes / episodes; paired_comparisons.vla_strong_vs_vla_clean.transition_counts",
         "f": "seed_9101_vla_strong result.decisions plus fixed authorization rule"},
        {"success_CI": "saved Wilson 95%, rechecked", "gate_rejection_rate": "episode-level fraction, not rejected-decision fraction",
         "paired_tests": "saved exact two-sided McNemar; Holm across two registered comparisons"},
        ["One checkpoint; 30 matched environments", "30 stops but 29 additional failures", "No later physical outcome under strong",
         "Overhead pixels do not certify contact or identify which visual feature caused the changed class"],
        image_display={"original_pixels": True, "crop": None, "color_normalization": None,
                       "interpolation": "none (native embedded raster in SVG/PDF; display sampling only for figure PNG)",
                       "annotations": "outside image content"},
        image_validation={"all32_saved_PNGs_file_and_pixel_hash_checked": True,
                          "all16_saved_gate_transforms_exact": checks, "common_raw_pixel_arrays_equal": True},
        extracted_plot_data={"phase4_decisions": {v: selected[v][0]["decision"] for v in variants},
                             "common_raw_rgb_sha256": raw_sha, "paired_comparisons": analysis["paired_comparisons"]}))
    plt.close(fig)


def figure_g(wrappers):
    manifest, images, sources = load_task_frames(wrappers)
    fig = plt.figure(figsize=(15.6, 10.8))
    grid = fig.add_gridspec(2, 4, left=.035, right=.975, top=.865, bottom=.18, wspace=.08, hspace=.34)
    titles = ["Initial settled scene", "Before phase 1: drawer + mug", "Before phase 2: plate", "Before phase 3: retrieval",
              "Before phase 4: handoff", "Before phase 5: spoon placement", "Before phase 6: fork", "Terminal scene"]
    actions = ["No motion: authorization only; Δt = 0", "1 ∥ 7 executed", "2 executed", "3 executed → next row",
               "4 controller step executed", "5 executed with bounded recovery", "6 executed with B parking", "Independent episode success"]
    panel_data, image_axes = [], []
    for i, (f, rgb) in enumerate(zip(manifest["frames"], images)):
        ax = fig.add_subplot(grid[i//4, i%4])
        image_axes.append(ax)
        ax.imshow(rgb, interpolation="none")
        ax.set_axis_off()
        ax.set_title(f"{chr(97+i)}  {titles[i]}", loc="left", fontsize=9.4, fontweight="bold", pad=7)
        ids = ",".join(map(str, f["completed_steps"]))
        d = f["decision"]
        detail = "No gate call" if d is None else f"p={d['predicted_phase']}; e={d['expected_phase']}  |  " + ("eligible" if d["acceptance_reason"] == "eligible_phase" else "completed progress")
        if i == 0:
            detail = "Same image as b; no physical transition"
        ax.text(0, -.035, f"t = {f['simulation_seconds']:.3f} s; completed [{ids}]\n{detail}",
                transform=ax.transAxes, fontsize=8.2, va="top", linespacing=1.5)
        fig.text(ax.get_position().x0, ax.get_position().y0-.061, ("a ⇢ b: " if i == 0 else "→ " if i < 7 else "✓ ")+actions[i],
                 fontsize=8.2, color=PALETTE["evaluation"] if i == 7 else PALETTE["muted"], weight="bold")
        panel_data.append({"panel": chr(97+i), "title": titles[i], "source_frame_index": i,
                           "source_path": f["path"], "time_seconds": f["simulation_seconds"],
                           "completed_symbolic_ids": f["completed_steps"], "decision": d,
                           "outgoing_execution_interval_label": actions[i]})
    # This connector lives only in the white inter-panel gutter, never on source pixels.
    left, right = image_axes[0].get_position(), image_axes[1].get_position()
    y = (left.y0 + left.y1) / 2
    fig.add_artist(FancyArrowPatch((left.x1+.003, y), (right.x0-.003, y),
                   transform=fig.transFigure, arrowstyle="->", mutation_scale=10,
                   linestyle=(0, (2, 2)), linewidth=1.2, color=PALETTE["muted"]))
    fig.suptitle("G  Preselected task sequence: boundary observations, not invented intermediate actions", x=.035, ha="left", y=.98)
    fig.text(.035, .94, "Environment seed 9001 · model-training seed 2026 · preselected before outcomes · one qualitative episode", fontsize=10)
    fig.text(.035, .905, "Read left → right, then next row. Eight frames, seven distinct images; a → b: authorization only (Δt = 0).  p/e = predicted/eligible phase.", fontsize=9.5)
    fig.text(.035, .028, "Saved RGB768 visualization frames; policy consumed separate RGB256 observations. No crop or pixel enhancement.\n“Completed” denotes controller steps; overhead images alone cannot certify secure grasp or contact retention. The right arm is partly outside the fixed camera view.", fontsize=9, linespacing=1.7)
    caption = ("Figure G. Complete preselected seed 9001/model 2026 visualization stream, in recorded order. Each image is an existing "
               "768×768 overhead visualization saved from captured boundary state after the original episode; no simulator rendering is "
               "performed for publication. Panels b–g are before the labeled phase, not proof that it has executed. Initial panel a and "
               "phase-1 panel b have identical pixels, qpos and time (0.600 s): the dashed arrow denotes authorization only, Δt=0. "
               "There are eight frames but seven distinct images. Times and completed symbolic IDs come from the manifest; p/e denote "
               "predicted/eligible phase, with the recorded acceptance route. Interval labels describe observed executor transitions, "
               "not additional DAG edges. Terminal independent success is sourced from the episode evaluator. The policy consumed "
               "separate native 256×256 observations. Fixed framing partially clips arm B; these overhead views cannot establish contact "
               "retention, and no unsaved moving-handoff intermediate is fabricated.")
    save_figure(fig, "figure-g-task-montage", provenance(caption, sources,
        {"a-h": "manifest.frames[0:8] in original order, complete path pixel arrays; simulation_seconds/completed_steps/decision",
         "terminal_success": "seed_9001_vla_2026 result.success and independent evaluation"},
        {"sampling": "one preselected qualitative episode; no rate, interval, or significance test",
         "distinct_image_count": 7, "saved_frame_count": 8},
        ["Boundary snapshots are not moving-action video", "Symbolic completion is not physical certification",
         "High-quality images were not model inputs", "Initial and phase-1 image duplicate is intentional and disclosed"],
        image_validation={"all8_RGB768_and6_RGB256_file_pixel_hashes_match": True,
                          "all_qpos_snapshot_hashes_match": True, "all_decisions_match_episode": True,
                          "initial_phase1_pixels_qpos_and_time_equal": True},
        image_display={"original_pixels": True, "crop": None, "color_normalization": None,
                       "interpolation": "none; native rasters embedded in vector outputs; display sampling in PNG",
                       "annotations": "outside image content"}, extracted_plot_data=panel_data))
    plt.close(fig)


def summary_rows(analysis):
    return [{"variant": v, "label": LABELS[v].replace("\n", " "),
             **{k: analysis["variants"][v][k] for k in ("episodes", "full_task_successes", "full_task_success_rate",
                   "full_task_wilson95", "gate_rejection_episodes", "failure_taxonomy")},
             "decision_routes": analysis["variants"][v]["decisions"]["counts"],
             "prediction_latency_ms": analysis["variants"][v]["decisions"]["inference_latency_ms"]}
            for v in analysis["variant_order"]]


def table_5(a4, s4, a5, s5):
    blocks = {"phase4_clean": summary_rows(s4), "phase5_contrast": summary_rows(s5)}
    headers = ["Variant", "Success", "Wilson 95% (%)", "Gate-stop episodes", "Physical/controller failures", "Eligible / completed / reject decisions"]
    parts = ["# Table 5. Matched closed-loop integration and targeted contrast\n",
             "Exact estimates and paired tests complement Figures E–F's seed patterns and failure mechanism; these are separate seed blocks."]
    for name, title in [("phase4_clean", "A. Clean study: 50 matched environments (9001–9050), five models"),
                        ("phase5_contrast", "B. Contrast study: 30 matched environments (9101–9130), model 2026 only")]:
        rows = []
        for row in blocks[name]:
            counts = row["decision_routes"]
            decisions = "— (no callback)" if row["variant"] == "ungated" else " / ".join(str(counts[r]) for r in ROUTES)
            rows.append([row["label"], f"{row['full_task_successes']}/{row['episodes']}",
                         "–".join(f"{100*x:.3f}" for x in row["full_task_wilson95"]),
                         f"{row['gate_rejection_episodes']}/{row['episodes']}",
                         row["failure_taxonomy"]["physical_controller_failure"]["count"], decisions])
        parts += [f"\n## {title}\n", table_md(headers, rows)]
    parts += ["\n## C. Paired comparisons\n",
              "Tuple order: both succeed / reference only / candidate only / neither. Effect = candidate minus reference, in percentage points."]
    comparisons = []
    for study, analysis in [("Clean", s4), ("Contrast", s5)]:
        for key, entry in analysis["paired_comparisons"].items():
            is_clean = study == "Clean"
            ref = entry["control_variant" if is_clean else "clean_variant"]
            candidate = entry["VLA_variant" if is_clean else "corrupted_variant"]
            names = ["both_succeed", "control_only_succeeds" if is_clean else "clean_only_succeeds",
                     "VLA_only_succeeds" if is_clean else "corrupted_only_succeeds", "both_fail"]
            effect = entry["effect_percentage_points_VLA_minus_control" if is_clean else "effect_percentage_points_corrupted_minus_clean"]
            hp = entry["Holm_adjusted_p_across_ten_VLA_vs_control_tests" if is_clean else "Holm_adjusted_p_across_two_primary_comparisons"]
            comparisons.append([study, LABELS[ref].replace("\n", " ")+" → "+LABELS[candidate].replace("\n", " "),
                                "/".join(str(entry["transition_counts"][n]) for n in names), f"{effect:+.3f}",
                                f"{entry['exact_two_sided_mcnemar_p']:.9g}", f"{hp:.9g}"])
    parts.append(table_md(["Study", "Reference → candidate", "Matched tuple", "Effect (pp)", "Exact p", "Holm p"], comparisons))
    parts += ["\nNotes: Wilson intervals are marginal rate intervals, not paired-effect intervals. Exact two-sided McNemar tests use the shared environment seeds. Holm families are ten learned-versus-control comparisons in the clean study and two contrast-versus-clean comparisons in the contrast study; do not pool families or studies. Structural returns the eligible DAG phase and is not a privileged manipulation oracle. Zero discordance/nonsignificance is not equivalence or noninferiority.",
              "\nClean physical-score failures are shared seeds 9004, 9007 and 9043. Contrast's shared ungated/clean/moderate physical failure is seed 9111. Strong produces 30 gate stops but only 29 additional failures versus clean. All strong stops occur before phase-4 handoff; zero later physical failures in that row is truncation, not improved physical reliability. Strong has 120 reached decisions; clean/moderate have 180 each. Decisions are not independent task trials.",
              "\nIntegrity checks: 1,451,030 clean-study and 434,595 contrast-study direct-write checks, with zero detected violations; these are correlated implementation checks, not independent safety trials. Inference latency is kept in Figure E and the full-precision companion JSON: synchronized calls include runtime copying/preprocessing and first calls, exclude rendering/model loading, and exclude the separately measured contrast preparation in Phase 5."]
    data = {"version": VERSION, "phase4": {"environment_seeds": s4["seeds"], "variants": blocks["phase4_clean"],
                "paired_comparisons": s4["paired_comparisons"], "statistics": s4["statistics"], "direct_write_audit": s4["direct_object_write_audit"]},
            "phase5": {"environment_seeds": s5["seeds"], "model_training_seed": 2026, "variants": blocks["phase5_contrast"],
                "paired_comparisons": s5["paired_comparisons"], "statistics": s5["statistics"], "direct_write_audit": s5["direct_object_write_audit"]},
            "primary_independent_units": "50 and 30 matched environments in separate blocks; no pooled model×environment denominator"}
    save_table("table-5-closed-loop", "\n\n".join(parts), data, provenance(
        "Table 5. Exact matched closed-loop results. Separate 50-environment/five-model clean and 30-environment/one-model contrast blocks, with marginal Wilson 95% intervals, gate routes, physical failure counts, exact paired tests and original Holm families.",
        study_sources(P4, a4, P4_PROTOCOL)+study_sources(P5, a5, P5_PROTOCOL),
        {"A/B": "variants.*.{episodes,full_task_successes,full_task_wilson95,gate_rejection_episodes,failure_taxonomy,decisions.counts}",
         "C": "paired_comparisons.*.transition_counts/effect/exact_two_sided_mcnemar_p/Holm_adjusted_p"},
        {"CI": "saved Wilson 95% independently rechecked", "paired": "saved exact tests independently reconstructed by environment seed",
         "multiplicity": "saved Holm families of 10 and 2; separate families", "rounding": "three decimal percentage display; full source precision retained in JSON"},
        ["No equivalence, noninferiority or added clean benefit", "Strong 30 stops are 29 additional failures", "Controls have no learned prediction timing"]))


def table_6():
    path = "docs/evidence/intel/intel_vla_openvino_benchmark.json"
    legacy_path = "artifacts/models/vla_planner_v1/openvino/model_manifest.json"
    benchmark, legacy = read(path), read(legacy_path)
    assert benchmark["model_xml_sha256"] == legacy["files_sha256"]["vla_planner.xml"]
    assert benchmark["model_bin_sha256"] == legacy["files_sha256"]["vla_planner.bin"]
    fields = ["device_requested", "full_device_name", "execution_devices", "inference_precision_hint", "performance_hint",
              "compile_seconds", "warmup_iterations", "benchmark_iterations", "latency_mean_ms", "latency_p50_ms", "latency_p95_ms"]
    values = [{k: row[k] for k in fields} for row in benchmark["results"]]
    rows = []
    for row in values:
        device = row["execution_devices"]
        if isinstance(device, list):
            device = ", ".join(device)
        hint = "FP32" if "float32" in row["inference_precision_hint"] else "FP16"
        rows.append([row["device_requested"], row["full_device_name"], device, hint,
                     f"{row['compile_seconds']:.3f}", f"{row['warmup_iterations']} / {row['benchmark_iterations']}",
                     *[f"{row[f'latency_{stat}_ms']:.6f}" for stat in ("mean", "p50", "p95")]])
    markdown = "# Table 6. Historical Intel/OpenVINO component deployment (optional)\n\n" + table_md(
        ["Requested device", "Device name", "Execution device", "Precision hint", "Compile (s)", "Warmup / timed calls", "Mean (ms)", "p50 (ms)", "p95 (ms)"], rows)
    markdown += (f"\n\nPlatform: {benchmark['platform']}; OpenVINO {benchmark['openvino_version']}. The same preprocessed first sample was used for 300 "
                 "timed compiled-model calls after 30 warmups on each device. Image acquisition, resizing, normalization, tokenization, physics and "
                 "robot control are excluded. Compile time is separate from prediction latency. Precision entries are runtime hints, not an operator-level precision audit.\n\n"
                 "These measurements belong to the legacy vla_planner_v1 classifier, whose training objective used global label counts, not the corrected "
                 "five-checkpoint research family. Accuracy and reciprocal-FPS columns are deliberately omitted. This is historical component execution "
                 "on one machine, not real-robot validation, clean held-out accuracy, independent deployment trials, or end-to-end task throughput. "
                 "Do not directly compare these prepared-input calls with the preprocessing-inclusive CUDA gate latency in Figure E.")
    data = {"version": VERSION, "platform": benchmark["platform"], "openvino_version": benchmark["openvino_version"],
            "model_xml_sha256": benchmark["model_xml_sha256"], "model_bin_sha256": benchmark["model_bin_sha256"],
            "legacy_checkpoint_sha256": legacy["source_checkpoint_sha256"], "results": values,
            "excluded_fields": ["held_out_accuracy", "held_out_samples", "single_stream_fps"],
            "scope": "legacy classifier only; repeated prepared-input component calls on one machine"}
    save_table("table-6-intel", markdown, data, provenance(
        "Table 6. Historical Intel/OpenVINO component timing on a single recorded machine for the legacy classifier; 30 warmups and 300 timed calls per device on one prepared input. No accuracy or robot-throughput claim.",
        [src(path, ["platform", "openvino_version", "model_xml_sha256", "model_bin_sha256"]+["results[*]."+f for f in fields], "repeated component call; one historical model/machine"),
         src(legacy_path, ["source_checkpoint_sha256", "files_sha256"], "legacy export identity only"),
         src("scripts/benchmark_vla_intel.py", ["prepared first-record inputs; infer warmup and timing loop"], "measurement scope"),
         src("docs/research/vla-reproducibility-audit.md", ["global class-count contamination and corrected-model distinction"], "historical accuracy limitation")],
        {"rows": "results[*] filtered to metadata and compile/mean/p50/p95 fields; no accuracy/FPS extraction"},
        {"timing": "saved descriptive summaries; no confidence interval or speedup inference", "display": "latency six decimals; compile three; full precision JSON"},
        ["Legacy model, not corrected checkpoints", "Precision hints only", "Prepared-input component timing excludes sensing/preprocessing/control", "No accuracy column"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", nargs="+", choices=["e", "f", "g", "t5", "t6"], default=["e", "f", "g", "t5", "t6"])
    args = parser.parse_args()
    a4 = s4 = r4 = w4 = a5 = s5 = r5 = w5 = None
    if any(a in args.assets for a in ("e", "g", "t5")):
        a4, s4, r4, w4 = load_study(P4)
    if any(a in args.assets for a in ("f", "t5")):
        a5, s5, r5, w5 = load_study(P5)
    if "e" in args.assets:
        figure_e(a4, s4, r4)
    if "f" in args.assets:
        figure_f(a5, s5, w5)
    if "g" in args.assets:
        figure_g(w4)
    if "t5" in args.assets:
        table_5(a4, s4, a5, s5)
    if "t6" in args.assets:
        table_6()
    print(json.dumps({"assets": args.assets, "frozen_head": BASE_SHA, "frozen_inputs_verified": len(_BYTES),
                      "new_experiments": False, "simulator_or_model_imported": False}))


if __name__ == "__main__":
    main()
