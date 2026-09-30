#!/usr/bin/env python3
"""Read-only v0.2 artwork audit; writes only a new v0.3 report and /tmp proofs.

No figure builder, research/model/simulator module, or inference is imported.
Run with --proof-dir pointing to an existing mktemp directory outside the repo.
All inspected publication source bytes must match the declared publication HEAD.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont, __version__ as PIL_VERSION

ROOT = Path(__file__).resolve().parents[2]
BASE = "c0c3a549ca057b2cd59c7c45c06d099b201e2bc6"
REPORT = ROOT / "paper/figure-readability-v0.3.json"
NS = "{http://www.w3.org/2000/svg}"
MM_PER_PT = 25.4 / 72
PROOF_DPI = 150
STEMS = ["figure-a-recovery", "figure-b-handoff", "figure-c-vla-generalization",
         "figure-d-offline-ood", "figure-e-clean-closed-loop", "figure-f-contrast-boundary",
         "figure-g-task-montage"]
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def frozen(relative):
    actual = (ROOT / relative).read_bytes()
    saved = subprocess.check_output(["git", "show", f"{BASE}:{relative}"], cwd=ROOT)
    if actual != saved:
        raise ValueError(f"Source differs from frozen publication: {relative}")
    return actual


def file_record(relative):
    data = frozen(relative)
    return {"path": relative, "sha256": digest(data), "bytes": len(data)}


def physical_points(length):
    match = re.fullmatch(rf"({NUMBER})(pt|px|mm|cm|in)?", length.strip())
    if not match:
        raise ValueError(f"Unsupported SVG physical length: {length}")
    value, unit = float(match[1]), match[2] or "px"
    return value * {"pt": 1, "px": .75, "mm": 72/25.4, "cm": 72/2.54, "in": 72}[unit]


def local_font_units(length, inherited):
    match = re.fullmatch(rf"({NUMBER})(px|pt|mm|cm|in|em|%)?", length.strip())
    if not match:
        raise ValueError(f"Unsupported SVG font-size: {length}")
    value, unit = float(match[1]), match[2] or "px"
    if unit in ["em", "%"]:
        if inherited is None:
            raise ValueError("Relative font size without resolved inherited size")
        return value * inherited / (100 if unit == "%" else 1)
    return value * {"px": 1, "pt": 96/72, "mm": 96/25.4, "cm": 96/2.54, "in": 96}[unit]


def transform_matrix(value):
    """SVG transform list: parent @ local; list operators post-multiply."""
    matrix = np.eye(3)
    pattern = r"([A-Za-z]+)\s*\(([^)]*)\)"
    if re.sub(pattern, "", value).strip(" ,\t\r\n"):
        raise ValueError(f"Unparsed transform syntax: {value}")
    for name, body in re.findall(pattern, value):
        args = list(map(float, re.findall(NUMBER, body)))
        m = np.eye(3)
        if name == "matrix" and len(args) == 6:
            a,b,c,d,e,f = args
            m = np.array([[a,c,e], [b,d,f], [0.,0.,1.]])
        elif name == "translate" and len(args) in [1,2]:
            m[0,2], m[1,2] = args[0], args[1] if len(args) == 2 else 0
        elif name == "scale" and len(args) in [1,2]:
            m[0,0], m[1,1] = args[0], args[-1]
        elif name == "rotate" and len(args) in [1,3]:
            angle = math.radians(args[0])
            c,s = math.cos(angle), math.sin(angle)
            m[:2,:2] = [[c,-s], [s,c]]
            if len(args) == 3:
                cx,cy = args[1:]
                before, after = np.eye(3), np.eye(3)
                before[:2,2], after[:2,2] = [cx,cy], [-cx,-cy]
                m = before @ m @ after
        elif name in ["skewX", "skewY"] and len(args) == 1:
            m[0 if name == "skewX" else 1, 1 if name == "skewX" else 0] = math.tan(math.radians(args[0]))
        else:
            raise ValueError(f"Unsupported transform: {name}({body})")
        matrix = matrix @ m
    return matrix


def svg_text_measurements(blob):
    root = ET.fromstring(blob)
    width_pt, height_pt = physical_points(root.attrib["width"]), physical_points(root.attrib["height"])
    vx,vy,vw,vh = list(map(float, root.attrib["viewBox"].split()))
    if vw <= 0 or vh <= 0:
        raise ValueError("Nonpositive viewBox")
    sx,sy = width_pt/vw, height_pt/vh
    if not math.isclose(sx, sy, rel_tol=1e-10):
        raise ValueError("Nonuniform root viewBox requires explicit preserveAspectRatio implementation")
    if root.attrib.get("preserveAspectRatio", "xMidYMid meet") not in ["xMidYMid meet", "xMidYMid", "none"]:
        raise ValueError("Unsupported preserveAspectRatio")
    root_map = np.array([[sx,0,-vx*sx], [0,sy,-vy*sy], [0,0,1.]])
    for style in root.iter(NS+"style"):
        if "font" in (style.text or "") or "display" in (style.text or "") or "visibility" in (style.text or ""):
            raise ValueError("External/in-document CSS text rules require a CSS cascade engine")
    runs = []
    text_elements = 0

    def walk(node, parent_matrix, inherited_font=None, inherited_visible=True, axis_id=None, ancestry=()):
        nonlocal text_elements
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in ["defs", "metadata", "clipPath"]:
            return
        style = {k.strip(): v.strip() for k,v in re.findall(r"([^:;]+):([^;]+)", node.get("style", ""))}
        if "font" in style:
            raise ValueError("Unparsed font shorthand")
        if "class" in node.attrib:
            raise ValueError("Class-based styling needs explicit CSS resolution")
        visible = inherited_visible and style.get("display", node.get("display")) != "none" and style.get("visibility", node.get("visibility")) != "hidden"
        matrix = parent_matrix @ transform_matrix(node.get("transform", ""))
        ancestry = ancestry + ((node.get("transform"),) if node.get("transform") else ())
        font = inherited_font
        raw_size = style.get("font-size", node.get("font-size"))
        if raw_size:
            font = local_font_units(raw_size, inherited_font)
        if node.get("id", "").startswith("axes_"):
            axis_id = node.get("id")
        if tag == "text":
            text_elements += 1
        if visible and tag in ["text", "tspan"] and node.text and node.text.strip():
            if font is None:
                raise ValueError(f"Unresolved text font: {node.text}")
            singular = np.linalg.svd(matrix[:2,:2], compute_uv=False)
            # Em height along the local y direction is invariant under rotation.
            em_height = font * np.linalg.norm(matrix[:2,1])
            runs.append({"index": len(runs), "text": node.text.strip(), "element": tag, "axis_id": axis_id,
                         "font_size_user_units": font, "em_height_points_at_source": float(em_height),
                         "minimum_singular_font_points_at_source": float(font*min(singular)),
                         "maximum_singular_font_points_at_source": float(font*max(singular)),
                         "cumulative_user_to_source_points": matrix.tolist(), "transform_ancestry": list(ancestry)})
        for child in node:
            walk(child, matrix, font, visible, axis_id, ancestry)
            if tag in ["text", "tspan"] and child.tail and child.tail.strip():
                raise ValueError("Non-whitespace child tail in text requires explicit run position handling")

    walk(root, root_map)
    if not runs:
        raise ValueError("No measurable SVG text")
    return {"width_points": width_pt, "height_points": height_pt,
            "width_mm": width_pt*MM_PER_PT, "height_mm": height_pt*MM_PER_PT,
            "viewBox": [vx,vy,vw,vh], "root_points_per_user_unit": [sx,sy],
            "visible_text_elements": text_elements, "measured_text_runs": len(runs)}, runs


def summary(runs, scale):
    sizes = np.asarray([r["em_height_points_at_source"]*scale for r in runs])
    counts = Counter(round(float(v), 9) for v in sizes)
    return {"minimum_pt": float(sizes.min()), "median_text_run_pt": float(np.median(sizes)),
            "maximum_pt": float(sizes.max()), "p10_pt": float(np.percentile(sizes, 10)),
            "p90_pt": float(np.percentile(sizes, 90)), "text_run_count": len(sizes),
            "text_runs_below_advisory_threshold": {str(t): int((sizes < t-1e-10).sum()) for t in [6,7,8,9]},
            "font_size_distribution_pt": [{"size": k, "text_runs": v} for k,v in sorted(counts.items())]}


def self_tests():
    assert np.allclose(transform_matrix("translate(10,20) scale(2,3)") @ [1,1,1], [12,23,1])
    assert np.allclose(transform_matrix("rotate(90,10,20)") @ [11,20,1], [10,21,1])
    assert np.allclose(transform_matrix("matrix(2 0 0 3 10 20)") @ [1,1,1], [12,23,1])
    fixture = b'<svg xmlns="http://www.w3.org/2000/svg" width="100pt" height="50pt" viewBox="0 0 200 100"><g transform="scale(2)"><text style="font-size: 9px" transform="rotate(90)">x</text></g></svg>'
    _, runs = svg_text_measurements(fixture)
    assert math.isclose(runs[0]["em_height_points_at_source"], 9)
    fixture2 = b'<svg xmlns="http://www.w3.org/2000/svg" width="100pt" height="50pt" viewBox="0 0 100 50"><g transform="scale(2,3)"><text style="font-size: 10px">x<tspan style="font-size: 70%">2</tspan></text></g></svg>'
    _, runs = svg_text_measurements(fixture2)
    assert [r["em_height_points_at_source"] for r in runs] == [30,21]
    return "5 pure synthetic checks passed: transform order, rotate about center, matrix, inherited/root scale, nonuniform scale and relative tspan size"


def proofs(png_path, stem, canvas, scenarios, directory):
    source_image = Image.open(png_path).convert("RGB")
    pictures, records = [], []
    for scenario in scenarios:
        pixels = (round(scenario["fitted_width_mm"] / 25.4 * PROOF_DPI),
                  round(scenario["fitted_height_mm"] / 25.4 * PROOF_DPI))
        image = source_image.resize(pixels, Image.Resampling.LANCZOS)
        path = directory / f"{stem}-{scenario['requested_width_mm']:g}mm.png"
        image.save(path, dpi=(PROOF_DPI, PROOF_DPI))
        pictures.append(image)
        records.append({"scenario": scenario["name"], "temporary_proof_basename": path.name, "sha256": digest(path.read_bytes()),
                        "pixels": list(pixels), "dpi": PROOF_DPI, "physical_mm_after_pixel_rounding": [v/PROOF_DPI*25.4 for v in pixels]})
    margin, gap, header = 16, 24, 34
    pair = Image.new("RGB", (sum(i.width for i in pictures)+2*margin+gap, max(i.height for i in pictures)+2*margin+header), "white")
    draw = ImageDraw.Draw(pair)
    font = ImageFont.truetype("DejaVuSans.ttf", 15)
    x = margin
    for picture, scenario in zip(pictures, scenarios):
        draw.text((x, margin), f"{stem}: {scenario['requested_width_mm']:g} mm wide / 150 dpi", fill="black", font=font)
        pair.paste(picture, (x, margin+header))
        x += picture.width+gap
    path = directory / f"{stem}-90-and-180mm-proof.png"
    pair.save(path, dpi=(PROOF_DPI, PROOF_DPI))
    records.append({"scenario": "side_by_side_inspection", "temporary_proof_basename": path.name, "sha256": digest(path.read_bytes()),
                    "pixels": list(pair.size), "dpi": PROOF_DPI,
                    "note": "Proof labels outside artwork are not included in text-size measurements."})
    return records


# Bounded assistant visual review of every 90/180-mm paired proof. Proposals
# are deferred flags, not implemented redesigns or claims of venue compliance.
FINDINGS = {
    "A": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Supporting historical recovery and physical-robustness context",
        "readability": ["At 90 mm the explanatory footnotes, paired rescue/loss labels, and diagonal failure-category labels are too small for the working target.",
                        "At 180 mm marks and main patterns remain distinguishable, but 95/100 text runs are below 6 pt; long failure-category names and inferential caveats remain fragile."],
        "scales": ["Panel b uses a truncated 72–109% horizontal rate axis for interval estimates, not bars. Retain clear numerical limits; do not imply zero-based effect lengths.",
                   "Panel c uses a zero-based success axis; diagnostic overlap is explicitly labeled. Do not separate identical-rate lines to imply differences."],
        "redundancy_and_priority": ["Candidate-registry point estimates and exclusive failure counts substantially repeat Tables 2–3; this four-panel historical context can dominate the central learned-gate story."],
        "deferred_proposals": ["At journal-format selection, reflow a compact main-paper paired-change/severity display; consider moving registry detail and the exhaustive failure heatmap to supplement alongside Tables 2–3.",
                               "Preserve historical/exploratory status and the privileged-fallback caveat in legible main-paper text; do not delete negative or combined failure categories."]},
    "B": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Supporting readiness diagnostic and retained negative dwell confirmation",
        "readability": ["At 90 mm six panels and multiline denominator notes are not suitable for normal reading.",
                        "At 180 mm ordinary minimum text is 5.131 pt; the four log-axis exponent runs are only 3.592 pt. Dense readiness groups, CI denominators, and the bottom primary-test caveat need reflow."],
        "scales": ["Readiness is explicitly log-scaled in radians; its exponent labels and frozen threshold must remain readable.",
                   "Diagnostic interval and dwell-rate plots use truncated axes; those are visible numerical ranges, not zero-based bars. Retain ranges and distinguish interval estimates from paired effects."],
        "redundancy_and_priority": ["The confusion matrix and sensitivity/specificity panel present overlapping diagnostic evidence. Their visual prominence can outweigh the primary negative dwell confirmation in the bottom row."],
        "deferred_proposals": ["Prioritize the frozen confirmation result and failed dwell criterion in any main-paper reduction; never move the negative result out of view while retaining only positive diagnostic panels.",
                               "Consider supplementary placement for the selected failure taxonomy, development detail, and redundant diagnostic summary; retain 93/100 reached and 50 selected cases/28 unique seeds caveats."]},
    "C": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Learned-component validity: inspected versus fresh populations and model/trajectory dependence",
        "readability": ["At 90 mm trajectory IDs, failed-source note, model-SD notes, and bounded-intervention caveats are minute.",
                        "At 180 mm 132/133 text runs are below 6 pt; the three nearly identical metric facets and thin coincident model traces compete with the informative 5×24 matrix."],
        "scales": ["The heatmap is deliberately narrow (96.8–98.0%); preserve its explicit narrow-scale label and numeric endpoints.",
                   "The fixed/fresh and instruction plots have zoomed metric axes; differences are classifier metrics, not task-success effects or five independent test populations.",
                   "Deterministic horizontal offsets separate coincident model points. They change neither values nor sample size; retain the caption so offset/parallel lines are not read as measured x variation."],
        "redundancy_and_priority": ["Accuracy/recall/F1 facets repeat Table 4; bounded interventions are also tabulated. Showing every summary is expensive at publication width."],
        "deferred_proposals": ["Consider retaining the model×trajectory structure and one compact population comparison in main text, with the full metric/intervention facets in supplement.",
                               "Do not remove all modality evidence; keep a main-text bounded-intervention statement/cross-reference and retain all full-precision values.",
                               "Keep source 8024's failed collection visible, and distinguish 24 trajectory units from five model seeds during any reflow."]},
    "D": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Offline controlled perturbation boundary; not closed-loop OOD",
        "readability": ["At 90 mm the ten-panel plate, abbreviations, class support, and trajectory labels cannot support ordinary reading.",
                        "At 180 mm it is already 223.699 mm high, with 241/242 text runs below 6 pt. The 24×24 matrix and 7×24 matrix have identifiable patterns but illegible-at-target fine labels."],
        "scales": ["Keep actual native corruption settings; ordinal severity labels are not a shared physical scale.",
                   "Signed scales differ: class recall loss −5 to 90 pp, trajectory accuracy loss −1 to 40 pp. Equal colors across the two panels are not equal losses; negative improvements must not be clipped.",
                   "Each heatmap also has asymmetric negative/positive color ranges around neutral zero. A saturated small negative improvement is not the same absolute pp magnitude as a saturated positive loss; preserve readable colorbar endpoints and the sign convention.",
                   "The six family curves share 38–101% axes. Nearly flat noise/JPEG responses do not justify broad robustness claims."],
        "redundancy_and_priority": ["This full-page-scale offline plate can visually dominate the core closed-loop contrast boundary. Its class and trajectory matrices provide complementary but supplementary-scale detail."],
        "deferred_proposals": ["Split/reflow at the selected journal dimensions; consider a compact main-paper corruption comparison and move complete class/trajectory matrices plus full condition coverage to supplementary plates.",
                               "Retain every family/severity in accessible supplementary results to avoid selective robustness reporting; do not silently drop signed improvements, reused clean baseline, or model variation.",
                               "Retain the absence of clean per-record predictions: no individual newly-induced-error transition diagram can be substituted."]},
    "E": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Core clean closed-loop compatibility evidence, not equivalence or benefit",
        "readability": ["At 90 mm the 50 environment labels and tiny fail markers are practically unusable; this is the lowest measured ordinary text of all figures.",
                        "At 180 mm the 50 seed labels are 3.300 pt and 21 failure crosses are 3.554 pt; route/caveat text and model legends also remain below the working target."],
        "scales": ["Latency uses a labeled log axis and preserves the first-call tail. The tail and fixed-order caveat must remain visible if that panel moves.",
                   "Marginal success intervals and zero paired discordance are not an equivalence test; retain the explicit limitation."],
        "redundancy_and_priority": ["A 50-row identical-column outcome matrix and seven identical rate estimates repeat much of Table 5. The large latency ECDF is secondary to clean gate compatibility."],
        "deferred_proposals": ["Keep the exact matched outcome and authorization-route evidence central; consider moving the complete per-seed matrix and all-call latency distribution to the supplement with readable labels.",
                               "A future compact main-paper summary should retain failure identities/zero discordance and the 100 eligible plus 200 completed-progress decisions per model; do not treat decisions as task trials."]},
    "F": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Core targeted gate-only contrast boundary",
        "readability": ["At 90 mm the images show qualitative contrast changes, but legal-phase annotations, interval qualifiers, and exact paired-test footer are too small.",
                        "At 180 mm the three original images and strong-stop pattern are clear, while annotation and rule text remains 4.327–6.491 pt (excluding the main title)."],
        "scales": ["Task success and rejection are separate episode-level quantities; preserve 30 stops versus 29 additional failures.",
                   "Later phases are unreached, not classification errors. No contrast normalization or image enhancement should be used to improve print appearance."],
        "redundancy_and_priority": ["The rule, matched outcomes, and native images directly support the central boundary and should not be displaced by larger secondary plates; Table 5 can carry exact inferential detail."],
        "deferred_proposals": ["Prioritize a readable double-column reflow of saved inputs plus rule/outcome; move long SHA provenance strings and detailed p-value text into the caption/table rather than tiny artwork footers.",
                               "Retain one preselected checkpoint, 30 matched environments, unaltered full input pixels, the 30-versus-29 distinction, and no post-stop physical-handoff claim."]},
    "G": {
        "status": "both_provisional_width_proofs_inspected",
        "role": "Single preselected qualitative sequence, not quantitative evidence",
        "readability": ["At 90 mm individual images show overall scene layout, but small objects and metadata cannot be assessed reliably.",
                        "At 180 mm timestamps, completed IDs, prediction/eligible labels, and execution interval annotations are 3.949 pt; these qualifiers are essential to interpreting the images."],
        "scales": ["There are eight frames but seven distinct images. The initial/phase-1 duplicate represents authorization only at identical time/state, not physical progress.",
                   "Saved high-resolution visualizations are not the separate native model inputs, and the fixed view clips part of arm B; no contact certification can be inferred."],
        "redundancy_and_priority": ["The complete eight-frame stream is archival qualitative detail. Its 2×4 plate is visually large relative to a single illustrative episode."],
        "deferred_proposals": ["Consider a compact main-paper selection of saved boundary images with the complete ordered eight-frame stream and all metadata in a readable supplement.",
                               "If future selection/reflow merges the duplicate scene display, explicitly preserve the authorization-only event and full stream mapping; do not invent or enhance intermediate actions."]},
}


def selected_plot_range_checks():
    """Explicit C/D numerical bounds only; no replay or new model outputs."""
    fresh_path = "artifacts/research/vla_fresh_holdout_five_seed.json"
    ood_path = "artifacts/research/vla_ood_five_seed.json"
    fresh = json.loads(frozen(fresh_path))
    ood = json.loads(frozen(ood_path))

    def check(values, bounds, selector):
        flat = np.asarray(values, dtype=float).ravel()*100
        low,high = bounds
        return {"exact_selector": selector, "transformation": "stored fractions multiplied by 100",
                "observed_minimum": float(flat.min()), "observed_maximum": float(flat.max()),
                "display_limits": bounds, "below_display_limit": int((flat < low).sum()),
                "above_display_limit": int((flat > high).sum()), "numerically_clipped_values": int(((flat < low)|(flat > high)).sum())}

    c = {"source": file_record(fresh_path),
         "heatmap_accuracy_percent": check(fresh["figure_data"]["panel_a_accuracy_heatmap"]["accuracy_rows"], [96.8,98.0], "figure_data.panel_a_accuracy_heatmap.accuracy_rows"),
         "fresh_metric_axes_percent": check([[r["frame_command_metrics"][k] for k in ["accuracy","macro_recall","macro_f1"]] for r in fresh["per_model_seed"]], [95.9,100.4], "per_model_seed[].frame_command_metrics.{accuracy,macro_recall,macro_f1}"),
         "image_intervention_axis_percent": check([[r["causal"]["visual_test"][k] for k in ["normal_full_task_accuracy","different_phase_image_accuracy"]] for r in fresh["per_model_seed"]], [-3,104], "per_model_seed[].causal.visual_test.{normal_full_task_accuracy,different_phase_image_accuracy}"),
         "instruction_axis_percent": check([[r["causal"]["language_test"][k] for k in ["matching_command_accuracy","blocked_command_accuracy","paired_command_switch_accuracy"]] for r in fresh["per_model_seed"]], [95.9,100], "per_model_seed[].causal.language_test.{matching_command_accuracy,blocked_command_accuracy,paired_command_switch_accuracy}")}
    visual = {"brightness","contrast","gaussian_blur","gaussian_noise","jpeg","occlusion"}
    d = {"source": file_record(ood_path),
         "class_recall_drop_pp": check(ood["figure_data"]["panel_e_class_degradation"]["mean_clean_minus_condition_recall_rows"][1:], [-5,90], "figure_data.panel_e_class_degradation.mean_clean_minus_condition_recall_rows[1:]"),
         "trajectory_accuracy_drop_pp": check(ood["figure_data"]["panel_d_trajectory_accuracy_heatmap"]["five_model_mean_clean_minus_condition_rows"][1:], [-1,40], "figure_data.panel_d_trajectory_accuracy_heatmap.five_model_mean_clean_minus_condition_rows[1:]"),
         "six_visual_family_axes_percent": check([[r["frame_command_metrics"]["accuracy"] for r in condition["per_model_seed"]] for condition in ood["conditions"] if condition["condition"]["family"] in visual], [38,101], "conditions[condition.family in brightness,contrast,gaussian_blur,gaussian_noise,jpeg,occlusion].per_model_seed[].frame_command_metrics.accuracy"),
         "language_axis_percent": check([[r["frame_command_metrics"]["accuracy"] for r in condition["per_model_seed"]] for condition in ood["conditions"] if condition["condition"]["family"] in {"clean","language"}], [70,101], "conditions[condition.family in clean,language].per_model_seed[].frame_command_metrics.accuracy"),
         "matched_combined_axis_pp": check([[r["clean_minus_condition"]["accuracy"] for r in condition["per_model_seed"]] for condition in ood["conditions"] if condition["condition"]["family"] in {"brightness","combined"} or condition["condition"]["id"] == "language_2"], [-2,30], "conditions[condition.family in brightness,combined or condition.id=language_2].per_model_seed[].clean_minus_condition.accuracy")}
    return {"scope": "Selected explicit numerical display limits in C/D; not a certificate against all SVG text/mark clipping.", "C": c, "D": d}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof-dir", type=Path, required=True)
    args = parser.parse_args()
    directory = args.proof_dir.resolve()
    if not directory.is_dir() or directory.is_relative_to(ROOT):
        raise ValueError("Proof directory must exist outside the repository (use mktemp -d)")
    self_check = self_tests()
    index = file_record("paper/publication-index-v0.2.md")
    report = {"schema_version": "mise.publication.figure-readability.v0.3", "publication_base_commit": BASE,
              "new_experiments": False, "existing_artwork_modified": False,
              "working_assumptions": {"journal_selected": False, "provisional_single_column_width_mm": 90,
                                      "provisional_double_column_width_mm": 180, "provisional_maximum_artwork_height_mm": 240,
                                      "dimensions_are_not_journal_requirements": True,
                                      "scaling": "Proportional uniform fit; min(requested_width/source_width, 240/source_height). No crop or redesign.",
                                      "text_typical_definition": "Unweighted median over visible text/tspan content runs; not median glyph ink height.",
                                      "advisory_only_thresholds_pt": [6,7,8,9],
                                      "threshold_interpretation": "Below 6 pt is a severe audit flag; 8–9 pt is a provisional body-label design target, not a venue standard."},
              "method": ["Parse frozen SVG width/height/viewBox, inherit explicit font sizes, and compose all ancestor/local SVG affine transforms.",
                         "Measure local em-height vector after transformation to source physical points; record singular-value bounds for nonuniform transforms.",
                         "Apply physical publication-fit scaling to each measured text run; log-axis tspan superscripts remain distinct runs.",
                         "Hash-check SVG/PDF/PNG and manifest bytes against the declared publication commit and manifest output hashes.",
                         "Render temporary 150-dpi at-size proofs by Lanczos downsampling frozen 240-dpi PNGs; do not regenerate plots or simulations."],
              "limits": ["This is a publication-layout audit, not a journal compliance certification or empirical reader study.",
                         "A screen viewer can rescale proof images. Physical sizes derive from exact SVG measurements and proof DPI, not apparent on-screen dimensions.",
                         "Nominal transformed font em size is not measured glyph ink height; superscript glyphs encoded in a normal text run may have smaller ink.",
                         "No PDF rasterizer is installed; proofs resample the frozen PNG, not a new PDF/SVG rendering. Downsampling may soften hairlines.",
                         "No redesign, font enlargement, crop, data exclusion, or result correction is performed.",
                         "Legend collision, contrast, mark density, and panel prioritization findings are reviewer judgments from assistant visual inspection, not author approval or automated pass/fail certification."],
              "overall_findings": ["All seven complete figures miss the provisional 8–9 pt body-label target at both widths; every figure has ordinary labels below 6 pt even at 180 mm.",
                                   "No figure is constrained by the provisional 240 mm artwork-height limit. Width-only shrinking is the cause of undersized text.",
                                   "Do not claim source-canvas 9 pt checks certify final-size readability; B has smaller exponent runs, and E/F/G also contain ordinary source text below 9 pt.",
                                   "At journal-format selection, prioritize core clean/contrast gate evidence (E/F) and learned-component validity over exhaustive secondary/diagnostic panels; preserve negative findings and complete supplementary records.",
                                   "This phase flags reflow/splitting and placement choices only. All v0.2 assets remain unchanged."],
              "publication_index": index, "pure_transform_checks": self_check,
              "software": {"python": platform.python_version(), "numpy": np.__version__, "Pillow": PIL_VERSION},
              "generator": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": digest(Path(__file__).read_bytes())},
              "selected_plot_range_checks": selected_plot_range_checks(),
              "figures": []}
    for stem in STEMS:
        prefix = f"paper/figures/v0.2/{stem}"
        manifest = json.loads(frozen(prefix+".provenance.json"))
        sources = [file_record(prefix+extension) for extension in [".svg", ".pdf", ".png", ".provenance.json"]]
        for output in manifest["outputs"]:
            if output["path"] in [s["path"] for s in sources]:
                if digest(frozen(output["path"])) != output["sha256"]:
                    raise ValueError(f"Manifest output mismatch: {output['path']}")
        generator = manifest["generator"]
        generator_source = file_record(generator["path"])
        if generator_source["sha256"] != generator["sha256"]:
            raise ValueError("Original publication generator changed")
        canvas, runs = svg_text_measurements(frozen(prefix+".svg"))
        scenarios = []
        for width in [90.,180.]:
            scale = min(width/canvas["width_mm"], 240/canvas["height_mm"])
            scenarios.append({"name": "single_column" if width == 90 else "double_column", "requested_width_mm": width,
                              "width_only_height_mm": width*canvas["height_mm"]/canvas["width_mm"],
                              "height_limited": scale < width/canvas["width_mm"]-1e-12,
                              "uniform_scale": scale, "fitted_width_mm": canvas["width_mm"]*scale,
                              "fitted_height_mm": canvas["height_mm"]*scale, "text": summary(runs,scale)})
        axes = sorted({r["axis_id"] for r in runs if r["axis_id"]}, key=lambda s:int(s.split("_")[-1]))
        item = {"figure": stem[7].upper(), "stem": stem, "sources": sources, "original_generator": generator_source,
                "canvas": canvas, "source_text": summary(runs, 1), "scenarios": scenarios,
                "per_axis_source_text": {axis: summary([r for r in runs if r["axis_id"] == axis],1) for axis in axes},
                "text_runs": runs, "frozen_caption": manifest["caption"],
                "frozen_panel_mapping": manifest.get("panels", manifest.get("panel_field_map")),
                "proofs": proofs(ROOT/(prefix+".png"),stem,canvas,scenarios,directory),
                "visual_review_findings": FINDINGS.get(stem[7].upper(), {"status": "awaiting proof inspection"})}
        minimum = item["source_text"]["minimum_pt"]
        min_runs = [r for r in runs if math.isclose(r["em_height_points_at_source"], minimum, abs_tol=1e-9)]
        item["smallest_font_class"] = {"source_pt": minimum, "run_count": len(min_runs),
                                      "examples": [r["text"] for r in min_runs[:10]],
                                      "semantic_note": {"B": "Four mathtext superscript runs (minus signs/digits) in logarithmic tick labels; ordinary minimum is 9 pt at source.",
                                                        "E": "Fifty ordinary environment-seed labels, not mathematical superscripts.",
                                                        "F": "Ordinary categorical axis tick labels.",
                                                        "G": "Twenty-four ordinary time/state/decision/execution annotation runs."}.get(stem[7].upper(), "Ordinary ticks, legends, or annotations, not superscript-only text.")}
        if stem[7].upper() == "B":
            body = [r for r in runs if not (r["element"] == "tspan" and r["em_height_points_at_source"] < 9)]
            item["ordinary_text_excluding_math_superscript"] = {"source": summary(body,1),
                                                               "single_column": summary(body,scenarios[0]["uniform_scale"]),
                                                               "double_column": summary(body,scenarios[1]["uniform_scale"])}
        item["proportional_size_needed_for_8pt_minimum"] = {"width_mm": canvas["width_mm"]*8/minimum,
                                                           "height_mm": canvas["height_mm"]*8/minimum,
                                                           "note": "Includes all text runs (including mathematical superscripts); not a redesign recommendation."}
        report["figures"].append(item)
        double = scenarios[1]
        print(f"{item['figure']}: source {canvas['width_mm']:.3f}×{canvas['height_mm']:.3f} mm; 180mm → {double['fitted_height_mm']:.3f}mm high; text min/median/max {double['text']['minimum_pt']:.6f}/{double['text']['median_text_run_pt']:.6f}/{double['text']['maximum_pt']:.6f} pt")
    if subprocess.run(["git", "cat-file", "-e", f"{BASE}:{REPORT.relative_to(ROOT).as_posix()}"], cwd=ROOT, capture_output=True).returncode == 0:
        raise ValueError("Refusing to modify a frozen report")
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
    print("Wrote new readability report and temporary publication proofs only.")


if __name__ == "__main__":
    main()
