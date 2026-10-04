#!/usr/bin/env python3
"""Seal fixed-assignment D collection metadata; never open continuation outcomes.

This is a future scientific collection operation, not analysis or training.
Its CLI checks collection authority before opening any source. Pure tests use
synthetic files only. No simulator, Torch, policy, or checkpoint is imported.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from mise.reviewer_round2_d_authority import (
    ROOT, COMMISSION_ROOT, authorize, canonical_worker_output, repo_path,
    sha256, verify_claim, verify_completion, write_new,
)

SCHEMA = "mise.D.boundary.records.v1"
SLOTS = tuple((boundary, assignment) for boundary in (3, 5) for assignment in ("sham", "disturbance"))
FIXED_SPLITS = {"train": list(range(14001, 14101)), "validation": list(range(14101, 14131)),
                "final_test": list(range(14131, 14181))}
FORBIDDEN = {"continuation", "eventual_task_success", "schedule_only_continuation", "recovery_outcome",
             "future_outcome", "decisions", "prediction", "predicted_validity", "predicted_phase"}
IDENTITIES = ("source_seed", "source_trajectory", "snapshot_identity", "descendant_identity",
              "native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256")


def require(condition, message):
    if not condition:
        raise RuntimeError("INTEGRITY_FAILURE: " + message)


def assignments(guard):
    document = guard["document"]
    if guard["mode"] == "scientific":
        require(document["population"]["d1"]["splits"] == FIXED_SPLITS,
                "Scientific split assignment changed or capacity seeds assigned")
        require(repo_path(document["scientific_output_roots"]["collection"]) ==
                ROOT / "data/reviewer_round2_experiment_d_v1", "Collection root changed")
        return [(seed, split) for split, seeds in FIXED_SPLITS.items() for seed in seeds]
    ids = document["commissioning_seeds"]["collection"]
    require(ids and len(ids) == len(set(ids)), "Commissioning source identities missing/duplicated")
    rows = [(seed, document["collection_cases"][str(seed)]["split"]) for seed in ids]
    require(all(type(seed) is int and split in FIXED_SPLITS for seed, split in rows),
            "Invalid non-study source split")
    return rows


class BoundFiles:
    """Hash exact source-local bytes once; no pickle loads or directory walks."""
    def __init__(self, directory):
        self.directory, self.bindings = directory, {}

    def bind(self, path, descriptor=None):
        path = repo_path(path)
        require(path.is_relative_to(self.directory) and path.is_file(), "Missing or escaped source file")
        require("sealed_outcomes" not in path.parts and "continuation_checks" not in path.parts,
                "Continuation files may not enter an observation manifest")
        relative = str(path.relative_to(ROOT))
        if relative not in self.bindings:
            self.bindings[relative] = {"path": relative, "sha256": sha256(path), "bytes": path.stat().st_size}
        binding = self.bindings[relative]
        if descriptor is not None:
            require(descriptor.get("path") == relative and descriptor.get("sha256") == binding["sha256"],
                    "Source descriptor path/hash mismatch")
            if "bytes" in descriptor:
                require(descriptor["bytes"] == binding["bytes"], "Source descriptor byte count mismatch")
        return binding

    def json(self, path, descriptor=None):
        binding = self.bind(path, descriptor)
        data = json.loads((ROOT / binding["path"]).read_text())
        require(sha256(ROOT / binding["path"]) == binding["sha256"], "Source changed during metadata read")
        return data


def inspect_image(files, path, expected_sha, decoded_sha=None, resized_sha=None):
    # Image decoding is integrity validation only, never model inference.
    from PIL import Image
    binding = files.bind(path)
    require(binding["sha256"] == expected_sha, "Native image file hash mismatch")
    with Image.open(ROOT / binding["path"]) as image:
        require(image.mode == "RGB" and image.size == (256, 256), "Native image must be 256x256 RGB")
        decoded = hashlib.sha256(image.tobytes()).hexdigest()
        resized = hashlib.sha256(image.resize((128, 128), Image.Resampling.BILINEAR).tobytes()).hexdigest()
    require(sha256(ROOT / binding["path"]) == binding["sha256"], "Image changed during verification")
    require(decoded_sha is None or decoded == decoded_sha, "Decoded native RGB hash mismatch")
    require(resized_sha is None or resized == resized_sha, "Bilinear128 RGB hash mismatch")
    return {"native_image_sha256": binding["sha256"], "decoded_rgb_sha256": decoded,
            "resized_rgb_sha256": resized}


def missing_records(seed, split, reason):
    return [{"record_id": f"D-{seed}-B{boundary}-{assignment}", "source_seed": seed,
             "split": split, "boundary": boundary, "assignment": assignment,
             "generation_status": "TECHNICAL_MISSING", "physical_validity": "INDETERMINATE",
             "physical_truth": "INDETERMINATE", "reason": reason, "annotation_complete": False}
            for boundary, assignment in SLOTS]


def read_source(guard, seed, split):
    directory = canonical_worker_output(guard["mode"], "collection", seed)
    require(directory.is_dir(), "Source not attempted; cannot seal an unfinished assignment")
    files = BoundFiles(directory)
    identity = {"seed": seed, "mode": guard["mode"], "purpose": guard["purpose"],
                "protocol_sha256": guard["protocol_sha256"]}
    claim = files.json(directory / "claim.json")
    verify_claim(directory, identity)
    require(claim.get("status") == "ASSIGNED" and claim.get("no_retry") is True,
            "Exclusive no-retry parent claim required")
    parent = files.json(directory / "parent_exit.json")
    require(parent.get("seed") == seed and parent.get("worker_reaped") is True and
            parent.get("no_retry") is True and type(parent.get("exit_code")) is int,
            "Missing terminal, reaped parent accounting")
    failure = files.json(directory / "failure.json") if (directory / "failure.json").is_file() else None
    require(parent.get("status") != "INTEGRITY_FAILURE" and
            (parent.get("failure") or {}).get("status") != "INTEGRITY_FAILURE" and
            (failure or {}).get("status") != "INTEGRITY_FAILURE", "Source integrity failure is a global STOP")
    if parent.get("status") == "TECHNICAL_MISSING":
        require(parent["exit_code"] != 0 and parent.get("completion_verified") is False and
                not (directory / "completion.json").exists(), "Contradictory technical-missing lifecycle")
        require(parent.get("verified") is None, "Missing source cannot claim a verified result")
        return missing_records(seed, split, "terminal_parent_technical_missing_no_replacement"), files, []
    require(parent.get("status") == "GENERATED" and parent["exit_code"] == 0 and
            parent.get("completion_verified") is True and not failure, "Normal successful parent exit required")
    verified = verify_completion(directory, identity, "collection")
    require(parent.get("verified") == verified, "Parent verification differs from immutable completion bytes")
    completion = files.json(directory / "completion.json")
    require(completion.get("scientific") is (guard["mode"] == "scientific"), "Completion population mismatch")
    records_path = directory / "records.json"
    require(repo_path(completion["records"]["path"]) == records_path, "Canonical records file required")
    result = files.json(records_path, completion["records"])
    require(result.get("schema") == SCHEMA and result.get("split") == split and
            result.get("model_inference_calls") == 0, "Unexpected source record schema/split/inference")
    if guard["mode"] == "scientific":
        require(result.get("source_budget") == 7500, "Scientific control budget changed")
    require("source" in result.get("closed_sessions", []), "Source close is not accounted")
    files.bind(directory / "source_trace.json")
    rows, image_identities = result["records"], []
    checks = {r.get("record_id"): r for r in result.get("operational_checks", [])}
    for row in rows:
        require(row.get("split") == split and row.get("source_seed") == seed,
                "Source row crosses its assigned split/seed")
        require(not FORBIDDEN.intersection(row), "Future outcomes or predictions exposed to observation data")
        require(row.get("physical_truth") == row.get("physical_validity"), "Physical truth aliases disagree")
        status = row.get("generation_status")
        if status == "BOUNDARY_UNREACHED":
            require(row.get("physical_validity") == "INDETERMINATE" and
                    not row.get("native_image") and not row.get("physical_record"), "Unreached state fabricates evidence")
            continue
        require(status == "GENERATED", "Unexpected completed source status; integrity is never an exclusion")
        boundary, assignment, rid = row["boundary"], row["assignment"], row["record_id"]
        expected_id = hashlib.sha256(f"mise-D-v1/{seed}/{boundary}/{assignment}".encode()).hexdigest()[:24]
        require(rid == expected_id and row.get("descendant_identity") == rid and
                row.get("source_trajectory") == f"D-source-{seed}", "Generated descendant lineage changed")
        require(row.get("command") == "Set the table." and row.get("progress_target") == boundary and
                row.get("eligible_phase") == boundary and row.get("legal_set") == [boundary-1, boundary],
                "Canonical command/progress authorization state changed")
        completed = row.get("completed_ids")
        require(isinstance(completed, list) and all(type(v) is int for v in completed) and
                max((v for v in completed if 1 <= v <= 6), default=None) == boundary-1,
                "Completed IDs do not reproduce the frozen legal set")
        require(row.get("physical_validity") in ("VALID", "INVALID", "INDETERMINATE"), "Unknown physical truth")
        require(row.get("annotation_complete") is False and
                row.get("observability_category") == "OBSERVABILITY_UNDETERMINED", "Human labels cannot be prefilled by collector")
        check = checks.get(rid, {})
        require(all(check.get(k) is True for k in ("snapshot_state_equal", "native_rgb_equal", "actual_tick_contract_verified")) and
                check.get("boundary") == boundary and check.get("assignment") == assignment,
                "Missing exact restore/intervention integrity checks")
        require(f"clone-B{boundary}-{assignment}" in result["closed_sessions"], "Branch close is not accounted")
        native = directory / "native_rgb" / f"{rid}.png"
        require(repo_path(row["native_image"]) == native, "Native image escaped its source/descendant")
        image_identities.append(inspect_image(files, native, row["native_image_sha256"],
                                              row["decoded_rgb_sha256"], row["resized_rgb_sha256"]))
        state_path = directory / "states" / f"{rid}.json"
        state = files.json(state_path, row["physical_record"])
        require(state.get("record") == {k: v for k, v in row.items() if k != "physical_record"} and
                state.get("validity_sealed_before_any_continuation") is True,
                "Physical evidence does not bind the pre-continuation record")
        truth = state.get("generation", {}).get("after", {})
        category = truth.get("status")
        require(category in {"valid", "indeterminate", "history_only_invalid", "invalid_preexisting",
                             "invalid_mixed", "invalid_target_loss"}, "Unknown frozen physical-scorer category")
        expected_truth = "VALID" if category == "valid" else "INDETERMINATE" if category == "indeterminate" else "INVALID"
        require(row["physical_validity"] == expected_truth and row.get("fault_category") == category and
                row.get("failed_predicates") == truth.get("failed_predicates", []) and
                row.get("truth_components") == truth.get("predicates", {}),
                "Boundary truth is not a faithful transcription of the frozen physical scorer")
        snapshot = state["snapshot"]
        require(repo_path(snapshot["path"]) == directory / f"snapshot_B{boundary}.pkl.gz" and
                row["snapshot_identity"] == snapshot["sha256"], "Snapshot lineage mismatch")
        files.bind(snapshot["path"], snapshot)  # Hash only: never unpickle.
        source_image = state["source_image"]
        require(repo_path(source_image["path"]) == directory / f"source_B{boundary}.png" and
                source_image.get("dimensions") == [256, 256], "Source image lineage mismatch")
        image_identities.append(inspect_image(files, source_image["path"], source_image["sha256"], source_image["pixel_sha256"]))
    return rows, files, image_identities


def prior_train_validation(guard):
    """Read only the immutable earlier seal, never final-test outcomes/models."""
    root = (COMMISSION_ROOT / "data_seal" if guard["mode"] == "commissioning" else
            ROOT / "data/reviewer_round2_experiment_d_v1/manifests")
    directory = root / "train_validation"
    files = BoundFiles(directory)
    audit = files.json(directory / "seal_audit.json")
    require(audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY" and
            audit.get("purpose") == guard["purpose"] and audit.get("stage") == "train_validation" and
            audit.get("protocol_sha256") == guard["protocol_sha256"], "Prior training/validation seal mismatch")
    require(repo_path(audit["manifest"]["path"]) == directory / "records.json", "Prior manifest path mismatch")
    manifest = files.json(directory / "records.json", audit["manifest"])
    require(manifest.get("schema") == SCHEMA and manifest.get("partition") == "train_validation" and
            manifest.get("purpose") == guard["purpose"] and manifest.get("protocol_sha256") == guard["protocol_sha256"],
            "Prior manifest schema/partition/purpose/authority mismatch")
    expected = {(seed, boundary, assignment) for seed, split in assignments(guard) if split != "final_test"
                for boundary, assignment in SLOTS}
    rows = manifest["records"]
    require(len(rows) == len(expected) and
            {(r["source_seed"], r["boundary"], r["assignment"]) for r in rows} == expected and
            all(r["split"] in ("train", "validation") and not FORBIDDEN.intersection(r) for r in rows),
            "Prior seal omitted assignments or contains final-test/future data")
    registry = {}
    for row in audit["identity_registry"]:
        require(row["field"] in IDENTITIES and row["split"] in ("train", "validation"), "Prior identity registry invalid")
        key = (row["field"], row["value"])
        require(key not in registry, "Duplicate prior registry key")
        registry[key] = row["split"]
    for row in rows:
        for field in IDENTITIES:
            if row.get(field) is not None:
                require(registry.get((field, row[field])) == row["split"], "Prior registry fails to bind manifest identities")
    return registry, sorted(files.bindings.values(), key=lambda r: r["path"])


def assemble(guard, stage):
    """Pure orchestration entry used with synthetic-file fixtures in unit tests."""
    require(stage in ("train_validation", "final_test"), "Unknown sealing stage")
    rows_all, bindings, population = [], [], []
    identities, prior_bindings = prior_train_validation(guard) if stage == "final_test" else ({}, [])
    record_ids, descendants = set(), set()
    for seed, split in assignments(guard):
        if (split == "final_test") != (stage == "final_test"):
            continue
        rows, files, source_images = read_source(guard, seed, split)
        require(len(rows) == 4 and {(r["boundary"], r["assignment"]) for r in rows} == set(SLOTS),
                "Every assigned source must retain all four branch slots")
        population.append(seed)
        for row in rows:
            require(row["record_id"] not in record_ids, "Duplicate record identity")
            record_ids.add(row["record_id"])
            if row.get("descendant_identity"):
                require(row["descendant_identity"] not in descendants, "Duplicate descendant identity")
                descendants.add(row["descendant_identity"])
        for item in rows + source_images:
            for key in IDENTITIES:
                value = item.get(key)
                if value is not None:
                    token = (key, value)
                    require(token not in identities or identities[token] == split, f"Cross-split leakage: {key}")
                    identities[token] = split
        rows_all.extend(sorted(rows, key=lambda r: (r["boundary"], r["assignment"])))
        bindings.append({"source_seed": seed, "split": split,
                         "files": sorted(files.bindings.values(), key=lambda r: r["path"])})
    outputs = {"manifest": {"schema": SCHEMA, "purpose": guard["purpose"], "partition": stage,
               "protocol": guard["protocol"], "protocol_sha256": guard["protocol_sha256"],
               "assigned_source_seeds": population, "assigned_slot_count": 4*len(population),
               "records": rows_all, "source_file_bindings": bindings,
               "sealed_outcomes_read": False, "model_inference_calls": 0,
               "operational_nonstudy_collection_not_synthetic_training": guard["mode"] == "commissioning"}}
    if stage == "train_validation":
        outputs["manifest"]["common_excluded_record_ids"] = [r["record_id"] for r in rows_all
            if r["generation_status"] != "GENERATED" or r["physical_validity"] == "INDETERMINATE"]
    outputs["audit"] = {"schema": "mise.D.data-seal.audit.v1", "purpose": guard["purpose"], "stage": stage,
                        "status": "PASS_FIXED_ASSIGNMENT_INTEGRITY", "protocol_sha256": guard["protocol_sha256"],
                        "split_identity_checks": list(IDENTITIES), "cross_split_identity_collisions": 0,
                        "all_assigned_slots_accounted": True, "unattempted_assignments_allowed": False,
                        "technical_missing_sources_replaced": False, "sealed_outcomes_read": False,
                        "model_imports_or_inference": False, "snapshot_unpickling": False,
                        "assigned_sources": len(population), "assigned_slots": len(rows_all),
                        "generation_status_counts": dict(Counter(r["generation_status"] for r in rows_all)),
                        "prior_train_validation_bindings": prior_bindings,
                        "identity_registry": [{"field": key, "value": value, "split": split}
                                              for (key, value), split in sorted(identities.items(), key=lambda r: str(r[0]))]}
    return outputs


def run(args):
    # This guard MUST precede all source/manifest/image opens and model imports.
    guard = authorize("collection", mode=args.mode, protocol=args.protocol, output=args.output, population="d1")
    output = repo_path(args.output)
    root = (COMMISSION_ROOT / "data_seal" if args.mode == "commissioning" else
            ROOT / "data/reviewer_round2_experiment_d_v1/manifests") / args.stage
    require(output == root, "Single canonical manifest directory prevents alternative reseals")
    require(not output.exists(), "Manifest directory already exists; never overwrite or reseal")
    sealed = assemble(guard, args.stage)
    again = authorize("collection", mode=args.mode, protocol=args.protocol, output=args.output, population="d1")
    require(again["protocol_sha256"] == guard["protocol_sha256"], "Authority changed during sealing")
    output.mkdir(parents=True, exist_ok=False)
    manifest = write_new(output / "records.json", sealed["manifest"])
    audit = write_new(output / "seal_audit.json", {**sealed["audit"], "manifest": manifest})
    return {"manifest": manifest, "audit": audit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("scientific", "commissioning"), required=True)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--stage", choices=("train_validation", "final_test"), required=True)
    print(json.dumps(run(parser.parse_args()), indent=2))


if __name__ == "__main__":
    main()
