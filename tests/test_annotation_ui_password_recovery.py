"""Credential-only recovery tests using external synthetic workspaces.

No public packages, human responses, live service, or scientific inputs are used.
Network/process operations and unrelated file opens are forbidden during recovery.
"""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
from copy import deepcopy
import builtins
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise import annotation_ui_store as ui

SPEC = importlib.util.spec_from_file_location(
    "mise_annotation_password_recovery_test",
    ROOT / "scripts/reset_mise_annotation_b_password.py",
)
recovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recovery)


class PasswordRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-password-recovery-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.assertFalse(self.base.is_relative_to(ROOT))
        self.workspace = self.base / "synthetic private workspace"
        self.raters = {
            "A": {"rater_id": "SYNTHETIC-RATER-A", "password": "synthetic-old-password-A"},
            "B": {"rater_id": "SYNTHETIC-RATER-B", "password": "synthetic-old-password-B"},
        }
        self.config_path = ui.configure(self.workspace, self.raters)
        self.new_password = "synthetic-replacement-password-B"
        # Valid extra configuration must survive; the original file's whitespace
        # must also survive in its backup, without JSON reserialization.
        config = json.loads(self.config_path.read_bytes())
        config["synthetic_preserved_note"] = {"nested": ["unchanged", 17, False]}
        self.original_raw = json.dumps(config, indent=3).encode() + b"\n\n"
        self.config_path.write_bytes(self.original_raw)
        self.original = config
        self.sentinels = {}
        for name in (
            "package-integrity.json",
            "annotator_A/draft-state.json",
            "annotator_A/completed-response.json",
            "annotator_A/completion-receipt.json",
            "annotator_B/draft-state.json",
            "annotator_B/completed-response.json",
            "annotator_B/completion-receipt.json",
        ):
            path = self.workspace / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            raw = b"SYNTHETIC SENTINEL; NOT AN ANNOTATION: " + name.encode() + b"\n"
            path.write_bytes(raw)
            path.chmod(0o600)
            self.sentinels[path] = raw

    @contextmanager
    def credential_only_operation(self):
        """Reject response reads/writes and all non-fixture file opens."""
        original_os_open = os.open
        original_builtin_open = builtins.open
        original_io_open = io.open

        def check_path(path):
            if isinstance(path, int):
                return
            value = Path(os.path.abspath(os.fsdecode(path)))
            self.assertTrue(value.is_relative_to(self.base),
                            "Recovery attempted a file open outside its synthetic fixture")
            self.assertNotIn(value, self.sentinels,
                             "Recovery attempted to open a response or binding sentinel")
            for role in ("A", "B"):
                self.assertFalse(value.is_relative_to(self.workspace / f"annotator_{role}"),
                                 "Recovery attempted to open a role response directory")

        def os_open(path, *args, **kwargs):
            check_path(path)
            return original_os_open(path, *args, **kwargs)

        def builtin_open(path, *args, **kwargs):
            check_path(path)
            return original_builtin_open(path, *args, **kwargs)

        def io_open(path, *args, **kwargs):
            check_path(path)
            return original_io_open(path, *args, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(patch.object(os, "open", side_effect=os_open))
            stack.enter_context(patch.object(builtins, "open", side_effect=builtin_open))
            stack.enter_context(patch.object(io, "open", side_effect=io_open))
            stack.enter_context(patch.object(ui.AnnotationStore, "__init__",
                side_effect=AssertionError("Recovery must not construct an AnnotationStore")))
            stack.enter_context(patch.object(ui, "_load_packages",
                side_effect=AssertionError("Recovery must not load public packages")))
            for owner, name in ((socket, "socket"), (socket, "create_connection"),
                                (subprocess, "Popen"), (os, "system"), (os, "kill")):
                stack.enter_context(patch.object(owner, name,
                    side_effect=AssertionError("Credential helper must not use a network or process")))
            yield

    def assert_sentinels_unchanged(self):
        for path, expected in self.sentinels.items():
            self.assertEqual(path.read_bytes(), expected)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def assert_original_config(self):
        self.assertEqual(self.config_path.read_bytes(), self.original_raw)
        self.assertEqual(stat.S_IMODE(self.config_path.stat().st_mode), 0o600)

    def assert_password_matches(self, entry, password, matches=True):
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                    bytes.fromhex(entry["salt"]), ui.PBKDF2_ROUNDS).hex()
        self.assertEqual(actual == entry["password_hash"], matches)

    def test_new_password_rejects_invalid_text_and_length(self):
        for value in (None, b"not-a-text-password", "short", " " * 12,
                      "synthetic-\ud800-password", "x" * 1025):
            with self.subTest(value_type=type(value).__name__, length=len(value) if value else 0):
                with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
                    recovery.validate_new_password(self.original, value)

    def test_new_password_rejects_either_existing_password(self):
        for role in ("A", "B"):
            with self.subTest(role=role):
                with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
                    recovery.validate_new_password(self.original, self.raters[role]["password"])

    def test_new_password_accepts_limits_without_mutating_config(self):
        original = deepcopy(self.original)
        for password in ("new-pass-1234", "z" * 1024):
            with self.credential_only_operation():
                recovery.validate_new_password(self.original, password)
        self.assertEqual(self.original, original)

    def test_success_changes_only_b_credentials_and_retains_exact_private_backup(self):
        with self.credential_only_operation():
            backup = recovery.update_credentials(self.workspace, self.new_password)
        self.assertIsInstance(backup, Path)
        self.assertTrue(backup.is_relative_to(self.workspace))
        self.assertNotEqual(backup, self.config_path)
        self.assertEqual(backup.read_bytes(), self.original_raw)
        for path in (backup, self.config_path):
            info = path.stat()
            self.assertEqual(stat.S_IMODE(info.st_mode), 0o600)
            self.assertEqual(info.st_uid, os.getuid())
            self.assertEqual(info.st_nlink, 1)
        updated = json.loads(self.config_path.read_bytes())
        expected = deepcopy(self.original)
        expected["roles"]["B"]["salt"] = updated["roles"]["B"]["salt"]
        expected["roles"]["B"]["password_hash"] = updated["roles"]["B"]["password_hash"]
        self.assertEqual(updated, expected)
        self.assertNotEqual(updated["roles"]["B"]["salt"], self.original["roles"]["B"]["salt"])
        self.assert_password_matches(updated["roles"]["B"], self.new_password)
        self.assert_password_matches(updated["roles"]["B"], self.raters["B"]["password"], False)
        self.assert_password_matches(updated["roles"]["A"], self.raters["A"]["password"])
        self.assertNotIn(self.new_password.encode(), self.config_path.read_bytes())
        self.assert_sentinels_unchanged()

    def test_invalid_password_leaves_config_and_workspace_entries_unchanged(self):
        before = set(self.workspace.iterdir())
        with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
            recovery.update_credentials(self.workspace, self.raters["A"]["password"])
        self.assert_original_config()
        self.assertEqual(set(self.workspace.iterdir()), before)
        self.assert_sentinels_unchanged()

    def test_missing_workspace_is_not_created_by_read_or_update(self):
        missing = self.base / "absent-parent" / "absent-workspace"
        for action in (lambda: recovery._read_config(missing),
                       lambda: recovery.update_credentials(missing, self.new_password)):
            with self.credential_only_operation(), self.assertRaises((FileNotFoundError, ui.AnnotationError)):
                action()
            self.assertFalse(missing.parent.exists())

    def test_reading_missing_config_does_not_create_files(self):
        empty = self.base / "empty-workspace"
        empty.mkdir(mode=0o700)
        with self.credential_only_operation(), self.assertRaises((FileNotFoundError, ui.AnnotationError)):
            recovery._read_config(empty)
        self.assertEqual(list(empty.iterdir()), [])

    def test_unsafe_config_permissions_are_rejected(self):
        self.config_path.chmod(0o644)
        with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
            recovery._read_config(self.workspace)
        self.assertEqual(self.config_path.read_bytes(), self.original_raw)
        self.assertEqual(stat.S_IMODE(self.config_path.stat().st_mode), 0o644)

    def test_symlink_config_is_rejected_without_modifying_target(self):
        target = self.base / "synthetic-config-target.json"
        self.config_path.rename(target)
        self.config_path.symlink_to(target)
        with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
            recovery._read_config(self.workspace)
        self.assertTrue(self.config_path.is_symlink())
        self.assertEqual(target.read_bytes(), self.original_raw)

    def test_hardlinked_config_is_rejected_without_publication_link_recovery(self):
        for name in ("config-alias.json", ".pending-SYNTHETIC-hardlink"):
            alias = self.workspace / name
            with self.subTest(alias=name):
                os.link(self.config_path, alias)
                try:
                    with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
                        recovery._read_config(self.workspace)
                    self.assertTrue(alias.exists())
                    self.assertEqual(self.config_path.stat().st_nlink, 2)
                    self.assert_original_config()
                finally:
                    if alias.exists():
                        alias.unlink()

    def test_existing_validator_rejection_prevents_backup_or_update(self):
        before = set(self.workspace.iterdir())
        with self.credential_only_operation(), patch.object(
                ui.AnnotationStore, "_validate_config",
                side_effect=ui.IntegrityError("Synthetic existing-config rejection")) as validator:
            with self.assertRaises(ui.AnnotationError):
                recovery.update_credentials(self.workspace, self.new_password)
        validator.assert_called()
        self.assert_original_config()
        self.assertEqual(set(self.workspace.iterdir()), before)
        self.assert_sentinels_unchanged()

    def test_invalid_existing_identity_configuration_is_not_repaired(self):
        invalid = deepcopy(self.original)
        invalid["roles"]["B"]["rater_id"] = invalid["roles"]["A"]["rater_id"]
        raw = ui._json_bytes(invalid)
        self.config_path.write_bytes(raw)
        before = set(self.workspace.iterdir())
        with self.credential_only_operation(), self.assertRaises(ui.AnnotationError):
            recovery.update_credentials(self.workspace, self.new_password)
        self.assertEqual(self.config_path.read_bytes(), raw)
        self.assertEqual(set(self.workspace.iterdir()), before)
        self.assert_sentinels_unchanged()

    def test_backup_and_atomic_config_write_are_inside_workspace_root_lock(self):
        original_lock = ui._file_lock
        original_write = ui._atomic_write
        active = False
        writes = []

        @contextmanager
        def tracked_lock(directory):
            nonlocal active
            self.assertEqual(Path(directory), self.workspace)
            with original_lock(directory):
                active = True
                try:
                    yield
                finally:
                    active = False

        def tracked_write(path, raw, **kwargs):
            self.assertTrue(active, "Credential publication happened outside the root lock")
            writes.append((Path(path), kwargs.get("exclusive", False)))
            return original_write(path, raw, **kwargs)

        with self.credential_only_operation(), patch.object(ui, "_file_lock", tracked_lock), \
                patch.object(ui, "_atomic_write", tracked_write):
            backup = recovery.update_credentials(self.workspace, self.new_password)
        self.assertEqual(writes, [(backup, True), (self.config_path, False)])
        self.assert_sentinels_unchanged()

    def test_config_write_failure_preserves_original_and_completed_backup(self):
        original_write = ui._atomic_write
        backups = []

        def fail_config_write(path, raw, **kwargs):
            if Path(path) == self.config_path:
                raise OSError("Synthetic atomic config write failure")
            original_write(path, raw, **kwargs)
            backups.append(Path(path))

        with self.credential_only_operation(), patch.object(ui, "_atomic_write", fail_config_write):
            with self.assertRaises((OSError, ui.AnnotationError)):
                recovery.update_credentials(self.workspace, self.new_password)
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), self.original_raw)
        self.assertEqual(stat.S_IMODE(backups[0].stat().st_mode), 0o600)
        self.assert_original_config()
        self.assertEqual(list(self.workspace.glob(".pending-*")), [])
        self.assert_sentinels_unchanged()


if __name__ == "__main__":
    unittest.main()
