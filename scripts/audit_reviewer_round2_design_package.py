#!/usr/bin/env python3
"""Emit/check Experiment-D DESIGN metadata, never execute scientific code.

Default: JSON to stdout; this script does not write any file. --check compares
the emitted deterministic record with the separately saved feasibility JSON.
Only the named pure unittest module runs. No broad test discovery, weights,
simulator states, study inference, or scientific outcome estimates are loaded.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "000e0356926a20afac124aafaa574efbb5c46c91"
CUTOFF = "16166b661d4d593e43d005cb24e2e7f35fc6487f"
PROTOCOL = "eval/research/reviewer_round2_experiment_d_protocol_draft.yaml"
SEEDS = "artifacts/research/reviewer_round2_experiment_d_seed_audit.json"
OUTPUT = "artifacts/research/reviewer_round2_experiment_d_feasibility.json"
PACKAGE = (
    "docs/research/reviewer-round2-experiment-d-design.md",
    PROTOCOL, OUTPUT, SEEDS,
    "docs/research/reviewer-round2-boundary-audit-plan.md",
    "docs/research/reviewer_round2_evaluator_specification.md",
    "docs/research/reviewer-round2-response-matrix.md",
    "docs/research/reviewer-round2-experiment-d-resource-audit.md",
    "scripts/audit_reviewer_round2_resources.py",
    "scripts/reviewer_round2_experiment_d_design_checks.py",
    "scripts/audit_reviewer_round2_design_package.py",
    "tests/test_reviewer_round2_experiment_d_design.py",
)
FLAGS = ("execution_authorized", "training_authorized", "study_collection_authorized",
         "model_inference_authorized", "scientific_analysis_authorized")
SOURCES = (
    "eval/research/useful_veto_protocol_final.yaml",
    "scripts/useful_veto_harness.py", "scripts/useful_veto_study_harness.py",
    "scripts/collect_useful_veto_study.py", "scripts/useful_veto_analysis.py",
    "scripts/train_vla_planner.py", "scripts/train_useful_veto_image_only.py",
    "src/mise/learning/vla_planner.py", "src/mise/learning/useful_veto_image_only.py",
    "eval/research/vla_reproducibility_five_seed_protocol.yaml",
    "eval/research/vla_fresh_holdout_protocol.yaml", "eval/research/vla_ood_protocol.yaml",
    "artifacts/research/reviewer_useful_veto_recovery_v1/publication_data.json",
    "docs/research/useful-veto-study.md", "docs/research/useful-veto-comparator-design.md",
    "src/mise/evaluation.py", "configs/full_evaluator.yaml", "src/mise/full_task.py",
    "src/mise/sim.py", "src/mise/planner.py", "assets/generated/mise_full_task.xml",
    "scripts/collect_full_task_data.py", "scripts/build_vla_planner_dataset.py",
    "src/mise/learning/full_task_data.py", "scripts/run_vla_closed_loop_contrast.py",
    "artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json",
    "artifacts/research/useful_veto_image_only_panel.json",
    "artifacts/research/useful_veto_image_only_heldout.json",
    "paper/figures/v05/figs03_labeled_transitions.provenance.json",
    "paper/references-v0.5.md", "paper/revision_v05/closest_work_comparison.md",
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def fingerprint(path, frozen=False):
    payload = (ROOT / path).read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    result = {"path": path, "bytes": len(payload), "sha256": digest}
    if frozen:
        committed = git("show", f"{BASE}:{path}")
        if payload != committed:
            raise RuntimeError(f"Frozen-source discrepancy: {path}")
        result["byte_identical_to_baseline"] = True
        result["baseline_git_blob"] = git("rev-parse", f"{BASE}:{path}").decode().strip()
    return result


def build():
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    changed = git("diff", "--name-status", BASE, "--").decode().splitlines()
    for line in changed:
        status, path = line.split("\t", 1)
        if status != "A" or path not in PACKAGE:
            raise RuntimeError(f"Unexpected historical or out-of-package tracked change: {line}")
    p = yaml.safe_load((ROOT / PROTOCOL).read_text())
    if p["status"] != "DRAFT_NOT_EXECUTION_READY" or any(p.get(k) is not False for k in FLAGS):
        raise RuntimeError("Scientific authority must remain disabled")
    audit = json.loads((ROOT / SEEDS).read_text())
    if audit["base_commit"] != BASE or audit["candidate_collisions"]:
        raise RuntimeError("Candidate population audit invalid")
    if audit["structured_parse_errors"] or audit["yaml_parse_errors"]:
        raise RuntimeError("Incomplete metadata coverage")
    assert audit["timing_payloads_all_byte_identical_to_baseline_before_use"] is True
    assert audit["protected_paths_opened_or_hashed"] is False
    assert audit["scientific_execution"] is False
    splits = p["population"]["d1"]["splits"]
    assert splits == {k: audit["d1_preferred_180"][k] for k in splits}
    assert p["population"]["d2"]["environment_seeds"] == audit["d2_preferred_30"]
    assert p["d1"]["planned_fits"] == 20 and p["d2"]["augmented_fits"] == 5
    assert p["d2"]["assigned_episodes"] == 30 * 2 * 5 * 3
    assert p["author_correction"] == {
        "b5_action_index": 11, "absolute_target_rad": .22, "additive_offset": False,
        "hold_all_ticks": 15, "historical_files_modified": False}
    assert p["primary_analysis"]["eligibility"]["failed_target"] == "drawer_current_open"
    assert p["accounting"]["integrity_failure"] == "global_STOP"
    assert p["d3"]["decision_scope"].startswith("ONE_SHOT")
    assert "no_available_case_replacement" in p["d2"]["quantitative_comparison"]["missingness"]
    source_files = list(SOURCES)
    for family in ("vla_planner_multiseed", "reviewer_useful_veto_v1/image_only"):
        source_files.extend(f"artifacts/models/{family}/seed_{seed}/training_provenance.json"
                            for seed in p["d1"]["fit_seeds"])
    source_fingerprints = [fingerprint(path, frozen=True) for path in source_files]
    docs = [path for path in PACKAGE if path.endswith(".md")]
    links = []
    for path in docs:
        for target in re.findall(r"\]\(([^)]+)\)", (ROOT / path).read_text()):
            if "://" in target or target.startswith("#"):
                continue
            relative = target.split("#", 1)[0]
            destination = ((ROOT / path).parent / relative).resolve()
            if not destination.is_relative_to(ROOT):
                raise RuntimeError(f"Out-of-repository documentation link: {target}")
            relpath = str(destination.relative_to(ROOT))
            if not destination.exists() and relpath != OUTPUT:
                raise RuntimeError(f"Broken local link: {path}: {target}")
            if "#L" in target:
                line = int(target.split("#L", 1)[1])
                assert 0 < line <= len(destination.read_text().splitlines()), target
            links.append({"document": path, "target": target})
    response = (ROOT / "docs/research/reviewer-round2-response-matrix.md").read_text()
    headings = [f"3.{i}" for i in range(1, 12)]
    assert all(re.search(rf"^## {re.escape(h)} ", response, re.M) for h in headings)
    permitted = {"__future__", "argparse", "ast", "collections", "copy", "hashlib",
                 "importlib", "json", "math", "pathlib", "random", "re", "subprocess",
                 "sys", "unittest", "yaml"}
    import_audit = []
    for path in [x for x in PACKAGE if x.endswith(".py")]:
        tree = ast.parse((ROOT / path).read_text(), filename=path)
        modules = {n.module.split(".")[0] for n in ast.walk(tree)
                   if isinstance(n, ast.ImportFrom) and n.module}
        modules.update(a.name.split(".")[0] for n in ast.walk(tree)
                       if isinstance(n, ast.Import) for a in n.names)
        if modules - permitted:
            raise RuntimeError(f"Non-audit import: {path}: {modules - permitted}")
        import_audit.append({"path": path, "modules": sorted(modules)})
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p",
               "test_reviewer_round2_experiment_d_design.py", "-v"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    test_log = result.stdout + result.stderr
    if result.returncode:
        raise RuntimeError(test_log)
    count = int(re.search(r"Ran (\d+) tests", test_log).group(1))
    names = re.findall(r"^(test_\S+) .* \.\.\. ok$", test_log, re.M)
    assert count == len(names)
    if {"torch", "torchvision", "mujoco", "mise"}.intersection(sys.modules):
        raise RuntimeError("Scientific module unexpectedly imported")
    record = {
        "schema_version": "mise.research.experiment-d.design-feasibility.v1",
        "status": p["status"], **{k: p[k] for k in FLAGS},
        "baseline_repository_head": BASE, "completed_scientific_evidence_cutoff": CUTOFF,
        "scope": "Design, committed-source inspection, operational-clock/storage arithmetic and pure synthetic tests only",
        "author_absolute_b5_correction": p["author_correction"],
        "repository_feasibility": {
            "matched_boundary_factorial": "FEASIBLE_IN_DESIGN_NOT_IMPLEMENTED_OR_RUNTIME_VALIDATED",
            "controlled_scope": p["d1"]["scope"],
            "recommendation": "D1 matched target-by-augmentation; D2 deployment-faithful augmentation control; D3 one-shot operational projection",
            "new_adapter_required": True, "modify_A_seed_allowlist": False,
            "unsupported_positive_progress_classes": p["d1"]["progress_labels"]["classes_without_positive_support"],
            "original_panel_is_P0": False,
            "held_out_disturbance": p["held_out_disturbance"],
            "second_task": p["historical_protection"]["second_task"],
            "experiment_c_authorized": False,
        },
        "population": p["population"],
        "seed_audit_summary": {k: audit[k] for k in (
            "committed_file_count", "text_file_count", "text_bytes", "candidate_collisions",
            "structured_parsed_counts", "structured_parse_errors", "yaml_parse_errors",
            "metadata_parser_dependencies", "pyyaml_version", "pure_scanner_fixture_checks_passed",
            "timing_payload_verification_count", "timing_payloads_all_byte_identical_to_baseline_before_use",
            "protected_paths_opened_or_hashed")},
        "boundary_state_corpus": p["source_collection_design"],
        "observability": p["observability"],
        "d1_proposed": p["d1"], "d2_proposed": p["d2"],
        "planned_new_fits_total": 25,
        "augmentation": p["augmentation"], "contrast_response": p["contrast_response"],
        "deployment_aligned_metrics": p["deployment_aligned_metrics"],
        "d1_primary_and_statistics": p["primary_analysis"],
        "d3_operational_consequences": p["d3"],
        "missingness": p["accounting"], "leakage_controls": p["leakage_controls"],
        "reusable_image_only_evidence": p["image_only"],
        "evaluator_recovered": {
            "specification": "docs/research/reviewer_round2_evaluator_specification.md",
            "per_contact_normal_component_strict_lower_cutoff": .001,
            "force_unit": "simulation force units; N under frozen protocol convention; independent calibration UNKNOWN",
            "grasp": "both named jaw bodies; support is any qualifying non-arm contact",
            "handoff": "unsupported A-only -> both -> B-only 1.0s; historical certificate latches",
            "placement_planar_radius_m": .02,
            "placement_linear_angular_speed_max": [.02, .10],
            "placement_dwell_s": 1.0, "drawer_dwell_s": .5,
            "evaluator_timeout_strict_gt_s": 180,
            "skill_timeouts_s": [30, 45, 55], "absolute_control_step_budget": 7500,
            "control_physics_Hz": [30, 500], "physics_timestep_s": .002,
            "initial_settling_physics_steps": 300,
            "clock_origins": "raw simulator time differs from evaluator elapsed; wall time is operational only",
            "direct_write_scope_A": "complete integration-state equality around controller advance",
            "direct_write_scope_B": "historical free-object qpos equality around advance; not full integration state",
            "deliberate_exception": "registered force/index11 intervention outside controller-only guard; no teleport or certificate editing",
        },
        "unresolved_evaluator_details": [
            "independent SI/contact-force calibration not provided",
            "future individual-state visual observability unknown",
            "contact events between 30Hz evaluator updates unobserved",
            "all raw contact forces at every physics substep not archived",
            "full containment/force closure/load-bearing support direction not implemented",
            "new D runtime equivalence and technical worker deadline not validated/frozen",
        ],
        "resource_estimates_low_expected_high": audit["resource_planning_not_benchmarks"],
        "storage_metadata": audit["storage"],
        "training_timing_anchors": audit["training_timing_summaries"],
        "planning_only_precision": {
            "not_outcome_analysis_or_power_proof": True,
            "normal_and_zero_event_examples": audit["precision_planning_not_outcome_analysis"],
            "wilson_full_width_pp_at_p_half": [
                {"independent_n": n, "full_width_pp": 100 * 1.96 / math.sqrt(n + 1.96**2)}
                for n in (30, 40, 50, 60)]},
        "validation": {
            "status": "PASS_STATIC_AND_SYNTHETIC_ONLY",
            "pure_unittest_command": "python3 -m unittest discover -s tests -p test_reviewer_round2_experiment_d_design.py -v",
            "pure_test_count": count, "pure_test_names": names,
            "seed_scanner_fixture_count": len(audit["pure_scanner_fixture_checks_passed"]),
            "imports_static_allowlist": import_audit,
            "historical_tracked_modifications": [], "manuscript_modifications": [],
            "local_document_links_checked": len(links), "broken_local_links": [],
            "reviewer_headings_present": headings,
            "not_a_production_analysis_implementation": True,
            "scientific_training_ran": False, "scientific_inference_ran": False,
            "scientific_simulation_ran": False, "new_scientific_states_created": False,
            "scientific_outcome_analysis_ran": False,
            "note": "Static checks verify named files/contracts; no claim of runtime model/snapshot equivalence",
        },
        "frozen_source_fingerprints": source_fingerprints,
        "design_package_fingerprints_except_self": [fingerprint(x) for x in PACKAGE if x != OUTPUT],
        "intended_new_files_only": list(PACKAGE),
        "author_review_required": p["author_review_required"],
        "stop_after_design_commit_push": True,
    }
    # YAML validity-label keys are integers; normalize to JSON's string-key
    # representation before comparing a regenerated record with its archive.
    return json.loads(json.dumps(record))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    record = build()
    if args.check:
        if record != json.loads((ROOT / OUTPUT).read_text()):
            raise SystemExit("Saved feasibility record differs from current static package")
        print(json.dumps({"status": "PASS", "pure_tests": record["validation"]["pure_test_count"],
                          "frozen_sources": len(record["frozen_source_fingerprints"]),
                          "design_files": len(PACKAGE), "scientific_execution": False}))
    else:
        print(json.dumps(record, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
