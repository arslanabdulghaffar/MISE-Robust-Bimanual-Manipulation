#!/usr/bin/env python3
"""Append-only, metadata-only NON-STUDY provenance preparation.

Run only after the coordinating author has released the completed commissioning
and source freeze. This program never imports a simulator/model module, loads a
checkpoint/snapshot, or aggregates task outcomes. A source-freeze document avoids
the final-protocol/proof/inventory hash cycle.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import subprocess
import sys

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import (
    BASE, ROOT, COMMISSION_ROOT, FLAGS, repo_path, sha256, verify_hashes, write_new,
)

SELF = "scripts/prepare_reviewer_round2_d_provenance.py"
HARNESS = "scripts/useful_veto_harness.py"
ADAPTER = "scripts/reviewer_round2_d_collection.py"
AUTHORITY = "src/mise/reviewer_round2_d_authority.py"
COLLECTION_AUTHORITY = "eval/research/reviewer_round2_d_collection_commissioning_v1.yaml"
SOURCE_SEED = 1000003
SOURCE_DIRECTORY = COMMISSION_ROOT / "collection" / f"source_{SOURCE_SEED}"
PROTECTED = {
    "p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui",
}
CHECKS = ("identical_actions", "identical_physics", "identical_clock",
          "identical_evaluator", "no_later_model_calls")


def require(value, message):
    if not value:
        raise ValueError("PROVENANCE_PREPARATION_FAILED: " + message)


def descriptor(path):
    path = Path(path)
    before = path.stat()
    digest = sha256(path)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
            "Artifact changed while hashing")
    return {"path": str(path.relative_to(ROOT)), "sha256": digest, "bytes": after.st_size}


def load_source_freeze(path):
    document = yaml.safe_load(path.read_text())
    require(isinstance(document, dict), "Source freeze must be a mapping")
    require(document.get("purpose", "NON_STUDY_COMMISSIONING") == "NON_STUDY_COMMISSIONING",
            "Metadata preparation cannot use scientific authority")
    require(not any(document.get(flag) is True for flag in set(FLAGS.values()) | {"execution_authorized"}),
            "Metadata preparation may not enable scientific authorization")
    hashes = document.get("source_sha256")
    require(isinstance(hashes, dict) and {SELF, AUTHORITY, HARNESS, ADAPTER} <= hashes.keys(),
            "Source freeze must bind the helper, authority, frozen harness and D adapter")
    require(not (set(hashes) & PROTECTED), "Protected unrelated sources must not be inspected")
    verify_hashes(hashes)
    return document


def static_contract(harness_text, adapter_text):
    """Check narrow audited source structure with AST, without executing it.

    These checks bind the saved trace comparison's interpretation; they are not
    a general program proof, nor evidence of determinism in unseen trajectories.
    """
    harness, adapter = ast.parse(harness_text), ast.parse(adapter_text)
    functions = {n.name: n for n in harness.body if isinstance(n, ast.FunctionDef)}
    session = next((n for n in harness.body if isinstance(n, ast.ClassDef) and n.name == "Session"), None)
    require(session is not None, "Frozen Session missing")
    methods = {n.name: n for n in session.body if isinstance(n, ast.FunctionDef)}
    require({"run", "authorize"} <= methods.keys() and {"state_record", "compare_runs"} <= functions.keys(),
            "Frozen trace/authorization methods missing")
    strings = lambda node: {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    calls = lambda node: {ast.unparse(n.func) for n in ast.walk(node) if isinstance(n, ast.Call)}
    require({"action_sha256", "integration_sha256", "qpos_sha256", "qvel_sha256",
             "evaluator_sha256", "time", "control_step", "physics_credit"} <= strings(functions["state_record"]),
            "Recorded trace no longer contains action/physics/clock/evaluator fields")
    require({"self.controller.advance", "self.env.step", "self.evaluator.update", "self.trace.append", "state_record"}
            <= calls(methods["run"]), "Session.run no longer emits the audited per-step trace")
    require({"trace", "boundaries", "first_differences", "passed"} <= strings(functions["compare_runs"]),
            "Frozen comparison no longer covers trace and boundary equality")
    require(any(isinstance(n, ast.Compare) and ast.unparse(n) == "a != b" for n in ast.walk(functions["compare_runs"])),
            "Frozen trace comparison no longer compares complete records")
    authorize_calls = {"self.pause_targets.remove", "BoundaryPause", "str", "state_record",
                       "digest", "self.env.render", "self.boundaries.append", "int"}
    require(calls(methods["authorize"]) <= authorize_calls,
            "Frozen authorizer has an unaudited call; no-later-model claim cannot be issued")
    returns = [ast.unparse(n.value) for n in ast.walk(methods["authorize"]) if isinstance(n, ast.Return)]
    require(returns == ["int(step.id)"], "Authorizer is not structural schedule-only")
    dsession = next((n for n in adapter.body if isinstance(n, ast.ClassDef) and n.name == "DSession"), None)
    require(dsession is not None and [ast.unparse(b) for b in dsession.bases] == ["frozen.Session"],
            "D adapter does not inherit frozen Session")
    require({n.name for n in dsession.body if isinstance(n, ast.FunctionDef)} == {"__init__"},
            "D adapter overrides an audited Session method")
    collect = next((n for n in adapter.body if isinstance(n, ast.FunctionDef) and n.name == "collect_source"), None)
    require(collect is not None and {"clone.run", "twin.run", "frozen.compare_runs"} <= calls(collect),
            "D collection does not compare schedule-only twin continuations")
    comparisons = [n for n in ast.walk(collect) if isinstance(n, ast.Call) and ast.unparse(n.func) == "frozen.compare_runs"]
    require(len(comparisons) == 1 and [ast.unparse(a) for a in comparisons[0].args] == ["clone", "twin"],
            "Unexpected continuation comparison arguments")
    return {"source_anchors": {
        f"{HARNESS}:state_record": functions["state_record"].lineno,
        f"{HARNESS}:Session.run": methods["run"].lineno,
        f"{HARNESS}:Session.authorize": methods["authorize"].lineno,
        f"{HARNESS}:compare_runs": functions["compare_runs"].lineno,
        f"{ADAPTER}:DSession": dsession.lineno,
        f"{ADAPTER}:collect_source": collect.lineno,
    }, "interpretation": "STATIC_AUDIT_OF_HASH_BOUND_SOURCE_NOT_GENERAL_PROGRAM_VERIFICATION"}


def proof_document(records, comparisons, source_hashes, provenance, static):
    """Pure validation of already saved metadata; outcome fields are ignored."""
    require(records.get("schema") == "mise.D.boundary.records.v1"
            and records.get("purpose") == "NON_STUDY_COMMISSIONING"
            and records.get("source_seed") == SOURCE_SEED, "Wrong non-study source identity")
    require(type(records.get("model_inference_calls")) is int and records["model_inference_calls"] == 0,
            "Saved collection did not attest zero model calls")
    require(records.get("environment_close_completed_before_publication") is True,
            "Source environment closure not recorded")
    rows = records.get("records", [])
    require(len(rows) == 4 and {(r.get("boundary"), r.get("assignment")) for r in rows}
            == {(b, a) for b in (3, 5) for a in ("sham", "disturbance")}, "All four assigned branches required")
    identities = [r.get("record_id") for r in rows]
    require(all(isinstance(rid, str) and rid and "/" not in rid and ".." not in rid for rid in identities)
            and len(set(identities)) == 4 and set(comparisons) == set(identities), "Comparison identities incomplete or unsafe")
    evidence = []
    for row in rows:
        require(row.get("source_seed") == SOURCE_SEED and row.get("generation_status") == "GENERATED",
                "Twin proof needs each generated source branch")
        comparison = comparisons[row["record_id"]]
        require(comparison.get("passed") is True and comparison.get("first_differences") == [],
                "Twin continuation comparison did not pass without differences")
        require(type(comparison.get("trace_length")) is int and comparison["trace_length"] > 0,
                "Empty or unrecorded continuation trace")
        for key in ("trace_sha256", "boundary_sha256"):
            value = comparison.get(key)
            require(isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef"),
                    "Invalid saved comparison digest")
        evidence.append({"record_id": row["record_id"], "boundary": row["boundary"], "assignment": row["assignment"],
                         "passed": True, "first_differences": [], "trace_length": comparison["trace_length"],
                         "trace_sha256": comparison["trace_sha256"], "boundary_sha256": comparison["boundary_sha256"]})
    return {"schema": "mise.D.trajectory-equivalence.v1", "purpose": "NON_STUDY_COMMISSIONING",
            "source_sha256": dict(source_hashes), "passed": True, "checks": dict.fromkeys(CHECKS, True),
            "source_seed": SOURCE_SEED, "branch_count": 4, "branch_comparisons": evidence,
            "provenance": provenance, "static_contract": static,
            "scope": "FOUR_NONSTUDY_TWIN_CONTINUATIONS_PLUS_STATIC_SCHEDULE_ONLY_NO_LATER_MODEL_CALLS",
            "global_determinism_established": False, "scientific_trajectories_tested": False,
            "task_outcomes_aggregated": False, "checkpoint_or_snapshot_loaded": False,
            "new_model_or_simulator_execution": False}


def prepare_proof(freeze):
    frozen_bytes = subprocess.check_output(["git", "show", f"{BASE}:{HARNESS}"], cwd=ROOT)
    require(repo_path(HARNESS).read_bytes() == frozen_bytes, "Historical harness changed from immutable baseline")
    static = static_contract(frozen_bytes.decode(), repo_path(ADAPTER).read_text())
    authority_path = repo_path(COLLECTION_AUTHORITY)
    authority = yaml.safe_load(authority_path.read_text())
    require(authority.get("purpose") == "NON_STUDY_COMMISSIONING"
            and authority.get("commissioning_authorized") is True, "Collection authority missing")
    require(all(authority.get(flag) is False for flag in set(FLAGS.values()) | {"execution_authorized"}),
            "Collection authority enabled scientific work")
    verify_hashes(authority.get("source_sha256"))
    require(all(freeze["source_sha256"].get(name) == value for name, value in authority["source_sha256"].items()),
            "Completed commissioning sources differ from final source freeze")
    records_path = SOURCE_DIRECTORY / "records.json"
    records = json.loads(records_path.read_text())
    require(records.get("protocol_sha256") == sha256(authority_path), "Source records bind another collection authority")
    comparisons, descriptors = {}, []
    for row in records.get("records", []):
        rid = row.get("record_id")
        require(isinstance(rid, str) and rid and "/" not in rid and ".." not in rid, "Unsafe comparison identity")
        path = SOURCE_DIRECTORY / "continuation_checks" / f"{rid}.json"
        comparisons[rid] = json.loads(path.read_text())
        descriptors.append(descriptor(path))
    require({p.name for p in (SOURCE_DIRECTORY / "continuation_checks").iterdir()} == {f"{rid}.json" for rid in comparisons},
            "Unexpected extra comparison files")
    provenance = {"collection_authority": descriptor(authority_path), "records": descriptor(records_path),
                  "comparison_artifacts": descriptors}
    return proof_document(records, comparisons, freeze["source_sha256"], provenance, static)


def inventory_document(root, namespace, output):
    """Hash only the isolated namespace; never deserialize binary payloads."""
    root, namespace, output = Path(root).resolve(), Path(namespace).resolve(), Path(output).resolve()
    require(namespace.is_relative_to(root) and namespace != root, "Inventory namespace must be narrow")
    entries = []
    for directory, children, files in os.walk(namespace, followlinks=False):
        directory = Path(directory)
        require(not any((directory / name).is_symlink() for name in children + files),
                "Symlink in commissioning inventory is not allowed")
        for name in sorted(files):
            path = directory / name
            if path.resolve() == output:
                continue
            require(path.is_file() and path.resolve().is_relative_to(namespace), "Inventory escaped commissioning namespace")
            before = path.stat()
            digest = sha256(path)
            after = path.stat()
            require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), "Payload changed during inventory")
            local = name.endswith(".pt") or name.endswith(".pkl.gz")
            entries.append({"path": str(path.relative_to(root)), "sha256": digest, "bytes": after.st_size,
                            "payload_scope": "NON_STUDY_COMMISSIONING",
                            "git_retention": "LOCAL_ONLY_HASH_BOUND" if local else "COMMITTED_SMALL_EVIDENCE"})
    entries.sort(key=lambda row: row["path"])
    require(entries, "Empty commissioning inventory")
    return {"schema": "mise.D.artifact-inventory.v1", "purpose": "NON_STUDY_COMMISSIONING", "artifacts": entries,
            "artifact_count": len(entries), "total_bytes": sum(r["bytes"] for r in entries),
            "binary_bytes": sum(r["bytes"] for r in entries if r["git_retention"] == "LOCAL_ONLY_HASH_BOUND"),
            "binary_artifact_count": sum(r["git_retention"] == "LOCAL_ONLY_HASH_BOUND" for r in entries),
            "offhost_backup": "NOT_VERIFIED",
            "git_retention_interpretation": "REQUIRED_RETENTION_CLASSIFICATION_NOT_ASSERTION_OF_CURRENT_GIT_STAGING",
            "scope": "HASH_AND_SIZE_ONLY_WITHOUT_LOADING_BINARY_PAYLOADS_OR_AGGREGATING_OUTCOMES",
            "excluded_inventory_output": str(output.relative_to(root)), "task_outcomes_aggregated": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("proof", "inventory"))
    parser.add_argument("--source-freeze", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    source_freeze, output = repo_path(args.source_freeze), repo_path(args.output)
    require(output.is_relative_to(COMMISSION_ROOT) and output != COMMISSION_ROOT,
            "Provenance output must use isolated commissioning namespace")
    require(not output.exists(), "Refusing to overwrite existing provenance")
    freeze = load_source_freeze(source_freeze)
    report = prepare_proof(freeze) if args.stage == "proof" else inventory_document(ROOT, COMMISSION_ROOT, output)
    report["source_freeze"] = descriptor(source_freeze)
    if args.stage == "inventory":
        report["source_sha256"] = freeze["source_sha256"]
    verify_hashes(freeze["source_sha256"])
    print(json.dumps(write_new(output, report), sort_keys=True))


if __name__ == "__main__":
    main()
