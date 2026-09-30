#!/usr/bin/env python3
"""Reflow frozen publication tables; no model, simulator, or experimental code.

Run from any directory with python3 -B paper/scripts/build_tables_v04.py.
Only owned, non-base files under paper/tables/v0.4 are written. Source records
and the corrected v0.3 interpretation are verified against the frozen Git tree.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "bbb4d8803c431d1048e3f014aab701ea78c98f79"
HERE = "paper/scripts/build_tables_v04.py"
OUT = "paper/tables/v0.4"
OLD = "paper/tables/v0.2"
NAMES = {1: "table-1-roles", 2: "table-2-recovery", 3: "table-3-robustness",
         4: "table-4-vla", 5: "table-5-closed-loop", 6: "table-6-intel"}
STEMS = {1: "table-s1-roles", 2: "table-s2-recovery", 3: "table-s3-robustness",
         4: "table-s4-vla", 5: "table-s5-closed-loop", 6: "table-s6-intel"}
MAIN = {2: "table-2-recovery-main", 4: "table-4-vla-main", 5: "table-5-closed-loop-main"}
OWNED = {f"{OUT}/{s}.{ext}" for s in [*STEMS.values(), *MAIN.values()]
         for ext in ("md", "json", "provenance.json")} | {f"{OUT}/table-inventory.json"}
TREE = {}
for entry in subprocess.check_output(["git", "ls-tree", "-rz", BASE], cwd=ROOT).split(b"\0"):
    if entry:
        info, name = entry.split(b"\t", 1)
        mode, kind, oid = info.decode().split()
        TREE[name.decode()] = (mode, kind, oid)
CACHE = {}
INVENTORY = []


def sha(data):
    return hashlib.sha256(data).hexdigest()


def frozen(path):
    data = (ROOT / path).read_bytes()
    assert path in TREE and TREE[path][1] == "blob", f"Not a frozen input: {path}"
    actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    assert actual == TREE[path][2], f"Changed frozen input: {path}"
    CACHE[path] = {"path": path, "sha256": sha(data), "bytes": len(data)}
    return data


def load(path):
    return json.loads(frozen(path))


def source(path, fields, units, transformations=None):
    if path not in CACHE:
        frozen(path)
    return dict(CACHE[path], fields=fields, sample_units=units,
                transformations=transformations or [])


def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def write(path, data):
    assert path in OWNED and path not in TREE, f"Unauthorized output: {path}"
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {"path": path, "sha256": sha(data), "bytes": len(data)}


def md(headers, rows):
    assert all(len(row) == len(headers) for row in rows)
    cells = lambda row: "| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |"
    return "\n".join([cells(headers), cells(["---"] * len(headers)), *map(cells, rows)]) + "\n"


def pct(v, places=3):
    return f"{100*v:.{places}f}"


def ci(v, places=3):
    return "–".join(pct(x, places) for x in v)


def wilson(k, n):
    z = 1.959963984540054
    den = 1 + z*z/n
    center = (k/n + z*z/(2*n))/den
    half = z*math.sqrt(k/n*(1-k/n)/n + z*z/(4*n*n))/den
    return [max(0, center-half), min(1, center+half)]


def pval(b, c):
    return min(1, 2 * sum(math.comb(b+c, i) for i in range(min(b, c)+1)) / 2**(b+c))


def near(a, b):
    assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (a, b)


def join_rows(reference, candidate):
    r = {x["seed"]: bool(x["success"]) for x in reference}
    c = {x["seed"]: bool(x["success"]) for x in candidate}
    assert r.keys() == c.keys() and len(r) == len(reference) == len(candidate)
    order = [(True, True), (True, False), (False, True), (False, False)]
    return [sum((r[s], c[s]) == pair for s in r) for pair in order]


def validate_numbers(data):
    """Recheck published arithmetic from saved records, never execute experiments."""
    variants = {v["variant"]: v for v in data[2]["variants"]}
    for v in variants.values():
        assert v["successes"] == sum(x["success"] for x in v["per_seed"])
        assert v["n"] == len(v["per_seed"]) == 100
        for a, b in zip(wilson(v["successes"], v["n"]), v["wilson95"]): near(a, b)
    for pair in data[2]["paired_comparisons"] + [data[2]["additional_exploratory_comparison"]]:
        counts = join_rows(variants[pair["reference"]]["per_seed"], variants[pair["candidate"]]["per_seed"])
        assert counts == pair["transition_counts"]
        near(pval(counts[1], counts[2]), pair["exact_two_sided_mcnemar_p"])
        near(100*(counts[2]-counts[1])/sum(counts), pair["candidate_minus_reference_pp"])
    for row in data[3]["rows"]:
        assert sum(row["exclusive_outcomes"].values()) == row["n"] == 100
        assert row["exclusive_outcomes"]["unknown"] == 0
        assert row["successes"] == sum(x["success"] for x in row["per_seed"])
        for a, b in zip(wilson(row["successes"], 100), row["wilson95"]): near(a, b)
    for pop in ("inspected_fixed", "fresh"):
        rows = [x for x in data[4]["per_model_rows"] if x["population"] == pop]
        assert len(rows) == 5
        for metric, s in data[4]["across_model_seed"][pop].items():
            mean = sum(x[metric] for x in rows)/5
            sd = math.sqrt(sum((x[metric]-mean)**2 for x in rows)/4)
            near(mean, s["mean"]); near(sd, s["sample_standard_deviation"])
    for phase in ("phase4", "phase5"):
        for row in data[5][phase]["variants"]:
            for a, b in zip(wilson(row["full_task_successes"], row["episodes"]), row["full_task_wilson95"]): near(a, b)
        for pair in data[5][phase]["paired_comparisons"].values():
            t = pair["transition_counts"]
            assert sum(t.values()) == pair["matched_environment_seeds"]
            keys = ("control_only_succeeds", "VLA_only_succeeds") if phase == "phase4" else ("clean_only_succeeds", "corrupted_only_succeeds")
            near(pval(t[keys[0]], t[keys[1]]), pair["exact_two_sided_mcnemar_p"])


def emit(n, stem, title, caption, body, data, provenance, layout, corrections):
    sources = []
    for old in provenance["sources"]:
        current = source(old["path"], old.get("fields", []), old.get("sample_units", old.get("units", "see frozen source")), old.get("transformations", []))
        assert current["sha256"] == old["sha256"], old["path"]
        sources.append(current)
    for path, fields, units in [
        (f"{OLD}/{NAMES[n]}.json", ["entire frozen numerical record"], "original units retained"),
        (f"{OLD}/{NAMES[n]}.provenance.json", ["sources", "statistics", "caption", "limitations"], "provenance chain"),
        ("paper/mise-manuscript-v0.3.md", [f"Draft tables: Table {n}", "Results", "Discussion", "Limitations"], "corrected interpretation"),
        ("paper/manual-review-findings-v0.3.md", ["Six-table review", "Must fix"], "layout and target-label corrections"),
        ("docs/research/paper-statistical-audit.md", ["Units, dependence and denominators", "Interval and matched-test conventions"], "statistical interpretation"),
        ("docs/research/paper-claim-ledger.md", ["SUPPORTED", "SUPPORTED WITH QUALIFICATION", "NOT SUPPORTED"], "claim boundaries"),
    ]:
        sources.append(source(path, fields, units))
    full = "\n\n".join(["# " + title, caption, body.strip(),
        f"Full precision and source selectors: [{stem}.json]({stem}.json) and [provenance]({stem}.provenance.json). "
        "Descriptive republication of frozen records; no new experiments."]) + "\n"
    record = {"schema": "mise.publication.table.v0.4", "version": "0.4", "base_commit": BASE,
        "title": title, "caption": caption, "original_table_number": n,
        "disposition": "main" if stem in MAIN.values() else "supplementary",
        "layout": layout, "interpretation_corrections": corrections,
        "numerical_data": data, "precision": "Full original precision retained; rounding is display-only."}
    outputs = [write(f"{OUT}/{stem}.md", full.encode()), write(f"{OUT}/{stem}.json", dump(record))]
    manifest = {"schema": "mise.publication.table-provenance.v0.4", "version": "0.4",
        "base_commit": BASE, "asset": stem, "title": title, "caption": caption,
        "new_experiments": False, "sources": sources,
        "generator": {"path": HERE, "sha256": sha((ROOT/HERE).read_bytes())},
        "statistics": "Frozen Wilson 95% marginal intervals; exact two-sided matched McNemar; study-specific multiplicity only. Model SD is sample SD, not CI.",
        "transformations": ["Verify input Git blobs and prior SHA-256; retain original full-precision data.",
                            "Reflow prose and table blocks; compact selected main rows without pooling observations.",
                            "Recheck saved recovery pairing, Wilson intervals, model means/SD, and matched p values.",
                            *corrections],
        "layout": layout, "outputs": outputs,
        "limitations": ["Markdown has no intrinsic typeset dimensions; placement recommendations require author-review PDF proofing.",
                        "No prospective statistical status is created by this publication-only reconstruction."]}
    manifest_output = write(f"{OUT}/{stem}.provenance.json", dump(manifest))
    INVENTORY.append({"title": title, "caption": caption, "stem": f"{OUT}/{stem}",
        "disposition": record["disposition"], "layout": layout, "outputs": outputs + [manifest_output]})


def main():
    manuscript = frozen("paper/mise-manuscript-v0.3.md").decode()
    data = {n: load(f"{OLD}/{name}.json") for n, name in NAMES.items()}
    prov = {n: load(f"{OLD}/{name}.provenance.json") for n, name in NAMES.items()}
    validate_numbers(data)
    layout = lambda cols, width=180: {"recommended_width_mm": width, "maximum_columns": cols,
        "body_font_pt_minimum_target": 9, "font_policy": "Wrap text or paginate blocks; never shrink text to force fit.",
        "status": "Reflowed Markdown; final PDF/typeset fit remains unmeasured in this no-PDF phase."}
    corrections = {
      1: ["Research-only readiness/dwell remains separate from production VLA and controller."],
      2: ["Historical exploratory matched evidence; archived records do not establish preregistration.",
          "Direct-only/cautious-only restrict the whole registry, including removal of default fork correction; not isolated ranking ablations."],
      3: ["Wilson 95% intervals are marginal; selected mechanism cases are not independent population samples."],
      4: ["Different-phase-image values retain the original image's phase target; not accuracy against replacement-image labels.",
          "Matching command target is recorded source-controller phase; incompatible command target is WAIT 0.",
          "Success-conditioned fresh 24/25 trajectory population and model-versus-trajectory SD remain explicit."],
      5: ["Candidate-minus-reference paired direction; separate ten-test clean and two-test contrast Holm families.",
          "Strong zero downstream physical failures is early-stop truncation, not improved physical reliability.",
          "All strong predictions 1,1,2,2: lag behind executor progress, not temporal backwards prediction."],
      6: ["Legacy contaminated-objective model only; no corrected-model accuracy or robot throughput claim."]}

    # Main T2: paired evidence, not a repetition of Figure A's marginal rates.
    t2 = data[2]
    variants = {x["variant"]: x for x in t2["variants"]}
    rows = []
    for pair in t2["paired_comparisons"]:
        t = pair["transition_counts"]
        rows.append([variants[pair["reference"]]["label"], f"{sum(t[:2])} → {sum((t[0],t[2]))}",
                     f"{t[2]} / {t[1]}", f"+{pair['candidate_minus_reference_pp']:.0f}", f"{pair['exact_two_sided_mcnemar_p']:.6g}"])
    cap2 = "Matched full-task recovery evidence on 100 environment seeds (2001–2100), comparing each reference condition with the adaptive registry. Gains/losses count adaptive-only/reference-only successes; Δ is adaptive minus reference in percentage points. Exact two-sided McNemar p values are historical exploratory tests, without a prospectively frozen multiplicity family."
    body = md(["Reference → adaptive", "Successes / 100", "Gains / losses", "Δ (pp)", "Exact p"], rows)
    body += "\nAdaptive succeeds on 96/100 (Wilson 95% CI 90.163–98.434%); no recovery and blind retry each succeed on 15/100 (9.306–23.284%). Full marginal intervals, all four-cell paired counts, attempts, and the additional exploratory direct→cautious comparison are retained in [Supplementary Table S2](table-s2-recovery.md). Registry restrictions also remove the default fork correction, so they do not isolate ranking alone. A nonsignificant cautious-versus-adaptive comparison is not equivalence.\n"
    emit(2, MAIN[2], "Table 2. Paired recovery effects", cap2, body,
         {"comparisons": t2["paired_comparisons"], "marginal_variants": [{k:v for k,v in x.items() if k != "per_seed"} for x in t2["variants"]]}, prov[2], layout(5), corrections[2])

    # Main T4: two populations with explicit nested denominators, three metrics.
    t4 = data[4]
    pop_rows = []
    metric_rows = []
    for p in t4["populations"]:
        name = "Inspected fixed" if p["population"] == "inspected_fixed" else "Fresh nominal"
        pop_rows.append([name, f"{p['represented_trajectories']} / {p['planned_trajectories']}",
                         f"{p['unique_images']:,}", f"{p['dependent_frame_command_examples']:,}"])
        stats = t4["across_model_seed"][p["population"]]
        metric_rows.append([name] + [f"{pct(stats[k]['mean'])} ± {pct(stats[k]['sample_standard_deviation'])}"
                                       for k in ("accuracy", "macro_recall", "macro_f1")])
    cap4 = "Corrected task-specific progress classification in two test populations. Metrics are percentages reported as mean ± sample SD across five frozen training seeds (42, 123, 2026, 3407, 7777); SD is in percentage points, not a confidence interval. The same models share each population, and each image contributes three dependent command examples. These are classifier scores, not physical task success."
    body = md(["Population", "Represented / attempted trajectories", "Images", "Frame–command records"], pop_rows)
    body += "\n" + md(["Population", "Accuracy (%)", "Macro recall (%)", "Macro F1 (%)"], metric_rows)
    body += "\nThe fixed test was already inspected and represents only four trajectories; failed source 62001 is absent. Fresh collection remains success-conditioned within the same bounded task distribution: failed source 8024 contributes no classifier records. Across fresh sources, each model has 0/24 all-example-perfect trajectories (Wilson 95% CI 0–13.798%), not 0/24 successful robot tasks. Full model rows, corrected image/language target definitions, interventions, exact identity checks, and separate trajectory variation are in [Supplementary Table S4](table-s4-vla.md).\n"
    emit(4, MAIN[4], "Table 4. Classifier populations and model variation", cap4, body,
         {k:t4[k] for k in ("model_seeds", "populations", "across_model_seed", "trajectory_variation_separate_unit")}, prov[4], layout(4), corrections[4])

    # Main T5: preserve marginal Wilson intervals and the matched test families.
    cap5 = "Physical task success and paired tests in two separate matched simulation studies. Clean integration uses 50 environments (9001–9050), two controls, and five VLA checkpoints; targeted gate-input contrast uses 30 environments (9101–9130) and checkpoint 2026 only. Wilson 95% intervals describe marginal success rates, not paired effects. No model–environment pooling or equivalence claim is made."
    body = md(["Study / condition", "Physical successes", "Wilson 95% (%)", "Gate-stop episodes"], [
      ["Clean: each of 7 variants", "47/50", "83.783–97.939", "0/50"],
      ["Contrast: ungated, clean, moderate (each)", "29/30", "83.330–99.409", "0/30"],
      ["Contrast: strong", "0/30", "0.000–11.351", "30/30"]])
    body += "\n" + md(["Paired comparison", "Gains / losses", "Δ (pp)", "Exact p", "Holm p"], [
      ["Each VLA − each clean control (10 tests)", "0 / 0", "0.000", "1", "1"],
      ["Moderate − clean (contrast study)", "0 / 0", "0.000", "1", "1"],
      ["Strong − clean (contrast study)", "0 / 29", "−96.667", "3.72529 × 10⁻⁹", "7.45058 × 10⁻⁹"]])
    body += "\nGains/losses are candidate-only/reference-only physical successes; Δ is candidate minus reference. Exact two-sided McNemar tests use shared seeds. Holm families contain ten learned-versus-control comparisons in the clean study and two corrupted-versus-clean comparisons in the contrast study; the families are not pooled. Moderate and strong contrast factors are 0.5 and 0.25; the controller image is unchanged.\n\nStrong produces 30 pre-handoff gate stops but 29 additional failures because clean already fails seed 9111. Unreached later phases are not successful; their absence of physical-failure labels is truncation, not safer or more reliable manipulation. Clean failures 9004, 9007, and 9043 are shared physical-handoff certification failures, not gate errors. Complete variant rows, all paired tuples, route counts, integrity counts, and timing scope are retained in [Supplementary Table S5](table-s5-closed-loop.md).\n"
    emit(5, MAIN[5], "Table 5. Matched clean and contrast evidence", cap5, body, data[5], prov[5], layout(5), corrections[5])

    # S1: replace six prose-heavy columns with nine two-column records.
    body = ""
    for row in data[1]["rows"]:
        body += f"## {row[0]}\n\n" + md(["Field", "Responsibility / boundary"], list(zip(data[1]["headers"][1:], row[1:]))) + "\n"
    emit(1, STEMS[1], "Supplementary Table S1. Expanded component responsibilities", "Information and authority boundaries in the frozen simulated system. The learned classifier estimates phase; deterministic authorization and registered camera-guided motor skills execute the task. Privileged physical state is reserved for independent evaluation/audit, not policy feedback. Readiness/dwell is a separate research intervention, not part of the frozen VLA controller. No statistical population is implied by these definitions.", body, data[1], prov[1], layout(2), corrections[1])

    # S2: corrected v0.3 prose plus all numerical records; no v0.2 target notes.
    body = manuscript.split("### Table 2. Matched recovery and candidate ablation\n", 1)[1].split("### Table 3.", 1)[0].strip()
    body = re.sub(r"\n\[Standalone table\].*", "", body)
    emit(2, STEMS[2], "Supplementary Table S2. Complete recovery and registry comparisons", cap2 + " Marginal rate intervals use Wilson 95%; all conditions reuse the same environments. This expands main Table 2 without creating new observations.", body, data[2], prov[2], layout(4), corrections[2])

    # S3: transpose the eleven-column taxonomy into five-column blocks.
    body = ""
    cats = [("success", "Success"), ("physical_handoff_only", "Handoff only"), ("spoon_placement", "Spoon placement"),
            ("unreachable_grasp", "Unreachable grasp"), ("rgb_visibility", "RGB visibility"), ("fork_correction_exhausted", "Fork correction exhausted"),
            ("forbidden_collision", "Collision"), ("fork_placement_and_handoff", "Fork placement + handoff"), ("unknown", "Unknown")]
    for variant, label in [("normal_rgb", "Normal RGB controller"), ("visibility_fallback", "Privileged visibility fallback")]:
        rows = sorted([r for r in data[3]["rows"] if r["variant"] == variant], key=lambda x:x["severity"])
        if not rows and variant == "visibility_fallback":
            rows = sorted([r for r in data[3]["rows"] if r["variant"] != "normal_rgb"], key=lambda x:x["severity"])
        assert len(rows) == 4
        body += f"## {label}\n\n"
        body += md(["Severity", "Successes / 100", "Wilson 95% (%)", "Fallback episodes / calls"], [[f"{r['severity']}×", r["successes"], ci(r["wilson95"]), f"{r['fallback_episodes']} / {r['fallback_calls']}"] for r in rows])
        body += "\n" + md(["Exclusive outcome count", "1×", "2×", "3×", "4×"], [[label]+[r["exclusive_outcomes"][key] for r in rows] for key,label in cats]) + "\n"
    body += "Success plus mutually exclusive terminal-failure categories sums to 100 at every severity in each condition. These endpoint categories are not a complete causal accounting of all within-trajectory problems. No normal/fallback per-seed success discordance occurs at any severity (paired exact p=1); this is not equivalence or proof of identical execution. The privileged diagnostic is not deployable perception.\n\n"
    body += md(["Selected diagnostic", "Case unit / denominator", "Recorded mechanism counts"], [
      ["Fork recovery", "36 seed–severity cases; 28 seeds; 72 handler events", "36 schedules; 36 already-attempted rejections"],
      ["Handoff", "50 seed–severity cases; 28 seeds", "39 absent retention after release; 8 retention not certified; 3 no dual grasp"]])
    body += "\nSelected cases reuse seeds across severity and are conditioned on failure; counts are not population prevalence estimates. The severity seed block 3001–3100 differs from nominal recovery seeds 2001–2100. Readiness and the failed dwell confirmation remain distinct studies, not additional rows of these selected diagnostics.\n"
    emit(3, STEMS[3], "Supplementary Table S3. Complete severity and failure accounting", "Four jointly scaled physical-scene perturbation severities and a paired privileged-visibility diagnostic, each with 100 episodes on the same seeds 3001–3100. Integer failure columns count episodes; marginal intervals are Wilson 95%. Reusing seeds across severities does not create 400 independent environments. Selected fork/handoff trace counts below use separate failure-conditioned denominators.", body, data[3], prov[3], layout(5), corrections[3])

    # S4: separate metric, image, and language blocks; full precision in JSON.
    body = ""
    for pop, label in [("inspected_fixed", "Previously inspected fixed test"), ("fresh", "Fresh nominal holdout")]:
        rows = [r for r in t4["per_model_rows"] if r["population"] == pop]
        stats = t4["across_model_seed"][pop]
        body += f"## {label}\n\n"
        p = next(p for p in t4["populations"] if p["population"] == pop)
        body += f"{p['represented_trajectories']} represented / {p['planned_trajectories']} attempted trajectories; {p['unique_images']:,} images; {p['dependent_frame_command_examples']:,} dependent frame–command examples per model.\n\n"
        for headers, fields in [
          (["Training seed", "Accuracy (%)", "Macro recall (%)", "Macro F1 (%)"], ["accuracy", "macro_recall", "macro_f1"]),
          (["Training seed", "Original-image agreement (%)", "Swapped-image agreement (%)", "Drop (pp)"], ["normal_full_task_accuracy", "different_phase_image_accuracy", "visual_causal_drop"]),
          (["Training seed", "Matching command (%)", "Incompatible → WAIT (%)", "Both correct (%)"], ["matching_command_accuracy", "blocked_command_accuracy", "paired_command_switch_accuracy"]),
        ]:
            table_rows = [[r["training_seed"]]+[pct(r[f]) for f in fields] for r in rows]
            table_rows.append(["Model mean ± sample SD"]+[f"{pct(stats[f]['mean'])} ± {pct(stats[f]['sample_standard_deviation'])}" for f in fields])
            body += md(headers, table_rows) + "\n"
    body += "Image intervention: the same broad command is paired with the original or a different execution-phase image, using 555 image pairs/model on fixed data and 3,360/model on fresh data. Both scores retain the original image's controller-phase target. Swapped-image agreement is not accuracy against the replacement image's phase. Drop is original minus swapped agreement, not an independent paired causal-effect estimate.\n\nLanguage intervention: on the same image, matching commands target the recorded source-controller phase; incompatible commands target WAIT class 0. ‘Both correct’ requires both predictions correct. There are 555 or 3,360 image pairs/model, not 1,665 or 10,080 independent pairs. Fixed templates do not establish arbitrary language understanding.\n\n"
    body += "The fixed test was previously inspected; failed source 62001 is unrepresented. Fresh collection attempted 25 sources, represents 24 successful sources, and retains failed 8024 in collection accounting with zero classifier examples. Exact image-hash/path/trajectory-seed/recorded-command overlap checks against all original splits are zero; this does not exclude visually similar trajectories. Corrected models use train-only objective statistics; contaminated legacy-checkpoint scores are excluded.\n\n"
    tv = t4["trajectory_variation_separate_unit"]["across_independent_trajectory_mean_accuracy"]
    body += f"Separate trajectory unit: 24 five-model-mean accuracies have mean {pct(tv['mean'],6)}%, sample SD {pct(tv['sample_standard_deviation'],6)} pp, and range {pct(tv['minimum'],6)}–{pct(tv['maximum'],6)}%. Each model has 0/24 all-example-perfect trajectories; the all-five-perfect criterion is also 0/24 (Wilson 95% CI 0–13.798%). This is classification perfection, not task success. No independent-frame significance test or pooled model/frame CI is reported.\n"
    emit(4, STEMS[4], "Supplementary Table S4. Complete classifier and intervention records", cap4 + " The following split blocks preserve all per-model metrics and bounded interventions, with original-label agreement explicitly distinguished from replacement-label correctness.", body, t4, prov[4], layout(4), corrections[4])

    # S5: corrected v0.3 notes, compact headers, and the complete saved JSON.
    body = manuscript.split("### Table 5. Matched closed-loop integration and targeted contrast\n", 1)[1].split("### Table 6.", 1)[0].strip()
    body = re.sub(r"\n\[Standalone table\].*", "", body)
    body = body.replace("| Eligible / completed / reject decisions |", "| Gate decisions E / C / R |")
    body = body.replace("| Physical/controller failures |", "| Physical failures† |")
    body = body.replace("Inference latency is kept in Figure E and the full-precision companion JSON", "Inference latency is retained in the supplementary latency assets and the full-precision companion JSON")
    body += "\n\nGate routes E / C / R mean eligible-phase acceptance / completed-progress acceptance / rejection. Counts are reached decisions, not independent environments. ‘Physical failures’ is the retained physical/controller endpoint category; †the strong zero is right-truncated before handoff. All strong prediction sequences are 1, 1, 2, 2 at eligible phases 1–4: lag relative to completed phase 3, not a temporal decrease in predictions.\n"
    emit(5, STEMS[5], "Supplementary Table S5. Complete matched closed-loop records", cap5 + " All seven clean variants, four contrast variants, and all registered pairwise tests are retained; this expands Table 5 without increasing the independent sample sizes.", body, data[5], prov[5], layout(6), corrections[5])

    # S6: split timing from hardware/context; do not repeat nine wide columns.
    t6 = data[6]
    body = md(["Device", "Mean (ms)", "Median (ms)", "95th percentile (ms)"], [[r["device_requested"]]+[f"{r[k]:.6f}" for k in ("latency_mean_ms", "latency_p50_ms", "latency_p95_ms")] for r in t6["results"]])
    body += "\n" + md(["Device", "Recorded hardware", "Execution device", "Precision hint"], [[r["device_requested"], r["full_device_name"], ", ".join(r["execution_devices"]) if isinstance(r["execution_devices"],list) else r["execution_devices"], {"<Type: 'float32'>":"FP32", "<Type: 'float16'>":"FP16"}[r["inference_precision_hint"]]] for r in t6["results"]])
    body += "\n" + md(["Device", "Compile time (s)", "Performance hint", "Warmup / timed calls"], [[r["device_requested"], f"{r['compile_seconds']:.6f}", r["performance_hint"], f"{r['warmup_iterations']} / {r['benchmark_iterations']}"] for r in t6["results"]])
    body += f"\nPlatform: {t6['platform']}. OpenVINO: {t6['openvino_version']}. Precision hints do not establish every operator's effective precision. Input acquisition, preprocessing, simulation, and motor execution are excluded; these timings are not directly comparable to synchronized CUDA gate timings including preprocessing. The exported model is the historical prototype with globally weighted training labels, not one of the corrected five research checkpoints. No clean held-out accuracy, robot throughput, end-to-end speedup, or across-machine confidence interval is claimed. Full checkpoint/IR identities are retained in the JSON and provenance.\n"
    emit(6, STEMS[6], "Supplementary Table S6. Historical Intel component timing", "Prepared-input classifier inference on one recorded Windows machine using CPU, integrated GPU, and NPU. Each device has 30 warmup calls and 300 timed calls; means/quantiles are descriptive milliseconds, not independent deployment trials. This is a legacy-model component-deployment record, not current-model accuracy or real-robot validation.", body, t6, prov[6], layout(4), corrections[6])
    write(f"{OUT}/table-inventory.json", dump({"schema": "mise.publication.table-inventory.v0.4", "base_commit": BASE,
        "tables": INVENTORY, "tables_total": 9, "main_tables": 3, "supplementary_tables": 6,
        "verified_frozen_input_files": len(CACHE), "generator": {"path": HERE, "sha256": sha((ROOT/HERE).read_bytes())},
        "no_experiments": True, "no_pdf": True}))
    print(json.dumps({"status": "PASS", "tables": len(INVENTORY), "outputs": len(OWNED), "verified_frozen_inputs": len(CACHE)}, sort_keys=True))


if __name__ == "__main__":
    main()
