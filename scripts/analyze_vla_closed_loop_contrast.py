"""Matched Phase 5 contrast analysis, with no policy or simulator execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from analyze_vla_closed_loop_50 import (
    ROOT, describe, failure_location, holm_adjust, paired_table, require_hash,
    sha256, summarize_variant, validate_episode as validate_base_episode,
)


PROTOCOL = ROOT / "eval/research/vla_closed_loop_contrast_protocol.yaml"
RESULT = ROOT / "artifacts/research/vla_closed_loop_contrast.json"
OUTPUT = ROOT / "artifacts/research/vla_closed_loop_contrast_analysis.json"
VARIANTS = ("ungated", "vla_clean", "vla_moderate", "vla_strong")
GATED = VARIANTS[1:]
SEEDS = list(range(9101, 9131))
FACTORS = {"clean": None, "moderate": .5, "strong": .25}


def json_digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def valid_digest(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def validate_episode(row: dict, variant: str, seed: int, protocol: dict) -> None:
    """Reuse the frozen endpoint, canonical decision sequence and rejection checks."""
    validate_base_episode(row, variant, seed, protocol)
    severity = protocol["variants"][variant]["severity"]
    if row["severity"] != severity:
        raise ValueError(f"{variant}/{seed}: severity differs from preregistration")
    isolation = row["isolation"]
    for field in ("all_gate_raw_inputs_unchanged", "all_gate_inputs_disjoint"):
        if type(isolation[field]) is not bool:
            raise ValueError(f"{variant}/{seed}: malformed isolation flag {field}")
    trace = isolation["controller_render_trace"]
    for index, entry in enumerate(trace):
        if entry["index"] != index or not valid_digest(entry["rgb_sha256"]):
            raise ValueError(f"{variant}/{seed}: malformed controller render trace")
    for decision in row["decisions"]:
        transform = decision["image_transform"]
        if transform["severity"] != severity or transform["factor"] != FACTORS[severity]:
            raise ValueError(f"{variant}/{seed}: unfrozen gate contrast transform")
        for key in ("raw_rgb_sha256", "gate_rgb_sha256"):
            if not valid_digest(transform[key]):
                raise ValueError(f"{variant}/{seed}: invalid {key}")
        for value in (transform["raw_unchanged"], transform["disjoint_arrays"], decision["raw_unchanged_after_inference"]):
            if type(value) is not bool:
                raise ValueError(f"{variant}/{seed}: malformed decision isolation flag")
        wall = transform["transform_wall_ms"]
        if not isinstance(wall, (int, float)) or not math.isfinite(wall) or wall < 0:
            raise ValueError(f"{variant}/{seed}: invalid transform timing")
        prefix = decision["controller_prefix"]
        if type(prefix["count"]) is not int or not 0 <= prefix["count"] <= len(trace) or not valid_digest(prefix["trace_sha256"]):
            raise ValueError(f"{variant}/{seed}: malformed decision controller prefix")
        execution = decision["execution_prefix"]
        if any(not valid_digest(execution[key]) for key in ("action_sha256", "physics_qpos_sha256")) or type(execution["control_steps"]) is not int or execution["control_steps"] < 0:
            raise ValueError(f"{variant}/{seed}: malformed decision execution prefix")


def paired_contrast(clean: dict[int, dict], corrupted: dict[int, dict], seeds: list[int]) -> dict:
    result = paired_table(clean, corrupted, seeds)
    for key in ("transition_counts", "transition_seeds"):
        result[key]["clean_only_succeeds"] = result[key].pop("control_only_succeeds")
        result[key]["corrupted_only_succeeds"] = result[key].pop("VLA_only_succeeds")
    result["clean_successes"] = result.pop("control_successes")
    result["corrupted_successes"] = result.pop("VLA_successes")
    result["effect_percentage_points_corrupted_minus_clean"] = result.pop("effect_percentage_points_VLA_minus_control")
    return result


def variant_summary(rows: dict[int, dict], seeds: list[int]) -> dict:
    result = summarize_variant(rows, seeds)
    decisions = [decision for seed in seeds for decision in rows[seed]["decisions"]]
    result["decisions"]["latency_scope"] = "All actual synchronized prediction calls including runtime preprocessing and first calls; camera rendering, contrast transformation, and model loading excluded."
    result["decisions"]["illegal_phase_rejections"] = sum(not decision["accepted"] and decision["predicted_phase"] != 0 for decision in decisions)
    result["image_transform_wall_ms"] = describe([decision["image_transform"]["transform_wall_ms"] for decision in decisions], "actual_gate_decision_descriptive_only")
    result["rejection_types"] = {kind: {"count": sum(row["gate_rejection"] is not None and row["gate_rejection"]["rejection_reason"] == kind for row in rows.values()),
                                        "seeds": [seed for seed in seeds if rows[seed]["gate_rejection"] is not None and rows[seed]["gate_rejection"]["rejection_reason"] == kind]}
                                 for kind in ("class_zero_wait", "illegal_phase")}
    result["per_episode"] = [{"seed": seed, **{key: rows[seed][key] for key in (
        "success", "failure_category", "failure", "physical_failure_reason", "gate_failure_reason", "gate_rejection",
        "completed_steps", "recovery_attempts", "simulation_seconds", "wall_seconds", "decision_count", "direct_object_write")}}
        for seed in seeds]
    return result


def compare_render_prefix(first: list[dict], second: list[dict]) -> dict:
    common = min(len(first), len(second))
    different = [index for index in range(common) if first[index] != second[index]]
    return {"reference_render_count": len(first), "compared_render_count": len(second), "common_render_count": common,
            "common_prefix_matches": not different, "mismatch_indices": different,
            "first_mismatches": [{"index": index, "reference": first[index], "compared": second[index]} for index in different[:5]],
            "compared_trace_shorter": len(second) < len(first), "compared_trace_longer": len(second) > len(first)}


def isolation_analysis(rows: dict[str, dict[int, dict]], seeds: list[int]) -> dict:
    initial, traces, clean_traces, boundaries, flags = [], [], [], [], []
    for seed in seeds:
        baseline = rows["ungated"][seed]
        baseline_trace = baseline["isolation"]["controller_render_trace"]
        clean = rows["vla_clean"][seed]
        for variant in VARIANTS:
            row = rows[variant][seed]
            different = {key: {"ungated": baseline[key], "variant": row[key]} for key in ("initial_qpos_sha256", "randomization") if baseline[key] != row[key]}
            if different:
                initial.append({"seed": seed, "variant": variant, "fields": different})
            trace = row["isolation"]["controller_render_trace"]
            if variant != "ungated":
                comparison = compare_render_prefix(baseline_trace, trace)
                comparison.update(seed=seed, variant=variant, gate_rejection=row["gate_rejection"] is not None,
                                  shortened_trace_with_gate_rejection=comparison["compared_trace_shorter"] and row["gate_rejection"] is not None)
                traces.append(comparison)
            if variant in ("vla_moderate", "vla_strong"):
                comparison = compare_render_prefix(clean["isolation"]["controller_render_trace"], trace)
                comparison.update(seed=seed, variant=variant, gate_rejection=row["gate_rejection"] is not None,
                                  shortened_trace_with_gate_rejection=comparison["compared_trace_shorter"] and row["gate_rejection"] is not None)
                clean_traces.append(comparison)
            isolation = row["isolation"]
            expected_raw_unchanged = all(decision["image_transform"]["raw_unchanged"] and decision["raw_unchanged_after_inference"] for decision in row["decisions"])
            expected_disjoint = all(decision["image_transform"]["disjoint_arrays"] for decision in row["decisions"])
            problems = []
            if isolation["controller_render_summary"] != {"count": len(trace), "trace_sha256": json_digest(trace)}:
                problems.append("controller_render_summary_digest_or_count_mismatch")
            if not expected_raw_unchanged or not isolation["all_gate_raw_inputs_unchanged"]:
                problems.append("gate_raw_input_changed")
            if not expected_disjoint or not isolation["all_gate_inputs_disjoint"]:
                problems.append("gate_input_arrays_not_disjoint")
            if expected_raw_unchanged != isolation["all_gate_raw_inputs_unchanged"] or expected_disjoint != isolation["all_gate_inputs_disjoint"]:
                problems.append("aggregate_isolation_flags_disagree_with_decisions")
            for decision in row["decisions"]:
                prefix = decision["controller_prefix"]
                if prefix["trace_sha256"] != json_digest(trace[:prefix["count"]]):
                    problems.append(f"decision_{decision['decision_index']}_controller_prefix_digest_mismatch")
                if row["severity"] == "clean" and decision["image_transform"]["raw_rgb_sha256"] != decision["image_transform"]["gate_rgb_sha256"]:
                    problems.append(f"decision_{decision['decision_index']}_clean_gate_pixels_changed")
            if problems:
                flags.append({"seed": seed, "variant": variant, "problems": problems})
        for variant in ("vla_moderate", "vla_strong"):
            comparison_row = rows[variant][seed]
            clean_decisions = {decision["expected_phase"]: decision for decision in clean["decisions"]}
            corrupted_decisions = {decision["expected_phase"]: decision for decision in comparison_row["decisions"]}
            for phase in sorted(clean_decisions.keys() & corrupted_decisions.keys()):
                first, second = clean_decisions[phase], corrupted_decisions[phase]
                different = []
                if first["image_transform"]["raw_rgb_sha256"] != second["image_transform"]["raw_rgb_sha256"]:
                    different.append("raw_rgb_sha256")
                for key in ("controller_prefix", "execution_prefix", "control_step_index", "simulation_seconds"):
                    if first[key] != second[key]:
                        different.append(key)
                boundaries.append({"seed": seed, "variant": variant, "expected_phase": phase,
                                   "same_raw_scene_and_execution_prefix": not different, "mismatched_fields": different})
    return {
        "all_initial_randomized_scenes_identical": not initial, "initial_scene_mismatches": initial,
        "all_common_controller_render_prefixes_identical": all(row["common_prefix_matches"] for row in traces),
        "controller_trace_comparisons_to_ungated": traces,
        "all_common_controller_render_prefixes_match_clean_VLA": all(row["common_prefix_matches"] for row in clean_traces),
        "controller_trace_comparisons_to_clean_VLA": clean_traces,
        "all_common_clean_contrast_gate_boundaries_identical_before_transform": all(row["same_raw_scene_and_execution_prefix"] for row in boundaries),
        "common_gate_boundary_comparisons": boundaries,
        "all_logged_gate_input_isolation_checks_clear": not flags, "isolation_evidence_mismatches": flags,
        "truncation_interpretation": "A shorter otherwise matching controller render trace after a fail-closed gate rejection records early stopping; it is not evidence of altered controller camera images.",
        "mismatch_policy": "Retain and report all mismatches; no episode exclusion or post-outcome correction.",
    }


def frozen_sources(protocol: dict) -> dict:
    base = protocol["base_research_commit"]
    inherited = subprocess.check_output(["git", "show", f"{base}:{protocol['integrity']['inherited_frozen_sources']}"], cwd=ROOT)
    sources = yaml.safe_load(inherited)["integrity"]["frozen_source_sha256"]
    sources[protocol["integrity"]["inherited_frozen_sources"]] = hashlib.sha256(inherited).hexdigest()
    for path in protocol["integrity"]["additional_frozen_sources"]:
        blob = subprocess.check_output(["git", "show", f"{base}:{path}"], cwd=ROOT)
        sources[path] = hashlib.sha256(blob).hexdigest()
    return sources


def load_and_validate(result_path: Path) -> tuple[dict, dict, dict[str, dict[int, dict]]]:
    protocol = yaml.safe_load(PROTOCOL.read_text())
    report = json.loads(result_path.read_text())
    if protocol["status"] != "frozen_before_study_outcomes" or protocol["population"]["seeds"] != SEEDS or set(protocol["variants"]) != set(VARIANTS):
        raise ValueError("Phase 5 protocol population mismatch")
    if report["schema_version"] != "mise.research.vla-closed-loop-contrast.v1" or report["status"] != "complete" or not report["completed_at"]:
        raise ValueError("analysis requires the completed 120-episode contrast study")
    if report["protocol_sha256"] != sha256(PROTOCOL) or report["seeds"] != SEEDS or set(report["variants"]) != set(VARIANTS):
        raise ValueError("result protocol or population mismatch")
    require_hash(ROOT / "scripts/run_vla_closed_loop_contrast.py", report["runner_sha256"])
    require_hash(ROOT / "scripts/vla_closed_loop_contrast_support.py", report["support_sha256"])
    expected_sources = frozen_sources(protocol)
    if report["source_sha256"] != expected_sources:
        raise ValueError("source implementation fingerprint differs from preregistered base")
    for path, digest in expected_sources.items():
        require_hash(ROOT / path, digest)
    require_hash(ROOT / protocol["model"]["checkpoint"], protocol["model"]["checkpoint_sha256"])
    require_hash(ROOT / protocol["population"]["seed_audit"], protocol["population"]["seed_audit_sha256"])
    for path_field, hash_field in (("source_protocol", "source_protocol_sha256"), ("implementation", "implementation_sha256")):
        require_hash(ROOT / protocol["contrast"][path_field], protocol["contrast"][hash_field])
    original_protocol = yaml.safe_load((ROOT / protocol["contrast"]["source_protocol"]).read_text())
    if protocol["model"]["training_seed"] != 2026:
        raise ValueError("single frozen model seed changed")
    for severity in ("moderate", "strong"):
        if protocol["contrast"][severity]["visual_value"] != FACTORS[severity] or original_protocol["visual"]["contrast"][severity] != FACTORS[severity]:
            raise ValueError("contrast levels differ from frozen Phase 3B")
    indexed = {}
    for variant in VARIANTS:
        settings, entry = protocol["variants"][variant], report["variants"][variant]
        expected_checkpoint = protocol["model"]["checkpoint_sha256"] if settings["model_seed"] is not None else None
        if entry["model_seed"] != settings["model_seed"] or entry["checkpoint_sha256"] != expected_checkpoint or entry["severity"] != settings["severity"]:
            raise ValueError(f"{variant}: checkpoint or severity mismatch")
        by_seed = {row["seed"]: row for row in entry["results"]}
        if len(entry["results"]) != len(SEEDS) or set(by_seed) != set(SEEDS):
            raise ValueError(f"{variant}: missing or duplicate seed")
        for seed, row in by_seed.items():
            validate_episode(row, variant, seed, protocol)
        indexed[variant] = by_seed
    fingerprint = {key: report[key] for key in ("protocol_sha256", "runner_sha256", "support_sha256", "source_sha256")}
    if len(report["episode_files"]) != 120:
        raise ValueError("expected 120 immutable episode artifacts")
    identities = set()
    for entry in report["episode_files"]:
        path = ROOT / entry["path"]
        require_hash(path, entry["sha256"])
        payload = json.loads(path.read_text())
        identity = payload["variant"], payload["seed"]
        if identity in identities or identity[0] not in indexed or identity[1] not in indexed[identity[0]]:
            raise ValueError(f"duplicate or unexpected episode artifact: {path}")
        identities.add(identity)
        if payload["schema_version"] != "mise.research.vla-closed-loop-contrast-episode.v1" or payload["fingerprint"] != fingerprint or payload["result"] != indexed[identity[0]][identity[1]]:
            raise ValueError(f"result differs from immutable episode artifact: {path}")
    expected_manifests = {str(Path(protocol["outputs"]["visualization"]) / variant / "manifest.json") for variant in GATED}
    if len(report["visualization_manifests"]) != 3 or {entry["path"] for entry in report["visualization_manifests"]} != expected_manifests:
        raise ValueError("visual evidence does not match the three preregistered streams")
    for entry in report["visualization_manifests"]:
        require_hash(ROOT / entry["path"], entry["sha256"])
    return report, protocol, indexed


def validate_visualization(protocol: dict, rows: dict[str, dict[int, dict]]) -> dict:
    # Import only the existing pure transform; no policy instance or inference.
    from vla_ood_common import transform_image

    original_protocol = yaml.safe_load((ROOT / protocol["contrast"]["source_protocol"]).read_text())
    manifests, images, raw_by_phase = {}, [], {}
    for variant in GATED:
        row = rows[variant][9101]
        path = ROOT / protocol["outputs"]["visualization"] / variant / "manifest.json"
        manifest = json.loads(path.read_text())
        if manifest["schema_version"] != "mise.research.vla-closed-loop-contrast-gate-frames.v1" or manifest["episode_failure"] != row["failure"] or manifest["frames"] != row["visualization_frames"]:
            raise ValueError(f"{variant}: visual manifest differs from selected episode")
        frames = manifest["frames"]
        if [frame["decision"] for frame in frames] != row["decisions"]:
            raise ValueError(f"{variant}: visualization does not cover each reached decision exactly")
        raw_by_phase[variant] = {}
        for index, frame in enumerate(frames):
            if frame["index"] != index or frame["dimensions"] != [256, 256] or frame["episode_failure"] != row["failure"]:
                raise ValueError(f"{variant}: invalid gate frame metadata")
            arrays = {}
            for name in ("raw", "gate"):
                image_path = ROOT / frame[f"{name}_path"]
                require_hash(image_path, frame[f"{name}_file_sha256"])
                with Image.open(image_path) as image:
                    if image.mode != "RGB" or image.size != (256, 256):
                        raise ValueError(f"{variant}: gate evidence is not native RGB256")
                    arrays[name] = np.asarray(image).copy()
                pixels_hash = hashlib.sha256(arrays[name].tobytes()).hexdigest()
                if pixels_hash != frame[f"{name}_rgb_sha256"] or pixels_hash != frame["decision"]["image_transform"][f"{name}_rgb_sha256"]:
                    raise ValueError(f"{variant}: frame pixels differ from recorded gate decision")
                images.append(str(image_path.relative_to(ROOT)))
            severity = row["severity"]
            condition = {"visual_family": None if severity == "clean" else "contrast", "visual_value": FACTORS[severity]}
            expected = np.asarray(transform_image(Image.fromarray(arrays["raw"]), frame["raw_path"], condition, original_protocol))
            if not np.array_equal(expected, arrays["gate"]):
                raise ValueError(f"{variant}: saved gate pixels do not equal the exact Phase 3B transform")
            raw_by_phase[variant][frame["decision"]["expected_phase"]] = frame["raw_rgb_sha256"]
        manifests[variant] = {"path": str(path.relative_to(ROOT)), "sha256": sha256(path), "frames": frames,
                              "episode_success": row["success"], "episode_failure": row["failure"]}
    mismatches = []
    for variant in ("vla_moderate", "vla_strong"):
        for phase in raw_by_phase["vla_clean"].keys() & raw_by_phase[variant].keys():
            if raw_by_phase["vla_clean"][phase] != raw_by_phase[variant][phase]:
                mismatches.append({"variant": variant, "phase": phase})
    for variant in VARIANTS:
        for seed, row in rows[variant].items():
            if (variant not in GATED or seed != 9101) and row["visualization_frames"]:
                raise ValueError("unregistered visualization selection")
    return {"fixed_environment_seed": 9101, "manifests": manifests, "verified_image_paths": images,
            "exact_original_Phase3B_transform_verified_for_every_saved_gate_image": True,
            "common_boundary_raw_image_hashes_identical": not mismatches, "common_boundary_raw_image_mismatches": mismatches}


def analyze(result_path: Path) -> dict:
    report, protocol, rows = load_and_validate(result_path)
    summaries = {variant: variant_summary(rows[variant], SEEDS) for variant in VARIANTS}
    comparisons = {f"{variant}_vs_vla_clean": {"clean_variant": "vla_clean", "corrupted_variant": variant,
                                               **paired_contrast(rows["vla_clean"], rows[variant], SEEDS)}
                   for variant in ("vla_moderate", "vla_strong")}
    adjusted = holm_adjust({key: value["exact_two_sided_mcnemar_p"] for key, value in comparisons.items()})
    for key, value in comparisons.items():
        value["Holm_adjusted_p_across_two_primary_comparisons"] = adjusted[key]
    baseline_clean = paired_table(rows["ungated"], rows["vla_clean"], SEEDS)
    baseline_clean["scope"] = "Separate descriptive baseline/clean-VLA diagnostic; excluded from the two-test multiplicity family."
    matrix = [{"environment_seed": seed,
               "outcomes": {variant: rows[variant][seed]["success"] for variant in VARIANTS},
               "failure_categories": {variant: rows[variant][seed]["failure_category"] for variant in VARIANTS},
               "failure_locations": {variant: failure_location(rows[variant][seed]) for variant in VARIANTS},
               "gate_rejection_phases": {variant: rows[variant][seed]["gate_rejection"]["expected_phase"] if rows[variant][seed]["gate_rejection"] else None for variant in VARIANTS},
               "completed_steps": {variant: rows[variant][seed]["completed_steps"] for variant in VARIANTS}}
              for seed in SEEDS]
    baseline_clean_execution = []
    for seed in SEEDS:
        different = [field for field in ("action_sha256", "physics_qpos_sha256", "completed_steps", "recovery_attempts", "simulation_seconds", "physical_failure_reason")
                     if rows["ungated"][seed][field] != rows["vla_clean"][seed][field]]
        if different:
            baseline_clean_execution.append({"seed": seed, "different_fields": different,
                                             "clean_gate_rejected": rows["vla_clean"][seed]["gate_rejection"] is not None})
    isolation = isolation_analysis(rows, SEEDS)
    visualization = validate_visualization(protocol, rows)
    return {
        "schema_version": "mise.research.vla-closed-loop-contrast-analysis.v1",
        "source_result": str(result_path.relative_to(ROOT)), "source_result_sha256": sha256(result_path),
        "protocol_sha256": sha256(PROTOCOL), "analysis_implementation_sha256": sha256(Path(__file__)),
        "seeds": SEEDS, "independent_environment_seeds": 30, "episodes_verified": 120,
        "model_training_seed": 2026, "checkpoint_sha256": protocol["model"]["checkpoint_sha256"],
        "single_checkpoint_no_model_seed_aggregation": True,
        "variant_order": list(VARIANTS), "variants": summaries, "paired_comparisons": comparisons,
        "baseline_clean_diagnostic": {"paired_outcomes": baseline_clean, "physical_execution_exact_match": not baseline_clean_execution,
                                       "physical_execution_mismatches": baseline_clean_execution},
        "environment_seed_outcome_matrix": matrix, "isolation": isolation, "visualization": visualization,
        "direct_object_write_audit": {"checks": sum(summary["direct_object_write_audit"]["checks"] for summary in summaries.values()),
                                      "violations": sum(summary["direct_object_write_audit"]["violations"] for summary in summaries.values()),
                                      "all_episodes_clear": all(not row["direct_object_write"] for variant in VARIANTS for row in rows[variant].values())},
        "total_episode_wall_seconds": sum(summary["wall_seconds"]["total"] for summary in summaries.values()),
        "figure_data": {"outcome_matrix": {"environment_seeds": SEEDS, "variant_order": list(VARIANTS),
                                             "success_rows": [[int(rows[variant][seed]["success"]) for variant in VARIANTS] for seed in SEEDS],
                                             "failure_category_rows": [[rows[variant][seed]["failure_category"] for variant in VARIANTS] for seed in SEEDS]},
                        "success_and_Wilson95": [{"variant": variant, "rate": summaries[variant]["full_task_success_rate"],
                                                  "Wilson95": summaries[variant]["full_task_wilson95"]} for variant in VARIANTS],
                        "gate_rejections_by_expected_phase": {variant: summaries[variant]["decisions"]["expected_phase_breakdown"] for variant in GATED}},
        "statistics": protocol["statistics"],
        "interpretation_limits": ["One fixed checkpoint and 30 matched environment seeds; there is no model-seed variation estimate or pooled 90-trial VLA success endpoint.",
                                  "Exact paired p-values do not establish equivalence or noninferiority.",
                                  "Gate rejection identifies the observed stop, not proof that the counterfactual physical episode would succeed.",
                                  "A shortened controller trace after gate rejection is expected; only reached common boundaries can be compared.",
                                  "The perturbation is gate-input contrast only; this does not evaluate controller perception robustness, arbitrary OOD, or end-to-end learned control."],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RESULT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    report = analyze(args.input.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    for variant, summary in report["variants"].items():
        print(json.dumps({"variant": variant, "successes": summary["full_task_successes"], "trials": 30,
                          "Wilson95": summary["full_task_wilson95"], "gate_rejections": summary["gate_rejection_episodes"],
                          "rejection_types": summary["rejection_types"], "recovery_attempts": summary["recovery_attempts"]["total"]}))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
