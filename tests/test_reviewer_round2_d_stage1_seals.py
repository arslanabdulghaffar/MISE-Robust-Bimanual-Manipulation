"""Synthetic metadata only; no scientific records, models or environments."""
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d_stage1_seals as s


def h(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def population(stage="train_validation"):
    rows=[]; seeds=[]
    for split,ids in s.SPLITS.items():
        if (split=="final_test") != (stage=="final_test"): continue
        seeds.extend(ids)
        for seed in ids:
            for boundary in (3,5):
                for assignment in ("sham","disturbance"):
                    rid=h(f"mise-D-v1/{seed}/{boundary}/{assignment}")[:24]
                    rows.append({"synthetic_fixture":True,"record_id":rid,"source_seed":seed,"split":split,
                        "boundary":boundary,"assignment":assignment,"generation_status":"GENERATED",
                        "source_trajectory":f"D-source-{seed}","snapshot_identity":h(f"snapshot{seed}-{boundary}"),
                        "descendant_identity":rid,"native_image":f"{s.DATA_ROOT}/sources/source_{seed}/native_rgb/{rid}.png",
                        "native_image_sha256":h("file"+rid),"decoded_rgb_sha256":h("rgb"+rid),
                        "eligible_phase":boundary,"progress_target":boundary,"physical_validity":"VALID" if assignment=="sham" else "INVALID"})
    return {"schema":"mise.D.boundary.records.v1","purpose":"SCIENTIFIC","partition":stage,
        "records":rows,"assigned_source_seeds":seeds,"model_inference_calls":0,"sealed_outcomes_read":False,
        "protocol_sha256":h("authority"),"common_excluded_record_ids":[]}


def protocol():
    return {"d1":{"architecture":{"visual_encoder":"ResNet18_IMAGENET1K_V1","dropout":.1},"training":{"epochs":12}},
        "d2":{"training":{"epochs":12}},"augmentation":{"name":"mise-D-photo-v1","application_probability":.8},
        "source_sha256":{s.IMPLEMENTATION:h("implementation"),s.ARCHITECTURE_SOURCE:h("architecture")},
        "versions":{"torch":"2.14.0","torchvision":"0.29.0","numpy":"2.4.4","Pillow":"12.2.0"},
        "original_model_registry":{str(seed):{"path":f"original/seed_{seed}.pt","sha256":digest} for seed,digest in s.ORIGINAL_CHECKPOINTS.items()}}


def initialization(cell,seed):
    shared={"backbone.weight":h(f"shared{seed}")}
    if cell not in s.CELLS:
        return {"tensor_hashes":{**shared,"fusion.4.weight":h(f"P{seed}")},"parameter_count":11415623}
    panels={c:{**shared,"fusion.4.weight":h(c[0]+str(seed)),"fusion.4.bias":h("bias"+c[0]+str(seed))} for c in s.CELLS}
    return {"tensor_hashes":panels,"parameter_counts":{"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338},"shared_equal":True,"within_target_heads_equal":True}


def history(cell):
    return [{"epoch":epoch,"optimizer_updates":epoch*(13 if cell in s.CELLS else 66),
             "validation":{"mean_unweighted_cross_entropy":.5 if epoch>=2 else 1.,"macro_recall":.8 if epoch>=2 else .7}}
            for epoch in range(1,13)]


def registry():
    p=protocol(); entries=[]
    for cell,seed in s.FIT_ORDER:
        directory=s.fit_directory(cell,seed); init=initialization(cell,seed); definition=s.architecture_definition(p,cell)
        binding={"manifest_sha256":h("manifest"),"common_record_ids_sha256":h("mask"),"data_seal_sha256":h("seal")} if cell in s.CELLS else {"manifest_sha256":s.ORIGINAL_RECORDS_SHA256,"record_ids_sha256":h("originalids")}
        entries.append({"cell":cell,"fit_seed":seed,"purpose":"SCIENTIFIC","terminal_fit_status":"complete",
            "checkpoint_path":directory+"/checkpoint.pt","checkpoint_sha256":h(directory),"training_provenance_path":directory+"/training_provenance.json","training_provenance_sha256":h(directory+"provenance"),
            "selected_epoch":2,"checkpoint_selection":s.CRITERIA["d1" if cell in s.CELLS else "d2"],"complete_epoch_history":history(cell),
            "architecture_definition":definition,"architecture_sha256":s.canonical_hash(definition),
            "shared_initialization_witness":init,"initialization_witness_sha256":s.canonical_hash(init),
            "training_corpus_seal_sha256":h("seal") if cell in s.CELLS else s.ORIGINAL_RECORDS_SHA256,
            "validation_corpus_seal_sha256":h("seal") if cell in s.CELLS else s.ORIGINAL_RECORDS_SHA256,
            "data_binding":binding,"trainer_source_sha256":p["source_sha256"][s.IMPLEMENTATION],
            "optimizer_training_recipe":s.training_recipe(p,cell),"augmentation_policy":{"applied":cell in ("P1","V1","D2_augmented"),"policy":p["augmentation"],"implementation_sha256":p["source_sha256"][s.IMPLEMENTATION]},
            "runtime_package_environment":{"python":"3.12.3","torch":"2.14.0+cu130","torchvision":"0.29.0+cu130","numpy":"2.4.4","pillow":"12.2.0","cuda":"13.0"}})
    return {"schema":"mise.D.model-selection-registry.v1","stage1_registry_schema":"mise.D.stage1.complete-registry.v1","purpose":"SCIENTIFIC","selected_fit_count":25,"models":entries,"protocol_sha256":h("authority"),"test_images_accessed":False,"new_model_selection_performed":False,"scientific_inference_authority_conferred":False,
        "original_d2_references":[{"seed":seed,**p["original_model_registry"][str(seed)],"purpose":"FROZEN_ORIGINAL_REFERENCE"} for seed in s.FIT_SEEDS]},p


def publish(root,name,value):
    path=Path(root)/name; path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(value if isinstance(value,bytes) else json.dumps(value).encode())
    return s.describe(root,name)


def builder_fixture(root):
    """Only fabricated temporary metadata/byte strings, never Torch objects."""
    p=protocol(); manifest=population(); base=s.DATA_ROOT+"/manifests/train_validation/"
    mb=publish(root,base+"records.json",manifest)
    audit={"schema":"mise.D.data-seal.audit.v1","status":"PASS_FIXED_ASSIGNMENT_INTEGRITY","purpose":"SCIENTIFIC", "stage":"train_validation",
           "all_assigned_slots_accounted":True,"sealed_outcomes_read":False,"protocol_sha256":h("authority"),"manifest":mb}
    ab=publish(root,base+"seal_audit.json",audit)
    population_audit={**s.validate_population_records(manifest,"train_validation"),"authority_sha256":h("authority"),
        "protocol_sha256":h("authority"),"manifest":mb,"observation_audit":ab}
    sb=publish(root,base+"stage1_audit.json",population_audit)
    seals={"manifest":mb,"audit":ab,"stage1_validation":sb}; witnesses=[]
    for cell,seed in s.FIT_ORDER:
        directory=s.fit_directory(cell,seed)
        checkpoint=publish(root,directory+"/checkpoint.pt",f"synthetic non-checkpoint bytes {cell} {seed}".encode())
        publish(root,directory+"/checkpoint_epoch_02.pt",f"synthetic non-checkpoint bytes {cell} {seed}".encode())
        data={"manifest_sha256":mb["sha256"],"data_seal_sha256":ab["sha256"],"common_record_ids_sha256":h("mask")} if cell in s.CELLS else {"manifest_sha256":s.ORIGINAL_RECORDS_SHA256,"record_ids_sha256":h("originalids")}
        source={"schema":"mise.D.training.v1","cell":cell,"fit_seed":seed,"purpose":"SCIENTIFIC","status":"complete",
            "protocol_sha256":h("authority"),"test_images_accessed":False,"epochs":12,"batch_size":32 if cell in s.CELLS else 128,
            "workers":2,"device":"cuda","gradient_clip_global_norm":1.,"dropout_probability":.1,
            "implementation_sha256":p["source_sha256"][s.IMPLEMENTATION],"epochs_recorded":history(cell),
            "best_epoch":2,"checkpoint_sha256":checkpoint["sha256"],"optimizer_updates":156 if cell in s.CELLS else 792,
            "checkpoint_selection":s.CRITERIA["d1" if cell in s.CELLS else "d2"],"data_binding":data,"initialization":initialization(cell,seed),
            "versions":{"python":"3.12.3","torch":"2.14.0+cu130","torchvision":"0.29.0+cu130","numpy":"2.4.4","pillow":"12.2.0","cuda":"13.0"}}
        provenance=publish(root,directory+"/training_provenance.json",source)
        plan=publish(root,directory+"/training_plan.json",{k:v for k,v in source.items() if k not in ("status","epochs_recorded","best_epoch","checkpoint_sha256","optimizer_updates")})
        epochs=[publish(root,directory+f"/epoch_{r['epoch']:02d}.json",r) for r in source["epochs_recorded"]]
        parent={"schema":"mise.D.stage1.assignment-terminal.v1","status":"COMPLETE","no_retry":True,"cell":cell,"fit_seed":seed,
            "exit_code":0,"worker_reaped":True,"authority_sha256":h("authority"),"protocol_sha256":h("authority"),
            "operation":"D1_TRAINING" if cell in s.CELLS else "D2_AUGMENTED_TRAINING","input_seals":seals,
            "evidence":{"training_plan":plan,"training_provenance":provenance,"checkpoint":checkpoint,"epochs":epochs}}
        witnesses.append(publish(root,f"outer/{cell}_{seed}.json",parent))
    return p,seals,witnesses


class PopulationTests(unittest.TestCase):
    def test_import_is_metadata_only(self):
        result=subprocess.run([sys.executable,"-B","-c","import sys; from mise import reviewer_round2_d_stage1_seals; assert not {'torch','mujoco','mise.learning.reviewer_round2_d_models'} & set(sys.modules)"],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_complete_fixed_tv_population(self):
        report=s.validate_population_records(population(),"train_validation")
        self.assertEqual((report["assigned_sources"],report["assigned_slots"]),(130,520))

    def test_final_population_requires_earlier_seal(self):
        with self.assertRaises(ValueError): s.validate_population_records(population("final_test"),"final_test")

    def test_correct_final_population(self):
        report=s.validate_population_records(population("final_test"),"final_test",prior_manifest=population())
        self.assertEqual(report["assigned_sources"],50)

    def test_missing_assignment_is_not_technical_missing(self):
        p=population(); p["records"].pop()
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_duplicate_assignment_rejected(self):
        p=population(); p["records"][-1]=copy.deepcopy(p["records"][0])
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_capacity_replacement_rejected(self):
        p=population(); p["records"][0]["source_seed"]=14181
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_integrity_and_assigned_are_not_terminal(self):
        for status in ("ASSIGNED","INTEGRITY_FAILURE"):
            p=population(); p["records"][0]["generation_status"]=status
            with self.subTest(status=status),self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_within_train_cross_source_all_identity_types_rejected(self):
        for field in s.IDENTITIES:
            p=population(); p["records"][0].setdefault(field,h("identity")); p["records"][4][field]=p["records"][0][field]
            with self.subTest(field=field),self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_within_validation_cross_source_rejected(self):
        p=population(); p["records"][404]["native_image_sha256"]=p["records"][400]["native_image_sha256"]
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_cross_split_duplicate_rejected(self):
        p=population(); p["records"][400]["decoded_rgb_sha256"]=p["records"][0]["decoded_rgb_sha256"]
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_cross_stage_duplicate_rejected(self):
        old,new=population(),population("final_test"); new["records"][0]["snapshot_identity"]=old["records"][0]["snapshot_identity"]
        with self.assertRaises(ValueError): s.validate_population_records(new,"final_test",prior_manifest=old)

    def test_shared_snapshot_within_same_source_allowed(self):
        p=population(); p["records"][1]["snapshot_identity"]=p["records"][0]["snapshot_identity"]
        s.validate_population_records(p,"train_validation")

    def test_same_source_identical_pixels_allowed(self):
        p=population(); p["records"][1]["decoded_rgb_sha256"]=p["records"][0]["decoded_rgb_sha256"]
        s.validate_population_records(p,"train_validation")

    def test_environment_parent_mismatch_rejected(self):
        p=population(); p["records"][0]["environment_seed"]=14002
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_targets_require_known_nonindeterminate_support(self):
        for split in ("train","validation"):
            for target in (3,5):
                p=population()
                for r in p["records"]:
                    if r["split"]==split and r["boundary"]==target: r["physical_validity"]="INDETERMINATE"; p["common_excluded_record_ids"].append(r["record_id"])
                with self.subTest(split=split,target=target),self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_both_physical_classes_required_per_split(self):
        for split in ("train","validation"):
            for truth in ("VALID","INVALID"):
                p=population()
                for r in p["records"]:
                    if r["split"]==split: r["physical_validity"]=truth
                with self.subTest(split=split,truth=truth),self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_future_outcomes_cannot_enter_observation(self):
        p=population(); p["records"][0]["continuation"]={"success":True}
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_native_path_cannot_escape_parent(self):
        p=population(); p["records"][0]["native_image"]="elsewhere/image.png"
        with self.assertRaises(ValueError): s.validate_population_records(p,"train_validation")

    def test_missing_slots_remain_in_fixed_denominator(self):
        p=population(); old=p["records"][0]
        p["records"][0]={k:old[k] for k in ("record_id","source_seed","split","boundary","assignment")}
        p["records"][0]["generation_status"]="TECHNICAL_MISSING"; p["common_excluded_record_ids"]=[old["record_id"]]
        report=s.validate_population_records(p,"train_validation")
        self.assertEqual(report["assigned_slots"],520); self.assertEqual(report["generation_counts"]["train"]["TECHNICAL_MISSING"],1)

    def test_source_pngs_with_different_file_bytes_same_pixels_are_rejected(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temporary:
            manifest=population(); manifest["source_file_bindings"]=[]
            for seed,compression in ((14001,0),(14002,9)):
                stream=io.BytesIO(); Image.new("RGB",(256,256),(10,20,30)).save(stream,format="PNG",compress_level=compression)
                descriptor=publish(temporary,f"{s.DATA_ROOT}/sources/source_{seed}/source_B3.png",stream.getvalue())
                manifest["source_file_bindings"].append({"source_seed":seed,"split":"train","files":[descriptor]})
            images=s.collect_source_image_identities(manifest,root=temporary)
            self.assertNotEqual(images[0]["native_image_sha256"],images[1]["native_image_sha256"])
            self.assertEqual(images[0]["decoded_rgb_sha256"],images[1]["decoded_rgb_sha256"])
            with self.assertRaisesRegex(ValueError,"decoded_rgb_sha256"):
                s.validate_population_records(manifest,"train_validation",additional_image_identities=images)

    def test_source_capture_pixels_collide_with_other_source_branch(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temporary:
            manifest=population(); stream=io.BytesIO(); Image.new("RGB",(256,256),(2,3,4)).save(stream,format="PNG")
            descriptor=publish(temporary,f"{s.DATA_ROOT}/sources/source_14002/source_B3.png",stream.getvalue())
            manifest["source_file_bindings"]=[{"source_seed":14002,"split":"train","files":[descriptor]}]
            images=s.collect_source_image_identities(manifest,root=temporary)
            manifest["records"][0]["decoded_rgb_sha256"]=images[0]["decoded_rgb_sha256"]
            with self.assertRaisesRegex(ValueError,"decoded_rgb_sha256"):
                s.validate_population_records(manifest,"train_validation",additional_image_identities=images)

    def test_bound_source_capture_cannot_omit_decoded_identity(self):
        manifest=population(); manifest["source_file_bindings"]=[{"source_seed":14001,"split":"train", "files":[{
            "path":f"{s.DATA_ROOT}/sources/source_14001/source_B3.png","sha256":h("capture") }]}]
        with self.assertRaisesRegex(ValueError,"supplemental decoded identity"):
            s.validate_population_records(manifest,"train_validation")

    def test_image_identity_collection_never_opens_outcome(self):
        manifest=population(); manifest["source_file_bindings"]=[{"source_seed":14001,"files":[{
            "path":f"{s.DATA_ROOT}/sources/source_14001/sealed_outcomes/a.json","sha256":h("unused") }]}]
        with self.assertRaisesRegex(ValueError,"No continuation access"):
            s.collect_source_image_identities(manifest,root="/nonexistent")


class RegistryTests(unittest.TestCase):
    def validate(self,doc,p): return s.validate_complete_registry(doc,protocol=p,authority_sha256=h("authority"))

    def test_complete_registry_all25_plus5(self): self.assertTrue(self.validate(*registry()))

    def test_missing_or_reordered_fit_rejected(self):
        for mode in ("missing","reordered"):
            doc,p=registry()
            if mode=="missing": doc["models"].pop()
            else: doc["models"][0],doc["models"][1]=doc["models"][1],doc["models"][0]
            with self.subTest(mode=mode),self.assertRaises(ValueError): self.validate(doc,p)

    def test_original_references_mandatory_and_immutable(self):
        for mode in ("missing","changed"):
            doc,p=registry()
            if mode=="missing": doc["original_d2_references"].pop()
            else: doc["original_d2_references"][0]["sha256"]=h("changed")
            with self.subTest(mode=mode),self.assertRaises(ValueError): self.validate(doc,p)

    def test_earliest_tied_checkpoint_selected(self):
        self.assertEqual(s.selected_epoch(history("P0"),"P0"),2)
        self.assertEqual(s.selected_epoch(history("D2_augmented"),"D2_augmented"),2)

    def test_later_tie_epoch_rejected(self):
        doc,p=registry(); doc["models"][0]["selected_epoch"]=3
        with self.assertRaises(ValueError): self.validate(doc,p)

    def test_missing_epoch_and_nonfinite_score_rejected(self):
        for mode in ("missing","nonfinite"):
            rows=history("P0")
            if mode=="missing": rows.pop()
            else: rows[0]["validation"]["mean_unweighted_cross_entropy"]=float("nan")
            with self.subTest(mode=mode),self.assertRaises(ValueError): s.selected_epoch(rows,"P0")

    def test_direct_registry_fields_cannot_be_omitted(self):
        for key in ("architecture_definition","architecture_sha256","training_corpus_seal_sha256","validation_corpus_seal_sha256","trainer_source_sha256","augmentation_policy","optimizer_training_recipe","complete_epoch_history","shared_initialization_witness","runtime_package_environment","terminal_fit_status"):
            doc,p=registry(); doc["models"][0].pop(key)
            with self.subTest(key=key),self.assertRaises((ValueError,KeyError)): self.validate(doc,p)

    def test_changed_augmentation_or_optimizer_rejected(self):
        for field in ("augmentation_policy","optimizer_training_recipe"):
            doc,p=registry(); doc["models"][0][field]["changed"]=True
            with self.subTest(field=field),self.assertRaises(ValueError): self.validate(doc,p)

    def test_initialization_must_match_across_cell_fits(self):
        doc,p=registry(); row=doc["models"][1]
        for c in s.CELLS: row["shared_initialization_witness"]["tensor_hashes"][c]["backbone.weight"]=h("different")
        row["initialization_witness_sha256"]=s.canonical_hash(row["shared_initialization_witness"])
        with self.assertRaises(ValueError): self.validate(doc,p)

    def test_heads_must_match_within_target(self):
        value=initialization("P0",42); value["tensor_hashes"]["P1"]["fusion.4.weight"]=h("bad")
        with self.assertRaises(ValueError): s.validate_initialization(value,"P0")

    def test_registry_never_conveys_inference(self):
        doc,p=registry(); doc["scientific_inference_authority_conferred"]=True
        with self.assertRaises(ValueError): self.validate(doc,p)

    def test_runtime_package_mismatch_rejected(self):
        doc,p=registry(); doc["models"][0]["runtime_package_environment"]["torch"]="3.0.0"
        with self.assertRaises(ValueError): self.validate(doc,p)

    def test_hash_only_file_integrity_and_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            descriptor=publish(temporary,"fake.pt",b"synthetic bytes, not a checkpoint")
            self.assertEqual(s.verify_descriptor(temporary,descriptor).name,"fake.pt")
            (Path(temporary)/"fake.pt").write_bytes(b"changed")
            with self.assertRaises(ValueError): s.verify_descriptor(temporary,descriptor)
            with self.assertRaises(ValueError): s.safe_path(temporary,"../outside")


class BuilderTests(unittest.TestCase):
    def fixtures(self,root):
        originals={seed:publish(root,f"original/seed_{seed}.pt",f"synthetic original reference {seed}".encode())["sha256"] for seed in s.FIT_SEEDS}
        records=publish(root,s.ORIGINAL_RECORDS,b"synthetic original training records, not images")["sha256"]
        return originals,records

    def test_full_metadata_builder_25_fits_and_five_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            originals,records=self.fixtures(temporary)
            with patch.object(s,"ORIGINAL_CHECKPOINTS",originals),patch.object(s,"ORIGINAL_RECORDS_SHA256",records):
                p,seals,witnesses=builder_fixture(temporary)
                result=s.build_complete_registry(root=temporary,protocol=p,authority_sha256=h("authority"),training_seal=seals,fit_witnesses=witnesses)
                self.assertEqual(len(result["models"]),25); self.assertEqual(len(result["original_d2_references"]),5)
                self.assertTrue(s.verify_registry_files(result,temporary))
                self.assertTrue(all(r["selected_epoch"]==2 for r in result["models"]))

    def test_builder_rejects_outer_failure_before_registry_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            originals,records=self.fixtures(temporary)
            with patch.object(s,"ORIGINAL_CHECKPOINTS",originals),patch.object(s,"ORIGINAL_RECORDS_SHA256",records):
                p,seals,witnesses=builder_fixture(temporary)
                value=s.read_bound(temporary,witnesses[0]); value["worker_reaped"]=False
                witnesses[0]=publish(temporary,witnesses[0]["path"],value)
                with self.assertRaisesRegex(ValueError,"normal reaped"):
                    s.build_complete_registry(root=temporary,protocol=p,authority_sha256=h("authority"),training_seal=seals,fit_witnesses=witnesses)
                self.assertFalse((Path(temporary)/s.MODEL_ROOT/"model_selection_registry.json").exists())

    def test_direct_registry_content_is_checked_against_bound_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            originals,records=self.fixtures(temporary)
            with patch.object(s,"ORIGINAL_CHECKPOINTS",originals),patch.object(s,"ORIGINAL_RECORDS_SHA256",records):
                p,seals,witnesses=builder_fixture(temporary)
                result=s.build_complete_registry(root=temporary,protocol=p,authority_sha256=h("authority"),training_seal=seals,fit_witnesses=witnesses)
                result["models"][0]["complete_epoch_history"][0]["validation"]["mean_unweighted_cross_entropy"]+=.1
                with self.assertRaisesRegex(ValueError,"differs from bound provenance"):
                    s.verify_registry_files(result,temporary)

    def test_builder_rejects_incomplete_epoch_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            originals,records=self.fixtures(temporary)
            with patch.object(s,"ORIGINAL_CHECKPOINTS",originals),patch.object(s,"ORIGINAL_RECORDS_SHA256",records):
                p,seals,witnesses=builder_fixture(temporary)
                name=s.fit_directory("P0",42)+"/epoch_01.json"
                publish(temporary,name,{"epoch":1,"tampered":True})
                with self.assertRaisesRegex(ValueError,"Durable epoch"):
                    s.build_complete_registry(root=temporary,protocol=p,authority_sha256=h("authority"),training_seal=seals,fit_witnesses=witnesses)

    def test_builder_rejects_snapshot_deserialization_by_design(self):
        import inspect
        source=inspect.getsource(s)
        for forbidden in ("import torch","import mujoco","pickle.load","torch.load"):
            self.assertNotIn(forbidden,source)

    def test_outcome_seal_is_separate_and_checks_branch_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            manifest=population("final_test"); manifest["records"]=manifest["records"][:1]
            row=manifest["records"][0]; prefix=f"{s.DATA_ROOT}/sources/source_{row['source_seed']}/sealed_outcomes/"
            trace=publish(temporary,prefix+row["record_id"]+"_trace.json",[])
            outcome={"status":"OBSERVED","purpose":"SCIENTIFIC","protocol_sha256":h("authority"),
                **{k:row[k] for k in ("record_id","source_seed","boundary","assignment")},"initial_validity":row["physical_validity"],
                "used_for_validity_label":False,"success":True,"independent_success":True,"recovery_activated":False,
                "recovery_attempt_increment":0,"control_step_increment":5,"simulation_time_increment":.1,"wall_seconds":.2,
                "termination_reason":"terminal","outcome":{},"trace_artifact":trace}
            path=prefix+row["record_id"]+".json"; publish(temporary,path,outcome)
            result=s.build_outcome_seal(root=temporary,manifest=manifest,authority_sha256=h("authority"))
            self.assertFalse(result["for_annotators"]); self.assertEqual(result["generated_branch_count"],1)
            self.assertNotIn("success",result["records"][0])
            outcome["source_seed"]+=1; publish(temporary,path,outcome)
            with self.assertRaisesRegex(ValueError,"branch identity"):
                s.build_outcome_seal(root=temporary,manifest=manifest,authority_sha256=h("authority"))

    def test_outcome_seal_refuses_train_partition_before_file_reads(self):
        with self.assertRaises(ValueError): s.build_outcome_seal(root="/nonexistent",manifest=population(),authority_sha256=h("authority"))


if __name__=="__main__": unittest.main()
