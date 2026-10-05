"""Stage-1 metadata seals: no model/simulator imports or checkpoint loading.

All builders return documents. Their guarded callers publish new artifacts;
pure tests provide synthetic metadata and an injected temporary root.
"""
from __future__ import annotations
from collections import Counter
import copy
import hashlib
import json
import math
from pathlib import Path

FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1")
FIT_ORDER = tuple((cell, seed) for seed in FIT_SEEDS for cell in CELLS) + tuple(("D2_augmented", seed) for seed in FIT_SEEDS)
SPLITS = {"train": tuple(range(14001, 14101)), "validation": tuple(range(14101, 14131)), "final_test": tuple(range(14131, 14181))}
MODEL_ROOT = "artifacts/models/reviewer_round2_experiment_d_v1"
DATA_ROOT = "data/reviewer_round2_experiment_d_v1"
IMPLEMENTATION = "src/mise/learning/reviewer_round2_d_models.py"
ARCHITECTURE_SOURCE = "src/mise/learning/vla_planner.py"
ORIGINAL_RECORDS = "data/vla_planner_v1/records.jsonl"
ORIGINAL_RECORDS_SHA256 = "15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82"
ORIGINAL_CHECKPOINTS = {42:"0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6",123:"8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347",2026:"6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98",3407:"aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5",7777:"1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22"}
CRITERIA = {"d1":"earliest_strict_minimum_clean_validation_mean_unweighted_cross_entropy", "d2":"earliest_strict_best_validation_macro_recall"}
IDENTITIES = ("source_trajectory", "snapshot_identity", "native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256", "descendant_identity", "environment_identity")
FORBIDDEN = {"eventual_task_success", "schedule_only_continuation", "continuation", "recovery_outcome", "future_outcome", "prediction", "predicted_phase", "predicted_validity", "decisions"}


def require(value, message):
    if not value:
        raise ValueError("STAGE1_SEAL_REJECTED: " + message)


def canonical_hash(document):
    return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(",", ":"),allow_nan=False).encode()).hexdigest()


