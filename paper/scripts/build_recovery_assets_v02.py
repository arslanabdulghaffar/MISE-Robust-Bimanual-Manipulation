"""Build Figures A/B and Tables 2/3 from frozen records; no robotics imports.

Run from any directory: python3 paper/scripts/build_recovery_assets_v02.py
Only new publication assets under paper/{figures,tables}/v0.2 are written.
"""
from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
import re

import numpy as np
import yaml

from publication_common_v02 import (
    ROOT, BASE_SHA, VERSION, PALETTE, configure_style, frozen_bytes, load_json,
    source, save_figure, save_table, sha256, wilson, paired, table_md, _output,
)

GENERATOR = "paper/scripts/build_recovery_assets_v02.py"
HELPER = "paper/scripts/publication_common_v02.py"
R = "artifacts/research/"
RECOVERY = R + "recovery_comparison_100.json"
ABLATION = R + "recovery_candidate_ablation_100.json"
SEVERITY = R + "robustness_severity_100.json"
VISIBILITY = R + "perception_visibility_ceiling_100.json"
FORK = R + "fork_recovery_trace.json"
HANDOFF = R + "handoff_trace.json"
READY_DEV = R + "handoff_proprioception_dev_2x.json"
READY_CONFIRM = R + "handoff_readiness_confirm_100.json"
READY_SUMMARY = R + "handoff_readiness_confirm_summary.json"
THRESHOLD = "eval/research/handoff_readiness_threshold.yaml"
DWELL_DEV = R + "handoff_stability_dwell_dev_20.json"
DWELL_DEV_ANALYSIS = R + "handoff_stability_dwell_dev_20_analysis.json"
DWELL_CONFIRM = R + "handoff_dwell_confirm_100.json"
DWELL_CONFIRM_ANALYSIS = R + "handoff_dwell_confirm_100_analysis.json"
DWELL_PROTOCOL = "eval/research/handoff_dwell_confirm_protocol.yaml"

STATISTICS = {
    "binomial_interval": "Two-sided 95% Wilson score interval, z=1.959963984540054; marginal rates only.",
    "paired_test": "Exact two-sided McNemar: min(1, 2*BinomialCDF(min(b,c); b+c, 0.5)); p=1 when b+c=0.",
    "pairing": "Join unique integer scene seeds within each study; no matching across different study blocks.",
    "effect": "100*(candidate_only-reference_only)/matched_n, percentage points.",
    "precision": "JSON retains Python float precision; only displayed labels are rounded.",
    "sampling": "Episode-level rates; repeated severity conditions are not independent new seeds. No intervals for selected diagnostic cases/events.",
}
FAILURE_KEYS = [
    "physical_handoff_only", "spoon_placement", "unreachable_grasp", "rgb_visibility",
    "fork_correction_exhausted", "forbidden_collision", "fork_placement_and_handoff",
]
FAILURE_LABELS = [
    "Handoff only", "Spoon placement", "Unreachable grasp", "RGB visibility",
    "Fork correction\nexhausted", "Collision", "Fork placement\n+ handoff",
]
EXACT_FAILURES = {
    "Independent evaluation failed: physical_handoff": "physical_handoff_only",
    "Independent evaluation failed: placement:spoon": "spoon_placement",
    "Independent evaluation failed: forbidden_collision": "forbidden_collision",
    "No untried feasible fork correction fits the instruction and episode budgets.": "fork_correction_exhausted",
    "The spoon is not sufficiently visible in RGB.": "rgb_visibility",
    "The fork is not sufficiently visible in RGB.": "rgb_visibility",
    "Independent evaluation failed: placement:fork, physical_handoff": "fork_placement_and_handoff",
}


def unique_rows(rows, expected_seeds=None):
    indexed = {r["seed"]: r for r in rows}
    assert len(indexed) == len(rows), "Duplicate seed"
    if expected_seeds is not None:
        assert set(indexed) == set(expected_seeds)
    return indexed


def rate_record(k, n):
    return {"successes": k, "n": n, "rate": k/n, "wilson95": wilson(k, n)}


def shown_rate(record):
    low, high = record["wilson95"]
    return f'{record["successes"]}/{record["n"]} ({100*record["rate"]:.1f}%; {100*low:.1f}–{100*high:.1f})'


def shown_p(p):
    return f"{p:.3g}" if p < .001 else f"{p:.6g}"


def provenance(sources, caption, limitations, **extra):
    return {
        "generator": {"path": GENERATOR, "sha256": sha256(ROOT / GENERATOR)},
        "helper": {"path": HELPER, "sha256": sha256(ROOT / HELPER)},
        "sources": sources, "statistics": STATISTICS, "caption": caption,
        "limitations": limitations,
        "software": {"numpy": np.__version__, "matplotlib": __import__("matplotlib").__version__},
        "frozen_input_verification": "Every input compared byte-for-byte with the declared frozen Git tree before use.",
        **extra,
    }


