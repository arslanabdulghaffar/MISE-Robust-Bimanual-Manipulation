#!/usr/bin/env python3
"""Recovery-only metadata gates; preserve V1 and never load models/environments."""
from __future__ import annotations
import argparse
import ast
from collections import Counter
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import subprocess

import yaml
from mise.reviewer_round2_d_authority import ROOT, FLAGS, repo_path, sha256, write_new

BASE = "eb409ac1fd7b27116512f2ca32d2883b9d1cde5c"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2"
MODEL_ROOT = PREFIX + "/training_smoke"
ENVELOPE = MODEL_ROOT + "/commissioning_v2.json"
PARENT = PREFIX + "/model_parent/exit.json"
ALLOWED_MODIFIED = {"scripts/commission_reviewer_round2_d_models.py", "scripts/test_reviewer_round2_d_preexecution.py"}
spec = importlib.util.spec_from_file_location("d_immutable_v1_verification_helpers", ROOT / "scripts/verify_reviewer_round2_d_preexecution.py")
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)
require = v1.require
read_bound = v1.read_bound


def scientific_roots_absent():
    require(all(not (ROOT / root).exists() for root in v1.SCIENTIFIC_ROOTS), "Scientific output roots must remain absent")


def verify_seed_audit(audit):
    require(audit.get("schema_version") == "mise.reviewer-round2.d-preexecution-seed-audit.v2" and
            audit.get("base_commit") == BASE and audit.get("status") == "PASS_RECOVERY_RESERVATIONS_NO_SCIENTIFIC_USE",
            "Refreshed V2 seed audit required")
    for key in ("structured_parse_errors","scientific_prior_use_or_unresolved_reference_hits","historical_filename_conflicts",
                "nonstudy_unapproved_reference_hits","scientific_output_roots_present","d2_execution_paths_at_baseline","reallocated_seeds"):
        require(audit.get(key) == [], "Unresolved V2 seed audit issue: "+key)
    require(audit.get("d2_ids_unused_at_committed_baseline") is True and audit.get("protected_paths_opened_or_hashed") is False,
            "V2 seed audit baseline/noninspection contract failed")


def registered_tests():
    tree = ast.parse((ROOT / "scripts/test_reviewer_round2_d_preexecution.py").read_text())
    assignments = [n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id == "TESTS" for t in n.targets)]
    require(len(assignments) == 1, "One frozen pure-test registry required")
    names = ast.literal_eval(assignments[0].value)
    require(names and len(names) == len(set(names)) and all(Path(n).name == n and n.startswith("test_") for n in names), "Invalid test registry")
    return {"tests/"+name for name in names}


def verify_tests(report, sources):
    require(report.get("purpose") == "PURE_SYNTHETIC_VALIDATION" and report.get("status") == "PASS", "Pure/regression suite failed")
    for key in ("scientific_data_loaded","scientific_execution","native_environment_construction","model_training_or_inference"):
        require(report.get(key) is False, "Pure test isolation failed: "+key)
    rows = report["results"]
    require(len(rows) == len(registered_tests()) and {r["test"] for r in rows} == registered_tests(), "Current pure/regression registry incomplete")
    for row in rows:
        require(row.get("passed") is True and row.get("return_code") == 0 and type(row.get("count")) is int and row["count"] > 0 and
                row.get("source_sha256") == sources.get(row["test"]) == sha256(repo_path(row["test"])), "Test source/pass binding changed")
    require(report["test_count"] == sum(r["count"] for r in rows), "Pure test accounting mismatch")
    return report["test_count"]


