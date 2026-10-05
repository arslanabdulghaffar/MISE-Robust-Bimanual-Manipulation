"""Complete a fixed 25-fit scientific registry from sealed metadata only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from mise.reviewer_round2_d_authority import ROOT, write_new
from mise.reviewer_round2_d_stage1_seals import (MODEL_ROOT, require, safe_path, build_complete_registry)


def run(authority_path,output,training_seal,fit_witnesses,*,root=ROOT):
    from mise.reviewer_round2_d_stage1_authority import authorize_operation
    permit=authorize_operation("MODEL_SELECTION_REGISTRY",authority_path,output=output,root=root)
    destination=Path(output)
    if not destination.is_absolute(): destination=Path(root)/destination
    require(destination.resolve()==safe_path(root,MODEL_ROOT+"/model_selection_registry.json") and not destination.exists(),"Canonical new registry destination required")
    registry=build_complete_registry(root=root,protocol=permit["document"],authority_sha256=permit["authority_sha256"],
                                     training_seal=training_seal,fit_witnesses=fit_witnesses)
    again=authorize_operation("MODEL_SELECTION_REGISTRY",authority_path,output=output,root=root)
    require(again["authority_sha256"]==permit["authority_sha256"],"Authority changed during registry construction")
    return {"registry":write_new(destination,registry)}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authority",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--inputs-json",required=True,help="Coordinator metadata: training_seal descriptor mapping and ordered fit_witnesses descriptors")
    args=parser.parse_args(argv)
    # Parse descriptors only; no underlying input file is opened before run's
    # exact MODEL_SELECTION_REGISTRY permission and ordering check.
    inputs=json.loads(args.inputs_json)
    require(set(inputs)=={"training_seal","fit_witnesses"},"Exact registry input descriptor fields required")
    result=run(args.authority,args.output,inputs["training_seal"],inputs["fit_witnesses"])
    print(json.dumps(result,sort_keys=True)); return result


if __name__=="__main__": main()
