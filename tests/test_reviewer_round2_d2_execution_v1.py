"""Synthetic D2 authorization and lifecycle checks; no scientific execution.

Every payload is tiny, explicitly synthetic bytes in an external temporary
directory. Fixed payload hashes are replaced with those synthetic hashes only
inside tests. The real scope, validators, file checks, publication and parent
lifecycle run unchanged; Git, hardware and child processes are simulated.
"""
from __future__ import annotations

from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import builtins
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise import reviewer_round2_d2_execution_authority_v1 as a
from mise import reviewer_round2_d2_execution_runtime_v1 as r


HEAD = "a" * 40
EXECUTOR_SHA = "b" * 64


def synthetic_preparation():
    """Pure structurally valid pending metadata; never real approval."""
    bindings = {key: {"path": value, "sha256": "c" * 64, "bytes": 10}
                for key, value in a.BINDING_PATHS.items()}
    bindings["review_protocol"]["sha256"] = a.REVIEW_SHA
    bindings["model_registry"]["sha256"] = a.REGISTRY_SHA
    models = [{**a.expected_model(panel, fit), "bytes": 20}
              for fit in a.FIT_SEEDS for panel in ("original", "augmented")]
    return a.build_preparation(bindings, {name: "d" * 64 for name in a.OWNED_FILES}, models)


def synthetic_permit(root):
    document = synthetic_preparation()
    document["source_sha256"][r.EVALUATOR] = EXECUTOR_SHA
    return {"document": document, "authority_sha256": "e" * 64,
            "preparation_sha256": "f" * 64, "scope_sha256": a.digest(a.scope()),
            "head": HEAD, "root": str(root)}


def episode(identity, *, rejected_before_step=False):
    severity = {1.0: "clean", 0.5: "moderate", 0.25: "strong"}[identity["contrast"]]
    raw_hash = "1" * 64
    gate_hash = raw_hash if severity == "clean" else "2" * 64
    success = not rejected_before_step
    return {**identity, "seed": identity["environment_seed"], "model_seed": identity["fit_seed"],
            "command": "Set the table.", "generation_status": "GENERATED", "severity": severity,
            "success": success, "controller_done": success,
            "independent_full_task_success": success, "direct_object_write": False,
            "runner_exception": None, "control_steps": 0 if rejected_before_step else 1,
            "controller_failure": "VLA progress gate predicted phase 0" if rejected_before_step else None,
            "evaluation": None if rejected_before_step else {
                "full_task_success": success, "elapsed_s": 1 / 30, "evidence": {"synthetic_test_only": True}},
            "isolation": {"all_gate_raw_inputs_unchanged": True, "all_gate_inputs_disjoint": True,
                          "controller_render_trace": []},
            "decisions": [{"decision_index": 0, "accepted": success,
                           "raw_unchanged_after_inference": True,
                           "image_transform": {"raw_unchanged": True, "disjoint_arrays": True,
                                               "severity": severity,
                                               "factor": None if severity == "clean" else identity["contrast"],
                                               "raw_rgb_sha256": raw_hash, "gate_rgb_sha256": gate_hash}}],
            "decision_count": 1, "vla_decision_count": 1,
            "executor_source_sha256": EXECUTOR_SHA,
            "cleanup": {"status": "CLOSED_ON_NORMAL_RETURN",
                        "proof": "FROZEN_EXECUTOR_RETURNED_AFTER_AUDIT_AND_ENV_CLOSE_FINALLY",
                        "executor_source_sha256": EXECUTOR_SHA}}


