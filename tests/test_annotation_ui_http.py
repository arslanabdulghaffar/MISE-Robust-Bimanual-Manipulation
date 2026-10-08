"""HTTP authorization and privacy tests; external synthetic fixtures only."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from annotation_ui_fixtures import make_fixture, complete_row, public_bytes
from mise.annotation_ui_app import COOKIE, Sessions, create_app
from mise.annotation_ui_store import configure


class AnnotationHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mise-ui-http-synthetic-")
        self.addCleanup(self.temp.cleanup)
        self.fixture = make_fixture(Path(self.temp.name))
        f = self.fixture
        configure(f['workspace'], {r: {'rater_id': f['rater_ids'][r], 'password': f['passwords'][r]} for r in ('A', 'B')})
        self.clock = [100.0]
        self.sessions = Sessions(clock=lambda: self.clock[0])
        self.app = create_app(f['public_root'], f['workspace'], sessions=self.sessions)
        self.client = self.new_client()
        self.csrf = None

    def new_client(self):
        client = TestClient(self.app, base_url='http://127.0.0.1:8765', client=('127.0.0.1', 60000))
        self.addCleanup(client.close)
        return client

    def login(self, role='A', client=None):
        client = client or self.client
        result = client.post('/api/login', json={'role': role, 'password': self.fixture['passwords'][role]})
        self.assertEqual(result.status_code, 200, result.text)
        self.csrf = result.json()['csrf_token']
        return result.json()['state']

    def save(self, state, *, client=None, **extra):
        row = complete_row(state['records'][0]['opaque_id'])
        fields = {k: v for k, v in row.items() if k != 'opaque_id'}
        data = {'opaque_id': row['opaque_id'], 'fields': fields, 'revision': state['revision'], 'complete': True, **extra}
        return (client or self.client).post('/api/save', json=data, headers={'X-CSRF-Token': self.csrf})

    def test_welcome_is_neutral_and_has_both_roles(self):
        result = self.client.get('/')
        self.assertEqual(result.status_code, 200)
        self.assertIn('Annotator A', result.text)
        self.assertIn('Annotator B', result.text)
        for identity in self.fixture['rater_ids'].values():
            self.assertNotIn(identity, result.text)

    def test_unauthenticated_responses_and_images_denied(self):
        for path in ('/api/state', '/api/completed', '/api/images/' + '0' * 64):
            self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.get('/api/session').json(), {'authenticated': False})

    def test_secure_cookie_and_no_store_security_headers(self):
        result = self.client.post('/api/login', json={'role': 'A', 'password': self.fixture['passwords']['A']})
        cookie = result.headers['set-cookie'].lower()
        self.assertIn('httponly', cookie)
        self.assertIn('samesite=strict', cookie)
        for path in ('/', '/assets/app.js', '/api/state', '/does-not-exist'):
            response = self.client.get(path)
            self.assertIn('no-store', response.headers['cache-control'])
            self.assertEqual(response.headers['x-frame-options'], 'DENY')
            self.assertIn("frame-ancestors 'none'", response.headers['content-security-policy'])

    def test_wrong_role_password_rejected(self):
        result = self.client.post('/api/login', json={'role': 'B', 'password': self.fixture['passwords']['A']})
        self.assertEqual(result.status_code, 401)
        self.assertEqual(self.client.get('/api/state').status_code, 401)

    def test_password_guessing_throttled(self):
        for _ in range(5):
            self.assertEqual(self.client.post('/api/login', json={'role': 'A', 'password': 'wrong'}).status_code, 401)
        self.assertEqual(self.client.post('/api/login', json={'role': 'A', 'password': 'wrong'}).status_code, 429)
        self.clock[0] += 61
        self.login()

    def test_login_invalidates_previous_operator_session(self):
        self.login('A')
        old_cookie = self.client.cookies.get(COOKIE)
        other = self.new_client()
        state = self.login('B', other)
        self.assertEqual(state['role'], 'B')
        self.assertNotEqual(old_cookie, other.cookies.get(COOKIE))
        self.assertEqual(self.client.get('/api/state').status_code, 401)

    def test_a_cannot_read_or_write_b_with_parameters(self):
        a = self.login('A')
        self.assertEqual(self.client.get('/api/state?role=B').status_code, 400)
        self.assertEqual(self.save(a, role='B').status_code, 400)
        self.assertEqual(self.client.get('/api/annotator_B/responses').status_code, 404)
        b = self.login('B')
        self.assertEqual(b['answered_count'], 0)
        self.assertTrue(all(r['rationale'] is None for r in b['records']))

    def test_b_cannot_read_or_write_a_with_parameters(self):
        a = self.login('A')
        self.assertEqual(self.save(a).status_code, 200)
        b = self.login('B')
        self.assertEqual(self.client.get('/api/state?role=A').status_code, 400)
        self.assertEqual(self.save(b, role='A').status_code, 400)
        self.assertEqual(self.client.get('/api/annotator_A/completed').status_code, 404)
        a = self.login('A')
        self.assertEqual(a['answered_count'], 1)

    def test_a_save_not_copied_into_b(self):
        a = self.login('A')
        saved = self.save(a)
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.json()['answered_count'], 1)
        b = self.login('B')
        self.assertEqual(b['answered_count'], 0)
        self.assertTrue(all(r['category'] is None for r in b['records']))

    def test_csrf_required_and_stale_tab_token_cannot_write(self):
        a = self.login()
        row = complete_row(a['records'][0]['opaque_id'])
        fields = {k: v for k, v in row.items() if k != 'opaque_id'}
        body = {'opaque_id': row['opaque_id'], 'fields': fields, 'revision': 0, 'complete': True}
        self.assertEqual(self.client.post('/api/save', json=body).status_code, 403)
        old = self.csrf
        self.login('B')
        self.assertEqual(self.client.post('/api/save', json=body, headers={'X-CSRF-Token': old}).status_code, 403)

    def test_logout_invalidates_copied_session(self):
        self.login()
        token = self.client.cookies.get(COOKIE)
        response = self.client.post('/api/logout', json={}, headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(response.status_code, 200)
        self.assertIn('storage', response.headers['clear-site-data'])
        self.client.cookies.set(COOKIE, token)
        self.assertEqual(self.client.get('/api/state').status_code, 401)

    def test_browser_restart_requires_auth_saved_draft_survives(self):
        a = self.login()
        self.assertEqual(self.save(a).status_code, 200)
        other = self.new_client()
        self.assertEqual(other.get('/api/state').status_code, 401)
        resumed = self.login('A', other)
        self.assertEqual(resumed['answered_count'], 1)
        self.assertEqual(resumed['current_index'], 1)

    def test_idle_expiration_requires_new_login(self):
        self.login()
        self.clock[0] += 1801
        self.assertEqual(self.client.get('/api/state').status_code, 401)

    def test_absolute_expiration(self):
        self.login()
        for _ in range(44):
            self.clock[0] += 1000
            response = self.client.get('/api/state')
        self.assertEqual(response.status_code, 401)

    def test_host_origin_and_remote_peer_denied(self):
        self.assertEqual(self.client.get('/', headers={'Host': 'attacker.invalid'}).status_code, 403)
        self.assertEqual(self.client.post('/api/login', json={'role': 'A', 'password': 'notused'}, headers={'Origin': 'https://attacker.invalid'}).status_code, 403)
        self.assertEqual(self.client.get('/', headers={'Sec-Fetch-Site': 'cross-site'}).status_code, 403)
        with TestClient(self.app, base_url='http://127.0.0.1:8765', client=('192.0.2.1', 60000)) as remote:
            self.assertEqual(remote.get('/').status_code, 403)

    def test_json_only_bounded_requests(self):
        self.assertEqual(self.client.post('/api/login', content='role=A').status_code, 415)
        self.assertEqual(self.client.post('/api/login', content='x' * 70000, headers={'Content-Type': 'application/json'}).status_code, 413)
        self.assertEqual(self.client.post('/api/login', content='{"role":"A","role":"B","password":"x"}', headers={'Content-Type': 'application/json'}).status_code, 400)

    def test_no_public_response_configuration_or_research_routes(self):
        self.login()
        for path in ('/config.json', '/human_responses_local/annotator_A/draft-state.json',
                     '/data/reviewer_round2_experiment_d_v1/annotations/private/private-map.json',
                     '/assets/../config.json', '/api/images/../../private-map.json', '/docs', '/openapi.json'):
            self.assertIn(self.client.get(path).status_code, (400, 404))

    def test_authenticated_image_bytes_unchanged(self):
        a = self.login()
        row = a['records'][0]
        original = (self.fixture['packages']['A'] / row['native_RGB']).read_bytes()
        image = self.client.get('/api/images/' + row['opaque_id'])
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.content, original)

    def test_stale_revision_does_not_overwrite(self):
        a = self.login()
        self.assertEqual(self.save(a).status_code, 200)
        self.assertEqual(self.save(a).status_code, 409)
        self.assertEqual(self.client.get('/api/state').json()['revision'], 1)

    def test_write_failure_returns_error_not_success(self):
        a = self.login()
        with patch('mise.annotation_ui_store.os.replace', side_effect=OSError('synthetic failure')):
            self.assertEqual(self.save(a).status_code, 503)
        self.assertEqual(self.client.get('/api/state').json()['answered_count'], 0)

    def test_finish_requires_every_row_identity_and_attestation(self):
        a = self.login()
        result = self.client.post('/api/finish', json={'revision': 0, 'rater_id': a['rater_id'], 'independent_blinded': True}, headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(result.status_code, 400)
        self.assertFalse((self.fixture['workspace'] / 'annotator_A/completed-response.json').exists())

    def test_public_packages_unchanged_after_entry(self):
        before = public_bytes(self.fixture)
        a = self.login()
        self.save(a)
        self.client.get('/api/state')
        self.assertEqual(before, public_bytes(self.fixture))

    def test_unauthenticated_mutations_are_denied(self):
        row = complete_row('0' * 64)
        fields = {k: v for k, v in row.items() if k != 'opaque_id'}
        self.assertEqual(self.client.post('/api/save', json={'opaque_id': row['opaque_id'], 'fields': fields, 'revision': 0, 'complete': True}).status_code, 401)
        self.assertEqual(self.client.post('/api/finish', json={'revision': 0, 'rater_id': 'SYNTHETIC', 'independent_blinded': True}).status_code, 401)

    def test_non_ascii_csrf_is_rejected_without_server_error(self):
        self.login()
        self.assertEqual(self.client.post('/api/logout', json={}, headers=[(b'x-csrf-token', b'\xff')]).status_code, 403)

    def test_maximum_unicode_rationale_is_durably_accepted(self):
        a = self.login()
        row = complete_row(a['records'][0]['opaque_id'], rationale='\U0001f9ea' * 4000)
        fields = {k: v for k, v in row.items() if k != 'opaque_id'}
        result = self.client.post('/api/save', json={'opaque_id': row['opaque_id'], 'fields': fields, 'revision': 0, 'complete': True}, headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['records'][0]['rationale'], row['rationale'])


if __name__ == '__main__':
    unittest.main()
