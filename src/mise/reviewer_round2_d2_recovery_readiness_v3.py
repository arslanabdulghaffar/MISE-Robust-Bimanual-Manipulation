"""Additive, one-attempt D2 recovery admission; historical guards remain unchanged.

The new author completion decision permits only the ungenerated suffix of the
same 900-cell matrix. Retained results stay under their original authority. No
old authority is re-labelled, and this route never invokes legacy admission.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import stat
import types

from . import reviewer_round2_d2_institutional_backup_readiness_v2 as previous

for _name in ('D1', 'D2', 'FITS', 'FAMILIES', 'FACTORS', 'PREPARATIONS', 'FREEZE',
              'VERIFICATION', 'BINDING', 'MATRIX_SHA', 'REVIEW_SHA', 'REGISTRY_SHA',
              'COLLECTION_SHA', 'FINAL_COLLECTION_SHA', 'PACKAGES', 'REPOSITORY',
              'FALSE_PERMISSIONS', 'LIFECYCLE_SOURCE_PINS', 'REUSED_SOURCE_PINS',
              'AMENDMENT', 'OPERATIONAL_APPROVAL', 'AUTHOR_CONFIRMATION',
              'SCOPE_SHA', 'BACKUP_CLASS', 'AdmissionDenied', 'require', 'same',
              'canonical', 'digest', 'parse', 'checked_path', 'validate_descriptor',
              'read_bound', 'hash_bound', 'verify_annotation_freeze',
              'validate_registry', 'validate_historical_bridge', 'verify_live_resources',
              'approval_payload_sha256', 'utc', 'require_d2', 'queue',
              'validate_preparation', 'validate_backup_policy', 'revalidate_backup_policy'):
    globals()[_name] = getattr(previous, _name)

ROOT = Path(__file__).resolve().parents[2]
OLD_ROOT = Path('/root/project/.mise-d2-execution-workspace-v1')
OLD_OUTPUT = OLD_ROOT / 'artifacts/research/reviewer_round2_experiment_d_v1/d2'
OLD_AUTHORITY_SHA = '40bb477a5fb5292cf7ab16d6348c2951046bc049bf4cd7a1eaea41e5ab602c6e'
OLD_HEAD = 'cd3ffd00023a07c95c6deca441c97ec5541356e5'
FIRST, STOP = 30, 900
FIXED_EXPIRY = '2026-11-01T00:00:00Z'
INITIAL_CUTOFF = '2026-10-19T21:35:04.812630+00:00'
OUTPUTS = {D2: 'artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v1'}
AUTHORITIES = {D2: 'eval/research/reviewer_round2_d2_recovery_authority_v3.json'}
WORKERS = {D2: 'scripts/run_reviewer_round2_d2_recovery_v3.py'}
OWN_SOURCE = 'src/mise/reviewer_round2_d2_recovery_readiness_v3.py'
OWN_WORKER = 'src/mise/reviewer_round2_d2_recovery_worker_v3.py'
OWN_TEST = 'tests/test_reviewer_round2_d2_recovery_v3.py'
PLAN_PATH = 'eval/research/reviewer_round2_d2_recovery_plan_v3.json'
READINESS_SCHEMA = 'mise.D2.recovery-readiness.institutional-backup.v3'
READINESS_STATUS = previous.READINESS_STATUS
RECOVERY_REUSED_SOURCE_PINS = {
    previous.OWN_SOURCE: '4a52740a98f5c9c93ca2c4cae6fd58e5ed2567e2603783460a13c5c13ec3721b',
    previous.OWN_WORKER: 'bf2f45af41832c3184bd5b71736163c5b46bfc6a6bb64b7c5f0dcd027d53e596',
    previous.OWN_TEST: '68537583968f507e7acdf1fadffab18ce5c79058c231cf23724f7272ec845fcb',
    previous.WORKERS[D2]: 'd30ba262e24d7ba001420c4614aa6aa984ba8544f8deba111b6b9e4531f6dfa4',
}


def _clone_namespace():
    """Reuse complete original nonbackup checks without mutating imported code."""
    namespace = dict(vars(previous))
    for name, value in vars(previous).items():
        if isinstance(value, types.FunctionType) and value.__module__ == previous.__name__:
            copy = types.FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            copy.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = copy
    return namespace


_BASE = _clone_namespace()
_BASE.update(ROOT=ROOT, OUTPUTS=OUTPUTS, AUTHORITIES=AUTHORITIES, WORKERS=WORKERS,
             OWN_SOURCE=OWN_SOURCE, OWN_WORKER=OWN_WORKER, OWN_TEST=OWN_TEST,
             READINESS_SCHEMA=READINESS_SCHEMA)
_BASE_READINESS = _BASE['validate_readiness']
_BASE_ADMIT = _BASE['_admit']


def validate_authority(operation, document, preparation):
    validate_preparation(operation, preparation)
    fields = {'schema', 'status', 'operation', 'preparation', 'annotation_freeze',
              'independent_verification', 'readiness_binding', 'scope_sha256',
              'matrix_sha256', 'output_root', 'source_sha256', 'worker',
              'worker_qualification', 'approval', 'readiness', 'permissions',
              'backup_policy', 'recovery_plan'}
    require(isinstance(document, dict) and set(document) == fields
            and document['schema'] == 'mise.D2.recovery-authority.institutional-backup.v3'
            and document['status'] == 'APPROVED_SINGLE_RECOVERY_OPERATION_ONLY'
            and document['operation'] == operation, 'Exact separate recovery authority required')
    for key, expected in [('preparation', PREPARATIONS[operation]), ('annotation_freeze', FREEZE),
                          ('independent_verification', VERIFICATION), ('readiness_binding', BINDING)]:
        same(document[key], expected, 'Frozen scientific prerequisite changed')
    require(document['scope_sha256'] == digest(preparation['proposed_scope']) == SCOPE_SHA
            and document['matrix_sha256'] == MATRIX_SHA[D2]
            and document['output_root'] == OUTPUTS[D2], 'Recovery scope/matrix/output changed')
    expected_permissions = {**{name: False for name in FALSE_PERMISSIONS},
                            'D1': False, 'D2': True, 'single_retained_prefix_recovery': True}
    # retry/resume remain false for *this new attempt*. The recovery plan records
    # the expressly approved continuation of the historical stopped operation.
    same(document['permissions'], expected_permissions, 'Unapproved recovery permissions')
    for key in ('worker', 'worker_qualification', 'approval', 'readiness', 'backup_policy', 'recovery_plan'):
        validate_descriptor(document[key])
    require(document['worker']['path'] == WORKERS[D2]
            and document['recovery_plan']['path'] == PLAN_PATH, 'Unreviewed recovery control path')
    sources = document['source_sha256']
    required = {OWN_SOURCE, OWN_WORKER, OWN_TEST, WORKERS[D2], previous.OWN_SOURCE,
                previous.OWN_WORKER, previous.OWN_TEST, previous.WORKERS[D2]}
    require(isinstance(sources, dict) and required <= set(sources), 'Recovery and reused source pins required')
    historical = {row['path']: row['sha256'] for key in ('frozen_source_bindings', 'frozen_asset_bindings')
                  for row in preparation[key]}
    for pins in (historical, LIFECYCLE_SOURCE_PINS, REUSED_SOURCE_PINS, RECOVERY_REUSED_SOURCE_PINS):
        require(all(sources.get(name) == sha for name, sha in pins.items()), 'Historical science/lifecycle changed')
    require(sources[WORKERS[D2]] == document['worker']['sha256'], 'Recovery CLI pin differs')
    for path, sha in sources.items():
        checked_path(path)
        require(isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha), 'Invalid source pin')
    return deepcopy(document)


def validate_approval(approval, document):
    keys = {'schema', 'explicit_completion_approval', 'operation', 'source_text_utf8_exact',
            'source_text_sha256', 'author_identity', 'recorded_at_utc',
            'agent_derived_authority_payload_sha256', 'hash_specific_author_approval',
            'interpretation'}
    require(isinstance(approval, dict) and set(approval) == keys
            and approval['schema'] == 'mise.D2.semantic-completion-approval.v3'
            and approval['explicit_completion_approval'] is True and approval['operation'] == D2
            and approval['source_text_utf8_exact'] == 'i approve complete this'
            and approval['source_text_sha256'] == hashlib.sha256(b'i approve complete this').hexdigest()
            and approval['hash_specific_author_approval'] is False,
            'Genuine semantic completion approval required; no hash-specific approval may be invented')
    require(approval['agent_derived_authority_payload_sha256'] == approval_payload_sha256(document)
            and isinstance(approval['author_identity'], str) and bool(approval['author_identity'].strip())
            and utc(approval['recorded_at_utc']) <= datetime.now(timezone.utc), 'Approval binding/identity/time differs')
    same(approval['interpretation'], {
        'completed_prefix_preserved': 30, 'remaining_original_assignments': 870,
        'prior_incomplete_assignment_index': 30, 'new_single_attempt_only': True,
        'original_expiry_retained': True, 'scientific_effect_analysis_authorized': False,
        'old_authorities_rewritten': False,
    }, 'Completion scope interpretation changed')


def validate_readiness(readiness, document, *, now=None, admitted_at=None):
    result = _BASE_READINESS(readiness, document, now=now, admitted_at=admitted_at)
    require(utc(result['expires_at_utc']) == utc(FIXED_EXPIRY), 'Original hard expiry cannot be extended')
    initial = now or datetime.now(timezone.utc) if admitted_at is None else utc(admitted_at)
    require(initial <= utc(INITIAL_CUTOFF), 'Original initial-admission cutoff exceeded')
    return result


def validate_worker_qualification(receipt, document):
    expected_checks = (
        'complete_unchanged_admission_checks', '15_second_cuda_probe_unchanged',
        'all_30_initial_final_checkpoint_proofs', 'opaque_retained_prefix_verification',
        'exact_suffix_30_through_899', 'no_completed_assignment_reexecution',
        'original_incomplete_claim_preserved', 'no_old_authority_or_guard_changes',
        'genuine_semantic_approval_attribution', 'fresh_parent_pipe_before_model_load',
        'new_namespace_exclusive_claim', 'old_and_new_host_lock', 'timeout_cleanup_and_reap',
        'unchanged_scientific_executor_bytecode', 'fixed_original_expiry',
        'no_retry_within_recovery_attempt', 'mixed_authority_final_accounting',
        'D1_D3_effect_analysis_denied', 'approved_backup_policy_unchanged',
    )
    require(receipt.get('schema') == 'mise.D2.recovery-worker-qualification.v3'
            and receipt.get('status') == 'PASS' and receipt.get('operation') == D2
            and receipt.get('worker_sha256') == document['worker']['sha256']
            and receipt.get('worker_module_sha256') == document['source_sha256'][OWN_WORKER]
            and receipt.get('guard_source_sha256') == document['source_sha256'][OWN_SOURCE]
            and receipt.get('test_source_sha256') == document['source_sha256'][OWN_TEST]
            and receipt.get('matrix_sha256') == MATRIX_SHA[D2], 'Recovery qualification not bound')
    same(receipt.get('checks'), {key: True for key in expected_checks}, 'Recovery qualification incomplete')
    require(receipt.get('real_model_or_episode_test_performed') is False
            and receipt.get('qualification_basis') == 'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS',
            'No scientific qualification reruns permitted')


def validate_recovery_plan(plan):
    fields = {'schema', 'status', 'operation', 'prior_authority_sha256', 'prior_head',
              'scope_sha256', 'matrix_sha256', 'completed_prefix_count', 'remaining_start',
              'remaining_stop_exclusive', 'total_assignments', 'prefix_last_event_sha256',
              'retained_attempt_manifest', 'prefix_verification', 'original_authority',
              'original_preflight', 'original_run_started', 'prior_supervisor_exit',
              'expires_at_utc', 'initial_admission_deadline_utc', 'recovery_semantics'}
    require(isinstance(plan, dict) and set(plan) == fields
            and plan['schema'] == 'mise.D2.retained-prefix-recovery-plan.v3'
            and plan['status'] == 'ONE_NEW_ATTEMPT_FOR_UNGENERATED_ORIGINAL_SUFFIX'
            and plan['operation'] == D2 and plan['prior_authority_sha256'] == OLD_AUTHORITY_SHA
            and plan['prior_head'] == OLD_HEAD and plan['scope_sha256'] == SCOPE_SHA
            and plan['matrix_sha256'] == MATRIX_SHA[D2]
            and type(plan['completed_prefix_count']) is int and plan['completed_prefix_count'] == FIRST
            and type(plan['remaining_start']) is int and plan['remaining_start'] == FIRST
            and type(plan['remaining_stop_exclusive']) is int and plan['remaining_stop_exclusive'] == STOP
            and type(plan['total_assignments']) is int and plan['total_assignments'] == STOP,
            'Recovery cannot alter the registered population or retained prefix')
    require(re.fullmatch('[0-9a-f]{64}', plan['prefix_last_event_sha256']) is not None
            and utc(plan['expires_at_utc']) == utc(FIXED_EXPIRY)
            and utc(plan['initial_admission_deadline_utc']) == utc(INITIAL_CUTOFF), 'Recovery seal/window changed')
    for key in ('retained_attempt_manifest', 'prefix_verification', 'original_authority',
                'original_preflight', 'original_run_started', 'prior_supervisor_exit'):
        validate_descriptor(plan[key])
    same(plan['recovery_semantics'], {
        'historical_run_resumed_in_place': False, 'historical_outputs_modified': False,
        'completed_scientific_episodes_repeated': False,
        'interrupted_admission_repeated_for_original_index': 30,
        'historical_no_retry_guard_changed': False,
        'new_author_decision_permits_single_recovery_attempt': True,
        'further_retries_or_resume_authorized': False, 'D2_D3_effect_analysis_authorized': False,
    }, 'Recovery semantics or scientific exclusions changed')
    return deepcopy(plan)


def _old_read(relative, entries, *, metadata=True):
    require(relative in entries, 'Retained artifact absent from original manifest')
    row = entries[relative]
    path = checked_path(relative, OLD_OUTPUT)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == os.getuid() and info.st_nlink == 1, 'Unsafe original artifact')
    # Legacy descriptor validator forbids zero bytes; logs legitimately may be empty.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o600
                and before.st_uid == os.getuid() and before.st_nlink == 1,
                'Opened original artifact has unsafe permissions or identity')
        raw = stream.read()
        after = os.fstat(stream.fileno())
    fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                              s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    require(fingerprint(info) == fingerprint(before) == fingerprint(after) == fingerprint(path.lstat())
            and len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'],
            'Original retained artifact changed')
    if metadata:
        require(not relative.endswith('/result.json') and not relative.endswith('.log'),
                'Scientific outcomes and logs may only be hashed')
        return parse(raw)
    return row


def verify_recovery_inputs(document, root):
    plan = validate_recovery_plan(parse(read_bound(document['recovery_plan'], root)))
    manifest = parse(read_bound(plan['retained_attempt_manifest'], root))
    require(manifest.get('schema') == 'mise.D2.retained-attempt-manifest.v1'
            and manifest.get('source_root') == str(OLD_OUTPUT), 'Exact preserved original attempt required')
    rows = manifest['entries']
    require(isinstance(rows, list) and all(set(r) == {'path', 'bytes', 'sha256'} for r in rows),
            'Exact retained artifact inventory required')
    entries = {r['path']: r for r in rows}
    require(len(entries) == len(rows), 'Duplicate retained artifact path')
    actual, actual_dirs = set(), set()
    for base, dirs, files in os.walk(OLD_OUTPUT, followlinks=False):
        path = Path(base)
        actual_dirs.add(str(path.relative_to(OLD_OUTPUT)))
        require(not path.is_symlink() and stat.S_IMODE(path.lstat().st_mode) == 0o700
                and path.lstat().st_uid == os.getuid(), 'Original output directory permissions changed')
        for name in dirs:
            require(not (path / name).is_symlink(), 'Original output directory is symlink')
        actual.update(str((path / name).relative_to(OLD_OUTPUT)) for name in files)
    expected_dirs = {str(p) for name in entries for p in Path(name).parents}
    require(actual == set(entries) and actual_dirs == expected_dirs,
            'Original output gained/lost an artifact or directory')
    for row in rows:
        require(type(row['bytes']) is int and row['bytes'] >= 0
                and isinstance(row['sha256'], str) and re.fullmatch('[0-9a-f]{64}', row['sha256']),
                'Invalid retained file descriptor')
        _old_read(row['path'], entries, metadata=False)
    proof = parse(read_bound(plan['prefix_verification'], root))
    require(proof.get('status') == 'PASS_METADATA_AND_OPAQUE_HASH_INTEGRITY_PREFIX_30'
            and proof.get('completed_prefix_workers') == FIRST
            and proof.get('scientific_results_or_logs_decoded') is False
            and proof.get('scientific_inference_episodes_effect_analysis_invoked') is False,
            'Independent prefix verification required')
    authority = parse(read_bound(plan['original_authority'], root))
    require(plan['original_authority']['sha256'] == OLD_AUTHORITY_SHA
            and authority['scope_sha256'] == SCOPE_SHA and authority['matrix_sha256'] == MATRIX_SHA[D2],
            'Original authority changed')
    preflight = parse(read_bound(plan['original_preflight'], root))
    start = parse(read_bound(plan['original_run_started'], root))
    terminal = parse(read_bound(plan['prior_supervisor_exit'], root))
    same(preflight, _old_read('preflight.json', entries), 'Original preflight copy differs')
    same(start, _old_read('run-started.json', entries), 'Original run-started copy differs')
    require(preflight['authority_sha256'] == OLD_AUTHORITY_SHA and preflight['head'] == OLD_HEAD
            and preflight['matrix_sha256'] == MATRIX_SHA[D2] and preflight['scope_sha256'] == SCOPE_SHA
            and preflight['root'] == str(OLD_ROOT) and preflight['document'] == authority
            and start['parent_pid'] == terminal['parent_pid'] and start['authority_sha256'] == OLD_AUTHORITY_SHA
            and start['matrix_sha256'] == MATRIX_SHA[D2] and start['workers'] == STOP
            and start['preflight_sha256'] == entries['preflight.json']['sha256'], 'Historical parent/permit changed')
    require(terminal['status'] == 'STOPPED_PRESERVE_EVIDENCE_NO_RETRY'
            and terminal['parent_reaped'] is True and terminal['remaining_owned_processes'] == []
            and terminal['parent_exit_code'] != 0 and terminal['production_completed_marker_present'] is False
            and terminal['production_stopped_marker_present'] is False, 'Original execution is not confirmed terminal')
    for item in terminal['tracked_process_identities']:
        path = Path('/proc') / str(item['pid']) / 'stat'
        try:
            raw = path.read_text()
        except (FileNotFoundError, ProcessLookupError):
            continue
        require(int(raw[raw.rfind(')') + 2:].split()[19]) != item['start_ticks'], 'Historical process remains live')
    cells = queue(D2, preflight['preparation'])
    previous_hash = None
    for index in range(FIRST):
        base = f'worker_{index:06d}/'
        event = _old_read(f'events/{index:06d}.json', entries)
        parent = _old_read(base + 'parent_exit.json', entries)
        model = previous.worker_model(preflight, index)
        expected = {'operation': D2, 'worker_index': index, 'authority_sha256': OLD_AUTHORITY_SHA,
                    'matrix_sha256': MATRIX_SHA[D2], 'model_id': model['model_id'],
                    'checkpoint_sha256': model['checkpoint']['sha256'],
                    'checkpoint_path': model['checkpoint']['path'], **cells[index]}
        require(event['worker_index'] == index and event['previous_sha256'] == previous_hash
                and event['parent_exit'] == {'filename': 'parent_exit.json',
                    **{k: entries[base + 'parent_exit.json'][k] for k in ('bytes', 'sha256')}},
                'Retained prefix event chain changed')
        require(parent['identity'] == expected and parent['status'] == 'GENERATED'
                and parent['exit_code'] == 0 and parent['worker_reaped'] is True
                and parent['timed_out'] is False and parent['cleanup_errors'] == []
                and parent['completion_verified'] is True and parent['error_class'] is None
                and parent['no_retry'] is True, 'Retained prefix lacks complete reaped provenance')
        for name in ('claim.json', 'started.json', 'completion.json', 'result.json'):
            require(parent['verified'][name] == entries[base + name]['sha256'], 'Original result hash proof changed')
        claim = _old_read(base + 'claim.json', entries)
        begun = _old_read(base + 'started.json', entries)
        complete = _old_read(base + 'completion.json', entries)
        for item in (claim, begun, complete):
            same(item['identity'], expected, 'Retained worker identity changed')
        require(claim['parent_pid'] == start['parent_pid'] and claim['no_retry'] is True
                and begun['parent_pid'] == start['parent_pid'] and begun['pid'] == parent['worker_pid']
                and complete['status'] == 'COMPLETE' and complete['episode_count'] == 1
                and complete['cleanup'] == 'CLOSED_ON_NORMAL_RETURN'
                and complete['result'] == {'filename': 'result.json',
                    **{k: entries[base + 'result.json'][k] for k in ('bytes', 'sha256')}},
                'Retained worker completion differs')
        for name in ('stdout.log', 'stderr.log'):
            same(parent['logs'][name], {k: entries[base + name][k] for k in ('bytes', 'sha256')},
                 'Retained raw-log hash differs')
        previous_hash = entries[f'events/{index:06d}.json']['sha256']
    require(previous_hash == plan['prefix_last_event_sha256'], 'Retained prefix terminal digest differs')
    complete_names = {'claim.json', 'started.json', 'completion.json', 'result.json',
                      'parent_exit.json', 'stdout.log', 'stderr.log'}
    expected_names = {'preflight.json', 'run-started.json'}
    expected_names |= {f'events/{i:06d}.json' for i in range(FIRST)}
    expected_names |= {f'worker_{i:06d}/{n}' for i in range(FIRST) for n in complete_names}
    expected_names |= {f'worker_{FIRST:06d}/{n}' for n in ('claim.json', 'stdout.log', 'stderr.log')}
    require(set(entries) == expected_names, 'Unexpected partial attempt or completed observation')
    partial = _old_read(f'worker_{FIRST:06d}/claim.json', entries)
    model = previous.worker_model(preflight, FIRST)
    partial_identity = {'operation': D2, 'worker_index': FIRST, 'authority_sha256': OLD_AUTHORITY_SHA,
                        'matrix_sha256': MATRIX_SHA[D2], 'model_id': model['model_id'],
                        'checkpoint_sha256': model['checkpoint']['sha256'],
                        'checkpoint_path': model['checkpoint']['path'], **cells[FIRST]}
    require(partial['identity'] == partial_identity
            and partial['parent_pid'] == start['parent_pid'] and partial['no_retry'] is True
            and all(entries[f'worker_{FIRST:06d}/{n}']['bytes'] == 0 for n in ('stdout.log', 'stderr.log')),
            'Interrupted assignment evidence differs')
    return {'plan_sha256': document['recovery_plan']['sha256'], 'completed_prefix_count': FIRST,
            'remaining_count': STOP - FIRST, 'prefix_last_event_sha256': previous_hash,
            'prior_authority_sha256': OLD_AUTHORITY_SHA, 'retained_manifest': plan['retained_attempt_manifest']}


def verify_repository(root, readiness, committed_paths, source_paths):
    return previous.verify_repository(root, readiness, set(committed_paths) | {PLAN_PATH}, source_paths)


def worker_count(operation):
    require_d2(operation)
    return STOP


def worker_model(permit, index):
    require(type(index) is int and FIRST <= index < STOP, 'Completed or unassigned original index cannot execute')
    return previous.worker_model(permit, index)


def _admit(operation, root, *, prior=None, worker_index=None):
    require_d2(operation)
    raw = read_bound({'path': AUTHORITIES[D2],
        'bytes': checked_path(AUTHORITIES[D2], root).stat().st_size,
        'sha256': hashlib.sha256(checked_path(AUTHORITIES[D2], root).read_bytes()).hexdigest()}, root)
    document = parse(raw)
    recovery = verify_recovery_inputs(document, root)
    if worker_index is not None:
        worker_model({'operation': operation, 'preparation': prior['preparation']}, worker_index)
    if prior is not None:
        same(prior['recovery'], recovery, 'Admitted retained prefix changed')
    permit = _BASE_ADMIT(operation, root, prior=prior, worker_index=worker_index)
    same(recovery, verify_recovery_inputs(permit['document'], root), 'Recovery evidence changed during admission')
    permit['schema'] = 'mise.D2.recovery-admission.institutional-backup.v3'
    permit['recovery'] = recovery
    return permit


def authorize_execution(operation, *, root=ROOT):
    return _admit(operation, Path(root))


def revalidate_worker(permit, worker_index):
    worker_model(permit, worker_index)
    return _admit(permit['operation'], Path(permit['root']), prior=permit, worker_index=worker_index)


def revalidate_completion(permit):
    return _admit(permit['operation'], Path(permit['root']), prior=permit)


_BASE.update(validate_authority=validate_authority, validate_approval=validate_approval,
             validate_readiness=validate_readiness, validate_worker_qualification=validate_worker_qualification,
             verify_repository=verify_repository, worker_model=worker_model)