def verify_witness(witness, events, protocol_hash):
    require(witness.get("schema") == "mise.D.live-model-commissioning-witness.v2" and
            witness.get("status") == "PASS_NON_STUDY_ONLY" and witness.get("purpose") == "NON_STUDY_COMMISSIONING" and
            witness.get("protocol_sha256") == protocol_hash and witness.get("scientific_result") is False,
            "Live witness failed or has different authority")
    expected = {"p1_v1_matched_image_epoch_groups":48,"d2_three_command_matched_image_epoch_groups":72,
                "augmentation_calls":312,"native_before_photometry_resize128_normalization_checks":1016,"inference_calls":200,
                "d1_dataloader_order_matched_epochs":12,"clean_validation_passes_per_cell":12}
    require(all(witness.get(k) == value for k,value in expected.items()), "Live witness control-path counts incomplete")
    require(witness.get("initialization_fit_seeds") == list(v1.FIT_SEEDS) and witness.get("training_fit_seeds") == [42] and
            witness.get("completed_fits") == list(v1.CELLS) and witness.get("completed_inference") == list(v1.CELLS), "Live witness fixed panel incomplete")
    require(witness.get("policy_distribution_statistically_estimated") is False and witness.get("training_metrics_interpreted") is False,
            "Synthetic metrics must not be scientifically interpreted")
    require(witness.get("live_events",{}).get("event_count") == len(events) and
            [e.get("event_index") for e in events] == list(range(len(events))) and
            all(e.get("purpose") == "NON_STUDY_COMMISSIONING" for e in events), "Live event stream accounting failed")
    counts = Counter(e.get("event") for e in events)
    require(counts["augmentation_draw"] == 312 and counts["native_photometry_resize_normalization"] == 1016 and
            counts["initialization_before_any_fit"] == 5 and counts["fit_completed_without_metric_interpretation"] == 5 and
            counts["checkpoint_reload_boundary_inference_completed"] == 5, "Live stream does not support witness counts")
    draws, commands, rng, loaders, dropout, identities, infer = {}, {}, 0, 0, 0, 0, Counter()
    for event in events:
        kind = event["event"]
        if kind in ("augmentation_draw","native_photometry_resize_normalization"):
            before, after = event.get("rng_before"), event.get("rng_after")
            require(isinstance(before,dict) and before == after, "Live RNG stream changed")
            rng += 1; loaders += isinstance(before.get("loader_generators"),dict); dropout += isinstance(before.get("isolated_dropout"),dict)
        if kind == "augmentation_draw":
            draw = event["draw"]
            require(type(draw.get("apply")) is bool and sorted(draw.get("order",[])) == ["brightness","contrast","saturation"] and
                    set(draw.get("factors",{})) == {"brightness","contrast","saturation"}, "Photometric operator schema changed")
            require(all(low <= draw["factors"][name] <= high for name,low,high in
                        (("brightness",.8,1.2),("contrast",.7,1.3),("saturation",.8,1.2))), "Photometric factors outside frozen bounds")
            identities += not draw["apply"]
            key = (event["fit_seed"],event["epoch"],event["image_identity"])
            panel = draws.setdefault(key,{}) if event["cell"] in ("P1","V1") else commands.setdefault(key,{})
            name = event["cell"] if event["cell"] in ("P1","V1") else event["command_sha256"]
            require(name not in panel, "Duplicated augmentation image/epoch/command")
            panel[name] = draw
        if kind == "native_photometry_resize_normalization":
            require(event.get("native_size") == [256,256] and event.get("resize") == [128,128] and
                    event.get("normalized_shape") == [3,128,128], "Native-before-resize/normalization witness changed")
            if event.get("inference_cell"):
                infer[event["inference_cell"],event["contrast"]] += 1
    require(len(draws) == 48 and all(set(v) == {"P1","V1"} and v["P1"] == v["V1"] for v in draws.values()), "P1/V1 live augmentation draws differ")
    require(len(commands) == 72 and all(len(v) == 3 and all(x == next(iter(v.values())) for x in v.values()) for v in commands.values()),
            "D2 command-variant live augmentation draws differ")
    require(0 < identities < 312 and witness.get("identity_branch_calls") == identities and
            witness.get("rng_unchanged_checks") == rng and witness.get("loader_generator_checks") == loaders > 0 and
            witness.get("isolated_dropout_checks") == dropout > 0, "Positive identity/RNG checks not supported by stream")
    require(infer == Counter({(cell,factor):8 for cell in v1.CELLS for factor in (1.,.8,.5,.375,.25)}), "Five-factor synthetic inference grid incomplete")


