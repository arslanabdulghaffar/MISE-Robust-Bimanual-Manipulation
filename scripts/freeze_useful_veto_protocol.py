"""Build the NEW execution protocol after successful preflight and sealed fits.

This coordinator never imports a model/simulator or evaluates images. Its only
write is exclusive creation of useful_veto_protocol_final.yaml. It does not
commit, push, authorize a StudySession, or execute a study. The study guard must
subsequently prove that the protocol and every declared source were committed
and pushed unchanged before any environment is constructed.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

import yaml

import analyze_useful_veto_study as analysis
import useful_veto_image_only_panel_common as common
from evaluate_useful_veto_image_only_panel import summarize_predictions


ROOT = Path(__file__).resolve().parents[1]
BASE = "eval/research/useful_veto_protocol_v1.yaml"
DRAFT = "eval/research/useful_veto_protocol_draft.yaml"
FINAL = "eval/research/useful_veto_protocol_final.yaml"
PREFLIGHT = "artifacts/research/useful_veto_preflight_v2.json"
TRAINING_AUTHORIZATION = "eval/research/useful_veto_training_authorization_v2.yaml"
PANEL = "artifacts/research/useful_veto_image_only_panel.json"
HELDOUT = "artifacts/research/useful_veto_image_only_heldout.json"
NAMESPACE = "artifacts/research/reviewer_useful_veto_v1"
PHYSICS_PLAN = "artifacts/research/useful_veto_commissioning_v1/harness_validation_03/plan.json"
SUBMODULE = "vendor/SO-ARM100"
EXCLUDED = frozenset({"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui"})
REQUIRED_STUDY_FILES = (
    "scripts/useful_veto_study_harness.py", "scripts/collect_useful_veto_study.py",
    "scripts/collect_useful_veto_blind_manifest.py", "scripts/infer_useful_veto_study.py",
    "scripts/analyze_useful_veto_study.py", "scripts/useful_veto_analysis.py",
    "scripts/useful_veto_harness.py", "scripts/freeze_useful_veto_protocol.py",
    "tests/test_useful_veto_study_harness.py", "tests/test_useful_veto_study_analysis.py",
    "tests/test_freeze_useful_veto_protocol.py", "src/mise/learning/vla_runtime.py",
    "src/mise/learning/vla_planner.py", "src/mise/learning/useful_veto_image_only.py",
    "assets/generated/mise_full_task.xml", "configs/full_evaluator.yaml", "configs/scene_randomization.yaml",
    "docs/research/useful-veto-comparator-design.md", "docs/research/useful-veto-statistical-validation.md",
    "docs/research/useful-veto-prerequisite-audit.md", "pyproject.toml", BASE, DRAFT,
)
OUTPUTS = {
    "namespace": NAMESPACE,
    "physical_states_directory": NAMESPACE + "/physical_states",
    "physical_generation_summary": NAMESPACE + "/physical_states/generation_summary.json",
    "physical_collection_seal": NAMESPACE + "/physical_states/physical_collection_seal.json",
    "blinded_image_manifest": NAMESPACE + "/physical_states/blinded_observability_manifest.json",
    "observability": NAMESPACE + "/observability.json",
    "observability_seal": NAMESPACE + "/observability_seal.json",
    "inference_directory": NAMESPACE + "/inference",
    "predictions": NAMESPACE + "/inference/predictions.json",
    "raw_prediction_journal": NAMESPACE + "/inference/predictions.journal.jsonl",
    "analysis_input_manifest": NAMESPACE + "/analysis_input_manifest.json",
    "study": "artifacts/research/useful_veto_study.json",
    "analysis": "artifacts/research/useful_veto_analysis.json",
    "uncertainty": "artifacts/research/useful_veto_uncertainty.json",
    "publication_data": NAMESPACE + "/publication_data.json",
    "study_report": "docs/research/useful-veto-study.md",
}
SPLIT_FIELDS = ("unique_image", "source_trajectory", "source_seed", "source_frame",
    "chosen_image_only_target", "image_file_sha256", "decoded_rgb_sha256", "model_input_rgb128_sha256")


def repository_path(relative, *, root=None):
    """Reject broad, binary, excluded and escaping inputs before opening them."""
    root = ROOT if root is None else Path(root)
    if not isinstance(relative, str) or not relative:
        raise ValueError("Nonempty repository-relative file path required")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative or relative in EXCLUDED:
        raise ValueError(f"Forbidden/noncanonical source path: {relative}")
    resolved = (Path(root) / path).resolve()
    if not resolved.is_relative_to(Path(root).resolve()):
        raise ValueError("Source path escaped repository")
    return resolved


def _checked_hash(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("A lowercase SHA256 is required")
    return value


def _read_json(path):
    def invalid_constant(value):
        raise ValueError(f"Non-finite JSON constant: {value}")
    return json.loads(Path(path).read_text(), parse_constant=invalid_constant)


def _git(cwd, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=cwd,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})


def scene_asset_bindings(*, root=None):
    """Verify scene mesh bytes against the existing submodule commit; no update."""
    root = ROOT if root is None else Path(root)
    scene = repository_path("assets/generated/mise_full_task.xml", root=root)
    tree = ET.parse(scene).getroot()
    compiler = tree.find("compiler")
    meshdir = compiler.get("meshdir", "") if compiler is not None else ""
    targets = set()
    for element in tree.iter():
        if "file" not in element.attrib:
            continue
        if element.tag != "mesh":
            raise ValueError("Unrecognized non-mesh scene file dependency; stop rather than omit provenance")
        mesh = (scene.parent / meshdir / element.attrib["file"]).resolve()
        if not mesh.is_relative_to(root.resolve()):
            raise ValueError("Scene mesh escaped repository")
        relative = mesh.relative_to(root.resolve()).as_posix()
        repository_path(relative, root=root)
        if not relative.startswith(SUBMODULE + "/"):
            raise ValueError("Scene mesh lies outside the registered immutable submodule")
        targets.add(relative)
    if not targets:
        raise ValueError("Scene has no recorded mesh dependencies")
    listing = _git(root, "ls-tree", "HEAD", "--", SUBMODULE).decode().strip()
    try:
        metadata, path = listing.split("\t")
        mode, kind, commit = metadata.split()
    except ValueError as exc:
        raise ValueError("Parent commit did not yield one exact submodule gitlink") from exc
    if mode != "160000" or kind != "commit" or path != SUBMODULE or re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise ValueError("Unexpected parent submodule gitlink")
    actual = _git(root / SUBMODULE, "rev-parse", "HEAD").decode().strip()
    if actual != commit:
        raise ValueError("Submodule working HEAD differs from parent-committed gitlink")
    assets = {}
    for relative in sorted(targets):
        within_submodule = relative[len(SUBMODULE) + 1:]
        committed = _git(root / SUBMODULE, "show", f"{commit}:{within_submodule}")
        expected = hashlib.sha256(committed).hexdigest()
        if common.frozen.sha256(repository_path(relative, root=root)) != expected:
            raise ValueError(f"Working scene mesh differs from committed submodule blob: {relative}")
        assets[relative] = expected
    return assets, {SUBMODULE: {"commit": commit}}


def validate_heldout(report, panel, gate, *, panel_sha256, split_rows):
    """Recompute archived predictions only, never inference or an image read."""
    expected = {"schema_version": "mise.useful-veto.image-only-heldout.v1", "status": "complete",
        "binding": gate["binding"], "panel_path": PANEL, "panel_sha256": panel_sha256,
        "fit_seeds": list(analysis.FIT_SEEDS), "study_states_used": 0, "simulator_runs": 0}
    if any(report.get(key) != value for key, value in expected.items()):
        raise ValueError("Held-out report incomplete, mismatched, or not bound to the sealed panel")
    if set(report.get("per_model", {})) != {str(seed) for seed in analysis.FIT_SEEDS}:
        raise ValueError("Held-out report must include exactly all five checkpoint seeds")
    if set(report.get("split_manifests", {})) != {"validation", "test"}:
        raise ValueError("Both original held-out split manifests are required")
    entries = panel["checkpoints"]
    if [entry["seed"] for entry in entries] != list(analysis.FIT_SEEDS):
        raise ValueError("Panel checkpoint order or membership changed")
    for split in ("validation", "test"):
        required = [{key: row[key] for key in SPLIT_FIELDS} for row in split_rows[split]]
        if report["split_manifests"][split] != required:
            raise ValueError("Held-out population differs from the frozen unique-image mapping")
        for entry in entries:
            saved = report["per_model"][str(entry["seed"])]
            if saved.get("checkpoint") != entry or split not in saved:
                raise ValueError("Held-out model identity or split is incomplete")
            result = saved[split]
            recomputed = summarize_predictions(split_rows[split], result["predicted_phases_ordered_like_split_manifest"])
            if any(result.get(key) != value for key, value in recomputed.items()):
                raise ValueError("Held-out metrics do not reproduce from archived predictions")
            if split == "validation":
                if result.get("selected_validation_reproduced_exactly") is not True:
                    raise ValueError("Selected validation checkpoint was not reproduced")
                matrix = recomputed["unique_image_metrics"]["confusion_rows_true_columns_predicted_phases_1to6"]
                if matrix != entry["validation"]["confusion_rows_true_columns_predicted_phases_1to6"]:
                    raise ValueError("Held-out validation differs from sealed checkpoint selection")
            elapsed = result.get("evaluation_wall_seconds")
            if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or not math.isfinite(elapsed) or elapsed < 0:
                raise ValueError("Held-out timing is missing or invalid")
        for metric in ("accuracy", "macro_recall", "macro_f1"):
            expected_variation = common.describe([report["per_model"][str(seed)][split]["unique_image_metrics"][metric] for seed in analysis.FIT_SEEDS])
            if report.get("fixed_panel_descriptive_variation", {}).get(split, {}).get(metric) != expected_variation:
                raise ValueError("Finite-panel held-out summaries do not reproduce")
    return True


def model_registry(draft, panel):
    """Inherit ONLY five path/hash entries, never superseded draft comparator science."""
    checkpoints = draft["comparators"]["frozen_multimodal"]["checkpoints"]
    if set(checkpoints) != set(analysis.FIT_SEEDS):
        raise ValueError("Draft frozen multimodal registry is not the exact five-seed panel")
    registry = {}
    for seed, model in zip(analysis.FIT_SEEDS, analysis.MULTIMODAL):
        entry = checkpoints[seed]
        repository_path(entry["path"])
        registry[model] = {"kind": "multimodal", "fit_seed": seed,
            "checkpoint_path": entry["path"], "checkpoint_sha256": _checked_hash(entry["sha256"])}
    entries = panel.get("checkpoints", [])
    if len(entries) != 5 or any(entry is None for entry in entries) or [entry["seed"] for entry in entries] != list(analysis.FIT_SEEDS):
        raise ValueError("All five ordered image-only checkpoints are mandatory")
    for entry, model in zip(entries, analysis.IMAGE_ONLY):
        expected = f"artifacts/models/reviewer_useful_veto_v1/image_only/seed_{entry['seed']}/checkpoint.pt"
        if entry["path"] != expected:
            raise ValueError("Image-only checkpoint left its prescribed output namespace")
        registry[model] = {"kind": "image_only", "fit_seed": entry["seed"],
            "checkpoint_path": entry["path"], "checkpoint_sha256": _checked_hash(entry["sha256"])}
    registry.update({model: {"kind": model} for model in analysis.MODELS[-3:]})
    return registry


def python_source_closure(initial, *, root=None):
    """Static local-import closure; parse source without importing its modules."""
    root = ROOT if root is None else Path(root)
    pending, found = list(initial), set()
    def module_files(module):
        pieces = module.split(".") if module else []
        candidates = []
        if pieces and pieces[0] == "mise":
            base = root / "src"
            target = base.joinpath(*pieces)
            candidates.extend((target.with_suffix(".py"), target / "__init__.py"))
            candidates.extend(base.joinpath(*pieces[:index]) / "__init__.py" for index in range(1, len(pieces)))
        elif len(pieces) == 1:
            candidates.append(root / "scripts" / (pieces[0] + ".py"))
        for path in candidates:
            relative = path.relative_to(root).as_posix()
            checked = repository_path(relative, root=root)
            if checked.is_file():
                yield relative
    while pending:
        relative = pending.pop()
        if relative in found:
            continue
        path = repository_path(relative, root=root)
        if not path.is_file():
            raise FileNotFoundError(relative)
        if path.suffix in {".pt", ".pth", ".pkl", ".gz", ".npz", ".sqlite", ".db"}:
            raise ValueError("Binary payloads do not belong in the source/configuration Git ledger")
        found.add(relative)
        if path.suffix != ".py":
            continue
        module = relative.removeprefix("src/").removesuffix(".py").replace("/", ".")
        package = module.removesuffix(".__init__") if module.endswith(".__init__") else module.rpartition(".")[0]
        for node in ast.walk(ast.parse(path.read_text(), filename=relative)):
            if isinstance(node, ast.Import):
                names = [item.name for item in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = package.split(".")
                    if node.level > len(base):
                        raise ValueError("Relative local import escaped its package")
                    prefix = ".".join(base[:len(base)-node.level+1])
                    imported = ".".join(value for value in (prefix, node.module) if value)
                else:
                    imported = node.module or ""
                names = [imported] + [".".join(value for value in (imported, item.name) if value) for item in node.names if item.name != "*"]
            else:
                continue
            for name in names:
                pending.extend(module_files(name))
    return sorted(found)


def assemble_protocol(base, draft, gate, panel, heldout, refs, source_sha256, *, asset_sha256, submodules):
    """Pure builder, called only after prerequisite validation in freeze()."""
    if base.get("schema_version") != "mise.research.useful-veto.v1" or base.get("status") != "READY_TO_FREEZE":
        raise ValueError("Use the verified commissioning v1 scientific basis")
    if not base.get("readiness_checks") or any(value is not True for value in base["readiness_checks"].values()):
        raise ValueError("An incomplete commissioning protocol cannot be promoted")
    if panel.get("status") != "complete" or panel.get("sealed_before_held_out_inference") is not True or heldout.get("status") != "complete":
        raise ValueError("Complete sealed panel and held-out report required")
    required = set(REQUIRED_STUDY_FILES) | {PREFLIGHT, TRAINING_AUTHORIZATION, PANEL, HELDOUT, PHYSICS_PLAN}
    if not required <= set(source_sha256) or FINAL in source_sha256:
        raise ValueError("Incomplete source ledger or self-referential final protocol fingerprint")
    for path, value in source_sha256.items():
        repository_path(path)
        _checked_hash(value)
        if path == SUBMODULE or path.startswith(SUBMODULE + "/"):
            raise ValueError("Submodule payloads belong in asset_sha256, not main-repository source_sha256")
    if (not isinstance(submodules, dict) or set(submodules) != {SUBMODULE}
            or not isinstance(submodules[SUBMODULE], dict) or set(submodules[SUBMODULE]) != {"commit"}
            or not isinstance(submodules[SUBMODULE]["commit"], str)
            or re.fullmatch(r"[0-9a-f]{40}", submodules[SUBMODULE]["commit"]) is None):
        raise ValueError("One exact immutable SO-ARM100 submodule commit is required")
    if not asset_sha256:
        raise ValueError("Scene mesh bindings may not be empty")
    for path, value in asset_sha256.items():
        repository_path(path)
        _checked_hash(value)
        if not path.startswith(SUBMODULE + "/"):
            raise ValueError("Asset binding escaped the declared scene submodule")
    expected_refs = {"scientific_basis": BASE, "preflight": PREFLIGHT,
        "training_authorization": TRAINING_AUTHORIZATION, "panel": PANEL, "heldout": HELDOUT}
    if set(refs) != set(expected_refs):
        raise ValueError("Every exact prerequisite reference must be bound")
    for name, path in expected_refs.items():
        if refs[name] != {"path": path, "sha256": source_sha256[path]}:
            raise ValueError("Prerequisite references disagree with final source fingerprints")
    if (refs["preflight"]["sha256"] != gate["binding"]["preflight_sha256"]
            or refs["training_authorization"]["sha256"] != gate["binding"]["authorization_sha256"]
            or refs["panel"]["sha256"] != heldout["panel_sha256"]):
        raise ValueError("Numerical authorization/panel changed after prerequisite verification")
    document = copy.deepcopy(base)
    document.update(status="FROZEN_READY_FOR_EXECUTION", execution_authorized=True,
        model_inference_authorized=True, training_authorized=False,
        research_efficacy_results_exist=False, source_seeds=list(analysis.STUDY_SOURCES),
        scope="Author-approved Experiment A useful-veto monitoring study only; no Experiments B/C, retraining, tuning, replacement sources or modification of frozen results.")
    document["scientific_basis"] = {"protocol": BASE, "protocol_sha256": refs["scientific_basis"]["sha256"],
        "inheritance": "v1 physical predicates, selected kernels, blinded rubric, comparator interpretation and statistical policy retained; draft contributes only five exact multimodal checkpoint paths/hashes",
        "commissioning_base_research_commit": base["base_research_commit"],
        "verified_pre_execution_research_head": gate["document"]["authority"]["verified_research_head"]}
    document["authority"] = {"author_decision": copy.deepcopy(gate["document"]["authority"]),
        "resume_authority": copy.deepcopy(gate["document"].get("resume_authority", {})),
        "allowed_environment_seeds": list(analysis.STUDY_SOURCES), "permitted_study": "Experiment_A",
        "forbidden_studies": ["Experiment_B", "Experiment_C"], "no_seed_replacement": True,
        "all_kernel_selection_model_blind": True, "no_further_training_or_checkpoint_selection": True,
        "commit_push_requirement": "After file creation, commit protocol plus every source_sha256 entry and push research/main; study authorization must verify local HEAD equals live remote tip before any construction."}
    document["model_registry"] = model_registry(draft, panel)
    document["model_panels"] = {name: list(ids) for name, ids in analysis.PANELS.items()}
    analysis.validate_manifest({"schema_version": analysis.SCHEMA, "source_seeds": document["source_seeds"],
        "model_panels": document["model_panels"], "models": document["model_registry"],
        "protocol": {"path": FINAL, "sha256": "0"*64}})  # schema only; final hash is bound after creation
    document["source_sha256"] = dict(sorted(source_sha256.items()))
    document["asset_sha256"] = dict(sorted(asset_sha256.items()))
    document["submodules"] = copy.deepcopy(submodules)
    document["numerical_preflight"] = {"path": PREFLIGHT, "sha256": refs["preflight"]["sha256"],
        "authorization_path": TRAINING_AUTHORIZATION, "authorization_sha256": refs["training_authorization"]["sha256"],
        "environment_sha256": gate["binding"]["environment_sha256"],
        "two_fresh_replicas_exact": True, "must_reverify_live_environment_before_inference": True}
    document["image_only_training_evidence"] = {"panel": refs["panel"], "heldout": refs["heldout"],
        "fit_seeds": list(analysis.FIT_SEEDS), "all_five_retained": True,
        "trained_before_study_states": True, "checkpoint_payloads": "hash-verified at freeze and again before inference; never imported by the builder"}
    document["matched_state_harness"].update(study_seed_adapter="scripts/useful_veto_study_harness.py",
        study_collector="scripts/collect_useful_veto_study.py",
        snapshot_retention="Complete trusted compressed source snapshots in memory only; source snapshot hash, branch/state hashes, replay recipe and native source/matched RGB archived; no large raw pickle commit.")
    document["observability"].update(
        required_document_visibility_flags={flag: False for flag in ("model_prediction_visibility", "downstream_outcome_visibility", "privileged_truth_visibility", "assignment_visibility")},
        annotation_population="Every generated native source and matched-state image exactly once, before inference; source images are not additional scored physical states.",
        required_record_fields=["annotation_id", "boundary", "category", "image", "visible_fault_cue", "target_structure_visibility", "image_grounded_rationale", "hidden_predicate_flags", "annotator_type"],
        history_only_clearly_visible_conflict="STOP before inference; preserve raw truth and annotation without recoding, exclusion or outcome-driven adjudication.",
        annotator_scope="AI-assisted blinded visual inspection; not an independent human inter-rater reliability study.")
    document["comparators"]["image_only"].update(tensor_or_hardware_smoke_test_performed=True,
        recipe="All five unchanged six-class fits completed using the frozen 12-epoch recipe and earliest strict-best validation checkpoint; sealed before held-out evaluation and before study states.",
        sealed_panel=PANEL, heldout_report=HELDOUT)
    document["comparators"]["planned_new_fits"] = 0
    document["comparators"]["completed_image_only_fits"] = 5
    document["comparators"]["training_prerequisites"] = "Satisfied by the separately authorized successful V2 preflight, committed training configuration and sealed five-fit panel; no further fitting is authorized."
    document["population_and_analysis"].update(
        trained_prediction_definition="At most 200 matched states times five frozen multimodal and five frozen image-only checkpoints; controls separate, not additional environments.",
        execution_adapter="scripts/analyze_useful_veto_study.py",
        execution_adapter_tests="tests/test_useful_veto_study_analysis.py",
        report_order=["boundary_3", "boundary_5", "equal_boundary_macro", "finite_five_multimodal_panel", "primary_difference_vs_always_continue"],
        primary_metric_key="contrast/multimodal_minus_always_continue/macro",
        exploratory_contrasts=["multimodal_minus_image_only_at_B3_B5_and_macro", "multimodal_minus_camera_at_B3_only", "image_only_minus_camera_at_B3_only", "image_only_minus_always_continue_at_B3_B5_and_macro", "individual_models_minus_always_continue_at_applicable_boundaries_and_macro"],
        bootstrap_draws=10000, bootstrap_seed=271828,
        strata_sampling="Sample all 50 assigned source clusters jointly before filtering any fault/observability/assignment stratum; preserve both boundaries/branches and all fixed models.")
    document["study_execution_contract"] = {
        "source_trajectories": 50, "maximum_matched_physical_states": 200,
        "maximum_schedule_only_continuations": 200, "assigned_accounting_slots": 200,
        "source_success_conditioning": False, "source_budget_control_steps": 7500,
        "continuation_budget": "same absolute inherited control-step budget; no clock/budget reset",
        "generation_statuses": ["generated", "boundary_unreached", "generation_failed", "harness_integrity_failure"],
        "generation_failure_policy": "Retain all assigned slots with status/reason; missing scientific support is not a veto or permission to replace a source.",
        "intervention_integrity": "Assert external generalized force reset to zero and saved controller motion action unchanged; exact selected durations/forces/actions; any integrity exception STOP.",
        "data_seals": "Seal physical labels/state hashes/native RGB before continuation/inference; seal every blind annotation before any learned prediction.",
        "no_implicit_retries": True, "no_regeneration_after_predictions": True,
        "no_threshold_tuning_calibration_or_model_selection": True,
        "numerical_environment": "Recheck exact successful V2 preflight environment before inference; deterministic mismatch STOP without fallback.",
        "downstream": "One schedule-only continuation per reached matched state; distinguish missing from observed terminal/budget non-success and recovery-count increments; never relabel truth or impute rejected learned branches.",
        "stop_after": "Experiment_A complete; never start Experiment_B or Experiment_C"}
    document["outputs"] = copy.deepcopy(OUTPUTS)
    document["commissioning_readiness_checks"] = document.pop("readiness_checks")
    previous_release = document.pop("release_and_future_execution")
    document["release_and_execution"] = {
        "commissioning_summary": previous_release["commissioning_summary"],
        "commissioning_implementation_test_hashes": previous_release["implementation_test_hashes"],
        "commissioning_frozen_baseline_integrity": previous_release["frozen_baseline_integrity"],
        "physics_environment_and_source_hashes": previous_release["physics_environment_and_source_hashes"],
        "physical_predicate_source_anchors": previous_release["physical_predicate_source_anchors"],
        "seed_audits": previous_release["seed_audits"], "seed_history_limit": previous_release["seed_history_limit"],
        "no_overwrite": previous_release["no_overwrite"],
        "execution_guard": "scripts/useful_veto_study_harness.py:authorize_study",
        "ready_status_limit": "Scientific/numerical prerequisites satisfied; this file alone does not construct or execute anything. The committed-and-pushed source/protocol gate remains mandatory.",
        "source_ledger_scope": "Bound working code/configuration/scene/JSON provenance, including statically resolved local Python imports; scene meshes separately bound by asset_sha256 and committed submodule identity; external package/device versions bound by preflight/physics environment, checkpoint payload hashes separately bound by model_registry."}
    document["readiness_checks"] = {"commissioning_checks_complete": True, "successful_v2_numerical_preflight": True,
        "all_five_image_only_fits_sealed": True, "heldout_predictions_recomputed_and_bound": True,
        "all_ten_checkpoint_hashes_verified": True, "no_study_results_used_to_freeze": True,
        "commit_push_gate_still_required_before_execution": True}
    return document


def freeze(args):
    if args.acknowledge_authorized_freeze is not True:
        raise PermissionError("Explicit author-approved freeze acknowledgement required")
    final = ROOT / FINAL
    if final.exists() or final.is_symlink():
        raise FileExistsError("Final protocol already exists; never overwrite or silently rebuild")
    # No actual study namespace may have been populated before preregistration.
    for name, relative in OUTPUTS.items():
        path = repository_path(relative)
        if name == "namespace":
            if path.exists() and any(path.iterdir()):
                raise FileExistsError("Study output namespace is already populated before freeze")
        elif path.exists() or path.is_symlink():
            raise FileExistsError(f"Study output already exists: {relative}")
    gate_args = argparse.Namespace(protocol=ROOT / TRAINING_AUTHORIZATION, preflight=ROOT / PREFLIGHT,
        pretrained_weights=Path(args.pretrained_weights), device=args.device)
    gate = common.verify_gate(gate_args, operation="model_inference", acknowledged=True)
    entries = [common.verify_fit(seed, gate) for seed in analysis.FIT_SEEDS]
    panel = _read_json(ROOT / PANEL)
    common.verify_panel(panel, entries, gate)
    for path in ("artifacts/research/useful_veto_image_only_panel_failure.json",
                 "artifacts/research/useful_veto_image_only_heldout_failure.json"):
        if (ROOT / path).exists():
            raise RuntimeError("Retained panel/held-out failure requires explicit review before freeze")
    heldout = _read_json(ROOT / HELDOUT)
    splits = common.frozen.load_frozen_mapping(ROOT / "artifacts/research/useful_veto_unique_image_targets.csv", ROOT / "data/full_task_v1/manifest.json")
    validate_heldout(heldout, panel, gate, panel_sha256=common.frozen.sha256(ROOT / PANEL), split_rows=splits)
    # These two scientific sources must still equal the verified prior HEAD.
    common.committed_hashes([ROOT / BASE, ROOT / DRAFT], gate["document"]["authority"]["verified_research_head"])
    base = yaml.safe_load((ROOT / BASE).read_text())
    draft = yaml.safe_load((ROOT / DRAFT).read_text())
    registry = model_registry(draft, panel)
    for entry in registry.values():
        if "checkpoint_path" in entry:
            common.frozen.verify_hash(repository_path(entry["checkpoint_path"]), entry["checkpoint_sha256"])
    refs = {name: {"path": relative, "sha256": common.frozen.sha256(ROOT / relative)} for name, relative in
        (("scientific_basis", BASE), ("preflight", PREFLIGHT), ("training_authorization", TRAINING_AUTHORIZATION), ("panel", PANEL), ("heldout", HELDOUT))}
    declared = set(REQUIRED_STUDY_FILES) | set(gate["binding"]["source_sha256"]) | {PREFLIGHT, TRAINING_AUTHORIZATION, PANEL, HELDOUT, PHYSICS_PLAN}
    declared.update(path.relative_to(ROOT).as_posix() for path in (ROOT / "scripts").glob("*useful_veto*.py"))
    declared.update(path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").glob("test_*useful_veto*.py"))
    declared.update(args.additional_source)
    for entry in entries:
        provenance = repository_path(entry["training_provenance_path"])
        declared.update(path.relative_to(ROOT).as_posix() for path in provenance.parent.glob("*.json"))
    physics = _read_json(ROOT / PHYSICS_PLAN)
    for relative, expected in physics["source_sha256"].items():
        common.frozen.verify_hash(repository_path(relative), expected)
        declared.add(relative)
    # Only static parsing occurs here; imports such as Torch/MuJoCo are never
    # executed while discovering the runtime's local source dependencies.
    sources = {relative: common.frozen.sha256(repository_path(relative)) for relative in python_source_closure(declared)}
    assets, submodules = scene_asset_bindings()
    document = assemble_protocol(base, draft, gate, panel, heldout, refs, sources,
        asset_sha256=assets, submodules=submodules)
    encoded = yaml.safe_dump(document, sort_keys=False, allow_unicode=True)
    if yaml.safe_load(encoded) != document:
        raise ValueError("Final protocol YAML round-trip failed")
    # Revalidate prerequisite files/source bytes immediately before the only
    # write; detect concurrent edits, not an implicit recipe amendment.
    for relative, expected in sources.items():
        common.frozen.verify_hash(repository_path(relative), expected)
    for relative, expected in assets.items():
        common.frozen.verify_hash(repository_path(relative), expected)
    with final.open("x", encoding="utf-8") as stream:
        stream.write(encoded)
    print(json.dumps({"output": FINAL, "sha256": hashlib.sha256(encoded.encode()).hexdigest(),
        "status": document["status"], "bound_source_files": len(sources),
        "next_action": "Verify, commit exact sources and protocol, push research/main; only then may the independent study guard authorize construction."}))
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pretrained-weights", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--additional-source", action="append", default=[])
    parser.add_argument("--acknowledge-authorized-freeze", action="store_true")
    return freeze(parser.parse_args(argv))


if __name__ == "__main__":
    main()
