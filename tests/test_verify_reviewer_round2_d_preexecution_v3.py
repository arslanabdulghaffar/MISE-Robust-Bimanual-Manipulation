"""Pure final-metadata contract tests; no commissioning or scientific execution."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("final_d_v3",ROOT/"scripts/verify_reviewer_round2_d_preexecution_v3.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def descriptor(name):
    return {"path":name,"sha256":"a"*64}


def scientific_fixture():
    draft = yaml.safe_load((ROOT/v.DRAFT).read_text())
    doc = copy.deepcopy(draft)
    doc.update(status="READY_FOR_AUTHOR_EXECUTION_REVIEW",baseline_repository_head=v.BASE,repository_binding=v.git_binding(),
               trajectory_equivalence_proof=descriptor(v.RECOVERY+"trajectory_equivalence_v3.json"),
               observability_primary_scientific_readiness=v.STAFFING)
    doc["population"]["reservation_status"] = "REFRESHED_DISJOINT_ASSIGNED_NOT_EXECUTION_AUTHORITY"
    doc["population"]["historical_scan"] = v.RECOVERY+"seed_audit_v3.json"
    pop = doc["population"]["d1"]
    pop["assigned_sources"] = pop.pop("assigned_sources_recommended"); pop.pop("alternative_allocations")
    for key in ("d1","d2"):
        doc[key]["training"].update(gradient_clip_global_norm=1.0,validation_precision="FP32_clean")
    doc["d2"]["training"]["training_precision"] = "CUDA_BF16"
    doc["d2"]["deployment_adapter_validation"] = "PASSED_SIX_RESERVED_NONSTUDY_FRESH_WORKERS"
    doc["augmentation"].update(future_library_version_freeze_required=False,library_versions_frozen_in="versions")
    primary = doc["primary_analysis"]
    primary["minimum_qualifying_pairs"] = primary.pop("minimum_qualifying_pairs_proposed")
    doc["source_collection_design"]["snapshot_model_execution_validation"] = "PASSED_RESERVED_NONSTUDY_COMMISSIONING"
    doc["accounting"]["wall_deadline_semantics"] = "Technical missingness and global stop, not a physical failure; no retry or replacement."
    doc["d3"].update(accepted_outcome_reuse_requires_future_identical_trajectory_validation=False,
        accepted_outcome_reuse_requires_bound_identical_trajectory_validation=True,
        trajectory_validation=doc["trajectory_equivalence_proof"],trajectory_equivalence_validation=doc["trajectory_equivalence_proof"],
        trajectory_validation_scope="Four non-study twin continuations plus hash-bound schedule-only source audit; not global determinism or scientific outcome evidence.")
    doc["observability"]["staffing"] = {"confirmed":False,"annotator_ids":[],"adjudicator_id":None,"status":v.STAFFING}
    doc["observability"]["stage_gate"] = {"primary_analysis_requires_two_independent_humans_and_blinded_adjudication":True,
        "collection_or_training_authorized_by_READY":False,"later_collection_training_requires_separate_author_decision":True}
    return doc,draft


def proof_fixture():
    freeze = {"source_sha256":{name:"a"*64 for name in (v.CHECKER,v.OLD_CHECKER,v.HARNESS)},"asset_sha256":{"asset":"b"*64}}
    document = {"implementation_source_freeze":descriptor(v.FREEZE),"pure_tests":descriptor("tests"),"seed_audit":descriptor("audit"),
                "failed_provenance_v2_evidence":descriptor("old_failure"),
                "model_parent_exit":descriptor("parent_exit"),"preservation_and_contracts":descriptor("preservation"),
                "commissioning":{name:descriptor(name) for name in ("collection","models","d2")}}
    proof = {"schema":"mise.D.trajectory-equivalence.v1","checker_version":2,"purpose":"NON_STUDY_COMMISSIONING","passed":True,
        "static_metadata_only":True,"scientific_analysis":False,"new_model_or_simulator_execution":False,
        "global_determinism_established":False,"scientific_trajectories_tested":False,"task_outcomes_aggregated":False,
        "checkpoint_or_snapshot_loaded":False,"checker_actual_immutable_source_passed":True,
        "source_sha256":copy.deepcopy(freeze["source_sha256"]),"asset_sha256":copy.deepcopy(freeze["asset_sha256"]),
        "checks":dict.fromkeys(("identical_actions","identical_physics","identical_clock","identical_evaluator","no_later_model_calls"),True),
        "source_seed":1000003,"branch_count":4,
        "source_freeze":document["implementation_source_freeze"],"test_report":document["pure_tests"],"seed_audit":document["seed_audit"],
        "preserved_failure":document["failed_provenance_v2_evidence"],"checker":descriptor(v.CHECKER),
        "old_checker":descriptor(v.OLD_CHECKER),"immutable_authorizer":descriptor(v.HARNESS),
        "collection_commissioning":descriptor("collection"),"model_v2_commissioning":descriptor("models"),"d2_commissioning":descriptor("d2"),
        "model_parent_exit":document["model_parent_exit"],"preservation_audit":document["preservation_and_contracts"]}
    return proof,document,freeze


def seed_fixture():
    result = {"schema_version":"mise.reviewer-round2.d-preexecution-seed-audit.v3","status":"PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE",
        "base_commit":v.BASE,"scientific_capacity_seeds":list(range(14001,14201))+list(range(15001,15051)),
        "scientific_population":{"d1_train":list(range(14001,14101)),"d1_validation":list(range(14101,14131)),
            "d1_final_test":list(range(14131,14181)),"d1_unused_capacity":list(range(14181,14201)),
            "d2_environments":list(range(15001,15031)),"d2_unused_capacity":list(range(15031,15051))},
        "accepted_collection_environment_count":12,"accepted_d2_environment_count":6,"accepted_synthetic_fixture_identity_count":4,
        "d2_ids_unused_at_committed_baseline":False}
    for key in ("structured_parse_errors","scientific_prior_use_or_unresolved_reference_hits","nonstudy_unapproved_reference_hits",
                "historical_filename_conflicts","scientific_output_roots_present","reallocated_seeds"):
        result[key] = []
    for key in ("unused_capacity_is_replacement","scientific_execution_authorized","models_or_simulators_imported","checkpoints_loaded",
                "prior_scientific_or_nonstudy_outcomes_analyzed","protected_paths_opened_or_hashed"):
        result[key] = False
    return result


def test_report():
    return {"purpose":"PURE_SYNTHETIC_VALIDATION","status":"PASS","test_count":5,
        "scientific_data_loaded":False,"scientific_execution":False,"native_environment_construction":False,"model_training_or_inference":False,
        "results":[{"test":name,"count":count,"passed":True,"return_code":0} for name,count in (("a",2),("b",3))]}


class FinalMetadataTests(unittest.TestCase):
    def test_import_does_not_load_models_or_simulators(self):
        code = "import sys;sys.path.insert(0,'scripts');import verify_reviewer_round2_d_preexecution_v3;assert 'torch' not in sys.modules;assert 'mujoco' not in sys.modules"
        result = subprocess.run([sys.executable,"-B","-c",code],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_exact_approved_design_and_unresolved_staffing_pass(self):
        v.validate_scientific_contract(*scientific_fixture())

    def test_all_five_scientific_flags_must_remain_false(self):
        for flag in v.FLAGS.values():
            doc,draft = scientific_fixture(); doc[flag] = True
            with self.subTest(flag=flag),self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_population_cannot_gain_replacement_or_new_source(self):
        doc,draft = scientific_fixture(); doc["population"]["d1"]["splits"]["train"].append(14181)
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_primary_gate_cannot_drop_below30(self):
        doc,draft = scientific_fixture(); doc["primary_analysis"]["minimum_qualifying_pairs"] = 29
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_augmentation_cannot_change(self):
        doc,draft = scientific_fixture(); doc["augmentation"]["application_probability"] = .9
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_training_recipe_cannot_change(self):
        doc,draft = scientific_fixture(); doc["d1"]["training"]["epochs"] = 13
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_b5_absolute_target_cannot_change(self):
        doc,draft = scientific_fixture(); doc["source_collection_design"]["boundary5"]["absolute_action_index_11_rad"] = .23
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_d2_900_episode_contract_cannot_change(self):
        doc,draft = scientific_fixture(); doc["d2"]["assigned_episodes"] = 901
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_d3_cannot_introduce_later_learned_calls(self):
        doc,draft = scientific_fixture(); doc["d3"]["decision_scope"] = "CONTINUOUS_GATE"
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_staffing_cannot_be_silently_solved(self):
        doc,draft = scientific_fixture(); doc["observability"]["staffing"]["confirmed"] = True
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_READY_never_authorizes_collection_or_training(self):
        doc,draft = scientific_fixture(); doc["observability"]["stage_gate"]["collection_or_training_authorized_by_READY"] = True
        with self.assertRaises(RuntimeError): v.validate_scientific_contract(doc,draft)

    def test_exact_new_static_proof_binding_passes(self):
        v.validate_proof(*proof_fixture())

    def test_old_checker_cannot_be_relabelled_new_PASS(self):
        proof,doc,freeze = proof_fixture(); proof["checker_version"] = 1
        with self.assertRaises(RuntimeError): v.validate_proof(proof,doc,freeze)

    def test_proof_must_retain_no_runtime_no_science_scope(self):
        for key,value in (("scientific_analysis",True),("new_model_or_simulator_execution",True),
                          ("global_determinism_established",True),("checkpoint_or_snapshot_loaded",True),
                          ("checker_actual_immutable_source_passed",False)):
            proof,doc,freeze = proof_fixture(); proof[key] = value
            with self.subTest(key=key),self.assertRaises(RuntimeError): v.validate_proof(proof,doc,freeze)

    def test_proof_must_bind_exact_source_map(self):
        proof,doc,freeze = proof_fixture(); proof["source_sha256"][v.HARNESS] = "c"*64
        with self.assertRaises(RuntimeError): v.validate_proof(proof,doc,freeze)

    def test_proof_missing_no_later_model_check_fails(self):
        proof,doc,freeze = proof_fixture(); del proof["checks"]["no_later_model_calls"]
        with self.assertRaises(RuntimeError): v.validate_proof(proof,doc,freeze)

    def test_proof_changed_descriptor_fails(self):
        for key in ("checker","model_parent_exit","preservation_audit"):
            proof,doc,freeze = proof_fixture(); proof[key] = descriptor("other_descriptor")
            with self.subTest(key=key),self.assertRaises(RuntimeError): v.validate_proof(proof,doc,freeze)

    def test_descriptor_extra_size_metadata_is_compatible(self):
        self.assertTrue(v.same_binding({**descriptor("a"),"bytes":10},descriptor("a")))
        self.assertFalse(v.same_binding(descriptor("b"),descriptor("a")))

    def test_reconstruction_rejects_saved_proof_tampering(self):
        proof,_,freeze = proof_fixture()
        with patch("prepare_reviewer_round2_d_provenance_v2.prepare_proof",return_value=copy.deepcopy(proof)) as reconstruct:
            v.verify_proof_reconstruction(proof,freeze)
            reconstruct.assert_called_once_with(freeze,source_freeze=v.FREEZE,
                test_report=v.RECOVERY+"pure_tests_v3.json",seed_audit=v.RECOVERY+"seed_audit_v3.json")
            proof["branch_comparisons"] = ["tampered existing comparison"]
            with self.assertRaisesRegex(RuntimeError,"differs from actual immutable-source"):
                v.verify_proof_reconstruction(proof,freeze)

    def test_current_seed_audit_preserves_accepted_use(self):
        v.validate_seed_report(seed_fixture())

    def test_current_seed_collision_is_a_stop(self):
        audit = seed_fixture(); audit["scientific_prior_use_or_unresolved_reference_hits"] = ["collision"]
        with self.assertRaises(RuntimeError): v.validate_seed_report(audit)

    def test_capacity_never_becomes_replacement(self):
        audit = seed_fixture(); audit["unused_capacity_is_replacement"] = True
        with self.assertRaises(RuntimeError): v.validate_seed_report(audit)

    def test_actual_accepted_d2_use_not_claimed_unused(self):
        audit = seed_fixture(); audit["d2_ids_unused_at_committed_baseline"] = True
        with self.assertRaises(RuntimeError): v.validate_seed_report(audit)

    def test_full_pure_test_registry_and_counts(self):
        self.assertEqual(v.validate_test_metadata(test_report(),{"a","b"}),5)

    def test_missing_or_duplicated_test_cannot_pass(self):
        report = test_report(); report["results"][1]["test"] = "a"
        with self.assertRaises(RuntimeError): v.validate_test_metadata(report,{"a","b"})

    def test_test_count_or_execution_claim_mismatch_fails(self):
        for key,value in (("test_count",6),("model_training_or_inference",True)):
            report = test_report(); report[key] = value
            with self.subTest(key=key),self.assertRaises(RuntimeError): v.validate_test_metadata(report,{"a","b"})

    def test_historical_modification_is_never_allowlisted(self):
        with patch.object(v.subprocess,"check_output",return_value="M\tscripts/prepare_reviewer_round2_d_provenance.py\n"):
            with self.assertRaises(RuntimeError): v.check_historical_changes()

    def test_only_new_files_are_allowed(self):
        with patch.object(v.subprocess,"check_output",return_value="A\tscripts/new_metadata.py\n"):
            v.check_historical_changes()

    def test_git_binding_is_exact_content_based_not_fake_self_hash(self):
        binding = v.git_binding()
        self.assertEqual(binding["baseline_repository_head"],v.BASE)
        self.assertEqual(binding["protocol_path"],v.FINAL)
        self.assertEqual(binding["verification_path"],v.VERIFICATION)
        self.assertFalse(binding["literal_self_commit_hash_embedded"])
        self.assertFalse(binding["scientific_authority_conferred"])

    def test_uncommitted_protocol_has_no_containing_commit(self):
        with patch.object(v.subprocess,"check_output",return_value=""):
            with self.assertRaisesRegex(RuntimeError,"one exact Git introducing commit"):
                v.verify_git_containing_commit()

    def test_multiple_introducing_commits_cannot_pass(self):
        with patch.object(v.subprocess,"check_output",return_value="a"*40+"\n"+"b"*40+"\n"):
            with self.assertRaisesRegex(RuntimeError,"one exact Git introducing commit"):
                v.verify_git_containing_commit()


if __name__ == "__main__":
    unittest.main()
