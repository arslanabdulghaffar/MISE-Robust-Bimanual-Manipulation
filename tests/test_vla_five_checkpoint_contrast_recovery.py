"""Pure operational recovery tests: no model, renderer, or environment execution."""
from __future__ import annotations

import ast
import copy
import io
import json
from pathlib import Path
import signal
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_vla_five_checkpoint_contrast_recovery as recovery
from vla_closed_loop_support import gate_semantics


class FakeFrames:
    def __init__(self, directory):
        self.directory = directory
        self.seen = []

    def capture(self, raw, gate, decision):
        self.seen.append((raw, gate, copy.deepcopy(decision)))


def queue():
    return {"assigned_total": 480, "cells": [
        {"cell_id": recovery.cell_id(seed, variant), "seed": seed, "variant": variant,
         "model_seed": recovery.original.variants()[variant]["model_seed"],
         "condition": recovery.original.variants()[variant]["severity"]}
        for seed, variant in recovery.original.schedule()[1:]]}


def setting():
    return {"outputs": {"namespace": "new", "visualization": "new/visualization"}, "_mode": "study",
            "_amendment_sha256": "amendment", "_authority": {"execution_commit": "commit"}}


def good_row():
    return {"seed": 12001, "variant": "model_42_clean", "worker_process_id": 100,
            "decisions": [], "runner_exception": None, "direct_object_write": False,
            "matched_isolation": {"shared_ungated": {"passed": True}},
            "isolation": {"all_gate_raw_inputs_unchanged": True, "all_gate_inputs_disjoint": True}}


