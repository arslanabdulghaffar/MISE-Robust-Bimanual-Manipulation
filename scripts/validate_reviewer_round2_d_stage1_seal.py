"""Guarded versioned Stage-1 seal publication; never execute collection."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from mise.reviewer_round2_d_authority import ROOT, write_new
from mise.reviewer_round2_d_stage1_seals import (DATA_ROOT, require, safe_path,
    validate_population_records, collect_source_image_identities, build_outcome_seal)


def run(authority_path,stage,output,*,root=ROOT):
    from mise.reviewer_round2_d_stage1_authority import authorize_operation
    from mise.reviewer_round2_d_stage1_bridge import load_frozen_module
    require(stage in ("train_validation","final_test"),"Unknown data-seal stage")
    operation="TRAIN_VALIDATION_SEAL" if stage=="train_validation" else "DATA_SEAL"
    permit=authorize_operation(operation,authority_path,output=output,root=root)
    destination=Path(output)
    if not destination.is_absolute(): destination=Path(root)/destination
    destination=destination.resolve()
    require(destination==safe_path(root,f"{DATA_ROOT}/manifests/{stage}") and not destination.exists(),"Canonical new seal directory required")
    if stage=="train_validation":
        require(not any(safe_path(root,f"{DATA_ROOT}/sources/source_{seed}").exists() for seed in range(14131,14181)),"Final-test records must not exist during train/validation seal")
    old=load_frozen_module("seal_reviewer_round2_d_data")
    guard={**permit,"mode":"scientific","protocol":str(Path(authority_path).resolve().relative_to(Path(root).resolve()))}
    sealed=old.assemble(guard,stage)
    prior=json.loads(safe_path(root,f"{DATA_ROOT}/manifests/train_validation/records.json").read_text()) if stage=="final_test" else None
    prior_audit=json.loads(safe_path(root,f"{DATA_ROOT}/manifests/train_validation/stage1_audit.json").read_text()) if stage=="final_test" else None
    images=collect_source_image_identities(sealed["manifest"],root=root)
    validation=validate_population_records(sealed["manifest"],stage,prior_manifest=prior,additional_image_identities=images,
        prior_image_identities=prior_audit.get("source_image_identities") if prior_audit is not None else None)
    # Outcomes are not read until the observation-only validation is complete.
    outcomes=build_outcome_seal(root=root,manifest=sealed["manifest"],authority_sha256=permit["authority_sha256"]) if stage=="final_test" else None
    again=authorize_operation(operation,authority_path,output=output,root=root)
    require(again["authority_sha256"]==permit["authority_sha256"],"Authority changed during seal")
    destination.mkdir(parents=True,exist_ok=False)
    manifest=write_new(destination/"records.json",sealed["manifest"])
    audit=write_new(destination/"seal_audit.json",{**sealed["audit"],"manifest":manifest})
    stage1=write_new(destination/"stage1_audit.json",{**validation,"authority_sha256":permit["authority_sha256"],
        "protocol_sha256":permit["authority_sha256"],"review_protocol_sha256":permit["review_protocol_sha256"],
        "manifest":manifest,"observation_audit":audit})
    result={"manifest":manifest,"audit":audit,"stage1_validation":stage1}
    if outcomes is not None:
        result["outcome_seal"]=write_new(destination/"continuation_outcome_seal.json",{**outcomes,"observation_manifest":manifest})
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authority",required=True)
    parser.add_argument("--stage",choices=("train_validation","final_test"),required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args(argv)
    result=run(args.authority,args.stage,args.output)
    print(json.dumps(result,sort_keys=True)); return result


if __name__=="__main__": main()
