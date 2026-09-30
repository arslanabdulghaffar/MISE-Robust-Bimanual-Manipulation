"""Pure recovery wrapper around the unchanged Experiment-A analysis.

No CLI, data loading, artifact writes, simulator, or learned model is provided.
The caller may invoke this only after reconciled physical collection is sealed
and pushed and prediction inputs have independently passed their authorization.

Technical-missing slots remain explicit in all assigned-population products.
They are absent ONLY from the old physical-record API, whose original 50-source
Design and missing-record gate are retained. This intentionally withholds the
primary/macro/contrasts and bootstrap intervals; no available-case primary or
missing-truth imputation is substituted under an operational amendment.
"""

from __future__ import annotations

from copy import deepcopy

import analyze_useful_veto_study as original
import useful_veto_analysis as frozen
import useful_veto_recovery_accounting as accounting


def physical_projection(population, *, expected_sources=accounting.SOURCES):
    if population.get("schema_version") != "mise.useful-veto.recovery-population.v1":
        raise accounting.ReconciliationError("Versioned recovered population is required")
    if population.get("source_seeds") != list(expected_sources):
        raise accounting.ReconciliationError("Recovered population cannot shrink or reorder assigned sources")
    audit = accounting.validate_population(population["records"], expected_sources=expected_sources)
    technical = [deepcopy(row) for row in population["records"]
                 if row["generation_status"] == accounting.TECHNICAL_MISSING]
    physical = [deepcopy(row) for row in population["records"]
                if row["generation_status"] != accounting.TECHNICAL_MISSING]
    return {"records": physical}, technical, audit


def analyze_recovered(population, annotations, predictions, manifest, *,
                      expected_sources=accounting.SOURCES,
                      replicates=frozen.DEFAULT_BOOTSTRAP_REPLICATES):
    """Delegate all scientific scoring and uncertainty to unchanged frozen code."""
    study, technical, audit = physical_projection(population, expected_sources=expected_sources)
    result, uncertainty, publication = original.analyze(study, annotations, predictions, manifest,
        expected_sources=expected_sources, replicates=replicates)
    technical_keys = sorted([list(accounting.slot_key(row)) for row in technical])
    physical_accounting = result["multimodal_primary"]["accounting"]
    if sorted(physical_accounting["missing_record_keys"]) != technical_keys:
        raise accounting.ReconciliationError("Frozen missing physical records must equal explicit technical slots exactly")
    if technical:
        if result["multimodal_primary"]["primary_paired_difference_vs_control"] is not None:
            raise accounting.ReconciliationError("Frozen primary missing-record gate was bypassed")
        if any(value is not None for key, value in result["point_metrics"].items()
               if key.endswith("/macro") or key.startswith("contrast/")):
            raise accounting.ReconciliationError("Missing physical records cannot produce macro or contrast statistics")
        if uncertainty.get("status") != "blocked_missing_state_records" or uncertainty.get("intervals"):
            raise accounting.ReconciliationError("Frozen bootstrap missing-record gate was bypassed")
    recovery = {"schema_version": "mise.useful-veto.recovery-statistical-accounting.v1",
        "assigned_population": audit, "technical_missing_records": technical,
        "technical_rows_are_physical_truth_labels": False,
        "physical_api_projection": "technical slots omitted only from physical-record API; every assigned source remains in frozen Design",
        "primary_withheld_for_technical_missingness": bool(technical),
        "frozen_missing_record_count": physical_accounting["missing_record_count"],
        "scientific_estimand_changed": False, "bootstrap_design_changed": False,
        "frozen_bootstrap_replicates": frozen.DEFAULT_BOOTSTRAP_REPLICATES,
        "frozen_bootstrap_rng_seed": frozen.DEFAULT_BOOTSTRAP_SEED,
        "bootstrap_executed": uncertainty.get("status") == "computed",
        "descriptive_scope": "per-boundary counts/rates describe available observed physical states only; not a full-assignment primary estimate or missingness-adjusted generalization",
        "no_missingness_imputation": True, "no_seed_replacement": True,
        "execution_segments": deepcopy(population.get("execution_segments", {})),
        "single_uninterrupted_execution": False}
    result["schema_version"] = "mise.useful-veto.recovered-study-analysis.v1"
    result["recovery_accounting"] = deepcopy(recovery)
    result["assigned_slot_records"] = deepcopy(population["records"])
    result["normalization"]["technical_missing_slots_not_physically_normalized"] = len(technical)
    result["normalization"]["all_assigned_slot_status_counts"] = deepcopy(audit["generation_status_counts"])
    uncertainty["recovery_accounting"] = deepcopy(recovery)
    publication["schema_version"] = "mise.useful-veto.recovered-publication-data.v1"
    publication["recovery_accounting"] = deepcopy(recovery)
    publication["assigned_slot_statuses"] = [{"source_seed": row["seed"], "boundary": row["boundary"],
        "condition": row["assignment"], "generation_status": row["generation_status"],
        "technical_missingness_reason": row.get("reason") if row["generation_status"] == accounting.TECHNICAL_MISSING else None,
        "physical_truth": row.get("generation", {}).get("after", {}).get("status")}
        for row in population["records"]]
    for row in technical:
        for model in original.MODELS:
            publication["state_model_heatmap"].append({"source_seed": row["seed"], "boundary": row["boundary"],
                "condition": row["assignment"], "annotation_id": None, "model_id": model,
                "generation_status": accounting.TECHNICAL_MISSING, "ground_truth": None, "observability": None,
                "decision_status": accounting.TECHNICAL_MISSING, "comparator_applicable": frozen.applicable(model, row["boundary"]),
                "accepted": None, "phase": None, "reason": row["reason"]})
    publication["state_model_heatmap"].sort(key=lambda row: (expected_sources.index(row["source_seed"]),
        frozen.BOUNDARIES.index(row["boundary"]), frozen.CONDITIONS.index(row["condition"]), original.MODELS.index(row["model_id"])))
    if len(publication["state_model_heatmap"]) != audit["assigned_state_slots"] * len(original.MODELS):
        raise accounting.ReconciliationError("Publication heatmap cannot drop assigned slots or comparator identities")
    return result, uncertainty, publication
