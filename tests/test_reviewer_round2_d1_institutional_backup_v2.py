"""Synthetic-only D1 policy/admission qualification; no research payload access."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import test_reviewer_round2_d_execution_readiness_v1 as fixtures
from mise import reviewer_round2_d_execution_readiness_v1 as legacy
from mise import reviewer_round2_d_worker_annotation_first_v1 as legacy_worker
from mise import reviewer_round2_d1_institutional_backup_readiness_v2 as g
from mise import reviewer_round2_d1_worker_institutional_backup_v2 as w

REPOSITORY = Path(__file__).resolve().parents[1]
CHECKS = ('exact_scope_admission', 'before_model_load_revalidation', 'selected_registry_admission',
          'historical_seal_bridge', 'no_retry_resume_overwrite', 'parent_pipe_and_reap',
          'timeout_cleanup', 'durable_logs_and_results', 'full_matrix_completion_verification',
          'unchanged_scientific_preprocessing_executor', 'approved_backup_amendment_binding',
          'honest_mixed_evidence', 'D2_alternative_denied', 'legacy_namespace_mutual_no_retry')


def qualification(document):
    return {'schema': 'mise.D1.worker-qualification.institutional-backup.v2', 'status': 'PASS',
            'operation': g.D1, 'worker_sha256': document['worker']['sha256'],
            'worker_module_sha256': document['source_sha256'][g.OWN_WORKER],
            'matrix_sha256': document['matrix_sha256'],
            'guard_source_sha256': document['source_sha256'][g.OWN_SOURCE],
            'test_source_sha256': document['source_sha256'][g.OWN_TEST],
            'checks': {key: True for key in CHECKS}, 'real_model_or_episode_test_performed': False,
            'qualification_basis': 'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS'}


def predictions(permit, index):
    model = g.worker_model(permit, index)
    rows = []
    for assignment in g.queue(g.D1, permit['preparation'])[index * 1000:(index + 1) * 1000]:
        rows.append({**assignment, 'cell': model['family'], 'fit_seed': model['fit_seed'],
                     'command': 'Set the table.'})
    return {'schema': 'mise.D.boundary.predictions.v1', 'purpose': 'SCIENTIFIC',
            'model': {'cell': model['family'], 'fit_seed': model['fit_seed'],
                      'checkpoint_sha256': model['checkpoint']['sha256']}, 'records': rows}


class SyntheticAdmission(unittest.TestCase):
    """Real new admission, real synthetic file hashing; external live gates mocked."""
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='mise-d1-policy-synthetic-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name); self.root.chmod(0o700)
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.prep = fixtures.preparation(g.D1)
        self.stack.enter_context(patch.dict(g.MATRIX_SHA, {g.D1: self.prep['ordered_matrix']['sha256']}))
        self.stack.enter_context(patch.object(g, 'SCOPE_SHA', g.digest(self.prep['proposed_scope'])))
        self.amendment = {'schema': 'mise.D1.operational-backup-amendment.draft.v2', 'operation': g.D1,
            'approved': False, 'author_decision': 'PENDING', 'permissions': {'execution_authorized': False},
            'unchanged_registered_science': {'scope_sha256': g.SCOPE_SHA, 'matrix_sha256': g.MATRIX_SHA[g.D1],
                'prediction_records': 30000, 'selected_models': 30, 'assigned_observations': 200,
                'D2_and_D3_in_scope': False}}
        self.stack.enter_context(patch.object(g, 'AMENDMENT', self.save('synthetic/amendment.json', self.amendment)))
        self.operational = {'schema': 'mise.D1.explicit-operational-author-decisions.v1',
            'backup_amendment': {'approved': True, 'amendment_path': g.AMENDMENT['path'],
                'amendment_sha256': g.AMENDMENT['sha256'],
                'author_answer_verbatim': 'Approve D1 backup amendment and implementation',
                'scientific_execution_authorized': False, 'new_backup_or_administrator_contact_authorized': False},
            'D1_scientific_execution_authorized': False, 'D2_scientific_execution_authorized': False,
            'D3_or_effect_analysis_authorized': False}
        self.stack.enter_context(patch.object(g, 'OPERATIONAL_APPROVAL', self.save('synthetic/operational.json', self.operational)))
        self.confirmation = {'schema': 'mise.D1.institutional-backup-author-confirmation.v1',
            'backup_existence_author_confirmed': True, 'off_host_location_author_confirmed': True,
            'independent_destination_or_snapshot_verification_performed': False,
            'independent_restoration_verification_performed': False, 'backup_snapshot_identity': None,
            'backup_cutoff_and_exact_coverage': None, 'content_hash_or_restore_receipt': None,
            'D1_inference_authorized': False}
        self.stack.enter_context(patch.object(g, 'AUTHOR_CONFIRMATION', self.save('synthetic/confirmation.json', self.confirmation)))
        self.policy = g.backup_policy_template()
        self.policy_descriptor = self.save('synthetic/policy.json', self.policy)
        for name, constant in [('review_protocol', 'REVIEW_SHA'), ('historical_stage1_authority', 'COLLECTION_SHA'),
                               ('historical_final_test_authority', 'FINAL_COLLECTION_SHA')]:
            description = self.save('synthetic/' + name + '.json', {'SYNTHETIC': name})
            self.prep['bindings'][name] = description
            self.stack.enter_context(patch.object(legacy, constant, description['sha256']))
            self.stack.enter_context(patch.object(g, constant, description['sha256']))
        registry = fixtures.registry(self.prep)
        self.prep['bindings']['complete_model_registry'] = self.save('synthetic/registry.json', registry)
        self.stack.enter_context(patch.object(legacy, 'REGISTRY_SHA', self.prep['bindings']['complete_model_registry']['sha256']))
        manifest = {'schema': 'mise.D.boundary.records.v1', 'purpose': 'SCIENTIFIC', 'partition': 'final_test',
            'protocol_sha256': g.COLLECTION_SHA, 'sealed_outcomes_read': False, 'model_inference_calls': 0,
            'source_file_bindings': {'synthetic': True},
            'records': [{**row, 'generation_status': 'GENERATED', 'split': 'final_test'}
                        for row in self.prep['ordered_matrix']['record_order']]}
        self.prep['bindings']['final_test_manifest'] = self.save('synthetic/manifest.json', manifest)
        audit = {'schema': 'mise.D.data-seal.audit.v1', 'purpose': 'SCIENTIFIC', 'stage': 'final_test',
            'status': 'PASS_FIXED_ASSIGNMENT_INTEGRITY', 'protocol_sha256': g.COLLECTION_SHA,
            'all_assigned_slots_accounted': True, 'sealed_outcomes_read': False,
            'cross_split_identity_collisions': 0, 'manifest': self.prep['bindings']['final_test_manifest']}
        self.prep['bindings']['final_test_seal_audit'] = self.save('synthetic/audit.json', audit)
        self.save('synthetic/frozen.py', b'synthetic')
        for model in self.prep['models']:
            self.save(model['checkpoint']['path'], f"SYNTHETIC NONMODEL {model['family']} {model['fit_seed']}".encode())
        self.stack.enter_context(patch.dict(g.PREPARATIONS, {g.D1: self.save('synthetic/preparation.yaml', self.prep)}))
        self.doc = fixtures.authority(g.D1, self.prep)
        self.doc.update(schema='mise.D1.execution-authority.institutional-backup.v2', backup_policy=self.policy_descriptor,
                        output_root=g.OUTPUTS[g.D1], preparation=deepcopy(g.PREPARATIONS[g.D1]))
        source_paths = set(g.REUSED_SOURCE_PINS) | set(g.LIFECYCLE_SOURCE_PINS) | {
            g.OWN_SOURCE, g.OWN_WORKER, g.OWN_TEST, g.WORKERS[g.D1], w.MODELS_SOURCE}
        sources = {'synthetic/frozen.py': self.prep['frozen_source_bindings'][0]['sha256']}
        for name in source_paths:
            sources[name] = self.save(name, (REPOSITORY / name).read_bytes())['sha256']
        self.doc['source_sha256'] = sources
        self.doc['worker'] = {'path': g.WORKERS[g.D1], 'sha256': sources[g.WORKERS[g.D1]],
                              'bytes': (self.root / g.WORKERS[g.D1]).stat().st_size}
        self.doc['worker_qualification'] = self.save('synthetic/qualification.json', qualification(self.doc))
        self.readiness = fixtures.readiness(self.doc, datetime.now(timezone.utc))
        for key in ('backup', 'backup_scope', 'restoration'): self.readiness.pop(key)
        self.readiness.update(schema=g.READINESS_SCHEMA, status=g.READINESS_STATUS, backup_policy=self.policy_descriptor)
        self.doc['readiness'] = self.save('synthetic/readiness.json', self.readiness)
        self.scientific_approval = {'schema': 'mise.D1.operation-approval.institutional-backup.v2',
            'explicit_approval': True, 'operation': g.D1,
            'decision_payload_sha256': g.approval_payload_sha256(self.doc),
            'source_text_utf8_exact': 'SYNTHETIC separate D1 scientific decision',
            'source_text_sha256': hashlib.sha256(b'SYNTHETIC separate D1 scientific decision').hexdigest(),
            'author_identity': 'SYNTHETIC TEST ONLY', 'approved_at_utc': datetime.now(timezone.utc).isoformat()}
        self.doc['approval'] = self.save('synthetic/scientific-approval.json', self.scientific_approval)
        self.save(g.AUTHORITIES[g.D1], self.doc)
        self.freeze = self.stack.enter_context(patch.object(g, 'verify_annotation_freeze', return_value={
            'manifest_sha256': g.FREEZE['sha256'], 'verification_sha256': g.VERIFICATION['sha256'],
            'global_annotation_complete': False, 'unresolved_preserved': 3, 'scientific_eligibility': 'NOT_ASSESSED'}))
        self.repository = self.stack.enter_context(patch.object(g, 'verify_repository', return_value='b' * 40))
        self.resources = self.stack.enter_context(patch.object(g, 'verify_live_resources'))

    def save(self, name, value):
        data = value if isinstance(value, bytes) else g.canonical(value) + b'\n'
        path = self.root / name; path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(data); path.chmod(0o600)
        return {'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

    def admit(self):
        return g.authorize_execution(g.D1, root=self.root)

    def write_preflight(self, permit):
        output = self.root / g.OUTPUTS[g.D1]
        output.parent.mkdir(parents=True, exist_ok=True)
        w.lifecycle.private_directory(output, create=True)
        w.lifecycle.write_new(output / 'preflight.json', permit)
        return output

    def test_real_new_admission_reaches_all_nonbackup_delegates_and_launch_gate(self):
        with ExitStack() as stack:
            for name in ('required_backup_entries', 'validate_backup_restore', 'validate_backup_inventory'):
                stack.enter_context(patch.object(legacy, name, side_effect=AssertionError('legacy backup branch called')))
            observed = {name: stack.enter_context(patch.object(g, name, wraps=getattr(g, name))) for name in (
                'validate_preparation', 'validate_authority', 'validate_approval', 'validate_readiness',
                'validate_worker_qualification', 'validate_backup_policy', 'validate_registry',
                'validate_historical_bridge', 'hash_bound')}
            actual = g.authorize_execution
            stack.enter_context(patch.object(g, 'authorize_execution', side_effect=lambda op: actual(op, root=self.root)))
            launch = stack.enter_context(patch.object(g.subprocess, 'run'))
            g.launch_guarded_worker(g.D1)
            for call in observed.values(): self.assertTrue(call.called)
            self.freeze.assert_called_once_with(self.root)
            self.resources.assert_called_once()
            committed = self.repository.call_args.args[2]
            for item in (g.AMENDMENT, g.OPERATIONAL_APPROVAL, g.AUTHOR_CONFIRMATION, self.policy_descriptor):
                self.assertIn(item['path'], committed)
            launch.assert_called_once()
            self.assertIn(g.WORKERS[g.D1], launch.call_args.args[0][1])
            self.assertIn('--authority-sha256', launch.call_args.args[0])
            self.assertEqual(sum(call.args[0]['path'].endswith('.pt') for call in observed['hash_bound'].call_args_list), 30)

    def test_each_inherited_gate_failure_prevents_launch(self):
        actual = g.authorize_execution
        for name in ('validate_preparation', 'validate_authority', 'validate_approval', 'validate_readiness',
                     'validate_worker_qualification', 'validate_backup_policy', 'verify_annotation_freeze',
                     'verify_repository', 'verify_live_resources', 'validate_registry', 'validate_historical_bridge', 'hash_bound'):
            with self.subTest(gate=name), patch.object(g, name, side_effect=g.AdmissionDenied('synthetic gate failure')), \
                    patch.object(g, 'authorize_execution', side_effect=lambda op: actual(op, root=self.root)), \
                    patch.object(g.subprocess, 'run') as spawn:
                with self.assertRaises(PermissionError): g.launch_guarded_worker(g.D1)
                spawn.assert_not_called()

    def test_operational_approval_alone_never_authorizes_science(self):
        (self.root / g.AUTHORITIES[g.D1]).unlink()
        with patch.object(g, 'read_bound', side_effect=AssertionError('payload read before authority')):
            with self.assertRaises(PermissionError): self.admit()
        self.save(g.AUTHORITIES[g.D1], self.doc)
        (self.root / self.doc['approval']['path']).unlink()
        with self.assertRaises(FileNotFoundError): self.admit()
        with self.assertRaises(PermissionError): g.validate_approval(self.operational, self.doc)

    def test_missing_wrong_or_numeric_scientific_approval_is_denied(self):
        for key, value in [('explicit_approval', False), ('explicit_approval', 1), ('explicit_approval', 0),
                           ('operation', g.D2), ('schema', 'DRAFT'), ('decision_payload_sha256', '0' * 64)]:
            bad = deepcopy(self.scientific_approval); bad[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(PermissionError): g.validate_approval(bad, self.doc)
        bad = deepcopy(self.doc); bad['backup_policy'] = fixtures.description('synthetic/other.json')
        with self.assertRaises(PermissionError): g.validate_approval(self.scientific_approval, bad)

    def test_policy_rejects_inflation_unknown_snapshots_extra_fields_and_wrong_scope(self):
        for key, value in [('operation', g.D2), ('backup_evidence_class', 'VERIFIED'), ('full_restore_PASS', True),
                           ('full_restore_PASS', 0), ('exact_coverage', 'PASS'), ('restoration', 'PASS'),
                           ('snapshot_id', 'invented'), ('snapshot_cutoff_utc', datetime.now(timezone.utc).isoformat()),
                           ('capacity_bytes', 10**12), ('quota_bytes', 10**12), ('optional_scoped_evidence', [{}]),
                           ('scientific_execution_authorized', True), ('extra_full_backup_PASS', True),
                           ('matrix_sha256', '0' * 64), ('scope_sha256', '0' * 64)]:
            bad = deepcopy(self.policy); bad[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError):
                g.validate_backup_policy(bad, self.amendment, self.operational, self.confirmation)
        for key in ('approved_amendment_descriptor', 'explicit_residual_risk_acceptance_record', 'author_confirmation'):
            bad = deepcopy(self.policy); bad.pop(key)
            with self.subTest(missing=key), self.assertRaises(PermissionError):
                g.validate_backup_policy(bad, self.amendment, self.operational, self.confirmation)

    def test_policy_requires_actual_approval_and_honest_confirmation(self):
        for value in (False, 0, 1, None):
            bad = deepcopy(self.operational); bad['backup_amendment']['approved'] = value
            with self.subTest(approved=value), self.assertRaises(PermissionError):
                g.validate_backup_policy(self.policy, self.amendment, bad, self.confirmation)
        bad = deepcopy(self.confirmation); bad['independent_restoration_verification_performed'] = True
        with self.assertRaises(PermissionError): g.validate_backup_policy(self.policy, self.amendment, self.operational, bad)

    def test_every_bound_policy_record_tamper_is_denied_initially_and_after_admission(self):
        for descriptor in (self.policy_descriptor, g.AMENDMENT, g.OPERATIONAL_APPROVAL, g.AUTHOR_CONFIRMATION):
            path = self.root / descriptor['path']; original = path.read_bytes(); path.write_bytes(original + b' ')
            try:
                with self.subTest(initial=descriptor['path']), self.assertRaises(PermissionError): self.admit()
            finally: path.write_bytes(original)
        permit = self.admit(); self.write_preflight(permit)
        for descriptor in (self.policy_descriptor, g.AMENDMENT, g.OPERATIONAL_APPROVAL, g.AUTHOR_CONFIRMATION):
            path = self.root / descriptor['path']; original = path.read_bytes(); path.write_bytes(original + b' ')
            try:
                for action in (lambda: g.revalidate_backup_policy(permit), lambda: g.revalidate_worker(permit, 0),
                               lambda: g.revalidate_completion(permit)):
                    with self.subTest(path=descriptor['path'], action=action), self.assertRaises(PermissionError): action()
            finally: path.write_bytes(original)

    def test_parent_child_and_completion_revalidate_policy_source_and_selected_model(self):
        permit = self.admit(); self.write_preflight(permit)
        with patch.object(g, 'hash_bound', wraps=g.hash_bound) as hashing:
            g.revalidate_worker(permit, 7)
        checked = [call.args[0]['path'] for call in hashing.call_args_list if call.args[0]['path'].endswith('.pt')]
        self.assertEqual(checked, [self.prep['models'][7]['checkpoint']['path']])
        with patch.object(g, 'hash_bound', wraps=g.hash_bound) as hashing:
            g.revalidate_completion(permit)
        self.assertEqual(sum(call.args[0]['path'].endswith('.pt') for call in hashing.call_args_list), 30)
        self.assertEqual(self.freeze.call_count, 3)
        self.assertEqual(self.repository.call_count, 3)
        self.assertEqual(self.resources.call_count, 3)

    def test_model_or_new_source_tamper_cannot_pass_admission(self):
        for name in (self.prep['models'][0]['checkpoint']['path'], g.OWN_SOURCE):
            path = self.root / name; original = path.read_bytes(); path.write_bytes(original + b' ')
            try:
                with self.subTest(path=name), self.assertRaises(PermissionError): self.admit()
            finally: path.write_bytes(original)

    def test_existing_legacy_output_success_stopped_or_partial_always_denies(self):
        output = self.root / g.OUTPUTS[g.D1]; output.mkdir(parents=True, mode=0o700)
        for name in (None, 'run-completed.json', 'run-stopped.json', 'claim.json'):
            if name: (output / name).write_text('{}')
            with self.subTest(marker=name), self.assertRaises(PermissionError): self.admit()
        self.assertEqual(g.OUTPUTS[g.D1], legacy.OUTPUTS[g.D1])

    def test_readiness_retains_runtime_resources_reservation_and_private_git_contract(self):
        g.validate_readiness(self.readiness, self.doc)
        for section, key, value in [('runtime', 'renderer', 'egl'), ('runtime', 'cuda_runtime', '12.4'),
            ('resources', 'parallel_workers', 2), ('resources', 'minimum_free_bytes', 1),
            ('resources', 'cpu_affinity_count', True), ('resources', 'reservation_id', ''),
            ('repository', 'private', False), ('repository', 'remote_ref', 'refs/heads/other')]:
            bad = deepcopy(self.readiness); bad[section][key] = value
            with self.subTest(section=section, key=key), self.assertRaises(PermissionError): g.validate_readiness(bad, self.doc)
        for key, value in [('status', 'VERIFIED'), ('expires_at_utc', '2000-01-01T00:00:00Z'),
                           ('verified_at_utc', '2000-01-01T00:00:00Z')]:
            bad = deepcopy(self.readiness); bad[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_readiness(bad, self.doc)

    def test_exact_old_source_pins_and_new_qualification_are_required(self):
        for name in g.REUSED_SOURCE_PINS:
            bad = deepcopy(self.doc); bad['source_sha256'][name] = '0' * 64
            with self.subTest(source=name), self.assertRaises(PermissionError): g.validate_authority(g.D1, bad, self.prep)
        receipt = qualification(self.doc)
        for key, value in [('worker_module_sha256', '0' * 64), ('guard_source_sha256', '0' * 64),
                           ('test_source_sha256', '0' * 64), ('real_model_or_episode_test_performed', True)]:
            bad = deepcopy(receipt); bad[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_worker_qualification(bad, self.doc)
        for key in CHECKS:
            bad = deepcopy(receipt); bad['checks'][key] = False
            with self.subTest(check=key), self.assertRaises(PermissionError): g.validate_worker_qualification(bad, self.doc)

    def test_new_authority_rejects_extra_permissions_models_and_matrix_changes(self):
        for name, value in [('retry', True), ('analysis', True), ('D2', True), ('D1', 1)]:
            bad = deepcopy(self.doc); bad['permissions'][name] = value
            with self.subTest(permission=name), self.assertRaises(PermissionError):
                g.validate_authority(g.D1, bad, self.prep)
        for mutate in (lambda p: p['models'].reverse(),
                       lambda p: p['ordered_matrix']['record_order'].reverse(),
                       lambda p: p['proposed_scope'].update(assigned_records=201),
                       lambda p: p['ordered_matrix'].update(sha256='0' * 64)):
            bad = deepcopy(self.prep); mutate(bad)
            with self.subTest(preparation=mutate), self.assertRaises(PermissionError):
                g.validate_authority(g.D1, self.doc, bad)
        for key in ('scope_sha256', 'matrix_sha256'):
            bad = deepcopy(self.doc); bad[key] = '0' * 64
            with self.subTest(authority=key), self.assertRaises(PermissionError):
                g.validate_authority(g.D1, bad, self.prep)

    def test_model_load_boundary_rechecks_all_policy_bytes_without_loading_a_model(self):
        permit = self.admit(); directory = self.root / 'synthetic-worker'; directory.mkdir(mode=0o700)
        loads = []
        fake = types.ModuleType('mise.learning.reviewer_round2_d_models')
        fake.ModelPermit = lambda *args: types.SimpleNamespace(protocol=args[2])
        exec('class DRuntime:\n    def load(self, permit):\n        revalidate(permit, "inference")\n        loads.append("forbidden load")\n\ndef infer_boundary(permit, *args, **kwargs):\n    mutate()\n    DRuntime().load(permit)\n', fake.__dict__)
        fake.loads = loads
        for descriptor in (self.policy_descriptor, g.AMENDMENT, g.OPERATIONAL_APPROVAL, g.AUTHOR_CONFIRMATION):
            path = self.root / descriptor['path']; original = path.read_bytes()
            fake.mutate = lambda p=path, b=original: p.write_bytes(b + b' ')
            try:
                with self.subTest(path=descriptor['path']), patch.dict(sys.modules, {fake.__name__: fake}), \
                        self.assertRaises(PermissionError): w.run_d1_science(permit, 0, directory)
                self.assertEqual(loads, [])
            finally: path.write_bytes(original)


class D1LifecycleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='mise-d1-lifecycle-synthetic-')
        self.addCleanup(temporary.cleanup); self.root = Path(temporary.name); self.root.chmod(0o700)
        self.permit = fixtures.permit(g.D1, self.root)
        self.permit['document']['worker']['path'] = g.WORKERS[g.D1]
        self.output = self.root / 'output'; w.lifecycle.private_directory(self.output, create=True)
        w.lifecycle.write_new(self.output / 'preflight.json', self.permit)

    def complete(self, index=0):
        directory = w._cell_directory(self.output, index)
        w.lifecycle.write_new(directory / 'started.json', {'identity': w.identity(self.permit, index),
            'pid': fixtures.SyntheticProcess.pid, 'parent_pid': os.getpid()})
        saved = w.lifecycle.write_new(directory / 'result.json', predictions(self.permit, index))
        w.lifecycle.write_new(directory / 'completion.json', {'identity': w.identity(self.permit, index),
            'status': 'COMPLETE', 'result': saved, 'cleanup': 'PROCESS_EXIT_REQUIRED', 'prediction_count': 1000})

    def spawn(self, *, failure=None, publish=True, code=0):
        def create(*args, **kwargs):
            self.assertTrue(kwargs['start_new_session'])
            self.assertIn(g.WORKERS[g.D1], args[0][1])
            self.process = fixtures.SyntheticProcess(kwargs['pass_fds'][0], self.complete if publish else None, failure, code)
            return self.process
        return create

    def test_d1_success_records_1000_predictions_bound_logs_and_reap(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.spawn()): saved = w.run_worker(self.permit, 0, self.output)
        parent = w.lifecycle.verify_file(w._cell_directory(self.output, 0), saved)
        self.assertEqual(parent['status'], 'GENERATED'); self.assertTrue(parent['worker_reaped'])
        self.assertEqual(set(parent['logs']), {'stdout.log', 'stderr.log'})
        self.assertGreaterEqual(self.process.waits, 2)
        with patch.object(w.subprocess, 'Popen') as spawn, self.assertRaises(FileExistsError):
            w.run_worker(self.permit, 0, self.output)
        spawn.assert_not_called()

    def test_timeout_remains_stopped_even_if_reaped_process_later_exits_zero(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.spawn(failure=subprocess.TimeoutExpired('synthetic', 900))), \
                patch.object(w.lifecycle.os, 'killpg') as kill, self.assertRaises(PermissionError):
            w.run_worker(self.permit, 0, self.output)
        parent = w.lifecycle.read_private(w._cell_directory(self.output, 0) / 'parent_exit.json')
        self.assertEqual(parent['exit_code'], 0)
        self.assertEqual(parent['status'], 'STOPPED'); self.assertTrue(parent['timed_out'])
        self.assertTrue(parent['worker_reaped']); kill.assert_called()

    def test_expired_reservation_denies_before_claim_or_spawn(self):
        self.permit['reservation_expires_at_utc'] = (datetime.now(timezone.utc) + timedelta(seconds=899)).isoformat()
        with patch.object(w.subprocess, 'Popen') as spawn, self.assertRaises(PermissionError):
            w.run_worker(self.permit, 0, self.output)
        spawn.assert_not_called(); self.assertFalse(w._cell_directory(self.output, 0).exists())

    def test_new_parent_respects_actually_held_legacy_lock(self):
        import fcntl
        output = self.root / g.OUTPUTS[g.D1]; output.parent.mkdir(parents=True)
        lock = output.parent / 'annotation_first_readiness_v1.lock'
        with lock.open('w') as handle:
            lock.chmod(0o600); fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.object(g, 'authorize_execution', return_value=self.permit), \
                    patch.object(w, 'run_worker') as run, self.assertRaises(BlockingIOError):
                w.execute(g.D1, self.permit['authority_sha256'])
            run.assert_not_called(); self.assertFalse(output.exists())

    def test_exact_30_worker_loop_and_final_policy_failure_stops_without_success(self):
        for final_fails in (False, True):
            output = self.root / ('stopped' if final_fails else 'complete'); calls = []; counts = []
            def assigned_path(name, root=None): return output if name == g.OUTPUTS[g.D1] else self.root / name
            def worker(permit, index, out):
                calls.append(index); return {'filename': 'synthetic-parent.json', 'bytes': 1, 'sha256': f'{index:064x}'}
            def prefix(out, permit, count, **kwargs): counts.append(count); return None if count == 0 else 'f' * 64
            with patch.object(g, 'authorize_execution', return_value=self.permit), \
                    patch.object(g, 'checked_path', side_effect=assigned_path), patch.object(w, 'run_worker', side_effect=worker), \
                    patch.object(w, 'verify_predecessors', side_effect=prefix), patch('builtins.print'), \
                    patch.object(g, 'revalidate_completion', side_effect=g.AdmissionDenied('changed policy') if final_fails else None) as final:
                if final_fails:
                    with self.assertRaises(PermissionError): w.execute(g.D1, self.permit['authority_sha256'])
                else: w.execute(g.D1, self.permit['authority_sha256'])
            self.assertEqual(calls, list(range(30))); final.assert_called_once_with(self.permit)
            if final_fails:
                self.assertTrue((output / 'run-stopped.json').exists()); self.assertFalse((output / 'run-completed.json').exists())
            else:
                self.assertEqual(counts, list(range(31)))
                completion = w.lifecycle.read_private(output / 'run-completed.json')
                self.assertEqual(completion['completed_workers'], 30); self.assertEqual(completion['assigned_conditions'], 30000)
                self.assertFalse(completion['scientific_analysis_performed'])

    def test_child_revalidation_failure_precedes_science_and_completion(self):
        output = self.root / g.OUTPUTS[g.D1]; output.parent.mkdir(parents=True)
        w.lifecycle.private_directory(output, create=True)
        w.lifecycle.write_new(output / 'preflight.json', self.permit)
        read_fd, write_fd = os.pipe()
        with os.fdopen(write_fd, 'w') as stream:
            json.dump({'parent_pid': os.getppid(), 'worker_pid': os.getpid(), 'token': 'a' * 64,
                       'preflight_sha256': w._sha(output / 'preflight.json'),
                       'authority_sha256': self.permit['authority_sha256']}, stream)
        with patch.object(g, 'ROOT', self.root), \
                patch.object(g, 'checked_path', side_effect=lambda name, root=None: self.root / name), \
                patch.object(w.lifecycle, 'bind_parent_lifetime'), \
                patch.object(g, 'revalidate_worker', side_effect=g.AdmissionDenied('changed policy')) as gate, \
                patch.object(w, 'run_d1_science') as science, self.assertRaises(PermissionError):
            w.worker(g.D1, 0, read_fd)
        gate.assert_called_once(); science.assert_not_called()
        self.assertFalse(w._cell_directory(output, 0).exists())


class StaticBoundaryTests(unittest.TestCase):
    def test_unchanged_freeze_gate_rejects_resolving_the_three_B5_uncertainties(self):
        manifest = {'schema': 'mise.D.scientific-annotation-freeze.v1',
                    'global_annotation_complete': False, 'unresolved_preserved': 3}
        verification = {'status': 'PASS', 'manifest': {'sha256': g.FREEZE['sha256']},
                        'reconciliation_reproduced': True, 'unresolved_agreed_B5_preserved': 3}
        for target, key, value in [('manifest', 'global_annotation_complete', True),
                                   ('manifest', 'unresolved_preserved', 0),
                                   ('verification', 'unresolved_agreed_B5_preserved', 0)]:
            documents = {'manifest': deepcopy(manifest), 'verification': deepcopy(verification)}
            documents[target][key] = value
            raw = [g.canonical(documents['manifest']), g.canonical(documents['verification']), b'{}']
            with self.subTest(field=key), patch.object(legacy, 'read_bound', side_effect=raw), \
                    patch.object(legacy.os, 'walk', side_effect=AssertionError('unexpected filesystem walk')), \
                    self.assertRaises(PermissionError):
                g.verify_annotation_freeze(Path('/tmp/synthetic-freeze-metadata-only'))

    def test_non_D1_operations_are_denied_before_science_or_output(self):
        for operation in (g.D2, 'D3', 'analysis', 'training', 'collection', 'retry', None):
            for action in (lambda: g.authorize_execution(operation), lambda: w.execute(operation, '0' * 64),
                           lambda: w.worker(operation, 0, 3), lambda: w.main(operation, [])):
                with self.subTest(operation=operation, action=action), self.assertRaises(PermissionError): action()
        self.assertFalse(hasattr(w, 'run_d2_science'))
        self.assertNotEqual(g.AUTHORITIES[g.D1], legacy.AUTHORITIES[g.D1])
        self.assertEqual(g.OUTPUTS[g.D1], legacy.OUTPUTS[g.D1])

    def test_preserved_function_bodies_and_only_explicit_operational_callback_delta(self):
        old = ast.parse((REPOSITORY / legacy.OWN_WORKER).read_text())
        new = ast.parse((REPOSITORY / g.OWN_WORKER).read_text())
        old_functions = {n.name: n for n in old.body if isinstance(n, ast.FunctionDef)}
        new_functions = {n.name: n for n in new.body if isinstance(n, ast.FunctionDef)}
        for name in ('identity', '_sha', '_cell_directory', 'verify_predecessors', 'validate_d1_result',
                     '_isolated_d1_namespace', 'verify_completion', 'run_worker', 'execute'):
            with self.subTest(function=name):
                self.assertEqual(ast.dump(old_functions[name], include_attributes=False),
                                 ast.dump(new_functions[name], include_attributes=False))
        function = new_functions['run_d1_science']
        callback = next(n for n in function.body if isinstance(n, ast.FunctionDef) and n.name == 'revalidate')
        addition = callback.body.pop()
        self.assertEqual(ast.unparse(addition), 'guard.revalidate_backup_policy(permit)')
        self.assertEqual(ast.dump(function, include_attributes=False), ast.dump(old_functions['run_d1_science'], include_attributes=False))

    def test_frozen_v1_source_bytes_and_D2_policy_are_unchanged(self):
        for name, sha in {**g.REUSED_SOURCE_PINS, **g.LIFECYCLE_SOURCE_PINS}.items():
            self.assertEqual(hashlib.sha256((REPOSITORY / name).read_bytes()).hexdigest(), sha)
        with self.assertRaises(PermissionError): legacy.validate_backup_restore(g.backup_policy_template(), {})
        self.assertIs(g.verify_repository, legacy.verify_repository)
        self.assertIs(g.verify_live_resources, legacy.verify_live_resources)
        self.assertIs(g.verify_annotation_freeze, legacy.verify_annotation_freeze)

    def test_namespace_clone_preserves_frozen_module_without_global_rebinding(self):
        fake = types.ModuleType('synthetic_frozen')
        exec('def revalidate(*args): return "original"\nclass DRuntime:\n    def call(self): return revalidate()\n', fake.__dict__)
        original = dict(vars(fake)); before = fake.DRuntime.call.__code__
        namespace = w._isolated_d1_namespace(fake, lambda: 'new policy', lambda *args: None)
        self.assertEqual(namespace['DRuntime']().call(), 'new policy')
        self.assertEqual(fake.DRuntime().call(), 'original')
        self.assertIs(namespace['DRuntime'].call.__code__, before)
        self.assertEqual(dict(vars(fake)), original)

    def test_direct_CLI_without_pythonpath_denies_without_science_or_bytecode(self):
        env = {key: value for key, value in os.environ.items() if key not in ('PYTHONPATH', 'PYTHONDONTWRITEBYTECODE')}
        before = {str(path) for root in ('src', 'scripts') for path in (REPOSITORY / root).rglob('*.pyc')}
        result = subprocess.run([sys.executable, str(REPOSITORY / g.WORKERS[g.D1])],
                                cwd='/tmp', env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('An independently reviewed authority hash is required', result.stderr)
        self.assertNotIn('torch', result.stderr)
        after = {str(path) for root in ('src', 'scripts') for path in (REPOSITORY / root).rglob('*.pyc')}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
