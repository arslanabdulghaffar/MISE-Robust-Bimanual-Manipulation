"""Synthetic-only admission and worker qualification; no real models or data."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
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

from mise import reviewer_round2_d_execution_readiness_v1 as g
from mise import reviewer_round2_d_worker_annotation_first_v1 as w


def description(path, content=b'synthetic'):
    return {'path': path, 'sha256': hashlib.sha256(content).hexdigest(), 'bytes': len(content)}


def preparation(operation):
    bindings = {name: description('synthetic/' + name + '.json') for name in (
        'review_protocol', 'complete_model_registry', 'historical_stage1_authority',
        'historical_final_test_authority', 'final_test_manifest', 'final_test_seal_audit')}
    for name, sha in [('review_protocol', g.REVIEW_SHA), ('complete_model_registry', g.REGISTRY_SHA),
                      ('historical_stage1_authority', g.COLLECTION_SHA), ('historical_final_test_authority', g.FINAL_COLLECTION_SHA)]:
        bindings[name]['sha256'] = sha
    models = []
    families = g.FAMILIES if operation == g.D1 else ('original_nonaugmented', 'D2_augmented')
    for fit in g.FITS:
        for family in families:
            model = {'family': family, 'fit_seed': fit, 'model_id': f'{family}:seed_{fit}', 'selected_epoch': 2,
                     'checkpoint': description(f'synthetic/{family}/{fit}.pt', f'SYNTHETIC NONMODEL {family} {fit}'.encode()),
                     'metadata_bindings': []}
            if operation == g.D2:
                model['panel'] = 'original' if family == 'original_nonaugmented' else 'augmented'
            models.append(model)
    scope = {'fit_seeds': list(g.FITS), 'contrast_factors': list(g.FACTORS[operation])}
    if operation == g.D1:
        scope.update(source_seeds=list(range(14131, 14181)), model_families=list(g.FAMILIES), boundaries=[3, 5],
            assignments=['sham', 'disturbance'], assigned_records=200, model_count=30,
            expected_prediction_records=30000, optional_image_only_models_included=False)
        records = [{'record_id': f'{n:024x}', 'source_seed': seed, 'boundary': boundary, 'assignment': arm}
                   for n, (seed, boundary, arm) in enumerate((s, b, a) for s in range(14131, 14181)
                   for b in (3, 5) for a in ('sham', 'disturbance'))]
        matrix = {'record_order': records}
    else:
        scope.update(environment_seeds=list(range(15001, 15031)), panels=['original', 'augmented'],
            assigned_episodes=900, parallel_workers=1, control_step_budget=7500, worker_deadline_seconds=900,
            early_sequencing_exception_requested=False, no_retry_or_resume=True)
        matrix = {}
    value = {'status': 'PREPARATION_ONLY_NOT_EXECUTION_AUTHORITY', 'execution_authorized': False,
             'author_decision': 'PENDING', 'proposed_approval_scope': operation, 'permissions': {'all_execution': False},
             'bindings': bindings, 'models': models, 'proposed_scope': scope, 'ordered_matrix': matrix,
             'frozen_source_bindings': [description('synthetic/frozen.py')], 'frozen_asset_bindings': []}
    cells = g.queue(operation, value)
    matrix.update(cell_count=len(cells), sha256=g.digest(cells))
    if operation == g.D2:
        matrix['cells'] = cells
    return value


def authority(operation, prep):
    sources = {row['path']: row['sha256'] for row in prep['frozen_source_bindings']}
    sources.update(g.LIFECYCLE_SOURCE_PINS)
    sources.update({name: '1' * 64 for name in (g.OWN_SOURCE, g.OWN_WORKER, g.OWN_TEST, g.WORKERS[operation], w.MODELS_SOURCE, w.EVALUATOR)})
    return {'schema': 'mise.D.execution-authority.annotation-first.v1', 'status': 'APPROVED_OPERATION_ONLY',
            'operation': operation, 'preparation': deepcopy(g.PREPARATIONS[operation]),
            'annotation_freeze': deepcopy(g.FREEZE), 'independent_verification': deepcopy(g.VERIFICATION),
            'readiness_binding': deepcopy(g.BINDING), 'scope_sha256': g.digest(prep['proposed_scope']),
            'matrix_sha256': prep['ordered_matrix']['sha256'], 'output_root': g.OUTPUTS[operation],
            'source_sha256': sources, 'worker': {**description(g.WORKERS[operation]), 'sha256': '1' * 64},
            'worker_qualification': description('synthetic/qualification.json'),
            'approval': description('synthetic/approval.json'), 'readiness': description('synthetic/readiness.json'),
            'permissions': {**{key: False for key in g.FALSE_PERMISSIONS}, 'D1': operation == g.D1, 'D2': operation == g.D2}}


def registry(prep):
    all_models = preparation(g.D1)['models']
    return {'purpose': 'SCIENTIFIC', 'test_images_accessed': False,
            'models': [{'cell': row['family'], 'fit_seed': row['fit_seed'], 'selected_epoch': 2,
                        'checkpoint_path': row['checkpoint']['path'], 'checkpoint_sha256': row['checkpoint']['sha256']}
                       for row in all_models if row['family'] != 'original_nonaugmented'],
            'original_d2_references': [{'purpose': 'FROZEN_ORIGINAL_REFERENCE', 'seed': row['fit_seed'],
                                       'path': row['checkpoint']['path'], 'sha256': row['checkpoint']['sha256']}
                                      for row in all_models if row['family'] == 'original_nonaugmented']}


def permit(operation, root):
    prep = preparation(operation)
    doc = authority(operation, prep)
    return {'operation': operation, 'root': str(root), 'preparation': prep, 'document': doc,
            'authority_sha256': 'a' * 64, 'scope_sha256': doc['scope_sha256'],
            'matrix_sha256': doc['matrix_sha256'], 'head': 'b' * 40,
            'reservation_expires_at_utc': (datetime.now(timezone.utc) + timedelta(days=11)).isoformat(),
            'admitted_at_utc': datetime.now(timezone.utc).isoformat()}


def readiness(doc, now):
    return {'schema': 'mise.D.operation-readiness.annotation-first.v1', 'status': 'VERIFIED',
            'operation': doc['operation'], 'verified_at_utc': now.isoformat(),
            'expires_at_utc': (now + timedelta(days=11)).isoformat(),
            'host': {'hostname': 'SYNTHETIC', 'machine': 'x86_64', 'gpu_uuid': 'SYNTHETIC-MIG', 'osmesa_library': 'synthetic.so'},
            'runtime': {'python': '3.12.3', 'packages': g.PACKAGES, 'cuda_runtime': '13.0',
                        'device': 'cuda', 'native_bf16': True, 'renderer': 'osmesa'},
            'resources': {'minimum_free_bytes': 5_000_000_000, 'gpu_memory_free_bytes': 100,
                'gpu_memory_required_bytes': 50, 'cpu_affinity_count': 1, 'memory_available_bytes': 100,
                'memory_required_bytes': 50, 'parallel_workers': 1,
                'reserved_until_utc': (now + timedelta(days=12)).isoformat(), 'reservation_id': 'SYNTHETIC'},
            'backup': description('synthetic/backup.json'), 'backup_scope': description('synthetic/scope.json'),
            'restoration': description('synthetic/restore.json'),
            'repository': {'repository': g.REPOSITORY, 'private': True, 'reviewed_source_commit': 'c' * 40,
                           'remote_ref': 'refs/heads/main'}}


def episode(selected):
    severity = {1.0: 'clean', .5: 'moderate', .25: 'strong'}[selected['contrast']]
    return {**selected, 'seed': selected['environment_seed'], 'model_seed': selected['fit_seed'],
        'command': 'Set the table.', 'generation_status': 'GENERATED', 'severity': severity,
        'success': True, 'controller_done': True, 'independent_full_task_success': True,
        'direct_object_write': False, 'runner_exception': None, 'control_steps': 1, 'controller_failure': None,
        'evaluation': {'full_task_success': True, 'elapsed_s': 1/30, 'evidence': {'SYNTHETIC': True}},
        'isolation': {'all_gate_raw_inputs_unchanged': True, 'all_gate_inputs_disjoint': True, 'controller_render_trace': []},
        'decisions': [{'decision_index': 0, 'accepted': True, 'raw_unchanged_after_inference': True,
            'image_transform': {'raw_unchanged': True, 'disjoint_arrays': True, 'severity': severity,
                'factor': None if severity == 'clean' else selected['contrast'], 'raw_rgb_sha256': '1'*64,
                'gate_rgb_sha256': ('1' if severity == 'clean' else '2')*64}}],
        'decision_count': 1, 'vla_decision_count': 1, 'executor_source_sha256': '1'*64,
        'cleanup': {'status': 'CLOSED_ON_NORMAL_RETURN',
                    'proof': 'FROZEN_EXECUTOR_RETURNED_AFTER_AUDIT_AND_ENV_CLOSE_FINALLY', 'executor_source_sha256': '1'*64}}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.p = preparation(g.D1)
        self.p2 = preparation(g.D2)
        self.patch = patch.dict(g.MATRIX_SHA, {g.D1: self.p['ordered_matrix']['sha256'], g.D2: self.p2['ordered_matrix']['sha256']})
        self.patch.start(); self.addCleanup(self.patch.stop)
        self.a = authority(g.D1, self.p)

    def test_exact_distinct_preparations_and_matrices(self):
        self.assertEqual(len(g.queue(g.D1, g.validate_preparation(g.D1, self.p))), 30000)
        self.assertEqual(len(g.queue(g.D2, g.validate_preparation(g.D2, self.p2))), 900)
        self.assertEqual(len({g.digest(row) for row in g.queue(g.D1, self.p)}), 30000)

    def test_pending_preparation_cannot_be_an_authority(self):
        with self.assertRaises(PermissionError): g.validate_authority(g.D1, self.p, self.p)

    def test_population_factors_models_and_matrix_denied(self):
        for mutate in (lambda p: p['proposed_scope']['source_seeds'].append(14181),
                       lambda p: p['proposed_scope']['contrast_factors'].append(.9),
                       lambda p: p['models'].reverse(),
                       lambda p: p['ordered_matrix']['record_order'].append(p['ordered_matrix']['record_order'][0]),
                       lambda p: p['ordered_matrix'].update(sha256='0'*64)):
            p = deepcopy(self.p); mutate(p)
            with self.subTest(mutation=mutate), self.assertRaises(PermissionError): g.validate_preparation(g.D1, p)

    def test_d2_parallel_amendment_cannot_replace_annotation_first(self):
        p = deepcopy(self.p2); p['proposed_scope']['early_sequencing_exception_requested'] = True
        with self.assertRaises(PermissionError): g.validate_preparation(g.D2, p)
        p = deepcopy(self.p2); p['proposed_approval_scope'] = 'D2_SCIENTIFIC_CLOSED_LOOP'
        with self.assertRaises(PermissionError): g.validate_preparation(g.D2, p)

    def test_d2_capacity_seeds_budget_parallelism_and_order_denied(self):
        for key, value in [('environment_seeds', list(range(15002, 15032))), ('control_step_budget', 7501),
                           ('parallel_workers', 2), ('worker_deadline_seconds', 901)]:
            p = deepcopy(self.p2); p['proposed_scope'][key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_preparation(g.D2, p)
        p = deepcopy(self.p2); p['ordered_matrix']['cells'].reverse()
        with self.assertRaises(PermissionError): g.validate_preparation(g.D2, p)

    def test_preparation_permission_aliases_denied(self):
        for value in (True, 0, 1):
            p = deepcopy(self.p); p['permissions']['all_execution'] = value
            with self.subTest(value=value), self.assertRaises(PermissionError): g.validate_preparation(g.D1, p)

    def test_exact_authority_is_detached(self):
        result = g.validate_authority(g.D1, self.a, self.p)
        result['source_sha256'].clear()
        self.assertTrue(self.a['source_sha256'])

    def test_wrong_freeze_receipt_binding_and_output_denied(self):
        for key in ('annotation_freeze', 'independent_verification', 'readiness_binding', 'preparation'):
            a = deepcopy(self.a); a[key]['sha256'] = '0'*64
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_authority(g.D1, a, self.p)
        a = deepcopy(self.a); a['output_root'] = 'synthetic/arbitrary'
        with self.assertRaises(PermissionError): g.validate_authority(g.D1, a, self.p)

    def test_cross_operation_generic_permission_and_bool_alias_denied(self):
        for key, value in [('D2', True), ('D1', 1), ('training', True), ('analysis', True)]:
            a = deepcopy(self.a); a['permissions'][key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_authority(g.D1, a, self.p)

    def test_old_or_unbound_source_and_unreviewed_worker_denied(self):
        for path in (g.OWN_SOURCE, g.OWN_WORKER, g.OWN_TEST, next(iter(g.LIFECYCLE_SOURCE_PINS)), 'synthetic/frozen.py'):
            a = deepcopy(self.a); a['source_sha256'].pop(path)
            with self.subTest(path=path), self.assertRaises(PermissionError): g.validate_authority(g.D1, a, self.p)
        a = deepcopy(self.a); a['worker']['path'] = 'scripts/run_reviewer_round2_d2_scientific_v1.py'
        with self.assertRaises(PermissionError): g.validate_authority(g.D1, a, self.p)

    def test_registry_enforces_selected_checkpoint_epoch_and_originals(self):
        r = registry(self.p); self.assertTrue(g.validate_registry(self.p, r))
        for mutate in (lambda r: r['models'][0].update(checkpoint_sha256='0'*64),
                       lambda r: r['models'][0].update(selected_epoch=3),
                       lambda r: r['models'].pop(),
                       lambda r: r['original_d2_references'][0].update(path='synthetic/unselected.pt')):
            r = registry(self.p); mutate(r)
            with self.subTest(mutation=mutate), self.assertRaises(PermissionError): g.validate_registry(self.p, r)

    def bridge(self):
        manifest = {'schema': 'mise.D.boundary.records.v1', 'purpose': 'SCIENTIFIC', 'partition': 'final_test',
            'protocol_sha256': g.COLLECTION_SHA, 'sealed_outcomes_read': False, 'model_inference_calls': 0,
            'source_file_bindings': [{'SYNTHETIC': True}],
            'records': [{**row, 'split': 'final_test', 'generation_status': 'GENERATED'} for row in self.p['ordered_matrix']['record_order']]}
        audit = {'schema': 'mise.D.data-seal.audit.v1', 'purpose': 'SCIENTIFIC', 'stage': 'final_test',
            'status': 'PASS_FIXED_ASSIGNMENT_INTEGRITY', 'protocol_sha256': g.COLLECTION_SHA,
            'all_assigned_slots_accounted': True, 'sealed_outcomes_read': False, 'cross_split_identity_collisions': 0,
            'manifest': deepcopy(self.p['bindings']['final_test_manifest'])}
        return manifest, audit

    def test_historical_bridge_keeps_collection_authority_distinct(self):
        manifest, audit = self.bridge()
        result = g.validate_historical_bridge(self.p, manifest, audit)
        self.assertTrue(result['new_inference_authority_is_separate'])
        self.assertFalse(result['seal_rewritten'])
        for wrong in (g.REVIEW_SHA, g.FINAL_COLLECTION_SHA, 'a'*64):
            manifest['protocol_sha256'] = wrong
            with self.assertRaises(PermissionError): g.validate_historical_bridge(self.p, manifest, audit)

    def test_historical_seal_mismatch_missing_records_and_reorder_denied(self):
        for which in ('seal', 'missing', 'order'):
            manifest, audit = self.bridge()
            if which == 'seal': audit['manifest']['sha256'] = '0'*64
            elif which == 'missing': manifest['records'].pop()
            else: manifest['records'].reverse()
            with self.subTest(which=which), self.assertRaises(PermissionError): g.validate_historical_bridge(self.p, manifest, audit)

    def test_explicit_approval_binds_every_decision_field(self):
        text = 'SYNTHETIC TEST ONLY; NOT REAL AUTHORIZATION'
        approval = {'schema': 'mise.D.operation-approval.annotation-first.v1', 'explicit_approval': True,
            'operation': g.D1, 'decision_payload_sha256': g.approval_payload_sha256(self.a),
            'source_text_utf8_exact': text, 'source_text_sha256': hashlib.sha256(text.encode()).hexdigest(),
            'author_identity': 'SYNTHETIC TEST', 'approved_at_utc': datetime.now(timezone.utc).isoformat()}
        g.validate_approval(approval, self.a)
        for key, value in [('explicit_approval', 1), ('operation', g.D2), ('source_text_sha256', '0'*64),
                           ('decision_payload_sha256', '0'*64), ('author_identity', '')]:
            invalid = deepcopy(approval); invalid[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_approval(invalid, self.a)

    def test_long_run_reservation_uses_fresh_start_not_48h_run_cap(self):
        now = datetime.now(timezone.utc); r = readiness(self.a, now)
        g.validate_readiness(r, self.a, now=now)
        g.validate_readiness(r, self.a, now=now + timedelta(days=9), admitted_at=now.isoformat())
        with self.assertRaises(PermissionError): g.validate_readiness(r, self.a, now=now + timedelta(days=3))
        with self.assertRaises(PermissionError): g.validate_readiness(r, self.a, now=now + timedelta(days=12), admitted_at=now.isoformat())

    def test_readiness_rejects_fake_resources_runtime_and_public_repository(self):
        now = datetime.now(timezone.utc)
        for section, key, value in [('runtime', 'native_bf16', 1), ('runtime', 'device', 'cpu'),
                ('resources', 'parallel_workers', 2), ('resources', 'gpu_memory_free_bytes', 1),
                ('resources', 'minimum_free_bytes', True), ('repository', 'private', False)]:
            r = readiness(self.a, now); r[section][key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_readiness(r, self.a, now=now)

    def test_readiness_head_is_ancestor_commit_not_circular_tip(self):
        now = datetime.now(timezone.utc); r = readiness(self.a, now)
        self.assertIn('reviewed_source_commit', g.validate_readiness(r, self.a, now=now)['repository'])
        r['repository']['head'] = r['repository'].pop('reviewed_source_commit')
        with self.assertRaises(PermissionError): g.validate_readiness(r, self.a, now=now)

    def test_assignment_denies_bool_index_reorder_and_foreign_cell(self):
        p = permit(g.D2, '/tmp/SYNTHETIC'); cells = g.queue(g.D2, p['preparation'])
        self.assertEqual(g.validate_assignment(p, 0, cells[0]), cells[0])
        for index, cell in [(True, cells[1]), (900, cells[0]), (0, cells[1]), (0, {**cells[0], 'contrast': .8})]:
            with self.assertRaises(PermissionError): g.validate_assignment(p, index, cell)

    def test_missing_authority_denies_before_any_payload_or_launch(self):
        with tempfile.TemporaryDirectory(prefix='mise-guard-synthetic-') as root, \
                patch.object(g, 'read_bound', side_effect=AssertionError('must not read payload')), \
                patch.object(g.subprocess, 'run', side_effect=AssertionError('must not launch')):
            with self.assertRaises(PermissionError): g.authorize_execution(g.D1, root=Path(root))


class FileAndBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mise-guard-files-synthetic-'); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.root.chmod(0o700)
        self.path = self.root / 'payload.bin'; self.path.write_bytes(b'SYNTHETIC NONMODEL'); self.path.chmod(0o600)
        self.desc = description(self.path.name, self.path.read_bytes())

    def test_payload_hashing_accepts_normal_atime_changes(self):
        os.utime(self.path, (1, 1))
        g.hash_bound(self.desc, self.root)
        self.assertEqual(g.read_bound(self.desc, self.root), b'SYNTHETIC NONMODEL')

    def test_payload_hash_and_size_changes_denied(self):
        for desc in ({**self.desc, 'sha256': '0'*64}, {**self.desc, 'bytes': 1}):
            with self.assertRaises(PermissionError): g.hash_bound(desc, self.root)

    def test_symlink_hardlink_and_path_traversal_denied(self):
        link = self.root / 'link.bin'; link.symlink_to(self.path)
        with self.assertRaises(PermissionError): g.read_bound({**self.desc, 'path': 'link.bin'}, self.root)
        link.unlink(); os.link(self.path, link)
        with self.assertRaises(PermissionError): g.hash_bound(self.desc, self.root)
        for name in ('../outside', '/absolute', 'a/../payload.bin'):
            with self.assertRaises(PermissionError): g.checked_path(name, self.root)

    def backup(self):
        now = datetime.now(timezone.utc).isoformat()
        roots = {key: str(self.root / key) for key in ('repository', 'original_ui', 'adjudication_ui', 'adjudication_runtime', 'runtime_contract')}
        history = {'format': 'GIT_BUNDLE', 'bundle': description('synthetic/repository.bundle'),
            'reviewed_source_commit': 'c'*40, 'submodules': [{'path': 'vendor/SO-ARM100',
            'commit': 'eecbe3e0a9ebb23e25ad7b2759b03884c6660903', 'bundle': description('synthetic/submodule.bundle')}]}
        entries = [{'root': 'repository', **deepcopy(item)} for item in
                   (g.FREEZE, history['bundle'], history['submodules'][0]['bundle'])]
        entries += [{'root': name, **description('empty.log', b'')} for name in roots if name != 'repository']
        for item in entries: item.update(mode=0o600, uid=os.getuid(), gid=os.getgid())
        directories = [{'root': name, 'path': '.', 'mode': 0o700, 'uid': os.getuid(), 'gid': os.getgid()} for name in roots]
        scope = {'schema': 'mise.D.private-backup-scope.v1', 'roots': roots, 'entries': entries,
            'directories': directories, 'retained_trees': deepcopy(g.RETAINED_TREES), 'exclusions': [],
            'structural_exclusions': g.backup_structural_exclusions(roots), 'snapshot_cutoff_utc': now}
        permissions = g.digest({'files': [{key: row[key] for key in ('root','path','mode','uid','gid')} for row in entries],
                                'directories': directories})
        b = {'schema': 'mise.D.private-backup-verification.v1', 'status': 'PASS', 'location_type': 'separate_volume',
             'annotation_freeze_sha256': g.FREEZE['sha256'], 'private_access_verified': True,
             'source_originals_unchanged': True, 'file_count': len(entries), 'total_bytes': sum(row['bytes'] for row in entries),
             'destination_free_bytes': 5_000_000_000, 'destination_identity': 'SYNTHETIC OTHER DEVICE',
             'inventory': description('synthetic/inventory.json'), 'verified_at_utc': now, 'git_history': history,
             'permissions_sha256': permissions, 'snapshot_cutoff_utc': now}
        r = {'schema': 'mise.D.private-restoration-verification.v1', 'status': 'PASS', 'restored_from_backup': True,
             'all_file_hashes_match': True, 'isolated_restore': True, 'file_count': b['file_count'], 'total_bytes': b['total_bytes'],
             'inventory_sha256': b['inventory']['sha256'], 'restored_inventory_sha256': b['inventory']['sha256'],
             'annotation_freeze_sha256': g.FREEZE['sha256'], 'verified_at_utc': now,
             'restored_git_bundle_sha256': history['bundle']['sha256'], 'restored_source_commit': history['reviewed_source_commit'],
             'restored_submodule_bundle_sha256': {'vendor/SO-ARM100': history['submodules'][0]['bundle']['sha256']},
             'restored_permissions_sha256': permissions}
        inv = {'schema': 'mise.D.private-backup-inventory.v1', 'entries': deepcopy(entries), 'roots': roots,
               'directories': deepcopy(directories), 'snapshot_cutoff_utc': now}
        return b, r, inv, scope

    def validate_inventory(self, inv, b, r, scope, required=None):
        return g.validate_backup_inventory(inv, b, r, scope=scope,
            required_entries=required or [{'root': 'repository', **g.FREEZE}])

    def test_backup_restore_require_concrete_inventory_binding(self):
        b, r, inv, scope = self.backup(); g.validate_backup_restore(b, r); self.validate_inventory(inv, b, r, scope)
        for key, value in [('location_type', 'same_volume'), ('file_count', True), ('destination_free_bytes', 0),
                           ('private_access_verified', 1)]:
            bad = deepcopy(b); bad[key] = value
            with self.subTest(key=key), self.assertRaises(PermissionError): g.validate_backup_restore(bad, r)

    def test_missing_restore_wrong_inventory_and_counts_denied(self):
        b, r, inv, scope = self.backup()
        for key, value in [('restored_from_backup', False), ('inventory_sha256', '0'*64), ('total_bytes', 1)]:
            bad = deepcopy(r); bad[key] = value
            with self.assertRaises(PermissionError): g.validate_backup_restore(b, bad)
        inv['entries'].append(deepcopy(g.FREEZE))
        with self.assertRaises(PermissionError): self.validate_inventory(inv, b, r, scope)

    def test_backup_requires_full_scope_metadata_cutoff_and_no_exclusions(self):
        mutations = [lambda s: s['roots'].pop('original_ui'), lambda s: s['entries'].pop(),
            lambda s: s['retained_trees'].pop(), lambda s: s.update(directories=[]),
            lambda s: s.update(exclusions=[{'root':'repository','path':'data'}]),
            lambda s: s.update(snapshot_cutoff_utc='2000-01-01T00:00:00+00:00'),
            lambda s: s['entries'][0].update(mode=True), lambda s: s.update(structural_exclusions=[{}])]
        for change in mutations:
            b,r,inv,scope = self.backup(); change(scope)
            with self.subTest(change=change), self.assertRaises(PermissionError): self.validate_inventory(inv,b,r,scope)

    def test_backup_required_file_cannot_be_omitted_even_from_matching_scope(self):
        b,r,inv,scope = self.backup()
        required = [{'root':'repository', **description('retained/original-required.bin')}]
        with self.assertRaises(PermissionError): self.validate_inventory(inv,b,r,scope,required)

    def test_empty_files_and_symlink_literal_targets_are_retained(self):
        b,r,inv,scope = self.backup()
        self.assertTrue(any(row['bytes']==0 for row in inv['entries']))
        self.validate_inventory(inv,b,r,scope)
        target = '../literal-target'
        row = {'root':'runtime_contract', **description('python-link', os.fsencode(target)),
               'mode':0o777,'uid':os.getuid(),'gid':os.getgid(),'kind':'symlink','target':target}
        scope['entries'].append(row); inv['entries'].append(deepcopy(row))
        b['file_count']=r['file_count']=len(inv['entries']);b['total_bytes']=r['total_bytes']=sum(x['bytes'] for x in inv['entries'])
        b['permissions_sha256']=r['restored_permissions_sha256']=g.digest({'files':[
            {key:x[key] for key in ('root','path','mode','uid','gid')} for x in inv['entries']], 'directories':scope['directories']})
        self.validate_inventory(inv,b,r,scope)
        inv['entries'][-1]['target']='changed'
        with self.assertRaises(PermissionError):self.validate_inventory(inv,b,r,scope)

    def test_restore_requires_git_submodule_history_and_original_permissions(self):
        for key,value in [('restored_git_bundle_sha256','0'*64),('restored_source_commit','0'*40),
                          ('restored_submodule_bundle_sha256',{}),('restored_permissions_sha256','0'*64)]:
            b,r,inv,scope=self.backup();r[key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_backup_restore(b,r)
        b,r,inv,scope=self.backup();b['git_history']['submodules']=[]
        with self.assertRaises(PermissionError):g.validate_backup_restore(b,r)

    def test_nested_private_roots_have_explicit_deepest_ownership(self):
        roots={'repository':'/synthetic/repo','original_ui':'/synthetic/repo/data/private',
               'adjudication_ui':'/synthetic/third','adjudication_runtime':'/synthetic/runtime',
               'runtime_contract':'/synthetic/runtime/science'}
        self.assertEqual(g.backup_structural_exclusions(roots),[
            {'root':'adjudication_runtime','path':'science','covered_by_root':'runtime_contract'},
            {'root':'repository','path':'data/private','covered_by_root':'original_ui'}])

    def test_git_history_bundle_rejects_incremental_and_wrong_commit(self):
        path=self.root/'history.bundle';commit='a'*40
        for data,heads,valid in [(b'# v2 git bundle\n'+commit.encode()+b' refs/heads/main\n\nPACK',commit+' refs/heads/main',True),
            (b'# v2 git bundle\n-'+b'b'*40+b' prerequisite\n\nPACK',commit+' refs/heads/main',False),
            (b'# v2 git bundle\n'+commit.encode()+b' refs/heads/main\n\nPACK','b'*40+' refs/heads/main',False)]:
            path.write_bytes(data)
            with patch.object(g,'_git',return_value=heads.encode()) as command:
                if valid:g.verify_full_git_bundle(self.root,description(path.name,data),commit)
                else:
                    with self.assertRaises(PermissionError):g.verify_full_git_bundle(self.root,description(path.name,data),commit)

    def test_cgroup_cpu_memory_limits_override_host_availability(self):
        mem=self.root/'meminfo';mem.write_text('MemAvailable: 1000000 kB\n')
        for name,value in [('cpu.max','250000 100000'),('memory.max','1000000'),('memory.current','250000')]:
            (self.root/name).write_text(value)
        with patch.object(os,'sched_getaffinity',return_value=set(range(64))):
            value=g.effective_resources(cgroup=self.root,meminfo=mem)
        self.assertEqual(value,{'memory_available_bytes':750000,'cpu_capacity':2.5,'affinity_count':64})
        (self.root/'memory.current').write_text('2000000')
        self.assertEqual(g.effective_resources(cgroup=self.root,meminfo=mem)['memory_available_bytes'],0)

    def test_unbounded_cgroup_retains_host_memory_and_affinity(self):
        mem=self.root/'meminfo';mem.write_text('MemAvailable: 1000 kB\n')
        for name,value in [('cpu.max','max 100000'),('memory.max','max'),('memory.current','5')]:
            (self.root/name).write_text(value)
        with patch.object(os,'sched_getaffinity',return_value={1,2}):
            self.assertEqual(g.effective_resources(cgroup=self.root,meminfo=mem),
                {'memory_available_bytes':1024000,'cpu_capacity':2.0,'affinity_count':2})


class SyntheticProcess:
    pid = 87654321
    def __init__(self, fd, complete=None, failure=None, code=0):
        self.fd = os.dup(fd); self.complete = complete; self.failure = failure; self.code = code
        self.returncode = None; self.waits = 0; self.timeouts = []
    def poll(self): return self.returncode
    def wait(self, timeout=None):
        self.timeouts.append(timeout)
        self.waits += 1
        if self.waits == 1:
            with os.fdopen(self.fd, 'r') as stream: self.handshake = json.load(stream)
            if self.complete: self.complete()
            if self.failure: raise self.failure
        self.returncode = self.code
        return self.returncode


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mise-worker-synthetic-'); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.root.chmod(0o700)
        self.permit = permit(g.D2, self.root)
        self.output = self.root / 'output'; w.lifecycle.private_directory(self.output, create=True)
        w.lifecycle.write_new(self.output / 'preflight.json', self.permit)

    def complete(self, index=0, *, malformed=False):
        directory = w._cell_directory(self.output, index)
        selected = {**w.identity(self.permit, index), 'purpose': 'SCIENTIFIC', 'protocol_sha256': g.REVIEW_SHA,
                    'scope_sha256': self.permit['scope_sha256'], 'implementation_head': self.permit['head']}
        w.lifecycle.write_new(directory / 'started.json', {'identity': w.identity(self.permit, index),
            'pid': SyntheticProcess.pid, 'parent_pid': os.getpid()})
        value = episode(selected)
        if malformed: value['cleanup'] = {}
        saved = w.lifecycle.write_new(directory / 'result.json', value)
        w.lifecycle.write_new(directory / 'completion.json', {'identity': w.identity(self.permit, index),
            'status': 'COMPLETE', 'result': saved, 'cleanup': 'CLOSED_ON_NORMAL_RETURN', 'episode_count': 1})

    def factory(self, *, publish=True, failure=None, code=0, malformed=False):
        def spawn(*args, **kwargs):
            self.assertTrue(kwargs['start_new_session'])
            self.process = SyntheticProcess(kwargs['pass_fds'][0],
                (lambda: self.complete(malformed=malformed)) if publish else None, failure, code)
            return self.process
        return spawn

    def test_successful_mock_worker_has_bound_logs_results_and_reap(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.factory()):
            saved = w.run_worker(self.permit, 0, self.output)
        parent = w.lifecycle.verify_file(w._cell_directory(self.output, 0), saved)
        self.assertEqual(parent['status'], 'GENERATED'); self.assertTrue(parent['worker_reaped'])
        self.assertEqual(set(parent['logs']), {'stdout.log', 'stderr.log'})
        self.assertGreaterEqual(self.process.waits, 2)
        self.assertEqual((w._cell_directory(self.output, 0) / 'parent_exit.json').stat().st_mode & 0o777, 0o600)

    def test_duplicate_worker_claim_never_spawns(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.factory()): w.run_worker(self.permit, 0, self.output)
        with patch.object(w.subprocess, 'Popen', side_effect=AssertionError('duplicate launch')):
            with self.assertRaises(FileExistsError): w.run_worker(self.permit, 0, self.output)

    def test_nonzero_exit_is_retained_without_completion_admission(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.factory(code=1)), self.assertRaises(PermissionError):
            w.run_worker(self.permit, 0, self.output)
        parent = w.lifecycle.read_private(w._cell_directory(self.output, 0) / 'parent_exit.json')
        self.assertEqual(parent['status'], 'STOPPED'); self.assertTrue(parent['worker_reaped'])

    def test_timeout_reaps_and_retains_no_retry_evidence(self):
        with patch.object(w.subprocess, 'Popen', side_effect=self.factory(publish=False,
                failure=subprocess.TimeoutExpired('SYNTHETIC', 900))), \
                patch.object(w.lifecycle.os, 'killpg'), self.assertRaises(PermissionError):
            w.run_worker(self.permit, 0, self.output)
        parent = w.lifecycle.read_private(w._cell_directory(self.output, 0) / 'parent_exit.json')
        self.assertTrue(parent['timed_out'] and parent['worker_reaped'] and parent['no_retry'])

    def test_spawn_failure_is_retained(self):
        with patch.object(w.subprocess, 'Popen', side_effect=OSError('synthetic')), self.assertRaises(PermissionError):
            w.run_worker(self.permit, 0, self.output)
        self.assertFalse(w.lifecycle.read_private(w._cell_directory(self.output, 0) / 'parent_exit.json')['worker_reaped'])

    def test_missing_completion_or_unknown_cleanup_cannot_complete(self):
        for publish, malformed in ((False, False), (True, True)):
            output = self.root / f'variant-{publish}'; w.lifecycle.private_directory(output, create=True)
            w.lifecycle.write_new(output / 'preflight.json', self.permit)
            original = self.output; self.output = output
            try:
                with patch.object(w.subprocess, 'Popen', side_effect=self.factory(publish=publish, malformed=malformed)), \
                        self.assertRaises(PermissionError): w.run_worker(self.permit, 0, output)
            finally: self.output = original

    def test_log_fsync_failure_denies_success(self):
        actual = os.fsync
        def sync(fd):
            if os.readlink(f'/proc/self/fd/{fd}').endswith('/stderr.log'): raise OSError('synthetic fsync')
            return actual(fd)
        with patch.object(w.subprocess, 'Popen', side_effect=self.factory()), patch.object(os, 'fsync', side_effect=sync), \
                self.assertRaises(PermissionError): w.run_worker(self.permit, 0, self.output)
        self.assertFalse(w.lifecycle.read_private(w._cell_directory(self.output, 0) / 'parent_exit.json')['completion_verified'])

    def test_child_standalone_missing_pipe_rejected_before_science(self):
        with patch.object(w, 'run_d2_science', side_effect=AssertionError('science')):
            for index, fd in ((0, None), (900, 3), (True, 3), (0, 0)):
                with self.assertRaises(PermissionError): w.worker(g.D2, index, fd)

    def test_cli_requires_separate_hash_without_launch(self):
        with patch.object(g, 'authorize_execution', side_effect=AssertionError('admission called')):
            with self.assertRaises(PermissionError): w.main(g.D1, [])

    def test_guard_denial_precedes_process_spawn(self):
        with patch.object(g, 'authorize_execution', side_effect=g.AdmissionDenied('synthetic absent approval')), \
                patch.object(w.subprocess, 'Popen', side_effect=AssertionError('spawned')):
            with self.assertRaises(PermissionError): w.execute(g.D1, 'a'*64)

    def test_full_worker_deadline_must_fit_before_claim_or_spawn(self):
        self.permit['reservation_expires_at_utc']=(datetime.now(timezone.utc)+timedelta(seconds=899)).isoformat()
        with patch.object(w.subprocess,'Popen',side_effect=AssertionError('must not spawn')):
            with self.assertRaises(PermissionError):w.run_worker(self.permit,0,self.output)
        self.assertFalse(w._cell_directory(self.output,0).exists())

    def test_parent_wait_is_bounded_by_remaining_reservation(self):
        now=datetime.now(timezone.utc)
        self.permit['reservation_expires_at_utc']=(now+timedelta(seconds=901)).isoformat()
        with patch.object(w,'datetime') as clock, patch.object(w.subprocess,'Popen',side_effect=self.factory()):
            clock.now.side_effect=[now,now+timedelta(seconds=10)]
            w.run_worker(self.permit,0,self.output)
        self.assertEqual(self.process.timeouts[0],891)

    def test_failure_timeout_and_interruption_markers_override_completion(self):
        with patch.object(w.subprocess,'Popen',side_effect=self.factory()):w.run_worker(self.permit,0,self.output)
        directory=w._cell_directory(self.output,0)
        for name in ('failure.json','technical_timeout.json','parent_interrupted.json'):
            marker=directory/name;w.lifecycle.write_new(marker,{'SYNTHETIC':True})
            try:
                with self.subTest(marker=name),self.assertRaises(PermissionError):
                    w.verify_completion(directory,self.permit,0,parent_pid=os.getpid(),child_pid=SyntheticProcess.pid)
            finally:marker.unlink()

    def test_wrong_started_pid_or_parent_cannot_complete(self):
        with patch.object(w.subprocess,'Popen',side_effect=self.factory()):w.run_worker(self.permit,0,self.output)
        directory=w._cell_directory(self.output,0)
        for parent,child in [(os.getpid()+1,SyntheticProcess.pid),(os.getpid(),SyntheticProcess.pid+1)]:
            with self.assertRaises(PermissionError):
                w.verify_completion(directory,self.permit,0,parent_pid=parent,child_pid=child)

    def test_worker_qualification_binds_shared_module_and_no_real_runs(self):
        doc=self.permit['document']
        checks=('exact_scope_admission','before_model_load_revalidation','selected_registry_admission',
            'historical_seal_bridge','no_retry_resume_overwrite','parent_pipe_and_reap','timeout_cleanup',
            'durable_logs_and_results','full_matrix_completion_verification','unchanged_scientific_preprocessing_executor')
        receipt={'schema':'mise.D.worker-qualification.annotation-first.v1','status':'PASS','operation':doc['operation'],
            'worker_sha256':doc['worker']['sha256'],'worker_module_sha256':doc['source_sha256'][g.OWN_WORKER],
            'matrix_sha256':doc['matrix_sha256'],'guard_source_sha256':doc['source_sha256'][g.OWN_SOURCE],
            'test_source_sha256':doc['source_sha256'][g.OWN_TEST], 'checks':{name:True for name in checks},
            'real_model_or_episode_test_performed':False,'qualification_basis':'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS'}
        g.validate_worker_qualification(receipt,doc)
        for key,value in [('worker_module_sha256','0'*64),('real_model_or_episode_test_performed',True),('checks',{})]:
            bad=deepcopy(receipt);bad[key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_worker_qualification(bad,doc)

    def test_fake_d2_executor_receives_exact_frozen_adapter_for_all_contrasts(self):
        config=self.root/'eval/research/vla_ood_protocol.yaml';config.parent.mkdir(parents=True)
        config.write_text('visual:\n  contrast:\n    moderate: 0.5\n    strong: 0.25\n')
        calls=[];policies=[]
        torch=types.ModuleType('torch');torch.cuda=types.SimpleNamespace(is_available=lambda:True,
            is_bf16_supported=lambda **kw:kw=={'including_emulation':False})
        torch.version=types.SimpleNamespace(cuda='13.0');torch.set_num_threads=lambda n:self.assertEqual(n,1)
        runtime=types.ModuleType('mise.learning.vla_runtime')
        def policy(path,*,device):
            value=object();policies.append((path,device,value));return value
        runtime.TorchVLAPlanner=policy
        executor=types.ModuleType('run_vla_closed_loop_contrast')
        for index,severity in enumerate(('clean','moderate','strong')):
            directory=self.root/f'fake-d2-{index}';w.lifecycle.private_directory(directory,create=True)
            selected={**w.identity(self.permit,index),'purpose':'SCIENTIFIC','protocol_sha256':g.REVIEW_SHA,
                'scope_sha256':self.permit['scope_sha256'],'implementation_head':self.permit['head']}
            def evaluate(seed,variant,adapter,original,scene,loaded,device):
                calls.append((seed,variant,adapter,original,scene,loaded,device));return episode(selected)
            executor.evaluate_episode=evaluate
            with patch.dict(sys.modules,{'torch':torch,'run_vla_closed_loop_contrast':executor,
                                         'mise.learning.vla_runtime':runtime}),patch.object(g,'hash_bound') as hashed:
                result=w.run_d2_science(self.permit,index,directory)
            call=calls[-1];variant=f'D_original_42_{severity}'
            self.assertEqual(call[:3],(15001,variant,{'variants':{variant:{'model_seed':42,'severity':severity}},
                'population':{'control_step_budget':7500},'outputs':{'visualization':directory.relative_to(self.root).as_posix()}}))
            self.assertEqual(call[4],self.root/'assets/generated/mise_full_task.xml')
            self.assertIs(call[5],policies[-1][2]);self.assertEqual(call[6],'cuda')
            self.assertEqual(policies[-1][:2],(self.root/self.permit['preparation']['models'][0]['checkpoint']['path'],'cuda'))
            self.assertEqual(result['episode_count'],1)
            saved=w.lifecycle.verify_file(directory,result['result'])
            self.assertTrue(saved['environment_closed_before_publication']);self.assertEqual(saved['contrast'],g.FACTORS[g.D2][index])
            hashed.assert_called_once_with(self.permit['preparation']['models'][0]['checkpoint'],self.root)

    def test_admitted_launch_uses_exact_worker_and_authority_hash(self):
        with patch.object(g, 'authorize_execution', return_value=self.permit), patch.object(g, 'read_bound', return_value=b'SYNTHETIC'), \
                patch.object(g.subprocess, 'run') as launch:
            g.launch_guarded_worker(g.D2)
        args = launch.call_args.args[0]
        self.assertEqual(args[-2:], ['--authority-sha256', 'a'*64])
        self.assertTrue(args[1].endswith(g.WORKERS[g.D2]))

    def test_d1_namespace_preserves_bytecode_and_leaves_frozen_module_untouched(self):
        from mise.learning import reviewer_round2_d_models as frozen
        original = frozen.revalidate
        namespace = w._isolated_d1_namespace(frozen, lambda *a: None, lambda *a: None)
        self.assertIs(frozen.revalidate, original)
        for name in ('infer_boundary', 'load_boundary_manifest', 'preprocess', 'readout'):
            self.assertIs(namespace[name].__code__, getattr(frozen, name).__code__)
            self.assertIsNot(namespace[name].__globals__, getattr(frozen, name).__globals__)
        self.assertIs(namespace['DRuntime'].predict.__code__, frozen.DRuntime.predict.__code__)

    def test_frozen_d1_inference_generates_exact_synthetic_grid(self):
        from mise.learning import reviewer_round2_d_models as frozen
        p = permit(g.D1, self.root); rows = []
        for row in p['preparation']['ordered_matrix']['record_order']:
            rows.append({**row, 'split': 'final_test', 'resolved_image': 'SYNTHETIC', 'native_image_sha256': '1'*64,
                         'decoded_rgb_sha256': '2'*64, 'eligible_phase': row['boundary'], 'completed_ids': []})
        class FakeImage:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def convert(self, mode): return self
        class FakeRuntime:
            cell = 'P0'; fit_seed = 42
            def __init__(self, *args, **kwargs): pass
            def predict(self, image, *, contrast):
                return {'prediction': 3, 'phase': 3, 'confidence': .9, 'latency_ms': 1.0}
        namespace = w._isolated_d1_namespace(frozen, lambda *a: None, lambda *a: None)
        namespace.update(load_boundary_manifest=lambda *a: (rows, {}), DRuntime=FakeRuntime,
                         verify_file=lambda *a: None, decoded_hash=lambda *a: '2'*64)
        fake_pil = types.ModuleType('PIL'); fake_pil.Image = types.SimpleNamespace(open=lambda *a: FakeImage())
        local = types.SimpleNamespace(mode='scientific', output=self.root / 'never-written.json')
        with patch.dict(sys.modules, {'PIL': fake_pil}):
            result = namespace['infer_boundary'](local, Path('synthetic'), Path('synthetic.pt'),
                p['preparation']['models'][0]['checkpoint']['sha256'])
        self.assertTrue(w.validate_d1_result(result, p, 0)); self.assertFalse(local.output.exists())
        result['records'].reverse()
        with self.assertRaises(PermissionError): w.validate_d1_result(result, p, 0)


class PredecessorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='mise-prefix-synthetic-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.root.chmod(0o700)
        self.permit=permit(g.D2,self.root);self.output=self.root/'run'
        w.lifecycle.private_directory(self.output,create=True)
        w.lifecycle.private_directory(self.output/'events',create=True)
        preflight=w.lifecycle.write_new(self.output/'preflight.json',self.permit)
        w.lifecycle.write_new(self.output/'run-started.json',{'parent_pid':os.getpid(),
            'authority_sha256':self.permit['authority_sha256'],'matrix_sha256':self.permit['matrix_sha256'],
            'workers':900,'preflight_sha256':preflight['sha256'],'no_retry_or_resume':True})

    def prefix(self,count):
        previous=None
        for index in range(count):
            directory=w._cell_directory(self.output,index);w.lifecycle.private_directory(directory,create=True)
            identity=w.identity(self.permit,index)
            selected={**identity,'purpose':'SCIENTIFIC','protocol_sha256':g.REVIEW_SHA,
                'scope_sha256':self.permit['scope_sha256'],'implementation_head':self.permit['head']}
            w.lifecycle.write_new(directory/'claim.json',{'identity':identity,'parent_pid':os.getpid(),'no_retry':True})
            w.lifecycle.write_new(directory/'started.json',{'identity':identity,'pid':SyntheticProcess.pid,'parent_pid':os.getpid()})
            result=w.lifecycle.write_new(directory/'result.json',episode(selected))
            w.lifecycle.write_new(directory/'completion.json',{'identity':identity,'status':'COMPLETE','result':result,
                'cleanup':'CLOSED_ON_NORMAL_RETURN','episode_count':1})
            verified=w.verify_completion(directory,self.permit,index,parent_pid=os.getpid(),child_pid=SyntheticProcess.pid)
            logs={}
            for name in ('stdout.log','stderr.log'):
                fd=os.open(directory/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
                logs[name]=w.lifecycle.log_descriptor(directory/name)
            parent=w.lifecycle.write_new(directory/'parent_exit.json',{'identity':identity,'status':'GENERATED',
                'worker_reaped':True,'exit_code':0,'timed_out':False,'completion_verified':True,
                'cleanup_errors':[],'verified':verified,'logs':logs})
            event=w.lifecycle.write_new(self.output/'events'/f'{index:06d}.json',
                {'worker_index':index,'previous_sha256':previous,'parent_exit':parent})
            previous=event['sha256']
        return previous

    def check(self,count):
        return w.verify_predecessors(self.output,self.permit,count,parent_pid=os.getpid())

    def test_full_900_durable_synthetic_chain_and_no_resume_after_completion(self):
        last=self.prefix(900)
        self.assertEqual(self.check(900),last)
        w.lifecycle.write_new(self.output/'run-completed.json',{'status':'COMPLETE_SEALED'})
        with self.assertRaises(PermissionError):self.check(900)

    def test_no_skipped_or_extra_event_can_enter_next_worker(self):
        self.prefix(2)
        with self.assertRaises(PermissionError):self.check(1)
        with self.assertRaises(PermissionError):self.check(3)
        (self.output/'events'/'000000.json').unlink()
        with self.assertRaises(PermissionError):self.check(2)

    def test_changed_claim_result_and_raw_log_are_rejected(self):
        self.prefix(1);directory=w._cell_directory(self.output,0)
        for name in ('claim.json','result.json','stdout.log','stderr.log'):
            path=directory/name;original=path.read_bytes()
            path.write_bytes(original+b' ')
            try:
                with self.subTest(name=name),self.assertRaises(PermissionError):self.check(1)
            finally:path.write_bytes(original)

    def test_unknown_reap_cannot_be_hidden_by_rebound_parent_descriptor(self):
        self.prefix(1);directory=w._cell_directory(self.output,0)
        parent_path=directory/'parent_exit.json';parent=w.lifecycle.read_private(parent_path)
        parent['worker_reaped']=False;raw=g.canonical(parent)+b'\n';parent_path.write_bytes(raw)
        event_path=self.output/'events'/'000000.json';event=w.lifecycle.read_private(event_path)
        event['parent_exit']={'filename':'parent_exit.json','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        event_path.write_bytes(g.canonical(event)+b'\n')
        with self.assertRaises(PermissionError):self.check(1)

    def test_late_failure_timeout_or_interruption_marker_denies_prefix(self):
        self.prefix(1);directory=w._cell_directory(self.output,0)
        for name in ('failure.json','technical_timeout.json','parent_interrupted.json'):
            path=directory/name;w.lifecycle.write_new(path,{'SYNTHETIC':True})
            try:
                with self.subTest(name=name),self.assertRaises(PermissionError):self.check(1)
            finally:path.unlink()

    def test_wrong_live_parent_stopped_run_or_extra_worker_denied(self):
        self.prefix(1)
        with self.assertRaises(PermissionError):w.verify_predecessors(self.output,self.permit,1,parent_pid=os.getpid()+1)
        extra=w._cell_directory(self.output,7);extra.mkdir(mode=0o700)
        with self.assertRaises(PermissionError):self.check(1)
        extra.rmdir();w.lifecycle.write_new(self.output/'run-stopped.json',{'status':'STOPPED'})
        with self.assertRaises(PermissionError):self.check(1)

    def test_event_hash_link_tampering_rejected(self):
        self.prefix(2)
        path=self.output/'events'/'000001.json';event=w.lifecycle.read_private(path)
        event['previous_sha256']='0'*64;path.write_bytes(g.canonical(event)+b'\n')
        with self.assertRaises(PermissionError):self.check(2)

    def test_full_run_final_seal_requires_all_900_callbacks_and_final_revalidation(self):
        output=self.root/'new-run';calls=[];prefix_counts=[]
        def path(name,root=None):return output if name==g.OUTPUTS[g.D2] else self.root/name
        def worker(p,index,out):
            calls.append(index)
            return {'filename':'synthetic-parent.json','sha256':f'{index:064x}','bytes':1}
        def prefix(out,p,count,**kw):prefix_counts.append(count);return None if count==0 else 'f'*64
        with patch.object(g,'authorize_execution',return_value=self.permit),patch.object(g,'checked_path',side_effect=path),\
             patch.object(w,'run_worker',side_effect=worker),patch.object(w,'verify_predecessors',side_effect=prefix),\
             patch.object(g,'revalidate_completion') as final:
            # Only metadata callbacks are substituted; no scientific subprocess exists.
            with patch('builtins.print'):w.execute(g.D2,'a'*64)
        self.assertEqual(calls,list(range(900)));self.assertEqual(prefix_counts,list(range(901)))
        final.assert_called_once_with(self.permit)
        completed=w.lifecycle.read_private(output/'run-completed.json')
        self.assertEqual(completed['assigned_conditions'],900);self.assertEqual(completed['completed_workers'],900)
        self.assertFalse(completed['scientific_analysis_performed'])


if __name__ == '__main__':
    unittest.main()
