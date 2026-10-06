#!/usr/bin/env python3
"""Append-only final-test accounting/retention, or reviewed final verification.

No collection, model access, raw-outcome parsing, success aggregation, or effect
estimation is implemented here. --accounting requires the real, live-authorized
50-source final DATA_SEAL. Export is deliberately not a prerequisite for that
metadata step. --verify/--publish delegate to the additive execution runtime.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil

from mise import reviewer_round2_d_stage1_authority as authority
from mise import reviewer_round2_d_stage1_final_provenance as reviewed
from mise import reviewer_round2_d_stage1_final_test_replay as replay
from mise import reviewer_round2_d_stage1_ledger as ledger

ROOT = ledger.ROOT
INVENTORY_PATH = "artifacts/research/reviewer_round2_experiment_d_stage1_final_test_retention_inventory_v1.json"
INVENTORY_SCHEMA = "mise.D.stage1.final-test-retention-inventory.v1"
SUPPLEMENTAL = ("started.json", "stdout.log", "stderr.log")
SOURCE_METADATA = ("claim.json", "started.json", "completion.json", "parent_exit.json", "records.json")
VALIDITIES = ("VALID", "INVALID", "INDETERMINATE")


def require(condition, message):
    if not condition:
        raise PermissionError("FINAL_TEST_ARCHIVAL_REJECTED: " + message)


def require_accounting_ready(state):
    """Pure completeness barrier; never grants execution permission."""
    require(state.get("active") is None and state.get("stopped") is False,
            "Active/failed assignment requires author review")
    population = state.get("final_test", {})
    require(set(population) == set(reviewed.FINAL_SEEDS), "Exactly 50 assigned final sources are required")
    require(all(row.get("status") == "GENERATED" for row in population.values()),
            "Final sources must have ordinary GENERATED terminals; no recovery/missing replacement")
    order = [row.get("seed") for row in state.get("claims", {}).values()
             if row.get("operation") == "D1_FINAL_TEST_COLLECTION"]
    require(order == list(reviewed.FINAL_SEEDS), "Source order, uniqueness or exact assigned range differs")
    require({"manifest", "audit", "stage1_validation", "outcome_seal"} <= set(state.get("final_seal") or {}),
            "Completed separate final DATA_SEAL required")
    require((state.get("registry_remote") or {}).get("sequence") == 472 and
            (state.get("registry_remote") or {}).get("remote_verification_commit") == reviewed.REGISTRY_FREEZE,
            "Registry was not frozen at the accepted event 472")
    require(state.get("final_test_replay", {}).get("checkpoint_payload_opens") == 0,
            "Checkpoint-free replay witness is absent")


def build_accounting(state, sources, observation, outcome_seal, forbidden, *, synthetic):
    """Pure counts from supplied metadata; no raw continuation outcomes accepted.

    synthetic=True labels test output, not a route to publish live metadata.
    Boundary validity totals cover GENERATED branches; unreached slots are
    counted separately, including their frozen INDETERMINATE placeholder.
    """
    require(type(synthetic) is bool, "Explicit pure-test/production purpose required")
    require_accounting_ready(state)
    require([source.get("seed") for source in sources] == list(reviewed.FINAL_SEEDS),
            "Source metadata population differs")
    specs = state["final_seal"]
    manifest, audit, stage1 = (observation[key] for key in ("manifest", "audit", "stage1_validation"))
    for document in observation.values():
        reviewed._no_outcomes(document)
    require(manifest.get("purpose") == "SCIENTIFIC" and manifest.get("partition") == "final_test" and
            manifest.get("protocol_sha256") == reviewed.AUTHORITY_SHA and
            manifest.get("assigned_source_seeds") == list(reviewed.FINAL_SEEDS) and
            manifest.get("assigned_slot_count") == 200 and manifest.get("sealed_outcomes_read") is False and
            manifest.get("model_inference_calls") == 0, "Observation seal identity/isolation differs")
    require(audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY" and
            audit.get("manifest") == specs["manifest"] and audit.get("all_assigned_slots_accounted") is True and
            audit.get("cross_split_identity_collisions") == 0 and audit.get("sealed_outcomes_read") is False and
            audit.get("model_imports_or_inference") is False, "Observation audit is incomplete")
    require(stage1.get("status") == "PASS" and stage1.get("stage") == "final_test" and
            stage1.get("manifest") == specs["manifest"] and stage1.get("observation_audit") == specs["audit"] and
            stage1.get("assigned_sources") == 50 and stage1.get("assigned_slots") == 200 and
            stage1.get("cross_source_identity_collisions") == stage1.get("cross_split_identity_collisions") == 0 and
            stage1.get("continuation_outcomes_read") is False and stage1.get("models_or_simulators_loaded") is False,
            "Final population/leakage audit is incomplete")
    require(outcome_seal.get("schema") == "mise.D.stage1.continuation-outcome-seal.v1" and
            outcome_seal.get("status") == "PASS" and outcome_seal.get("protocol_sha256") == reviewed.AUTHORITY_SHA and
            outcome_seal.get("authority_sha256") == reviewed.AUTHORITY_SHA and
            outcome_seal.get("observation_manifest") == specs["manifest"] and
            all(outcome_seal.get(key) is False for key in ("observation_inputs_relabelled", "for_annotators",
                "model_predictions_consumed", "scientific_effect_analysis", "new_continuations_executed")),
            "Separate outcome seal identity/isolation differs")
    require(forbidden.get("counts") == dict.fromkeys(reviewed.FORBIDDEN_COUNTERS, 0) and
            forbidden.get("artifacts") == [] and forbidden.get("manuscript_changes") == [],
            "Forbidden scientific work or manuscript changes found")
    rows = []
    for source in sources:
        seed = source["seed"]
        for key in ("outer", "inner_parent"):
            terminal = source[key]
            require(terminal.get("seed") == seed and terminal.get("status") == "GENERATED" and
                    terminal.get("exit_code") == 0 and terminal.get("worker_reaped") is True and
                    terminal.get("no_retry") is True, "Missing ordinary exit/reap/no-retry evidence")
        require(source["inner_parent"].get("completion_verified") is True and
                source["completion"].get("seed") == seed and source["completion"].get("status") == "COMPLETE" and
                source["completion"].get("environment_closed") is True, "Inner completion/close evidence missing")
        records = source["records"]
        require(records.get("source_seed") == seed and records.get("split") == "final_test" and
                records.get("source_budget") == 7500 and records.get("model_inference_calls") == 0 and
                records.get("learned_gate_calls", 0) == 0 and
                records.get("environment_close_completed_before_publication") is True,
                "Source scientific identity/budget/closure/model-blind declarations differ")
        current = records.get("records", [])
        require(len(current) == 4 and {(r.get("boundary"), r.get("assignment")) for r in current} == reviewed.SLOTS,
                "Exactly four frozen branch slots per source required")
        for row in current:
            require(row.get("source_seed") == seed and row.get("split") == "final_test" and
                    row.get("generation_status") in ("GENERATED", "BOUNDARY_UNREACHED") and
                    row.get("physical_validity") in VALIDITIES and
                    row.get("physical_truth") == row["physical_validity"], "Branch identity/status/physical truth differs")
            require(row["generation_status"] != "BOUNDARY_UNREACHED" or row["physical_validity"] == "INDETERMINATE",
                    "Unreached branch has a fabricated physical label")
        rows.extend(current)
    ids = [row.get("record_id") for row in rows]
    require(len(ids) == 200 and len(set(ids)) == 200 and all(isinstance(rid, str) and rid for rid in ids),
            "Duplicate or missing fixed branch identity")
    sealed_rows = manifest.get("records", [])
    require(len(sealed_rows) == 200 and {r["record_id"]: r for r in sealed_rows} == {r["record_id"]: r for r in rows},
            "Observation seal differs from source metadata")
    generated = {row["record_id"]: row for row in rows if row["generation_status"] == "GENERATED"}
    continuations = outcome_seal.get("records", [])
    outcome_ids = [row.get("record_id") for row in continuations]
    require(len(outcome_ids) == len(set(outcome_ids)) == len(generated) == outcome_seal.get("generated_branch_count") and
            set(outcome_ids) == set(generated), "Missing, extra or duplicate continuation binding")
    for item in continuations:
        row = generated[item["record_id"]]
        require(set(item) == {"record_id", "source_seed", "boundary", "assignment", "outcome", "trace"} and
                all(item.get(key) == row[key] for key in ("source_seed", "boundary", "assignment")),
                "Outcome seal must expose identity/descriptors only, not raw outcomes")
        stem = f"{reviewed.seals.DATA_ROOT}/sources/source_{row['source_seed']}/sealed_outcomes/{row['record_id']}"
        require(item["outcome"].get("path") == stem + ".json" and item["trace"].get("path") == stem + "_trace.json",
                "Continuation binding escaped its source/branch")
    boundaries = {}
    for boundary in (3, 5):
        population = [row for row in rows if row["boundary"] == boundary]
        reached = [row for row in population if row["generation_status"] == "GENERATED"]
        for seed in reviewed.FINAL_SEEDS:
            require(len({row["generation_status"] for row in population if row["source_seed"] == seed}) == 1,
                    "Sham/disturbance boundary reachability differs within a source")
        truth = Counter(row["physical_validity"] for row in reached)
        all_truth = Counter(row["physical_validity"] for row in population)
        boundaries[f"B{boundary}"] = {
            "assigned_source_count": 50, "assigned_slot_count": 100,
            "reached_sources": len({row["source_seed"] for row in reached}),
            "sham_generated": sum(row["assignment"] == "sham" for row in reached),
            "disturbance_generated": sum(row["assignment"] == "disturbance" for row in reached),
            "boundary_unreached_slots": len(population) - len(reached),
            "generated_physical_validity_counts": {key: truth[key] for key in VALIDITIES},
            "all_assigned_slot_physical_validity_counts": {key: all_truth[key] for key in VALIDITIES},
            "validity_denominator": "GENERATED branches only; unreached INDETERMINATE placeholders reported separately"}
    return {"schema": reviewed.ACCOUNTING_SCHEMA, "status": "PASS",
        "purpose": "SYNTHETIC_METADATA_ONLY" if synthetic else "SCIENTIFIC",
        "assigned_source_seeds": list(reviewed.FINAL_SEEDS), "assigned_source_count": len(sources),
        "assigned_slot_count": len(rows), "ordinary_terminal_count": len(sources),
        "recovered_accounting_count": 0, "technical_missing_count": 0, "integrity_failure_count": 0,
        "unattempted_count": 0, "active_assignment": None, "generated_branch_count": len(generated),
        "continuation_count": len(continuations), "duplicate_continuations": len(outcome_ids) - len(set(outcome_ids)),
        "learned_gate_calls": 0, "model_inference_calls": sum(s["records"]["model_inference_calls"] for s in sources),
        "checkpoint_payload_opens": state["final_test_replay"]["checkpoint_payload_opens"], "model_initializations": 0,
        "boundaries": boundaries, "forbidden_counts": forbidden["counts"], "scientific_effect_analysis": False,
        "raw_continuation_outcomes_parsed": False, "success_aggregation_performed": False,
        "verification_scope": "Replayed ordinary lifecycle, frozen schedule-only code, source zero-inference declarations and negative artifact/manuscript checks; not independent process telemetry. Raw outcome identities/descriptors only; no success/effect aggregation.",
        "seal_bindings": specs, "ledger_event_count": state["events"], "ledger_last_sha256": state["last_sha256"],
        "source_outer_terminal_bindings": [state["final_test"][seed]["parent_exit"] for seed in reviewed.FINAL_SEEDS]}


def _source_file_name(path):
    """Closed payload-name scope, independent of any user-supplied descriptor."""
    relative = Path(path)
    names = {*SOURCE_METADATA, *SUPPLEMENTAL, "source_trace.json", "source_B3.png", "source_B5.png",
             "snapshot_B3.pkl.gz", "snapshot_B5.pkl.gz"}
    return relative.as_posix() in names or bool(re.fullmatch(
        r"(?:native_rgb/[0-9a-f]{24}\.png|states/[0-9a-f]{24}\.json|sealed_outcomes/[0-9a-f]{24}(?:_trace)?\.json)", relative.as_posix()))


def build_retention_inventory(manifest, outcome_seal, seal_specs, *, root):
    """Reuse seal hashes, stat-check exact files, hash only three tiny log files.

    Large images/snapshots/raw outcomes are not opened here. The separately
    reviewed full final verifier rehashes them. This inventory makes no fresh
    same-size-payload-integrity claim beyond the accepted frozen seals.
    """
    root = Path(root).resolve()
    entries = manifest.get("source_file_bindings", [])
    require([row.get("source_seed") for row in entries] == list(reviewed.FINAL_SEEDS),
            "Retention manifest source population differs")
    bound = [item for row in entries for item in row["files"]]
    require(all("sealed_outcomes" not in Path(item["path"]).parts for item in bound),
            "Observation payload inventory includes outcomes")
    outcomes = [row[key] for row in outcome_seal["records"] for key in ("outcome", "trace")]
    index = {}
    for item in bound + outcomes:
        require(set(item) >= {"path", "sha256", "bytes"} and type(item["bytes"]) is int and item["bytes"] >= 0 and
                bool(re.fullmatch(r"[0-9a-f]{64}", item["sha256"])), "Malformed retained descriptor")
        require(item["path"] not in index, "Duplicate retained file binding")
        path = ledger.path_in_root(item["path"], root)
        parent = root / reviewed.seals.DATA_ROOT / "sources"
        relative = path.relative_to(parent) if path.is_relative_to(parent) else Path("OUTSIDE")
        require(len(relative.parts) >= 2 and relative.parts[0] in {f"source_{s}" for s in reviewed.FINAL_SEEDS} and
                _source_file_name(Path(*relative.parts[1:])), "Unexpected/non-final/model payload name")
        require(path.is_file() and path.stat().st_size == item["bytes"], "Retained file missing or size changed")
        index[item["path"]] = item
    supplemental = []
    for seed in reviewed.FINAL_SEEDS:
        directory = root / reviewed.seals.DATA_ROOT / "sources" / f"source_{seed}"
        for name in SUPPLEMENTAL:
            path = directory / name
            require(path.as_posix() not in index and path.relative_to(root).as_posix() not in index,
                    "Supplemental lifecycle file already bound unexpectedly")
            item = ledger.descriptor(path, root=root)
            supplemental.append(item); index[item["path"]] = item
        actual = set()
        for path in directory.rglob("*"):
            ledger.path_in_root(path, root)  # Deny symlink directories/files before stat.
            if path.is_file(): actual.add(path.relative_to(root).as_posix())
        expected = {name for name in index if name.startswith(directory.relative_to(root).as_posix() + "/")}
        require(actual == expected, "Exact retained source file population differs")
    return {"schema": INVENTORY_SCHEMA, "status": "PASS_COMPLETE_LOCAL_PAYLOAD_BINDINGS",
        "source_manifest": seal_specs["manifest"], "outcome_seal": seal_specs["outcome_seal"],
        "source_count": len(entries), "manifest_bound_file_count": len(bound), "outcome_bound_file_count": len(outcomes),
        "supplemental_file_count": len(supplemental), "file_count": len(index),
        "total_bytes": sum(item["bytes"] for item in index.values()),
        "snapshot_bytes": sum(item["bytes"] for name, item in index.items() if name.endswith(".pkl.gz")),
        "raw_continuation_bytes": sum(item["bytes"] for item in outcomes),
        "manifest_binding_location": "source_manifest.source_file_bindings[*].files",
        "outcome_binding_location": "outcome_seal.records[*].outcome/trace",
        "additional_lifecycle_log_bindings": supplemental,
        "inventory_method": "Reuse accepted separate seal hashes; check exact final-source file population and sizes. Fresh hashes cover supplemental started/stdout/stderr only. No raw outcomes parsed, snapshots deserialized or large scientific payloads reopened by this helper.",
        "canonical_retrieval_root": reviewed.seals.DATA_ROOT + "/sources",
        "byte_scope": "All newly retained source_14131..source_14180 files, including source metadata; excludes annotation copies and outer-ledger metadata",
        "free_disk_bytes_at_inventory": shutil.disk_usage(root).free,
        "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED", "large_payloads_remain_local": True,
        "no_deletion_or_regeneration": True, "raw_continuation_outcomes_parsed": False,
        "scientific_effect_analysis": False}


def metadata_commit_paths(state):
    """Explicit candidate paths only. Never stages, opens, or exposes private map."""
    paths = [reviewed.ACCOUNTING_PATH, INVENTORY_PATH]
    paths += [f"{authority.LEDGER}/{i:06d}.json" for i in range(473, state["events"] + 1)]
    for seed in reviewed.FINAL_SEEDS:
        paths += [f"{reviewed.seals.DATA_ROOT}/sources/source_{seed}/{name}" for name in SOURCE_METADATA]
    for claim in state["claims"].values():
        if claim["operation"] not in {"D1_FINAL_TEST_COLLECTION", "DATA_SEAL", "BLIND_ANNOTATION_EXPORT"}: continue
        directory = f"{authority.LEDGER}/assignments/{claim['assignment_id']}"
        paths += [directory + "/" + name for name in ("candidate_terminal.json", "parent_exit.json", "stdout.log", "stderr.log")]
        if claim["operation"] != "D1_FINAL_TEST_COLLECTION": paths.append(directory + "/result.json")
        if claim["operation"] == "DATA_SEAL": paths.append(directory + "/outcome_acceptance.json")
    paths += [item["path"] for item in state["final_seal"].values()]
    if state.get("export"):
        paths.append(state["export"]["export_provenance"]["path"])
        for annotator in ("annotator_1", "annotator_2"):
            paths += [f"{reviewed.seals.DATA_ROOT}/annotations/public/{annotator}/{name}"
                      for name in ("manifest.json", "annotation-template.json", "rubric.json")]
    require(not any("private-map" in name or name.endswith((".png", ".pkl.gz")) for name in paths),
            "Private map/scientific image/snapshot entered metadata staging candidates")
    return sorted(set(paths))


def archive_accounting(*, root=ROOT):
    root = Path(root).resolve()
    require(root == ROOT.resolve(), "Synthetic roots cannot publish live accounting")
    from mise.reviewer_round2_d_stage1_final_test_execution_runtime import verify_execution_inputs, install_execution_isolation
    verify_execution_inputs(root=root)
    install_execution_isolation()
    state = replay.load_state(root / authority.LEDGER, reviewed.AUTHORITY_SHA, reviewed.AUTHORITY_SHA,
        root=root, review_protocol_sha256=authority.REVIEW_SHA256, verify_remote=True)
    require_accounting_ready(state)  # Before any final scientific metadata read.
    require(not (root / reviewed.ACCOUNTING_PATH).exists() and not (root / INVENTORY_PATH).exists(),
            "Accounting/inventory publication is immutable and once-only")
    observation = {key: reviewed._json(state["final_seal"][key], root)
                   for key in ("manifest", "audit", "stage1_validation")}
    outcome_seal = reviewed._json(state["final_seal"]["outcome_seal"], root)
    sources = []
    for seed in reviewed.FINAL_SEEDS:
        outer = reviewed._json(state["final_test"][seed]["parent_exit"], root)
        evidence = outer["evidence"]
        sources.append({"seed": seed, "outer": outer, "records": reviewed._json(evidence["records"], root),
            "inner_parent": reviewed._json(evidence["worker_parent_exit"], root),
            "completion": reviewed._json(evidence["completion"], root)})
    accounting = build_accounting(state, sources, observation, outcome_seal, reviewed._scan_forbidden(root), synthetic=False)
    inventory = build_retention_inventory(observation["manifest"], outcome_seal, state["final_seal"], root=root)
    # Validate everything before either exclusive append-only publication.
    paths = metadata_commit_paths(state)
    inventory_spec = ledger.write_new(root / INVENTORY_PATH, inventory, root=root)
    accounting["retention_inventory"] = inventory_spec
    accounting_spec = ledger.write_new(root / reviewed.ACCOUNTING_PATH, accounting, root=root)
    return {"status": "PASS_FINAL_TEST_ACCOUNTING_ARCHIVED", "accounting": accounting_spec,
        "retention_inventory": inventory_spec, "metadata_commit_candidates": paths,
        "private_mapping_content_disclosed": False, "no_new_ledger_event": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--accounting", action="store_true")
    actions.add_argument("--verify", action="store_true")
    actions.add_argument("--publish", action="store_true")
    args = parser.parse_args(argv)
    if args.accounting:
        result = archive_accounting()
    else:
        from mise.reviewer_round2_d_stage1_final_test_execution_runtime import verify_final_state
        report = verify_final_state(publish=args.publish)
        result = {key: report[key] for key in ("status", "checks", "assigned_sources", "continuation_count",
                  "repository_head", "remote_head", "exact_remote_bytes_verified")}
        result["proof_path"] = reviewed.PROOF_PATH if args.publish else None
    print(json.dumps(result, sort_keys=True))
    return result


if __name__ == "__main__":
    main()
