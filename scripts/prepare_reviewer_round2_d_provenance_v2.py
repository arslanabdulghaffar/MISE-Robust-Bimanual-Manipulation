#!/usr/bin/env python3
"""Versioned metadata-only repair of the frozen provenance AST checker.

No historical file is edited. No model, simulator, snapshot, checkpoint, or
scientific outcome is executed or interpreted. New artifacts require an
explicit, hash-bound source freeze and passing pure/static validation report.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise.reviewer_round2_d_authority import COMMISSION_ROOT, FLAGS, repo_path, sha256, verify_hashes, write_new

BASE = "4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8"
SELF = "scripts/prepare_reviewer_round2_d_provenance_v2.py"
TEST = "tests/test_prepare_reviewer_round2_d_provenance_v2.py"
OLD = "scripts/prepare_reviewer_round2_d_provenance.py"
OLD_SHA256 = "4330db1c83779bca73d176858ee2c3a2fac75499f5d0a2d2d4834f97624f4fa5"
HARNESS = "scripts/useful_veto_harness.py"
HARNESS_SHA256 = "766fd390bc81c6bad7c48473a87a9bd3a0552d649f5177d5cb5e5a4bec89172e"
ADAPTER = "scripts/reviewer_round2_d_collection.py"
ADAPTER_SHA256 = "fa936bea3c930a9418a828128bcbbbbbf2319fa8cf90f05d56ef77fbc2b4e4f7"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/"
RECOVERY = PREFIX + "recovery_v2/"
COLLECTION_AUTHORITY = "eval/research/reviewer_round2_d_collection_commissioning_v1.yaml"
REPORTS = {
    "collection_commissioning": PREFIX + "collection_commissioning.json",
    "model_v2_commissioning": RECOVERY + "training_smoke/commissioning_v2.json",
    "d2_commissioning": PREFIX + "d2_commissioning.json",
    "model_parent_exit": RECOVERY + "model_parent/exit.json",
    "preserved_failure": RECOVERY + "provenance_preparation_failure_v2.json",
}
PRESERVATION = RECOVERY + "preservation_and_contracts_v3.json"
SCIENTIFIC_ROOTS = ("data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1",
                    "artifacts/research/reviewer_round2_experiment_d_v1")
PROTECTED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
             "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}

# Only the immutable metadata helper is imported. Its assertions and globals
# are never replaced. Its static_contract remains unchanged and still rejects
# the historical defect; the versioned checker below supplies the exact repair.
if sha256(ROOT / OLD) != OLD_SHA256:
    raise RuntimeError("Immutable original provenance checker changed")
_SPEC = importlib.util.spec_from_file_location("mise_d_immutable_provenance", ROOT / OLD)
legacy = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(legacy)


def require(value, message):
    if not value:
        raise ValueError("PROVENANCE_V2_FAILED: " + message)


def exactly(node, expression):
    """Structural AST equality, never substring or suffix matching."""
    return ast.dump(node, include_attributes=False) == ast.dump(ast.parse(expression, mode="eval").body, include_attributes=False)


def validate_authorizer(authorizer):
    require(isinstance(authorizer, ast.FunctionDef) and authorizer.name == "authorize", "Expected Session.authorize")
    parents = {child: parent for parent in ast.walk(authorizer) for child in ast.iter_child_nodes(parent)}
    calls = [node for node in ast.walk(authorizer) if isinstance(node, ast.Call)]
    serializations = [node for node in calls if exactly(node, 'self.env.render("top").tobytes()')]
    require(len(serializations) == 1, "Exactly one immutable top-camera serialization required")
    serialization = serializations[0]
    digest = parents.get(serialization)
    require(isinstance(digest, ast.Call) and isinstance(digest.func, ast.Name) and digest.func.id == "digest"
            and digest.args == [serialization] and not digest.keywords,
            "Serialization must be the sole direct argument of the audited digest")
    assignment = parents.get(digest)
    require(isinstance(assignment, ast.Assign) and assignment.value is digest and len(assignment.targets) == 1,
            "Digest must be the native-RGB provenance assignment")
    require(parents.get(assignment) is authorizer, "Provenance assignment must be directly in Session.authorize body")
    target = assignment.targets[0]
    require(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == "row"
            and isinstance(target.slice, ast.Constant) and target.slice.value == "native_rgb_sha256",
            "Digest target must be exactly row['native_rgb_sha256']")
    render = serialization.func.value
    allowed = {"self.pause_targets.remove", "BoundaryPause", "str", "state_record",
               "digest", "self.boundaries.append", "int"}
    for call in calls:
        if call is serialization or call is render:
            continue
        require(ast.unparse(call.func) in allowed, "Unaudited call in the protected authorizer region")
    returns = [node.value for node in ast.walk(authorizer) if isinstance(node, ast.Return)]
    require(len(returns) == 1 and exactly(returns[0], "int(step.id)"), "Authorizer is not structural schedule-only")
    return {"serialization":"self.env.render('top').tobytes()",
            "context":"Session.authorize: row['native_rgb_sha256'] = digest(serialization)",
            "structurally_verified":True, "arbitrary_tobytes_allowed":False,
            "unrecognized_calls_allowed":False}


def validate_unchanged_protected_regions(harness, adapter):
    """Bound unchanged execution/helper ASTs, not a broad call-name allowance."""
    require(sha256(ROOT / HARNESS) == HARNESS_SHA256 and sha256(ROOT / ADAPTER) == ADAPTER_SHA256,
            "Immutable protected-region reference bytes changed")
    references = (ast.parse((ROOT / HARNESS).read_text()),ast.parse((ROOT / ADAPTER).read_text()))
    def named(tree, kind, name):
        found=[node for node in tree.body if isinstance(node,kind) and node.name == name]
        require(len(found) == 1,"Protected region missing or duplicated: " + name)
        return found[0]
    def same(left,right,label):
        require(ast.dump(left,include_attributes=False) == ast.dump(right,include_attributes=False),
                "Immutable protected-region AST changed: " + label)
    for name in ("business_state","state_record","compare_runs"):
        same(named(harness,ast.FunctionDef,name),named(references[0],ast.FunctionDef,name),name)
    session=named(harness,ast.ClassDef,"Session")
    reference=named(references[0],ast.ClassDef,"Session")
    for name in ("run",):
        same(named(session,ast.FunctionDef,name),named(reference,ast.FunctionDef,name),"Session." + name)
    same(named(adapter,ast.ClassDef,"DSession"),named(references[1],ast.ClassDef,"DSession"),"DSession")
    same(named(adapter,ast.FunctionDef,"collect_source"),named(references[1],ast.FunctionDef,"collect_source"),"collect_source")
    return ["Session.run","business_state","state_record","compare_runs","DSession","collect_source"]


def static_contract(harness_text, adapter_text):
    """Preserve the original static checks; replace only defective recognition."""
    harness, adapter = ast.parse(harness_text), ast.parse(adapter_text)
    functions = {node.name:node for node in harness.body if isinstance(node, ast.FunctionDef)}
    sessions = [node for node in harness.body if isinstance(node, ast.ClassDef) and node.name == "Session"]
    require(len(sessions) == 1, "Exactly one frozen Session required")
    session = sessions[0]
    methods = {node.name:node for node in session.body if isinstance(node, ast.FunctionDef)}
    require(sum(isinstance(node, ast.FunctionDef) and node.name == "authorize" for node in session.body) == 1,
            "Exactly one Session.authorize required")
    require({"run","authorize"} <= methods.keys() and {"state_record","compare_runs"} <= functions.keys(),
            "Frozen trace/authorization methods missing")
    strings = lambda node: {item.value for item in ast.walk(node) if isinstance(item, ast.Constant) and isinstance(item.value,str)}
    calls = lambda node: {ast.unparse(item.func) for item in ast.walk(node) if isinstance(item, ast.Call)}
    require({"action_sha256","integration_sha256","qpos_sha256","qvel_sha256","evaluator_sha256",
             "time","control_step","physics_credit"} <= strings(functions["state_record"]),
            "Recorded trace no longer contains action/physics/clock/evaluator fields")
    require({"self.controller.advance","self.env.step","self.evaluator.update","self.trace.append","state_record"}
            <= calls(methods["run"]), "Session.run no longer emits the audited per-step trace")
    require({"trace","boundaries","first_differences","passed"} <= strings(functions["compare_runs"]),
            "Frozen comparison no longer covers trace and boundary equality")
    require(any(isinstance(node,ast.Compare) and ast.unparse(node) == "a != b" for node in ast.walk(functions["compare_runs"])),
            "Frozen trace comparison no longer compares complete records")
    serialization = validate_authorizer(methods["authorize"])
    dsession = next((node for node in adapter.body if isinstance(node,ast.ClassDef) and node.name == "DSession"),None)
    require(dsession is not None and [ast.unparse(base) for base in dsession.bases] == ["frozen.Session"],
            "D adapter does not inherit frozen Session")
    require({node.name for node in dsession.body if isinstance(node,ast.FunctionDef)} == {"__init__"},
            "D adapter overrides an audited Session method")
    collect = next((node for node in adapter.body if isinstance(node,ast.FunctionDef) and node.name == "collect_source"),None)
    require(collect is not None and {"clone.run","twin.run","frozen.compare_runs"} <= calls(collect),
            "D collection does not compare schedule-only twin continuations")
    comparisons = [node for node in ast.walk(collect) if isinstance(node,ast.Call) and ast.unparse(node.func) == "frozen.compare_runs"]
    require(len(comparisons) == 1 and [ast.unparse(arg) for arg in comparisons[0].args] == ["clone","twin"],
            "Unexpected continuation comparison arguments")
    protected=validate_unchanged_protected_regions(harness,adapter)
    return {"source_anchors":{
        f"{HARNESS}:state_record":functions["state_record"].lineno,
        f"{HARNESS}:Session.run":methods["run"].lineno,
        f"{HARNESS}:Session.authorize":methods["authorize"].lineno,
        f"{HARNESS}:compare_runs":functions["compare_runs"].lineno,
        f"{ADAPTER}:DSession":dsession.lineno,
        f"{ADAPTER}:collect_source":collect.lineno},
        "interpretation":"STATIC_AUDIT_OF_HASH_BOUND_SOURCE_NOT_GENERAL_PROGRAM_VERIFICATION",
        "serialization_repair":serialization, "original_nonserialization_checks_preserved":True,
        "unchanged_hash_bound_AST_regions":protected,
        "protected_region_scope":"Session.authorize structural call/context checks plus listed unchanged AST regions; full source hashes bind remaining code"}


def bound(name):
    path=repo_path(name)
    return {"path":str(path.relative_to(ROOT)),"sha256":sha256(path)}


def read(name):
    return yaml.safe_load(repo_path(name).read_text())


def unchanged(name):
    require(repo_path(name).read_bytes() == subprocess.check_output(["git","show",f"{BASE}:{name}"],cwd=ROOT),
            "Historical bytes changed: " + name)


def validate_tests(report, source_hashes):
    require(report.get("purpose") == "PURE_SYNTHETIC_VALIDATION" and report.get("status") == "PASS",
            "Passing pure/static report required")
    for flag in ("scientific_data_loaded","scientific_execution","native_environment_construction","model_training_or_inference"):
        require(report.get(flag) is False, "Test report scope is not purely static/synthetic")
    results = report.get("results",[])
    names = [row.get("test") for row in results]
    require(names.count(TEST) == 1 and len(set(names)) == len(names), "New checker test missing or duplicate suites")
    require(report.get("test_count") == sum(row.get("count",0) for row in results), "Pure/static test count mismatch")
    for row in results:
        require(row.get("passed") is True and row.get("return_code") == 0 and type(row.get("count")) is int and row["count"] > 0,
                "A pure/static test suite failed")
        require(source_hashes.get(row["test"]) == row.get("source_sha256"), "Passing tests differ from source freeze")


def load_source_freeze(path):
    document = yaml.safe_load(path.read_text())
    require(isinstance(document,dict) and document.get("purpose") == "NON_STUDY_COMMISSIONING", "Non-study source freeze required")
    require(document.get("baseline_repository_head") == BASE, "Source freeze must bind the approved current baseline")
    require(all(document.get(flag) is False for flag in set(FLAGS.values())), "All scientific flags must remain false")
    hashes = document.get("source_sha256")
    require(isinstance(hashes,dict) and {SELF,TEST,OLD,HARNESS,ADAPTER} <= hashes.keys(), "Required checker/source/test bindings absent")
    for name in hashes:
        require(str(repo_path(name).relative_to(ROOT)) not in PROTECTED, "Protected unrelated file must not be inspected")
    require(hashes[OLD] == OLD_SHA256 and hashes[HARNESS] == HARNESS_SHA256 and hashes[ADAPTER] == ADAPTER_SHA256,
            "Immutable checker/authorizer/adapter hash changed")
    verify_hashes(hashes)
    assets = document.get("asset_sha256")
    require(isinstance(assets,dict) and bool(assets), "Frozen configuration/asset bindings required")
    for name in assets:
        require(str(repo_path(name).relative_to(ROOT)) not in PROTECTED, "Protected file in asset bindings")
    verify_hashes(assets)
    return document


def prepare_proof(freeze, *, source_freeze, test_report, seed_audit):
    require(not any((ROOT / name).exists() for name in SCIENTIFIC_ROOTS), "Scientific D outputs must remain absent")
    for name in (OLD,HARNESS,ADAPTER,COLLECTION_AUTHORITY,*REPORTS.values()): unchanged(name)
    require(sha256(ROOT / HARNESS) == HARNESS_SHA256 and sha256(ROOT / OLD) == OLD_SHA256,
            "Immutable AST regression source changed")
    static = static_contract((ROOT / HARNESS).read_text(),(ROOT / ADAPTER).read_text())
    tests = read(test_report)
    validate_tests(tests,freeze["source_sha256"])
    audit = read(seed_audit)
    require(audit.get("schema_version") == "mise.reviewer-round2.d-preexecution-seed-audit.v3"
            and audit.get("status") == "PASS_CURRENT_BASELINE_NO_SCIENTIFIC_USE" and audit.get("base_commit") == BASE,
            "Final metadata seed audit did not pass at the approved baseline")
    for key in ("structured_parse_errors","scientific_prior_use_or_unresolved_reference_hits","nonstudy_unapproved_reference_hits",
                "historical_filename_conflicts","scientific_output_roots_present","reallocated_seeds"):
        require(audit.get(key) == [],"Final seed audit contains an unresolved violation: " + key)
    preservation=read(PRESERVATION)
    require(preservation.get("status") == "PASS" and preservation.get("baseline_repository_head") == BASE
            and preservation.get("historical_A_B_artifacts_unchanged") is True,
            "Historical/configuration preservation audit incomplete")
    reports = {key:read(path) for key,path in REPORTS.items()}
    for name in ("collection_commissioning","d2_commissioning","model_parent_exit"):
        require(reports[name].get("status") == "PASS", "A reused commissioning stage is not PASS")
    model = reports["model_v2_commissioning"]
    require(model.get("status") == "PASS_NON_STUDY_ONLY" and model.get("training_fits") == 5
            and model.get("inference_calls") == 200, "Reused model V2 commissioning incomplete")
    parent = reports["model_parent_exit"]
    require(parent.get("exit_code") == 0 and parent.get("worker_reaped") is True
            and parent.get("result") == bound(REPORTS["model_v2_commissioning"]), "Reused model process lacks verified normal exit")
    authority = read(COLLECTION_AUTHORITY)
    require(authority.get("purpose") == "NON_STUDY_COMMISSIONING" and authority.get("commissioning_authorized") is True,
            "Original collection authority missing")
    require(all(authority.get(flag) is False for flag in set(FLAGS.values())), "Collection authority enabled science")
    verify_hashes(authority["source_sha256"])
    require(all(freeze["source_sha256"].get(name) == value for name,value in authority["source_sha256"].items()),
            "Original collection sources differ from final freeze")
    records_path = legacy.SOURCE_DIRECTORY / "records.json"
    unchanged(str(records_path.relative_to(ROOT)))
    records = json.loads(records_path.read_text())
    require(records.get("protocol_sha256") == sha256(ROOT / COLLECTION_AUTHORITY), "Saved source binds another authority")
    comparisons, descriptors = {}, []
    for row in records.get("records",[]):
        identity = row.get("record_id")
        require(isinstance(identity,str) and identity and "/" not in identity and ".." not in identity, "Unsafe comparison identity")
        path = legacy.SOURCE_DIRECTORY / "continuation_checks" / f"{identity}.json"
        unchanged(str(path.relative_to(ROOT)))
        comparisons[identity] = json.loads(path.read_text())
        descriptors.append(legacy.descriptor(path))
    require({path.name for path in (legacy.SOURCE_DIRECTORY / "continuation_checks").iterdir()}
            == {f"{identity}.json" for identity in comparisons}, "Unexpected comparison artifacts")
    provenance = {"collection_authority":bound(COLLECTION_AUTHORITY),"records":legacy.descriptor(records_path),
                  "comparison_artifacts":descriptors}
    proof = legacy.proof_document(records,comparisons,freeze["source_sha256"],provenance,static)
    proof.update(checker_version=2,static_metadata_only=True,scientific_analysis=False,
        source_freeze=bound(source_freeze),checker=bound(SELF),old_checker=bound(OLD),test_report=bound(test_report),
        immutable_authorizer=bound(HARNESS),seed_audit=bound(seed_audit),asset_sha256=freeze["asset_sha256"],
        preservation_audit=bound(PRESERVATION),checker_actual_immutable_source_passed=True,
        **{key:bound(path) for key,path in REPORTS.items()})
    return proof


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",required=True,choices=("proof","inventory"))
    parser.add_argument("--source-freeze",required=True)
    parser.add_argument("--test-report",required=True)
    parser.add_argument("--seed-audit",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    output=repo_path(args.output)
    require(output.is_relative_to(COMMISSION_ROOT / "recovery_v2") and not output.exists(),
            "Only a new append-only recovery metadata output is permitted")
    freeze=load_source_freeze(repo_path(args.source_freeze))
    if args.stage == "proof":
        report=prepare_proof(freeze,source_freeze=args.source_freeze,test_report=args.test_report,seed_audit=args.seed_audit)
    else:
        validate_tests(read(args.test_report),freeze["source_sha256"])
        report=legacy.inventory_document(ROOT,COMMISSION_ROOT,output)
        report.update(source_freeze=bound(args.source_freeze),source_sha256=freeze["source_sha256"],checker=bound(SELF),
                      test_report=bound(args.test_report),seed_audit=bound(args.seed_audit),static_metadata_only=True)
    verify_hashes(freeze["source_sha256"])
    verify_hashes(freeze["asset_sha256"])
    print(json.dumps(write_new(output,report),sort_keys=True))


if __name__ == "__main__":
    main()
