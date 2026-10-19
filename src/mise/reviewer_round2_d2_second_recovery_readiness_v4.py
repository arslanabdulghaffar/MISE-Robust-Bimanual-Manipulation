"""Additive, one-attempt second D2 recovery admission; historical guards remain unchanged.

The new author completion decision permits only the ungenerated suffix of the
same 900-cell matrix, retaining both historical execution segments. Retained results stay under their original authority. No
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
from . import reviewer_round2_d2_recovery_readiness_v3 as prior_recovery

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
OLD_ROOT = Path('/root/project/.mise-d2-recovery-workspace-v1')
OLD_OUTPUT = OLD_ROOT / 'artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v1'
OLD_AUTHORITY_SHA = '38df14c3f1e4a9d09b5669716e19b71381fca755044ab86ed220866ce647f352'
OLD_HEAD = '7cb3b33cc58dfc5698fe1d8824f7793e73b22108'
FIRST, STOP = 641, 900
PRIOR_START = 30
FIXED_EXPIRY = '2026-11-01T00:00:00Z'
INITIAL_CUTOFF = '2026-10-19T21:35:04.812630+00:00'
OUTPUTS = {D2: 'artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v2'}
AUTHORITIES = {D2: 'eval/research/reviewer_round2_d2_second_recovery_authority_v4.json'}
WORKERS = {D2: 'scripts/run_reviewer_round2_d2_second_recovery_v4.py'}
OWN_SOURCE = 'src/mise/reviewer_round2_d2_second_recovery_readiness_v4.py'
OWN_WORKER = 'src/mise/reviewer_round2_d2_second_recovery_worker_v4.py'
OWN_TEST = 'tests/test_reviewer_round2_d2_second_recovery_v4.py'
PLAN_PATH = 'eval/research/reviewer_round2_d2_second_recovery_plan_v4.json'
READINESS_SCHEMA = 'mise.D2.recovery-readiness.institutional-backup.v4'
READINESS_STATUS = previous.READINESS_STATUS
RECOVERY_REUSED_SOURCE_PINS = {
    'src/mise/reviewer_round2_d2_recovery_readiness_v3.py': 'bacc3e846f25de7695ae6d662e5a482f3e4c740e9dba7bfb524215cd2ea7970b',
    'src/mise/reviewer_round2_d2_recovery_worker_v3.py': 'bf119e6d3cbc102b88e700875459a3545535c0c1713fb134d3182293f3c05762',
    'scripts/run_reviewer_round2_d2_recovery_v3.py': 'd0f3e3b5662339333990a895c73dc61b27cf7bfdfe189d14ed888a2696ba726d',
    'tests/test_reviewer_round2_d2_recovery_v3.py': '5b6afaac6b80a410637c841f6e50c6583170dee45ad1ba95e3a9bf5614ecb96e',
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
            and document['schema'] == 'mise.D2.recovery-authority.institutional-backup.v4'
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
            and approval['schema'] == 'mise.D2.semantic-completion-approval.v4'
            and approval['explicit_completion_approval'] is True and approval['operation'] == D2
            and approval['source_text_utf8_exact'] == 'Complete this'
            and approval['source_text_sha256'] == hashlib.sha256(b'Complete this').hexdigest()
            and approval['hash_specific_author_approval'] is False,
            'Genuine semantic completion approval required; no hash-specific approval may be invented')
    require(approval['agent_derived_authority_payload_sha256'] == approval_payload_sha256(document)
            and isinstance(approval['author_identity'], str) and bool(approval['author_identity'].strip())
            and utc(approval['recorded_at_utc']) <= datetime.now(timezone.utc), 'Approval binding/identity/time differs')
    same(approval['interpretation'], {
        'completed_prefix_preserved': 641, 'remaining_original_assignments': 259,
        'next_original_assignment_index': 641, 'retained_segments_count': 2,
        'new_single_attempt_only': True,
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
        'all_30_initial_final_checkpoint_proofs', 'opaque_two_segment_retained_prefix_verification',
        'exact_suffix_641_through_899', 'no_completed_assignment_reexecution',
        'prior_stop_and_unclaimed_641_preserved', 'no_old_authority_or_guard_changes',
        'genuine_semantic_approval_attribution', 'fresh_parent_pipe_before_model_load',
        'new_namespace_exclusive_claim', 'three_workspace_host_locks', 'timeout_cleanup_and_reap',
        'unchanged_scientific_executor_bytecode', 'fixed_original_expiry',
        'no_retry_within_recovery_attempt', 'mixed_authority_final_accounting',
        'D1_D3_effect_analysis_denied', 'approved_backup_policy_unchanged', 'unchanged_log_stability_guard_with_failure_diagnostics',
    )
    require(receipt.get('schema') == 'mise.D2.recovery-worker-qualification.v4'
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
              'original_preflight', 'original_run_started', 'original_run_stopped', 'prior_supervisor_exit', 'prior_parent_spawned',
              'expires_at_utc', 'initial_admission_deadline_utc', 'recovery_semantics'}
    require(isinstance(plan, dict) and set(plan) == fields
            and plan['schema'] == 'mise.D2.retained-prefix-recovery-plan.v4'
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
                'original_preflight', 'original_run_started', 'original_run_stopped', 'prior_supervisor_exit', 'prior_parent_spawned'):
        validate_descriptor(plan[key])
    same(plan['recovery_semantics'], {
        'historical_run_resumed_in_place': False, 'historical_outputs_modified': False,
        'completed_scientific_episodes_repeated': False,
        'initial_attempt_retained_count': 30, 'previous_recovery_retained_count': 611,
        'next_original_index_never_claimed_in_prior_attempt': 641,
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
    authority = parse(read_bound(plan['original_authority'], root))
    require(plan['original_authority']['sha256'] == OLD_AUTHORITY_SHA
            and authority['scope_sha256'] == SCOPE_SHA and authority['matrix_sha256'] == MATRIX_SHA[D2],
            'Prior recovery authority changed')
    # The frozen v3 prefix verifier independently revalidates original N2's30
    # successes, failed-admission evidence, historical authority and exact bytes.
    initial = prior_recovery.verify_recovery_inputs(authority, root)
    require(initial['completed_prefix_count'] == PRIOR_START
            and initial['remaining_count'] == STOP - PRIOR_START, 'Original30 prefix differs')
    manifest = parse(read_bound(plan['retained_attempt_manifest'], root))
    require(manifest.get('schema') == 'mise.D2.first-recovery-retained-attempt-manifest.v1'
            and manifest.get('source_root') == str(OLD_OUTPUT), 'Exact retained first-recovery attempt required')
    rows = manifest['entries']
    require(isinstance(rows, list) and all(set(r) == {'path', 'bytes', 'sha256'} for r in rows),
            'Exact retained first-recovery inventory required')
    entries = {r['path']: r for r in rows}
    require(len(entries) == len(rows), 'Duplicate retained first-recovery artifact path')
    actual, actual_dirs = set(), set()
    for base, dirs, files in os.walk(OLD_OUTPUT, followlinks=False):
        path = Path(base)
        actual_dirs.add(str(path.relative_to(OLD_OUTPUT)))
        require(not path.is_symlink() and stat.S_IMODE(path.lstat().st_mode) == 0o700
                and path.lstat().st_uid == os.getuid(), 'Prior recovery output directory changed')
        for name in dirs:
            require(not (path / name).is_symlink(), 'Prior recovery directory is symlink')
        actual.update(str((path / name).relative_to(OLD_OUTPUT)) for name in files)
    expected_dirs = {str(p) for name in entries for p in Path(name).parents}
    require(actual == set(entries) and actual_dirs == expected_dirs,
            'Prior recovery output gained/lost an artifact or directory')
    for row in rows:
        require(type(row['bytes']) is int and row['bytes'] >= 0
                and isinstance(row['sha256'], str) and re.fullmatch('[0-9a-f]{64}', row['sha256']),
                'Invalid retained artifact descriptor')
        _old_read(row['path'], entries, metadata=False)
    proof = parse(read_bound(plan['prefix_verification'], root))
    require(proof.get('schema') == 'mise.D2.second-interruption-independent-prefix-audit.v1'
            and proof.get('status') == 'PASS_ALL_641_COMPLETED_ASSIGNMENTS_RETAINABLE'
            and proof.get('completed_workers') == FIRST
            and proof.get('all_641_honestly_retainable') is True and proof.get('mismatch_count') == 0
            and proof.get('scientific_results_logs_annotations_or_model_payloads_decoded') is False
            and proof.get('scientific_calls_tests_or_production_verifier_reruns') is False
            and proof.get('worker_audit_pass_count') == FIRST
            and proof.get('original_completed_workers') == PRIOR_START
            and proof.get('recovery_completed_workers') == FIRST - PRIOR_START
            and proof.get('remaining_original_assignments') == STOP - FIRST,
            'Independent complete641 prefix audit required')
    preflight = parse(read_bound(plan['original_preflight'], root))
    start = parse(read_bound(plan['original_run_started'], root))
    stopped = parse(read_bound(plan['original_run_stopped'], root))
    terminal = parse(read_bound(plan['prior_supervisor_exit'], root))
    spawned = parse(read_bound(plan['prior_parent_spawned'], root))
    parent_identity = spawned['parent_identity']
    require(type(parent_identity.get('pid')) is int and parent_identity['pid'] == terminal['parent_pid']
            and type(parent_identity.get('start_ticks')) is int and parent_identity['start_ticks'] > 0,
            'Bound prior recovery parent process identity required')
    try:
        process_stat = (Path('/proc') / str(parent_identity['pid']) / 'stat').read_text()
    except (FileNotFoundError, ProcessLookupError):
        process_stat = None
    if process_stat is not None:
        require(int(process_stat[process_stat.rfind(')') + 2:].split()[19]) != parent_identity['start_ticks'],
                'Prior recovery parent process remains live')
    same(preflight, _old_read('preflight.json', entries), 'Prior recovery preflight copy differs')
    same(start, _old_read('run-started.json', entries), 'Prior recovery start copy differs')
    same(stopped, _old_read('run-stopped.json', entries), 'Prior recovery stop copy differs')
    require(preflight['authority_sha256'] == OLD_AUTHORITY_SHA and preflight['head'] == OLD_HEAD
            and preflight['matrix_sha256'] == MATRIX_SHA[D2] and preflight['scope_sha256'] == SCOPE_SHA
            and preflight['root'] == str(OLD_ROOT) and preflight['document'] == authority
            and preflight['recovery'] == initial
            and start['parent_pid'] == terminal['parent_pid'] and start['authority_sha256'] == OLD_AUTHORITY_SHA
            and start['matrix_sha256'] == MATRIX_SHA[D2] and start['workers'] == STOP
            and start['retained_workers'] == PRIOR_START and start['new_workers'] == STOP - PRIOR_START
            and start['historical_authority_sha256'] == initial['prior_authority_sha256']
            and start['retained_prefix_last_event_sha256'] == initial['prefix_last_event_sha256']
            and start['preflight_sha256'] == entries['preflight.json']['sha256'],
            'Prior recovery parent/permit/source identity differs')
    require(terminal['status'] == 'STOPPED_PRESERVE_EVIDENCE_NO_AUTOMATIC_RETRY'
            and terminal['parent_reaped'] is True and terminal['remaining_owned_processes'] == []
            and terminal['parent_exit_code'] == 1 and terminal['completion_marker_present'] is False
            and terminal['errors'] == [] and terminal['no_automatic_retry'] is True,
            'Prior recovery not confirmed terminal and reaped')
    require(stopped['status'] == 'STOPPED_REQUIRES_AUTHOR_REVIEW'
            and stopped['completed_workers'] == FIRST and stopped['retained_workers'] == PRIOR_START
            and stopped['new_completed_workers'] == FIRST - PRIOR_START
            and stopped['last_event_sha256'] == plan['prefix_last_event_sha256']
            and stopped['error_class'] == 'PermissionError'
            and stopped['no_retry_or_resume_within_recovery_attempt'] is True,
            'Prior recovery terminal accounting differs')
    cells = queue(D2, preflight['preparation'])
    previous_hash = initial['prefix_last_event_sha256']
    for index in range(PRIOR_START, FIRST):
        base = f'worker_{index:06d}/'
        event = _old_read(f'events/{index:06d}.json', entries)
        parent = _old_read(base + 'parent_exit.json', entries)
        model = prior_recovery.worker_model(preflight, index)
        expected = {'operation': D2, 'worker_index': index, 'authority_sha256': OLD_AUTHORITY_SHA,
                    'matrix_sha256': MATRIX_SHA[D2], 'model_id': model['model_id'],
                    'checkpoint_sha256': model['checkpoint']['sha256'],
                    'checkpoint_path': model['checkpoint']['path'], **cells[index]}
        require(event['worker_index'] == index and event['previous_sha256'] == previous_hash
                and event['parent_exit'] == {'filename': 'parent_exit.json',
                    **{k: entries[base + 'parent_exit.json'][k] for k in ('bytes', 'sha256')}},
                'Prior recovery event chain changed')
        require(parent['identity'] == expected and parent['status'] == 'GENERATED'
                and parent['exit_code'] == 0 and parent['worker_reaped'] is True
                and parent['timed_out'] is False and parent['cleanup_errors'] == []
                and parent['completion_verified'] is True and parent['error_class'] is None
                and parent['no_retry'] is True, 'Prior recovery predecessor not fully completed/reaped')
        for name in ('claim.json', 'started.json', 'completion.json', 'result.json'):
            require(parent['verified'][name] == entries[base + name]['sha256'],
                    'Prior recovery completed artifact hash changed')
        claim = _old_read(base + 'claim.json', entries)
        begun = _old_read(base + 'started.json', entries)
        complete = _old_read(base + 'completion.json', entries)
        for item in (claim, begun, complete):
            same(item['identity'], expected, 'Prior recovery completed identity changed')
        require(claim['parent_pid'] == start['parent_pid'] and claim['no_retry'] is True
                and begun['parent_pid'] == start['parent_pid'] and begun['pid'] == parent['worker_pid']
                and complete['status'] == 'COMPLETE' and complete['episode_count'] == 1
                and complete['cleanup'] == 'CLOSED_ON_NORMAL_RETURN'
                and complete['result'] == {'filename': 'result.json',
                    **{k: entries[base + 'result.json'][k] for k in ('bytes', 'sha256')}},
                'Prior recovery completion accounting changed')
        for name in ('stdout.log', 'stderr.log'):
            same(parent['logs'][name], {k: entries[base + name][k] for k in ('bytes', 'sha256')},
                 'Prior recovery raw-log hash changed')
        previous_hash = entries[f'events/{index:06d}.json']['sha256']
    require(previous_hash == plan['prefix_last_event_sha256'], 'Prior recovery prefix terminal digest differs')
    complete_names = {'claim.json', 'started.json', 'completion.json', 'result.json',
                      'parent_exit.json', 'stdout.log', 'stderr.log'}
    expected_names = {'preflight.json', 'run-started.json', 'run-stopped.json'}
    expected_names |= {f'events/{i:06d}.json' for i in range(PRIOR_START, FIRST)}
    expected_names |= {f'worker_{i:06d}/{n}' for i in range(PRIOR_START, FIRST) for n in complete_names}
    require(set(entries) == expected_names and len(entries) == 4891,
            'Unexpected predecessor artifact or claim for next original641')
    return {'plan_sha256': document['recovery_plan']['sha256'], 'completed_prefix_count': FIRST,
            'remaining_count': STOP - FIRST, 'prefix_last_event_sha256': previous_hash,
            'prior_authority_sha256': OLD_AUTHORITY_SHA, 'retained_manifest': plan['retained_attempt_manifest'],
            'initial_attempt': initial,
            'retained_segments': [
                {'start': 0, 'stop_exclusive': PRIOR_START, 'count': PRIOR_START,
                 'authority_sha256': initial['prior_authority_sha256'],
                 'last_event_sha256': initial['prefix_last_event_sha256']},
                {'start': PRIOR_START, 'stop_exclusive': FIRST, 'count': FIRST - PRIOR_START,
                 'authority_sha256': OLD_AUTHORITY_SHA, 'last_event_sha256': previous_hash},
            ]}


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
    permit['schema'] = 'mise.D2.recovery-admission.institutional-backup.v4'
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