class SyntheticAuthorityTree:
    """An actual hash-bound prerequisite tree, wholly outside the repository."""
    def __init__(self, root, stack):
        self.root, self.stack = Path(root), stack
        original_path_in_root = a.path_in_root
        stack.enter_context(patch.object(a, "path_in_root", side_effect=lambda name, root=None:
                                        original_path_in_root(name, self.root if root is None else root)))
        source_names = [*a.OWNED_FILES, r.EVALUATOR]
        for name in source_names:
            self.put(name, ("SYNTHETIC TEST SOURCE " + name).encode())
        asset = a.SUBMODULE + "/synthetic-test-asset.stl"
        self.put(asset, b"SYNTHETIC TEST ASSET; NEVER A SIMULATOR SCENE")
        review = {"source_sha256": {r.EVALUATOR: a.sha256(self.root / r.EVALUATOR)},
                  "asset_sha256": {asset: a.sha256(self.root / asset)}}
        self.put(a.REVIEW, yaml.safe_dump(review).encode())
        stack.enter_context(patch.object(a, "REVIEW_SHA", a.sha256(self.root / a.REVIEW)))
        rows, original_hashes, augmented_hashes = [], {}, {}
        for fit in a.FIT_SEEDS:
            for cell in ("P0", "P1", "V0", "V1", "D2_augmented"):
                stem = f"artifacts/models/reviewer_round2_experiment_d_v1/" + (
                    f"d2_augmented/seed_{fit}" if cell == "D2_augmented" else f"d1/{cell}/seed_{fit}")
                checkpoint, provenance = stem + "/checkpoint.pt", stem + "/training_provenance.json"
                self.put(checkpoint, f"SYNTHETIC NON-MODEL {cell} {fit}".encode())
                self.put(provenance, b'{"synthetic_test_only":true}')
                sha = a.sha256(self.root / checkpoint)
                rows.append({"cell": cell, "fit_seed": fit, "checkpoint_path": checkpoint,
                             "checkpoint_sha256": sha, "training_provenance_path": provenance,
                             "training_provenance_sha256": a.sha256(self.root / provenance)})
                if cell == "D2_augmented":
                    augmented_hashes[fit] = sha
            name = f"artifacts/models/vla_planner_multiseed/seed_{fit}/checkpoint.pt"
            self.put(name, f"SYNTHETIC NON-MODEL ORIGINAL {fit}".encode())
            original_hashes[fit] = a.sha256(self.root / name)
        stack.enter_context(patch.object(a, "ORIGINAL_HASHES", original_hashes))
        stack.enter_context(patch.object(a, "AUGMENTED_HASHES", augmented_hashes))
        registry = {"purpose": "SCIENTIFIC", "test_images_accessed": False, "models": rows,
                    "synthetic_unit_test_only": True}
        self.put(a.REGISTRY, json.dumps(registry).encode())
        stack.enter_context(patch.object(a, "REGISTRY_SHA", a.sha256(self.root / a.REGISTRY)))
        workers = []
        for index in range(6):
            name = f"artifacts/research/synthetic-test-commissioning/worker_{index}/parent_exit.json"
            self.put(name, json.dumps({"exit_code": 0, "worker_reaped": True, "completion_verified": True}).encode())
            workers.append({"parent_exit": name, "sha256": a.sha256(self.root / name)})
        for key, name in a.BINDING_PATHS.items():
            if (self.root / name).exists():
                continue
            value = {"status": "PASS", "workers": workers} if key == "commissioning_report" else {"synthetic_unit_test_only": True}
            if key == "sequencing_amendment":
                value = {"schema": "mise.D2.sequencing-amendment.v1", "status": "PROPOSED_REQUIRES_AUTHOR_APPROVAL",
                         "proposed_exception": "D2_SCIENTIFIC_CLOSED_LOOP_ONLY_WHILE_D1_ANNOTATION_PENDING",
                         "execution_authorized": False, "d1_annotation_freeze_before_inference": True,
                         "d1_primary_analysis_requires_annotations": True, "d2_effect_analysis_authorized": False,
                         "d3_projection_authorized": False, "queue_sha256": a.digest(a.queue())}
            self.put(name, json.dumps(value).encode())
        bindings = {key: a.descriptor(name, self.root) for key, name in a.BINDING_PATHS.items()}
        sources = {**review["source_sha256"], **review["asset_sha256"],
                   **{name: a.sha256(self.root / name) for name in a.OWNED_FILES}}
        models = []
        for fit in a.FIT_SEEDS:
            for panel in ("original", "augmented"):
                model = a.expected_model(panel, fit)
                models.append({**model, "bytes": (self.root / model["path"]).stat().st_size})
        self.preparation = a.build_preparation(bindings, sources, models)
        self.put(a.PREPARATION, yaml.safe_dump(self.preparation).encode())
        self.preparation_sha = a.sha256(self.root / a.PREPARATION)
        self.approval = {"schema": "mise.D2.author-approval.v1", "explicit_approval": True,
                         "approved_operations": ["D2_SCIENTIFIC_CLOSED_LOOP"],
                         "scope_sha256": a.digest(a.scope()), "preparation_sha256": self.preparation_sha,
                         "sequencing_amendment_sha256": bindings["sequencing_amendment"]["sha256"],
                         "source_text_utf8_exact": "SYNTHETIC UNIT TEST ONLY. This text grants no real authorization."}
        self.approval["source_text_sha256"] = hashlib.sha256(self.approval["source_text_utf8_exact"].encode()).hexdigest()
        self.host = {"synthetic_unit_test_only": True, "osmesa_library": "SYNTHETIC_OSMESA", "gpu_inventory": "SYNTHETIC_GPU"}
        self.attestation = {"schema": "mise.D2.readiness-attestation.v1", "status": "VERIFIED_FOR_D2",
                            "preparation_sha256": self.preparation_sha,
                            "checks": {key: True for key in a.READINESS_FLAGS},
                            "minimum_free_bytes": a.RUNTIME["minimum_free_bytes"],
                            "backup_evidence": "SYNTHETIC TEST BACKUP METADATA",
                            "backup_capacity_bytes": 6_000_000_000,
                            "backup_location_type": "off_host", "backup_access_verified": True,
                            "existing_artifacts_preserved": True,
                            "backup_destination": "SYNTHETIC TEST DESTINATION",
                            "annotator_access_isolation_evidence": "SYNTHETIC TEST ISOLATION METADATA",
                            "host_environment": self.host, "host_environment_sha256": a.digest(self.host),
                            "verified_at_utc": datetime.now(timezone.utc).isoformat()}
        self.approval_path = "artifacts/research/reviewer_round2_d2_synthetic_test_approval.json"
        self.attestation_path = "artifacts/research/reviewer_round2_d2_synthetic_test_readiness.json"
        self.document = deepcopy(self.preparation)
        self.document.update(schema="mise.D2.execution-authority.v1", status="APPROVED_D2_ONLY",
                             readiness={key: True for key in a.READINESS_FLAGS})
        self.document["permissions"]["d2_scientific_closed_loop_authorized"] = True
        self.save_approval()
        self.save_attestation()
        self.save_authority()
        stack.enter_context(patch.object(a, "_git", side_effect=self.git))
        stack.enter_context(patch.object(a, "environment_metadata", return_value={"python": a.RUNTIME["python"], "packages": a.RUNTIME["packages"]}))
        stack.enter_context(patch.object(a, "host_environment", return_value=self.host))
        stack.enter_context(patch.object(a.shutil, "disk_usage", return_value=SimpleNamespace(free=6_000_000_000)))

    def put(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def save_approval(self):
        self.put(self.approval_path, json.dumps(self.approval).encode())
        self.document["approval"] = a.descriptor(self.approval_path, self.root)

    def save_attestation(self):
        self.put(self.attestation_path, json.dumps(self.attestation).encode())
        self.document["readiness_attestation"] = a.descriptor(self.attestation_path, self.root)

    def save_authority(self):
        self.put(a.AUTHORITY, yaml.safe_dump(self.document).encode())

    def git(self, root, *args):
        if args == ("remote", "get-url", "research"):
            return b"https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git\n"
        if args == ("branch", "--show-current"):
            return b"main\n"
        if args == ("rev-parse", "HEAD"):
            return ((a.SUBMODULE_COMMIT if Path(root) == self.root / a.SUBMODULE else HEAD) + "\n").encode()
        if args == ("ls-tree", HEAD, "--", a.SUBMODULE):
            return f"160000 commit {a.SUBMODULE_COMMIT}\t{a.SUBMODULE}\n".encode()
        if args[:2] == ("merge-base", "--is-ancestor"):
            return b""
        if args[:2] == ("ls-remote", "--exit-code"):
            return (HEAD + "\trefs/heads/main\n").encode()
        if args[0] == "show":
            return (Path(root) / args[1].split(":", 1)[1]).read_bytes()
        raise AssertionError(f"Unexpected simulated Git operation: {args}")


class ScopeTests(unittest.TestCase):
    def test_pending_preparation_has_exact_scope_and_no_permissions(self):
        doc = synthetic_preparation()
        self.assertIs(a.validate_document(doc, approved=False), doc)
        self.assertFalse(any(doc["permissions"].values()))
        self.assertIsNone(doc["approval"])

    def test_queue_is_exact_unique_900_cells_in_registered_order(self):
        cells = a.queue()
        self.assertEqual(len(cells), 900)
        self.assertEqual(len({a.digest(cell) for cell in cells}), 900)
        self.assertEqual(cells[:4], [
            {"environment_seed": 15001, "fit_seed": 42, "panel": "original", "contrast": 1.0},
            {"environment_seed": 15001, "fit_seed": 42, "panel": "original", "contrast": .5},
            {"environment_seed": 15001, "fit_seed": 42, "panel": "original", "contrast": .25},
            {"environment_seed": 15001, "fit_seed": 42, "panel": "augmented", "contrast": 1.0}])
        self.assertEqual(cells[-1], {"environment_seed": 15030, "fit_seed": 7777, "panel": "augmented", "contrast": .25})

    def test_pending_document_cannot_pass_approved_validation(self):
        with self.assertRaises(PermissionError):
            a.validate_document(synthetic_preparation(), approved=True)

    def test_changed_population_order_output_budget_or_factors_are_denied(self):
        alternatives = {"environment_seeds": list(range(15002, 15032)), "fit_seeds": list(reversed(a.FIT_SEEDS)),
                        "panels": ["augmented", "original"], "contrast_factors": [1., .25, .5],
                        "assigned_episodes": 899, "output_root": "artifacts/research/other",
                        "control_step_budget": 7501, "order": "reordered", "no_retry_or_resume": False}
        for key, value in alternatives.items():
            doc = synthetic_preparation(); doc["scope"][key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_generic_and_later_stage_permissions_cannot_be_enabled(self):
        for flag in a.FALSE_FLAGS:
            doc = synthetic_preparation(); doc["permissions"][flag] = True
            with self.subTest(flag=flag), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_extra_permission_or_scope_field_is_denied(self):
        for key in ("permissions", "scope"):
            doc = synthetic_preparation(); doc[key]["unexpected"] = False
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_integer_boolean_substitutions_are_rejected(self):
        for location, key, replacement in (("permissions", "execution_authorized", 0),
                                            ("scope", "controller_RGB_unchanged", 1),
                                            ("runtime", "parallel_workers", True)):
            doc = synthetic_preparation(); doc[location][key] = replacement
            with self.subTest(location=location), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_deadline_device_precision_and_parallelism_cannot_change(self):
        for key, value in (("worker_deadline_seconds", 901), ("device", "cpu"), ("native_bf16_required", False), ("parallel_workers", 2)):
            doc = synthetic_preparation(); doc["runtime"][key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_each_selected_checkpoint_pin_is_enforced(self):
        for index in range(10):
            doc = synthetic_preparation(); doc["models"][index]["sha256"] = "0" * 64
            with self.subTest(index=index), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_missing_duplicate_or_reordered_models_are_denied(self):
        for mode in ("missing", "duplicate", "reorder"):
            doc = synthetic_preparation()
            if mode == "missing": doc["models"].pop()
            elif mode == "duplicate": doc["models"][1] = deepcopy(doc["models"][0])
            else: doc["models"].reverse()
            with self.subTest(mode=mode), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_missing_source_binding_or_changed_protocol_registry_pin_is_denied(self):
        for key in ("source", "review_protocol", "model_registry"):
            doc = synthetic_preparation()
            if key == "source": del doc["source_sha256"][a.OWNED_FILES[0]]
            else: doc["bindings"][key]["sha256"] = "0" * 64
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_document(doc, approved=False)

    def test_path_traversal_absolute_and_symlink_are_denied(self):
        with tempfile.TemporaryDirectory(prefix="mise-d2-path-test-") as tmp:
            root = Path(tmp); (root / "link").symlink_to(root)
            for name in ("../outside", "/absolute", "link/file", "a/../b"):
                with self.subTest(name=name), self.assertRaises(PermissionError):
                    a.path_in_root(name, root)


class ActualGuardTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix="mise-d2-guard-test-")))
        self.tree = SyntheticAuthorityTree(self.root, self.stack)

    def test_actual_guard_accepts_exact_synthetic_approved_tree_without_scientific_imports(self):
        before = set(sys.modules)
        real_import = builtins.__import__
        def import_guard(name, *args, **kwargs):
            if name.split(".")[0] in {"torch", "torchvision", "mujoco"} or name.startswith("mise.learning"):
                raise AssertionError("Scientific import attempted during metadata guard: " + name)
            return real_import(name, *args, **kwargs)
        with patch.object(builtins, "__import__", side_effect=import_guard):
            result = a.authorize_execution(self.root)
        self.assertEqual(result["head"], HEAD)
        self.assertEqual(result["root"], str(self.root))
        self.assertEqual(result["scope_sha256"], a.digest(a.scope()))
        self.assertFalse((self.root / a.OUTPUT).exists())
        self.assertFalse({"torch", "mujoco", "mise.learning.vla_runtime"} & (set(sys.modules) - before))

    def test_readonly_pending_check_never_reads_payloads(self):
        (self.root / a.AUTHORITY).unlink()
        with patch.object(a, "verify_bound_science", side_effect=AssertionError("payload access")):
            result = a.check_preparation(self.root)
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["payloads_or_human_responses_read"])
        self.assertEqual(result["scientific_workers_launched"], 0)

    def test_no_approved_authority_fails_before_output_and_scientific_checks(self):
        (self.root / a.AUTHORITY).unlink()
        with patch.object(a, "verify_bound_science", side_effect=AssertionError("premature payload access")):
            with self.assertRaises(PermissionError): a.authorize_execution(self.root)
        self.assertFalse((self.root / a.OUTPUT).exists())

    def test_preparation_renamed_as_authority_is_still_denied(self):
        self.tree.put(a.AUTHORITY, yaml.safe_dump(self.tree.preparation).encode())
        with self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_approval_must_match_source_text_preparation_scope_and_amendment(self):
        original = deepcopy(self.tree.approval)
        for key in ("source_text_sha256", "preparation_sha256", "scope_sha256", "sequencing_amendment_sha256"):
            self.tree.approval = deepcopy(original); self.tree.approval[key] = "0" * 64
            self.tree.save_approval(); self.tree.save_authority()
            with self.subTest(key=key), self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_approval_does_not_grant_extra_operation(self):
        self.tree.approval["approved_operations"].append("D1_FINAL_TEST_MODEL_INFERENCE")
        self.tree.save_approval(); self.tree.save_authority()
        with self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_each_readiness_flag_is_required(self):
        for key in a.READINESS_FLAGS:
            document = deepcopy(self.tree.document); document["readiness"][key] = False
            with self.subTest(key=key), self.assertRaises(PermissionError): a.validate_document(document, approved=True)

    def test_stale_future_naive_or_missing_attestation_time_fails(self):
        for value in ((datetime.now(timezone.utc) - timedelta(hours=49)).isoformat(),
                      (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                      datetime.now().isoformat(), "invalid", None):
            attestation = deepcopy(self.tree.attestation)
            if value is None: del attestation["verified_at_utc"]
            else: attestation["verified_at_utc"] = value
            with self.subTest(value=value), self.assertRaises(PermissionError):
                a.validate_attestation(attestation, self.tree.preparation_sha)

    def test_missing_backup_or_annotator_isolation_evidence_fails(self):
        for key in ("backup_evidence", "annotator_access_isolation_evidence"):
            value = deepcopy(self.tree.attestation); value[key] = " "
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_attestation(value, self.tree.preparation_sha)

    def test_host_binding_backup_capacity_and_access_cannot_be_fabricated_by_flags(self):
        changes = {"backup_capacity_bytes": 0, "backup_location_type": "same_directory",
                   "backup_access_verified": False, "existing_artifacts_preserved": False,
                   "host_environment_sha256": "0" * 64}
        for key, replacement in changes.items():
            value = deepcopy(self.tree.attestation); value[key] = replacement
            with self.subTest(key=key), self.assertRaises(PermissionError):
                a.validate_attestation(value, self.tree.preparation_sha)

    def test_changed_actual_host_or_missing_renderer_is_denied(self):
        for host in ({**self.tree.host, "gpu_inventory": "CHANGED_GPU"}, {**self.tree.host, "osmesa_library": None}):
            with self.subTest(host=host), patch.object(a, "host_environment", return_value=host), self.assertRaises(PermissionError):
                a.authorize_execution(self.root)

    def test_changed_submodule_gitlink_or_head_is_denied(self):
        original = self.tree.git
        for fault in ("gitlink", "head"):
            def git(root, *args):
                if fault == "gitlink" and args[0] == "ls-tree": return b"160000 commit 0000000000000000000000000000000000000000\tvendor/SO-ARM100\n"
                if fault == "head" and Path(root) == self.root / a.SUBMODULE and args == ("rev-parse", "HEAD"): return b"0000000000000000000000000000000000000000\n"
                return original(root, *args)
            with self.subTest(fault=fault), patch.object(a, "_git", side_effect=git), self.assertRaises(PermissionError):
                a.authorize_execution(self.root)

    def test_worker_revalidation_requires_bound_parent_proof_and_selected_checkpoint(self):
        permit = a.authorize_execution(self.root)
        self.assertIs(a.revalidate_worker(permit, a.queue()[0]), permit)
        bad = deepcopy(permit); bad.pop("full_input_verification")
        with self.assertRaises(PermissionError): a.revalidate_worker(bad, a.queue()[0])
        self.tree.put(permit["document"]["models"][0]["path"], b"CHANGED SYNTHETIC CHECKPOINT")
        with self.assertRaises(PermissionError): a.revalidate_worker(permit, a.queue()[0])

    def test_changed_source_bytes_stop_actual_guard(self):
        self.tree.put(a.OWNED_FILES[0], b"CHANGED SYNTHETIC SOURCE")
        with self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_changed_selected_checkpoint_bytes_stop_actual_guard(self):
        self.tree.put(self.tree.document["models"][0]["path"], b"CHANGED SYNTHETIC CHECKPOINT")
        with self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_changed_training_provenance_stops_actual_guard(self):
        registry = json.loads((self.root / a.REGISTRY).read_text())
        self.tree.put(registry["models"][0]["training_provenance_path"], b"CHANGED SYNTHETIC PROVENANCE")
        with self.assertRaises(PermissionError): a.authorize_execution(self.root)

    def test_changed_committed_authority_remote_or_wrong_repository_fails(self):
        original = self.tree.git
        for fault in ("remote", "repository", "committed"):
            def git(root, *args):
                if fault == "remote" and args[0] == "ls-remote": return (("0" * 40) + "\trefs/heads/main\n").encode()
                if fault == "repository" and args[:2] == ("remote", "get-url"): return b"https://github.com/arslanabdulghaffar/mise-soul-stacks.git\n"
                if fault == "committed" and args == ("show", f"{HEAD}:{a.AUTHORITY}"): return b"different committed authority"
                return original(root, *args)
            with self.subTest(fault=fault), patch.object(a, "_git", side_effect=git), self.assertRaises(PermissionError):
                a.authorize_execution(self.root)

    def test_host_version_and_storage_mismatch_fail(self):
        with patch.object(a, "environment_metadata", return_value={}), self.assertRaises(PermissionError):
            a.authorize_execution(self.root)
        with patch.object(a.shutil, "disk_usage", return_value=SimpleNamespace(free=0)), self.assertRaises(PermissionError):
            a.authorize_execution(self.root)


class EpisodeAndPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-d2-episode-test-"); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.root.chmod(0o700)
        self.permit = synthetic_permit(self.root)
        self.cell = a.queue()[0]; self.identity = r.cell_identity(self.cell, 0, self.permit)

    def test_valid_synthetic_episode_and_early_gate_stop_are_accepted(self):
        self.assertTrue(r.validate_episode(episode(self.identity), self.identity))
        self.assertTrue(r.validate_episode(episode(self.identity, rejected_before_step=True), self.identity))

    def test_all_three_frozen_contrast_paths_validate(self):
        for index in range(3):
            identity = r.cell_identity(a.queue()[index], index, self.permit)
            with self.subTest(index=index): self.assertTrue(r.validate_episode(episode(identity), identity))

    def test_missing_or_unknown_success_boolean_and_evaluator_are_denied(self):
        for key in ("success", "controller_done", "independent_full_task_success", "direct_object_write"):
            value = episode(self.identity); value[key] = None
            with self.subTest(key=key), self.assertRaises(PermissionError): r.validate_episode(value, self.identity)
        value = episode(self.identity); value["evaluation"] = None
        with self.assertRaises(PermissionError): r.validate_episode(value, self.identity)

    def test_evaluator_success_time_and_evidence_are_independently_validated(self):
        for key, replacement in (("full_task_success", False), ("full_task_success", None),
                                 ("elapsed_s", float("nan")), ("elapsed_s", -1), ("evidence", None)):
            value = episode(self.identity); value["evaluation"][key] = replacement
            with self.subTest(key=key, replacement=replacement), self.assertRaises(PermissionError):
                r.validate_episode(value, self.identity)

    def test_wrong_checkpoint_budget_direct_write_and_cleanup_are_denied(self):
        for key, replacement in (("checkpoint_sha256", "0" * 64), ("control_steps", 7501),
                                 ("direct_object_write", True), ("runner_exception", "synthetic failure"),
                                 ("success", False), ("cleanup", {})):
            value = episode(self.identity); value[key] = replacement
            with self.subTest(key=key), self.assertRaises(PermissionError): r.validate_episode(value, self.identity)

    def test_isolation_contrast_and_clean_pixel_corruption_are_denied(self):
        for mutation in ("raw", "disjoint", "factor", "hash", "severity"):
            value = episode(self.identity)
            if mutation == "raw": value["isolation"]["all_gate_raw_inputs_unchanged"] = False
            elif mutation == "disjoint": value["decisions"][0]["image_transform"]["disjoint_arrays"] = False
            elif mutation == "factor": value["decisions"][0]["image_transform"]["factor"] = .5
            elif mutation == "hash": value["decisions"][0]["image_transform"]["gate_rgb_sha256"] = "2" * 64
            else: value["severity"] = "strong"
            with self.subTest(mutation=mutation), self.assertRaises(PermissionError): r.validate_episode(value, self.identity)

    def test_decision_after_rejection_is_denied(self):
        value = episode(self.identity, rejected_before_step=True)
        decision = deepcopy(value["decisions"][0]); decision.update(decision_index=1, accepted=True)
        value["decisions"].append(decision); value["decision_count"] = value["vla_decision_count"] = 2
        with self.assertRaises(PermissionError): r.validate_episode(value, self.identity)

    def test_cell_order_and_out_of_population_are_denied(self):
        with self.assertRaises(PermissionError): r.cell_identity(a.queue()[1], 0, self.permit)
        for change in ({"environment_seed": 15031}, {"fit_seed": 999}, {"contrast": .8}):
            with self.subTest(change=change), self.assertRaises(PermissionError): r.cell_name({**self.cell, **change})

    def test_private_publication_is_exclusive_and_owner_only(self):
        path = self.root / "record.json"
        descriptor = r.write_new(path, {"synthetic": True})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(r.verify_file(self.root, descriptor), {"synthetic": True})
        with self.assertRaises(FileExistsError): r.write_new(path, {"synthetic": False})
        self.assertEqual(r.read_private(path), {"synthetic": True})

    def test_corrupt_artifact_hash_path_and_permissions_are_denied(self):
        path = self.root / "record.json"; descriptor = r.write_new(path, {"synthetic": True})
        with self.assertRaises(PermissionError): r.verify_file(self.root, {**descriptor, "sha256": "0" * 64})
        with self.assertRaises(PermissionError): r.verify_file(self.root, {**descriptor, "filename": "../outside"})
        path.chmod(0o644)
        with self.assertRaises(PermissionError): r.read_private(path)

    def completion(self, directory):
        r.write_new(directory / "started.json", {"identity": self.identity, "pid": FakeProcess.pid, "parent_pid": os.getpid()})
        bound = r.write_new(directory / "episode.json", episode(self.identity))
        r.write_new(directory / "completion.json", {"identity": self.identity, "status": "COMPLETE", "episode": bound, "environment_closed": True})

    def test_completion_hashes_identity_and_failure_markers_are_checked(self):
        r.write_new(self.root / "claim.json", {"identity": self.identity, "no_retry": True})
        self.completion(self.root)
        self.assertIn("episode", r.verify_completion(self.root, self.identity, executor_sha256=EXECUTOR_SHA))
        r.write_new(self.root / "technical_timeout.json", {"synthetic": True})
        with self.assertRaises(PermissionError): r.verify_completion(self.root, self.identity, executor_sha256=EXECUTOR_SHA)

    def test_stale_completion_wrong_worker_pid_and_changed_episode_are_denied(self):
        r.write_new(self.root / "claim.json", {"identity": self.identity, "no_retry": True, "parent_pid": os.getpid()})
        self.completion(self.root)
        with self.assertRaises(PermissionError):
            r.verify_completion(self.root, self.identity, executor_sha256=EXECUTOR_SHA,
                                worker_pid=42, parent_pid=os.getpid())
        with self.assertRaises(PermissionError):
            r.verify_completion(self.root, {**self.identity, "assignment_index": 1}, executor_sha256=EXECUTOR_SHA)
        (self.root / "episode.json").write_text('{"corrupted_synthetic_test":true}')
        with self.assertRaises(PermissionError): r.verify_completion(self.root, self.identity, executor_sha256=EXECUTOR_SHA)

    def test_standalone_worker_or_wrong_parent_handshake_is_denied_before_science(self):
        with self.assertRaises(PermissionError): r.worker(-1, -1)
        read_fd, write_fd = os.pipe()
        with os.fdopen(write_fd, "w") as stream:
            json.dump({"parent_pid": -1, "worker_pid": os.getpid(), "token": "x" * 64}, stream)
        with patch.object(r, "bind_parent_lifetime", side_effect=AssertionError("invalid worker lifetime")), \
             patch.object(a, "authorize_execution", side_effect=AssertionError("invalid worker authority")):
            with self.assertRaises(PermissionError): r.worker(0, read_fd)


class FakeProcess:
    """Pipe-aware fake child; no process or scientific code is created."""
    pid = 99999999

    def __init__(self, read_fd, first_wait=None, complete=None, final_code=0):
        self.read_fd = os.dup(read_fd)
        self.first_wait, self.complete, self.final_code = first_wait, complete, final_code
        self.returncode = None; self.waits = 0

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.waits += 1
        if self.waits == 1:
            with os.fdopen(self.read_fd, "r") as stream: self.handshake = json.load(stream)
            if self.complete is not None: self.complete()
            if self.first_wait is not None: raise self.first_wait
        self.returncode = self.final_code
        return self.returncode


class ParentLifecycleTests(unittest.TestCase):
    completion = EpisodeAndPublicationTests.completion

    def setUp(self):
        EpisodeAndPublicationTests.setUp(self)
        r.write_new(self.root / "preflight.json", self.permit)

    def spawn(self, directory, *, failure=None, final_code=0, publish=True):
        processes = []
        def factory(*args, **kwargs):
            process = FakeProcess(kwargs["pass_fds"][0], first_wait=failure,
                                  complete=(lambda: self.completion(directory)) if publish else None,
                                  final_code=final_code)
            processes.append(process)
            self.assertTrue(kwargs["start_new_session"])
            return process
        return processes, factory

    def test_successful_child_has_durable_reap_and_bound_completion(self):
        directory = self.root / "cell"; processes, factory = self.spawn(directory)
        with patch.object(r.subprocess, "Popen", side_effect=factory):
            receipt = r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(parent["status"], "GENERATED")
        self.assertTrue(parent["worker_reaped"] and parent["completion_verified"])
        self.assertEqual(receipt["parent_exit"]["sha256"], a.sha256(directory / "parent_exit.json"))
        self.assertGreaterEqual(processes[0].waits, 2)

    def test_parent_receipt_binds_fsynced_stdout_and_stderr_bytes(self):
        directory = self.root / "cell"; _, original_factory = self.spawn(directory)
        actual_fsync, synced_logs = os.fsync, []

        def factory(*args, **kwargs):
            kwargs["stdout"].write(b"synthetic child output\n")
            kwargs["stderr"].write(b"synthetic child diagnostic\n")
            return original_factory(*args, **kwargs)

        def fsync(fd):
            target = os.readlink(f"/proc/self/fd/{fd}")
            if target.endswith(("/stdout.log", "/stderr.log")):
                synced_logs.append(Path(target).name)
            return actual_fsync(fd)

        with patch.object(r.subprocess, "Popen", side_effect=factory), \
             patch.object(r.os, "fsync", side_effect=fsync):
            r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(synced_logs, ["stdout.log", "stderr.log"])
        self.assertEqual(set(parent["logs"]), {"stdout.log", "stderr.log"})
        for name, descriptor in parent["logs"].items():
            self.assertEqual(descriptor, {"sha256": a.sha256(directory / name),
                                          "bytes": (directory / name).stat().st_size})
            self.assertGreater(descriptor["bytes"], 0)

    def test_log_fsync_failure_denies_even_a_valid_reaped_completion(self):
        directory = self.root / "cell"; _, factory = self.spawn(directory)
        actual_fsync = os.fsync

        def fsync(fd):
            if os.readlink(f"/proc/self/fd/{fd}").endswith("/stderr.log"):
                raise OSError("synthetic log durability failure")
            return actual_fsync(fd)

        with patch.object(r.subprocess, "Popen", side_effect=factory), \
             patch.object(r.os, "fsync", side_effect=fsync):
            with self.assertRaises(PermissionError):
                r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertTrue(parent["worker_reaped"])
        self.assertEqual(parent["exit_code"], 0)
        self.assertEqual(parent["status"], "INTEGRITY_FAILURE")
        self.assertFalse(parent["completion_verified"])
        self.assertIsNone(parent["verified"])
        self.assertIn("LOG_DURABILITY_UNCONFIRMED", parent["error"])
        self.assertTrue((directory / "completion.json").is_file())

    def test_missing_or_unsafe_spawned_worker_log_stops_parent_publication(self):
        for corruption in ("missing", "world_readable", "hardlink", "symlink"):
            with self.subTest(corruption=corruption):
                directory = self.root / corruption
                _, original_factory = self.spawn(directory)

                def factory(*args, **kwargs):
                    process = original_factory(*args, **kwargs)
                    complete = process.complete

                    def corrupt_log():
                        complete()
                        path = directory / "stderr.log"
                        if corruption == "missing": path.unlink()
                        elif corruption == "world_readable": path.chmod(0o644)
                        elif corruption == "hardlink": os.link(path, directory / "duplicate.log")
                        else:
                            path.rename(directory / "actual.log")
                            path.symlink_to(directory / "actual.log")
                    process.complete = corrupt_log
                    return process

                with patch.object(r.subprocess, "Popen", side_effect=factory):
                    with self.assertRaises(PermissionError):
                        r.run_cell(self.permit, self.cell, 0, directory)
                parent = r.read_private(directory / "parent_exit.json")
                self.assertEqual(parent["status"], "INTEGRITY_FAILURE")
                self.assertTrue(parent["worker_reaped"])
                self.assertFalse(parent["completion_verified"])
                self.assertIn("LOG_DURABILITY_UNCONFIRMED", parent["error"])

    def test_timeout_cannot_succeed_even_if_cleanup_returns_exit_zero_and_completion_exists(self):
        directory = self.root / "cell"
        processes, factory = self.spawn(directory, failure=subprocess.TimeoutExpired("synthetic-worker", 900))
        with patch.object(r.subprocess, "Popen", side_effect=factory), patch.object(r.os, "killpg") as kill:
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(parent["exit_code"], 0)
        self.assertEqual(parent["status"], "TECHNICAL_MISSING")
        self.assertTrue(parent["timed_out"] and parent["worker_reaped"])
        self.assertFalse(parent["completion_verified"])
        kill.assert_any_call(processes[0].pid, signal.SIGTERM)

    def test_spawn_failure_is_retained_without_false_reap(self):
        directory = self.root / "cell"
        with patch.object(r.subprocess, "Popen", side_effect=OSError("synthetic spawn failure")):
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(parent["status"], "INTEGRITY_FAILURE")
        self.assertIsNone(parent["worker_pid"]); self.assertIsNone(parent["exit_code"])
        self.assertFalse(parent["worker_reaped"] or parent["completion_verified"])

    def test_pipe_creation_failure_still_records_claim_and_failed_parent_exit(self):
        directory = self.root / "cell"
        with patch.object(r.os, "pipe", side_effect=OSError("synthetic descriptor exhaustion")), \
             patch.object(r.subprocess, "Popen", side_effect=AssertionError("spawn after pipe failure")):
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        self.assertTrue((directory / "claim.json").is_file())
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(parent["status"], "INTEGRITY_FAILURE")
        self.assertFalse(parent["worker_reaped"])
        self.assertIsNone(parent["worker_pid"])

    def test_reap_failure_preserves_unknown_exit_and_escalates_process_group(self):
        directory = self.root / "cell"
        processes, original_factory = self.spawn(directory, failure=subprocess.TimeoutExpired("synthetic", 900), publish=False)
        def factory(*args, **kwargs):
            process = original_factory(*args, **kwargs)
            original_wait = process.wait
            def wait(timeout=None):
                if process.waits == 0: return original_wait(timeout)
                process.waits += 1
                raise subprocess.TimeoutExpired("synthetic-unreaped-child", timeout)
            process.wait = wait
            return process
        with patch.object(r.subprocess, "Popen", side_effect=factory), patch.object(r.os, "killpg") as kill:
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertFalse(parent["worker_reaped"] or parent["completion_verified"])
        self.assertIsNone(parent["exit_code"])
        self.assertTrue(parent["cleanup_errors"])
        self.assertIn("PARENT_REAP_INCOMPLETE", parent["error"])
        kill.assert_any_call(processes[0].pid, signal.SIGTERM)
        kill.assert_any_call(processes[0].pid, signal.SIGKILL)

    def test_parent_interrupt_reaps_child_and_preserves_failure(self):
        directory = self.root / "cell"; processes, factory = self.spawn(directory, failure=KeyboardInterrupt(), publish=False)
        with patch.object(r.subprocess, "Popen", side_effect=factory), patch.object(r.os, "killpg") as kill:
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertTrue(parent["interrupted"] and parent["worker_reaped"])
        self.assertEqual(parent["status"], "INTEGRITY_FAILURE")
        kill.assert_any_call(processes[0].pid, signal.SIGTERM)

    def test_native_failure_does_not_become_a_physical_task_result(self):
        directory = self.root / "cell"; _, factory = self.spawn(directory, final_code=-11, publish=False)
        with patch.object(r.subprocess, "Popen", side_effect=factory):
            with self.assertRaises(PermissionError): r.run_cell(self.permit, self.cell, 0, directory)
        parent = r.read_private(directory / "parent_exit.json")
        self.assertEqual(parent["exit_code"], -11)
        self.assertTrue(parent["worker_reaped"])
        self.assertFalse((directory / "episode.json").exists())

    def test_duplicate_cell_cannot_be_retried_or_overwritten(self):
        directory = self.root / "cell"; _, factory = self.spawn(directory)
        with patch.object(r.subprocess, "Popen", side_effect=factory): r.run_cell(self.permit, self.cell, 0, directory)
        before = a.sha256(directory / "parent_exit.json")
        with patch.object(r.subprocess, "Popen", side_effect=AssertionError("retry spawned")):
            with self.assertRaises(FileExistsError): r.run_cell(self.permit, self.cell, 0, directory)
        self.assertEqual(before, a.sha256(directory / "parent_exit.json"))

    def test_execute_unauthorized_fails_before_output_claim_or_spawn(self):
        with patch.object(a, "authorize_execution", side_effect=PermissionError("unapproved")), \
             patch.object(r.subprocess, "Popen", side_effect=AssertionError("unauthorized spawn")), \
             patch.object(r, "private_directory", side_effect=AssertionError("unauthorized output")):
            with self.assertRaises(PermissionError): r.execute()

    def test_existing_output_forbids_resume(self):
        output = self.root / a.OUTPUT; output.mkdir(parents=True)
        with patch.object(a, "authorize_execution", return_value=self.permit), \
             patch.object(r, "run_cell", side_effect=AssertionError("resume attempted")):
            with self.assertRaises(PermissionError): r.execute()

    def test_first_failed_cell_stops_queue_with_no_replacement(self):
        (self.root / a.OUTPUT).parent.mkdir(parents=True)
        authority_path = self.root / a.AUTHORITY
        authority_path.parent.mkdir(parents=True)
        authority_path.write_text("SYNTHETIC TEST AUTHORITY BYTES")
        self.permit["authority_sha256"] = a.sha256(authority_path)
        with patch.object(a, "authorize_execution", return_value=self.permit), \
             patch.object(a, "revalidate_worker", return_value=self.permit), \
             patch.object(r, "run_cell", side_effect=PermissionError("synthetic failed cell")) as run_cell, \
             redirect_stdout(io.StringIO()):
            with self.assertRaises(PermissionError): r.execute()
        self.assertEqual(run_cell.call_count, 1)
        stopped = r.read_private(self.root / a.OUTPUT / "run-stopped.json")
        self.assertEqual((stopped["assigned"], stopped["attempted"], stopped["completed"]), (900, 1, 0))
        self.assertTrue(stopped["no_retry_or_resume"])
        self.assertFalse((self.root / a.OUTPUT / "run-completed.json").exists())

    def start_metadata(self):
        events = r.private_directory(self.root / "events", create=True)
        r.write_new(self.root / "run-started.json", {"status": "STARTED", "assigned": 900,
            "authority_sha256": self.permit["authority_sha256"], "scope_sha256": self.permit["scope_sha256"],
            "matrix_sha256": a.digest(a.queue()), "preflight_sha256": a.sha256(self.root / "preflight.json")})
        return events

    def prefix_one(self):
        events = self.start_metadata()
        directory = self.root / r.cell_name(self.cell)
        _, factory = self.spawn(directory)
        with patch.object(r.subprocess, "Popen", side_effect=factory):
            receipt = r.run_cell(self.permit, self.cell, 0, directory)
        event = {"sequence": 1, "previous_sha256": None, **receipt}
        r.write_new(events / "000001.json", event)
        r.private_directory(self.root / r.cell_name(a.queue()[1]), create=True)
        return directory, events / "000001.json", event

    def test_child_first_cell_barrier_rejects_extra_or_skipped_directories(self):
        self.start_metadata()
        r.private_directory(self.root / r.cell_name(self.cell), create=True)
        self.assertTrue(r.verify_predecessors(self.root, 0, self.permit))
        r.private_directory(self.root / r.cell_name(a.queue()[5]), create=True)
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 0, self.permit)

    def test_child_validates_complete_predecessor_chain_before_second_cell(self):
        self.prefix_one()
        self.assertTrue(r.verify_predecessors(self.root, 1, self.permit))
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 2, self.permit)

    def test_child_rejects_changed_event_order_or_hash_chain(self):
        _, event_path, event = self.prefix_one()
        for key, replacement in (("sequence", 2), ("assignment_index", 2), ("previous_sha256", "0" * 64)):
            altered = {**event, key: replacement}
            event_path.write_bytes(a.canonical(altered) + b"\n")
            with self.subTest(key=key), self.assertRaises(PermissionError):
                r.verify_predecessors(self.root, 1, self.permit)
        event_path.write_bytes(a.canonical(event) + b"\n")
        self.assertTrue(r.verify_predecessors(self.root, 1, self.permit))

    def test_child_rejects_unknown_parent_reap_even_with_rebound_hash(self):
        directory, event_path, event = self.prefix_one()
        parent_path = directory / "parent_exit.json"
        parent = r.read_private(parent_path); parent["worker_reaped"] = False
        parent_path.write_bytes(a.canonical(parent) + b"\n")
        event["parent_exit"]["sha256"] = a.sha256(parent_path)
        event["parent_exit"]["bytes"] = parent_path.stat().st_size
        event_path.write_bytes(a.canonical(event) + b"\n")
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 1, self.permit)

    def test_child_rejects_changed_predecessor_payload_or_stopped_run(self):
        directory, _, _ = self.prefix_one()
        episode_path = directory / "episode.json"; original = episode_path.read_bytes()
        episode_path.write_bytes(b'{"synthetic_changed":true}\n')
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 1, self.permit)
        episode_path.write_bytes(original)
        r.write_new(self.root / "run-stopped.json", {"synthetic_test_stop": True})
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 1, self.permit)

    def test_predecessor_rejects_modified_claim_started_or_logs(self):
        directory, _, _ = self.prefix_one()
        for name in ("claim.json", "started.json", "stdout.log", "stderr.log"):
            path = directory / name
            original = path.read_bytes()
            path.write_bytes(b'{"synthetic_tampered_lifecycle":true}\n')
            with self.subTest(name=name), self.assertRaises(PermissionError):
                r.verify_predecessors(self.root, 1, self.permit)
            path.write_bytes(original)
        self.assertTrue(r.verify_predecessors(self.root, 1, self.permit))

    def test_final_900_prefix_requires_every_bound_cell_without_spawning_workers(self):
        events = self.start_metadata()
        previous = None
        # Tiny synthetic lifecycle metadata only: no native imports, weights,
        # human responses, scientific outcomes, or subprocesses are involved.
        for index, cell in enumerate(a.queue()):
            directory = r.private_directory(self.root / r.cell_name(cell), create=True)
            artifact = r.write_new(directory / "episode.json", {"synthetic_metadata_only": True})
            complete = r.write_new(directory / "completion.json", {"synthetic_metadata_only": True})
            claim = r.write_new(directory / "claim.json", {"synthetic_metadata_only": True})
            started = r.write_new(directory / "started.json", {"synthetic_metadata_only": True})
            logs = {}
            for name in ("stdout.log", "stderr.log"):
                (directory / name).write_bytes(b"synthetic lifecycle log\n")
                (directory / name).chmod(0o600)
                logs[name] = {"sha256": a.sha256(directory / name), "bytes": (directory / name).stat().st_size}
            parent = r.write_new(directory / "parent_exit.json", {
                "identity": r.cell_identity(cell, index, self.permit), "status": "GENERATED",
                "exit_code": 0, "worker_reaped": True, "completion_verified": True,
                "timed_out": False, "cleanup_errors": [], "logs": logs,
                "verified": {"completion_sha256": complete["sha256"], "episode": artifact,
                             "claim_sha256": claim["sha256"], "started_sha256": started["sha256"]}})
            bound = r.write_new(events / f"{index + 1:06d}.json", {
                "sequence": index + 1, "assignment_index": index, "cell": cell,
                "previous_sha256": previous, "parent_exit": parent})
            previous = bound["sha256"]

        self.assertTrue(r.verify_predecessors(self.root, 900, self.permit))
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 901, self.permit)
        with self.assertRaises(PermissionError): r.worker(900, 3)
        final_event = events / "000900.json"
        saved_event = final_event.read_bytes()
        final_event.unlink()
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 900, self.permit)
        final_event.write_bytes(saved_event); final_event.chmod(0o600)
        final_episode = self.root / r.cell_name(a.queue()[-1]) / "episode.json"
        final_episode.write_bytes(b'{"synthetic_changed_metadata":true}\n')
        with self.assertRaises(PermissionError): r.verify_predecessors(self.root, 900, self.permit)


if __name__ == "__main__":
    unittest.main()
