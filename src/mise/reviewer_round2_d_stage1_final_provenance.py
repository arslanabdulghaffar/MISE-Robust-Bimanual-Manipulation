"""Additive, checkpoint-free final Stage 1 provenance verification.

This does not change a ledger, generate a state, load a model, label an image,
or estimate an effect. The production path requires an already complete final
corpus and live committed provenance. Synthetic document validation is a pure
test interface, never a scientific permit. Optional proof publication requires
the separately authorized final-test runtime and never appends a REMOTE event.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import stat
import subprocess

from mise import reviewer_round2_d_stage1_authority as authority
from mise import reviewer_round2_d_stage1_ledger as ledger
from mise import reviewer_round2_d_stage1_seals as seals
from mise import reviewer_round2_d_stage1_annotations as annotation_v1
from mise import reviewer_round2_d_stage1_annotations_v2 as annotation_v2
from mise.reviewer_round2_d_stage1_accounting_recovery import UNKNOWN as OUTER_UNKNOWN

ROOT = ledger.ROOT
BASE = "b5bc971bf0b215c5afb42f61fa320852b8327cd4"
REGISTRY_SHA = "8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d"
REGISTRY_FREEZE = "513c946e8aabda016f99e4cb15409160dc79d2ac"
AUTHORITY_SHA = "f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
TV_HASHES = {"manifest": "81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2",
             "audit": "ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2",
             "stage1_validation": "28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277"}
FINAL_SEEDS = tuple(range(14131, 14181))
SLOTS = {(boundary, assignment) for boundary in (3, 5) for assignment in ("sham", "disturbance")}
SCHEMA = "mise.D.stage1.final-provenance.v1"
BUNDLE_SCHEMA = "mise.D.stage1.final-verifier-input.v1"
ACCOUNTING_SCHEMA = "mise.D.stage1.final-test-accounting.v1"
ACCOUNTING_PATH = "artifacts/research/reviewer_round2_experiment_d_stage1_final_test_accounting_v1.json"
PROOF_PATH = "artifacts/research/reviewer_round2_experiment_d_stage1_final_provenance_v1.json"
FORBIDDEN_COUNTERS = ("final_test_model_inference", "contrast_inference", "d2_scientific_closed_loop",
                      "d1_effect_analysis", "d2_effect_analysis", "d3_projections", "manuscript_revision")
FORBIDDEN_ARTIFACT_PARTS = {"predictions", "inference", "contrast_inference", "analysis", "effects",
                            "d1_effect_analysis", "d2_effect_analysis", "d3", "d3_projections", "d2", "d2_closed_loop"}


def require(value, message):
    if not value:
        raise ValueError("FINAL_STAGE1_PROVENANCE_REJECTED: " + message)


def _no_outcomes(document):
    annotation_v1.observation_only(document)
    forbidden = {"outcome", "success", "independent_success", "controller_done", "initial_validity",
                 "recovery_activated", "recovery_attempt_increment", "control_step_increment",
                 "simulation_time_increment", "termination_reason", "trace_artifact", "trace_sha256"}
    if isinstance(document, dict):
        require(not forbidden.intersection(document), "Outcome information leaked into observation-only metadata")
        for child in document.values(): _no_outcomes(child)
    elif isinstance(document, list):
        for child in document: _no_outcomes(child)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _check_history(bundle):
    history = bundle["history"]
    require(bundle.get("authority_sha256") == AUTHORITY_SHA and
            bundle.get("review_protocol_sha256") == authority.REVIEW_SHA256, "Immutable authority/review differs")
    repository = bundle.get("repository", {})
    require(isinstance(repository.get("head"), str) and len(repository["head"]) == 40 and
            repository.get("head") == repository.get("remote_head") and repository.get("source_asset_bindings_verified") is True,
            "Repository/live remote/source bindings are unverified")
    require(history.get("registry_sha256") == REGISTRY_SHA and history.get("registry_freeze_commit") == REGISTRY_FREEZE and
            history.get("registry_remote_sequence") == 472 and history.get("registry_remote_verified") is True,
            "Frozen registry/event 472 chain differs")
    require(history.get("fit_order") == [list(pair) for pair in seals.FIT_ORDER] and
            history.get("ordinary_completed_fit_count") == 25 and history.get("original_reference_count") == 5,
            "Complete immutable 25-fit/five-reference population is absent")
    require(history.get("train_validation_seal_sha256") == TV_HASHES and history.get("recovery_amendment_sha256") == AMENDMENT_SHA and
            history.get("recovery_adoption_sha256") == ADOPTION_SHA, "Historical seal/recovery bindings differ")
    require(history.get("source_14128_status") == "RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN" and
            history.get("source_14128_outer_exit_code") is None and history.get("source_14128_outer_exit_status") == OUTER_UNKNOWN and
            history.get("source_14128_outer_reap_status") == OUTER_UNKNOWN,
            "Recovered 14128 lifecycle was normalized or fabricated")
    require(history.get("checkpoint_payload_opens") == 0 and history.get("historical_prefix_events") == 472,
            "Historical replay accessed a checkpoint payload or accepted another prefix")


def _check_collection(bundle):
    require(bundle.get("source_order") == list(FINAL_SEEDS), "Exactly 50 ascending assigned final-test sources are required")
    require(bundle.get("active_assignment") is None and bundle.get("stopped") is False,
            "Unfinished or failed lifecycle prevents final verification")
    sources = bundle.get("sources", [])
    require([item.get("seed") for item in sources] == list(FINAL_SEEDS), "Missing, duplicate, reordered or capacity source")
    observations, outcomes = {}, {}
    normal = 0
    for source in sources:
        seed = source["seed"]
        outer, inner, completion = source["outer"], source["inner_parent"], source["completion"]
        require(outer.get("seed") == seed and outer.get("status") == "GENERATED" and outer.get("exit_code") == 0 and
                outer.get("worker_reaped") is True and outer.get("no_retry") is True,
                "Final source lacks an ordinary complete outer lifecycle; no final-source recovery is authorized")
        require(inner.get("seed") == seed and inner.get("status") == "GENERATED" and inner.get("exit_code") == 0 and
                inner.get("worker_reaped") is True and inner.get("completion_verified") is True and inner.get("no_retry") is True,
                "Inner lifecycle did not complete normally")
        require(completion.get("seed") == seed and completion.get("status") == "COMPLETE" and
                completion.get("environment_closed") is True, "Environment was not closed before completion")
        records = source["records"]
        require(records.get("source_seed") == seed and records.get("split") == "final_test" and
                records.get("model_inference_calls") == 0 and records.get("environment_close_completed_before_publication") is True,
                "Source identity/closure/model-blind contract failed")
        require(records.get("learned_gate_calls", 0) == 0 and records.get("source_budget") == 7500,
                "Learned gate call or altered source budget")
        rows = records.get("records", [])
        require(len(rows) == 4 and {(row.get("boundary"), row.get("assignment")) for row in rows} == SLOTS,
                "Incomplete fixed branch population")
        generated = {}
        for row in rows:
            _no_outcomes(row)
            rid = row.get("record_id")
            require(isinstance(rid, str) and rid not in observations and row.get("source_seed") == seed and row.get("split") == "final_test",
                    "Repeated/detached scientific branch identity")
            require(row.get("generation_status") in {"GENERATED", "BOUNDARY_UNREACHED"}, "Unaccounted source branch")
            observations[rid] = row
            if row["generation_status"] == "GENERATED":
                generated[rid] = row
                initial = source.get("initial_states", {}).get(rid)
                require(isinstance(initial, dict) and initial.get("validity_sealed_before_any_continuation") is True and
                        initial.get("record") == {key: value for key, value in row.items() if key != "physical_record"},
                        "Initial physical record was not sealed independently before continuation")
        require(set(source.get("initial_states", {})) == set(generated), "Unexpected/missing initial physical state")
        continuations = source.get("continuations", [])
        ids = [row.get("record_id") for row in continuations]
        require(len(ids) == len(set(ids)) and set(ids) == set(generated), "Missing or duplicate once-only continuation")
        expected_files = {f"{rid}{suffix}.json" for rid in generated for suffix in ("", "_trace")}
        require(set(source.get("continuation_filenames", [])) == expected_files and
                len(source.get("continuation_filenames", [])) == len(expected_files), "Extra/missing/replayed continuation artifact")
        for continuation in continuations:
            rid = continuation["record_id"]; row = generated[rid]
            require(rid not in outcomes and continuation.get("status") == "OBSERVED" and
                    continuation.get("purpose") == "SCIENTIFIC" and continuation.get("protocol_sha256") == AUTHORITY_SHA,
                    "Duplicate or unbound continuation result")
            require(all(continuation.get(key) == row[key] for key in ("source_seed", "boundary", "assignment")), "Continuation belongs to another branch")
            require(continuation.get("initial_validity") == row["physical_validity"] and
                    continuation.get("failed_predicates") == row.get("failed_predicates") and continuation.get("used_for_validity_label") is False,
                    "Continuation rewrote initial physical truth/predicates")
            require(continuation.get("learned_gate_calls", 0) == 0 and continuation.get("model_inference_calls", 0) == 0,
                    "A generated branch used learned inference/authorization")
            outcome = continuation.get("outcome", {})
            initial = source["initial_states"][rid]["state_at_authorization"]
            for increment, final_name, initial_name in (("recovery_attempt_increment", "recovery_attempts", "recovery_attempts"),
                    ("control_step_increment", "control_steps", "control_step"), ("simulation_time_increment", "time", "time")):
                require(_number(outcome.get(final_name)) and _number(initial.get(initial_name)) and
                        _number(continuation.get(increment)) and continuation[increment] >= 0 and
                        continuation[increment] == outcome[final_name] - initial[initial_name], "Raw continuation increment differs: " + increment)
            require(type(continuation.get("recovery_activated")) is bool and
                    continuation["recovery_activated"] == (continuation["recovery_attempt_increment"] > 0), "Recovery flag/count disagree")
            for key, original in (("success", "success"), ("controller_done", "done"), ("independent_success", "independent_success")):
                require(type(continuation.get(key)) is bool and continuation[key] == outcome.get(original), "Final evaluator/controller result differs")
            require(isinstance(outcome.get("evaluation"), dict) and outcome["evaluation"], "Independent evaluator result missing")
            require(_number(continuation.get("wall_seconds")) and continuation["wall_seconds"] >= 0 and
                    continuation.get("wall_time_scope") == "continuation_only_not_worker_lifecycle" and
                    isinstance(continuation.get("termination_reason"), str) and continuation["termination_reason"], "Continuation wall/termination accounting missing")
            require(outcome.get("failure") is None or continuation["termination_reason"] == outcome["failure"], "Failure termination reason changed")
            outcomes[rid] = continuation
        normal += 1
    return observations, outcomes, normal


def _check_seals(bundle, observations, outcomes):
    observation = bundle["observation"]
    manifest, audit, stage1 = (observation[key] for key in ("manifest", "audit", "stage1"))
    for document in (manifest, audit, stage1): _no_outcomes(document)
    rows = annotation_v1.validate_observation_manifest(manifest, purpose="SCIENTIFIC", authority_sha256=AUTHORITY_SHA,
                                                       expected_seeds=FINAL_SEEDS)
    require({row["record_id"]: row for row in rows} == observations, "Observation seal differs from source-bound records")
    descriptors = observation["descriptors"]
    require(set(descriptors) == {"manifest", "audit", "stage1_validation"}, "Separate observation seal descriptors incomplete")
    require(audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY" and audit.get("all_assigned_slots_accounted") is True and
            audit.get("sealed_outcomes_read") is False and audit.get("model_imports_or_inference") is False and
            audit.get("manifest") == descriptors["manifest"] and audit.get("cross_split_identity_collisions") == 0,
            "Observation audit binding/isolation failed")
    require(stage1.get("status") == "PASS" and stage1.get("stage") == "final_test" and
            stage1.get("manifest") == descriptors["manifest"] and stage1.get("observation_audit") == descriptors["audit"] and
            stage1.get("assigned_sources") == 50 and stage1.get("assigned_slots") == 200 and
            stage1.get("cross_source_identity_collisions") == stage1.get("cross_split_identity_collisions") == 0 and
            stage1.get("continuation_outcomes_read") is False and stage1.get("models_or_simulators_loaded") is False,
            "Final population/leakage validation failed")
    outcome = bundle["outcome"]
    require(outcome.get("schema") == "mise.D.stage1.continuation-outcome-seal.v1" and outcome.get("status") == "PASS" and
            outcome.get("protocol_sha256") == AUTHORITY_SHA and outcome.get("authority_sha256") == AUTHORITY_SHA and
            outcome.get("observation_manifest") == descriptors["manifest"] and outcome.get("observation_inputs_relabelled") is False and
            outcome.get("for_annotators") is False and outcome.get("model_predictions_consumed") is False and
            outcome.get("scientific_effect_analysis") is False and outcome.get("new_continuations_executed") is False,
            "Separate raw outcome seal is invalid")
    bound = outcome.get("records", [])
    ids = [row.get("record_id") for row in bound]
    require(len(ids) == len(set(ids)) == outcome.get("generated_branch_count") and set(ids) == set(outcomes),
            "Outcome seal does not bind each generated branch exactly once")
    for item in bound:
        raw = outcomes[item["record_id"]]
        require(all(item.get(key) == raw[key] for key in ("source_seed", "boundary", "assignment")), "Sealed outcome identity differs")
        expected = f"{seals.DATA_ROOT}/sources/source_{raw['source_seed']}/sealed_outcomes/{raw['record_id']}"
        require(item.get("outcome", {}).get("path") == expected + ".json" and
                item.get("trace", {}).get("path") == expected + "_trace.json" and item["trace"] == raw.get("trace_artifact"),
                "Outcome or trace escaped its corresponding branch")


def _check_annotations(bundle, observations):
    export = bundle["annotations"]
    provenance = export["provenance"]
    require(provenance.get("schema") == "mise.D.stage1.blind-export.provenance.v1" and
            provenance.get("status") == "PASS_BLINDED_OBSERVATION_EXPORT" and provenance.get("purpose") == "SCIENTIFIC" and
            provenance.get("operation") == "BLIND_ANNOTATION_EXPORT", "Versioned annotation export incomplete")
    require(provenance.get("staffing_status") == annotation_v1.STAFFING and provenance.get("annotator_ids") == [] and
            provenance.get("human_annotations_performed") is False and provenance.get("continuation_outcomes_consumed") is False and
            provenance.get("scientific_effect_analysis_performed") is False and provenance.get("model_inference_calls") == 0,
            "Exporter fabricated staffing or consumed outcomes/models/effects")
    inputs = provenance.get("inputs", {})
    expected = bundle["observation"]["descriptors"]
    require(inputs.get("authority_sha256") == AUTHORITY_SHA and inputs.get("review_protocol_sha256") == authority.REVIEW_SHA256 and
            inputs.get("continuation_outcome_seal_read_or_hashed") is False and
            inputs.get("observation_inputs") == [expected[key] for key in ("stage1_validation", "audit", "manifest")],
            "Export did not derive exclusively from the exact observation seal")
    generated = {rid: row for rid, row in observations.items() if row["generation_status"] == "GENERATED"}
    mapping = export["private_map"]
    require(mapping.get("schema") == "mise.D.blind.annotation.private-map.v1" and mapping.get("for_annotators") is False and
            mapping.get("staffing_status") == annotation_v1.STAFFING and mapping.get("annotator_ids") == [] and
            mapping.get("adjudicator_id") is None and mapping.get("continuation_outcomes_consumed") is False,
            "Private map/public staffing separation failed")
    require(export.get("private_directory_mode") == "0700" and export.get("private_file_modes") == {"private-map.json": "0600", "export_provenance.json": "0600"},
            "Private annotation metadata permissions are not owner-only")
    mapped = mapping.get("records", [])
    require(len(mapped) == len(generated) and {row.get("record_id") for row in mapped} == set(generated), "Private map omits/repeats scientific state")
    opaque = {row.get("opaque_id") for row in mapped}
    require(len(opaque) == len(mapped), "Private opaque ID collision")
    for item in mapped:
        row = generated[item["record_id"]]
        require(all(item.get(key) == row[key] for key in ("boundary", "native_image", "native_image_sha256", "decoded_rgb_sha256", "source_seed")),
                "Private map does not match sealed scientific state")
    packages = export.get("packages", {})
    require(set(packages) == {"annotator_1", "annotator_2"}, "Two independently ordered blank packages required")
    for package in packages.values():
        public, template = package["manifest"], package["template"]
        require(set(public) == {"schema", "records"} and annotation_v1.validate_public_package(public) == opaque,
                "Public package leaks identity or changes blinded population")
        validation = annotation_v2.validate_template_or_response(template, public, package_sha256=package["manifest_sha256"])
        require(validation["annotation_status"] == annotation_v2.UNANSWERED and validation["human_response_provided"] is False and
                template.get("rater_id") is None and template.get("independent_blinded") is False,
                "Prepared package is answered or fabricates a human")
        require(all(all(item.get(field) is None for field in annotation_v2.RESPONSE_FIELDS) for item in template["records"]),
                "Answered uncertainty defaults masquerade as unanswered null fields")
        require(package["rubric"] == annotation_v1.rubric_document(), "Frozen scientific rubric changed")
        require(package.get("image_opaque_ids") == sorted(opaque), "Public image population differs")
        private_index = {row["opaque_id"]: row for row in mapped}
        require(all(row["boundary_definition"] == annotation_v1.BOUNDARY_DEFINITIONS[private_index[row["opaque_id"]]["boundary"]]
                    for row in public["records"]), "Blinded boundary definition does not match source")
    return len(generated)


def validate_final_documents(bundle, *, synthetic):
    """Pure independent metadata checks A–H. Never a live execution permit."""
    require(type(synthetic) is bool and bundle.get("schema") == BUNDLE_SCHEMA and
            bundle.get("purpose") == ("SYNTHETIC_METADATA_ONLY" if synthetic else "SCIENTIFIC"), "Explicit document-validation purpose required")
    _check_history(bundle)
    observations, outcomes, normal = _check_collection(bundle)
    _check_seals(bundle, observations, outcomes)
    image_count = _check_annotations(bundle, observations)
    forbidden = bundle.get("forbidden_work", {})
    require(forbidden.get("counts") == dict.fromkeys(FORBIDDEN_COUNTERS, 0) and forbidden.get("artifacts") == [] and
            forbidden.get("manuscript_changes") == [], "Forbidden inference/effect/episode/projection/manuscript work is present")
    accounting = bundle.get("accounting", {})
    expected = {"schema": ACCOUNTING_SCHEMA, "status": "PASS", "assigned_source_seeds": list(FINAL_SEEDS),
        "ordinary_terminal_count": normal, "recovered_accounting_count": 0, "technical_missing_count": 0,
        "integrity_failure_count": 0, "unattempted_count": 0, "active_assignment": None,
        "generated_branch_count": len(outcomes), "continuation_count": len(outcomes), "duplicate_continuations": 0,
        "learned_gate_calls": 0, "model_inference_calls": 0, "forbidden_counts": dict.fromkeys(FORBIDDEN_COUNTERS, 0),
        "scientific_effect_analysis": False}
    require(all(accounting.get(key) == value for key, value in expected.items()), "Final accounting report differs from independently verified raw metadata")
    return {"schema": SCHEMA, "status": "PASS_SYNTHETIC_FINAL_STATE" if synthetic else "PASS_FINAL_STAGE1_PROVENANCE",
        "purpose": bundle["purpose"], "checks": dict.fromkeys("ABCDEFGH", "PASS"), "assigned_sources": 50,
        "ordinary_terminal_count": normal, "generated_branch_count": len(outcomes), "continuation_count": len(outcomes),
        "duplicate_continuations": 0, "model_inference_calls": 0, "learned_gate_calls": 0,
        "learned_gate_verification": "frozen_schedule_only_authorizer_and_source_zero_inference; optional positive raw counters rejected; no independent learned-gate instrument claimed",
        "annotation_image_count": image_count, "staffing_status": annotation_v1.STAFFING,
        "null_template_verified": True, "observation_outcome_isolation_verified": True,
        "private_map_content_disclosed": False, "checkpoint_payload_opens": 0,
        "model_initializations": 0, "scientific_effect_analysis": False, "forbidden_counts": forbidden["counts"],
        "forbidden_work_verification_scope": "negative canonical artifact and ledger checks, immutable pipeline, source zero-inference declarations, and manuscript Git diff; not an independent process telemetry counter"}


def _metadata_path(value, root):
    """A closed JSON/non-model-namespace guard BEFORE any payload read/hash."""
    path = ledger.path_in_root(value, root)
    require(path.suffix == ".json" and not path.is_relative_to(Path(root).resolve() / "artifacts/models"),
            "Only JSON metadata outside the model payload namespace is accepted")
    return path


def _json(spec, root):
    _metadata_path(spec["path"], root)
    return ledger.read_bound(spec, root=root)


def _describe(path, root):
    path = _metadata_path(path, root)
    return ledger.descriptor(path, root=root)


def _bound(name, root):
    return _describe(ledger.path_in_root(name, root), root)


def _git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def _scan_forbidden(root):
    """Negative artifact checks, NOT independent scientific process telemetry."""
    found = []
    for relative in (authority.RESULTS, seals.DATA_ROOT):
        directory = root / relative
        if not directory.exists(): continue
        for path in directory.rglob("*"):
            relative_parts = path.relative_to(directory).parts
            tokens = tuple(part.lower() for part in relative_parts)
            if any(part in FORBIDDEN_ARTIFACT_PARTS for part in tokens) or any(
                    word in path.name.lower() for word in ("prediction", "inference", "effect_analysis", "effects.json", "d3_projection", "d2_closed_loop")):
                found.append(path.relative_to(root).as_posix())
    sources = root / seals.DATA_ROOT / "sources"
    if sources.exists():
        for path in sources.iterdir():
            name = path.name
            if not (name.startswith("source_") and name[7:].isdigit() and 14001 <= int(name[7:]) <= 14180):
                found.append(path.relative_to(root).as_posix())
    manuscript = _git(root, "diff", "--name-only", BASE, "--", "paper").decode().splitlines()
    manuscript += _git(root, "ls-files", "--others", "--exclude-standard", "--", "paper").decode().splitlines()
    return {"artifacts": sorted(set(found)), "manuscript_changes": manuscript,
            "counts": dict.fromkeys(FORBIDDEN_COUNTERS, 0)}


def _verify_remote_documents(bindings, *, root, head):
    """Two live barriers surround exact committed-byte checks of every file.

    Avoid hundreds of redundant network round trips for the numeric ledger.
    No stored assertion replaces either current live private-remote check.
    """
    def live():
        require(_git(root, "rev-parse", "HEAD").decode().strip() == head, "Local HEAD changed during final verification")
        require(_git(root, "ls-remote", "research", "refs/heads/main").decode().split() == [head, "refs/heads/main"],
                "Live private research/main differs from local HEAD")
    live()
    results, seen = [], set()
    for target in bindings:
        if target["path"] in seen: continue
        seen.add(target["path"])
        _metadata_path(target["path"], root)
        path = ledger.verify_descriptor(target, root=root)
        raw = _git(root, "show", head + ":" + target["path"])
        require(raw == path.read_bytes() and hashlib.sha256(raw).hexdigest() == target["sha256"], "Final metadata not exactly committed: " + target["path"])
        results.append({"descriptor": target, "verification": {"status": "PASS", "commit": head,
            "repository_head": head, "remote_head": head, "path": target["path"],
            "sha256": target["sha256"], "exact_bytes_verified": True}})
    live()
    return results


def _load_sources(state, root):
    sources, raw_bindings = [], []
    for seed in FINAL_SEEDS:
        row = state["final_test"][seed]
        outer = _json(row["parent_exit"], root)
        evidence = outer["evidence"]
        records = _json(evidence["records"], root)
        source = {"seed": seed, "outer": outer, "records": records,
                  "inner_parent": _json(evidence["worker_parent_exit"], root),
                  "completion": _json(evidence["completion"], root), "initial_states": {}, "continuations": []}
        directory = ledger.path_in_root(f"{seals.DATA_ROOT}/sources/source_{seed}", root)
        outcome_directory = directory / "sealed_outcomes"
        source["continuation_filenames"] = sorted(path.name for path in outcome_directory.iterdir()) if outcome_directory.exists() else []
        for record in records["records"]:
            if record["generation_status"] != "GENERATED": continue
            rid = record["record_id"]
            source["initial_states"][rid] = _json(record["physical_record"], root)
            binding = _describe(outcome_directory / f"{rid}.json", root)
            continuation = _json(binding, root)
            trace = _json(continuation["trace_artifact"], root)
            require(isinstance(trace, list) and seals.canonical_hash(trace) == continuation.get("trace_sha256"), "Continuation raw trace hash differs")
            raw_bindings += [binding, continuation["trace_artifact"]]
            source["continuations"].append(continuation)
        sources.append(source)
    return sources, raw_bindings


def _load_annotations(spec, observation_descriptors, root):
    provenance = _json(spec, root)
    private_spec = provenance["private_map"]
    private = ledger.path_in_root(private_spec["path"], root)
    expected_private = root / annotation_v1.PRIVATE_OUTPUT
    require(private == expected_private / "private-map.json", "Private map escaped canonical private directory")
    mapping = _json(private_spec, root)
    remote_bindings, packages = [spec], {}
    public = root / annotation_v1.PUBLIC_OUTPUT
    bound_files = {}
    for item in provenance.get("public_files", []):
        path = ledger.path_in_root(item["path"], root)
        require(path.is_relative_to(public) and path.suffix in {".json", ".png"} and path not in bound_files,
                "Export public file path escaped, repeated or is not approved JSON/PNG")
        ledger.verify_descriptor(item, root=root)
        bound_files[path] = item
    actual = {path for path in public.rglob("*") if path.is_file()}
    require(set(bound_files) == actual, "Unbound public file could expose private content")
    for name in ("annotator_1", "annotator_2"):
        directory = public / name
        entries = {key: _bound(directory / filename, root) for key, filename in
                   (("manifest", "manifest.json"), ("template", "annotation-template.json"), ("rubric", "rubric.json"))}
        for item in entries.values():
            path = root / item["path"]
            require(path in bound_files and bound_files[path]["sha256"] == item["sha256"], "Public metadata missing from export provenance")
        manifest = _json(entries["manifest"], root)
        images = []
        private_index = {row["opaque_id"]: row for row in mapping["records"]}
        for record in manifest["records"]:
            path = ledger.path_in_root(directory / record["native_RGB"], root)
            require(path in bound_files and path == directory / "images" / f"{record['opaque_id']}.png", "Public RGB escaped opaque namespace")
            row = private_index[record["opaque_id"]]
            annotation_v1.native_png(path.read_bytes(), expected_sha256=row["native_image_sha256"], expected_decoded_sha256=row["decoded_rgb_sha256"])
            images.append(record["opaque_id"])
        packages[name] = {key: _json(item, root) for key, item in entries.items()}
        packages[name].update(manifest_sha256=entries["manifest"]["sha256"], image_opaque_ids=sorted(images))
        remote_bindings.extend(entries.values())
    expected_public = {public / name / filename for name in packages for filename in ("manifest.json", "annotation-template.json", "rubric.json")}
    expected_public.update(public / name / row["native_RGB"] for name, item in packages.items() for row in item["manifest"]["records"])
    require(actual == expected_public, "Unexpected public image/metadata file")
    modes = {name: f"0{stat.S_IMODE((expected_private / name).stat().st_mode):03o}" for name in ("private-map.json", "export_provenance.json")}
    return {"provenance": provenance, "private_map": mapping, "packages": packages,
            "private_directory_mode": f"0{stat.S_IMODE(expected_private.stat().st_mode):03o}", "private_file_modes": modes}, remote_bindings


def verify_final_state(*, root=ROOT, publish=False):
    """Read-only final integrity checks; optional additive proof needs permission.

    The present implementation-only phase has no final corpus and must fail the
    completeness gate. No synthetic fixture can call the live publishing path.
    """
    root = Path(root).resolve()
    if publish:
        require(root == ROOT.resolve(), "Synthetic roots cannot publish a live final proof")
        from mise.reviewer_round2_d_stage1_final_test_runtime import authorize_operation
        authorize_operation("PROVENANCE_VERIFY", authority.AUTHORITY, output=root / authority.LEDGER)
    from mise.reviewer_round2_d_stage1_final_test_replay import load_state, validate_stage_order
    state = load_state(root / authority.LEDGER, AUTHORITY_SHA, AUTHORITY_SHA, root=root,
                       review_protocol_sha256=authority.REVIEW_SHA256, verify_remote=True)
    validate_stage_order("PROVENANCE_VERIFY", state)
    require(set(state.get("final_test", {})) == set(FINAL_SEEDS) and state.get("final_seal") and state.get("export"),
            "Final stage is incomplete; this is not FINAL_TEST_COLLECTION_COMPLETE")
    from mise.reviewer_round2_d_stage1_final_test_runtime import read_manifest
    interface = read_manifest(root=root, require_committed=True)
    document, review, path = authority.read_authority(authority.AUTHORITY, root=root, require_remote=True)
    require(authority.sha256(path) == AUTHORITY_SHA, "Stage 1 authority bytes changed")
    require(not _git(root, "diff", "--name-only").strip() and not _git(root, "diff", "--cached", "--name-only").strip(), "Tracked worktree/index must be clean")
    head = _git(root, "rev-parse", "HEAD").decode().strip()
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], cwd=root, capture_output=True).returncode == 0,
            "Current history does not preserve accepted registry freeze")
    final = state["final_seal"]
    observation_specs = {key: final[key] for key in ("manifest", "audit", "stage1_validation")}
    observation = {key: _json(observation_specs[target], root) for key, target in
                   (("manifest", "manifest"), ("audit", "audit"), ("stage1", "stage1_validation"))}
    observation["descriptors"] = observation_specs
    require(final["outcome_seal"]["path"] == f"{seals.DATA_ROOT}/manifests/final_test/continuation_outcome_seal.json" and
            all(final["outcome_seal"]["path"] != spec["path"] for spec in observation_specs.values()), "Outcome seal is not physically separate")
    outcome = _json(final["outcome_seal"], root)
    sources, raw_bindings = _load_sources(state, root)
    # Re-evaluate only metadata identity/denominator checks, not scientific outcomes.
    prior = _json(state["tv_seal"]["manifest"], root)
    prior_stage1 = _json(state["tv_seal"]["stage1_validation"], root)
    checked = seals.validate_population_records(observation["manifest"], "final_test", prior_manifest=prior,
        additional_image_identities=observation["stage1"]["source_image_identities"], prior_image_identities=prior_stage1["source_image_identities"])
    require(all(observation["stage1"].get(key) == value for key, value in checked.items()), "Final observation population audit does not reproduce")
    for item in outcome["records"]:
        for key in ("outcome", "trace"):
            _metadata_path(item[key]["path"], root)
            ledger.verify_descriptor(item[key], root=root)
    for source in observation["manifest"]["source_file_bindings"]:
        for item in source["files"]:
            require("sealed_outcomes" not in Path(item["path"]).parts, "Outcome payload entered observation bindings")
            ledger.verify_descriptor(item, root=root)
    export, export_remote = _load_annotations(state["export"]["export_provenance"], observation_specs, root)
    recovery = state.get("accounting_recovery", {})
    history = {"registry_sha256": state["registry"]["registry"]["sha256"],
        "registry_freeze_commit": state["registry_remote"]["remote_verification_commit"],
        "registry_remote_sequence": state["registry_remote"]["sequence"], "registry_remote_verified": True,
        "fit_order": [[item["cell"], item["fit_seed"]] for item in state["fits"]],
        "ordinary_completed_fit_count": len(state["fits"]), "original_reference_count": state["registry"]["original_reference_count"],
        "train_validation_seal_sha256": {key: state["tv_seal"][key]["sha256"] for key in TV_HASHES},
        "recovery_amendment_sha256": AMENDMENT_SHA, "recovery_adoption_sha256": recovery.get("descriptor", {}).get("sha256"),
        "source_14128_status": state["validation"][14128]["status"],
        "source_14128_outer_exit_code": state["validation"][14128]["original_outer_exit_code"],
        "source_14128_outer_exit_status": state["validation"][14128]["original_outer_exit_status"],
        "source_14128_outer_reap_status": state["validation"][14128]["original_outer_reap_status"],
        "checkpoint_payload_opens": state["final_test_replay"]["checkpoint_payload_opens"],
        "historical_prefix_events": state["final_test_replay"]["historical_prefix_events"]}
    accounting_spec = _bound(ACCOUNTING_PATH, root)
    bundle = {"schema": BUNDLE_SCHEMA, "purpose": "SCIENTIFIC", "authority_sha256": AUTHORITY_SHA,
        "review_protocol_sha256": authority.REVIEW_SHA256, "repository": {"head": head, "remote_head": head, "source_asset_bindings_verified": True},
        "history": history, "source_order": [row["seed"] for row in state["claims"].values() if row["operation"] == "D1_FINAL_TEST_COLLECTION"],
        "active_assignment": state["active"], "stopped": state["stopped"], "sources": sources,
        "observation": observation, "outcome": outcome, "annotations": export,
        "forbidden_work": _scan_forbidden(root), "accounting": _json(accounting_spec, root)}
    report = validate_final_documents(bundle, synthetic=False)
    ledger_bindings = [_describe(root / authority.LEDGER / f"{index:06d}.json", root) for index in range(1, state["events"] + 1)]
    remote_targets = [*observation_specs.values(), final["outcome_seal"], *export_remote, accounting_spec, *ledger_bindings]
    verifications = _verify_remote_documents(remote_targets, root=root, head=head)
    report.update(repository_head=head, remote_head=head, authority_sha256=AUTHORITY_SHA,
        review_protocol_sha256=authority.REVIEW_SHA256, registry_sha256=REGISTRY_SHA, registry_freeze_commit=REGISTRY_FREEZE,
        interface_source_bindings_verified=True, interface_status=interface["status"],
        registry_remote_event=472, exact_remote_bytes_verified=True, remote_bindings=verifications,
        raw_outcome_bindings=raw_bindings, private_mapping_descriptor=_bound(export["provenance"]["private_map"]["path"], root),
        source_14128_lifecycle="RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN", source_14128_outer_exit_status=OUTER_UNKNOWN,
        source_14128_outer_reap_status=OUTER_UNKNOWN, no_new_ledger_event=True)
    if publish:
        report["publication_scope"] = "ADDITIVE_PROOF_SIDECAR_NOT_LEDGER_TRANSITION"
        ledger.write_new(root / PROOF_PATH, report, root=root)
    return report
