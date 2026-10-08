#!/usr/bin/env python3
"""Synthetic-only headless Chromium smoke, with no extra browser Python library.

Requires Node >=22 with built-in WebSocket and a local Chromium binary. Outputs
stay in a new /tmp directory; no real package or response workspace is accepted.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests'), str(ROOT / 'scripts')]
sys.dont_write_bytecode = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium', type=Path)
    args = parser.parse_args()
    candidates = [args.chromium] if args.chromium else [
        Path(p) for p in [shutil.which('chromium'), shutil.which('chromium-browser'), shutil.which('google-chrome')] if p]
    if not candidates:
        candidates = sorted((Path.home() / '.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))
    if not candidates or not candidates[-1].is_file() or not shutil.which('node'):
        parser.error('A local Chromium binary and Node >=22 are required; use --chromium PATH.')
    from test_mise_annotation_ui import NoResearchImports, no_scientific_files
    sys.meta_path.insert(0, NoResearchImports())
    sys.addaudithook(no_scientific_files)
    from annotation_ui_fixtures import make_fixture, public_bytes
    from mise.annotation_ui_store import configure
    from mise.annotation_ui_app import create_app
    import uvicorn
    output = Path(tempfile.mkdtemp(prefix='mise-annotation-ui-smoke-'))
    f = make_fixture(output)
    before = public_bytes(f)
    configure(f['workspace'], {role: {'rater_id': f['rater_ids'][role], 'password': f['passwords'][role]} for role in ('A', 'B')})
    app = create_app(f['public_root'], f['workspace'])
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=port, access_log=False, proxy_headers=False, log_level='warning'))
    thread = threading.Thread(target=lambda: server.run(sockets=[listener]), daemon=True)
    thread.start()
    browser = None
    try:
        deadline = time.monotonic() + 20
        while not server.started:
            if time.monotonic() > deadline: raise RuntimeError('Synthetic server did not start')
            time.sleep(.05)
        profile = output / 'browser-profile'
        browser = subprocess.Popen([str(candidates[-1]), '--headless', '--no-sandbox',
            '--disable-dev-shm-usage', '--disable-background-networking', '--disable-component-update',
            '--disable-default-apps', '--no-first-run', '--no-default-browser-check',
            '--password-store=basic', '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
            f'--user-data-dir={profile}', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        active_port = profile / 'DevToolsActivePort'
        deadline = time.monotonic() + 20
        while not active_port.exists():
            if browser.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('Synthetic headless browser did not start')
            time.sleep(.05)
        debug_port = int(active_port.read_text().splitlines()[0])
        packages = app.state.annotation_store.packages
        payload = {'synthetic': True, 'output': str(output), 'url': f'http://127.0.0.1:{port}',
                   'debug': f'http://127.0.0.1:{debug_port}', 'passwords': f['passwords'], 'rater_ids': f['rater_ids'],
                   'first_id': {r: packages[r]['order'][0] for r in ('A', 'B')},
                   'first_boundary': {r: packages[r]['manifest']['records'][0]['boundary_definition'] for r in ('A', 'B')}}
        result = subprocess.run(['node', str(ROOT / 'scripts/smoke_mise_annotation_ui.mjs')],
                                input=json.dumps(payload), text=True, timeout=240)
        if result.returncode: raise RuntimeError('Synthetic browser smoke failed; see preceding error')
        assert before == public_bytes(f)
        raw, receipt = app.state.annotation_store.completed('A')
        assert receipt['validator_status'] == 'PASS' and json.loads(raw)['annotation_status'] == 'COMPLETED'
        assert not (f['workspace'] / 'annotator_B/completed-response.json').exists()
        print('Synthetic final response: actual frozen v2 validator PASS. Original synthetic bytes unchanged.')
        print(f'Screenshots and synthetic-only workspace: {output}')
        return 0
    finally:
        if browser is not None:
            browser.terminate()
            try: browser.wait(timeout=10)
            except subprocess.TimeoutExpired:
                browser.kill(); browser.wait(timeout=10)
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()
        if thread.is_alive(): raise RuntimeError('Synthetic UI server failed to stop')
        print('Synthetic server and browser stopped. No real human session was started.')


if __name__ == '__main__':
    raise SystemExit(main())