class RecoveryTests(unittest.TestCase):
    def test_registry_exact_order_479(self):
        cells = recovery.validate_queue(queue())
        self.assertEqual(len(cells), 479)
        self.assertEqual((cells[0]["seed"], cells[0]["variant"]), (12001, "model_42_clean"))
        self.assertEqual((cells[-1]["seed"], cells[-1]["variant"]), (12030, "model_7777_strong"))

    def test_registry_rejects_completed_reorder_and_replacement(self):
        for mutate in (lambda x: x["cells"].reverse(),
                       lambda x: x["cells"].pop(),
                       lambda x: x["cells"][0].update(variant="ungated"),
                       lambda x: x["cells"][0].update(seed=12031),
                       lambda x: x["cells"][0].update(model_seed=123),
                       lambda x: x["cells"][0].update(condition="strong")):
            value = queue()
            mutate(value)
            with self.assertRaises(ValueError):
                recovery.validate_queue(value)

    def test_exclusive_durable_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a" / "new.json"
            recovery.dump_new(path, {"original": True})
            digest = recovery.sha(path)
            with self.assertRaises(FileExistsError):
                recovery.dump_new(path, {"replacement": True})
            self.assertEqual(recovery.sha(path), digest)

    def test_namespace_cannot_overlap_old_evidence(self):
        with self.assertRaises(ValueError):
            recovery._check_namespace("artifacts/research")
        with self.assertRaises(ValueError):
            recovery._check_namespace("artifacts/research/vla_five_checkpoint_contrast_v1/operations/new")
        with self.assertRaises(ValueError):
            recovery._check_namespace("../escape")

    def test_journal_preserves_exact_decisions_and_adapter_semantics(self):
        module = types.SimpleNamespace(GateFrames=FakeFrames, gate_semantics=gate_semantics)
        source = module.GateFrames, module.gate_semantics
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prediction.jsonl"
            raw, gate = object(), object()
            with recovery.journaled_adapters(module, None, path, "fixture"):
                frames = module.GateFrames(None)
                for index, (predicted, expected, completed) in enumerate([(1, 1, []), (1, 2, [1, 7]), (1, 3, [1, 7, 2])]):
                    baseline = gate_semantics(predicted, expected, completed)
                    decision = {"decision_index": index, "expected_phase": expected,
                                "predicted_phase": predicted, **module.gate_semantics(predicted, expected, completed)}
                    before = copy.deepcopy(decision)
                    frames.capture(raw, gate, decision)
                    self.assertEqual(decision, before)
                    self.assertEqual({key: decision[key] for key in baseline}, baseline)
                    self.assertIs(frames.seen[-1][0], raw)
                    self.assertIs(frames.seen[-1][1], gate)
                    self.assertEqual(recovery.read_journal(path, cell="fixture")[-1], decision)
            self.assertEqual((module.GateFrames, module.gate_semantics), source)
            values = recovery.read_journal(path, cell="fixture")
            self.assertEqual(len(values), 3)
            self.assertEqual([d["model_call_index_in_worker"] for d in values], [0, 1, 2])
            self.assertEqual([d["first_call_in_worker_for_model"] for d in values], [True, False, False])
            with self.assertRaises(FileExistsError):
                with recovery.journaled_adapters(module, None, path, "fixture"):
                    pass

    def test_empty_ungated_journal_and_restore_after_fault(self):
        module = types.SimpleNamespace(GateFrames=FakeFrames, gate_semantics=gate_semantics)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prediction.jsonl"
            with self.assertRaisesRegex(RuntimeError, "fixture"):
                with recovery.journaled_adapters(module, None, path, "fixture"):
                    raise RuntimeError("fixture")
            self.assertEqual(recovery.read_journal(path), [])
            self.assertIs(module.GateFrames, FakeFrames)
            self.assertIs(module.gate_semantics, gate_semantics)

    def test_unstarted_has_no_record(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            with patch.object(recovery, "read_complete", return_value=None):
                self.assertEqual(recovery.classify_cell({}, setting(), 12002, "ungated"), "UNSTARTED")

    def test_orphan_claim_cannot_be_retried_or_invented_native_failure(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            paths = recovery.paths_for(setting(), 12002, "ungated")
            recovery.dump_new(paths["claims"], {"worker_pid": 1})
            with patch.object(recovery, "read_complete", return_value=None):
                with self.assertRaisesRegex(RuntimeError, "no retry"):
                    recovery.classify_cell({}, setting(), 12002, "ungated")
            with self.assertRaises(FileExistsError):
                recovery.launch_worker({}, setting(), 12002, "ungated")

    def test_native_missing_hash_provenance(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            paths = recovery.paths_for(setting(), 12002, "ungated")
            recovery.dump_new(paths["claims"], {"worker_pid": 1})
            recovery.dump_new(paths["worker_exits"], {"returncode": -11})
            recovery.dump_new(paths["missing"], {"cell_id": "seed_12002_ungated", "status": "TECHNICAL_MISSING_NATIVE_RUNTIME",
                                               "claim_sha256": recovery.sha(paths["claims"]),
                                               "worker_exit_sha256": recovery.sha(paths["worker_exits"])})
            with patch.object(recovery, "read_complete", return_value=None):
                self.assertEqual(recovery.classify_cell({}, setting(), 12002, "ungated"), "TECHNICAL_MISSING_NATIVE_RUNTIME")

    def test_invalid_completion_accounted_missing_but_never_scored(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            paths = recovery.paths_for(setting(), 12002, "ungated")
            recovery.dump_new(paths["claims"], {"worker_pid": 1})
            recovery.dump_new(paths["worker_exits"], {"returncode": -11, "completion_validation_error": "truncated marker"})
            recovery.dump_new(paths["missing"], {"cell_id": "seed_12002_ungated", "status": "TECHNICAL_MISSING_NATIVE_RUNTIME",
                                               "claim_sha256": recovery.sha(paths["claims"]),
                                               "worker_exit_sha256": recovery.sha(paths["worker_exits"])})
            with patch.object(recovery, "read_complete", side_effect=ValueError("truncated marker")):
                self.assertEqual(recovery.classify_cell({}, setting(), 12002, "ungated"), "TECHNICAL_MISSING_NATIVE_RUNTIME")

    def test_complete_survives_later_process_native_exit(self):
        with patch.object(recovery, "read_complete", return_value=good_row()):
            self.assertEqual(recovery.classify_cell({}, setting(), 12001, "model_42_clean"), "COMPLETE")

    def test_native_signal_classification_without_cause_claim(self):
        for value in (-signal.SIGSEGV, -signal.SIGABRT, -signal.SIGBUS, -signal.SIGKILL):
            self.assertTrue(recovery.native_returncode(value))
        for value in (None, 0, 1, 2, -signal.SIGTERM):
            self.assertFalse(recovery.native_returncode(value))

    def test_stop_after_second_native_termination(self):
        telemetry = {"returncode": -11, "native_termination": True, "claim_exists": True,
                     "process_cleanup_verified": True, "completion_validation_error": None}
        self.assertIsNone(recovery.stop_reason(telemetry, None, 1, 2))
        self.assertEqual(recovery.stop_reason(telemetry, None, 2, 2), "prospective_native_termination_limit_reached")
        self.assertEqual(recovery.stop_reason(telemetry, good_row(), 2, 2), "prospective_native_termination_limit_reached")
        self.assertEqual(recovery.stop_reason(telemetry, None, 1, 1), "prospective_native_termination_limit_reached")

    def test_integrity_error_stops_immediately(self):
        telemetry = {"returncode": 0, "native_termination": False, "claim_exists": True,
                     "process_cleanup_verified": True, "completion_validation_error": None}
        row = good_row()
        row["matched_isolation"]["shared_ungated"]["passed"] = False
        self.assertEqual(recovery.stop_reason(telemetry, row, 0, 2), "scientific_integrity_failure")
        telemetry["completion_validation_error"] = "bad hash"
        self.assertEqual(recovery.stop_reason(telemetry, None, 0, 2), "completion_or_hash_integrity_failure")

    def test_preclaim_exit_not_scientific_missing(self):
        telemetry = {"returncode": -11, "native_termination": True, "claim_exists": False,
                     "process_cleanup_verified": True, "completion_validation_error": None}
        self.assertEqual(recovery.stop_reason(telemetry, None, 1, 2), "worker_lifecycle_not_verified")

    def test_python_exception_not_silently_continued(self):
        telemetry = {"returncode": 1, "native_termination": False, "claim_exists": True,
                     "process_cleanup_verified": True, "completion_validation_error": None}
        self.assertEqual(recovery.stop_reason(telemetry, None, 0, 2), "non_native_worker_error")

    def test_worker_has_one_frozen_episode_call_no_loop(self):
        source = Path(recovery.__file__).read_text()
        tree = ast.parse(source)
        worker = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_worker")
        episode_calls = [node for node in ast.walk(worker) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Attribute) and node.func.attr == "evaluate_episode"]
        self.assertEqual(len(episode_calls), 1)
        model_calls = [node for node in ast.walk(worker) if isinstance(node, ast.Call)
                       and isinstance(node.func, ast.Attribute) and node.func.attr == "TorchVLAPlanner"]
        self.assertEqual(len(model_calls), 1)
        self.assertLess(model_calls[0].lineno, episode_calls[0].lineno)
        native_imports = [node.lineno for node in ast.walk(worker) if isinstance(node, ast.Import)
                          and any(alias.name in ("torch", "run_vla_closed_loop_contrast") for alias in node.names)]
        claim_reads = [node.lineno for node in ast.walk(worker) if isinstance(node, ast.Assign)
                       and any(isinstance(target, ast.Name) and target.id == "claim" for target in node.targets)]
        self.assertLess(min(claim_reads), min(native_imports))
        self.assertNotIn("run_block(", source)

    def test_worker_refuses_missing_handshake_before_native_initialization(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            amend = setting()
            paths = recovery.paths_for(amend, 12001, "model_42_clean")
            recovery.dump_new(paths["launches"], {"mode": "study", "seed": 12001, "variant": "model_42_clean", "outputs": amend["outputs"]})
            with patch.object(sys, "stdin", io.StringIO("")), patch.object(recovery.faulthandler, "enable"):
                with self.assertRaisesRegex(RuntimeError, "no native imports"):
                    recovery._worker(paths["launches"])
            self.assertTrue(paths["ready"].exists())
            self.assertFalse(paths["claims"].exists())
            self.assertFalse(paths["episodes"].exists())

    def test_private_study_child_independently_checks_pushed_amendment(self):
        import os
        with tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
            amend = setting()
            paths = recovery.paths_for(amend, 12001, "model_42_clean")
            recovery.dump_new(paths["launches"], {"mode": "study", "seed": 12001, "variant": "model_42_clean",
                                                 "outputs": amend["outputs"], "amendment_path": "amendment.yaml"})
            recovery.dump_new(paths["claims"], {"worker_pid": os.getpid(), "cell_id": "seed_12001_model_42_clean",
                                               "launch_sha256": recovery.sha(paths["launches"])})
            with patch.object(sys, "stdin", io.StringIO("CLAIM_DURABLE_GO\n")), patch.object(recovery.faulthandler, "enable"):
                with patch.object(recovery, "read_amendment", side_effect=ValueError("not pushed")) as read:
                    with self.assertRaisesRegex(ValueError, "not pushed"):
                        recovery._worker(paths["launches"])
            self.assertEqual(read.call_args.kwargs, {"require_remote": True})
            self.assertFalse(paths["episodes"].exists())

    def test_commission_seed_clearance_requires_explicit_authorization(self):
        variants = ["ungated", "model_42_clean", "model_42_moderate", "model_42_strong", "model_123_clean",
                    "model_2026_moderate", "model_3407_strong", "model_7777_clean", "model_123_moderate", "model_7777_strong"]
        for invalid in (None, "unapproved", "collision", "unresolved", "unreserved", "second_audited_block", "study_population"):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
                root = Path(directory)
                first_seed = 991111 if invalid == "second_audited_block" else 12001 if invalid == "study_population" else 990111
                audit = {"approved_for_nonstudy_diagnostics": True, "status": "PASS", "confirmed_execution_collisions": [],
                         "confirmed_model_seed_collisions": [], "unresolved_seed_candidates": [],
                         "reserved_diagnostic_seeds": list(range(first_seed, first_seed + 10))}
                if invalid == "unapproved":
                    audit["approved_for_nonstudy_diagnostics"] = False
                elif invalid == "collision":
                    audit["confirmed_execution_collisions"] = [990111]
                elif invalid == "unresolved":
                    audit["unresolved_seed_candidates"] = [990111]
                elif invalid == "unreserved":
                    audit["reserved_diagnostic_seeds"].remove(990111)
                recovery.dump_new(root / "audit.json", audit)
                manifest = {"classification": "NON_STUDY_DIAGNOSTIC", "original_protocol_sha256": recovery.ORIGINAL_SHA,
                            "cells": [{"seed": first_seed + index, "variant": variant} for index, variant in enumerate(variants)],
                            "reserved_seed_audit": {"path": "audit.json", "sha256": recovery.sha(root / "audit.json")},
                            "output_namespace": "new"}
                recovery.dump_new(root / "manifest.json", manifest)
                with patch.object(recovery, "assert_frozen"), patch.object(recovery, "_check_namespace"), \
                        patch.object(recovery.subprocess, "check_output", return_value="commit"):
                    if invalid in (None, "second_audited_block"):
                        self.assertEqual(recovery.read_commission_manifest(root / "manifest.json")["_mode"], "commission")
                    else:
                        with self.assertRaises(ValueError):
                            recovery.read_commission_manifest(root / "manifest.json")

    def test_positive_resource_health_findings_not_speculative_causes(self):
        before = {"container_memory": {"memory.events": "oom 1\noom_kill 1\noom_group_kill 0\n"}}
        after = {"container_memory": {"memory.events": "oom 2\noom_kill 2\noom_group_kill 0\n"},
                 "gpu": {"returncode": 0, "process_memory_csv": "123, N/A, GPU-abc\n456, 1, GPU-def"}}
        values = recovery.resource_health_findings(before, after, 123)
        self.assertEqual(len(values), 3)
        self.assertEqual([v.get("event") for v in values[:2]], ["oom", "oom_kill"])
        self.assertEqual(values[-1]["finding"], "reaped_worker_still_listed_in_gpu_process_snapshot")
        self.assertEqual(recovery.resource_health_findings(before, before, 123), [])
        self.assertEqual(recovery.resource_health_findings({}, {"gpu": {"unavailable": "MIG metric unavailable"}}, 123), [])
        telemetry = {"parent_error": None, "resource_health_findings": values}
        self.assertEqual(recovery.stop_reason(telemetry, None, 0, 2), "positive_systemic_resource_health_warning")

    def test_parent_faults_reap_child_and_publish_exit_without_scoring(self):
        for failure in ("ready_mismatch", "claim_before_write", "claim_after_write", "go_pipe", "launch"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory, patch.object(recovery, "ROOT", Path(directory)):
                amendment = setting()
                paths = recovery.paths_for(amendment, 12002, "ungated")
                original_dump = recovery.dump_new
                state = {"closed": False, "waited": False, "go_written": False}

                class Pipe:
                    def write(self, _):
                        state["go_written"] = True

                    def flush(self):
                        if failure == "go_pipe":
                            raise BrokenPipeError("synthetic GO failure")

                    def close(self):
                        state["closed"] = True

                class Child:
                    pid = 123456789
                    stdin = Pipe()

                    def poll(self):
                        return 1 if state["closed"] else None

                    def wait(self):
                        state["waited"] = True
                        return 1

                def popen(*_, **__):
                    if failure == "launch":
                        raise OSError("synthetic launch failure")
                    original_dump(paths["ready"], {"worker_pid": Child.pid + (1 if failure == "ready_mismatch" else 0),
                                                    "launch_sha256": recovery.sha(paths["launches"]),
                                                    "child_start": {"process": {"VmRSS": 128}}})
                    return Child()

                def dump(path, value):
                    if path == paths["claims"] and failure == "claim_before_write":
                        raise OSError("synthetic pre-write claim failure")
                    original_dump(path, value)
                    if path == paths["claims"] and failure == "claim_after_write":
                        raise OSError("synthetic post-write claim failure")

                with patch.object(recovery.subprocess, "Popen", side_effect=popen), \
                        patch.object(recovery, "dump_new", side_effect=dump), patch.object(recovery, "_proc", return_value=None), \
                        patch.object(recovery, "_container_memory", return_value={}), patch.object(recovery, "_gpu_snapshot", return_value={}), \
                        patch.object(recovery, "read_complete", return_value=None):
                    telemetry, row = recovery.launch_worker({}, amendment, 12002, "ungated")
                self.assertIsNone(row)
                self.assertIsNotNone(telemetry["parent_error"])
                self.assertTrue(paths["worker_exits"].exists())
                self.assertEqual(state["waited"], failure != "launch")
                self.assertEqual(state["closed"], failure != "launch")
                self.assertEqual(telemetry["claim_exists"], failure in ("claim_after_write", "go_pipe"))
                self.assertEqual(paths["missing"].exists(), failure in ("claim_after_write", "go_pipe"))
                self.assertEqual(recovery.stop_reason(telemetry, None, 0, 2), "parent_orchestration_error")
                self.assertFalse(telemetry["native_termination"])
                if failure == "launch":
                    self.assertIsNone(telemetry["returncode"])
                    self.assertIsNone(telemetry["worker_pid"])

    def test_native_child_function_unchanged_from_successful_v1_commission(self):
        snapshot = ROOT / "docs/research/operational-source-snapshots/recovery-commission-v1.py.txt"
        prior = ast.parse(snapshot.read_text())
        current = ast.parse(Path(recovery.__file__).read_text())
        def worker(tree):
            return ast.dump(next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_worker"),
                            include_attributes=False)
        self.assertEqual(worker(prior), worker(current))


if __name__ == "__main__":
    unittest.main()