def figure_bundle(fig, stem, data, markdown, prov):
    """Figure-specific exact data and readable caption join image hashes in manifest."""
    out = ROOT / "paper/figures/v0.2"
    paths = [out / f"{stem}.data.json", out / f"{stem}.md"]
    _output(paths[0], (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode())
    _output(paths[1], (markdown.rstrip()+"\n").encode())
    prov["supporting_outputs"] = [
        {"path": p.relative_to(ROOT).as_posix(), "sha256": sha256(p), "bytes": p.stat().st_size}
        for p in paths
    ]
    save_figure(fig, stem, prov)


def recovery_data():
    comparison, ablation = load_json(RECOVERY), load_json(ABLATION)
    order = ["none", "blind_retry", "direct_only", "cautious_only", "adaptive"]
    variants = {**comparison["variants"], **ablation["variants"]}
    labels = {"none": "No recovery", "blind_retry": "Blind retry",
              "direct_only": "Direct-only registry", "cautious_only": "Cautious-only registry",
              "adaptive": "Adaptive registry"}
    records = []
    for key in order:
        raw = variants[key]
        rows = raw["results"]
        unique_rows(rows, range(2001, 2101))
        assert not any(r["direct_object_write"] for r in rows)
        k = sum(r["success"] for r in rows)
        assert k == raw["successes"] and len(rows) == raw["total"]
        record = {"variant": key, "label": labels[key], **rate_record(k, len(rows)),
                  "recovery_attempts": sum(r["recovery_attempts"] for r in rows),
                  "source": RECOVERY if key in comparison["variants"] else ABLATION,
                  "per_seed": [{"seed": r["seed"], "success": r["success"],
                                "recovery_attempts": r["recovery_attempts"]} for r in rows]}
        assert np.allclose(record["wilson95"], raw["wilson95"], atol=1e-15, rtol=0)
        records.append(record)
    pairs = []
    for reference in order[:-1]:
        result = paired(variants[reference]["results"], variants["adaptive"]["results"])
        pairs.append({"reference": reference, "candidate": "adaptive", **result})
    additional = {"reference": "direct_only", "candidate": "cautious_only",
                  **paired(variants["direct_only"]["results"], variants["cautious_only"]["results"])}
    assert [r["successes"] for r in records] == [15, 15, 86, 93, 96]
    assert [r["transition_counts"] for r in pairs] == [[15,0,81,4], [15,0,81,4], [86,0,10,4], [93,0,3,4]]
    assert additional["transition_counts"] == [85,1,8,6]
    return {"schema": "mise.publication.recovery.v0.2", "seed_range": [2001, 2100],
            "unit": "Matched full-task scene episode", "variants": records,
            "paired_comparisons": pairs, "additional_exploratory_comparison": additional,
            "multiplicity": "Historical exploratory comparisons; no prospectively registered family or adjusted superiority claim."}


def failure_category(row):
    if row["success"]:
        assert row["failure"] is None
        return "success"
    message = row["failure"]
    if message in EXACT_FAILURES:
        return EXACT_FAILURES[message]
    if re.fullmatch(r"No reachable downward grasp pose at \[[^\]]+\]", message or ""):
        return "unreachable_grasp"
    raise ValueError(f"Unclassified terminal outcome: {message!r}")


def robustness_data():
    normal, fallback = load_json(SEVERITY), load_json(VISIBILITY)
    records, comparisons = [], []
    for severity in range(1, 5):
        key = f"{severity}.0x"
        for variant, dataset in [("normal_rgb", normal), ("privileged_visibility_fallback", fallback)]:
            raw = dataset["variants"][key]
            rows = raw["results"]
            unique_rows(rows, range(3001, 3101))
            assert not any(r["direct_object_write"] for r in rows)
            counts = Counter(failure_category(r) for r in rows)
            counts = {k: counts[k] for k in ["success", *FAILURE_KEYS, "unknown"]}
            assert sum(counts.values()) == 100 and counts["unknown"] == 0
            assert counts["success"] == raw["successes"]
            fallback_counts = [r.get("localization_counts", {}).get("oracle_fallback", 0) for r in rows]
            episodes_using = sum(c > 0 for c in fallback_counts)
            calls = sum(fallback_counts)
            if variant != "normal_rgb":
                assert episodes_using == raw["episodes_using_oracle_fallback"]
                assert calls == raw["oracle_fallback_calls"]
            records.append({"severity": severity, "variant": variant,
                            **rate_record(counts["success"], len(rows)), "exclusive_outcomes": counts,
                            "recovery_attempts": sum(r["recovery_attempts"] for r in rows),
                            "fallback_episodes": episodes_using, "fallback_calls": calls,
                            "per_seed": [{"seed": r["seed"], "success": r["success"],
                                          "category": failure_category(r), "failure": r["failure"]} for r in rows]})
        comparisons.append({"severity": severity,
                            **paired(normal["variants"][key]["results"], fallback["variants"][key]["results"])})
    assert [r["successes"] for r in records] == [91,91,62,62,31,31,12,12]
    assert all(r["transition_counts"][1:3] == [0,0] for r in comparisons)
    fork, handoff = load_json(FORK), load_json(HANDOFF)
    fork_cases = [(float(severity), seed) for severity, seeds in fork["cases"].items() for seed in seeds]
    event_counts = Counter((r["preclassification"], r["handler_outcome"]) for r in fork["fork_trace"])
    handoff_counts = Counter(r["classification"] for r in handoff["results"])
    assert len(fork_cases) == 36 and len(set(s for _, s in fork_cases)) == 28
    assert len(fork["fork_trace"]) == 72
    assert event_counts == {("candidate_available", "recovery_scheduled"): 36,
                            ("fork_candidate_already_attempted", "recovery_rejected"): 36}
    assert len(handoff["results"]) == 50 and len(set(r["seed"] for r in handoff["results"])) == 28
    assert handoff_counts == {"B_never_retained_after_A_release": 39,
                              "B_retention_seen_but_not_certified": 8,
                              "B_never_established_dual_grasp": 3}
    diagnostics = {
        "fork": {"selected_seed_severity_cases": len(fork_cases), "unique_seeds": len(set(s for _, s in fork_cases)),
                 "handler_events": len(fork["fork_trace"]),
                 "counts": [{"preclassification": k[0], "handler_outcome": k[1], "events": v} for k,v in sorted(event_counts.items())],
                 "cases": [{"severity": sev, "seed": seed} for sev,seed in fork_cases]},
        "handoff": {"selected_seed_severity_cases": len(handoff["results"]),
                    "unique_seeds": len(set(r["seed"] for r in handoff["results"])),
                    "counts": dict(handoff_counts),
                    "cases": [{"severity": r["severity"], "seed": r["seed"],
                               "classification": r["classification"]} for r in handoff["results"]]},
    }
    return {"schema": "mise.publication.robustness.v0.2", "seed_range": [3001, 3100],
            "unit": "Scene episode within severity; same seeds reused across severity",
            "rows": records, "normal_vs_fallback_paired": comparisons, "diagnostics": diagnostics,
            "taxonomy": {"exact_failure_message_map": EXACT_FAILURES,
                         "unreachable_grasp_rule": "Anchored regex: No reachable downward grasp pose at \\[[^\\]]+\\]",
                         "unknown_policy": "Retain unknown=0 explicitly; abort publication generation if any unmapped failure is encountered."}}


def readiness_data():
    threshold_data = yaml.safe_load(frozen_bytes(THRESHOLD))
    threshold = threshold_data["threshold"]
    assert threshold == 0.003489705660270892 and threshold_data["window_frames"] == 10
    result = {"threshold": threshold, "feature": "receiver_grasp.end_actual_std", "unit": "radians",
              "window_samples": 10, "ddof": 0, "secure_if": "feature <= threshold", "studies": []}
    for label, path, seeds in [("development", READY_DEV, range(3001,3101)),
                               ("confirmation", READY_CONFIRM, range(5001,5101))]:
        raw = load_json(path)
        unique_rows(raw["results"], seeds)
        points, counts = [], Counter()
        for row in raw["results"]:
            if not row["reached_handoff"]:
                continue
            samples = [r["actual_B_gripper"] for r in row["samples"] if r["phase"] == "receiver_grasp"][-10:]
            assert len(samples) == 10
            value = row["phase_features"]["receiver_grasp"]["end_actual_std"]
            assert math.isclose(float(np.std(samples, ddof=0)), value, rel_tol=0, abs_tol=1e-15)
            predicted = value <= threshold
            certified = bool(row["handoff_complete"])
            counts[{(True,True): "tp", (True,False): "fp", (False,True): "fn", (False,False): "tn"}[predicted,certified]] += 1
            points.append({"seed": row["seed"], "feature_rad": value, "certified_handoff": certified,
                           "predicted_secure": predicted, "actual_B_gripper_last_10_rad": samples})
        tp,fp,tn,fn = (counts[k] for k in ["tp","fp","tn","fn"])
        result["studies"].append({"study": label, "episodes_total": len(raw["results"]),
                                 "episodes_reaching_handoff": len(points), "excluded_not_reached": len(raw["results"])-len(points),
                                 "confusion": {k: counts[k] for k in ["tp","fp","tn","fn"]},
                                 "sensitivity": rate_record(tp, tp+fn), "specificity": rate_record(tn, tn+fp),
                                 "balanced_accuracy": .5*(tp/(tp+fn)+tn/(tn+fp)), "points": points})
    assert result["studies"][0]["confusion"] == {"tp":58,"fp":0,"tn":24,"fn":12}
    confirm = result["studies"][1]
    assert confirm["confusion"] == {"tp":56,"fp":0,"tn":27,"fn":10}
    saved = load_json(READY_SUMMARY)
    assert all(confirm["confusion"][k] == saved[k] for k in ["tp","fp","tn","fn"])
    for metric in ["sensitivity", "specificity"]:
        assert confirm[metric]["rate"] == saved[metric]
        assert np.allclose(confirm[metric]["wilson95"], saved[metric+"_wilson95"], atol=1e-15, rtol=0)
    return result


def dwell_data():
    protocol = yaml.safe_load(frozen_bytes(DWELL_PROTOCOL))
    assert protocol["intervention"]["stabilization_dwell_seconds"] == 1.0
    result = []
    for label, path, seed_range in [("development", DWELL_DEV, range(6001,6021)),
                                    ("confirmation", DWELL_CONFIRM, range(7001,7101))]:
        raw = load_json(path)
        by_variant, rates = {}, []
        for variant in ["baseline", "always_dwell", "gated_dwell"]:
            rows = raw["variants"][variant]["results"]
            by_variant[variant] = unique_rows(rows, seed_range)
            assert not any(r["direct_object_write"] for r in rows)
            reached = [r for r in rows if r["reached_handoff"]]
            assert all(not r["handoff_complete"] for r in rows if not r["reached_handoff"])
            rates.append({"variant": variant, "episodes_total": len(rows), "episodes_reaching_handoff": len(reached),
                          "certified_handoff": rate_record(sum(r["handoff_complete"] for r in reached), len(reached)),
                          "full_task": rate_record(sum(r["full_task_success"] for r in rows), len(rows)),
                          "dwell_episodes": sum(r["handoff_dwell_count"] > 0 for r in rows),
                          "per_seed": [{k:r[k] for k in ["seed","reached_handoff","handoff_complete","full_task_success","handoff_dwell_count"]} for r in rows]})
        assert all(by_variant["baseline"][s]["reached_handoff"] == by_variant[v][s]["reached_handoff"]
                   for v in ["always_dwell","gated_dwell"] for s in seed_range)
        pairs = []
        for reference,candidate in [("baseline","gated_dwell"),("baseline","always_dwell"),("gated_dwell","always_dwell")]:
            for endpoint in ["handoff_complete", "full_task_success"]:
                included = [s for s in seed_range if endpoint == "full_task_success" or by_variant[reference][s]["reached_handoff"]]
                reference_rows = [{"seed":s,"success":by_variant[reference][s][endpoint]} for s in included]
                candidate_rows = [{"seed":s,"success":by_variant[candidate][s][endpoint]} for s in included]
                pairs.append({"reference": reference, "candidate": candidate, "endpoint": endpoint,
                              **paired(reference_rows, candidate_rows),
                              "rescued_seeds": [s for s in included if not by_variant[reference][s][endpoint] and by_variant[candidate][s][endpoint]],
                              "lost_seeds": [s for s in included if by_variant[reference][s][endpoint] and not by_variant[candidate][s][endpoint]]})
        result.append({"study": label, "variants": rates, "paired_comparisons": pairs,
                       "reach_mismatches": [], "primary_comparison": pairs[0]})
    assert result[0]["primary_comparison"]["transition_counts"] == [14,0,3,3]
    assert result[1]["primary_comparison"]["transition_counts"] == [66,2,7,18]
    dev_saved, confirm_saved = load_json(DWELL_DEV_ANALYSIS), load_json(DWELL_CONFIRM_ANALYSIS)
    assert result[0]["primary_comparison"]["exact_two_sided_mcnemar_p"] == dev_saved["paired_vs_baseline"]["gated_dwell"]["exact_mcnemar_two_sided_p"]
    saved = confirm_saved["paired_comparisons"]["baseline_vs_gated_dwell"]["handoff"]
    primary = result[1]["primary_comparison"]
    assert primary["exact_two_sided_mcnemar_p"] == saved["exact_two_sided_mcnemar_p"] == .1796875
    assert primary["transition_counts"] == [saved[k] for k in ["both_success","first_only","second_only","both_fail"]]
    return {"dwell_seconds": 1.0, "studies": result,
            "confirmatory_success_rule": "Positive paired effect and exact two-sided p < 0.05",
            "confirmatory_criterion_met": False,
            "historical_seed_reuse": "6001–6002 and 7001–7010 appeared in earlier stress studies; these blocks are not globally unused seeds."}


def recovery_sources():
    return [source(RECOVERY, ["variants.{none,blind_retry,adaptive}.results[*].{seed,success,recovery_attempts,direct_object_write}",
                              "variants.*.{successes,total,wilson95}"], "100 matched scene episodes per arm",
                   ["Sum successes and attempts; join seed for paired transition counts and exact tests."]),
            source(ABLATION, ["variants.{direct_only,cautious_only}.results[*].{seed,success,recovery_attempts,direct_object_write}",
                              "variants.*.{successes,total,wilson95}"], "Same 100 scene seeds; entire candidate-registry ablation",
                   ["Restrict registry, not a randomized comparison of isolated motions; recompute rates and paired transitions."])]


def robustness_sources():
    return [source(SEVERITY, ["variants.*.results[*].{seed,severity,success,failure,recovery_attempts,direct_object_write}"],
                   "100 scene episodes per severity, repeated seeds 3001–3100",
                   ["Exclusive terminal-outcome classification by exact message and one anchored reachability regex."]),
            source(VISIBILITY, ["variants.*.results[*].{seed,success,failure,localization_counts}",
                                "variants.*.{episodes_using_oracle_fallback,oracle_fallback_calls}"],
                   "Same 100 seeds per severity, diagnostic privileged intervention",
                   ["Join normal/fallback seed outcomes; count invoked fallback episodes and calls."]),
            source(FORK, ["cases", "fork_trace[*].{preclassification,handler_outcome}"],
                   "36 selected seed–severity cases, 28 unique seeds, 72 handler events",
                   ["Count saved diagnostic classifications; no prevalence or confidence interval."]),
            source(HANDOFF, ["results[*].{seed,severity,classification}"],
                   "50 selected seed–severity cases, 28 unique seeds",
                   ["Count saved mechanism taxonomy; selected repeated cases are not independent trials."])]


def handoff_sources():
    result = [source(HANDOFF, ["results[*].{seed,severity,classification}"], "50 selected cases over 28 seeds",
                     ["Count the three stored classifications; no inferential intervals."])]
    for path in [READY_DEV, READY_CONFIRM]:
        result.append(source(path, ["results[*].{seed,reached_handoff,handoff_complete}",
                                    "results[*].phase_features.receiver_grasp.end_actual_std",
                                    "results[*].samples[*].{phase,actual_B_gripper}"],
                             "One readiness value per episode reaching handoff, radians",
                             ["Recompute population SD (ddof=0) on final 10 receiver_grasp samples and verify saved feature.",
                              "Apply frozen <= threshold rule; physical certification is offline label, not classifier input."]))
    result += [source(THRESHOLD, ["threshold", "window_frames", "decision_rule", "development", "confirmatory_protocol"],
                      "Frozen scalar readiness threshold in radians", ["No threshold selection or retuning."]),
               source(READY_SUMMARY, ["tp", "fp", "tn", "fn", "sensitivity*", "specificity*"],
                      "93 reached confirmation episodes", ["Cross-check recomputed confusion and Wilson intervals."])]
    for path in [DWELL_DEV, DWELL_CONFIRM]:
        result.append(source(path, ["variants.*.results[*].{seed,reached_handoff,handoff_complete,full_task_success,handoff_dwell_count,direct_object_write}"],
                             "Matched scene episodes; handoff conditional on equal reach, full-task all episodes",
                             ["Confirm reach status identical for all variants and seeds; join successes for exact paired tests."]))
    result += [source(DWELL_DEV_ANALYSIS, ["paired_vs_baseline.gated_dwell"], "20 reached development episodes",
                      ["Cross-check development primary-transition p value."]),
               source(DWELL_CONFIRM_ANALYSIS, ["paired_comparisons.baseline_vs_gated_dwell.handoff", "primary_inferential_result"],
                      "93 reached confirmation episodes", ["Cross-check frozen primary transition counts and p value."]),
               source(DWELL_PROTOCOL, ["intervention", "primary_analysis", "readiness", "population"],
                      "Frozen one-second dwell protocol", ["Report failed prespecified positive-effect plus p<0.05 criterion."])]
    return result


RECOVERY_LIMITS = [
    "Historical development/exploratory recovery evidence, not a prospectively multiplicity-controlled confirmatory family.",
    "Same 100 seeds underlie all recovery arms; rows and paired contrasts are not independent datasets.",
    "Direct-only/cautious-only restrict the complete recovery registry; they do not isolate just one corrective motion.",
    "Frozen archived text records were committed in d9b0291; no rerun was performed for publication.",
]
ROBUSTNESS_LIMITS = [
    "Severity uses seeds 3001–3100, distinct from recovery seeds 2001–2100; 1× 91/100 is not a contradictory estimate of the same paired block as 96/100.",
    "Privileged visibility fallback is diagnostic only; identical binary outcomes do not imply identical trajectories or that vision is irrelevant.",
    "Terminal failure strings are mutually exclusive endpoint categories, not a complete causal accounting of all failures within each trajectory.",
    "Fork and handoff traces are outcome-selected repeated seed–severity cases; no population prevalence or confidence intervals are claimed.",
]
HANDOFF_LIMITS = [
    "The 50-case taxonomy is selected diagnostic evidence over 28 unique seeds, not 50 independent random trials.",
    "Development readiness was used to select the threshold; only the separate 5001–5100 block tests the frozen diagnostic.",
    "Readiness sensitivity/specificity condition on reaching receiver grasp; 7/100 confirmation episodes did not reach it.",
    "The confirmation raw readiness JSON retains a stale development_only flag; study role follows the frozen threshold/protocol and saved confirmation summary.",
    "Zero observed false-secure predictions is not proof of zero risk: specificity Wilson lower bound is 87.5%.",
    "Dwell confirmation failed its prespecified inferential criterion; a useful diagnostic did not establish an effective intervention.",
    "Handoff denominators are 20 development and 93 confirmation reached episodes; full-task denominators are all 20 and 100, respectively.",
    "Dwell seed blocks reuse numeric seeds from older stress studies; they are not globally unused.",
    "The one-second executed-pose closed-gripper dwell is not a regrasp; no post-dwell threshold test, duration tuning, or production-controller change is inferred.",
]


def table_recovery(data):
    rows = [[r["label"], shown_rate(r), r["recovery_attempts"]] for r in data["variants"]]
    pairs = [[p["reference"] + " → adaptive", "/".join(map(str,p["transition_counts"])),
              f'{p["candidate_minus_reference_pp"]:+.1f}', shown_p(p["exact_two_sided_mcnemar_p"])]
             for p in data["paired_comparisons"]]
    extra = data["additional_exploratory_comparison"]
    caption = "Matched recovery and complete candidate-registry ablation on scene seeds 2001–2100 (100 episodes per arm). Marginal intervals are 95% Wilson; all paired p values are exact two-sided McNemar and exploratory."
    markdown = "# Table 2. Matched recovery and candidate ablation\n\n" + caption + "\n\n"
    markdown += table_md(["Arm", "Full-task success (rate; 95% Wilson CI)", "Recovery attempts, total"], rows)
    markdown += "\n\nPaired transitions are **both successful / reference only / adaptive only / neither**.\n\n"
    markdown += table_md(["Paired comparison", "Transitions", "Effect (pp)", "Exact p (unadjusted)"], pairs)
    markdown += (f"\n\nAdditional exploratory direct-only → cautious-only contrast: {extra['transition_counts']} "
                 "in the order **both / direct-only / cautious-only / neither**, "
                 f"{extra['candidate_minus_reference_pp']:+.1f} pp, p={shown_p(extra['exact_two_sided_mcnemar_p'])}. "
                 "This is not a multiplicity-adjusted superiority claim.\n\n")
    markdown += "\n".join("- " + x for x in RECOVERY_LIMITS)
    markdown += "\n\nSources: `" + RECOVERY + "`; `" + ABLATION + "`. Full-precision values and seed-level outcomes are in the companion JSON."
    save_table("table-2-recovery", markdown, data,
               provenance(recovery_sources(), caption, RECOVERY_LIMITS,
                          units="Scene-episode success proportion, total recovery invocations, percentage-point paired effect"))


def table_robustness(data):
    rows = []
    for r in data["rows"]:
        c = r["exclusive_outcomes"]
        rows.append([f"{r['severity']}×", "RGB" if r["variant"] == "normal_rgb" else "Privileged fallback",
                     shown_rate(r), *[c[k] for k in FAILURE_KEYS], f"{r['fallback_episodes']}/{r['fallback_calls']}"])
    caption = "Severity stress and the paired privileged-visibility diagnostic: 100 episodes per row using the same 100 seeds (3001–3100) across severity. Every success and terminal failure is accounted for once."
    markdown = "# Table 3. Robustness, exclusive failures, and selected mechanism diagnostics\n\n" + caption + "\n\n"
    markdown += table_md(["Severity", "Condition", "Success (rate; 95% CI)", "Handoff only", "Spoon placement", "Unreachable grasp",
                          "RGB visibility", "Fork correction exhausted", "Collision", "Fork + handoff", "Fallback episodes/calls"], rows)
    markdown += "\n\nFailure columns are integer episode counts, not rates. Success plus the seven failure columns is 100 in every row; unknown categories = 0. No discordant normal/fallback success outcomes occur at any severity (paired exact p=1); this does not establish equivalence.\n\n"
    fork, hand = data["diagnostics"]["fork"], data["diagnostics"]["handoff"]
    markdown += table_md(["Selected diagnostic", "Case denominator", "Saved mechanism counts"], [
        ["Fork recovery", f"{fork['selected_seed_severity_cases']} seed–severity cases / {fork['unique_seeds']} unique seeds / {fork['handler_events']} handler events", "36 recovery schedules; 36 rejects because that candidate was already attempted"],
        ["Handoff", f"{hand['selected_seed_severity_cases']} seed–severity cases / {hand['unique_seeds']} unique seeds", "39 never retained after donor release; 8 retention seen but not certified; 3 never established dual grasp"],
    ])
    markdown += "\n\n" + "\n".join("- " + x for x in ROBUSTNESS_LIMITS)
    markdown += "\n\nSources: " + "; ".join("`"+p+"`" for p in [SEVERITY,VISIBILITY,FORK,HANDOFF]) + "."
    save_table("table-3-robustness", markdown, data,
               provenance(robustness_sources(), caption, ROBUSTNESS_LIMITS,
                          units="Scene episodes for severity; selected seed–severity cases and handler events for diagnostic block",
                          taxonomy=data["taxonomy"]))


def figure_recovery(recovery, robustness):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5), gridspec_kw={"hspace": .54, "wspace": .40})
    ax = axes[0,0]
    pairs = recovery["paired_comparisons"]
    y = np.arange(len(pairs))
    rescue = [p["transition_counts"][2] for p in pairs]
    loss = [p["transition_counts"][1] for p in pairs]
    ax.barh(y, rescue, color=PALETTE["evaluation"], height=.55, label="Rescued by adaptive")
    ax.barh(y, [-v for v in loss], color=PALETTE["failure"], height=.55, label="Lost by adaptive", hatch="///")
    for i,(gain,lost) in enumerate(zip(rescue,loss)):
        ax.text(gain+1.5, i, f"{gain} rescued / {lost} lost", va="center", fontsize=9)
    ax.set_yticks(y, ["No recovery\n→ adaptive", "Blind retry\n→ adaptive", "Direct-only\n→ adaptive", "Cautious-only\n→ adaptive"])
    ax.invert_yaxis(); ax.set_xlim(0,111)
    ax.set_xlabel("Discordant outcomes / 100 matched seeds")
    ax.set_title("a  Matched changes in full-task success", loc="left", fontweight="bold")
    ax.grid(axis="x", alpha=.2); ax.set_axisbelow(True)
    ax.text(.02,-.30,"Same 100 seeds in every contrast; all tests exploratory.",transform=ax.transAxes, fontsize=9)

    ax = axes[0,1]
    records = [r for r in recovery["variants"] if r["variant"] in ["direct_only","cautious_only","adaptive"]]
    for i,r in enumerate(records):
        rate = 100*r["rate"]; low,high = [100*v for v in r["wilson95"]]
        ax.errorbar(rate, i, xerr=[[rate-low],[high-rate]], fmt=["o","s","D"][i], capsize=4,
                    color=[PALETTE["learned"],PALETTE["deterministic"],PALETTE["evaluation"]][i], markersize=8)
        ax.text(99.5,i,f"{r['successes']}/100",va="center",fontsize=9)
    ax.set_yticks(range(3), ["Direct-only registry", "Cautious-only registry", "Adaptive registry"])
    ax.invert_yaxis(); ax.set_xlim(72,109); ax.set_xticks([75,80,85,90,95,100])
    ax.set_xlabel("Full-task success (%) • 95% Wilson CI")
    ax.set_title("b  Complete candidate-registry ablation", loc="left", fontweight="bold")
    ax.grid(axis="x",alpha=.2); ax.set_axisbelow(True)
    ax.text(.02,-.30,"Adaptive vs cautious-only: 3 rescues, 0 losses; p = 0.25.",transform=ax.transAxes,fontsize=9)

    ax = axes[1,0]
    records = [r for r in robustness["rows"] if r["variant"] == "normal_rgb"]
    x = np.array([r["severity"] for r in records]); means = np.array([100*r["rate"] for r in records])
    low = np.array([100*r["wilson95"][0] for r in records]); high = np.array([100*r["wilson95"][1] for r in records])
    ax.errorbar(x,means,yerr=[means-low,high-means],color=PALETTE["learned"],fmt="o-",capsize=4,markersize=5,zorder=3)
    ax.plot(x,means,color=PALETTE["failure"],marker="s",markersize=10,markerfacecolor="none",linestyle="--",zorder=2)
    for sev,mean,r in zip(x,means,records): ax.text(sev,mean+8,f"{r['successes']}/100",ha="center",fontsize=9)
    ax.set_ylim(0,109); ax.set_xticks(x,[f"{v}×" for v in x]); ax.set_xlabel("Perturbation severity")
    ax.set_ylabel("Full-task success (%) • 95% Wilson CI")
    ax.set_title("c  Stress and privileged visibility diagnostic",loc="left",fontweight="bold")
    ax.legend(handles=[Line2D([0],[0],color=PALETTE["learned"],marker="o",label="Normal RGB"),
                       Line2D([0],[0],color=PALETTE["failure"],marker="s",markerfacecolor="none",linestyle="--",label="Privileged fallback (diagnostic)")],loc="upper right",frameon=False)
    ax.grid(axis="y",alpha=.2)
    ax.text(.02,-.27,"Markers overlap exactly: no paired success changes.\nDifferent seed block from panels a–b; 100 repeated seeds per severity.",transform=ax.transAxes,fontsize=9)

    ax = axes[1,1]
    counts = np.array([[r["exclusive_outcomes"][k] for k in FAILURE_KEYS] for r in records])
    ax.imshow(counts,cmap="Blues",vmin=0,vmax=max(counts.flat),aspect="auto")
    for i in range(4):
        for j in range(len(FAILURE_KEYS)):
            ax.text(j,i,str(counts[i,j]),ha="center",va="center",color="white" if counts[i,j]>22 else "#111827",fontsize=10)
    ax.set_xticks(range(len(FAILURE_LABELS)),FAILURE_LABELS,rotation=38,ha="right",rotation_mode="anchor")
    ax.set_yticks(range(4),[f"{r['severity']}×: {100-r['successes']} failures" for r in records])
    ax.set_title("d  Exclusive terminal failures: normal RGB",loc="left",fontweight="bold")
    ax.tick_params(length=0); ax.spines[:].set_visible(False)
    fig.suptitle("Recovery gains have finite registry and robustness limits",fontweight="bold",y=.985)
    fig.subplots_adjust(bottom=.15,top=.91)
    caption = (
        "Figure A. Recovery, candidate ablation, and robustness from frozen records. "
        "(a) Paired discordances against the adaptive registry on the same 100 seeds (2001–2100): "
        "no recovery and blind retry each yield 81 rescues/0 losses; direct-only 10/0; cautious-only 3/0. "
        "(b) Complete registry restrictions achieve 86/100 direct-only, 93/100 cautious-only, and 96/100 adaptive success; "
        "bars are marginal 95% Wilson intervals, not intervals on the paired effect. "
        "(c) On the different repeated seed block 3001–3100, success is 91, 62, 31, and 12 out of 100 across 1×–4× severity. "
        "The privileged visibility fallback has exactly the same per-seed binary successes (overlapping symbols), "
        "although its trajectories and terminal categories can change; it is not a deployable policy comparison. "
        "(d) Integer normal-RGB failure counts form mutually exclusive terminal categories; each row plus successes totals 100. "
        "The fork-placement-plus-handoff category is retained, and no unclassified failure is omitted. "
        "All recovery comparisons are historical exploratory evidence; selected diagnostic trace counts and full fallback taxonomy are in Table 3."
    )
    data = {"schema":"mise.publication.figure-a.v0.2","recovery":recovery,"robustness":robustness}
    markdown = "# Figure A. Recovery and robustness\n\n" + caption + "\n\n"
    markdown += table_md(["Reference → adaptive", "Both / reference only / adaptive only / neither", "Effect (pp)", "Exact p"],
                         [[p["reference"], "/".join(map(str,p["transition_counts"])),p["candidate_minus_reference_pp"],shown_p(p["exact_two_sided_mcnemar_p"])] for p in pairs])
    markdown += "\n\n" + "\n".join("- "+s for s in RECOVERY_LIMITS+ROBUSTNESS_LIMITS)
    figure_bundle(fig,"figure-a-recovery",data,markdown,
                  provenance(recovery_sources()+robustness_sources(),caption,RECOVERY_LIMITS+ROBUSTNESS_LIMITS,
                             panels={"a":"recovery.paired_comparisons","b":"recovery.variants[direct_only,cautious_only,adaptive]",
                                     "c":"robustness.rows (normal and fallback rates coincide)","d":"robustness.rows[normal_rgb].exclusive_outcomes"},
                             display={"size_inches":[14,9.5],"minimum_font_points":9,"markers_and_text_supplement_color":True},
                             taxonomy=robustness["taxonomy"]))
    plt.close(fig)


