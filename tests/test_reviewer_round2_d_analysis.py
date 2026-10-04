"""Synthetic numerical/accounting tests only; no model, simulator or study data."""
from __future__ import annotations
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise import reviewer_round2_d_analysis as d
from mise import reviewer_round2_d_annotations as a


def fixture(count=50, *, all_factors=True):
    rows = []
    for source in range(1, count+1):
        for boundary in (3, 5):
            for assignment in d.ASSIGNMENTS:
                valid = assignment == "sham"
                row = {"synthetic_fixture": True, "record_id": f"fixture:{source}:{boundary}:{assignment}",
                    "source_seed": source, "source_trajectory": f"synthetic-source-{source}", "split": "final_test",
                    "boundary": boundary, "assignment": assignment, "generation_status": "GENERATED",
                    "physical_truth": "VALID" if valid else "INVALID", "physical_validity": "VALID" if valid else "INVALID",
                    "fault_category": "valid" if valid else "invalid_target_loss", "progress_target": boundary,
                    "eligible_phase": boundary, "completed_ids": [1, 7, 2] if boundary == 3 else [1, 7, 2, 3, 4],
                    "failed_predicates": [] if valid else ["drawer_current_open", "drawer_dwell"] if boundary == 3 else ["current_B_only_unsupported"],
                    "observability_category": "CURRENT_IMAGE_OBSERVABLE" if boundary == 3 else "PRIVILEGED_NOT_VISUALLY_OBSERVABLE",
                    "annotation_complete": True, "native_image": f"synthetic/source_{source}_{assignment}.png",
                    "native_image_sha256": hashlib.sha256(f"image{source}{boundary}{assignment}".encode()).hexdigest(),
                    "decoded_rgb_sha256": hashlib.sha256(f"pixels{source}{boundary}{assignment}".encode()).hexdigest(),
                    "decisions": []}
                for cell in d.CELLS:
                    for fit_seed in d.FIT_SEEDS:
                        for contrast in d.FACTORS if all_factors else (1.0,):
                            accepted = valid or cell.startswith("P")
                            prediction = boundary if accepted else 0
                            decision = {"cell": cell, "fit_seed": fit_seed, "contrast": contrast, "accepted": accepted,
                                "predicted_phase": None if cell.startswith("V") else prediction,
                                "predicted_validity": ("VALID_CONTINUATION" if accepted else "INVALID_CONTINUATION") if cell.startswith("V") else None,
                                "route": "NOT_APPLICABLE" if cell.startswith("V") else d.authorization(prediction, boundary, row["completed_ids"])["route"],
                                "legal_set": [] if cell.startswith("V") else d.authorization(prediction, boundary, row["completed_ids"])["legal_set"]}
                            row["decisions"].append(decision)
                rows.append(row)
    return rows


def d2_fixture(count=30):
    return [{"synthetic_fixture": True, "environment_seed": source, "fit_seed": fit_seed, "panel": panel,
             "contrast": contrast, "generation_status": "COMPLETED", "success": panel == "augmented" or source % 2 == 0}
            for source in range(1, count+1) for fit_seed in d.FIT_SEEDS
            for panel in ("original", "augmented") for contrast in d.D2_FACTORS]