def verify_model_gate(envelope_descriptor, authority_descriptor, parent_descriptor=None):
    scientific_roots_absent()
    require(envelope_descriptor.get("path") == ENVELOPE, "V2 model gate requires canonical new envelope")
    authority = read_bound(authority_descriptor,yaml_document=True)
    require(authority.get("schema") == "mise.D.nonstudy-commissioning-authority.v2" and
            authority.get("purpose") == "NON_STUDY_COMMISSIONING" and authority.get("commissioning_authorized") is True and
            authority.get("baseline_repository_head") == BASE and authority.get("allowed_operations") == ["training","inference"] and
            all(authority.get(flag) is False for flag in set(FLAGS.values())) and
            authority.get("authorized_output_root") == str(ROOT / MODEL_ROOT), "V2 model authority/output contract failed")
    v1.hash_mapping(authority["source_sha256"]); v1.hash_mapping(authority["asset_sha256"])
    envelope = read_bound(envelope_descriptor,commissioning=True)
    require(envelope.get("schema") == "mise.D.model-commissioning.v2" and envelope.get("status") == "PASS_NON_STUDY_ONLY" and
            envelope.get("purpose") == "NON_STUDY_COMMISSIONING" and envelope.get("protocol_sha256") == authority_descriptor["sha256"] and
            envelope.get("training_fits") == 5 and envelope.get("inference_calls") == 200 and
            envelope.get("scientific_data_roots_absent") is True and envelope.get("scientific_result") is False and
            envelope.get("process_exit_requires_parent_reap_attestation") is True, "V2 envelope does not establish complete non-study commissioning")
    parent_descriptor = parent_descriptor or {"path":PARENT,"sha256":sha256(ROOT / PARENT)}
    require(parent_descriptor.get("path") == PARENT, "Canonical V2 model parent required")
    parent = read_bound(parent_descriptor,commissioning=True)
    require(parent.get("status") == "PASS" and parent.get("purpose") == "NON_STUDY_COMMISSIONING" and parent.get("exit_code") == 0 and
            parent.get("worker_reaped") is True and parent.get("timed_out") is False and parent.get("no_retry") is True and
            parent.get("scientific_execution") is False and parent.get("protocol_sha256") == authority_descriptor["sha256"] and
            parent.get("result") == {k:envelope_descriptor[k] for k in ("path","sha256")}, "Normal reaped model worker exit not established")
    for key in ("stdout","stderr"):
        require(sha256(repo_path(parent[key]["path"])) == parent[key]["sha256"], "Model parent stream changed")
    report = read_bound(envelope["model_report"],commissioning=True)
    v1.verify_models(report,authority_descriptor)
    attestations = envelope.get("initialization_attestations",[])
    require([row.get("fit_seed") for row in attestations] == list(v1.FIT_SEEDS), "All five durable initialization attestations required")
    for row in attestations:
        attestation = read_bound(row,commissioning=True)
        require(attestation.get("fit_seed") == row["fit_seed"] and attestation.get("purpose") == "NON_STUDY_COMMISSIONING" and
                attestation.get("protocol_sha256") == authority_descriptor["sha256"] and attestation.get("published_before_any_fit") is True and
                attestation.get("report") == report["shared_initialization"][str(row["fit_seed"])], "Durable initialization report mismatch")
    witness = read_bound(envelope["augmentation_witness"],commissioning=True)
    event = witness["live_events"]
    event_path = repo_path(event["path"])
    require(event_path.is_relative_to(ROOT / MODEL_ROOT) and sha256(event_path) == event["sha256"], "Live event stream hash/path changed")
    events = [json.loads(line) for line in event_path.read_text().splitlines()]
    verify_witness(witness,events,authority_descriptor["sha256"])
    return {"status":"PASS","training_fits":5,"inference_calls":200,"durable_initialization_seeds":list(v1.FIT_SEEDS),
            "live_augmentation_verified":True,"normal_worker_exit_and_reap":True,"scientific_data_accessed":False}