def digest_valid(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def file_hash(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_path(root, name):
    root=Path(root).resolve(); relative=Path(name)
    require(not relative.is_absolute() and ".." not in relative.parts,"Repository-relative nontraversing binding required")
    path=(root/relative).resolve()
    require(path.is_relative_to(root),"Binding escapes root")
    return path


def verify_descriptor(root, descriptor):
    require(isinstance(descriptor,dict) and digest_valid(descriptor.get("sha256")),"Complete file descriptor required")
    path=safe_path(root,descriptor["path"])
    require(path.is_file() and file_hash(path)==descriptor["sha256"],"Bound bytes changed: "+descriptor["path"])
    if "bytes" in descriptor:
        require(path.stat().st_size==descriptor["bytes"],"Bound size changed")
    return path


def describe(root,name):
    path=safe_path(root,name)
    return {"path":name,"sha256":file_hash(path),"bytes":path.stat().st_size}


def read_bound(root,descriptor):
    return json.loads(verify_descriptor(root,descriptor).read_text())


def _population(manifest,stage,owners,additional_image_identities=None):
    require(stage in ("train_validation","final_test"),"Unknown seal stage")
    require(manifest.get("schema")=="mise.D.boundary.records.v1" and manifest.get("purpose")=="SCIENTIFIC", "Scientific boundary manifest required")
    require(manifest.get("partition")==stage,"Partition differs from seal stage")
    require(manifest.get("model_inference_calls")==0 and manifest.get("sealed_outcomes_read") is False,"Observation seal contains model/outcome access")
    allowed={split:seeds for split,seeds in SPLITS.items() if (split=="final_test")== (stage=="final_test")}
    expected={(seed,b,a) for seeds in allowed.values() for seed in seeds for b in (3,5) for a in ("sham","disturbance")}
    rows=manifest.get("records",[]); slots=set(); ids=set(); descendants=set(); support={s:{"progress":set(),"truth":set()} for s in allowed}
    excluded=[]; accounting=Counter(); physical=Counter()
    def own(field,value,seed):
        if value is None:
            return
        require(isinstance(value,(str,int)) and not isinstance(value,bool),"Malformed identity: "+field)
        key=(field,value)
        require(key not in owners or owners[key]==seed,"Identity reused across source clusters: "+field)
        owners[key]=seed
    for row in rows:
        require(not FORBIDDEN.intersection(row),"Future outcomes or predictions exposed in observation records")
        seed,split=row.get("source_seed"),row.get("split")
        require(type(seed) is int and split in allowed and seed in allowed[split],"Source outside exact split; no replacement")
        slot=(seed,row.get("boundary"),row.get("assignment"))
        require(slot in expected and slot not in slots,"Missing/duplicate/unassigned branch slot")
        slots.add(slot)
        rid=row.get("record_id")
        require(isinstance(rid,str) and rid and rid not in ids,"Missing/duplicate record identity"); ids.add(rid)
        status=row.get("generation_status")
        require(status in ("GENERATED","BOUNDARY_UNREACHED","TECHNICAL_MISSING"),"Unattempted/integrity-failed source cannot be sealed")
        accounting[(split,status)]+=1
        require(row.get("environment_seed",seed)==seed,"Environment seed differs from parent source")
        for field in IDENTITIES:
            own(field,row.get(field),seed)
        if status!="GENERATED":
            require(not row.get("native_image") and row.get("physical_validity","INDETERMINATE")=="INDETERMINATE","Missing state fabricates image/truth")
            excluded.append(rid); continue
        boundary=row["boundary"]
        require(row.get("source_trajectory")==f"D-source-{seed}","Source trajectory does not bind its parent")
        require(row.get("descendant_identity")==rid and rid not in descendants,"Descendant identity reused or detached from parent")
        descendants.add(rid)
        expected_id=hashlib.sha256(f"mise-D-v1/{seed}/{boundary}/{row['assignment']}".encode()).hexdigest()[:24]
        require(rid==expected_id,"Descendant does not bind assigned source/boundary/branch")
        for field in ("native_image_sha256","decoded_rgb_sha256","snapshot_identity"):
            require(digest_valid(row.get(field)),"Missing native/snapshot identity: "+field)
        require(row.get("native_image")==f"{DATA_ROOT}/sources/source_{seed}/native_rgb/{rid}.png","Native image lineage differs")
        require(row.get("progress_target")==boundary and row.get("eligible_phase")==boundary,"Active progress target changed")
        truth=row.get("physical_validity")
        require(truth in ("VALID","INVALID","INDETERMINATE") and row.get("physical_truth",truth)==truth,"Unknown/inconsistent physical truth")
        physical[(split,truth)]+=1
        if truth=="INDETERMINATE": excluded.append(rid)
        else:
            support[split]["progress"].add(boundary); support[split]["truth"].add(truth)
    require(slots==expected and len(rows)==len(expected),"Not every assigned source/branch has terminal accounting")
    if "assigned_source_seeds" in manifest:
        require(manifest["assigned_source_seeds"]==[s for seeds in allowed.values() for s in seeds],"Assigned-source list changed")
    png_bindings={}
    for binding in manifest.get("source_file_bindings",[]):
        seed=binding.get("source_seed"); split=binding.get("split")
        require(split in allowed and seed in allowed[split],"Source-file binding outside partition")
        for item in binding.get("files",[]):
            path=item.get("path","")
            require(path.startswith(f"{DATA_ROOT}/sources/source_{seed}/") and ".." not in Path(path).parts,"Source-file binding escapes parent")
            require("sealed_outcomes" not in Path(path).parts,"Outcome file in observation seal")
            if path.endswith(".png"):
                own("native_image_sha256",item.get("sha256"),seed)
                png_bindings[(seed,path)]=item.get("sha256")
            elif path.endswith(".pkl.gz"):
                own("snapshot_identity",item.get("sha256"),seed)
    supplemental=additional_image_identities or []
    require(len(supplemental)==len(png_bindings) and {(r.get("source_seed"),r.get("path")) for r in supplemental}==set(png_bindings),
            "Every bound source/branch PNG needs a supplemental decoded identity")
    for image in supplemental:
        seed=image["source_seed"]; key=(seed,image["path"])
        require(image.get("native_image_sha256")==png_bindings[key] and digest_valid(image.get("decoded_rgb_sha256")),"Supplemental native/decoded identity mismatch")
        own("native_image_sha256",image["native_image_sha256"],seed)
        own("decoded_rgb_sha256",image["decoded_rgb_sha256"],seed)
    if stage=="train_validation":
        require(manifest.get("common_excluded_record_ids")==excluded,"Common model mask differs from sealed record order")
        for split,values in support.items():
            require(values["progress"]=={3,5} and values["truth"]=={"VALID","INVALID"},"Missing known target/class support in "+split)
    return {"assigned_sources":sum(map(len,allowed.values())),"assigned_slots":len(rows),
            "generation_counts":{s:{k:accounting[(s,k)] for k in ("GENERATED","BOUNDARY_UNREACHED","TECHNICAL_MISSING")} for s in allowed},
            "physical_label_counts":{s:{k:physical[(s,k)] for k in ("VALID","INVALID","INDETERMINATE")} for s in allowed},
            "known_target_support":{s:{k:sorted(v) for k,v in values.items()} for s,values in support.items()},
            "common_excluded_record_ids":excluded}


def validate_population_records(manifest,stage,*,prior_manifest=None,additional_image_identities=None,prior_image_identities=None):
    owners={}
    if stage=="final_test":
        require(prior_manifest is not None,"Final-test seal requires earlier train/validation identity registry")
        _population(prior_manifest,"train_validation",owners,prior_image_identities)
    else:
        require(prior_manifest is None,"Training seal may not read a future partition")
    report=_population(manifest,stage,owners,additional_image_identities)
    return {"schema":"mise.D.stage1.population-validation.v1","status":"PASS","purpose":"SCIENTIFIC","stage":stage,
            **report,"source_image_identities":copy.deepcopy(additional_image_identities or []),
            "cross_source_identity_collisions":0,"cross_split_identity_collisions":0,
            "class_support_required":stage=="train_validation","source_replacement":False,
            "scientific_effect_analysis":False,"models_or_simulators_loaded":False,"continuation_outcomes_read":False}


def collect_source_image_identities(manifest,*,root):
    """Integrity-only decoding; no transforms, inference, labels or outcomes."""
    from PIL import Image
    identities=[]
    for source in manifest.get("source_file_bindings",[]):
        seed=source["source_seed"]
        for descriptor in source["files"]:
            name=descriptor["path"]
            require("sealed_outcomes" not in Path(name).parts,"No continuation access during observation decoding")
            if not name.endswith(".png"): continue
            require(name.startswith(f"{DATA_ROOT}/sources/source_{seed}/"),"PNG not owned by source")
            path=verify_descriptor(root,descriptor)
            with Image.open(path) as image:
                require(image.mode=="RGB" and image.size==(256,256),"Native256RGB required")
                decoded=hashlib.sha256(image.tobytes()).hexdigest()
            verify_descriptor(root,descriptor)
            identities.append({"source_seed":seed,"path":name,"native_image_sha256":descriptor["sha256"],"decoded_rgb_sha256":decoded})
    return identities


def build_outcome_seal(*,root,manifest,authority_sha256):
    """Bind once-only saved continuations separately; do not calculate effects."""
    require(manifest.get("partition")=="final_test" and manifest.get("protocol_sha256")==authority_sha256,
            "Outcome sealing requires final-test observation authority")
    records=[]
    required={"success","independent_success","recovery_activated","recovery_attempt_increment",
              "control_step_increment","simulation_time_increment","wall_seconds","termination_reason","outcome"}
    for row in manifest["records"]:
        if row["generation_status"]!="GENERATED": continue
        rid,seed=row["record_id"],row["source_seed"]
        path=f"{DATA_ROOT}/sources/source_{seed}/sealed_outcomes/{rid}.json"
        descriptor=describe(root,path); outcome=read_bound(root,descriptor)
        require(outcome.get("status")=="OBSERVED" and outcome.get("purpose")=="SCIENTIFIC"
                and outcome.get("protocol_sha256")==authority_sha256,"Missing observed continuation authority")
        require(all(outcome.get(key)==row[key] for key in ("record_id","source_seed","boundary","assignment")),"Continuation branch identity differs")
        require(outcome.get("initial_validity")==row["physical_validity"] and outcome.get("used_for_validity_label") is False,
                "Continuation redefined initial physical validity")
        require(required<=set(outcome),"Incomplete frozen continuation accounting")
        trace=outcome.get("trace_artifact",{})
        require(trace.get("path")==f"{DATA_ROOT}/sources/source_{seed}/sealed_outcomes/{rid}_trace.json","Continuation trace escaped branch")
        verify_descriptor(root,trace)
        records.append({"record_id":rid,"source_seed":seed,"boundary":row["boundary"],"assignment":row["assignment"],
                        "outcome":descriptor,"trace":copy.deepcopy(trace)})
    return {"schema":"mise.D.stage1.continuation-outcome-seal.v1","purpose":"SCIENTIFIC","status":"PASS",
            "authority_sha256":authority_sha256,"protocol_sha256":authority_sha256,"generated_branch_count":len(records),
            "records":records,"observation_inputs_relabelled":False,"for_annotators":False,
            "model_predictions_consumed":False,"scientific_effect_analysis":False,"new_continuations_executed":False}


def fit_directory(cell,seed):
    return f"{MODEL_ROOT}/d1/{cell}/seed_{seed}" if cell in CELLS else f"{MODEL_ROOT}/d2_augmented/seed_{seed}"


def selected_epoch(history,cell):
    require(isinstance(history,list) and [r.get("epoch") for r in history]==list(range(1,13)),"Complete ordered 12-epoch history required")
    metric="mean_unweighted_cross_entropy" if cell in CELLS else "macro_recall"
    scores=[r.get("validation",{}).get(metric) for r in history]
    require(all(type(x) in (int,float) and math.isfinite(x) and x>=0 for x in scores),"Nonfinite/invalid checkpoint-selection metric")
    if cell not in CELLS: require(all(x<=1 for x in scores),"Recall outside range")
    best=min(scores) if cell in CELLS else max(scores)
    return scores.index(best)+1


def architecture_definition(protocol,cell):
    return {"base":copy.deepcopy(protocol["d1"]["architecture"]),"classes":2 if cell.startswith("V") else 7,
            "architecture_source_sha256":protocol["source_sha256"][ARCHITECTURE_SOURCE]}


def training_recipe(protocol,cell):
    family="d1" if cell in CELLS else "d2"
    return {"frozen_recipe":copy.deepcopy(protocol[family]["training"]),"epochs":12,"batch_size":32 if family=="d1" else 128,
            "optimizer":"AdamW","lr":0.0002,"weight_decay":0.0001,"betas":[0.9,0.999],"eps":1e-8,
            "scheduler":"CosineAnnealingLR","T_max":12,"eta_min":0,"global_gradient_clip":1.0,
            "training_precision":"CUDA_BF16","validation_precision":"FP32_clean","drop_last":False,
            "loss":"unweighted_cross_entropy" if family=="d1" else "train_only_corrected_weighted_cross_entropy",
            "optimizer_implementation_sha256":protocol["source_sha256"][IMPLEMENTATION]}


def validate_initialization(initialization,cell):
    require(isinstance(initialization,dict),"Initialization witness required")
    hashes=initialization.get("tensor_hashes",{})
    if cell in CELLS:
        require(initialization.get("shared_equal") is True and initialization.get("within_target_heads_equal") is True,"Matched initialization attestation missing")
        require(set(hashes)==set(CELLS),"All four pre-training initialization panels required")
        require(hashes["P0"]==hashes["P1"] and hashes["V0"]==hashes["V1"],"Within-target initialization differs")
        shared=[{k:v for k,v in hashes[c].items() if k not in ("fusion.4.weight","fusion.4.bias")} for c in CELLS]
        require(shared[0] and all(x==shared[0] for x in shared),"Shared initialization differs")
        require(initialization.get("parameter_counts")=={"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338},"Architecture size changed")
        require(all(set(hashes[c])==set(hashes["P0"]) and {"fusion.4.weight","fusion.4.bias"}<=set(hashes[c]) and all(digest_valid(v) for v in hashes[c].values()) for c in CELLS),"Malformed initialization tensor hashes")
    else:
        require(initialization.get("parameter_count")==11415623 and hashes and all(digest_valid(v) for v in hashes.values()),"Original progress architecture initialization missing")
    return canonical_hash(initialization)


def validate_complete_registry(document,*,protocol,authority_sha256):
    require(document.get("schema")=="mise.D.model-selection-registry.v1" and document.get("purpose")=="SCIENTIFIC", "Scientific complete registry required")
    require(document.get("stage1_registry_schema")=="mise.D.stage1.complete-registry.v1" and document.get("protocol_sha256")==authority_sha256,"Stage-1 registry authority differs")
    rows=document.get("models",[])
    require([(r.get("cell"),r.get("fit_seed")) for r in rows]==list(FIT_ORDER),"Exact registered 25-fit order/panel required")
    require(document.get("selected_fit_count")==25 and document.get("test_images_accessed") is False and document.get("new_model_selection_performed") is False,"Registry cannot select on test data")
    require(document.get("scientific_inference_authority_conferred") is False,"Registry does not grant inference")
    bindings=set(); d2_bindings=set(); environments=set(); initializations={}
    for row in rows:
        cell,seed=row["cell"],row["fit_seed"]; family="d1" if cell in CELLS else "d2"
        require(row.get("purpose")=="SCIENTIFIC" and row.get("terminal_fit_status")=="complete","Incomplete/non-scientific fit")
        directory=fit_directory(cell,seed)
        require(row.get("checkpoint_path")==directory+"/checkpoint.pt" and row.get("training_provenance_path")==directory+"/training_provenance.json","Canonical selected-fit path required")
        for key in ("checkpoint_sha256","training_provenance_sha256","training_corpus_seal_sha256","validation_corpus_seal_sha256","trainer_source_sha256","initialization_witness_sha256","architecture_sha256"):
            require(digest_valid(row.get(key)),"Missing direct registry hash: "+key)
        require(row.get("trainer_source_sha256")==protocol["source_sha256"][IMPLEMENTATION],"Trainer differs from frozen implementation")
        architecture=architecture_definition(protocol,cell)
        require(row.get("architecture_definition")==architecture and row["architecture_sha256"]==canonical_hash(architecture),"Architecture definition/hash mismatch")
        require(row.get("optimizer_training_recipe")==training_recipe(protocol,cell),"Training recipe changed")
        require(row.get("augmentation_policy")=={"applied":cell in ("P1","V1","D2_augmented"),"policy":protocol["augmentation"],"implementation_sha256":protocol["source_sha256"][IMPLEMENTATION]},"Augmentation policy changed")
        require(row.get("checkpoint_selection")==CRITERIA[family] and row.get("selected_epoch")==selected_epoch(row.get("complete_epoch_history"),cell),"Selected epoch violates earliest strict checkpoint criterion")
        witness_hash=validate_initialization(row.get("shared_initialization_witness"),cell)
        require(row["initialization_witness_sha256"]==witness_hash,"Initialization witness hash mismatch")
        if family=="d1":
            require(seed not in initializations or initializations[seed]==witness_hash,"Separate cell fits disagree on per-seed initialization")
            initializations[seed]=witness_hash
            binding=row["data_binding"]
            bindings.add((binding["manifest_sha256"],binding["common_record_ids_sha256"],binding["data_seal_sha256"]))
            require(row["training_corpus_seal_sha256"]==row["validation_corpus_seal_sha256"]==binding["data_seal_sha256"],"D1 corpus seal differs")
        else:
            require(row["data_binding"]["manifest_sha256"]==ORIGINAL_RECORDS_SHA256 and row["training_corpus_seal_sha256"]==row["validation_corpus_seal_sha256"]==ORIGINAL_RECORDS_SHA256,"D2 original data changed")
            require(digest_valid(row["data_binding"].get("record_ids_sha256")),"D2 exact train/validation record seal missing")
            d2_bindings.add(row["data_binding"]["record_ids_sha256"])
        env=row.get("runtime_package_environment",{})
        require(all(str(env.get(k,"")).split("+",1)[0]==protocol["versions"][name]
                    for k,name in (("torch","torch"),("torchvision","torchvision"),("numpy","numpy"),("pillow","Pillow"))),"Runtime package versions differ")
        require(all(env.get(k) for k in ("python","torch","torchvision","numpy","pillow","cuda")),"Complete runtime environment required")
        environments.add(canonical_hash(env))
    require(len(bindings)==1,"D1 fits use different common corpus")
    require(len(d2_bindings)==1 and len(environments)==1,"D2 record selection or runtime differs across fixed panel")
    originals=document.get("original_d2_references",[])
    require([r.get("seed") for r in originals]==list(FIT_SEEDS),"All five original references required")
    for row in originals:
        expected=protocol["original_model_registry"][str(row["seed"])]; require(row.get("purpose")=="FROZEN_ORIGINAL_REFERENCE" and row.get("path")==expected["path"] and row.get("sha256")==expected["sha256"]==ORIGINAL_CHECKPOINTS[row["seed"]],"Original D2 reference changed")
    return True


def verify_registry_files(document,root):
    """Hash bytes only. Never deserialize a checkpoint or inspect test inputs."""
    for row in document["models"]:
        for path_key,hash_key in (("checkpoint_path","checkpoint_sha256"),("training_provenance_path","training_provenance_sha256")):
            verify_descriptor(root,{"path":row[path_key],"sha256":row[hash_key]})
        for descriptor in row["metadata_file_bindings"]: verify_descriptor(root,descriptor)
        source=read_bound(root,{"path":row["training_provenance_path"],"sha256":row["training_provenance_sha256"]})
        for key in ("cell","fit_seed","purpose","checkpoint_sha256","checkpoint_selection","data_binding"):
            require(row.get(key)==source.get(key),"Direct registry field differs from bound trainer provenance: "+key)
        for target,origin in (("selected_epoch","best_epoch"),("complete_epoch_history","epochs_recorded"),
                              ("shared_initialization_witness","initialization"),("runtime_package_environment","versions"),
                              ("trainer_source_sha256","implementation_sha256"),("terminal_fit_status","status")):
            require(row.get(target)==source.get(origin),"Direct registry content differs from bound provenance: "+target)
        require(source.get("protocol_sha256")==document["protocol_sha256"] and source.get("test_images_accessed") is False,"Bound trainer authority/test-access differs")
        selected={"path":fit_directory(row["cell"],row["fit_seed"])+f"/checkpoint_epoch_{row['selected_epoch']:02d}.pt","sha256":row["checkpoint_sha256"]}
        verify_descriptor(root,selected)
        outer=read_bound(root,row["outer_terminal_witness"])
        require(outer.get("status")=="COMPLETE" and outer.get("worker_reaped") is True and outer.get("exit_code")==0
                and outer.get("no_retry") is True and outer.get("cell")==row["cell"] and outer.get("fit_seed")==row["fit_seed"]
                and outer.get("input_seals")==document["training_seal"],"Outer terminal registry witness changed")
    for reference in document["original_d2_references"]: verify_descriptor(root,reference)
    for descriptor in document["training_seal"].values(): verify_descriptor(root,descriptor)
    verify_descriptor(root,document["original_d2_training_records"])
    return True


def build_complete_registry(*,root,protocol,authority_sha256,training_seal,fit_witnesses):
    """Complete fixed-panel metadata; selection is replayed, never changed."""
    require(digest_valid(authority_sha256),"Immutable authority hash required")
    require(set(training_seal)=={"manifest","audit","stage1_validation"},"Complete three-part training seal required")
    manifest=read_bound(root,training_seal["manifest"]); audit=read_bound(root,training_seal["audit"])
    population=read_bound(root,training_seal["stage1_validation"])
    require(population.get("status")=="PASS" and population.get("stage")=="train_validation","Stage1 population validation required")
    require(manifest.get("protocol_sha256")==audit.get("protocol_sha256")==authority_sha256,"Training corpus authority changed")
    require(audit.get("schema")=="mise.D.data-seal.audit.v1" and audit.get("status")=="PASS_FIXED_ASSIGNMENT_INTEGRITY"
            and audit.get("purpose")=="SCIENTIFIC" and audit.get("stage")=="train_validation"
            and audit.get("all_assigned_slots_accounted") is True and audit.get("sealed_outcomes_read") is False
            and audit.get("manifest",{}).get("sha256")==training_seal["manifest"]["sha256"],"Training audit manifest binding changed")
    checked_population=validate_population_records(manifest,"train_validation",additional_image_identities=population.get("source_image_identities"))
    require(all(population.get(k)==v for k,v in checked_population.items()),"Stage1 seal differs from actual population")
    require(population.get("authority_sha256")==population.get("protocol_sha256")==authority_sha256
            and population.get("manifest")==training_seal["manifest"] and population.get("observation_audit")==training_seal["audit"],"Stage1 seal does not bind exact observation metadata")
    require(len(fit_witnesses)==25,"All 25 terminal outer witnesses required")
    entries=[]
    for (cell,seed),witness in zip(FIT_ORDER,fit_witnesses):
        directory=fit_directory(cell,seed); provenance_binding=describe(root,directory+"/training_provenance.json")
        source=read_bound(root,provenance_binding)
        require(source.get("cell")==cell and source.get("fit_seed")==seed and source.get("purpose")=="SCIENTIFIC" and source.get("status")=="complete","Missing or mismatched fit provenance")
        require(source.get("protocol_sha256")==authority_sha256 and source.get("test_images_accessed") is False,"Fit authority/test boundary mismatch")
        require(source.get("epochs")==12 and source.get("batch_size")== (32 if cell in CELLS else 128) and source.get("workers")==2 and str(source.get("device","")).startswith("cuda") and source.get("gradient_clip_global_norm")==1.0 and source.get("dropout_probability")==0.1,"Frozen training recipe differs")
        require(source.get("implementation_sha256")==protocol["source_sha256"][IMPLEMENTATION],"Trainer source mismatch")
        files=[provenance_binding,describe(root,directory+"/training_plan.json")]
        plan=read_bound(root,files[-1]); require(all(source.get(k)==v for k,v in plan.items()),"Training plan differs from final provenance")
        for row in source["epochs_recorded"]:
            binding=describe(root,directory+f"/epoch_{row['epoch']:02d}.json")
            require(read_bound(root,binding)==row,"Durable epoch differs from selection history"); files.append(binding)
        outer=read_bound(root,witness)
        require(outer.get("schema")=="mise.D.stage1.assignment-terminal.v1" and outer.get("status")=="COMPLETE"
                and outer.get("no_retry") is True and outer.get("cell")==cell and outer.get("fit_seed")==seed
                and outer.get("exit_code")==0 and outer.get("worker_reaped") is True,"Fit has no normal reaped outer witness")
        require(outer.get("authority_sha256")==outer.get("protocol_sha256")==authority_sha256
                and outer.get("operation")== ("D1_TRAINING" if cell in CELLS else "D2_AUGMENTED_TRAINING")
                and outer.get("input_seals")==training_seal,"Outer fit authority/input seal differs")
        files.append(copy.deepcopy(witness))
        checkpoint=describe(root,directory+"/checkpoint.pt")
        require(checkpoint["sha256"]==source["checkpoint_sha256"],"Selected checkpoint bytes changed")
        evidence=outer.get("evidence",{})
        require(evidence.get("training_provenance")==provenance_binding and evidence.get("checkpoint")==checkpoint
                and evidence.get("training_plan")==files[1] and evidence.get("epochs")==files[2:14],"Outer witness does not bind complete fit files")
        selected=describe(root,directory+f"/checkpoint_epoch_{source['best_epoch']:02d}.pt")
        require(selected["sha256"]==checkpoint["sha256"],"Canonical selected checkpoint differs from selected epoch")
        files.append(selected)
        definition=architecture_definition(protocol,cell)
        data=source["data_binding"]
        train_count=sum(r["split"]=="train" and r["generation_status"]=="GENERATED" and r["physical_validity"] in ("VALID","INVALID") for r in manifest["records"]) if cell in CELLS else 8382
        epoch_updates=math.ceil(train_count/(32 if cell in CELLS else 128))
        require(source.get("optimizer_updates")==12*epoch_updates
                and all(r.get("optimizer_updates")==r["epoch"]*epoch_updates for r in source["epochs_recorded"]),"Optimizer update history differs from frozen full/partial batches")
        if cell in CELLS:
            require(data.get("manifest_sha256")==training_seal["manifest"]["sha256"] and data.get("data_seal_sha256")==training_seal["audit"]["sha256"],"Fit did not use committed common corpus")
        entries.append({"cell":cell,"fit_seed":seed,"purpose":"SCIENTIFIC","selected_epoch":source["best_epoch"],"checkpoint_selection":source["checkpoint_selection"],
            "checkpoint_path":checkpoint["path"],"checkpoint_sha256":checkpoint["sha256"],"training_provenance_path":provenance_binding["path"],"training_provenance_sha256":provenance_binding["sha256"],"data_binding":data,
            "training_corpus_seal_sha256":training_seal["audit"]["sha256"] if cell in CELLS else ORIGINAL_RECORDS_SHA256,"validation_corpus_seal_sha256":training_seal["audit"]["sha256"] if cell in CELLS else ORIGINAL_RECORDS_SHA256,
            "corpus_split_selectors":["train","validation"],"architecture_definition":definition,"architecture_sha256":canonical_hash(definition),"shared_initialization_witness":source["initialization"],"initialization_witness_sha256":canonical_hash(source["initialization"]),
            "augmentation_policy":{"applied":cell in ("P1","V1","D2_augmented"),"policy":protocol["augmentation"],"implementation_sha256":protocol["source_sha256"][IMPLEMENTATION]},
            "optimizer_training_recipe":training_recipe(protocol,cell),"complete_epoch_history":source["epochs_recorded"],"trainer_source_sha256":source["implementation_sha256"],"runtime_package_environment":source["versions"],"terminal_fit_status":"complete","outer_terminal_witness":witness,"metadata_file_bindings":files})
    report={"schema":"mise.D.model-selection-registry.v1","stage1_registry_schema":"mise.D.stage1.complete-registry.v1","purpose":"SCIENTIFIC","selected_fit_count":25,"models":entries,"protocol_sha256":authority_sha256,"training_seal":copy.deepcopy(training_seal),"test_images_accessed":False,"new_model_selection_performed":False,"scientific_inference_authority_conferred":False,"must_be_committed_before_final_test_access":True,
            "original_d2_references":[{"seed":seed,**copy.deepcopy(protocol["original_model_registry"][str(seed)]),"purpose":"FROZEN_ORIGINAL_REFERENCE"} for seed in FIT_SEEDS],
            "original_d2_training_records":{"path":ORIGINAL_RECORDS,"sha256":ORIGINAL_RECORDS_SHA256}}
    validate_complete_registry(report,protocol=protocol,authority_sha256=authority_sha256)
    verify_registry_files(report,root)
    return report