class NumericalTests(unittest.TestCase):
    def test_sources_have_no_scientific_imports(self):
        for name in ("reviewer_round2_d_analysis.py", "reviewer_round2_d_annotations.py"):
            tree = ast.parse((ROOT / "src/mise" / name).read_text())
            modules = {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            modules |= {v.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for v in n.names}
            self.assertFalse(modules & {"torch", "torchvision", "mujoco", "numpy", "scipy"})

    def test_frozen_authorization_routes(self):
        completed = [[], [1,7], [1,7,2], [1,7,2,3], [1,7,2,3,4], [1,7,2,3,4,5]]
        values = [d.authorization(p, e, c)["route"] for p,e,c in zip([1,1,2,3,5,5], range(1,7), completed)]
        self.assertEqual(values, ["eligible_phase", "completed_phase_progress", "completed_phase_progress",
                                  "completed_phase_progress", "eligible_phase", "completed_phase_progress"])
        self.assertFalse(d.authorization(0, 3, [1,7,2])["accepted"])

    def test_unknown_model_or_readout_rejected(self):
        rows = fixture(1)
        for mutation in ({"fit_seed": 999}, {"accepted": False}, {"legal_set": [3]}):
            bad = copy.deepcopy(rows); bad[0]["decisions"][0].update(mutation)
            with self.assertRaises(ValueError): d.index_records(bad, [1])
        bad = copy.deepcopy(rows); bad[0]["decisions"][-1]["route"] = "eligible_phase"
        with self.assertRaises(ValueError): d.index_records(bad, [1])

    def test_duplicates_and_unassigned_sources_rejected(self):
        rows = fixture(2)
        with self.assertRaises(ValueError): d.index_records(rows+[rows[0]], [1,2])
        with self.assertRaises(ValueError): d.index_records(rows, [1])
        with self.assertRaises(ValueError): d.index_records(rows, [1,1,2])

    def test_missing_cannot_carry_truth(self):
        rows = fixture(1); rows[0]["generation_status"] = "TECHNICAL_MISSING"
        with self.assertRaises(ValueError): d.index_records(rows, [1])

    def test_truth_aliases_cannot_disagree(self):
        rows=fixture(1); rows[0]["physical_validity"]="INVALID"
        with self.assertRaises(ValueError): d.index_records(rows,[1])

    def test_reconciliation_does_not_replace_or_impute(self):
        rows = fixture(2)
        result = d.reconcile_records(rows[1:], [1,2,3])
        self.assertEqual(result["assigned_slot_count"], 12)
        self.assertEqual(result["recorded_slot_count"], 7)
        self.assertEqual(result["lifecycle_counts"]["ASSIGNED"], 5)
        self.assertEqual(result["truth_counts"]["INDETERMINATE"], 5)

    def test_primary_minimum_30_and_no_b5_requirement(self):
        rows = fixture(50, all_factors=False)
        index = d.index_records(rows, range(1,51))
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "READY")
        for source in range(31,51):
            index[source,3,"disturbance"]["observability_category"] = "PRIVILEGED_NOT_VISUALLY_OBSERVABLE"
        self.assertEqual(d.primary_eligibility(index, range(1,51))["qualifying_count"], 30)
        index[30,3,"disturbance"]["observability_category"] = "PRIVILEGED_NOT_VISUALLY_OBSERVABLE"
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "WITHHELD_FEWER_THAN_30_QUALIFYING_PAIRS")
        index = {k:v for k,v in d.index_records(rows, range(1,51)).items() if k[1] == 3}
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "READY")

    def test_b3_all_assigned_completeness_even_nonqualifying(self):
        rows = fixture(50, all_factors=False)
        index = d.index_records(rows, range(1,51))
        del index[50,3,"sham"]
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "WITHHELD_INCOMPLETE_B3")
        index = d.index_records(rows, range(1,51)); index[50,3,"sham"]["annotation_complete"] = False
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "WITHHELD_INCOMPLETE_B3")
        index = d.index_records(rows, range(1,51)); index[50,3,"sham"]["decision_index"].pop(("V0",42,1.0))
        self.assertEqual(d.primary_eligibility(index, range(1,51))["status"], "WITHHELD_INCOMPLETE_B3")

    def test_integrity_global_priority_over_missing(self):
        index = d.index_records(fixture(2), [1,2]); del index[1,3,"sham"]
        index[2,5,"sham"]["generation_status"] = "INTEGRITY_FAILURE"
        self.assertEqual(d.primary_eligibility(index, [1,2])["status"], "WITHHELD_INTEGRITY_FAILURE")

    def test_assignment_never_defines_eligibility(self):
        index = d.index_records(fixture(31), range(1,32))
        index[31,3,"disturbance"]["physical_truth"] = "VALID"
        index[30,3,"disturbance"]["failed_predicates"] = ["spoon_drawer_support"]
        result = d.primary_eligibility(index, range(1,32))
        self.assertEqual(result["qualifying_count"], 29)
        self.assertNotEqual(result["status"], "READY")

    def test_known_truth_denominators_separate_missing(self):
        index = d.index_records(fixture(2), [1,2]); rows = list(index.values())
        rows[0]["decision_index"].pop(("P0",42,1.0))
        result = d.metrics(rows, ("P0",42,1.0))
        self.assertEqual(result["counts"]["known_valid_truth"], 4)
        self.assertEqual(result["counts"]["missing_valid_prediction"], 1)
        self.assertIsNone(result["valid_acceptance"])
        self.assertIsNone(result["balanced_monitoring_accuracy"])
        self.assertEqual(result["invalid_rejection"], 0)
        self.assertEqual(result["complete_prediction_denominators"]["valid"], 3)
        self.assertEqual(result["complete_prediction_denominators"]["invalid"], 4)
        self.assertEqual(result["available_prediction_descriptive_rates"]["valid_acceptance"], 1)
        self.assertEqual(result["available_prediction_descriptive_rates"]["balanced_monitoring_accuracy"], .5)
        self.assertIsNone(result["progress_rates"]["exact"])
        self.assertEqual(result["available_prediction_progress_rates"]["exact"], 1)

    def test_effect_formula(self):
        result = d.effects({"P0": .5, "P1": .6, "V0": .8, "V1": .95})
        self.assertAlmostEqual(result["V0_minus_P0"], .3)
        self.assertAlmostEqual(result["interaction"], .05)

    def test_joint_bootstrap_draws_are_fixed_source_panel(self):
        first = list(d.source_draws(range(1,51), draws=100))
        self.assertEqual(first, list(d.source_draws(range(1,51), draws=100)))
        self.assertTrue(all(len(row)==50 for row in first))
        self.assertTrue(any(len(set(row))<50 for row in first))
        self.assertTrue(all(set(row) <= set(range(1,51)) for row in first))

    def test_fixed_panel_is_not_best_seed_selection(self):
        rows=fixture(30,all_factors=False)
        for row in rows:
            if row["assignment"] == "disturbance":
                for decision in row["decisions"]:
                    if decision["cell"] == "V0" and decision["fit_seed"] == 42:
                        decision.update(accepted=True,predicted_validity="VALID_CONTINUATION")
        result=d.analyze_d1(rows,assigned_sources=range(1,31),draws=10,synthetic=True)
        self.assertAlmostEqual(result["contrasts"]["1.0"]["effects"]["V0_minus_P0"]["estimate"],40)
        self.assertEqual(result["contrasts"]["1.0"]["fixed_panel_BMA"]["V0"]["range"],[.5,1])

    def test_constant_fractional_panel_with_variable_eligible_draw_size_is_degenerate(self):
        rows=fixture(50,all_factors=False)
        for row in rows:
            if row["source_seed"] > 30 and row["boundary"] == 3:
                row["observability_category"]="PRIVILEGED_NOT_VISUALLY_OBSERVABLE"
            if row["assignment"] == "disturbance":
                for decision in row["decisions"]:
                    if decision["cell"]=="V0" and decision["fit_seed"]==42:
                        decision.update(accepted=True,predicted_validity="VALID_CONTINUATION")
        result=d.analyze_d1(rows,assigned_sources=range(1,51),draws=100,synthetic=True)
        self.assertEqual(result["contrasts"]["1.0"]["effects"]["V0_minus_P0"]["status"],"WITHHELD_ZERO_EMPIRICAL_VARIATION")

    def test_interval_undefined_and_degenerate(self):
        result = d.interval([1,1,1]); self.assertIsNone(result["interval"])
        self.assertEqual(result["empirical_percentiles"], [1,1])
        self.assertIsNone(d.interval([1,None,2])["interval"])
        self.assertEqual(d.interval([0,1,2,3,4])["interval"], [.1,3.9])

    def test_full_10000_draw_synthetic_d1(self):
        result = d.analyze_d1(fixture(50), assigned_sources=range(1,51), synthetic=True)
        self.assertEqual(result["bootstrap_draws"], 10000)
        self.assertEqual(result["fixed_fit_seeds"], list(d.FIT_SEEDS))
        self.assertEqual(result["contrasts"]["1.0"]["effects"]["V0_minus_P0"]["estimate"], 50)
        self.assertIsNone(result["contrasts"]["1.0"]["effects"]["V0_minus_P0"]["interval"])
        self.assertEqual(result["contrasts"]["1.0"]["effects"]["interaction"]["estimate"], 0)

    def test_b5_does_not_change_primary_numerics(self):
        rows = fixture(30, all_factors=False)
        before = d.analyze_d1(rows, assigned_sources=range(1,31), draws=20, synthetic=True)
        after = d.analyze_d1([r for r in rows if r["boundary"]==3], assigned_sources=range(1,31), draws=20, synthetic=True)
        self.assertEqual(before["contrasts"]["1.0"]["effects"], after["contrasts"]["1.0"]["effects"])

    def test_missing_other_contrast_does_not_block_clean(self):
        result = d.analyze_d1(fixture(30, all_factors=False), assigned_sources=range(1,31), draws=10, synthetic=True)
        self.assertIsNotNone(result["contrasts"]["1.0"]["effects"])
        self.assertIsNone(result["contrasts"]["0.5"]["effects"])

    def test_scientific_contract_cannot_reduce_population_or_draws(self):
        with self.assertRaises(ValueError): d.analyze_d1([], assigned_sources=[1], draws=10)
        with self.assertRaises(ValueError): d.analyze_d2([], assigned_sources=[1], draws=10)

    def test_full_10000_draw_synthetic_d2(self):
        result = d.analyze_d2(d2_fixture(), assigned_sources=range(1,31), synthetic=True)
        self.assertEqual(result["assigned_episodes"], 900)
        self.assertEqual(result["contrasts"]["1.0"]["effect_pp"], 50)
        self.assertEqual(result["contrasts"]["1.0"]["per_fit_paired_transitions"]["42"]["augmented_only_success"], 15)
        self.assertIsNotNone(result["contrasts"]["1.0"]["interval"])

    def test_d2_one_missing_pair_withholds_only_its_condition(self):
        rows = d2_fixture(); rows.pop(0)
        result = d.analyze_d2(rows, assigned_sources=range(1,31), draws=100, synthetic=True)
        self.assertIsNone(result["contrasts"]["1.0"]["effect_pp"])
        self.assertEqual(result["contrasts"]["0.5"]["effect_pp"], 50)
        self.assertEqual(len(result["contrasts"]["1.0"]["unknown_pairs"]), 1)

    def test_d2_unknown_not_failure(self):
        rows = d2_fixture(); rows[0].update(generation_status="TECHNICAL_MISSING", success=None)
        result = d.analyze_d2(rows, assigned_sources=range(1,31), draws=10, synthetic=True)
        self.assertEqual(result["contrasts"]["1.0"]["status"], "WITHHELD_UNKNOWN_PAIR_OUTCOME")
        rows[0]["success"] = False
        with self.assertRaises(ValueError): d.analyze_d2(rows, assigned_sources=range(1,31), draws=10, synthetic=True)

    def test_d2_integrity_is_global_not_local_condition(self):
        rows=d2_fixture(); rows[0].update(generation_status="INTEGRITY_FAILURE",success=None)
        result=d.analyze_d2(rows,assigned_sources=range(1,31),draws=10,synthetic=True)
        self.assertTrue(all(c["status"]=="WITHHELD_INTEGRITY_FAILURE" for c in result["contrasts"].values()))

    def test_d2_worker_normalization_requires_close_hash_and_parent_reap(self):
        episode={"seed":1,"environment_seed":1,"panel":"original","fit_seed":42,"contrast":1.0,
                 "purpose":"NON_STUDY_COMMISSIONING","protocol_sha256":"c"*64,"success":False,
                 "generation_status":"GENERATED","environment_closed_before_publication":True}
        completion={k:episode[k] for k in ("seed","panel","fit_seed","contrast","purpose","protocol_sha256")}
        completion.update(status="COMPLETE",environment_closed=True,episode={"path":"fixture/episode.json","sha256":"a"*64})
        parent={"seed":1,"exit_code":0,"worker_reaped":True,"completion_verified":True,
                "verified":{"completion_sha256":"b"*64,"result":completion["episode"]}}
        result=d.normalize_d2_worker(episode,completion,parent,episode_sha256="a"*64,completion_sha256="b"*64)
        self.assertEqual(result["generation_status"],"COMPLETED")
        self.assertFalse(result["success"])
        for field,value in (("exit_code",-9),("worker_reaped",False),("completion_verified",False)):
            with self.assertRaises(ValueError): d.normalize_d2_worker(episode,completion,{**parent,field:value},episode_sha256="a"*64,completion_sha256="b"*64)
        with self.assertRaises(ValueError): d.normalize_d2_worker(episode,completion,parent,episode_sha256="d"*64,completion_sha256="b"*64)

    def test_d3_stop_has_no_future_success_or_recovery_imputation(self):
        rows = fixture(1, all_factors=False)
        for row in rows:
            row["continuation"] = {"status": "OBSERVED", "success": True, "controller_done": True,
                "independent_success": True, "recovery_attempt_increment": 1, "control_step_increment": 100,
                "simulation_time_increment": 3.334, "wall_seconds": 4.0, "termination_reason": "completed"}
        report = d.project_d3(rows, assigned_sources=[1], trajectory_validation={"passed":True,"sha256":"a"*64})
        stopped = next(r for r in report["records"] if not r["accepted"])
        self.assertFalse(stopped["monitor_projection"]["task_completion"])
        self.assertEqual(stopped["monitor_projection"]["physical_future"], "UNOBSERVED")
        self.assertEqual(stopped["monitor_projection"]["recovery_attempt_increment"], 0)
        self.assertTrue(stopped["schedule_success_forgone"])
        self.assertTrue(stopped["recoverable_invalidity"])
        self.assertIsNone(stopped["inference_wall_time"])
        self.assertTrue(stopped["inference_cost_unknown"])
        self.assertEqual(stopped["mechanical_execution_avoided_steps"],100)
        self.assertEqual(stopped["schedule_continuation_wall_seconds"],4)
        self.assertIsNone(stopped["worker_wall_time"])

    def test_d3_missing_continuation_is_not_failed_schedule(self):
        report=d.project_d3(fixture(1,all_factors=False),assigned_sources=[1])
        stopped=next(r for r in report["records"] if not r["accepted"])
        self.assertFalse(stopped["monitor_projection"]["task_completion"])
        self.assertIsNone(stopped["schedule_success_forgone"])
        self.assertEqual(stopped["schedule_outcome"]["status"],"UNOBSERVED")

    def test_d3_accepted_requires_validation_and_observed_suffix(self):
        report = d.project_d3(fixture(1, all_factors=False), assigned_sources=[1])
        accepted = next(r for r in report["records"] if r["accepted"])
        self.assertIsNone(accepted["monitor_projection"]["task_completion"])
        self.assertEqual(accepted["monitor_projection"]["physical_future"], "UNOBSERVED")


