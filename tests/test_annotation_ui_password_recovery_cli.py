"""Synthetic recovery lifecycle tests; no live processes, ports or credentials."""
import contextlib
import getpass
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "mise_recovery_cli_test", ROOT / "scripts/reset_mise_annotation_b_password.py")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)
ORIGINAL_STOP = recovery._stop_verified_server
ORIGINAL_START = recovery._start_server


class RecoveryLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-recovery-cli-")
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name) / "private"
        self.workspace.mkdir(mode=0o700)
        self.server = {"pid": 123456789, "port": 8765, "executable": "/synthetic/python",
                       "workspace": self.workspace, "start": "SYNTHETIC"}
        self.output = io.StringIO()
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(contextlib.redirect_stdout(self.output))
        self.stack.enter_context(contextlib.redirect_stderr(self.output))
        self.stack.enter_context(patch.object(recovery.sys.stdin, "isatty", return_value=True))
        self.read = self.stack.enter_context(patch.object(recovery, "_read_config", return_value={}))
        self.validate = self.stack.enter_context(patch.object(recovery, "validate_new_password"))
        self.stop = self.stack.enter_context(patch.object(recovery, "_stop_verified_server"))
        self.update = self.stack.enter_context(patch.object(recovery, "update_credentials"))
        self.start = self.stack.enter_context(patch.object(recovery, "_start_server", return_value=987654321))
        self.reserve = self.stack.enter_context(patch.object(recovery, "_reserve_port"))
        self.servers = self.stack.enter_context(patch.object(
            recovery, "_matching_servers", side_effect=[[self.server], [self.server], []]))
        self.confirm = self.stack.enter_context(patch("builtins.input", return_value="RESET B"))
        self.password = "SYNTHETIC brand new password"
        self.secret = self.stack.enter_context(patch.object(
            recovery.getpass, "getpass", side_effect=[self.password, self.password]))

    def run_cli(self):
        result = recovery.main(["--workspace", str(self.workspace)])
        self.assertNotIn(self.password, self.output.getvalue())
        return result

    def test_confirmation_then_validation_stop_rotation_and_restart_order(self):
        events = []
        self.validate.side_effect = lambda *_: events.append("validate")
        self.stop.side_effect = lambda *_: events.append("stop")
        self.update.side_effect = lambda *_: events.append("update")
        self.start.side_effect = lambda *_: events.append("start") or 987654321
        self.assertEqual(self.run_cli(), 0)
        self.assertEqual(events, ["validate", "stop", "update", "start"])
        self.stop.assert_called_once_with(self.server)
        self.update.assert_called_once_with(self.workspace, self.password)
        self.start.assert_called_once_with("/synthetic/python", self.workspace, 8765)
        self.assertIn("Ready:", self.output.getvalue())

    def test_noninteractive_input_cannot_read_config_or_stop_server(self):
        with patch.object(recovery.sys.stdin, "isatty", return_value=False):
            with self.assertRaises(SystemExit):
                self.run_cli()
        self.read.assert_not_called()
        self.secret.assert_not_called()
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_cancel_keeps_service_and_credentials_untouched(self):
        self.confirm.return_value = "cancel"
        self.assertEqual(self.run_cli(), 1)
        self.secret.assert_not_called()
        self.read.assert_not_called()
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_hidden_input_failure_stops_without_echo_or_changes(self):
        self.secret.side_effect = getpass.GetPassWarning("Hidden input unavailable")
        self.assertEqual(self.run_cli(), 1)
        self.read.assert_not_called()
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_password_mismatch_never_stops_the_service(self):
        self.secret.side_effect = [self.password, "SYNTHETIC different password"]
        self.assertEqual(self.run_cli(), 1)
        self.read.assert_not_called()
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_invalid_new_password_keeps_service_untouched(self):
        self.validate.side_effect = recovery.ui.AnnotationError("Invalid new password")
        self.assertEqual(self.run_cli(), 1)
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_server_change_while_typing_fails_without_stopping_either_process(self):
        self.servers.side_effect = [[self.server], [{**self.server, "start": "DIFFERENT"}]]
        self.assertEqual(self.run_cli(), 1)
        self.stop.assert_not_called()
        self.update.assert_not_called()

    def test_more_than_one_server_prevents_password_prompt(self):
        self.servers.side_effect = [[self.server, {**self.server, "pid": 42}]]
        self.assertEqual(self.run_cli(), 1)
        self.secret.assert_not_called()
        self.stop.assert_not_called()

    def test_another_server_remaining_prevents_rotation(self):
        self.servers.side_effect = [[self.server], [self.server], [self.server]]
        self.assertEqual(self.run_cli(), 1)
        self.update.assert_not_called()
        self.start.assert_not_called()

    def test_stop_timeout_never_writes_or_force_kills(self):
        self.stop.side_effect = recovery.ui.AnnotationError("UI has not stopped")
        self.assertEqual(self.run_cli(), 1)
        self.update.assert_not_called()
        self.start.assert_not_called()

    def test_occupied_port_after_stop_prevents_rotation(self):
        self.reserve.side_effect = recovery.ui.AnnotationError("Port occupied")
        self.assertEqual(self.run_cli(), 1)
        self.update.assert_not_called()
        self.start.assert_not_called()

    def test_write_failure_keeps_service_stopped_for_review(self):
        self.update.side_effect = OSError("SYNTHETIC fsync failure")
        self.assertEqual(self.run_cli(), 1)
        self.start.assert_not_called()
        self.assertIn("write may have completed", self.output.getvalue())

    def test_startup_failure_does_not_reset_again(self):
        self.start.side_effect = recovery.ui.AnnotationError("UI startup failed")
        self.assertEqual(self.run_cli(), 1)
        self.update.assert_called_once()
        self.start.assert_called_once()

    def test_pidfd_identity_change_sends_no_signal(self):
        with patch.object(recovery.os, "pidfd_open", return_value=999999), \
             patch.object(recovery.os, "close") as close, \
             patch.object(recovery.signal, "pidfd_send_signal") as send, \
             patch.object(recovery, "_server_metadata", return_value={**self.server, "start": "CHANGED"}):
            with self.assertRaises(recovery.ui.AnnotationError):
                ORIGINAL_STOP(self.server)
        send.assert_not_called()
        close.assert_called_once_with(999999)

    def test_http_success_requires_spawned_process_listener(self):
        child = MagicMock(pid=123456789)
        child.poll.return_value = None
        client = MagicMock()
        client.open.return_value.__enter__.return_value.status = 200
        with patch.object(recovery.subprocess, "Popen", return_value=child), \
             patch.object(recovery.urllib.request, "build_opener", return_value=client), \
             patch.object(recovery, "_owns_listener", side_effect=[False, True, True]) as owns, \
             patch.object(recovery.time, "sleep"):
            self.assertEqual(ORIGINAL_START("/synthetic/python", self.workspace, 8765), child.pid)
        self.assertEqual(owns.call_count, 3)
        client.open.assert_called_once()
        self.assertIn(str(child.pid), self.output.getvalue())

    def test_startup_timeout_reports_spawned_pid_without_starting_twice(self):
        child = MagicMock(pid=123456789)
        child.poll.return_value = None
        with patch.object(recovery.subprocess, "Popen", return_value=child) as spawn, \
             patch.object(recovery.urllib.request, "build_opener") as opener, \
             patch.object(recovery, "_owns_listener", return_value=False), \
             patch.object(recovery.time, "monotonic", side_effect=[0, 1, 61]), \
             patch.object(recovery.time, "sleep"):
            with self.assertRaisesRegex(recovery.ui.AnnotationError, str(child.pid)):
                ORIGINAL_START("/synthetic/python", self.workspace, 8765)
        spawn.assert_called_once()
        opener.return_value.open.assert_not_called()
        self.assertIn(str(child.pid), self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