def figure_handoff(robustness, readiness, dwell):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig,axes = plt.subplots(3,2,figsize=(14,13),gridspec_kw={"hspace":.70,"wspace":.45})
    ax = axes[0,0]
    taxonomy = robustness["diagnostics"]["handoff"]
    classes = ["B_never_retained_after_A_release","B_retention_seen_but_not_certified","B_never_established_dual_grasp"]
    labels = ["Never retained after\ndonor release","Retention seen,\nnot certified","Dual grasp\nnot established"]
    values = [taxonomy["counts"][c] for c in classes]
    ax.barh(range(3),values,color=[PALETTE["failure"],PALETTE["deterministic"],PALETTE["muted"]],height=.58)
    for i,v in enumerate(values): ax.text(v+.7,i,f"{v}/50",va="center",fontsize=10)
    ax.set_yticks(range(3),labels); ax.invert_yaxis();ax.set_xlim(0,47)
    ax.set_xlabel("Selected seed–severity cases (not independent trials)")
    ax.set_title("a  Selected handoff failure mechanisms",loc="left",fontweight="bold")
    ax.text(.02,-.29,"50 cases / 28 unique seeds; no population-prevalence inference.",transform=ax.transAxes,fontsize=9)

    ax = axes[0,1]
    threshold = readiness["threshold"]
    groups, point_layout = [], []
    for study in readiness["studies"]:
        for certified in [True,False]:
            points = sorted([p for p in study["points"] if p["certified_handoff"] == certified],key=lambda p:p["seed"])
            index = len(groups)
            # Deterministic horizontal separation is layout only; it is not a measured variable.
            x = index + (np.arange(len(points)) % 9 - 4)*.035
            y = [p["feature_rad"] for p in points]
            ax.scatter(x,y,s=22,marker="o" if certified else "x",color=PALETTE["evaluation"] if certified else PALETTE["failure"],alpha=.8)
            groups.append(f"{'Dev.' if study['study']=='development' else 'Confirm.'}\n{'Certified' if certified else 'Not certified'}\nn={len(points)}")
            point_layout += [{"study":study["study"],"seed":p["seed"],"x_layout_only":float(xx),"feature_rad":p["feature_rad"]} for p,xx in zip(points,x)]
    ax.axhline(threshold,color="#111827",linestyle="--",linewidth=1.3)
    ax.set_yscale("log");ax.set_ylim(.0003,.06);ax.set_xticks(range(4),groups)
    ax.set_ylabel("Final-10-sample gripper SD (rad; log scale)")
    ax.set_title("b  Actual per-episode readiness values",loc="left",fontweight="bold")
    ax.text(.98,.98,f"Frozen threshold = {threshold:.7f} rad\nPredicted secure at or below line",transform=ax.transAxes,ha="right",va="top",fontsize=9)

    confirm = readiness["studies"][1]
    ax = axes[1,0]
    c = confirm["confusion"]
    matrix = np.array([[c["tp"],c["fp"]],[c["fn"],c["tn"]]])
    ax.imshow(matrix,cmap="Blues",vmin=0,vmax=56,aspect="auto")
    tags = [["TP","FP"],["FN","TN"]]
    for i in range(2):
        for j in range(2):
            ax.text(j,i,f"{tags[i][j]} = {matrix[i,j]}",ha="center",va="center",fontsize=13,color="white" if matrix[i,j]>32 else "#111827")
    ax.set_xticks([0,1],["Physically certified (66)","Not certified (27)"])
    ax.set_yticks([0,1],["Predicted secure","Predicted insecure"])
    ax.set_title("c  Frozen diagnostic: confirmation confusion",loc="left",fontweight="bold")
    ax.spines[:].set_visible(False);ax.tick_params(length=0)
    ax.text(.02,-.26,"93/100 episodes reached handoff; 7 were not scored.\nPhysical certification supplies the offline label, not the input.",transform=ax.transAxes,fontsize=9)

    ax = axes[1,1]
    for i,(key,label) in enumerate([("sensitivity","Sensitivity"),("specificity","Specificity")]):
        r = confirm[key]; mean=100*r["rate"];lo,hi=[100*v for v in r["wilson95"]]
        # Wilson upper endpoint can be 1-epsilon when k=n; clamp drawing length only.
        ax.errorbar(mean,i,xerr=[[max(0.,mean-lo)],[max(0.,hi-mean)]],fmt="o" if i==0 else "s",capsize=5,markersize=8,color=PALETTE["learned"] if i==0 else PALETTE["evaluation"])
        ax.text(101.5,i,f"{r['successes']}/{r['n']}\n{mean:.1f}%",va="center",fontsize=9)
    ax.set_yticks([0,1],["Sensitivity","Specificity"]);ax.set_ylim(1.35,-.35);ax.set_xlim(65,114);ax.set_xticks([70,80,90,100])
    ax.set_xlabel("Rate (%) • 95% Wilson CI")
    ax.set_title("d  Conditional diagnostic performance",loc="left",fontweight="bold")
    ax.grid(axis="x",alpha=.2)
    ax.text(.02,-.30,"No false-secure cases observed does not imply zero risk.\nSpecificity 95% CI: 87.5–100%.",transform=ax.transAxes,fontsize=9)

    ax = axes[2,0]
    names = ["Baseline","Always dwell","Readiness-gated dwell"]
    markers = ["o","s","D"]
    colors = [PALETTE["muted"],PALETTE["deterministic"],PALETTE["learned"]]
    for i,study in enumerate(dwell["studies"]):
        for j,r in enumerate(study["variants"]):
            rate = r["certified_handoff"];mean=100*rate["rate"];lo,hi=[100*v for v in rate["wilson95"]]
            x = i+(j-1)*.17
            ax.errorbar(x,mean,yerr=[[mean-lo],[hi-mean]],fmt=markers[j],color=colors[j],capsize=3,markersize=7)
            ax.text(x,hi+1.3,f"{rate['successes']}/{rate['n']}",ha="center",fontsize=9,rotation=0)
    ax.set_xticks([0,1],["Development\n20 reached / 20 total","Confirmation\n93 reached / 100 total"])
    ax.set_xlim(-.4,1.5);ax.set_ylim(44,109);ax.set_ylabel("Certified handoff (%) • 95% Wilson CI")
    ax.set_title("e  One-second dwell: all three matched arms",loc="left",fontweight="bold")
    ax.legend(handles=[Line2D([0],[0],color=c,marker=m,linestyle="none",label=n) for c,m,n in zip(colors,markers,names)],loc="lower left",frameon=False)

    ax = axes[2,1]
    primary = [s["primary_comparison"] for s in dwell["studies"]]
    y=np.arange(2)
    gains=[p["transition_counts"][2] for p in primary];losses=[p["transition_counts"][1] for p in primary]
    ax.barh(y,gains,color=PALETTE["evaluation"],height=.45,label="Rescued")
    ax.barh(y,[-v for v in losses],color=PALETTE["failure"],hatch="///",height=.45,label="Lost")
    for i,p in enumerate(primary):
        ax.text(gains[i]+.25,i,f"{gains[i]} rescued / {losses[i]} lost\np = {shown_p(p['exact_two_sided_mcnemar_p'])}",va="center",fontsize=9)
    ax.axvline(0,color="#111827",linewidth=.8);ax.set_yticks(y,["Development\nn=20","Confirmation\nn=93"]);ax.invert_yaxis()
    ax.set_xlim(-3,13);ax.set_xlabel("Paired discordances: baseline → gated dwell")
    ax.set_title("f  Dwell confirmation did not meet criterion",loc="left",fontweight="bold")
    ax.text(.02,-.29,"Primary confirmation: +5.38 pp, exact p = 0.1796875.\nRequired positive effect AND p < 0.05: not met.",transform=ax.transAxes,fontsize=9,color="#9C2F00",fontweight="bold")
    fig.suptitle("A handoff readiness diagnostic did not establish an effective dwell intervention",fontweight="bold",y=.995)
    fig.subplots_adjust(top=.94,bottom=.09)
    caption = (
        "Figure B. Selected handoff mechanisms, frozen proprioceptive readiness, and failed dwell confirmation. "
        "(a) Among 50 outcome-selected seed–severity cases spanning 28 unique seeds, 39 never retained after donor release, "
        "8 showed retention without physical certification, and 3 never established dual grasp; these are diagnostic counts, not independent prevalence estimates. "
        "(b) Each point is the actual saved receiver-grasp final-ten-sample population SD (radians; recomputed from saved gripper samples). "
        "A threshold of 0.003489705660270892 rad was selected using development seeds 3001–3100 and frozen for confirmation seeds 5001–5100. "
        "Only reached episodes are shown: 94/100 development and 93/100 confirmation; deterministic horizontal offsets aid visibility only. "
        "(c–d) Confirmation yields TP/FP/TN/FN = 56/0/27/10, sensitivity 56/66 = 84.8% (95% Wilson 74.3–91.6%) "
        "and specificity 27/27 = 100% (87.5–100%). Physical certification is an offline label, not a policy input. "
        "(e) Baseline/always/gated one-second dwell yield 14/17/17 certified handoffs among 20 reached development episodes "
        "and 68/72/73 among 93 reached confirmation episodes; marginal intervals are 95% Wilson. "
        "(f) Gated versus baseline confirmation rescues 7 and loses 2 cases (both successful 66; neither 18), "
        "+5.3763 percentage points, exact two-sided McNemar p=0.1796875. The prespecified positive-effect and p<0.05 criterion was not met. "
        "Confirmation full-task success, on all 100 episodes, is 63/70/68 for baseline/always/gated; gated versus baseline p=0.125 is secondary. "
        "The dwell is a one-second closed-gripper executed-pose hold, not a regrasp or retuned intervention."
    )
    data={"schema":"mise.publication.figure-b.v0.2","selected_handoff_taxonomy":taxonomy,
          "readiness":readiness,"readiness_point_layout":point_layout,"dwell":dwell}
    markdown="# Figure B. Handoff readiness and dwell confirmation\n\n"+caption+"\n\n"
    markdown+=table_md(["Readiness block","Reached/total","TP / FP / TN / FN","Sensitivity (95% CI)","Specificity (95% CI)"],
                       [[s["study"],f"{s['episodes_reaching_handoff']}/{s['episodes_total']}"," / ".join(str(s["confusion"][k]) for k in ["tp","fp","tn","fn"]),
                         shown_rate(s["sensitivity"]),shown_rate(s["specificity"])] for s in readiness["studies"]])
    markdown+="\n\n"+table_md(["Dwell block","Arm","Certified handoff (95% CI)","Full task (95% CI)","Dwell episodes"],
                             [[s["study"],v["variant"],shown_rate(v["certified_handoff"]),shown_rate(v["full_task"]),v["dwell_episodes"]] for s in dwell["studies"] for v in s["variants"]])
    markdown+="\n\n"+"\n".join("- "+s for s in HANDOFF_LIMITS)
    figure_bundle(fig,"figure-b-handoff",data,markdown,
                  provenance(handoff_sources(),caption,HANDOFF_LIMITS,
                             panels={"a":"selected_handoff_taxonomy.counts","b":"readiness.studies[*].points (feature distribution)",
                                     "c":"readiness.studies[confirmation].confusion","d":"readiness.studies[confirmation].{sensitivity,specificity}",
                                     "e":"dwell.studies[*].variants[*].certified_handoff","f":"dwell.studies[*].primary_comparison"},
                             display={"size_inches":[14,13],"minimum_font_points":9,"readiness_y_axis":"logarithmic, radians",
                                      "readiness_horizontal_offsets":"Deterministic seed-order modulo-nine offsets, layout only; exact coordinates saved.",
                                      "markers_and_text_supplement_color":True}))
    plt.close(fig)


def main():
    configure_style()
    # Validate all frozen records and recomputed values before writing any outputs.
    recovery, robustness = recovery_data(), robustness_data()
    readiness, dwell = readiness_data(), dwell_data()
    table_recovery(recovery)
    table_robustness(robustness)
    figure_recovery(recovery, robustness)
    figure_handoff(robustness, readiness, dwell)
    print(json.dumps({"version":VERSION,"base_head":BASE_SHA,
                      "built":["figure-a-recovery","figure-b-handoff","table-2-recovery","table-3-robustness"],
                      "recovery_successes":[r["successes"] for r in recovery["variants"]],
                      "readiness_confirmation_confusion":readiness["studies"][1]["confusion"],
                      "dwell_confirmation_primary":dwell["studies"][1]["primary_comparison"]},indent=2))


if __name__ == "__main__":
    main()