class AnnotationTests(unittest.TestCase):
    def package(self):
        return a.blind_package(fixture(1,all_factors=False), secret=b"synthetic-secret"*3)

    def rater(self, name, package):
        return {"rater_id":name,"rater_kind":"HUMAN","independent_blinded":True,
            "records":[{"opaque_id":r["opaque_id"],"category":"CURRENT_IMAGE_OBSERVABLE","cue":"present",
                        "target_visibility":"visible","rationale":"Synthetic contract fixture, not actual human evidence"} for r in package["records"]]}

    def test_public_fields_and_paths_do_not_leak(self):
        public, private = self.package(); a.validate_public_package(public)
        text = json.dumps(public)
        for forbidden in ("source_seed", "sham", "disturbance", "physical_truth", "future", "source_1"):
            self.assertNotIn(forbidden, text)
        self.assertTrue(all(set(row)==a.PUBLIC_KEYS for row in public["records"]))
        self.assertEqual(len(private["records"]), 4)

    def test_blind_original_path_rejected(self):
        public,_ = self.package(); public["records"][0]["native_RGB"] = "source_14001_sham.png"
        with self.assertRaises(ValueError): a.validate_public_package(public)

    def test_missing_staffing_never_fabricated(self):
        public,_ = self.package()
        result = a.validate_human_annotations(public, {}, {})
        self.assertEqual(result["status"], "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED")

    def test_two_humans_required(self):
        public,_ = self.package(); first=self.rater("fixture-A",public); second=self.rater("fixture-A",public)
        with self.assertRaises(ValueError):
            a.validate_human_annotations(public,first,second,staffing={"confirmed":True,"annotator_ids":["fixture-A","fixture-B"]})
        second=self.rater("fixture-B",public); second["rater_kind"]="AI"
        with self.assertRaises(ValueError):
            a.validate_human_annotations(public,first,second,staffing={"confirmed":True,"annotator_ids":["fixture-A","fixture-B"]})

    def test_disagreement_needs_independent_adjudication(self):
        public,_=self.package(); first=self.rater("fixture-A",public); second=self.rater("fixture-B",public)
        second["records"][0]["cue"]="uncertain"
        staff={"confirmed":True,"annotator_ids":["fixture-A","fixture-B"],"adjudicator_id":"fixture-C"}
        result=a.validate_human_annotations(public,first,second,staffing=staff)
        self.assertEqual(result["status"],"ANNOTATION_INCOMPLETE")
        adjudicator=self.rater("fixture-C",public); adjudicator["records"]=adjudicator["records"][:1]
        result=a.validate_human_annotations(public,first,second,adjudicator,staffing=staff)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["records"][0]["adjudicator_id"],"fixture-C")

    def test_unresolved_category_blocks_completeness(self):
        public,_=self.package(); first=self.rater("fixture-A",public); second=self.rater("fixture-B",public)
        first["records"][0]["category"]=second["records"][0]["category"]="OBSERVABILITY_UNDETERMINED"
        result=a.validate_human_annotations(public,first,second,staffing={"confirmed":True,"annotator_ids":["fixture-A","fixture-B"]})
        self.assertFalse(result["annotation_complete"])

    def test_history_cannot_become_visible_from_assignment(self):
        label={"annotation_complete":True,"category":"CURRENT_IMAGE_OBSERVABLE","cue":"present"}
        self.assertEqual(a.physical_category({"boundary":5,"failed_predicates":["historical_handoff"],"assignment":"sham"},label),"TEMPORAL_HISTORY_DEPENDENT")
        self.assertEqual(a.physical_category({"boundary":3,"failed_predicates":["drawer_current_open","drawer_dwell"]},label),"CURRENT_IMAGE_OBSERVABLE")

    def test_b5_visible_current_loss_does_not_certify_contact_history(self):
        label={"annotation_complete":True,"category":"CURRENT_IMAGE_OBSERVABLE","cue":"present",
               "target_visibility":"visible","rationale":"Synthetic rubric fixture: spoon visibly on table outside receiver gripper."}
        row={"boundary":5,"failed_predicates":["current_B_only_unsupported"]}
        self.assertEqual(a.physical_category(row,label),"CURRENT_IMAGE_OBSERVABLE")
        self.assertEqual(a.physical_category({**row,"assignment":"sham"},label),"CURRENT_IMAGE_OBSERVABLE")
        self.assertEqual(a.physical_category({**row,"failed_predicates":["current_B_only_unsupported","historical_handoff"]},label),"TEMPORAL_HISTORY_DEPENDENT")
        self.assertEqual(a.physical_category({**row,"failed_predicates":["current_B_only_unsupported","no_violations"]},label),"PRIVILEGED_NOT_VISUALLY_OBSERVABLE")
        self.assertEqual(a.physical_category(row,{**label,"cue":"uncertain"}),"PRIVILEGED_NOT_VISUALLY_OBSERVABLE")
        self.assertEqual(a.physical_category(row,{**label,"rationale":""}),"PRIVILEGED_NOT_VISUALLY_OBSERVABLE")

    def test_available_descriptive_rate_has_no_absent_class_imputation(self):
        rows=[row for row in fixture(1,all_factors=False) if row["assignment"]=="sham"]
        index=d.index_records(rows,[1]); result=d.metrics(list(index.values()),("P0",42,1.0))
        self.assertEqual(result["complete_prediction_denominators"]["invalid"],0)
        self.assertIsNone(result["available_prediction_descriptive_rates"]["invalid_rejection"])
        self.assertIsNone(result["available_prediction_descriptive_rates"]["balanced_monitoring_accuracy"])

    def test_png_metadata_is_rejected(self):
        signature=b"\x89PNG\r\n\x1a\n"
        iend=b"\0\0\0\0IEND"+b"\0"*4
        a.assert_safe_png(signature+iend)
        with self.assertRaises(ValueError): a.assert_safe_png(signature+b"\0\0\0\0tEXt"+b"\0"*4+iend)
        with self.assertRaises(ValueError): a.assert_safe_png(signature+iend+b"source_14001")


