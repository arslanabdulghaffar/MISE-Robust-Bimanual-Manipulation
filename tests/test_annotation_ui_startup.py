"""Startup-only regression tests: no human entry, source images, or data reads."""
import contextlib
import importlib.util
import io
from pathlib import Path
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('mise_ui_launcher_test', ROOT / 'scripts/run_mise_annotation_ui.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='mise-ui-startup-only-')
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name) / 'private workspace'

    def run_launcher(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = launcher.main(['--workspace', str(self.workspace), *extra])
        return result, out.getvalue(), err.getvalue()

    def fake_existing_config(self):
        # Only a file-existence fixture; never a credential or human identity.
        self.workspace.mkdir()
        (self.workspace / 'config.json').touch()

    def test_missing_config_fails_without_creating_workspace(self):
        with patch('mise.annotation_ui_app.create_app') as create:
            result, _, error = self.run_launcher('--no-browser')
        self.assertEqual(result, 1)
        self.assertFalse(self.workspace.exists())
        create.assert_not_called()
        self.assertIn('Server not started', error)
        self.assertIn('--setup', error)
        self.assertIn('--workspace', error)

    def test_missing_config_with_existing_draft_never_suggests_reset(self):
        directory = self.workspace / 'annotator_A'
        directory.mkdir(parents=True)
        marker = directory / 'draft-state.json'
        marker.touch()  # Empty existence marker, not an annotation.
        result, _, error = self.run_launcher('--no-browser')
        self.assertEqual(result, 1)
        self.assertIn('Do NOT reset', error)
        self.assertNotIn(' --setup', error)
        self.assertTrue(marker.exists())
        self.assertEqual(marker.stat().st_size, 0)
        self.assertFalse((self.workspace / 'config.json').exists())

    def test_custom_workspace_command_is_shell_quoted(self):
        command = launcher.setup_command(self.workspace)
        self.assertIn("'" + str(self.workspace) + "'", command)

    def test_existing_config_contents_remain_store_responsibility(self):
        self.fake_existing_config()
        self.assertTrue(launcher.configuration_ready(self.workspace))
        self.assertEqual((self.workspace / 'config.json').stat().st_size, 0)

    def test_loopback_binding_and_security_options_unchanged(self):
        self.fake_existing_config()
        with patch('mise.annotation_ui_app.create_app', return_value=object()) as create, patch('uvicorn.run') as run:
            result, _, _ = self.run_launcher('--no-browser')
        self.assertEqual(result, 0)
        create.assert_called_once_with(launcher.PUBLIC, self.workspace)
        self.assertEqual(run.call_args.kwargs['host'], '127.0.0.1')
        self.assertEqual(run.call_args.kwargs['port'], 8765)
        self.assertFalse(run.call_args.kwargs['proxy_headers'])
        self.assertFalse(run.call_args.kwargs['access_log'])

    def test_custom_server_port_is_retained(self):
        self.fake_existing_config()
        with patch('mise.annotation_ui_app.create_app', return_value=object()), patch('uvicorn.run') as run:
            result, _, _ = self.run_launcher('--port', '8766', '--no-browser')
        self.assertEqual(result, 0)
        self.assertEqual(run.call_args.kwargs['port'], 8766)

    def test_remote_session_prints_forwarding_help_without_opening_server_browser(self):
        self.fake_existing_config()
        with patch('mise.annotation_ui_app.create_app', return_value=object()), patch('uvicorn.run'), patch.object(launcher, 'remote_terminal', return_value=True), patch.object(launcher.threading, 'Timer') as timer:
            result, out, _ = self.run_launcher()
        self.assertEqual(result, 0)
        self.assertIn('Forward a Port', out)
        self.assertIn('8765', out)
        self.assertIn('may differ', out)
        timer.assert_not_called()

    def test_local_browser_behavior_preserved(self):
        self.fake_existing_config()
        with patch('mise.annotation_ui_app.create_app', return_value=object()), patch('uvicorn.run'), patch.object(launcher, 'remote_terminal', return_value=False), patch.object(launcher.threading, 'Timer') as timer:
            result, _, _ = self.run_launcher()
        self.assertEqual(result, 0)
        timer.return_value.start.assert_called_once()

    def test_no_browser_flag_remains_effective(self):
        self.fake_existing_config()
        with patch('mise.annotation_ui_app.create_app', return_value=object()), patch('uvicorn.run'), patch.object(launcher, 'remote_terminal', return_value=False), patch.object(launcher.threading, 'Timer') as timer:
            self.run_launcher('--no-browser')
        timer.assert_not_called()

    def test_ssh_environment_is_detected_without_disclosing_connection_details(self):
        with patch.dict(launcher.os.environ, {'SSH_CONNECTION': 'present'}, clear=True):
            self.assertTrue(launcher.remote_terminal())
        with patch.dict(launcher.os.environ, {}, clear=True):
            self.assertFalse(launcher.remote_terminal())

    def test_real_loopback_http_and_forwarded_host_without_annotation_workspace(self):
        import uvicorn
        from mise.annotation_ui_app import create_app

        class NoAnnotationStore:
            def state(self, role):
                raise AssertionError('Unauthenticated connectivity test must not access responses')

        with patch('mise.annotation_ui_app.AnnotationStore', return_value=NoAnnotationStore()):
            app = create_app(Path(self.tmp.name) / 'unused-public', self.workspace)
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=port,
            proxy_headers=False, access_log=False, log_level='error'))
        thread = threading.Thread(target=lambda: server.run(sockets=[listener]), daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 5
            while not server.started and time.monotonic() < deadline:
                time.sleep(.02)
            self.assertTrue(server.started)
            client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            url = f'http://127.0.0.1:{port}'
            with client.open(url + '/', timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b'MISE Experiment D', response.read())
            # A local forwarding port need not equal the Linux listener's port.
            request = urllib.request.Request(url + '/', headers={
                'Host': 'localhost:54321', 'Origin': 'http://localhost:54321'})
            with client.open(request, timeout=3) as response:
                self.assertEqual(response.status, 200)
            with self.assertRaises(urllib.error.HTTPError) as rejected:
                client.open(url + '/api/state', timeout=3)
            self.assertEqual(rejected.exception.code, 401)
            self.assertFalse(self.workspace.exists())
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            listener.close()
            self.assertFalse(thread.is_alive())


if __name__ == '__main__':
    unittest.main()