def verify_document(document):
    v1.verify_disabled(document); scientific_roots_absent()
    v1.hash_mapping(document["source_sha256"]); v1.hash_mapping(document["asset_sha256"])
    for package,version in document["versions"].items():
        require(importlib.metadata.version(package) == version, "Final runtime version changed")
    changes = subprocess.check_output(["git","diff","--name-status",BASE,"--"],cwd=ROOT,text=True).splitlines()
    for row in changes:
        kind,path = row.split("\t",1)
        require(kind == "A" or (kind == "M" and path in ALLOWED_MODIFIED), "Historical change outside approved repair/supervisor")
    verify_seed_audit(read_bound(document["seed_audit"]))
    count = verify_tests(read_bound(document["pure_tests"]),document["source_sha256"])
    failure_path = "artifacts/research/reviewer_round2_d_commissioning_v1/model_commissioning_failure_v1.json"
    require(document["failed_v1_evidence"]["path"] == failure_path, "V1 failure descriptor changed")
    failure = read_bound(document["failed_v1_evidence"])
    require((ROOT / failure_path).read_bytes() == subprocess.check_output(["git","show",f"{BASE}:{failure_path}"],cwd=ROOT) and
            failure["execution_accounting"]["initialization_status"] == "NOT_DURABLY_ATTESTED" and
            failure["execution_accounting"]["nonstudy_training_fits_completed"] == 0, "V1 failure was changed/reinterpreted")
    old_inventory_path = "artifacts/research/reviewer_round2_d_commissioning_v1/artifact_inventory.json"
    old_raw = subprocess.check_output(["git","show",f"{BASE}:{old_inventory_path}"],cwd=ROOT)
    require((ROOT / old_inventory_path).read_bytes() == old_raw, "Historical V1 artifact inventory changed")
    old_count = v1.verify_inventory(json.loads(old_raw))
    stages = document["commissioning"]
    require(set(stages) == {"collection","models","d2","static_audit"}, "Complete commissioning stages required")
    for stage,entry in stages.items():
        auth = read_bound(entry["authority"],yaml_document=True)
        require(auth.get("purpose") == "NON_STUDY_COMMISSIONING" and auth.get("commissioning_authorized") is True and
                all(auth.get(flag) is False for flag in set(FLAGS.values())), "Non-study stage authority required")
        for path,expected in auth["source_sha256"].items():
            if stage in ("collection","static_audit"):
                import hashlib
                require(hashlib.sha256(subprocess.check_output(["git","show",f"{BASE}:{path}"],cwd=ROOT)).hexdigest() == expected,
                        "Carried V1 authority no longer binds baseline source")
            else:
                require(document["source_sha256"].get(path) == expected == sha256(repo_path(path)), "New-stage source differs from final freeze")
        v1.hash_mapping(auth["asset_sha256"])
        if stage in ("models","d2"):
            require(auth.get("seed_audit") == document["seed_audit"], "New authority must bind V2 seed audit")
        else:
            prior_audit = auth["seed_audit"]
            read_bound(prior_audit)
            require(prior_audit["path"] == "artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json", "Carried V1 seed provenance changed")
        if stage in ("collection","d2"):
            v1.verify_workers(read_bound(entry,commissioning=True),auth,entry["authority"],stage)
        elif stage == "models":
            model_gate = verify_model_gate(entry,entry["authority"],document.get("model_parent_exit"))
        else:
            static = read_bound(entry,commissioning=True)
            require(static.get("no_new_scientific_analysis") is True and static.get("protocol_sha256") == entry["authority"]["sha256"], "Static audit changed")
    inventory_count = v1.verify_inventory(read_bound(document["artifact_inventory"])) if document.get("artifact_inventory") else None
    return {"schema":"mise.D.preexecution-verification.v2","status":"PASS","base_commit":BASE,
            "operational_readiness":"PASS","observability_primary_scientific_readiness":"OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED",
            "V1_failure_status":"FAILED_BEFORE_FIT_OR_INFERENCE","V1_initialization":"NOT_DURABLY_ATTESTED",
            "V1_archival_payloads_preserved":old_count,"collection_workers_reused_not_rerun":12,"D2_nonstudy_workers":6,
            "model_commissioning":model_gate,"pure_test_count":count,"artifact_inventory_payloads_verified":inventory_count,
            "scientific_authorization_flags":{flag:False for flag in FLAGS.values()},"scientific_execution_performed":False,
            "models_or_environments_constructed_by_verifier":False,"scientific_outcome_analysis_performed":False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol",required=True)
    parser.add_argument("--output",required=True)
    args = parser.parse_args()
    protocol, output = repo_path(args.protocol),repo_path(args.output)
    require(not output.exists(), "Never overwrite historical verification evidence")
    report = verify_document(yaml.safe_load(protocol.read_text()))
    write_new(output,{**report,"protocol":{"path":str(protocol.relative_to(ROOT)),"sha256":sha256(protocol)}})
    print(json.dumps({"status":report["status"],"output":str(output.relative_to(ROOT)),"sha256":sha256(output)}))


if __name__ == "__main__":
    main()
