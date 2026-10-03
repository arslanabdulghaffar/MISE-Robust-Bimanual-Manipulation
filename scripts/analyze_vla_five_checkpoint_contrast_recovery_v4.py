#!/usr/bin/env python3
"""Prepared, fail-closed numerical adapter for the complete gated factorial.

The CLI is STRUCTURE ONLY. It never decodes outcomes or invokes estimators.
The separately callable ``analyze_authorized`` API first obtains source-bound
production admission, including separate analysis authorization and all 450
gated completions. It accepts no caller-supplied rows or ``passed: true`` proof.
Only after that gate are the unchanged frozen numerical functions imported.

The original all-480 analyzer is neither called nor monkeypatched. No ungated
outcome is summarized: the permanent orphan leaves 30 assigned, at most 29
observed controls, and no complete registered control comparison. This module
does not execute episodes, infer predictions, write outputs, or grant authority.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import reconcile_vla_five_checkpoint_contrast_recovery_v4 as structural


ROOT = Path(__file__).resolve().parents[1]
MODELS = structural.MODELS
SEEDS = structural.SEEDS
CONDITIONS = structural.CONDITIONS
METHOD_SOURCES = {
    "scripts/analyze_vla_five_checkpoint_contrast.py":
        "430827bff79ce5508736d82fb27001d7c1b7b9a03b6e473256ee9353f29be4f6",
    "scripts/paired_binary_uncertainty.py":
        "0c11c33a03072ba0e2e7bce9e0b102a14551ceac8ba3498e6015e5812a6ee8b9",
    "scripts/analyze_vla_closed_loop_50.py":
        "c66746398aea637a83a088247fa97d9ad96ece7e82ac423835e74ca506993b9e",
}
FUNCTION_NAMES = {
    "transition_table": "scripts/analyze_vla_five_checkpoint_contrast.py",
    "_variant_summary": "scripts/analyze_vla_five_checkpoint_contrast.py",
    "paired_binary_summary": "scripts/paired_binary_uncertainty.py",
    "holm_adjust": "scripts/paired_binary_uncertainty.py",
    "describe": "scripts/analyze_vla_closed_loop_50.py",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _load_admitted_population(settings_path, *, execution_authority_path):
    # Deliberately lazy. The production loader must reject commissioning,
    # unapproved analysis and incomplete/unsealed populations before returning.
    from vla_contrast_recovery_v4_admission import load_analysis_population
    return load_analysis_population(settings_path, execution_authority_path=execution_authority_path)


def _load_current_structure(settings_path):
    # This new source-bound reader permits the prospectively registered
    # commissioning namespace, but never decodes historical outcome records.
    from vla_contrast_recovery_v4_admission import load_current_structure
    return load_current_structure(settings_path)


def _validate_protocol(protocol):
    require(protocol["status"] == "FROZEN_READY_FOR_EXECUTION", "original protocol status changed")
    require(protocol["population"]["seeds"] == list(SEEDS), "registered environment seeds changed")
    require(protocol["models"]["training_seeds"] == list(MODELS), "fixed model panel changed")
    expected_variants = {"ungated": {"model_seed": None, "severity": "clean"}, **{
        f"model_{model}_{condition}": {"model_seed": model, "severity": condition}
        for model in MODELS for condition in CONDITIONS}}
    require(protocol["variants"] == expected_variants, "registered variant identities changed")
    for key, value in structural.METHODS.items():
        section = "endpoints" if key in ("primary_task_success", "primary_effect") else "statistics"
        require(protocol[section][key] == value, f"frozen scientific method changed: {key}")
    require(protocol["statistics"]["paired_table_order"] == [
        "both_succeed", "clean_only_succeeds", "contrast_only_succeeds", "neither_succeeds"],
        "paired effect/table orientation changed")
    require(protocol["statistics"]["zero_discordance_p"] == 1.0, "zero-discordance rule changed")
    for model in MODELS:
        require(protocol["models"]["checkpoints"][model]["sha256"] == structural.CHECKPOINT_SHA256[model],
                "frozen checkpoint identity changed")


def _validate_admission(population):
    """Defense-in-depth after the non-substitutable production loader boundary."""
    require(isinstance(population, dict), "production population must be a mapping")
    protocol, admission, rows = population["protocol"], population["admission"], population["rows"]
    _validate_protocol(protocol)
    require(admission["evidence_scope"] == "SOURCE_BOUND_PRODUCTION_ADMISSION",
            "synthetic or historical-only report is not production admission")
    for flag in ("primary_structural_eligibility", "repository_primary_analysis_eligible",
                 "scientific_analysis_authorized"):
        require(admission[flag] is True, f"missing separate analysis authority/eligibility: {flag}")
    for key, count in (("assigned_total", 480), ("gated_assigned", 450),
                       ("gated_complete", 450), ("holm_family_size", 10)):
        require(type(admission[key]) is int and admission[key] == count, f"invalid {key}")
    require(admission["required_integrity_failures"] == [], "required integrity has not passed")
    require(admission["unavailable_shared_control_cell_id"] == structural.ORPHAN_ID,
            "permanent unavailable secondary reference not preserved")
    require(isinstance(population["provenance"], dict) and population["provenance"],
            "missing source-bound production provenance")
    control = admission["ungated_diagnostic"]
    for key, value in (("assigned", 30), ("maximum_observed", 29), ("permanent_missing", 1)):
        require(type(control[key]) is int and control[key] == value, f"invalid control {key}")
    require(type(control["observed_completed"]) is int and 0 <= control["observed_completed"] <= 29,
            "ungated observed count is not an accounting denominator")
    require(control["complete_population"] is False and control["control_outcome_statistics_computed"] is False,
            "incomplete controls cannot have complete-population outcome statistics")

    expected = [row for row in structural.assignments() if row["model_seed"] is not None]
    require(isinstance(rows, list) and len(rows) == 450, "requires all 450 gated rows, never controls")
    indexed = {}
    for row, assigned in zip(rows, expected):
        for key in ("seed", "variant", "model_seed", "severity", "checkpoint_sha256"):
            require(type(row[key]) is type(assigned[key]) and row[key] == assigned[key],
                    f"missing/duplicate/reordered/replaced gated assignment: {assigned['cell_id']}:{key}")
        for key in ("cell_id", "assignment_index", "condition"):
            if key in row:
                require(type(row[key]) is type(assigned[key]) and row[key] == assigned[key],
                        f"gated identity metadata mismatch: {key}")
        require(type(row["success"]) is bool, "endpoint must be the validated literal binary outcome")
        indexed[row["seed"], row["variant"]] = row
    require(len(indexed) == 450, "duplicate gated row")
    plans = admission["primary_pairing_manifests"]
    require(isinstance(plans, list) and len(plans) == 10, "requires exactly ten primary comparisons")
    for plan, (model, condition) in zip(plans, [(m, c) for m in MODELS for c in ("moderate", "strong")]):
        expected_plan = {
            "comparison_id": f"model_{model}_{condition}_minus_clean", "model_seed": model,
            "reference": "clean", "candidate": condition, "assigned_pairs": 30,
            "matched_seeds": list(SEEDS),
            "pairs": [{"seed": seed, "reference_cell_id": f"seed_{seed}_model_{model}_clean",
                       "candidate_cell_id": f"seed_{seed}_model_{model}_{condition}"} for seed in SEEDS],
        }
        for key, value in expected_plan.items():
            require(plan[key] == value, f"primary plan changed/reduced/reordered: {key}")
        require(type(plan["assigned_pairs"]) is int and type(plan["model_seed"]) is int,
                "primary plan identity must be literal integer")
    return indexed


def _load_numerics(protocol):
    """Import exact frozen function objects only after production eligibility."""
    sources = dict(METHOD_SOURCES)
    for relative in ("scripts/run_vla_five_checkpoint_contrast.py",
                     "scripts/vla_five_checkpoint_contrast_visual_audit.py"):
        sources[relative] = protocol["source_sha256"][relative]
    for relative, expected in sources.items():
        require(protocol["source_sha256"][relative] == expected, "frozen numerical dependency binding changed")
        structural.verify_file(ROOT, {"path": relative, "sha256": expected})
    modules = {}
    for name in ("analyze_vla_five_checkpoint_contrast", "paired_binary_uncertainty", "analyze_vla_closed_loop_50"):
        module = importlib.import_module(name)
        require(Path(module.__file__).resolve() == ROOT / f"scripts/{name}.py", "numerical module path substitution")
        modules[name] = module
    frozen = modules["analyze_vla_five_checkpoint_contrast"]
    paired = modules["paired_binary_uncertainty"]
    marginal = modules["analyze_vla_closed_loop_50"]
    require(frozen.paired_binary_summary is paired.paired_binary_summary
            and frozen.holm_adjust is paired.holm_adjust and frozen.describe is marginal.describe,
            "frozen numerical dependency aliases changed")
    return SimpleNamespace(transition_table=frozen.transition_table, variant_summary=frozen._variant_summary,
                           paired_binary_summary=paired.paired_binary_summary, holm_adjust=paired.holm_adjust,
                           describe=marginal.describe, sources=sources)


def analyze_authorized(settings_path, *, execution_authority_path=None, acknowledged=False):
    """Prepared future API; no numerical operation until separately approved.

    ``settings_path`` names the committed/pushed source-bound production
    authority. An explicit ``execution_authority_path`` names the separately
    committed authorization sidecar. The loader enforces scientific-analysis
    authorization and admission, and is the only origin of the returned rows.
    No public API accepts an in-memory report, synthetic rows or an estimator.
    Output is returned in memory; writing requires a separate authorized caller.
    """
    require(acknowledged is True, "explicit separate scientific-analysis acknowledgement required")
    require(isinstance(settings_path, (str, Path)), "authority must be a source-bound path, not a report")
    require(isinstance(execution_authority_path, (str, Path)), "explicit bound execution-authority path required")
    population = _load_admitted_population(Path(settings_path),
                                          execution_authority_path=Path(execution_authority_path))
    indexed = _validate_admission(population)
    # Freeze our local copy before functions can access outcomes. Raw evidence
    # remains untouched; no canonicalization of historical flags occurs here.
    population = deepcopy(population)
    indexed = {(row["seed"], row["variant"]): row for row in population["rows"]}
    functions = _load_numerics(population["protocol"])
    by_variant = {f"model_{model}_{condition}": {
        seed: indexed[seed, f"model_{model}_{condition}"] for seed in SEEDS}
        for model in MODELS for condition in CONDITIONS}
    summaries = {}
    for variant, by_seed in by_variant.items():
        ordered = [by_seed[seed] for seed in SEEDS]
        decisions = [decision for row in ordered for decision in row["decisions"]]
        summaries[variant] = functions.variant_summary(ordered, decisions)
    primary = []
    for model in MODELS:
        clean = by_variant[f"model_{model}_clean"]
        for condition in ("moderate", "strong"):
            table, members = functions.transition_table(clean, by_variant[f"model_{model}_{condition}"])
            require(table.n_pairs == 30, "frozen paired table unexpectedly lacks thirty pairs")
            summary = functions.paired_binary_summary(table)
            require(summary["n_pairs"] == 30, "frozen paired summary changed denominator")
            primary.append({"comparison_id": f"model_{model}_{condition}_minus_clean", "model_seed": model,
                            "reference": "clean", "candidate": condition, **summary,
                            "transition_seeds": members})
    require(len(primary) == 10, "Holm input must be the whole registered family")
    adjusted = functions.holm_adjust([record["exact_mcnemar_p"] for record in primary])
    require(len(adjusted) == 10, "Holm output family size changed")
    for record, value in zip(primary, adjusted):
        record.update(holm_adjusted_p=value, holm_family_size=10)
    panel = {
        "interpretation": "Equal-weight finite panel of five frozen fits; not 150 independent environments; no population-of-models inference.",
        "success_rates": {condition: functions.describe(
            [summaries[f"model_{model}_{condition}"]["success_rate"] for model in MODELS], "frozen_checkpoint")
            for condition in CONDITIONS},
        "effects_percentage_points": {condition: functions.describe(
            [record["estimate_percentage_points"] for record in primary if record["candidate"] == condition],
            "frozen_checkpoint") for condition in ("moderate", "strong")},
        "bootstrap_performed": False, "correlation_test_performed": False,
    }
    control = population["admission"]["ungated_diagnostic"]
    # Whitelist accounting fields; never propagate control rates or transitions
    # from any future producer into this incomplete control-population output.
    control_accounting = {key: control[key] for key in (
        "assigned", "observed_completed", "maximum_observed", "permanent_missing", "complete_population")}
    control_accounting.update(
        missing_cell_id=structural.ORPHAN_ID, outcome_statistics_computed=False,
        matched_control_tables="WITHHELD_INCOMPLETE_REGISTERED_30_CONTROL_POPULATION",
        inferential_comparison="NOT_COMPUTED_NO_NEW_AVAILABLE_CASE_ESTIMATOR")
    provenance = {**population["provenance"], "numerical_source_sha256": functions.sources,
                  "numerical_functions": dict(FUNCTION_NAMES), "original_all480_analyze_rows_called": False}
    analysis = {
        "schema_version": "mise.research.contrast-recovery-v4-gated-analysis.v1",
        "status": "COMPLETE_GATED_PRIMARY_UNGATED_INCOMPLETE", "provenance": provenance,
        "completeness": {"assigned_total": 480, "gated_assigned": 450, "gated_complete": 450,
                         "environment_clusters": 30, "fixed_checkpoints": list(MODELS),
                         "primary_comparisons": 10, "matched_seeds_each_comparison": list(SEEDS),
                         "orphan": structural.ORPHAN_ID,
                         "all_required_gated_integrity_checks_passed": True,
                         "all_original_shared_control_checks_passed": None,
                         "seed12014_shared_control_status": "UNAVAILABLE_BOUND_SECONDARY_ORPHAN"},
        "variants": summaries, "primary_comparisons": primary, "finite_panel_descriptive": panel,
        "ungated_accounting": control_accounting,
        "statistical_scope": {
            "independent_unit": "30_matched_environment_seed_blocks",
            "primary_family": "all10_within_model_moderate_or_strong_minus_clean_exact_McNemar_Holm",
            "effect_intervals": "nominal95_Tango1998_paired_score_not_exact_not_multiplicity_adjusted",
            "per_model_first": True, "equivalence_or_noninferiority_tested": False,
            "offline_online_comparison_computed": False,
            "post_rejection": "Later decisions/physical transitions UNOBSERVED; task-level failure retained; never imputed boundary failure.",
        },
    }
    publication = {
        "schema_version": "mise.research.contrast-recovery-v4-gated-publication-data.v1",
        "provenance": provenance, "primary_comparisons": primary, "variant_summaries": summaries,
        "finite_panel_descriptive": panel, "ungated_accounting": control_accounting,
        "scope": "Complete registered gated factorial only; no imputed control, post-stop predictions, offline join or incomplete-case primary estimate.",
    }
    json.dumps((analysis, publication), allow_nan=False)
    return analysis, publication


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-current", action="store_true", required=True,
                        help="outcome-blind historical structure only; no numerical dispatch")
    parser.add_argument("--settings", type=Path, required=True,
                        help="bound V5 readiness authority; no execution or numerical authority is inferred")
    args = parser.parse_args(argv)
    try:
        report = _load_current_structure(args.settings)
        keys = ("assigned_total", "complete", "gated_complete", "ungated_complete", "status_counts",
                "primary_structural_eligibility", "scientific_analysis_performed", "scientific_result_values_decoded")
        print(json.dumps({key: report[key] for key in keys}, sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"STRUCTURE_VALIDATION_FAILED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
