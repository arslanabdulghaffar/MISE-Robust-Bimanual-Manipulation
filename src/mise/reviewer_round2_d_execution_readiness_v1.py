"""Additive annotation-first admission gates; importing performs no I/O or science.

This module does not manufacture approval, repair evidence, load a model, or
start an episode. A production worker adapter and its reviewed qualification
receipt are explicit prerequisites. Pure validators also support synthetic
fixtures; only authorize_execution performs the live production admission.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[2]
D1 = 'D1_FINAL_TEST_BOUNDARY_RESPONSE_GRID_ONLY'
D2 = 'D2_SCIENTIFIC_CLOSED_LOOP_AFTER_ANNOTATION_FREEZE_ONLY'
FITS = (42, 123, 2026, 3407, 7777)
FAMILIES = ('P0', 'P1', 'V0', 'V1', 'original_nonaugmented', 'D2_augmented')
FACTORS = {D1: (1.0, 0.8, 0.5, 0.375, 0.25), D2: (1.0, 0.5, 0.25)}
PREPARATIONS = {
    D1: {'path': 'eval/research/reviewer_round2_d1_inference_preparation_v1.yaml',
         'sha256': 'fe76cfa52c3b06dadd8c9e1e89b46a75d7f93f5c170447ff9678fabc28fec749', 'bytes': 152753},
    D2: {'path': 'eval/research/reviewer_round2_d2_annotation_first_preparation_v2.yaml',
         'sha256': '96c537dde91e5a073be4e96c2f41d6a1f6e94c6607dd5cecab69f32c0b792506', 'bytes': 143715},
}
FREEZE = {'path': 'artifacts/research/reviewer_round2_experiment_d_v1/annotation_freeze_v1/annotation_freeze.json',
          'sha256': '86b3cb5d5205b55b43f2e2b7d2c22527c9296d6298bcaf61c5a87ba661a4e9fe', 'bytes': 111624}
VERIFICATION = {'path': 'artifacts/research/reviewer_round2_experiment_d_v1/annotation_freeze_verification_v1/verification.json',
                'sha256': 'a9f537a9a0a8560482cf3e815115da2423bffca52e389a28613cbd913ce71862', 'bytes': 116907}
BINDING = {'path': 'eval/research/reviewer_round2_annotation_freeze_readiness_binding_v1.json',
           'sha256': 'c50f0b79795a7090c4b8dfe9de71fb64523f8717bf37eb974c204397b55812ff', 'bytes': 5622}
MATRIX_SHA = {D1: '6fabb5227c72aa4eacd5b3f997548ffc353a1755384d7415e5f8f9eed086accb',
              D2: 'bd3ace3aee197e5fa0ca413bde2f543faab4d3785d25f4fd781f4e707a0663d5'}
OUTPUTS = {D1: 'artifacts/research/reviewer_round2_experiment_d_v1/d1_response_grid_annotation_first_v1',
           D2: 'artifacts/research/reviewer_round2_experiment_d_v1/d2'}
AUTHORITIES = {D1: 'eval/research/reviewer_round2_d1_execution_authority_annotation_first_v1.json',
               D2: 'eval/research/reviewer_round2_d2_execution_authority_annotation_first_v1.json'}
WORKERS = {D1: 'scripts/run_reviewer_round2_d1_annotation_first_v1.py',
           D2: 'scripts/run_reviewer_round2_d2_annotation_first_v1.py'}
OWN_SOURCE = 'src/mise/reviewer_round2_d_execution_readiness_v1.py'
OWN_TEST = 'tests/test_reviewer_round2_d_execution_readiness_v1.py'
OWN_WORKER = 'src/mise/reviewer_round2_d_worker_annotation_first_v1.py'
REVIEW_SHA = '71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2'
REGISTRY_SHA = '8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d'
COLLECTION_SHA = 'f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420'
FINAL_COLLECTION_SHA = 'eb35543c77b3ac709110ceea1c7843b0d3af2b424f2ed4490b79ff97ee6a777c'
PACKAGES = {'torch': '2.14.0', 'torchvision': '0.29.0', 'numpy': '2.4.4',
            'Pillow': '12.2.0', 'PyYAML': '6.0.3', 'mujoco': '3.13.0'}
REPOSITORY = 'arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation'
FALSE_PERMISSIONS = ('training', 'collection', 'model_selection', 'analysis', 'd3', 'image_only',
                     'annotation_changes', 'retry', 'resume', 'replacement', 'overwrite', 'manuscript_changes')
LIFECYCLE_SOURCE_PINS = {
    'src/mise/reviewer_round2_d2_execution_runtime_v1.py': 'bdc8860498bfec65c99ce69b46bc0cbfc63b52c8e50d3b4a960a6a4d54405689',
    'src/mise/reviewer_round2_d2_execution_authority_v1.py': 'c6e540db6385173fd154cdb0b3376eec64ae3f99efcd3a842b0e71f2a0bdd21e',
}
RETAINED_TREES = [
    {'root': 'repository', 'path': '.', 'depth': 'FILES_ONLY'},
    *({'root': 'repository', 'path': path} for path in
      ('data', 'artifacts', 'eval/research', 'docs/research', 'src', 'scripts', 'tests', 'configs', 'assets', 'vendor')),
    *({'root': name, 'path': '.'} for name in ('original_ui', 'adjudication_ui', 'adjudication_runtime', 'runtime_contract')),
]


class AdmissionDenied(PermissionError):
    pass


def require(condition, message):
    if not condition:
        raise AdmissionDenied(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def same(left, right, message):
    require(canonical(left) == canonical(right), message)


def parse(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, 'Duplicate JSON keys are forbidden')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(AdmissionDenied('Nonfinite JSON')))


def checked_path(name, root=ROOT):
    require(isinstance(name, str) and name and '\\' not in name, 'A canonical repository path is required')
    relative = Path(name)
    require(not relative.is_absolute() and '..' not in relative.parts and str(relative) == name,
            'Repository path traversal is forbidden')
    root = Path(root).absolute()
    path = root / relative
    for ancestor in (path, *path.parents):
        require(not ancestor.is_symlink(), 'Symlinks are forbidden')
    require(path.is_relative_to(root), 'Path escaped repository')
    return path


def validate_descriptor(value):
    require(isinstance(value, dict) and set(value) == {'path', 'sha256', 'bytes'}, 'Exact descriptor required')
    checked_path(value['path'])
    require(isinstance(value['sha256'], str) and re.fullmatch('[0-9a-f]{64}', value['sha256'])
            and type(value['bytes']) is int and value['bytes'] > 0, 'Invalid descriptor')
    return value


def read_bound(value, root=ROOT, *, frozen=False):
    validate_descriptor(value)
    path = checked_path(value['path'], root)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.getuid(),
                'Bound input must be an ordinary single-link owner file')
        require(before.st_size == value['bytes'], 'Bound input size changed')
        if frozen:
            require(stat.S_IMODE(before.st_mode) == 0o400 and stat.S_IMODE(path.parent.stat().st_mode) == 0o500,
                    'Frozen input permissions changed')
        raw = stream.read()
        after = os.fstat(stream.fileno())
        identity = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_uid, item.st_nlink,
                                  item.st_size, item.st_mtime_ns, item.st_ctime_ns)
        require(identity(before) == identity(after) == identity(path.lstat()), 'Input changed while read')
    require(hashlib.sha256(raw).hexdigest() == value['sha256'], 'Bound input hash changed')
    return raw


def hash_bound(value, root=ROOT):
    """Stream large checkpoint/source bytes without deserializing or printing."""
    validate_descriptor(value)
    path = checked_path(value['path'], root)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == value['bytes'],
                'Payload file type/size changed')
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
        after = os.fstat(stream.fileno())
        identity = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_uid, item.st_nlink,
                                  item.st_size, item.st_mtime_ns, item.st_ctime_ns)
        require(identity(before) == identity(after) == identity(path.stat()) and h.hexdigest() == value['sha256'],
                'Payload identity/hash changed')


def queue(operation, preparation):
    require(operation in PREPARATIONS, 'Unknown operation')
    models = preparation['models']
    if operation == D2:
        return [{'environment_seed': seed, 'fit_seed': fit, 'panel': panel, 'contrast': contrast}
                for seed in range(15001, 15031) for fit in FITS
                for panel in ('original', 'augmented') for contrast in FACTORS[D2]]
    return [{'model_id': model['model_id'], **record, 'contrast': contrast,
             'checkpoint_sha256': model['checkpoint']['sha256']}
            for model in models for record in preparation['ordered_matrix']['record_order']
            for contrast in FACTORS[D1]]


def validate_preparation(operation, preparation):
    require(operation in PREPARATIONS and isinstance(preparation, dict), 'Unknown operation/preparation')
    require(preparation.get('status') == 'PREPARATION_ONLY_NOT_EXECUTION_AUTHORITY'
            and preparation.get('execution_authorized') is False and preparation.get('author_decision') == 'PENDING'
            and preparation.get('proposed_approval_scope') == operation, 'A preparation never grants execution')
    require(all(value is False for value in preparation['permissions'].values()), 'Historical preparation was activated')
    require(preparation['bindings']['review_protocol']['sha256'] == REVIEW_SHA
            and preparation['bindings']['complete_model_registry']['sha256'] == REGISTRY_SHA
            and preparation['bindings']['historical_stage1_authority']['sha256'] == COLLECTION_SHA
            and preparation['bindings']['historical_final_test_authority']['sha256'] == FINAL_COLLECTION_SHA,
            'Frozen review/registry/collection identities changed')
    expected = [(family, fit) for fit in FITS for family in
                (FAMILIES if operation == D1 else ('original_nonaugmented', 'D2_augmented'))]
    models = preparation['models']
    require(isinstance(models, list) and [(row['family'], row['fit_seed']) for row in models] == expected,
            'Model selection or order changed')
    for row in models:
        require(row['model_id'] == f"{row['family']}:seed_{row['fit_seed']}", 'Model ID changed')
        validate_descriptor(row['checkpoint'])
    scope = preparation['proposed_scope']
    same(scope['fit_seeds'], list(FITS), 'Fit population changed')
    same(scope['contrast_factors'], list(FACTORS[operation]), 'Contrast factors changed')
    if operation == D1:
        same(scope['source_seeds'], list(range(14131, 14181)), 'D1 source population changed')
        same(scope['model_families'], list(FAMILIES), 'D1 model families changed')
        same(scope['boundaries'], [3, 5], 'D1 boundaries changed')
        same(scope['assignments'], ['sham', 'disturbance'], 'D1 arms changed')
        require(scope['assigned_records'] == 200 and scope['model_count'] == 30
                and scope['expected_prediction_records'] == 30000 and scope['optional_image_only_models_included'] is False,
                'D1 scope broadened')
        records = preparation['ordered_matrix']['record_order']
        expected_records = {(seed, boundary, arm) for seed in range(14131, 14181)
                            for boundary in (3, 5) for arm in ('sham', 'disturbance')}
        require(len(records) == 200 and len({row['record_id'] for row in records}) == 200
                and {(row['source_seed'], row['boundary'], row['assignment']) for row in records} == expected_records
                and all(set(row) == {'record_id', 'source_seed', 'boundary', 'assignment'} for row in records),
                'D1 assignments missing/duplicated/expanded')
    else:
        same(scope['environment_seeds'], list(range(15001, 15031)), 'D2 population changed')
        same(scope['panels'], ['original', 'augmented'], 'D2 panels changed')
        require(scope['assigned_episodes'] == 900 and scope['parallel_workers'] == 1
                and scope['control_step_budget'] == 7500 and scope['worker_deadline_seconds'] == 900
                and scope['early_sequencing_exception_requested'] is False and scope['no_retry_or_resume'] is True,
                'D2 annotation-first scope changed')
        same(preparation['ordered_matrix']['cells'], queue(operation, preparation), 'D2 order changed')
    cells = queue(operation, preparation)
    require(digest(cells) == preparation['ordered_matrix']['sha256'] == MATRIX_SHA[operation]
            and len(cells) == preparation['ordered_matrix']['cell_count'], 'Assignment matrix hash changed')
    return deepcopy(preparation)


def validate_registry(preparation, registry):
    require(registry.get('purpose') == 'SCIENTIFIC' and registry.get('test_images_accessed') is False,
            'Invalid scientific selection registry')
    rows = registry.get('models', [])
    expected = {(cell, fit) for cell in ('P0', 'P1', 'V0', 'V1', 'D2_augmented') for fit in FITS}
    require(len(rows) == 25 and {(row.get('cell'), row.get('fit_seed')) for row in rows} == expected,
            'Complete 25-fit registry required')
    indexed = {(row['cell'], row['fit_seed']): row for row in rows}
    references = registry.get('original_d2_references', [])
    require(len(references) == 5 and {row['seed'] for row in references} == set(FITS), 'Five original references required')
    original = {row['seed']: row for row in references}
    for model in preparation['models']:
        checkpoint = model['checkpoint']
        if model['family'] == 'original_nonaugmented':
            selected = original[model['fit_seed']]
            require(selected['purpose'] == 'FROZEN_ORIGINAL_REFERENCE', 'Original reference purpose changed')
            path, sha = selected['path'], selected['sha256']
        else:
            selected = indexed[(model['family'], model['fit_seed'])]
            path, sha = selected['checkpoint_path'], selected['checkpoint_sha256']
            require(selected['selected_epoch'] == model['selected_epoch'], 'Selected epoch changed')
        require(checkpoint['path'] == path and checkpoint['sha256'] == sha, 'Unselected checkpoint denied')
    return True


def validate_historical_bridge(preparation, manifest, audit):
    """The old collection identity remains distinct from a new inference permit."""
    require(manifest.get('schema') == 'mise.D.boundary.records.v1'
            and manifest.get('purpose') == 'SCIENTIFIC' and manifest.get('partition') == 'final_test'
            and manifest.get('protocol_sha256') == COLLECTION_SHA
            and manifest.get('sealed_outcomes_read') is False and manifest.get('model_inference_calls') == 0
            and bool(manifest.get('source_file_bindings')), 'Historical collection manifest changed')
    require(audit.get('schema') == 'mise.D.data-seal.audit.v1' and audit.get('purpose') == 'SCIENTIFIC'
            and audit.get('stage') == 'final_test' and audit.get('status') == 'PASS_FIXED_ASSIGNMENT_INTEGRITY'
            and audit.get('protocol_sha256') == COLLECTION_SHA and audit.get('all_assigned_slots_accounted') is True
            and audit.get('sealed_outcomes_read') is False and type(audit.get('cross_split_identity_collisions')) is int
            and audit['cross_split_identity_collisions'] == 0, 'Historical collection seal changed')
    same(audit['manifest'], preparation['bindings']['final_test_manifest'], 'Seal binds a different final-test manifest')
    rows = manifest.get('records', [])
    require(len(rows) == 200 and all(row.get('generation_status') == 'GENERATED' and row.get('split') == 'final_test'
                                   for row in rows), 'All 200 frozen final-test images are required')
    actual = [{key: row[key] for key in ('record_id', 'source_seed', 'boundary', 'assignment')} for row in rows]
    if 'record_order' in preparation['ordered_matrix']:
        same(actual, preparation['ordered_matrix']['record_order'], 'Final-test manifest order changed')
    return {'historical_collection_sha256': COLLECTION_SHA,
            'historical_final_test_execution_sha256': FINAL_COLLECTION_SHA,
            'new_inference_authority_is_separate': True, 'seal_rewritten': False}


def verify_annotation_freeze(root=ROOT):
    manifest = parse(read_bound(FREEZE, root, frozen=True))
    verification = parse(read_bound(VERIFICATION, root))
    binding = parse(read_bound(BINDING, root))
    require(manifest.get('schema') == 'mise.D.scientific-annotation-freeze.v1'
            and manifest.get('global_annotation_complete') is False
            and manifest.get('unresolved_preserved') == 3
            and verification.get('status') == 'PASS'
            and verification.get('manifest', {}).get('sha256') == FREEZE['sha256']
            and verification.get('reconciliation_reproduced') is True
            and verification.get('unresolved_agreed_B5_preserved') == 3,
            'Actual verified annotation freeze is required; UI completion is insufficient')
    same(binding['annotation_freeze']['manifest'], FREEZE, 'Readiness binds another freeze')
    same(binding['annotation_freeze']['independent_verification'], VERIFICATION, 'Independent verification changed')
    require(binding['scientific_execution_authorized'] is False, 'Historical readiness cannot grant execution')
    entries = manifest['entries']
    same(sorted(entries, key=lambda item: item['path']), verification['verified_entries'],
         'Freeze inventory differs from independent verification')
    base = Path(FREEZE['path']).parent
    names = set()
    for entry in entries:
        validate_descriptor(entry)
        require(entry['path'] not in names, 'Duplicate freeze entry')
        names.add(entry['path'])
        read_bound({**entry, 'path': (base / entry['path']).as_posix()}, root, frozen=True)
    actual = set()
    for directory, subdirs, files in os.walk(checked_path(base.as_posix(), root), followlinks=False):
        info = Path(directory).lstat()
        require(stat.S_IMODE(info.st_mode) == 0o500 and info.st_uid == os.getuid(), 'Freeze directory changed')
        require(all(not (Path(directory) / name).is_symlink() for name in [*subdirs, *files]), 'Freeze link forbidden')
        actual.update((Path(directory) / name).relative_to(root / base).as_posix() for name in files)
    require(actual == names | {'annotation_freeze.json'}, 'Freeze has missing/extra files')
    return {'manifest_sha256': FREEZE['sha256'], 'verification_sha256': VERIFICATION['sha256'],
            'global_annotation_complete': False, 'unresolved_preserved': 3, 'scientific_eligibility': 'NOT_ASSESSED'}


def validate_authority(operation, document, preparation):
    validate_preparation(operation, preparation)
    keys = {'schema', 'status', 'operation', 'preparation', 'annotation_freeze', 'independent_verification',
            'readiness_binding', 'scope_sha256', 'matrix_sha256', 'output_root', 'source_sha256',
            'worker', 'worker_qualification', 'approval', 'readiness', 'permissions'}
    require(isinstance(document, dict) and set(document) == keys
            and document['schema'] == 'mise.D.execution-authority.annotation-first.v1'
            and document['status'] == 'APPROVED_OPERATION_ONLY' and document['operation'] == operation,
            'Separate operation-specific approval is absent')
    for key, expected in [('preparation', PREPARATIONS[operation]), ('annotation_freeze', FREEZE),
                          ('independent_verification', VERIFICATION), ('readiness_binding', BINDING)]:
        same(document[key], expected, 'Authority prerequisite binding changed')
    require(document['scope_sha256'] == digest(preparation['proposed_scope'])
            and document['matrix_sha256'] == MATRIX_SHA[operation]
            and document['output_root'] == OUTPUTS[operation], 'Authority scope/matrix/output changed')
    same(document['permissions'], {**{name: False for name in FALSE_PERMISSIONS},
                                   'D1': operation == D1, 'D2': operation == D2}, 'Cross-operation permission denied')
    for key in ('worker', 'worker_qualification', 'approval', 'readiness'):
        validate_descriptor(document[key])
    require(document['worker']['path'] == WORKERS[operation], 'Unreviewed worker entrypoint')
    sources = document['source_sha256']
    require(isinstance(sources, dict) and {OWN_SOURCE, OWN_WORKER, OWN_TEST, WORKERS[operation]} <= set(sources),
            'Guard, tests and worker source bindings required')
    frozen = {row['path']: row['sha256'] for key in ('frozen_source_bindings', 'frozen_asset_bindings')
              for row in preparation[key]}
    require(all(sources.get(name) == sha for name, sha in frozen.items()), 'Historical source/asset identity changed')
    require(all(sources.get(name) == sha for name, sha in LIFECYCLE_SOURCE_PINS.items()), 'Reused lifecycle source changed')
    require(sources[WORKERS[operation]] == document['worker']['sha256'], 'Worker source binding differs')
    for path, sha in sources.items():
        checked_path(path)
        require(isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha), 'Invalid source hash')
    return deepcopy(document)


def approval_payload_sha256(document):
    """Avoid circular approval hashes while binding the full reviewed decision."""
    return digest({key: value for key, value in document.items() if key != 'approval'})


def validate_approval(approval, document):
    require(isinstance(approval, dict) and set(approval) == {
        'schema', 'explicit_approval', 'operation', 'decision_payload_sha256', 'source_text_utf8_exact',
        'source_text_sha256', 'author_identity', 'approved_at_utc'}, 'Exact explicit author approval required')
    require(approval['schema'] == 'mise.D.operation-approval.annotation-first.v1'
            and approval['explicit_approval'] is True and approval['operation'] == document['operation']
            and approval['decision_payload_sha256'] == approval_payload_sha256(document), 'Approval scope binding changed')
    text = approval['source_text_utf8_exact']
    require(isinstance(text, str) and bool(text.strip())
            and hashlib.sha256(text.encode()).hexdigest() == approval['source_text_sha256']
            and isinstance(approval['author_identity'], str) and bool(approval['author_identity'].strip()),
            'Exact author decision text/identity required')
    utc(approval['approved_at_utc'])


def utc(value):
    require(isinstance(value, str) and value.endswith(('+00:00', 'Z')), 'Explicit UTC required')
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise AdmissionDenied('Invalid UTC timestamp') from None


def validate_readiness(readiness, document, *, now=None, admitted_at=None):
    keys = {'schema', 'status', 'operation', 'verified_at_utc', 'expires_at_utc', 'host',
            'runtime', 'resources', 'backup', 'backup_scope', 'restoration', 'repository'}
    require(isinstance(readiness, dict) and set(readiness) == keys
            and readiness['schema'] == 'mise.D.operation-readiness.annotation-first.v1'
            and readiness['status'] == 'VERIFIED' and readiness['operation'] == document['operation'],
            'Exact current readiness evidence required')
    current = now or datetime.now(timezone.utc)
    checked, expires = utc(readiness['verified_at_utc']), utc(readiness['expires_at_utc'])
    start = current if admitted_at is None else utc(admitted_at)
    require(checked <= start <= current < expires and (start - checked).total_seconds() <= 48 * 3600,
            'Readiness is stale at admission, future-dated or beyond the approved reservation')
    same(readiness['runtime'], {'python': '3.12.3', 'packages': PACKAGES, 'cuda_runtime': '13.0',
                              'device': 'cuda', 'native_bf16': True, 'renderer': 'osmesa'},
         'Frozen runtime contract changed')
    for key in ('backup', 'backup_scope', 'restoration'):
        validate_descriptor(readiness[key])
    host = readiness['host']
    require(isinstance(host, dict) and set(host) == {'hostname', 'machine', 'gpu_uuid', 'osmesa_library'}
            and all(isinstance(v, str) and bool(v.strip()) for v in host.values()), 'Concrete host inventory required')
    resources = readiness['resources']
    require(isinstance(resources, dict) and set(resources) == {
        'minimum_free_bytes', 'gpu_memory_free_bytes', 'gpu_memory_required_bytes', 'cpu_affinity_count',
        'memory_available_bytes', 'memory_required_bytes', 'parallel_workers', 'reserved_until_utc', 'reservation_id'},
        'Concrete resource reservation required')
    for name in ('minimum_free_bytes', 'gpu_memory_free_bytes', 'gpu_memory_required_bytes',
                 'cpu_affinity_count', 'memory_available_bytes', 'memory_required_bytes', 'parallel_workers'):
        require(type(resources[name]) is int and resources[name] > 0, 'Resource measurements must be positive integers')
    require(resources['minimum_free_bytes'] >= 5_000_000_000 and resources['parallel_workers'] == 1
            and resources['gpu_memory_free_bytes'] >= resources['gpu_memory_required_bytes']
            and resources['memory_available_bytes'] >= resources['memory_required_bytes']
            and utc(resources['reserved_until_utc']) >= expires
            and isinstance(resources['reservation_id'], str) and bool(resources['reservation_id'].strip()),
            'Insufficient or unreserved resources')
    repository = readiness['repository']
    require(isinstance(repository, dict) and set(repository) == {'repository', 'private', 'reviewed_source_commit', 'remote_ref'}
            and repository['repository'] == REPOSITORY and repository['private'] is True
            and repository['remote_ref'] == 'refs/heads/main'
            and isinstance(repository['reviewed_source_commit'], str) and re.fullmatch('[0-9a-f]{40}', repository['reviewed_source_commit']),
            'Private research/main identity required')
    return deepcopy(readiness)


def validate_backup_restore(backup, restoration):
    require(backup.get('schema') == 'mise.D.private-backup-verification.v1' and backup.get('status') == 'PASS'
            and backup.get('location_type') in ('off_host', 'separate_volume')
            and backup.get('annotation_freeze_sha256') == FREEZE['sha256']
            and backup.get('private_access_verified') is True and backup.get('source_originals_unchanged') is True
            and type(backup.get('file_count')) is int and backup['file_count'] > 0
            and type(backup.get('total_bytes')) is int and backup['total_bytes'] > 0
            and type(backup.get('destination_free_bytes')) is int and backup['destination_free_bytes'] >= 5_000_000_000
            and isinstance(backup.get('destination_identity'), str) and bool(backup['destination_identity'].strip()),
            'Actual private separate-volume/off-host backup evidence required')
    validate_descriptor(backup['inventory'])
    history = backup.get('git_history')
    require(isinstance(history, dict) and set(history) == {'format', 'bundle', 'reviewed_source_commit', 'submodules'}
            and history['format'] == 'GIT_BUNDLE'
            and isinstance(history['reviewed_source_commit'], str)
            and re.fullmatch('[0-9a-f]{40}', history['reviewed_source_commit']), 'Restorable source-history bundle required')
    validate_descriptor(history['bundle'])
    require(isinstance(history['submodules'], list) and len(history['submodules']) == 1, 'Frozen submodule history bundle required')
    submodule = history['submodules'][0]
    require(isinstance(submodule, dict) and set(submodule) == {'path', 'commit', 'bundle'}
            and submodule['path'] == 'vendor/SO-ARM100'
            and submodule['commit'] == 'eecbe3e0a9ebb23e25ad7b2759b03884c6660903', 'Frozen submodule identity changed')
    validate_descriptor(submodule['bundle'])
    require(restoration.get('schema') == 'mise.D.private-restoration-verification.v1'
            and restoration.get('status') == 'PASS' and restoration.get('restored_from_backup') is True
            and restoration.get('all_file_hashes_match') is True and restoration.get('isolated_restore') is True
            and type(restoration.get('file_count')) is int and restoration['file_count'] == backup['file_count']
            and type(restoration.get('total_bytes')) is int and restoration['total_bytes'] == backup['total_bytes']
            and restoration.get('inventory_sha256') == backup['inventory']['sha256']
            and restoration.get('annotation_freeze_sha256') == FREEZE['sha256'],
            'A successful exact-inventory restoration is required')
    require(utc(restoration['verified_at_utc']) >= utc(backup['verified_at_utc']), 'Restoration predates backup')
    require(restoration.get('restored_git_bundle_sha256') == history['bundle']['sha256']
            and restoration.get('restored_source_commit') == history['reviewed_source_commit'],
            'Source history was not restored from the verified bundle')
    same(restoration.get('restored_submodule_bundle_sha256'), {submodule['path']: submodule['bundle']['sha256']},
         'Submodule object history was not restored')
    require(isinstance(backup.get('permissions_sha256'), str) and re.fullmatch('[0-9a-f]{64}', backup['permissions_sha256'])
            and restoration.get('restored_permissions_sha256') == backup['permissions_sha256'],
            'Restoration must bind original file/directory modes and ownership')


def validate_backup_inventory(inventory, backup, restoration, *, scope, required_entries, control_exclusions=()):
    require(isinstance(inventory, dict) and inventory.get('schema') == 'mise.D.private-backup-inventory.v1'
            and isinstance(inventory.get('entries'), list)
            and isinstance(scope, dict) and scope.get('schema') == 'mise.D.private-backup-scope.v1'
            and isinstance(scope.get('roots'), dict) and isinstance(scope.get('entries'), list),
            'Reviewed private backup scope and complete inventory required')
    require(set(scope['roots']) == {'repository', 'original_ui', 'adjudication_ui', 'adjudication_runtime', 'runtime_contract'},
            'All retained data, private UI and runtime roots must be represented')
    for name, path in scope['roots'].items():
        require(isinstance(path, str) and Path(path).is_absolute() and '..' not in Path(path).parts,
                'Backup root must be an explicit absolute path')
    same(inventory.get('roots'), scope['roots'], 'Backup root identities differ from reviewed scope')
    same(scope.get('structural_exclusions'), backup_structural_exclusions(scope['roots']),
         'Nested private roots must have explicit separate-root coverage')
    require(scope.get('snapshot_cutoff_utc') == backup.get('snapshot_cutoff_utc')
            and scope.get('snapshot_cutoff_utc') == inventory.get('snapshot_cutoff_utc')
            and utc(scope['snapshot_cutoff_utc']) <= utc(backup['verified_at_utc']),
            'Pre-execution backup snapshot cutoff must be explicit and identical')
    same(scope.get('retained_trees'), RETAINED_TREES, 'Complete retained research/runtime roots required')
    same(scope.get('exclusions'), list(control_exclusions), 'Only exact current custody-control files may be excluded')
    same(inventory['entries'], scope['entries'], 'Backup inventory differs from exact reviewed retained scope')
    same(inventory.get('directories'), scope.get('directories'), 'Backup directory permissions differ from reviewed scope')
    require(isinstance(scope.get('directories'), list) and bool(scope['directories']), 'Directory permission inventory required')
    entries = inventory['entries']
    names = set()
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) in ({'root', 'path', 'sha256', 'bytes', 'mode', 'uid', 'gid'},
                {'root', 'path', 'sha256', 'bytes', 'mode', 'uid', 'gid', 'kind', 'target'})
                and entry['root'] in scope['roots'], 'Exact rooted backup entry required')
        relative = Path(entry['path'])
        require(isinstance(entry['path'], str) and str(relative) == entry['path'] and entry['path'] not in ('', '.')
                and not relative.is_absolute() and '..' not in relative.parts and '\\' not in entry['path']
                and isinstance(entry['sha256'], str) and re.fullmatch('[0-9a-f]{64}', entry['sha256'])
                and type(entry['bytes']) is int and entry['bytes'] >= 0, 'Invalid backup descriptor')
        if 'kind' in entry:
            require(entry['kind'] == 'symlink' and isinstance(entry['target'], str)
                    and entry['bytes'] == len(os.fsencode(entry['target']))
                    and entry['sha256'] == hashlib.sha256(os.fsencode(entry['target'])).hexdigest(),
                    'Backup symlink must bind its literal target without following it')
        key = (entry['root'], entry['path'])
        require(key not in names, 'Duplicate backup inventory entry')
        names.add(key)
    permission_rows = []
    directory_names = set()
    for item in scope['directories']:
        require(isinstance(item, dict) and set(item) == {'root', 'path', 'mode', 'uid', 'gid'}
                and item['root'] in scope['roots'] and isinstance(item['path'], str), 'Directory metadata invalid')
        path = Path(item['path'])
        require(not path.is_absolute() and '..' not in path.parts and str(path) == item['path'], 'Directory path invalid')
        key = (item['root'], item['path'])
        require(key not in directory_names, 'Duplicate directory metadata')
        directory_names.add(key)
    for item in [*entries, *scope['directories']]:
        require(type(item['mode']) is int and 0 <= item['mode'] <= 0o7777
                and type(item['uid']) is int and item['uid'] >= 0 and type(item['gid']) is int and item['gid'] >= 0,
                'Original permission/ownership metadata invalid')
    permission_rows = [{key: row[key] for key in ('root', 'path', 'mode', 'uid', 'gid')} for row in entries]
    require(digest({'files': permission_rows, 'directories': scope['directories']}) == backup['permissions_sha256'],
            'Backup permission inventory hash changed')
    require(len(entries) == backup['file_count'] and sum(row['bytes'] for row in entries) == backup['total_bytes'],
            'Backup inventory counts/bytes differ')
    require(isinstance(required_entries, list) and bool(required_entries), 'Derived retained-file coverage is required')
    lookup = {(row['root'], row['path']): row for row in entries}
    for entry in required_entries:
        actual = lookup.get((entry['root'], entry['path']))
        require(actual is not None, 'Required retained file omitted')
        same({key: actual.get(key) for key in entry}, entry, 'Backup changes a required retained file')
    for bound in (FREEZE, backup['git_history']['bundle'], *(item['bundle'] for item in backup['git_history']['submodules'])):
        require(any(all(row.get(key) == value for key, value in {'root': 'repository', **bound}.items()) for row in entries),
                'Backup omits the exact freeze/source-history bundle')
    require({row['root'] for row in entries} == set(scope['roots']), 'Retained backup root has no files')
    require(restoration.get('restored_inventory_sha256') == backup['inventory']['sha256'],
            'Restoration does not bind the exact restored inventory')


def backup_structural_exclusions(roots):
    """Each nested store belongs exclusively to its deepest declared root."""
    result = []
    for child, child_path in roots.items():
        parents = [(len(Path(path).parts), parent, path) for parent, path in roots.items()
                   if parent != child and Path(child_path).is_relative_to(Path(path))]
        if parents:
            _, parent, path = max(parents)
            result.append({'root': parent, 'path': Path(child_path).relative_to(Path(path)).as_posix(),
                           'covered_by_root': child})
    return sorted(result, key=lambda row: (row['root'], row['path']))


def required_backup_entries(preparation, root, scope, *, control_exclusions=()):
    """Derive exact retained inputs; no model deserialization or answer parsing."""
    root = Path(root)
    expected_roots = {'repository': str(root),
        'original_ui': str(root / 'data/reviewer_round2_experiment_d_v1/annotations/human_responses_local'),
        'adjudication_runtime': '/root/project/.mise-adjudication-ui-v1',
        'runtime_contract': '/root/project/.mise-experiment-d-runtime-v1'}
    freeze_base = Path(FREEZE['path']).parent
    frozen_runtime = parse((root / freeze_base / 'original_inputs/third/runtime-config.json').read_bytes())
    expected_roots['adjudication_ui'] = frozen_runtime['workspace']
    same(scope.get('roots'), expected_roots, 'Reviewed backup roots omit or redirect retained original stores/runtime')
    same(scope.get('structural_exclusions'), backup_structural_exclusions(expected_roots),
         'Nested private root coverage changed')
    descriptions = {row['path']: row for row in [FREEZE, VERIFICATION, BINDING, *preparation['bindings'].values(),
        *preparation['frozen_source_bindings'], *preparation['frozen_asset_bindings']]}
    manifest = parse(read_bound(FREEZE, root, frozen=True))
    descriptions.update({(freeze_base / row['path']).as_posix(): {**row, 'path': (freeze_base / row['path']).as_posix()}
                         for row in manifest['entries']})
    for model in preparation['models']:
        for row in [model['checkpoint'], *model['metadata_bindings']]:
            descriptions[row['path']] = row
    # Preserve all observation/training collector files named in the sealed
    # manifest, including snapshot bytes; never open outcome/continuation vaults.
    for name in ('final_test_manifest', 'training_seal_manifest'):
        if name in preparation['bindings']:
            data = parse(read_bound(preparation['bindings'][name], root))
            for binding in data.get('source_file_bindings', []):
                for row in binding['files']:
                    validate_descriptor(row)
                    descriptions[row['path']] = row
    result = [{'root': 'repository', **row} for row in descriptions.values()]
    extra = {
        'original_ui': ['config.json', 'package-integrity.json', *(f'annotator_{role}/{name}'
            for role in ('A', 'B') for name in ('draft-state.json', 'completed-response.json', 'completion-receipt.json'))],
        'adjudication_ui': ['config.json', 'runtime-binding.json', 'draft-state.json', 'completed-submission.json', 'completion-receipt.json'],
        'adjudication_runtime': ['runtime.json'], 'runtime_contract': ['python']}
    for namespace, names in extra.items():
        base = Path(expected_roots[namespace])
        for name in names:
            path = checked_path(name, base)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid(),
                    'Private retained backup source is unsafe')
            # Credentials stay in this local hash stream and are never returned.
            h = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''): h.update(chunk)
            result.append({'root': namespace, 'path': name, 'sha256': h.hexdigest(), 'bytes': info.st_size})
    # Every existing retained research artifact and runtime file belongs to the
    # reviewed private snapshot, including legitimate empty logs. Symlinks are
    # preserved as link targets; no link is followed outside its declared root.
    same(scope.get('retained_trees'), RETAINED_TREES, 'Complete retained tree scope required')
    same(scope.get('exclusions'), list(control_exclusions), 'Unreviewed backup exclusions are forbidden')
    excluded = {(item['root'], item['path']) for item in control_exclusions}
    indexed = {(row['root'], row['path']): row for row in result}
    directory_inventory = {}
    def namespace_for(path):
        matches = [(len(Path(base).parts), name) for name, base in expected_roots.items() if path.is_relative_to(Path(base))]
        require(bool(matches), 'Retained path has no declared owner root')
        return max(matches)[1]
    for tree in RETAINED_TREES:
        namespace = tree['root']
        base = Path(expected_roots[namespace])
        start = base if tree['path'] == '.' else checked_path(tree['path'], base)
        require(start.is_dir() and not start.is_symlink(), 'Retained tree missing or redirected')
        for directory, subdirs, files in os.walk(start, followlinks=False):
            linked_dirs = [name for name in subdirs if (Path(directory) / name).is_symlink()]
            if tree.get('depth') == 'FILES_ONLY':
                subdirs[:] = []
            else:
                subdirs[:] = [name for name in subdirs if namespace_for(Path(directory) / name) == namespace]
            directory_path = Path(directory)
            if namespace_for(directory_path) != namespace: continue
            metadata = directory_path.lstat()
            directory_key = (namespace, directory_path.relative_to(base).as_posix())
            directory_inventory[directory_key] = {'root': namespace, 'path': directory_key[1],
                'mode': stat.S_IMODE(metadata.st_mode), 'uid': metadata.st_uid, 'gid': metadata.st_gid}
            for name in [*files, *linked_dirs]:
                path = Path(directory) / name
                if namespace_for(path) != namespace: continue
                if (namespace, path.relative_to(base).as_posix()) in excluded:
                    continue
                info = path.lstat()
                item = {'root': namespace, 'path': path.relative_to(base).as_posix(),
                        'mode': stat.S_IMODE(info.st_mode), 'uid': info.st_uid, 'gid': info.st_gid}
                if stat.S_ISLNK(info.st_mode):
                    target = os.readlink(path)
                    encoded = os.fsencode(target)
                    item.update(kind='symlink', target=target, sha256=hashlib.sha256(encoded).hexdigest(), bytes=len(encoded))
                else:
                    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid(), 'Unsupported retained file type/owner')
                    h = hashlib.sha256()
                    with path.open('rb') as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b''): h.update(chunk)
                    after = path.lstat()
                    require((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                            'Retained backup source changed during verification')
                    item.update(sha256=h.hexdigest(), bytes=info.st_size)
                key = (namespace, item['path'])
                if key in indexed:
                    same(indexed[key], {field: item[field] for field in indexed[key]}, 'Required retained input changed')
                indexed[key] = item
    same(sorted(scope.get('directories', []), key=lambda row: (row['root'], row['path'])),
         [directory_inventory[key] for key in sorted(directory_inventory)], 'Retained directory ownership/modes changed')
    return list(indexed.values())


def validate_worker_qualification(receipt, document):
    require(receipt.get('schema') == 'mise.D.worker-qualification.annotation-first.v1'
            and receipt.get('status') == 'PASS' and receipt.get('operation') == document['operation']
            and receipt.get('worker_sha256') == document['worker']['sha256']
            and receipt.get('worker_module_sha256') == document['source_sha256'][OWN_WORKER]
            and receipt.get('matrix_sha256') == document['matrix_sha256']
            and receipt.get('guard_source_sha256') == document['source_sha256'][OWN_SOURCE]
            and receipt.get('test_source_sha256') == document['source_sha256'][OWN_TEST],
            'Qualified operation-specific production worker adapter required')
    checks = ('exact_scope_admission', 'before_model_load_revalidation', 'selected_registry_admission',
              'historical_seal_bridge', 'no_retry_resume_overwrite', 'parent_pipe_and_reap',
              'timeout_cleanup', 'durable_logs_and_results', 'full_matrix_completion_verification',
              'unchanged_scientific_preprocessing_executor')
    same(receipt.get('checks'), {name: True for name in checks}, 'Worker lifecycle/integration review incomplete')
    require(receipt.get('real_model_or_episode_test_performed') is False
            and receipt.get('qualification_basis') == 'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS',
            'Qualification must accurately state its non-scientific test basis')


def _git(root, *args):
    environment = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    helper = Path('/root/project/.mise-infra-tools-v1/gh')
    config = Path('/dev/shm/mise-github-auth-v1')
    if helper.is_file() and config.is_dir():
        environment.update(GH_CONFIG_DIR=str(config), GIT_CONFIG_COUNT='2',
            GIT_CONFIG_KEY_0='credential.helper', GIT_CONFIG_VALUE_0='',
            GIT_CONFIG_KEY_1='credential.https://github.com.helper',
            GIT_CONFIG_VALUE_1='!' + str(helper) + ' auth git-credential')
    result = subprocess.run(['git', *args], cwd=root, capture_output=True, timeout=45,
                            env=environment)
    require(result.returncode == 0, 'Live private research repository check failed')
    return result.stdout


def verify_repository(root, readiness, committed_paths, source_paths):
    from . import reviewer_round2_d2_execution_authority_v1 as historical
    url = _git(root, 'remote', 'get-url', 'research').decode().strip()
    if url.startswith('git@github.com:'):
        project = url.removeprefix('git@github.com:')
    else:
        parsed = urlsplit(url)
        require(parsed.scheme == 'https' and parsed.hostname == 'github.com' and not parsed.username and not parsed.password,
                'Unexpected or credential-bearing research remote URL')
        project = parsed.path.lstrip('/')
    require(project.removesuffix('.git') == REPOSITORY, 'Wrong private research remote')
    head = _git(root, 'rev-parse', 'HEAD').decode().strip()
    source_commit = readiness['repository']['reviewed_source_commit']
    _git(root, 'merge-base', '--is-ancestor', historical.BASE, source_commit)
    _git(root, 'merge-base', '--is-ancestor', source_commit, head)
    require(_git(root, 'ls-remote', '--exit-code', 'research', 'refs/heads/main').decode().split()
            == [head, 'refs/heads/main'], 'HEAD must match current private research/main')
    # The implementation commit is an ancestor, never the self-referential
    # commit containing its own readiness/approval hash. Later commits may only
    # add/change the exact reviewed authority/evidence paths.
    changed = set(_git(root, 'diff', '--name-only', source_commit, head).decode().splitlines())
    require(changed <= set(committed_paths) - set(source_paths), 'Post-review source or unrelated repository changes')
    helper = Path('/root/project/.mise-infra-tools-v1/gh')
    private = subprocess.run([str(helper), 'api', 'repos/' + REPOSITORY, '--jq', '.private'],
        capture_output=True, text=True, timeout=30,
        env={**os.environ, 'GH_CONFIG_DIR': '/dev/shm/mise-github-auth-v1', 'GH_PROMPT_DISABLED': '1'})
    require(private.returncode == 0 and private.stdout.strip() == 'true', 'Live repository privacy unverified')
    for name in committed_paths:
        local = checked_path(name, root).read_bytes()
        if name.startswith(historical.SUBMODULE + '/'):
            require(_git(root, 'ls-tree', head, '--', historical.SUBMODULE).decode().split()[:3]
                    == ['160000', 'commit', historical.SUBMODULE_COMMIT], 'Frozen submodule gitlink changed')
            subroot = checked_path(historical.SUBMODULE, root)
            require(_git(subroot, 'rev-parse', 'HEAD').decode().strip() == historical.SUBMODULE_COMMIT,
                    'Submodule checkout changed')
            committed = _git(subroot, 'show', historical.SUBMODULE_COMMIT + ':' + name.removeprefix(historical.SUBMODULE + '/'))
        else:
            committed = _git(root, 'show', head + ':' + name)
            if name in source_paths:
                require(_git(root, 'show', source_commit + ':' + name) == local, 'Reviewed implementation commit differs')
        require(committed == local, 'Reviewed authority/implementation is not committed unchanged')
    return head


def verify_live_resources(readiness, root=ROOT):
    from . import reviewer_round2_d2_execution_authority_v1 as historical
    metadata = historical.environment_metadata()
    same(metadata, {'python': '3.12.3', 'packages': PACKAGES}, 'Live package/runtime versions differ')
    host = historical.host_environment()
    expected = readiness['host']
    require(host['hostname'] == expected['hostname'] and host['machine'] == expected['machine']
            and host['osmesa_library'] == expected['osmesa_library'], 'Live host/renderer identity changed')
    # CUDA metadata works for the selected MIG device where whole-GPU NVML
    # memory queries can be forbidden. This allocates no model or test tensor.
    probe = ('import json,torch; p=torch.cuda.get_device_properties(0); f,t=torch.cuda.mem_get_info(0); '
             'print(json.dumps(dict(uuid=str(p.uuid),free_bytes=f,total_bytes=t,cuda=torch.version.cuda,'
             'native_bf16=torch.cuda.is_bf16_supported(including_emulation=False))))')
    result = subprocess.run([sys.executable, '-c', probe],
                            capture_output=True, text=True, timeout=15)
    require(result.returncode == 0, 'Current GPU resource measurement unavailable')
    gpu = parse(result.stdout)
    require(gpu['uuid'] == expected['gpu_uuid'] and gpu['free_bytes'] >= readiness['resources']['gpu_memory_required_bytes']
            and gpu['native_bf16'] is True and gpu['cuda'] == '13.0', 'Selected MIG/GPU identity, memory or native BF16 changed')
    available = effective_resources()
    require(available['memory_available_bytes'] >= readiness['resources']['memory_required_bytes']
            and available['cpu_capacity'] >= readiness['resources']['cpu_affinity_count']
            and shutil.disk_usage(root).free >= readiness['resources']['minimum_free_bytes'], 'Live resources insufficient')


def effective_resources(*, cgroup=Path('/sys/fs/cgroup'), meminfo=Path('/proc/meminfo')):
    memory = dict(line.split(':', 1) for line in Path(meminfo).read_text().splitlines())
    available = int(memory['MemAvailable'].split()[0]) * 1024
    affinity = len(os.sched_getaffinity(0))
    quota, period = (Path(cgroup) / 'cpu.max').read_text().split()
    cpu = float(affinity) if quota == 'max' else min(affinity, int(quota) / int(period))
    limit = (Path(cgroup) / 'memory.max').read_text().strip()
    current = int((Path(cgroup) / 'memory.current').read_text().strip())
    if limit != 'max': available = min(available, max(0, int(limit) - current))
    return {'memory_available_bytes': available, 'cpu_capacity': cpu, 'affinity_count': affinity}


def verify_full_git_bundle(root, descriptor, commit, *, git_root=None):
    hash_bound(descriptor, root)
    bundle = checked_path(descriptor['path'], root)
    with bundle.open('rb') as stream:
        require(stream.readline() in (b'# v2 git bundle\n', b'# v3 git bundle\n'), 'Unknown Git bundle format')
        for number in range(10000):
            line = stream.readline(4096)
            require(line and len(line) < 4096, 'Invalid Git bundle header')
            if line == b'\n': break
            require(not line.startswith(b'-'), 'Incremental/prerequisite Git bundles are not full-history backup')
        else:
            raise AdmissionDenied('Unbounded Git bundle header')
    repository = root if git_root is None else git_root
    _git(repository, 'bundle', 'verify', str(bundle))
    heads = _git(repository, 'bundle', 'list-heads', str(bundle)).decode().splitlines()
    require(any(line.split()[0] == commit for line in heads), 'Git bundle does not preserve the reviewed source commit')


def _admit(operation, root, *, prior=None, worker_index=None):
    require(operation in AUTHORITIES, 'Unknown scientific operation')
    root = Path(root).absolute()
    authority_path = checked_path(AUTHORITIES[operation], root)
    require(authority_path.is_file(), 'Separate approved annotation-first authority is absent')
    raw = authority_path.read_bytes()
    preparation = validate_preparation(operation, yaml.safe_load(read_bound(PREPARATIONS[operation], root)))
    document = validate_authority(operation, parse(raw), preparation)
    validate_approval(parse(read_bound(document['approval'], root)), document)
    readiness = validate_readiness(parse(read_bound(document['readiness'], root)), document,
                                  admitted_at=None if prior is None else prior['admitted_at_utc'])
    validate_worker_qualification(parse(read_bound(document['worker_qualification'], root)), document)
    read_bound(document['worker'], root)
    backup = parse(read_bound(readiness['backup'], root))
    restoration = parse(read_bound(readiness['restoration'], root))
    validate_backup_restore(backup, restoration)
    require(backup['git_history']['reviewed_source_commit'] == readiness['repository']['reviewed_source_commit'],
            'Backup Git history differs from the reviewed implementation commit')
    if prior is None:
        verify_full_git_bundle(root, backup['git_history']['bundle'], readiness['repository']['reviewed_source_commit'])
        for submodule in backup['git_history']['submodules']:
            verify_full_git_bundle(root, submodule['bundle'], submodule['commit'],
                                   git_root=checked_path(submodule['path'], root))
    freeze = verify_annotation_freeze(root)
    scope = parse(read_bound(readiness['backup_scope'], root))
    # These exact files describe the custody transaction itself and cannot be
    # recursively included in their own inventory. The approved scope names
    # each exception; no historical data, models, human records or evidence
    # directory may be excluded. Control bytes are separately pinned below.
    control_exclusions = [{'root': 'repository', 'path': name} for name in sorted({
        AUTHORITIES[operation], document['approval']['path'], document['readiness']['path'],
        readiness['backup_scope']['path'], readiness['backup']['path'], readiness['restoration']['path'],
        backup['inventory']['path']})]
    if prior is None:
        required = required_backup_entries(preparation, root, scope, control_exclusions=control_exclusions)
    else:
        require(prior.get('retained_backup_scope_sha256') == readiness['backup_scope']['sha256']
                and prior.get('retained_readiness_sha256') == document['readiness']['sha256']
                and prior.get('retained_backup_inventory_sha256') == backup['inventory']['sha256'],
                'Initial complete retained-backup verification is not bound to this worker')
        required = [{'root': 'repository', **FREEZE}]
    validate_backup_inventory(parse(read_bound(backup['inventory'], root)), backup, restoration,
        scope=scope, required_entries=required, control_exclusions=control_exclusions)
    committed = {AUTHORITIES[operation], PREPARATIONS[operation]['path'], BINDING['path'],
                 document['approval']['path'], document['readiness']['path'], document['worker_qualification']['path'],
                 *document['source_sha256']}
    head = verify_repository(root, readiness, committed, document['source_sha256'])
    verify_live_resources(readiness, root)
    for name, expected in document['source_sha256'].items():
        path = checked_path(name, root)
        hash_bound({'path': name, 'sha256': expected, 'bytes': path.stat().st_size}, root)
    bindings = {name: read_bound(value, root) for name, value in preparation['bindings'].items()}
    registry = parse(bindings['complete_model_registry'])
    validate_registry(preparation, registry)
    bridge = validate_historical_bridge(preparation, parse(bindings['final_test_manifest']), parse(bindings['final_test_seal_audit']))
    # D2 uses ten models, but the complete previously selected registry and all
    # five original references remain part of the immutable initial/final proof.
    all_models = preparation if operation == D1 else yaml.safe_load(read_bound(PREPARATIONS[D1], root))
    validate_registry(all_models, registry)
    models = all_models['models']
    if prior is not None:
        require(prior['operation'] == operation and prior['head'] == head
                and prior['authority_sha256'] == hashlib.sha256(raw).hexdigest(), 'Admitted authority/HEAD changed')
        raw_preflight = canonical(prior) + b'\n'
        preflight = {'path': OUTPUTS[operation] + '/preflight.json', 'bytes': len(raw_preflight),
                     'sha256': hashlib.sha256(raw_preflight).hexdigest()}
        same(parse(read_bound(preflight, root)), prior, 'Private parent preflight changed')
        if worker_index is not None:
            models = [worker_model(prior, worker_index)]
    for model in models:
        hash_bound(model['checkpoint'], root)
        for item in model['metadata_bindings']:
            read_bound(item, root)
    if prior is None:
        require(not os.path.lexists(checked_path(OUTPUTS[operation], root)), 'Output exists: no retry, resume or overwrite')
    require(authority_path.read_bytes() == raw, 'Authority changed during admission')
    return {'schema': 'mise.D.worker-admission.annotation-first.v1', 'operation': operation,
            'authority_sha256': hashlib.sha256(raw).hexdigest(), 'scope_sha256': document['scope_sha256'],
            'matrix_sha256': document['matrix_sha256'], 'head': head, 'root': str(root),
            'document': document, 'preparation': preparation, 'annotation_freeze': freeze,
            'historical_bridge': bridge, 'reservation_expires_at_utc': readiness['expires_at_utc'],
            'retained_backup_scope_sha256': readiness['backup_scope']['sha256'],
            'retained_readiness_sha256': document['readiness']['sha256'],
            'retained_backup_inventory_sha256': backup['inventory']['sha256'],
            'admitted_at_utc': datetime.now(timezone.utc).isoformat()}


def authorize_execution(operation, *, root=ROOT):
    """Production admission. No skip flags, supplied booleans or test callbacks."""
    return _admit(operation, root)


def worker_count(operation):
    require(operation in PREPARATIONS, 'Unknown operation')
    return 30 if operation == D1 else 900


def worker_model(permit, worker_index):
    require(type(worker_index) is int and 0 <= worker_index < worker_count(permit['operation']),
            'Unknown worker assignment')
    if permit['operation'] == D1:
        return deepcopy(permit['preparation']['models'][worker_index])
    cell = queue(D2, permit['preparation'])[worker_index]
    family = 'original_nonaugmented' if cell['panel'] == 'original' else 'D2_augmented'
    return deepcopy(next(row for row in permit['preparation']['models']
                         if row['family'] == family and row['fit_seed'] == cell['fit_seed']))


def revalidate_worker(permit, worker_index):
    worker_model(permit, worker_index)
    return _admit(permit['operation'], Path(permit['root']), prior=permit, worker_index=worker_index)


def revalidate_completion(permit):
    return _admit(permit['operation'], Path(permit['root']), prior=permit)


def validate_assignment(permit, index, assignment):
    cells = queue(permit['operation'], permit['preparation'])
    require(type(index) is int and 0 <= index < len(cells), 'Invalid assignment index')
    same(assignment, cells[index], 'Unassigned, reordered or altered worker cell')
    require(digest(cells) == permit['matrix_sha256'], 'Worker matrix binding changed')
    return deepcopy(cells[index])


def launch_guarded_worker(operation):
    """No process starts until all real prerequisites and a qualified adapter pass."""
    permit = authorize_execution(operation)
    path = checked_path(WORKERS[operation], Path(permit['root']))
    read_bound(permit['document']['worker'], Path(permit['root']))
    # The reviewed adapter must repeat this gate in its live parent and each
    # child before scientific imports; the qualification receipt binds that API.
    return subprocess.run([sys.executable, str(path), '--authority-sha256', permit['authority_sha256']],
                          cwd=permit['root'], check=True,
                          env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'MUJOCO_GL': 'osmesa', 'PYTHONHASHSEED': '0'})


def inspect_readiness(operation, *, root=ROOT):
    """Read-only preparation check; no authority use, payloads, Git or science."""
    require(operation in PREPARATIONS, 'Unknown operation')
    preparation = validate_preparation(operation, yaml.safe_load(read_bound(PREPARATIONS[operation], root)))
    registry = parse(read_bound(preparation['bindings']['complete_model_registry'], root))
    validate_registry(preparation, registry)
    blockers = ['SEPARATE_EXPLICIT_OPERATION_APPROVAL_REQUIRED', 'CURRENT_BACKUP_AND_RESTORE_EVIDENCE_REQUIRED',
                'LIVE_PRIVATE_RESEARCH_HEAD_VERIFICATION_REQUIRED', 'CURRENT_RESOURCE_RESERVATION_REQUIRED']
    if not checked_path(WORKERS[operation], root).is_file():
        blockers.append('PRODUCTION_WORKER_ADAPTER_AND_LIFECYCLE_QUALIFICATION_NOT_IMPLEMENTED')
    return {'schema': 'mise.D.execution-readiness-check.v1', 'operation': operation,
            'status': 'PREPARATION_VALID_EXECUTION_DENIED', 'scientific_execution_authorized': False,
            'preparation': PREPARATIONS[operation], 'scope_sha256': digest(preparation['proposed_scope']),
            'matrix_sha256': MATRIX_SHA[operation], 'assignment_count': len(queue(operation, preparation)),
            'selected_model_count': len(preparation['models']), 'annotation_freeze': FREEZE,
            'independent_verification': VERIFICATION, 'blockers': blockers,
            'historical_sources_modified': False, 'checkpoint_payloads_deserialized': False,
            'scientific_workers_launched': 0}
