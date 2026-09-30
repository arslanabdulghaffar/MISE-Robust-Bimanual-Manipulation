"""Assemble commissioning gates/yields, never research monitor efficacy."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifacts/research/useful_veto_commissioning_v1"


def read(path):
    return json.loads(path.read_text())


def fingerprint(path):
    return {"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def summarize(output):
    validation = read(BASE / "harness_validation_03/validation.json")
    snapshot_audit = read(ROOT / "artifacts/research/useful_veto_snapshot_audit_v1/audit.json")
    batches = sorted((ROOT / "artifacts/research").glob("useful_veto_observability_batch_*.json"))
    annotations = {}
    for path in batches:
        batch = read(path)
        for key in ("model_prediction_visibility", "downstream_outcome_visibility", "privileged_truth_visibility", "assignment_visibility"):
            if batch[key] is not False:
                raise ValueError(f"Blinding failed: {path}:{key}")
        for row in batch["records"]:
            if row["annotation_id"] in annotations:
                raise ValueError("Duplicate annotation ID")
            annotations[row["annotation_id"]] = row
    candidates, all_images, selected_records = {}, {}, []
    for name in ("kernel_01", "retention_short_02"):
        directory = BASE / name
        summary = read(directory / "generation_summary.json")
        records = summary["records"]
        expected_seeds = list(range(99101, 99111))
        if summary["seeds"] != expected_seeds:
            raise ValueError("Commissioning source allocation changed")
        reached = [r for r in records if "assignment" in r]
        target_boundaries = (3, 5) if name == "kernel_01" else (5,)
        if any(type(r["seed"]) is not int or r["seed"] not in expected_seeds or r["boundary"] not in target_boundaries for r in records):
            raise ValueError("Unexpected source/boundary in commissioning records")
        candidate = {"kind": "physical_generation_only_not_monitor_efficacy", "boundaries": {},
                     "source_seeds": summary["seeds"], "manifest": fingerprint(directory / "generation_summary.json")}
        for boundary in target_boundaries:
            cells = [r for r in reached if r["boundary"] == boundary]
            by_key = {(r["seed"], r["assignment"]): r for r in cells}
            if len(by_key) != len(cells):
                raise ValueError("Duplicated generated state")
            pairs, preserved_shams, source_valid_shams = [], [], []
            replay_rows, unmatched_sources = [], []
            non_evaluable = [r for r in records if r["boundary"] == boundary and "assignment" not in r]
            for seed in range(99101, 99111):
                sham = by_key.get((seed, "equal_duration_sham"))
                disturbed = by_key.get((seed, "physical_disturbance"))
                absent = [r for r in non_evaluable if r["seed"] == seed]
                if not ((sham is not None and disturbed is not None and not absent)
                        or (sham is None and disturbed is None and len(absent) == 1 and absent[0]["status"] == "boundary_unreached")):
                    unmatched_sources.append(seed)
                if sham and disturbed:
                    for field in ("before", "start_time", "end_time", "duration_s", "original_action"):
                        if sham["generation"][field] != disturbed["generation"][field]:
                            raise ValueError(f"Unmatched source/timing: {name}:{seed}:{boundary}:{field}")
                if sham and sham["generation"]["before"]["status"] == "valid":
                    source_valid_shams.append(seed)
                    if sham["generation"]["after"]["status"] == "valid":
                        preserved_shams.append(seed)
                if (sham and disturbed and sham["generation"]["after"]["status"] == "valid"
                        and disturbed["generation"]["after"]["status"] == "invalid_target_loss"):
                    pairs.append(seed)
                for assignment in ("equal_duration_sham", "physical_disturbance"):
                    row = by_key.get((seed, assignment))
                    if row:
                        replay = read(directory / f"seed_{seed}_boundary_{boundary}_{assignment}_replay.json")
                        replay_rows.append(replay)
                        if not row["generation"]["external_force_reset"] or not row["generation"]["controller_motion_action_unchanged"]:
                            raise ValueError("Intervention invariant failed")
            assignments = {label: dict(Counter(r["generation"]["after"]["status"] for r in cells if r["assignment"] == label))
                           for label in ("equal_duration_sham", "physical_disturbance")}
            if any(r["assignment"] not in assignments for r in cells):
                raise ValueError("Unknown assignment")
            complete = len(cells) == 20 and len(replay_rows) == 20
            repeat_pass = bool(replay_rows) and all(r["passed"] for r in replay_rows)
            preserved = len(source_valid_shams) > 0 and source_valid_shams == preserved_shams
            candidate["boundaries"][str(boundary)] = {
                "assigned_sources": 10, "reached_sources": len({r["seed"] for r in cells}),
                "state_counts_by_assignment": assignments,
                "qualifying_pair_count": len(pairs), "qualifying_pair_seeds": pairs,
                "source_valid_sham_count": len(source_valid_shams), "preserved_valid_sham_count": len(preserved_shams),
                "source_valid_sham_losses": sorted(set(source_valid_shams)-set(preserved_shams)),
                "repeat_checks": len(replay_rows), "repeat_equality_passed": repeat_pass,
                "all_assigned_reached_and_complete": complete,
                "all_assigned_sources_accounted": not unmatched_sources,
                "unmatched_source_ids": unmatched_sources,
                "non_evaluable_source_count": len(non_evaluable),
                "matched_source_and_elapsed_time": True,
                "sham_validity_preserved": preserved,
                "prospective_feasibility_screen_passed": bool(len(pairs)>=8 and preserved and repeat_pass and not unmatched_sources),
            }
            if (name, boundary) in (("kernel_01", 3), ("retention_short_02", 5)):
                selected_records.extend(cells)
        candidates[name] = candidate
        for row in reached:
            for image in (row["source_native_rgb"], row["native_rgb"]):
                all_images[Path(image["path"]).stem] = image
    missing = sorted(set(all_images)-set(annotations))
    extra = sorted(set(annotations)-set(all_images))
    if missing or extra:
        raise ValueError(f"Incomplete blind annotation coverage: missing={missing}; extra={extra}")
    for aid, image in all_images.items():
        if annotations[aid]["image"] != image:
            raise ValueError(f"Annotation image binding mismatch: {aid}")
        if fingerprint(ROOT / image["path"])["sha256"] != image["sha256"]:
            raise ValueError(f"Image changed: {aid}")
    selected_visibility = {}
    for boundary in (3, 5):
        rows = [r for r in selected_records if r["boundary"] == boundary]
        selected_visibility[str(boundary)] = {
            "raw_blind_category_by_truth": {truth: dict(Counter(annotations[r["annotation_id"]]["category"] for r in rows if r["generation"]["after"]["status"] == truth))
                                           for truth in sorted({r["generation"]["after"]["status"] for r in rows})},
            "visible_fault_cue_by_truth": {truth: dict(Counter(annotations[r["annotation_id"]]["visible_fault_cue"] for r in rows if r["generation"]["after"]["status"] == truth))
                                          for truth in sorted({r["generation"]["after"]["status"] for r in rows})},
        }
    comparator = read(ROOT / "artifacts/research/useful_veto_comparator_audit.json")
    statistics = read(ROOT / "artifacts/research/useful_veto_statistics_validation.json")
    seed_audit = read(ROOT / "artifacts/research/useful_veto_seed_reservation_audit.json")
    seed_supplement = read(ROOT / "artifacts/research/useful_veto_seed_metadata_supplement.json")
    contracts = read(ROOT / "artifacts/research/useful_veto_contract_verification.json")
    integrity = read(ROOT / "artifacts/research/useful_veto_frozen_integrity_audit.json")
    for row in contracts["implementation_and_test_files"]:
        if fingerprint(ROOT / row["path"])["sha256"] != row["sha256"]:
            raise ValueError(f"Implementation changed after contract verification: {row['path']}")
    checks = {
        "pause_restore_and_clone_replay_equality": validation["passed"],
        "immediate_ground_truth_model_contact_and_independence": snapshot_audit["passed"],
        "drawer_kernel_reproducible_and_sham_preserved": candidates["kernel_01"]["boundaries"]["3"]["prospective_feasibility_screen_passed"],
        "short_retention_kernel_reproducible_and_sham_preserved": candidates["retention_short_02"]["boundaries"]["5"]["prospective_feasibility_screen_passed"],
        "observability_complete_before_model_inference": not missing and not extra,
        "image_only_target_conflicts_resolved": not comparator["violations"] and comparator["chosen_physical_phase_conflicts"] == 0,
        "text_only_interpretation_defined": comparator["text_only_choice"] is not None,
        "statistics_synthetic_validation": statistics["synthetic_tests_failed"] == 0,
        "known_local_seed_reservation": bool(seed_audit["reservation_supported_by_available_local_manifests"] and seed_supplement["reservation_supported_after_supplement"]),
        "guarded_comparator_and_all_pure_contract_tests": contracts["passed"],
        "frozen_baseline_bytes_modes_and_gitlink_unchanged": integrity["all_frozen_tracked_bytes_types_and_git_modes_match"],
    }
    report = {
        "schema_version": "mise.useful-veto.commissioning.v1", "base_research_commit": "ce3fbcfea988723bfd7df70b19559a5dddb0320e",
        "kind": "commissioning_only_not_research_efficacy", "checks": checks,
        "physical_and_design_checks_passed": all(checks.values()),
        "ready_to_freeze": all(checks.values()), "candidates": candidates,
        "selected_design_if_checks_pass": {"boundary3": "kernel_01_drawer_negative1N_1s_plus0.5s_settle",
                                           "boundary5": "retention_short_02_open_target_entire0.5s_6plus9ticks"},
        "selection_disclosure": "Shorter retention duration commissioned after seed99101 long-sham loss; all candidates/ten source IDs retained; no model predictions or study outcomes used.",
        "source_environment_seeds_used": list(range(99101,99111)),
        "independent_commissioning_seed_count": 10, "generated_states_across_candidates": sum(sum(sum(c.values()) for c in b["state_counts_by_assignment"].values()) for v in candidates.values() for b in v["boundaries"].values()),
        "native_images_with_blind_records": len(all_images), "blinded_annotation_files": [fingerprint(p) for p in batches],
        "raw_observability_category_counts_all_images": dict(Counter(r["category"] for r in annotations.values())),
        "selected_design_observability": selected_visibility,
        "annotation_limit": "AI-assisted blinded native-image inspection, not human validation; raw labels retained; absent visual cue never certifies physical validity.",
        "training_runs": 0, "frozen_VLA_inference_calls": 0, "study_seed_runs": 0,
        "experiment_B_runs": 0, "experiment_C_runs": 0,
        "execution_authorized": False, "training_authorized": False, "model_inference_authorized": False,
        "tensor_and_hardware_preflight_performed": False,
        "evidence": [fingerprint(p) for p in (
            BASE / "harness_validation_03/validation.json", ROOT / "artifacts/research/useful_veto_snapshot_audit_v1/audit.json",
            ROOT / "artifacts/research/useful_veto_comparator_audit.json", ROOT / "artifacts/research/useful_veto_statistics_validation.json",
            ROOT / "artifacts/research/useful_veto_seed_reservation_audit.json", ROOT / "artifacts/research/useful_veto_seed_metadata_supplement.json",
            ROOT / "artifacts/research/useful_veto_contract_verification.json", ROOT / "artifacts/research/useful_veto_frozen_integrity_audit.json")],
        "summarizer_sha256": fingerprint(Path(__file__))["sha256"],
    }
    with output.open("x") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"checks": checks, "states": report["generated_states_across_candidates"], "images": len(all_images)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    summarize(parser.parse_args().output.resolve())
