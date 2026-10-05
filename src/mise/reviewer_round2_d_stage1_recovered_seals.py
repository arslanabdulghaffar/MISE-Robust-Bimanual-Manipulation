"""Recovery-aware metadata sealing around unchanged frozen scientific checks.

Only train/validation sealing is exposed. The source reader, image verifier,
common mask and class-support validators remain the frozen implementations.
The additional fields disclose outer assignment accounting; they never change
scientific rows or pretend that source 14128 has an ordinary outer terminal.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import json
from pathlib import Path

from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from mise import reviewer_round2_d_stage1_ledger as ledger
from mise import reviewer_round2_d_stage1_seals as frozen

ROOT = ledger.ROOT
DESTINATION = frozen.DATA_ROOT + "/manifests/train_validation"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
SEEDS = tuple(range(14001, 14131))


def require(value, message):
    if not value:
        raise PermissionError("RECOVERED_SEAL_REJECTED: " + message)


def accounting_disclosure(state):
    """Pure disclosure from an already authenticated recovery-aware state."""
    require(not state.get("stopped"), "A stopped assignment cannot be sealed")
    require(not state.get("fits") and not state.get("final_test"), "Training or final-test access occurred")
    require(not any(state.get(k) for k in ("tv_seal", "tv_remote", "registry", "registry_remote", "final_seal", "export")),
            "No reseal or later-stage state is accepted")
    require(recovery.terminal_population(state, "train") and recovery.terminal_population(state, "validation"),
            "Exactly 100 train and 30 validation assignments must be accounted")
    active = state.get("active")
    require(active is None or (active.get("assignment_id") == "train_validation_seal" and
            active.get("operation") == "TRAIN_VALIDATION_SEAL"), "A source assignment is still active")
    overlay = state.get("accounting_recovery", {})
    adoption = overlay.get("descriptor", {})
    event = overlay.get("event", {})
    require(adoption.get("path") == recovery.ADOPTION and adoption.get("sha256") == ADOPTION_SHA,
            "The exact accepted adoption overlay is required")
    amendment = event.get("amendment", {})
    require(amendment.get("path") == recovery.AMENDMENT and amendment.get("sha256") == AMENDMENT_SHA,
            "The exact accepted recovery amendment is required")
    expected_claims = {f"source_{seed}" for seed in SEEDS}
    source_claims = {name for name in state.get("claims", {}) if name.startswith("source_")}
    require(source_claims == expected_claims, "Missing, extra or replacement source claim")
    rows = []
    for split in ("train", "validation"):
        for seed in ledger.SPLITS[split]:
            value = state[split][seed]
            if seed == 14128:
                require(split == "validation" and value.get("status") == recovery.RECOVERED and
                        value.get("terminal_accounting") == recovery.SATISFIED and
                        value.get("scientific_evidence_status") == "GENERATED", "Recovery classification changed")
                require(all(key in value and value[key] == expected for key, expected in recovery.OUTER_UNKNOWN.items()),
                        "Recovered outer lifecycle must remain unknown")
                require(all(value.get(key) is expected for key, expected in recovery.NO_NEW_SCIENCE.items()),
                        "Recovered source was rerun, replaced or regenerated")
                rows.append({"source_seed": seed, "split": split,
                    "scientific_evidence": "GENERATED_EXISTING_VERIFIED_COLLECTION",
                    "assignment_accounting": recovery.SATISFIED, "lifecycle": recovery.RECOVERED,
                    "outer_exit": "UNKNOWN", "outer_reap": "UNKNOWN",
                    "amendment": copy.deepcopy(amendment), "adoption": copy.deepcopy(adoption)})
            else:
                require(value.get("status") == "GENERATED", "All other 129 sources require a normal successful terminal")
                outer = value.get("parent_exit", {})
                require(outer.get("path") == f"{recovery.LEDGER}/assignments/source_{seed}/parent_exit.json" and
                        frozen.digest_valid(outer.get("sha256")), "Normal source lacks its exact outer terminal binding")
                rows.append({"source_seed": seed, "split": split, "scientific_evidence": "GENERATED",
                    "assignment_accounting": "ORDINARY_TERMINAL", "lifecycle": "NORMAL_DURABLE_OUTER_TERMINAL",
                    "outer_terminal": copy.deepcopy(outer)})
    return {"schema": "mise.D.stage1.recovered-seal-accounting.v1",
        "amendment": copy.deepcopy(amendment), "adoption": copy.deepcopy(adoption),
        "accounting_recovery_sha256": ADOPTION_SHA,
        "train_assigned_count": 100, "train_normal_outer_terminal_count": 100,
        "validation_assigned_count": 30, "validation_normal_outer_terminal_count": 29,
        "validation_recovered_accounting_count": 1, "validation_unknown_outer_lifecycle_count": 1,
        "validation_unattempted_count": 0, "active_source_assignment": None,
        "recovered_seed": 14128, "scientific_evidence_verified": True,
        "original_outer_terminal_record_present": False, "original_outer_exit_code": None,
        "original_outer_exit_status": recovery.UNKNOWN, "original_outer_reap_status": recovery.UNKNOWN,
        "source_rerun": False, "replacement": False, "scientific_output_regenerated": False,
        "ordinary_lifecycle_contract_unchanged_for_other_sources": True,
        "assignments": rows}


def validate_source_namespace(*, root=ROOT):
    """Require exactly the registered 130 source directories, without aliases."""
    directory = ledger.path_in_root(frozen.DATA_ROOT + "/sources", root)
    require(directory.is_dir(), "Source root is absent")
    entries = list(directory.iterdir())
    require({entry.name for entry in entries} == {f"source_{seed}" for seed in SEEDS},
            "Source namespace has an extra, missing or final-test source")
    require(all(entry.is_dir() and not entry.is_symlink() for entry in entries), "Source namespace has an alias or non-directory")
    return {"assigned_sources": 130, "exact_source_namespace": True, "extra_or_missing_sources": 0}


def preserve_recovery_inputs(*, root=ROOT):
    """Hash only the old inventory; never load a snapshot or create a state."""
    amendment_path = ledger.verify_descriptor({"path": recovery.AMENDMENT, "sha256": AMENDMENT_SHA}, root=root)
    import yaml
    amendment = yaml.safe_load(amendment_path.read_text())
    ledger.verify_descriptor({"path": recovery.ADOPTION, "sha256": ADOPTION_SHA}, root=root)
    before = ledger.read_bound(amendment["before_audit"], root=root)
    source = before["source_artifacts_before"]
    require(len(source) == 20, "The complete original 20-file source inventory is required")
    for item in source:
        ledger.verify_descriptor(item, root=root)
    source_root = ledger.path_in_root(recovery.SCOPE["output"], root)
    present = {str(path.relative_to(Path(root).resolve())) for path in source_root.rglob("*") if path.is_file()}
    require(present == {item["path"] for item in source}, "Source 14128 acquired or lost a file")
    prefix = [item for item in before["ledger_artifacts_before"]
              if Path(item["path"]).parent.as_posix() == recovery.LEDGER and Path(item["path"]).suffix == ".json"]
    require({Path(item["path"]).name for item in prefix} == {f"{n:06d}.json" for n in range(1, 384)},
            "The original 383-event inventory is incomplete")
    for item in prefix:
        ledger.verify_descriptor(item, root=root)
    return {"source_14128_files": 20, "source_14128_bytes_unchanged": True,
            "original_ledger_events": 383, "original_ledger_events_unchanged": True,
            "amendment_sha256": AMENDMENT_SHA, "adoption_sha256": ADOPTION_SHA}


def support_metadata(manifest, validation):
    """Accounting counts only, derived from the unchanged frozen common mask."""
    excluded = manifest["common_excluded_record_ids"]
    require(excluded == validation["common_excluded_record_ids"], "Frozen common masks disagree")
    excluded_set = set(excluded)
    eligible = [row for row in manifest["records"] if row["record_id"] not in excluded_set]
    require(all(row["generation_status"] == "GENERATED" and row["physical_validity"] in ("VALID", "INVALID")
                for row in eligible), "A forbidden record entered the common eligible mask")
    counts = {}
    for split in ("train", "validation"):
        all_generated = [row for row in manifest["records"] if row["split"] == split and row["generation_status"] == "GENERATED"]
        selected = [row for row in eligible if row["split"] == split]
        targets = Counter(row["progress_target"] for row in selected)
        all_targets = Counter(row["progress_target"] for row in all_generated)
        labels = Counter(row["physical_validity"] for row in all_generated)
        require(all(targets[target] > 0 for target in (3, 5)) and all(labels[key] > 0 for key in ("VALID", "INVALID")),
                "Frozen class/target support gate failed")
        counts[split] = {"eligible_phase_target_counts": {str(target): targets[target] for target in (3, 5)},
            "generated_phase_target_counts_including_indeterminate": {str(target): all_targets[target] for target in (3, 5)},
            "physical_label_counts": {key: labels[key] for key in ("VALID", "INVALID", "INDETERMINATE")},
            "generation_counts": copy.deepcopy(validation["generation_counts"][split]),
            "eligible_record_ids": [row["record_id"] for row in selected]}
    return {"status": "PASS", "interpretation": "ACCOUNTING_AND_SUPPORT_ONLY_NOT_SCIENTIFIC_RESULTS",
        "common_cells": list(frozen.CELLS), "common_eligible_record_ids": [row["record_id"] for row in eligible],
        "common_eligible_record_ids_sha256": frozen.canonical_hash([row["record_id"] for row in eligible]),
        "common_excluded_record_ids": list(excluded), "same_population_for_all_four_cells": True,
        "split_counts": counts, "scientific_effect_analysis": False}


def audit_additional_image_identities(identities):
    """Cross-source equality checks only; same-cluster descendants may reuse."""
    owners = {}
    seen_paths = set()
    for row in identities:
        seed, split = row.get("source_seed"), row.get("split")
        require(split in ("train", "validation") and seed in ledger.SPLITS[split], "Supplemental image escaped its source split")
        path = row.get("path", "")
        require(path.startswith(f"{frozen.DATA_ROOT}/sources/source_{seed}/") and
                path.endswith(".png") and ".." not in Path(path).parts and path not in seen_paths,
                "Duplicate or escaped supplemental image identity")
        seen_paths.add(path)
        for field in ("native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256"):
            value = row.get(field)
            require(frozen.digest_valid(value), "Incomplete supplemental image digest")
            key = (field, value)
            require(key not in owners or owners[key][0] == seed, "Cross-source image collision: " + field)
            owners[key] = (seed, split)
    return {"within_train": "PASS_NO_CROSS_SOURCE_COLLISIONS",
        "within_validation": "PASS_NO_CROSS_SOURCE_COLLISIONS", "train_validation": "PASS_NO_CROSS_SOURCE_COLLISIONS",
        "frozen_identity_checks_unchanged": True, "descendants_are_not_independent_sources": True,
        "resized_rgb_scope": "All bound source and branch PNGs, frozen bilinear128 integrity function",
        "native_png_count": len(identities), "image_identities": copy.deepcopy(identities),
        "model_inference_calls": 0, "scientific_effect_analysis": False}


def collect_additional_image_identities(manifest, old, *, root=ROOT):
    """Reuse the frozen decoder/resize hash routine, without saving images."""
    rows = []
    for source in manifest["source_file_bindings"]:
        seed, split = source["source_seed"], source["split"]
        files = old.BoundFiles(ledger.path_in_root(f"{frozen.DATA_ROOT}/sources/source_{seed}", root))
        for item in source["files"]:
            if not item["path"].endswith(".png"):
                continue
            ledger.verify_descriptor(item, root=root)
            image = old.inspect_image(files, item["path"], item["sha256"])
            rows.append({"source_seed": seed, "split": split, "path": item["path"], **image})
    return audit_additional_image_identities(rows)


def run(authority_path, stage, output, *, root=ROOT):
    from mise.reviewer_round2_d_stage1_recovered_runtime import authorize_operation, load_frozen_module
    require(stage == "train_validation", "This resumption cannot seal final-test data")
    permit = authorize_operation("TRAIN_VALIDATION_SEAL", authority_path, output=output, root=root)
    destination = ledger.path_in_root(output, root)
    require(destination == ledger.path_in_root(DESTINATION, root) and not destination.exists(), "Canonical new seal directory required")
    disclosure = accounting_disclosure(permit["state"])
    namespace = validate_source_namespace(root=root)
    preservation = preserve_recovery_inputs(root=root)
    old = load_frozen_module("seal_reviewer_round2_d_data")
    guard = {**permit, "mode": "scientific", "protocol": str(Path(authority_path).resolve().relative_to(Path(root).resolve()))}
    sealed = old.assemble(guard, stage)
    images = frozen.collect_source_image_identities(sealed["manifest"], root=root)
    validation = frozen.validate_population_records(sealed["manifest"], stage, additional_image_identities=images)
    image_leakage = collect_additional_image_identities(sealed["manifest"], old, root=root)
    support = support_metadata(sealed["manifest"], validation)
    again = authorize_operation("TRAIN_VALIDATION_SEAL", authority_path, output=output, root=root)
    require(again["authority_sha256"] == permit["authority_sha256"] and accounting_disclosure(again["state"]) == disclosure,
            "Authority or assignment accounting changed during seal")
    require(validate_source_namespace(root=root) == namespace and preserve_recovery_inputs(root=root) == preservation,
            "Protected source bytes or population changed during seal")
    metadata = {"accounting_recovery": disclosure, "class_target_support_audit": support,
        "recovery_preservation_audit": preservation, "source_namespace_audit": namespace,
        "leakage_audit": image_leakage}
    # Only new seal documents receive disclosure. Existing rows/files stay exact.
    destination.mkdir(parents=True, exist_ok=False)
    manifest = ledger.write_new(destination / "records.json", {**sealed["manifest"], **metadata}, root=root)
    audit = ledger.write_new(destination / "seal_audit.json", {**sealed["audit"], **metadata, "manifest": manifest}, root=root)
    stage1 = ledger.write_new(destination / "stage1_audit.json", {**validation, **metadata,
        "authority_sha256": permit["authority_sha256"], "protocol_sha256": permit["authority_sha256"],
        "review_protocol_sha256": permit["review_protocol_sha256"], "manifest": manifest, "observation_audit": audit}, root=root)
    require(preserve_recovery_inputs(root=root) == preservation, "Protected bytes changed after seal publication")
    return {"manifest": manifest, "audit": audit, "stage1_validation": stage1}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authority", required=True)
    parser.add_argument("--stage", required=True, choices=("train_validation",))
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = run(args.authority, args.stage, args.output)
    print(json.dumps(result, sort_keys=True))
    return result


if __name__ == "__main__":
    main()
