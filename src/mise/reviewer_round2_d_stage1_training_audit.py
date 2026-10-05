"""Additive training integrity/namespace checks; no models or scientific effects.

Called by the versioned coordinator before a fit can receive a COMPLETE
terminal and before registry publication. Frozen scientific outputs are read,
never rewritten. Only a new outer-assignment integrity report is published.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from mise import reviewer_round2_d_stage1_ledger as ledger
from mise import reviewer_round2_d_stage1_seals as frozen
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery

ROOT = ledger.ROOT
MODEL_ROOT = frozen.MODEL_ROOT
SEAL_HASHES = {
    "manifest": "81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2",
    "audit": "ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2",
    "stage1_validation": "28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277",
}


def require(value, message):
    if not value:
        raise PermissionError("TRAINING_INTEGRITY_STOP: " + message)


def improvement_epochs(history, cell):
    """Replay only the registered checkpoint-selection rule, including ties."""
    frozen.selected_epoch(history, cell)
    metric = "mean_unweighted_cross_entropy" if cell in frozen.CELLS else "macro_recall"
    best, selected = None, []
    for row in history:
        score = row["validation"][metric]
        if best is None or (score < best if cell in frozen.CELLS else score > best):
            selected.append(row["epoch"])
            best = score
    return selected


def expected_fit_files(cell, seed, history):
    require((cell, seed) in ledger.FIT_ORDER, "Unregistered fit")
    directory = frozen.fit_directory(cell, seed)
    names = ["training_plan.json", "training_provenance.json", "checkpoint.pt"]
    names += [f"epoch_{epoch:02d}.json" for epoch in range(1, 13)]
    names += [f"checkpoint_epoch_{epoch:02d}.pt" for epoch in improvement_epochs(history, cell)]
    return {directory + "/" + name for name in names}


def validate_model_namespace(fits, *, root=ROOT, registry=False):
    """Reject extra fits, checkpoints, files, symlinks and empty future dirs."""
    root = Path(root).resolve()
    require([(r["cell"], r["fit_seed"]) for r in fits] == list(ledger.FIT_ORDER[:len(fits)]),
            "Namespace inventory must follow the immutable fit prefix")
    require(len(fits) <= 25, "Extra scientific fit")
    expected = set()
    for row in fits:
        expected |= expected_fit_files(row["cell"], row["fit_seed"], row["epochs_recorded"])
    if registry:
        require(len(fits) == 25, "Partial registry namespace forbidden")
        expected.add(MODEL_ROOT + "/model_selection_registry.json")
    directory = ledger.path_in_root(MODEL_ROOT, root)
    if not directory.exists():
        require(not expected, "Scientific model namespace absent despite completed fits")
        return {"status": "PASS", "scientific_fit_count": 0, "file_count": 0, "checkpoint_bytes": 0}
    require(directory.is_dir() and not directory.is_symlink(), "Model namespace alias")
    actual, directories = set(), set()
    for path in directory.rglob("*"):
        require(not path.is_symlink(), "Model output alias")
        relative = path.relative_to(root).as_posix()
        if path.is_dir():
            directories.add(relative)
        else:
            require(path.is_file(), "Non-file model output")
            actual.add(relative)
    expected_directories = set()
    for name in expected:
        parent = Path(name).parent
        while parent.as_posix() != MODEL_ROOT:
            expected_directories.add(parent.as_posix())
            parent = parent.parent
    require(actual == expected and directories == expected_directories,
            "Extra/missing scientific model file, fit or directory")
    return {"status": "PASS", "scientific_fit_count": len(fits), "file_count": len(actual),
            "checkpoint_bytes": sum((root / name).stat().st_size for name in actual if name.endswith(".pt"))}


def verify_fit_metadata(cell, fit_seed, training_seal, *, root=ROOT):
    root = Path(root).resolve()
    require(set(training_seal) == set(SEAL_HASHES), "Three-part accepted seal required")
    for key, digest in SEAL_HASHES.items():
        require(training_seal[key].get("sha256") == digest, "Accepted seal changed")
        ledger.verify_descriptor(training_seal[key], root=root)
    directory = frozen.fit_directory(cell, fit_seed)
    provenance_descriptor = ledger.descriptor(root / directory / "training_provenance.json", root=root)
    source = ledger.read_bound(provenance_descriptor, root=root)
    require(source.get("cell") == cell and source.get("fit_seed") == fit_seed and
            source.get("status") == "complete" and source.get("purpose") == "SCIENTIFIC" and
            source.get("protocol_sha256") == recovery.AUTHORITY_SHA and source.get("test_images_accessed") is False,
            "Incomplete/wrong-identity training provenance")
    plan = json.loads((root / directory / "training_plan.json").read_text())
    require(all(source.get(key) == value for key, value in plan.items()), "Initial training plan changed")
    history = source.get("epochs_recorded")
    selected = frozen.selected_epoch(history, cell)
    require(source.get("best_epoch") == selected, "Selected epoch differs from frozen criterion")
    require(source.get("checkpoint_selection") == frozen.CRITERIA["d1" if cell in frozen.CELLS else "d2"],
            "Checkpoint criterion changed")
    for epoch, row in enumerate(history, 1):
        require(json.loads((root / directory / f"epoch_{epoch:02d}.json").read_text()) == row,
                "Durable epoch record differs")
    updates = 13 if cell in frozen.CELLS else 66
    require(source.get("epochs") == 12 and source.get("optimizer_updates") == 12 * updates and
            all(row.get("optimizer_updates") == row["epoch"] * updates for row in history),
            "Frozen epoch/update budget differs")
    initialization_hash = frozen.validate_initialization(source.get("initialization"), cell)
    if cell in frozen.CELLS:
        manifest = ledger.read_bound(training_seal["manifest"], root=root)
        excluded = set(manifest["common_excluded_record_ids"])
        ids = [r["record_id"] for r in manifest["records"] if r["record_id"] not in excluded]
        binding = source["data_binding"]
        require(binding.get("manifest_sha256") == SEAL_HASHES["manifest"] and
                binding.get("data_seal_sha256") == SEAL_HASHES["audit"] and
                binding.get("common_record_ids_sha256") == hashlib.sha256(json.dumps(ids).encode()).hexdigest() and
                binding.get("common_excluded_record_ids") == manifest["common_excluded_record_ids"],
                "Common sealed D1 population differs")
    else:
        require(source.get("data_binding", {}).get("manifest_sha256") == frozen.ORIGINAL_RECORDS_SHA256,
                "Original D2 corpus differs")
    checkpoint = ledger.descriptor(root / directory / "checkpoint.pt", root=root)
    selected_checkpoint = ledger.descriptor(root / directory / f"checkpoint_epoch_{selected:02d}.pt", root=root)
    require(checkpoint["sha256"] == selected_checkpoint["sha256"] == source.get("checkpoint_sha256"),
            "Selected checkpoint byte/hash mismatch")
    return source, {"provenance": provenance_descriptor, "checkpoint": checkpoint,
                    "selected_epoch_checkpoint": selected_checkpoint, "initialization_witness_sha256": initialization_hash,
                    "selected_epoch": selected}


def completed_prefix_sources(cell, fit_seed, *, root=ROOT):
    index = ledger.FIT_ORDER.index((cell, fit_seed))
    rows = []
    for prior_cell, prior_seed in ledger.FIT_ORDER[:index + 1]:
        path = ledger.path_in_root(frozen.fit_directory(prior_cell, prior_seed) + "/training_provenance.json", root)
        value = json.loads(path.read_text())
        require(value.get("status") == "complete" and value.get("cell") == prior_cell and value.get("fit_seed") == prior_seed,
                "A prior ordered fit is incomplete")
        rows.append(value)
    return rows


def verify_fit_before_terminal(*, root=ROOT, cell, fit_seed, assignment_dir, training_seal):
    """Publish one additive outer integrity record only after complete training."""
    root = Path(root).resolve()
    assignment_dir = ledger.path_in_root(assignment_dir, root)
    expected = root / recovery.LEDGER / "assignments" / f"fit_{cell}_{fit_seed}"
    require(assignment_dir == expected, "Wrong outer assignment directory")
    source, metadata = verify_fit_metadata(cell, fit_seed, training_seal, root=root)
    sources = completed_prefix_sources(cell, fit_seed, root=root)
    if cell in frozen.CELLS:
        require(all(row["initialization"] == source["initialization"] for row in sources
                    if row["cell"] in frozen.CELLS and row["fit_seed"] == fit_seed),
                "Same-seed scientific fits disagree on initialization")
    namespace = validate_model_namespace(sources, root=root)
    from mise.reviewer_round2_d_stage1_training_witness import verify_summary
    witness = verify_summary(assignment_dir, cell=cell, fit_seed=fit_seed, root=root)
    report = {"schema": "mise.D.stage1.training-fit-integrity.v1", "status": "PASS",
              "cell": cell, "fit_seed": fit_seed, "training_seal": training_seal,
              **metadata, "live_training_witness": witness, "model_namespace_audit": namespace,
              "scientific_effect_analysis": False, "test_images_accessed": False,
              "checkpoint_deserialized": False}
    return ledger.write_new(assignment_dir / "training_integrity_audit.json", report, root=root)


def verify_registry_inputs(*, root=ROOT, training_seal, fit_witnesses):
    """All 25 normal fits and their additive observers are mandatory."""
    root = Path(root).resolve()
    require(len(fit_witnesses) == 25, "Partial registry forbidden")
    sources = []
    for (cell, seed), outer_descriptor in zip(ledger.FIT_ORDER, fit_witnesses):
        outer = ledger.read_bound(outer_descriptor, root=root)
        require(outer.get("cell") == cell and outer.get("fit_seed") == seed and outer.get("status") == "COMPLETE"
                and outer.get("worker_reaped") is True and outer.get("exit_code") == 0,
                "Normal completed fit lifecycle required")
        source, metadata = verify_fit_metadata(cell, seed, training_seal, root=root)
        sources.append(source)
        binding = outer.get("evidence", {}).get("training_witness")
        require(isinstance(binding, dict), "Terminal lacks additive witness binding")
        audit = ledger.read_bound(binding, root=root)
        require(audit.get("status") == "PASS" and audit.get("cell") == cell and audit.get("fit_seed") == seed and
                audit.get("training_seal") == training_seal and all(audit.get(k) == v for k, v in metadata.items()),
                "Training integrity witness differs")
        from mise.reviewer_round2_d_stage1_training_witness import verify_summary
        require(verify_summary(root / recovery.LEDGER / "assignments" / f"fit_{cell}_{seed}",
                               cell=cell, fit_seed=seed, root=root) == audit["live_training_witness"],
                "Live witness changed after completed terminal")
    validate_model_namespace(sources, root=root)
