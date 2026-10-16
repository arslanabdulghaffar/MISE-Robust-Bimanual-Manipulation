"""Explicit synthetic Chromium workflow; never point this at a real workspace."""
from pathlib import Path
import argparse
import hashlib
import json
import socket
import tempfile
import threading
import time

import uvicorn
from playwright.sync_api import sync_playwright, expect
from test_adjudication_ui import make_disputed_package
from mise.adjudication_ui_app import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    checks = []
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='mise-adjudication-browser-synthetic-') as folder:
        fixture = make_disputed_package(Path(folder), count=32)
        app = create_app(fixture['config'])
        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        origin = f'http://127.0.0.1:{port}'
        server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=port,
                                              access_log=False, log_level='error', proxy_headers=False))
        thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        assert server.started
        try:
            with sync_playwright() as automation:
                browser = automation.chromium.launch(headless=True, chromium_sandbox=False)
                version = browser.version
                context = browser.new_context(viewport={'width': 1280, 'height': 950})
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin + '/') else route.abort())
                page.goto(origin)
                expect(page.locator('#enroll-form')).to_be_visible()
                for suffix in ['independent', 'third', 'original', 'materials']:
                    expect(page.locator('#enroll-' + suffix)).not_to_be_checked()
                page.locator('#rater-id').fill(fixture['third_id'])
                page.locator('#enroll-password').fill(fixture['password'])
                page.locator('#confirm-password').fill(fixture['password'])
                for suffix in ['independent', 'third', 'original', 'materials']:
                    page.locator('#enroll-' + suffix).check()
                page.locator('#enroll-submit').click()
                expect(page.locator('#annotation-screen')).to_be_visible()
                expect(page.locator('#category')).to_be_enabled()
                for field in ['category', 'cue', 'target_visibility', 'rationale']:
                    expect(page.locator('#' + field)).to_have_value('')
                expect(page.locator('#finish')).to_be_disabled()
                checks.append('Enrollment creates own login and all 32 answer controls start blank.')

                page.locator('#save-next').click()
                expect(page.locator('#item-title')).to_have_text('Image 1 of 32')
                expect(page.locator('#category-error')).to_be_visible()
                checks.append('Incomplete Save & Next stays on the current image.')

                page.evaluate('''() => {
                    const original = window.fetch;
                    let first = true;
                    window.fetch = async (...args) => {
                        if (args[0] === '/api/save' && first) {
                            first = false;
                            await new Promise(resolve => setTimeout(resolve, 1300));
                        }
                        return original(...args);
                    };
                }''')
                choices = {field: page.locator('#' + field + ' option').nth(1).get_attribute('value')
                           for field in ['category', 'cue', 'target_visibility']}
                for field, choice in choices.items():
                    page.locator('#' + field).select_option(choice)
                page.locator('#rationale').fill('SYNTHETIC earlier text, not a research annotation.')
                page.wait_for_timeout(1000)
                latest = 'SYNTHETIC latest text typed during a pending save; not a research annotation.'
                page.locator('#rationale').fill(latest)
                page.locator('#save-next').click()
                expect(page.locator('#item-title')).to_have_text('Image 2 of 32', timeout=15000)
                saved = page.request.get(origin + '/api/state').json()
                assert saved['records'][0]['rationale'] == latest and saved['answered_count'] == 1
                checks.append('Serialized autosave and Save & Next preserve edits typed during a pending write.')

                page.reload()
                expect(page.locator('#item-title')).to_have_text('Image 2 of 32')
                expect(page.locator('#category')).to_be_enabled()
                checks.append('Reload restores saved progress at the first incomplete image.')
                # Simulate a second writer only inside this disposable synthetic fixture.
                state = page.request.get(origin + '/api/state').json()
                session = page.request.get(origin + '/api/session').json()
                fields = {key: state['records'][1][key] for key in ['category', 'cue', 'target_visibility', 'rationale']}
                fields['rationale'] = 'SYNTHETIC second-writer draft.'
                response = page.request.post(origin + '/api/save', headers={'X-CSRF-Token': session['csrf_token']},
                    data={'opaque_id': state['records'][1]['opaque_id'], 'fields': fields,
                          'revision': state['revision'], 'complete': False})
                assert response.status == 200
                page.locator('#rationale').fill('SYNTHETIC stale browser text.')
                page.locator('#save-draft').click()
                expect(page.locator('#workspace-error')).to_be_visible()
                expect(page.locator('#save-next')).to_be_disabled()
                page.once('dialog', lambda dialog: dialog.accept())
                page.locator('#reload-draft').click()
                expect(page.locator('#rationale')).to_have_value('SYNTHETIC second-writer draft.')
                checks.append('Revision conflict blocks stale writes and explicit reload restores the newer saved draft.')

                for index in range(1, 32):
                    expect(page.locator('#item-title')).to_have_text(f'Image {index + 1} of 32')
                    expect(page.locator('#category')).to_be_enabled()
                    if index == 31:
                        expect(page.locator('#finish')).to_be_disabled()
                    for field, choice in choices.items():
                        page.locator('#' + field).select_option(choice)
                    page.locator('#rationale').fill(f'SYNTHETIC browser fixture item {index + 1}; not a human research answer.')
                    page.locator('#save-next').click()
                    if index < 31:
                        expect(page.locator('#item-title')).to_have_text(f'Image {index + 2} of 32')
                expect(page.locator('#finish')).to_be_enabled()
                page.locator('#finish').click()
                expect(page.locator('#confirm-finish')).to_be_disabled()
                for suffix in ['independent', 'third', 'original', 'materials']:
                    expect(page.locator('#finish-' + suffix)).not_to_be_checked()
                    page.locator('#finish-' + suffix).check()
                expect(page.locator('#confirm-finish')).to_be_enabled()
                page.locator('#confirm-finish').click()
                expect(page.locator('#complete-screen')).to_be_visible(timeout=15000)
                raw = (fixture['workspace'] / 'completed-submission.json').read_bytes()
                final = json.loads(raw)
                assert len(final['annotation']['records']) == 32
                assert final['package_sha256'] == fixture['config']['package_sha256']
                expect(page.locator('#receipt-sha')).to_have_text(hashlib.sha256(raw).hexdigest())
                checks.append('Only all 32 completed entries and four explicit final attestations produce a durable matching receipt.')

                page.locator('#complete-logout').click()
                expect(page.locator('#login-form')).to_be_visible()
                assert page.locator('#receipt-rater').inner_text() == ''
                assert page.locator('#receipt-sha').inner_text() == ''
                assert page.locator('#rationale').input_value() == ''
                page.reload()
                expect(page.locator('#login-form')).to_be_visible()
                page.locator('#password').fill(fixture['password'])
                page.locator('#login-submit').click()
                expect(page.locator('#complete-screen')).to_be_visible()
                assert (fixture['workspace'] / 'completed-submission.json').read_bytes() == raw
                checks.append('Logout clears answer and identity DOM; a new login restores the locked receipt without changing the submission.')
                page.set_viewport_size({'width': 390, 'height': 844})
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1')
                page.locator('#complete-logout').click()
                expect(page.locator('#login-form')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1')
                assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0')
                assert not errors, errors
                checks.append('390px layout has no horizontal overflow; no browser storage or JavaScript errors.')
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), 'Synthetic server did not exit cleanly'
            sock.close()
    report = {'schema': 'mise.adjudication-ui.synthetic-browser-check.v1', 'status': 'PASS',
              'browser': 'Chromium ' + version, 'checks': checks, 'count': len(checks),
              'elapsed_seconds': round(time.monotonic() - started, 3),
              'fixture_only': True, 'real_research_package_or_responses_accessed': False,
              'real_human_answers_supplied': False, 'scientific_execution': False}
    with args.report.open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'status': 'PASS', 'browser_checks': len(checks), 'browser': version,
                      'elapsed_seconds': report['elapsed_seconds']}))


if __name__ == '__main__':
    main()
