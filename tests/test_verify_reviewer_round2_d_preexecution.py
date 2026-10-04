"""Metadata-only synthetic final-verifier fixtures; never load real outcomes."""
from __future__ import annotations

import copy
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_authority as authority

SPEC = importlib.util.spec_from_file_location("d_preexecution_verify", Path(__file__).resolve().parents[1] / "scripts/verify_reviewer_round2_d_preexecution.py")
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.commission = self.root / "artifacts/research/reviewer_round2_d_commissioning_v1"
        self.patches = [patch.object(module, key, value) for module in (v, authority)
                        for key, value in (("ROOT", self.root), ("COMMISSION_ROOT", self.commission))]
        self.patches.append(patch.object(v, "historical_changes", return_value=[]))
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    def write(self, path, data):
        descriptor = authority.write_new(path, data)
        return {key: descriptor[key] for key in ("path", "sha256")}

    def seed_audit(self):
        return {"base_commit": v.BASE, "status": "PASS_SCIENTIFIC_RESERVATIONS_AND_NONSTUDY_IDS_DISJOINT",
            "scientific_prior_use_or_unresolved_reference_hits": [], "scientific_filename_hits": [],
            "nonstudy_candidate_prior_reference_hits": [], "structured_parse_errors": [],
            "commissioning_collection_seeds": list(range(1000001,1000013)),
            "commissioning_d2_seeds": list(range(1000013,1000019)),
            "commissioning_synthetic_source_seeds": list(range(1000019,1000023)),
            "scientific_capacity_seeds": list(range(14001,14201))+list(range(15001,15051)),
            "protected_paths_opened_or_hashed": False}

    def initialization(self):
        hashes = {cell: {"backbone.weight": "a"*64, "fusion.4.weight": ("b" if cell[0] == "P" else "c")*64,
                         "fusion.4.bias": "d"*64} for cell in v.CELLS[:4]}
        return {str(seed): {"shared_equal": True, "within_target_heads_equal": True, "tensor_hashes": copy.deepcopy(hashes),
                 "parameter_counts": {"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338}}
                for seed in v.FIT_SEEDS}

    def workers(self, kind, auth, auth_descriptor):
        seeds = auth["commissioning_seeds"][kind]
        rows = []
        for seed in seeds:
            case = {} if kind == "collection" else auth["d2_cases"][str(seed)]
            directory = authority.canonical_worker_output("commissioning", kind, seed, **case)
            identity = {"seed": seed, "mode": "commissioning", "purpose": "NON_STUDY_COMMISSIONING",
                        "protocol_sha256": auth_descriptor["sha256"], **case}
            self.write(directory / "claim.json", {**identity, "status": "ASSIGNED", "no_retry": True})
            result = {"purpose": "NON_STUDY_COMMISSIONING", "protocol_sha256": auth_descriptor["sha256"]}
            if kind == "collection":
                result.update(source_seed=seed, environment_close_completed_before_publication=True,
                    records=[{"source_seed": seed, "boundary": b, "assignment": a}
                             for b in (3,5) for a in ("sham","disturbance")])
            else:
                result.update(**identity, environment_closed_before_publication=True)
            key = "records" if kind == "collection" else "episode"
            result_descriptor = authority.write_new(directory / f"{key}.json", result)
            self.write(directory / "completion.json", {**identity, "status": "COMPLETE", "environment_closed": True,
                                                        key: result_descriptor})
            verified = authority.verify_completion(directory, identity, kind)
            parent = {"seed": seed, "exit_code": 0, "status": "GENERATED", "worker_reaped": True,
                      "completion_verified": True, "verified": verified, "failure": None, "no_retry": True}
            bound = self.write(directory / "parent_exit.json", parent)
            rows.append({"seed": seed, "parent_exit": bound["path"], "sha256": bound["sha256"], "operational_status": "PASS"})
        return {"purpose": "NON_STUDY_COMMISSIONING", "status": "PASS", "scientific_conclusions": False,
                "protocol": auth_descriptor["path"], "protocol_sha256": auth_descriptor["sha256"], "workers": rows}

    def models(self, auth_descriptor):
        report = {"purpose": "NON_STUDY_COMMISSIONING", "status": "PASS_NON_STUDY_ONLY", "scientific_result": False,
                  "shared_initialization": self.initialization(), "fits": {}, "inference": {}}
        for cell in v.CELLS:
            directory = self.commission / "models" / cell
            checkpoint = self.write(directory / "checkpoint.pt", b"SYNTHETIC_NOT_A_MODEL:"+cell.encode())
            report["fits"][cell] = {"checkpoint": checkpoint["path"], "sha256": checkpoint["sha256"],
                "best_epoch": 1, "optimizer_updates": 12, "status": "complete"}
            self.write(directory / "training_provenance.json", {"status": "complete", "purpose": "NON_STUDY_COMMISSIONING",
                "scientific_result": False, "test_images_accessed": False, "cell": cell, "fit_seed":42, "epochs":12,
                "checkpoint_sha256":checkpoint["sha256"], "protocol_sha256":auth_descriptor["sha256"],
                "best_epoch":1, "optimizer_updates":12, "epochs_recorded":[{"epoch":e} for e in range(1,13)]})
            inference = self.write(directory / "inference.json", {"synthetic_fixture": True})
            report["inference"][cell] = {"records":40, "output":inference["path"], "sha256":inference["sha256"]}
        return report

    def fixture(self):
        source_hashes = {}
        results = []
        for name in sorted(v.TESTS):
            binding = self.write(self.root / name, b"# SYNTHETIC TEST SOURCE\n")
            source_hashes[name] = binding["sha256"]
            results.append({"test":name,"source_sha256":binding["sha256"],"count":1,"passed":True,"return_code":0})
        historical = self.write(self.root / "artifacts/research/frozen_fixture.json", {"synthetic_fixture":True})
        source_hashes[historical["path"]] = historical["sha256"]
        asset = self.write(self.root / "assets/fixture.xml", b"SYNTHETIC NOT AN ENVIRONMENT")
        audit = self.write(self.root / "artifacts/research/seed_audit_fixture.json", self.seed_audit())
        tests = self.write(self.commission / "pure_tests_final.json", {"purpose":"PURE_SYNTHETIC_VALIDATION", "status":"PASS",
            "test_count":len(results), "results":results, "scientific_data_loaded":False,"scientific_execution":False,
            "native_environment_construction":False,"model_training_or_inference":False})
        document = {"status":"READY_FOR_AUTHOR_EXECUTION_REVIEW", **{f:False for f in v.FLAGS.values()},
            "source_sha256":source_hashes,"asset_sha256":{asset["path"]:asset["sha256"]},
            "versions":{"PyYAML":importlib.metadata.version("PyYAML")}, "seed_audit":audit,"pure_tests":tests,
            "scientific_output_roots":{str(i):root for i,root in enumerate(sorted(v.SCIENTIFIC_ROOTS))}, "commissioning":{}}
        for stage in ("collection","models","d2","static_audit"):
            auth = {"purpose":"NON_STUDY_COMMISSIONING","commissioning_authorized":True,
                **{f:False for f in v.FLAGS.values()}, "source_sha256":source_hashes, "asset_sha256":document["asset_sha256"],
                "versions":document["versions"],"seed_audit":audit,
                "allowed_operations":{"collection":["collection"],"models":["training","inference"],
                                      "d2":["closed_loop"],"static_audit":["analysis"]}[stage],
                "commissioning_seeds":{"collection":list(range(1000001,1000013)),"d2":list(range(1000013,1000019)),
                                        "synthetic":list(range(1000019,1000023))}}
            if stage == "d2":
                auth["d2_cases"] = {str(seed):{"panel":"original" if i < 3 else "augmented", "fit_seed":42,
                                  "contrast":(1.,.5,.25)[i%3]} for i,seed in enumerate(auth["commissioning_seeds"]["d2"])}
            auth_binding = self.write(self.root / f"eval/research/{stage}_fixture.yaml", auth)
            if stage in ("collection","d2"):
                report = self.workers(stage, auth, auth_binding)
            elif stage == "models":
                report = self.models(auth_binding)
            else:
                report = {"schema":"mise.D.existing-log.boundary-audit.v1", "scope":"EXISTING_LOG_TRANSCRIPTION_NO_NEW_INFERENCE",
                          "no_new_scientific_analysis":True, "protocol_sha256":auth_binding["sha256"],
                          "source":historical["path"],"source_sha256":historical["sha256"]}
            report_binding = self.write(self.commission / f"{stage}_report.json", report)
            document["commissioning"][stage] = {**report_binding,"authority":auth_binding}
        return document

    def test_complete_synthetic_metadata_package_passes(self):
        result = v.verify_document(self.fixture())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual((result["nonstudy_collection_workers_verified"], result["nonstudy_d2_workers_verified"],
                          result["synthetic_model_fits_verified"]), (12,6,5))
        self.assertFalse(result["scientific_outcomes_aggregated"])
        self.assertFalse(result["checkpoint_payloads_loaded"])

    def test_any_scientific_flag_true_blocks(self):
        document = {"status":"READY_FOR_AUTHOR_EXECUTION_REVIEW", **{f:False for f in v.FLAGS.values()}}
        document["training_authorized"] = True
        with self.assertRaisesRegex(RuntimeError,"five scientific flags"):
            v.verify_disabled(document)

    def test_seed_collision_cannot_pass(self):
        audit = self.seed_audit()
        audit["scientific_filename_hits"] = [14001]
        with self.assertRaisesRegex(RuntimeError,"unresolved"):
            v.verify_seed_audit(audit)

    def test_actual_shared_tensors_must_agree(self):
        initialization = self.initialization()
        initialization["42"]["tensor_hashes"]["V1"]["backbone.weight"] = "e"*64
        with self.assertRaisesRegex(RuntimeError,"Actual shared"):
            v.verify_initialization(initialization)

    def test_within_target_heads_must_agree(self):
        initialization = self.initialization()
        initialization["42"]["tensor_hashes"]["P1"]["fusion.4.weight"] = "e"*64
        with self.assertRaisesRegex(RuntimeError,"Within-target"):
            v.verify_initialization(initialization)

    def test_five_initialization_seeds_required(self):
        initialization = self.initialization()
        del initialization["7777"]
        with self.assertRaisesRegex(RuntimeError,"All five"):
            v.verify_initialization(initialization)

    def test_scientific_directory_existence_blocks_before_commissioning(self):
        document = self.fixture()
        (self.root / "data/reviewer_round2_experiment_d_v1").mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError,"output root exists"):
            v.verify_document(document)

    def test_historical_tracked_edit_blocks(self):
        document = self.fixture()
        with patch.object(v,"historical_changes",return_value=["M\tfrozen.py"]), \
             self.assertRaisesRegex(RuntimeError,"Historical tracked"):
            v.verify_document(document)

    def test_missing_final_test_file_validation_blocks(self):
        document = self.fixture()
        report = v.read_bound(document["pure_tests"])
        report["results"].pop()
        with self.assertRaisesRegex(RuntimeError,"suite incomplete"):
            v.verify_tests(report, document["source_sha256"])

    def test_test_source_freeze_mismatch_blocks(self):
        document = self.fixture()
        report = v.read_bound(document["pure_tests"])
        report["results"][0]["source_sha256"] = "0"*64
        with self.assertRaisesRegex(RuntimeError,"passing source freeze"):
            v.verify_tests(report,document["source_sha256"])

    def test_synthetic_checkpoint_bytes_rechecked_without_loading(self):
        document = self.fixture()
        entry = document["commissioning"]["models"]
        report = v.read_bound(entry)
        (self.root / report["fits"]["P0"]["checkpoint"]).write_bytes(b"ALTERED_FAKE_MODEL")
        with self.assertRaisesRegex(RuntimeError,"checkpoint missing, changed"):
            v.verify_models(report,entry["authority"])

    def test_parent_hash_mismatch_blocks_worker_pass(self):
        document = self.fixture()
        entry = document["commissioning"]["collection"]
        report = v.read_bound(entry)
        report["workers"][0]["sha256"] = "0"*64
        auth = v.read_bound(entry["authority"],yaml_document=True)
        with self.assertRaisesRegex(RuntimeError,"Descriptor bytes"):
            v.verify_workers(report,auth,entry["authority"],"collection")

    def test_optional_archival_scope_and_payload_hashes(self):
        descriptor = self.write(self.commission / "payload.bin",b"SYNTHETIC_PAYLOAD")
        row = {**descriptor,"bytes":len(b"SYNTHETIC_PAYLOAD"),"payload_scope":"NON_STUDY_COMMISSIONING"}
        inventory = {"schema":"mise.D.artifact-inventory.v1","artifacts":[row]}
        self.assertEqual(v.verify_inventory(inventory),1)
        row["payload_scope"] = "SCIENTIFIC"
        with self.assertRaisesRegex(RuntimeError,"relabel scientific"):
            v.verify_inventory(inventory)

    def test_protected_paths_rejected_before_hash(self):
        with patch.object(v,"sha256",side_effect=AssertionError("must not open")), \
             self.assertRaisesRegex(RuntimeError,"Protected unrelated"):
            v.hash_mapping({"p3_llama_result.tar.gz":"0"*64})


if __name__ == "__main__":
    unittest.main()
