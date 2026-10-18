"""Synthetic recovery guard/lifecycle checks; no model, renderer or science run."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d2_recovery_readiness_v3 as g
from mise import reviewer_round2_d2_recovery_worker_v3 as w
from mise import reviewer_round2_d2_institutional_backup_readiness_v2 as old
from mise import reviewer_round2_d_worker_annotation_first_v1 as frozen


def descriptor(path='private/fixture.json'):
    return {'path': path, 'bytes': 1, 'sha256': 'a' * 64}


def plan_fixture():
    return {
        'schema': 'mise.D2.retained-prefix-recovery-plan.v3',
        'status': 'ONE_NEW_ATTEMPT_FOR_UNGENERATED_ORIGINAL_SUFFIX', 'operation': g.D2,
        'prior_authority_sha256': g.OLD_AUTHORITY_SHA, 'prior_head': g.OLD_HEAD,
        'scope_sha256': g.SCOPE_SHA, 'matrix_sha256': g.MATRIX_SHA[g.D2],
        'completed_prefix_count': 30, 'remaining_start': 30,
        'remaining_stop_exclusive': 900, 'total_assignments': 900,
        'prefix_last_event_sha256': 'b' * 64,
        **{k: descriptor() for k in ('retained_attempt_manifest', 'prefix_verification',
            'original_authority', 'original_preflight', 'original_run_started', 'prior_supervisor_exit')},
        'expires_at_utc': g.FIXED_EXPIRY, 'initial_admission_deadline_utc': g.INITIAL_CUTOFF,
        'recovery_semantics': {
            'historical_run_resumed_in_place': False, 'historical_outputs_modified': False,
            'completed_scientific_episodes_repeated': False,
            'interrupted_admission_repeated_for_original_index': 30,
            'historical_no_retry_guard_changed': False,
            'new_author_decision_permits_single_recovery_attempt': True,
            'further_retries_or_resume_authorized': False, 'D2_D3_effect_analysis_authorized': False,
        },
    }


def approval_fixture(document):
    return {
        'schema': 'mise.D2.semantic-completion-approval.v3', 'explicit_completion_approval': True,
        'operation': g.D2, 'source_text_utf8_exact': 'i approve complete this',
        'source_text_sha256': hashlib.sha256(b'i approve complete this').hexdigest(),
        'author_identity': 'Genuine author reply in conversation',
        'recorded_at_utc': '2026-10-18T00:00:00+00:00',
        'agent_derived_authority_payload_sha256': g.approval_payload_sha256(document),
        'hash_specific_author_approval': False,
        'interpretation': {'completed_prefix_preserved': 30, 'remaining_original_assignments': 870,
            'prior_incomplete_assignment_index': 30, 'new_single_attempt_only': True,
            'original_expiry_retained': True, 'scientific_effect_analysis_authorized': False,
            'old_authorities_rewritten': False},
    }


def permit_fixture(root):
    return {'operation': g.D2, 'authority_sha256': 'a' * 64,
            'matrix_sha256': g.MATRIX_SHA[g.D2], 'root': str(root),
            'document': {}, 'reservation_expires_at_utc': g.FIXED_EXPIRY,
            'recovery': {'prefix_last_event_sha256': 'b' * 64,
                         'prior_authority_sha256': g.OLD_AUTHORITY_SHA}}


class GuardContracts(unittest.TestCase):
    def test_exact_plan_accepted_without_science(self):
        source = plan_fixture()
        result = g.validate_recovery_plan(source)
        self.assertEqual(result, source)
        self.assertIsNot(result, source)

    def test_population_prefix_window_and_scope_mutations_denied(self):
        mutations = {'completed_prefix_count': 29, 'remaining_start': 31,
            'remaining_stop_exclusive': 901, 'total_assignments': 870,
            'prior_authority_sha256': 'c' * 64, 'prior_head': 'd' * 40,
            'scope_sha256': 'e' * 64, 'matrix_sha256': 'f' * 64,
            'expires_at_utc': '2026-11-02T00:00:00Z',
            'initial_admission_deadline_utc': '2026-10-20T00:00:00Z'}
        for key, value in mutations.items():
            with self.subTest(key=key):
                p = plan_fixture(); p[key] = value
                with self.assertRaises(g.AdmissionDenied):
                    g.validate_recovery_plan(p)

    def test_operational_scope_cannot_enable_reexecution_or_effect_analysis(self):
        for key in ('historical_run_resumed_in_place', 'historical_outputs_modified',
                    'completed_scientific_episodes_repeated', 'historical_no_retry_guard_changed',
                    'further_retries_or_resume_authorized', 'D2_D3_effect_analysis_authorized'):
            with self.subTest(key=key):
                p = plan_fixture(); p['recovery_semantics'][key] = True
                with self.assertRaises(g.AdmissionDenied):
                    g.validate_recovery_plan(p)

    def test_absolute_and_traversal_input_descriptors_denied(self):
        for name in ('/tmp/other.json', '../other.json', 'a/../other.json'):
            with self.subTest(path=name):
                p = plan_fixture(); p['original_preflight']['path'] = name
                with self.assertRaises(g.AdmissionDenied):
                    g.validate_recovery_plan(p)

    def test_genuine_semantic_approval_accepted(self):
        document = {'approval': descriptor(), 'scope': 'synthetic'}
        g.validate_approval(approval_fixture(document), document)

    def test_false_hash_specific_approval_denied(self):
        document = {'approval': descriptor(), 'scope': 'synthetic'}
        a = approval_fixture(document); a['hash_specific_author_approval'] = True
        with self.assertRaises(g.AdmissionDenied):
            g.validate_approval(a, document)

    def test_wrong_author_text_or_agent_binding_denied(self):
        document = {'approval': descriptor(), 'scope': 'synthetic'}
        for field, value in [('source_text_utf8_exact', 'Approve D2 publication and execution'),
                             ('agent_derived_authority_payload_sha256', 'f' * 64),
                             ('source_text_sha256', 'f' * 64)]:
            with self.subTest(field=field):
                a = approval_fixture(document); a[field] = value
                with self.assertRaises(g.AdmissionDenied):
                    g.validate_approval(a, document)

    def test_approval_cannot_expand_effect_or_retry_scope(self):
        document = {'approval': descriptor(), 'scope': 'synthetic'}
        a = approval_fixture(document); a['interpretation']['scientific_effect_analysis_authorized'] = True
        with self.assertRaises(g.AdmissionDenied):
            g.validate_approval(a, document)

    def test_old_approval_schema_is_not_recovery_authority(self):
        with self.assertRaises(g.AdmissionDenied):
            g.validate_approval({'schema': 'mise.D2.operation-approval.institutional-backup.v2'}, {})

    def test_prefix_and_outside_indices_denied_before_registry_lookup(self):
        for index in (-1, 0, 29, 900, True, 30.0):
            with self.subTest(index=index):
                with self.assertRaises(g.AdmissionDenied):
                    g.worker_model({'operation': g.D2}, index)

    def test_suffix_indices_keep_original_model_and_index(self):
        with patch.object(old, 'worker_model', return_value={'model_id': 'synthetic'}) as lookup:
            for index in (30, 899):
                p = {'operation': g.D2}
                self.assertEqual(g.worker_model(p, index), {'model_id': 'synthetic'})
                lookup.assert_called_with(p, index)

    def test_cross_operation_denied(self):
        for operation in (g.D1, 'D3', 'effect_analysis'):
            with self.subTest(operation=operation):
                with self.assertRaises(g.AdmissionDenied):
                    g.worker_count(operation)

    def test_original_admission_and_scientific_bytecode_identity(self):
        self.assertIs(g._BASE_ADMIT.__code__, old._admit.__code__)
        self.assertIs(g.verify_live_resources, old.verify_live_resources)
        self.assertIs(w._FROZEN_D2_SCIENCE.__code__, frozen.run_d2_science.__code__)
        for name in ('worker', 'run_worker', 'verify_completion', 'identity'):
            self.assertIs(w._NAMESPACE[name].__code__, getattr(frozen, name).__code__)
        self.assertIs(frozen.execute.__globals__['guard'], old.frozen)
        self.assertIs(old._admit.__globals__['validate_authority'], old.validate_authority)

    def test_original_namespaces_and_no_retry_guards_unchanged(self):
        self.assertEqual(old.OUTPUTS[g.D2], 'artifacts/research/reviewer_round2_experiment_d_v1/d2')
        self.assertNotEqual(g.OUTPUTS[g.D2], old.OUTPUTS[g.D2])
        self.assertEqual(g.worker_count(g.D2), 900)
        self.assertEqual(g.FIRST, 30)
        self.assertEqual(g.STOP, 900)

    def test_original_result_remains_opaque_and_zero_byte_logs_are_supported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'worker_000000').mkdir(mode=0o700)
            result = root / 'worker_000000/result.json'
            result.write_bytes(b'opaque bytes, intentionally not JSON'); result.chmod(0o600)
            log = root / 'worker_000000/stdout.log'; log.write_bytes(b''); log.chmod(0o600)
            entries = {str(p.relative_to(root)): {
                'path': str(p.relative_to(root)), 'bytes': p.stat().st_size,
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in (result, log)}
            with patch.object(g, 'OLD_OUTPUT', root):
                self.assertEqual(g._old_read('worker_000000/result.json', entries, metadata=False),
                                 entries['worker_000000/result.json'])
                self.assertEqual(g._old_read('worker_000000/stdout.log', entries, metadata=False)['bytes'], 0)
                with self.assertRaises(g.AdmissionDenied):
                    g._old_read('worker_000000/result.json', entries)

    def test_original_file_replacement_permissions_checked_on_open_descriptor(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / 'claim.json'; path.write_bytes(b'{}'); path.chmod(0o600)
            entries = {'claim.json': {'path': 'claim.json', 'bytes': 2,
                                      'sha256': hashlib.sha256(b'{}').hexdigest()}}
            real_open = os.open
            def race(*args, **kwargs):
                path.chmod(0o644)
                return real_open(*args, **kwargs)
            with patch.object(g, 'OLD_OUTPUT', root), patch.object(g.os, 'open', side_effect=race):
                with self.assertRaises(g.AdmissionDenied):
                    g._old_read('claim.json', entries)

    def test_repository_adds_only_recovery_plan_to_existing_full_verifier(self):
        with patch.object(old, 'verify_repository', return_value='verified') as check:
            self.assertEqual(g.verify_repository('r', {'x': 1}, {'a'}, {'s'}), 'verified')
            check.assert_called_once_with('r', {'x': 1}, {'a', g.PLAN_PATH}, {'s'})

    def test_readiness_cannot_extend_original_expiry_or_initial_cutoff(self):
        document = {}
        def retained(value, *args, **kwargs):
            return value
        with patch.object(g, '_BASE_READINESS', side_effect=retained):
            good = {'expires_at_utc': g.FIXED_EXPIRY}
            g.validate_readiness(good, document, now=datetime(2026, 10, 18, tzinfo=timezone.utc))
            with self.assertRaises(g.AdmissionDenied):
                g.validate_readiness({'expires_at_utc': '2026-11-02T00:00:00Z'}, document,
                                     now=datetime(2026, 10, 18, tzinfo=timezone.utc))
            with self.assertRaises(g.AdmissionDenied):
                g.validate_readiness(good, document, now=datetime(2026, 10, 20, tzinfo=timezone.utc))
            # Subsequent workers retain the valid original admission instant.
            g.validate_readiness(good, document, now=datetime(2026, 10, 21, tzinfo=timezone.utc),
                                 admitted_at='2026-10-18T00:00:00Z')


class SyntheticLifecycle(unittest.TestCase):
    def setup_paths(self, directory):
        root = Path(directory)
        output = root / g.OUTPUTS[g.D2]
        output.parent.mkdir(parents=True, mode=0o700)
        old_output = root / 'historical/d2'
        old_output.mkdir(parents=True, mode=0o700)
        old_lock = old_output.parent / 'annotation_first_readiness_v1.lock'
        old_lock.write_bytes(b''); old_lock.chmod(0o600)
        return root, output, old_output

    def test_one_pass_exact_original_suffix_and_mixed_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output, old_output = self.setup_paths(directory)
            permit = permit_fixture(root)
            indices = []
            def child(_permit, index, _output):
                indices.append(index)
                return {'filename': 'synthetic.json', 'bytes': 1, 'sha256': 'c' * 64}
            with patch.object(g, 'authorize_execution', return_value=permit), \
                 patch.object(g, 'OLD_OUTPUT', old_output), \
                 patch.object(g, 'revalidate_completion') as revalidate, \
                 patch.object(w, 'verify_predecessors', return_value='b' * 64), \
                 patch.object(w, 'run_worker', side_effect=child), patch('builtins.print'):
                w.execute(g.D2, permit['authority_sha256'])
            self.assertEqual(indices, list(range(30, 900)))
            self.assertEqual(len(list((output / 'events').iterdir())), 870)
            first = json.loads((output / 'events/000030.json').read_text())
            self.assertEqual(first['previous_sha256'], 'b' * 64)
            complete = json.loads((output / 'run-completed.json').read_text())
            self.assertEqual(complete['retained_workers'], 30)
            self.assertEqual(complete['new_completed_workers'], 870)
            self.assertEqual(complete['assigned_conditions'], 900)
            self.assertFalse(complete['scientific_analysis_performed'])
            self.assertFalse((output / 'run-stopped.json').exists())
            revalidate.assert_called_once_with(permit)

    def test_failure_preserves_stop_and_does_not_run_next_or_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output, old_output = self.setup_paths(directory)
            permit = permit_fixture(root)
            def child(_permit, index, _output):
                raise OSError('synthetic admission failure')
            with patch.object(g, 'authorize_execution', return_value=permit), \
                 patch.object(g, 'OLD_OUTPUT', old_output), \
                 patch.object(w, 'verify_predecessors'), \
                 patch.object(w, 'run_worker', side_effect=child) as run:
                with self.assertRaises(OSError):
                    w.execute(g.D2, permit['authority_sha256'])
            run.assert_called_once_with(permit, 30, output)
            stopped = json.loads((output / 'run-stopped.json').read_text())
            self.assertEqual(stopped['completed_workers'], 30)
            self.assertEqual(stopped['new_completed_workers'], 0)
            self.assertEqual(stopped['error_class'], 'OSError')
            self.assertFalse((output / 'run-completed.json').exists())

    def test_existing_namespace_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output, old_output = self.setup_paths(directory)
            permit = permit_fixture(root)
            output.mkdir(mode=0o700)
            sentinel = output / 'existing.json'; sentinel.write_text('unchanged')
            with patch.object(g, 'authorize_execution', return_value=permit), \
                 patch.object(g, 'OLD_OUTPUT', old_output), patch.object(w, 'run_worker') as run:
                with self.assertRaises(FileExistsError):
                    w.execute(g.D2, permit['authority_sha256'])
            run.assert_not_called()
            self.assertEqual(sentinel.read_text(), 'unchanged')

    def test_original_host_lock_cannot_be_bypassed(self):
        import fcntl
        with tempfile.TemporaryDirectory() as directory:
            root, output, old_output = self.setup_paths(directory)
            permit = permit_fixture(root)
            fd = os.open(old_output.parent / 'annotation_first_readiness_v1.lock', os.O_RDWR)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with patch.object(g, 'authorize_execution', return_value=permit), \
                     patch.object(g, 'OLD_OUTPUT', old_output), patch.object(w, 'run_worker') as run:
                    with self.assertRaises(BlockingIOError):
                        w.execute(g.D2, permit['authority_sha256'])
                run.assert_not_called()
                self.assertFalse(output.exists())
            finally:
                os.close(fd)

    def test_wrong_authority_hash_stops_before_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output, old_output = self.setup_paths(directory)
            permit = permit_fixture(root)
            with patch.object(g, 'authorize_execution', return_value=permit), patch.object(w, 'run_worker') as run:
                with self.assertRaises(g.AdmissionDenied):
                    w.execute(g.D2, 'f' * 64)
            run.assert_not_called()
            self.assertFalse(output.exists())

    def test_predecessor_rejects_any_completed_prefix_index(self):
        with self.assertRaises(g.AdmissionDenied):
            w.verify_predecessors(Path('/does/not/exist'), {}, 29, parent_pid=1)

    def test_predecessor_artifacts_reject_symlink_readability_hardlink_and_substitution(self):
        for mutation in ('symlink', 'world-readable', 'hardlink', 'different-bytes'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                output = root / 'output'; output.mkdir(mode=0o700)
                (output / 'events').mkdir(mode=0o700)
                cell = output / 'worker_000030'; cell.mkdir(mode=0o700)
                permit = permit_fixture(root)
                expected_identity = {'synthetic_identity': True}
                w.lifecycle.write_new(output / 'preflight.json', permit)
                w.lifecycle.write_new(output / 'run-started.json', {
                    'parent_pid': 123, 'authority_sha256': permit['authority_sha256'],
                    'matrix_sha256': permit['matrix_sha256'], 'workers': 900,
                    'retained_workers': 30, 'new_workers': 870,
                    'preflight_sha256': w._sha(output / 'preflight.json'),
                    'no_retry_or_resume_within_recovery_attempt': True,
                })
                verified = {}
                for name in ('claim.json', 'started.json', 'completion.json', 'result.json'):
                    w.lifecycle.write_new(cell / name, {'synthetic': name})
                    verified[name] = w._sha(cell / name)
                for name in ('stdout.log', 'stderr.log'):
                    (cell / name).write_bytes(b''); (cell / name).chmod(0o600)
                saved = w.lifecycle.write_new(cell / 'parent_exit.json', {
                    'identity': expected_identity, 'status': 'GENERATED', 'worker_reaped': True,
                    'exit_code': 0, 'timed_out': False, 'completion_verified': True,
                    'cleanup_errors': [], 'verified': verified,
                    'logs': {n: w.lifecycle.log_descriptor(cell / n) for n in ('stdout.log', 'stderr.log')},
                })
                w.lifecycle.write_new(output / 'events/000030.json', {
                    'worker_index': 30, 'previous_sha256': 'b' * 64, 'parent_exit': saved})
                result = cell / 'result.json'
                if mutation == 'symlink':
                    original = cell / 'opaque-original'; result.rename(original); result.symlink_to(original)
                elif mutation == 'world-readable':
                    result.chmod(0o644)
                elif mutation == 'hardlink':
                    os.link(result, cell / 'hardlink')
                else:
                    result.write_bytes(b'{"changed":true}')
                with patch.object(g, 'verify_recovery_inputs', return_value=permit['recovery']), \
                     patch.object(w, 'identity', return_value=expected_identity):
                    with self.assertRaises((g.AdmissionDenied, OSError, PermissionError)):
                        w.verify_predecessors(output, permit, 31, parent_pid=123)

    def test_parent_cli_cannot_supply_custom_start_or_skip(self):
        with self.assertRaises(SystemExit):
            w.main(g.D2, ['--authority-sha256', 'a' * 64, '--start-index', '31'])

    def test_direct_D1_science_route_denied(self):
        with self.assertRaises(g.AdmissionDenied):
            w._NAMESPACE['run_d1_science']({}, 0, Path('/tmp/forbidden'))


if __name__ == '__main__':
    unittest.main()
