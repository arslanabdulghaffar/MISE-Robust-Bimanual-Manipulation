"""Pure execution-permission and receipt tests; no scientific state/model I/O."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from mise import reviewer_round2_d_stage1_final_test_execution_authority as a
import preflight_reviewer_round2_d_stage1_final_test_execution as preflight


def document():
    value = {"schema": a.SCHEMA, "status": a.STATUS, "baseline_repository_head": a.BASE,
        "allowed_operations": list(a.TRUE_PERMISSIONS), "final_test_seeds": list(a.reviewed.SEEDS),
        **{flag: True for flag in a.TRUE_PERMISSIONS.values()}, **{flag: False for flag in a.FALSE_FLAGS},
        "registry_freeze_commit": a.reviewed.FREEZE_COMMIT, "registry_remote_event": 472,
        "reviewed_source_sha256": dict(a.REVIEWED_SOURCES), "live_preflight_report": a.PREFLIGHT,
        "approval_source_sha256": a.APPROVAL_SHA, "monitor_decision_placeholder_note": a.SENTINEL_NOTE,
        "execution_source_sha256": {path: "a" * 64 for path in a.REQUIRED_EXECUTION_SOURCES}}
    for key, path in a.BINDING_PATHS.items():
        value[key] = {"path": path, "sha256": a.FIXED_BINDING_SHA.get(key, "b" * 64), "bytes": 100}
    return value


def binding():
    return {"path": a.AUTHORITY, "sha256": "d" * 64, "bytes": 1000}


def receipt():
    head = "c" * 40
    prior = {"status": a.reviewed.STATUS, "repository_head": head, "remote_head": head,
        "interface_files_committed": True, "interface_manifest_verified": True,
        "authority_sha256": a.reviewed.AUTHORITY_SHA, "review_protocol_sha256": a.reviewed.REVIEW_SHA,
        "registry": {"sha256": a.reviewed.REGISTRY_SHA}, "registry_remote_event_sequence": 472,
        "registry_remote_event": {"sha256": a.EVENT472_SHA}, "registry_freeze_commit": a.reviewed.FREEZE_COMMIT,
        "accounting": {"final_test_sources_attempted": 0, "final_test_seeds_unattempted": list(a.reviewed.SEEDS),
            "capacity_seeds_used": [], "active_assignment": None, "final_test_namespaces_absent": True,
            "ordinary_completed_fit_count": 25, "original_reference_count": 5},
        "before_after_state_and_namespace_unchanged": True, "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED",
        **{key: 0 for key in a.ZERO_COUNTERS}}
    return {"schema": a.PREFLIGHT_SCHEMA, "status": a.PREFLIGHT_STATUS,
        "execution_authority": binding(), "execution_source_sha256": document()["execution_source_sha256"],
        "activation_repository_head": head, "repository_head": head, "remote_head": head,
        "reviewed_interface_preflight": prior, "backup_status": "OFFHOST_BACKUP_NOT_VERIFIED",
        "scientific_collection_started": False, **{key: 0 for key in a.ZERO_COUNTERS}}


class AuthorityScopeTests(unittest.TestCase):
    def test_exact_narrow_permissions_pass(self):
        value = a.validate_execution_authority(document())
        self.assertEqual(sum(value[key] for key in a.TRUE_PERMISSIONS.values()), 5)
        self.assertTrue(all(value[key] is False for key in a.FALSE_FLAGS))

    def test_every_forbidden_or_generic_flag_must_be_false(self):
        for key in a.FALSE_FLAGS:
            value = document(); value[key] = True
            with self.subTest(key=key), self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_all_five_narrow_permissions_are_required(self):
        for key in a.TRUE_PERMISSIONS.values():
            value = document(); value[key] = False
            with self.subTest(key=key), self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_missing_permission_is_rejected(self):
        for key in (*a.TRUE_PERMISSIONS.values(), *a.FALSE_FLAGS):
            value = document(); del value[key]
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_unknown_authorized_flag_rejected_even_when_false(self):
        value = document(); value["extra_authorized"] = False
        with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_missing_or_extra_seed_rejected(self):
        for seeds in (list(a.reviewed.SEEDS)[:-1], list(a.reviewed.SEEDS) + [2000001]):
            value = document(); value["final_test_seeds"] = seeds
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_seed_order_cannot_change(self):
        value = document(); value["final_test_seeds"].reverse()
        with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_unknown_operation_rejected(self):
        for operation in ("D1_TRAINING", "D1_FINAL_TEST_MODEL_INFERENCE", "D2_SCIENTIFIC_CLOSED_LOOP", "D1_EFFECT_ANALYSIS"):
            value = document(); value["allowed_operations"].append(operation)
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_baseline_and_registry_barrier_are_exact(self):
        for key, new in (("baseline_repository_head", "f" * 40), ("registry_freeze_commit", "f" * 40),
                         ("registry_remote_event", 471), ("status", "READY"), ("schema", "legacy")):
            value = document(); value[key] = new
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_all_fixed_binding_hashes_are_exact(self):
        for key in a.FIXED_BINDING_SHA:
            value = document(); value[key]["sha256"] = "f" * 64
            with self.subTest(key=key), self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_all_binding_paths_are_exact_and_sizes_required(self):
        for key in a.BINDING_PATHS:
            value = document(); value[key]["path"] = "somewhere/else.json"
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)
            value = document(); value[key]["bytes"] = 0
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_reviewed_three_hashes_cannot_change(self):
        for path in a.REVIEWED_SOURCES:
            value = document(); value["reviewed_source_sha256"][path] = "f" * 64
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_exact_nine_additive_sources_required(self):
        self.assertEqual(len(a.REQUIRED_EXECUTION_SOURCES), 9)
        value = document(); value["execution_source_sha256"].pop(next(iter(a.REQUIRED_EXECUTION_SOURCES)))
        with self.assertRaises(PermissionError): a.validate_execution_authority(value)
        value = document(); value["execution_source_sha256"]["scripts/extra.py"] = "a" * 64
        with self.assertRaises(PermissionError): a.validate_execution_authority(value)

    def test_approval_hash_preflight_path_and_sentinel_are_exact(self):
        for key in ("approval_source_sha256", "live_preflight_report", "monitor_decision_placeholder_note"):
            value = document(); value[key] = "wrong"
            with self.assertRaises(PermissionError): a.validate_execution_authority(value)


class MetadataOnlyTests(unittest.TestCase):
    def test_checkpoint_and_noncanonical_paths_rejected_before_read(self):
        for path in ("artifacts/models/run/checkpoint.pt", "weights.pth", "/tmp/metadata.json", "../escape.json",
                     "artifacts/models/run/other.json", "evil\nmetadata.json", "data/snapshot.pkl.gz"):
            with self.subTest(path=path):
                with patch.object(Path, "read_bytes", side_effect=AssertionError("No payload read")):
                    with self.assertRaises(PermissionError): a._read_bound({"path": path, "sha256": "a" * 64}, root=ROOT)

    def test_metadata_hash_and_size_are_verified(self):
        with tempfile.TemporaryDirectory(prefix="mise-synthetic-authority-") as directory:
            root = Path(directory); path = root / "SYNTHETIC.json"
            raw = b'{"purpose":"SYNTHETIC"}\n'; path.write_bytes(raw)
            item = {"path": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
            self.assertEqual(a._read_bound(item, root=root), raw)
            item["bytes"] += 1
            with self.assertRaises(PermissionError): a._read_bound(item, root=root)

    def test_wrong_authority_path_fails_before_bytes_read(self):
        with patch.object(Path, "read_bytes", side_effect=AssertionError("No reads")):
            with self.assertRaises(PermissionError): a.read_execution_authority(a.ORIGINAL_AUTHORITY)

    def test_runtime_reader_does_not_install_review_hook_or_import_models(self):
        tree = ast.parse(Path(a.__file__).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse(any(item.name.startswith(("torch", "mujoco", "pickle", "numpy")) for item in node.names))
            if isinstance(node, ast.ImportFrom): self.assertNotIn("mise.learning", node.module or "")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, ("install_review_isolation", "addaudithook"))

    def test_reader_defaults_require_committed_and_live_remote(self):
        self.assertEqual(a.read_execution_authority.__kwdefaults__["require_committed"], True)
        self.assertEqual(a.read_execution_authority.__kwdefaults__["require_remote"], True)


class PreflightReceiptTests(unittest.TestCase):
    def test_exact_startup_receipt_passes(self):
        self.assertEqual(a.validate_preflight_document(receipt(), document(), binding())["status"], "PASS_BEFORE_SOURCE14131")

    def test_old_review_preflight_is_not_execution_preflight(self):
        value = receipt(); value["status"] = a.reviewed.STATUS
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_authority_and_code_hashes_must_match(self):
        for key in ("execution_authority", "execution_source_sha256"):
            value = receipt(); value[key] = {}
            with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_activation_commit_must_postdate_review_baseline(self):
        value = receipt()
        value.update(activation_repository_head=a.BASE, repository_head=a.BASE, remote_head=a.BASE)
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_remote_must_match_activation_head(self):
        value = receipt(); value["remote_head"] = "f" * 40
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_fresh_reviewed_preflight_must_share_activation_head(self):
        value = receipt(); value["reviewed_interface_preflight"]["repository_head"] = "f" * 40
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_fresh_reviewed_preflight_must_verify_committed_files(self):
        for key in ("interface_files_committed", "interface_manifest_verified"):
            value = receipt(); value["reviewed_interface_preflight"][key] = False
            with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_incomplete_unattempted_population_fails(self):
        value = receipt(); value["reviewed_interface_preflight"]["accounting"]["final_test_seeds_unattempted"].pop()
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_any_started_source_capacity_or_active_assignment_fails(self):
        for key, new in (("final_test_sources_attempted", 1), ("capacity_seeds_used", [2000001]),
                         ("active_assignment", {"synthetic": True}), ("final_test_namespaces_absent", False),
                         ("ordinary_completed_fit_count", 24), ("original_reference_count", 4)):
            value = receipt(); value["reviewed_interface_preflight"]["accounting"][key] = new
            with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_all_science_counters_zero_in_both_receipts(self):
        for key in a.ZERO_COUNTERS:
            for nested in (False, True):
                value = receipt(); (value["reviewed_interface_preflight"] if nested else value)[key] = 1
                with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_unknown_backup_or_started_claim_rejected(self):
        for key, new in (("backup_status", "VERIFIED"), ("scientific_collection_started", True)):
            value = receipt(); value[key] = new
            with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_bad_frozen_registry_barrier_fails(self):
        value = receipt(); value["reviewed_interface_preflight"]["registry_remote_event"]["sha256"] = "f" * 64
        with self.assertRaises(PermissionError): a.validate_preflight_document(value, document(), binding())

    def test_verify_receipt_requires_authority_before_receipt_read(self):
        with patch.object(a, "read_execution_authority", side_effect=PermissionError("Synthetic authority denied")):
            with patch.object(Path, "read_text", side_effect=AssertionError("No receipt read")):
                with self.assertRaises(PermissionError): a.verify_live_preflight()

    def test_verify_receipt_rejects_different_caller_authority(self):
        with patch.object(a, "read_execution_authority", return_value=document()):
            with patch.object(Path, "read_text", side_effect=AssertionError("No receipt read")):
                with self.assertRaises(PermissionError): a.verify_live_preflight({"wrong": True})


class PreflightCLITests(unittest.TestCase):
    def test_review_guard_installed_before_authority_calls(self):
        events = []
        with patch.object(preflight.reviewed, "install_review_isolation", side_effect=lambda: events.append("guard")):
            with patch.object(preflight.authority, "read_execution_authority", side_effect=PermissionError("Synthetic stop before I/O")):
                with self.assertRaises(PermissionError): preflight.audit()
        self.assertEqual(events, ["guard"])

    def test_no_overwrite_of_live_preflight(self):
        with patch.object(preflight.os.path, "lexists", return_value=True):
            with patch.object(preflight, "audit", side_effect=AssertionError("No audit")):
                with self.assertRaises(PermissionError): preflight.main([])

    def test_stdout_only_never_publishes(self):
        with patch.object(preflight, "audit", return_value=receipt()):
            with patch.object(preflight.ledger, "write_new", side_effect=AssertionError("No publication")):
                with patch("builtins.print"): self.assertEqual(preflight.main(["--stdout-only"])["status"], a.PREFLIGHT_STATUS)

    def test_writer_uses_only_exact_canonical_report_path(self):
        value = receipt()
        with patch.object(preflight.os.path, "lexists", return_value=False):
            with patch.object(preflight, "audit", return_value=value):
                with patch.object(preflight.ledger, "write_new", return_value={"purpose": "SYNTHETIC"}) as write:
                    with patch("builtins.print"): preflight.main([])
        write.assert_called_once_with(preflight.ROOT / a.PREFLIGHT, value)


if __name__ == "__main__": unittest.main()