class MergeAndGuardTests(unittest.TestCase):
    def test_merge_identity_and_duplicate_shards(self):
        row=fixture(1,all_factors=False)[0]; decisions=row.pop("decisions")
        manifest={"schema":"mise.D.boundary.records.v1","purpose":"NON_STUDY_COMMISSIONING","records":[row]}
        model={"cell":"P0","fit_seed":42,"checkpoint_sha256":"a"*64}
        dec={**decisions[0],**model,"record_id":row["record_id"],"source_seed":1,"boundary":3,"assignment":"sham",
             "image_sha256":row["native_image_sha256"],"decoded_rgb_sha256":row["decoded_rgb_sha256"]}
        shard={"schema":"mise.D.boundary.predictions.v1","purpose":"NON_STUDY_COMMISSIONING","manifest_sha256":"b"*64,"model":model,"records":[dec]}
        result=d.merge_analysis_inputs(manifest,[shard],manifest_sha256="b"*64)
        self.assertEqual(len(result[0]["decisions"]),1)
        self.assertFalse(result[0]["annotation_complete"])
        with self.assertRaises(ValueError): d.merge_analysis_inputs(manifest,[shard,shard],manifest_sha256="b"*64)
        with self.assertRaises(ValueError): d.merge_analysis_inputs(manifest,[shard],manifest_sha256="c"*64)

    def test_analyzer_denies_before_input_load(self):
        path=ROOT/"scripts/analyze_reviewer_round2_d.py"
        spec=importlib.util.spec_from_file_location("guarded_d_analysis",path); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        argv=[str(path),"--protocol","not-approved.yaml","--mode","scientific","--input","must-not-read.json","--output","must-not-write.json"]
        with patch.object(sys,"argv",argv), patch.object(module,"authorize",side_effect=PermissionError("not authorized")), patch.object(module,"load_bundle") as loader:
            with self.assertRaises(PermissionError): module.main()
            loader.assert_not_called()

    def test_scientific_bundle_requires_committed_input_seal_before_read(self):
        path=ROOT/"scripts/analyze_reviewer_round2_d.py"
        spec=importlib.util.spec_from_file_location("guarded_d_analysis_seal",path); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        authority={"mode":"scientific","document":{},"purpose":"SCIENTIFIC"}
        with patch.object(Path,"read_text",side_effect=AssertionError("Must not read unsealed input")):
            with self.assertRaises(ValueError): module.load_bundle(ROOT/"unsealed-analysis-input.json",authority)

    def test_synthetic_existing_log_reconstruction(self):
        completed=[[],[1,7],[1,7,2],[1,7,2,3],[1,7,2,3,4],[1,7,2,3,4,5]]
        frames=[]
        for e,(p,c) in enumerate(zip([1,1,2,3,5,5],completed),1):
            rule=d.authorization(p,e,c)
            frames.append({"completed_steps":c,"decision":{"expected_phase":e,"predicted_phase":p,"accepted":True,
                "acceptance_reason":rule["route"],"command":"Set the table.","simulation_seconds":float(e),"control_step_index":e}})
        audit=d.reconstruct_boundary_audit({"frames":frames})
        self.assertEqual(len(audit["records"]),6)
        self.assertTrue(all(r["recorded_training_target"] is None and r["physical_validity"]=="UNKNOWN_NOT_STORED" for r in audit["records"]))


if __name__ == "__main__":
    unittest.main()
