"""D1-only institutional-backup admission; no import-time I/O or science.

The approved operational amendment changes only the backup evidence class.
A distinct scientific authority and exact author approval remain mandatory.
The immutable v1 admission path, including D2 backup/restore policy, is untouched.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

import yaml

from . import reviewer_round2_d_execution_readiness_v1 as frozen

ROOT = Path(__file__).resolve().parents[2]
D1, D2 = frozen.D1, frozen.D2
FITS, FAMILIES, FACTORS = frozen.FITS, frozen.FAMILIES, frozen.FACTORS
PREPARATIONS, FREEZE = frozen.PREPARATIONS, frozen.FREEZE
VERIFICATION, BINDING = frozen.VERIFICATION, frozen.BINDING
MATRIX_SHA = frozen.MATRIX_SHA
# Same output and host lock preserve mutual no-retry protection with v1.
OUTPUTS = {D1: frozen.OUTPUTS[D1]}
AUTHORITIES = {D1: 'eval/research/reviewer_round2_d1_execution_authority_institutional_backup_v2.json'}
WORKERS = {D1: 'scripts/run_reviewer_round2_d1_institutional_backup_v2.py'}
OWN_SOURCE = 'src/mise/reviewer_round2_d1_institutional_backup_readiness_v2.py'
OWN_WORKER = 'src/mise/reviewer_round2_d1_worker_institutional_backup_v2.py'
OWN_TEST = 'tests/test_reviewer_round2_d1_institutional_backup_v2.py'
REVIEW_SHA, REGISTRY_SHA = frozen.REVIEW_SHA, frozen.REGISTRY_SHA
COLLECTION_SHA, FINAL_COLLECTION_SHA = frozen.COLLECTION_SHA, frozen.FINAL_COLLECTION_SHA
PACKAGES, REPOSITORY = frozen.PACKAGES, frozen.REPOSITORY
FALSE_PERMISSIONS = frozen.FALSE_PERMISSIONS
LIFECYCLE_SOURCE_PINS = frozen.LIFECYCLE_SOURCE_PINS
REUSED_SOURCE_PINS = {
    frozen.OWN_SOURCE: 'cca619506698cee38e7253e4ba7a5c902c7833d81781f9310a1bb86a8c3b99a4',
    frozen.OWN_WORKER: 'de7d16f28643b3dead1de74cb05f6b89c698b2e759212b42801dbb200575ffa3',
    frozen.OWN_TEST: '848bb299699f46057da60b13cde7cd69386b4da19ffc79762fbbeca26b582a6c',
    frozen.WORKERS[D1]: 'e8ff3eb77b47797fe3fd6d170ef077f6bc2a9a11f3ffd4c20055d4f7c4a002d1',
    frozen.WORKERS[D2]: '502494e49dd39ab5e2237a5f595d9a1fab53643c3a5ae0e7cd4a803e0f1f7cf3',
}
AMENDMENT = {
    'path': 'artifacts/research/reviewer_round2_d1_final_readiness_v2/institutional_backup_amendment_draft.json',
    'bytes': 20565, 'sha256': '48578ff0d488731f7d30c7e6aae9ac738fad7b3485797f409db8099a01427925',
}
OPERATIONAL_APPROVAL = {
    'path': 'artifacts/research/reviewer_round2_d1_backup_amendment_implementation_v1/author_operational_approvals.json',
    'bytes': 1505, 'sha256': 'a12dd652eeb486f057a2a5158f287b3779bdfa03b708c1140c39e4cc3c7cb7b0',
}
AUTHOR_CONFIRMATION = {
    'path': 'artifacts/research/reviewer_round2_d1_final_readiness_v2/institutional_backup_author_confirmation.json',
    'bytes': 1648, 'sha256': 'fedc5922b02012fb5ef6df7da8f44c06309e7c66b1b3cb4e9f226a1acdb66bf9',
}
SCOPE_SHA = '60320f87d3a1db91a0317aac08b0ea5c3ff9e59a44cff3ffc19f9e6fb388d6c9'
BACKUP_CLASS = 'AUTHOR_CONFIRMED_INSTITUTIONAL_BACKUP'
READINESS_SCHEMA = 'mise.D1.operation-readiness.institutional-backup.v2'
READINESS_STATUS = 'NONBACKUP_VERIFIED_BACKUP_AUTHOR_CONFIRMED'

AdmissionDenied = frozen.AdmissionDenied
require, same = frozen.require, frozen.same
canonical, digest, parse = frozen.canonical, frozen.digest, frozen.parse
checked_path, validate_descriptor = frozen.checked_path, frozen.validate_descriptor
read_bound, hash_bound = frozen.read_bound, frozen.hash_bound
verify_annotation_freeze = frozen.verify_annotation_freeze
validate_registry, validate_historical_bridge = frozen.validate_registry, frozen.validate_historical_bridge
verify_repository, verify_live_resources = frozen.verify_repository, frozen.verify_live_resources
approval_payload_sha256, utc = frozen.approval_payload_sha256, frozen.utc


def require_d1(operation):
    require(operation == D1, 'Institutional backup alternative is D1 only; D2 retains its unchanged policy')


def queue(operation, preparation):
    require_d1(operation)
    return frozen.queue(operation, preparation)


def validate_preparation(operation, preparation):
    require_d1(operation)
    return frozen.validate_preparation(operation, preparation)


def backup_policy_template():
    """Exact approved evidence class; this document cannot authorize science.

No snapshot or optional scoped evidence has been supplied. Such evidence would
need a separately reviewed schema extension rather than an inflated PASS label.
"""
    return {
        'schema': 'mise.D1.backup-policy.institutional-author-confirmation.v2',
        'status': 'APPROVED_OPERATIONAL_ALTERNATIVE_ONLY', 'operation': D1,
        'scope_sha256': SCOPE_SHA, 'matrix_sha256': MATRIX_SHA[D1],
        'backup_evidence_class': BACKUP_CLASS,
        'approved_amendment_descriptor': deepcopy(AMENDMENT),
        'explicit_residual_risk_acceptance_record': deepcopy(OPERATIONAL_APPROVAL),
        'author_confirmation': deepcopy(AUTHOR_CONFIRMATION),
        'backup_arrangement': 'AUTHOR_CONFIRMED', 'off_host_location': 'AUTHOR_CONFIRMED',
        'institutional_custody': 'AUTHOR_CONFIRMED',
        'exact_coverage': 'NOT_INDEPENDENTLY_VERIFIED', 'freshness': 'NOT_INDEPENDENTLY_VERIFIED',
        'restoration': 'NOT_INDEPENDENTLY_VERIFIED', 'full_restore_PASS': False,
        'encryption': 'NOT_INDEPENDENTLY_VERIFIED', 'access_controls': 'NOT_INDEPENDENTLY_VERIFIED',
        'retention': 'NOT_INDEPENDENTLY_VERIFIED', 'failure_domain': 'NOT_INDEPENDENTLY_VERIFIED',
        'snapshot_id': None, 'snapshot_cutoff_utc': None, 'capacity_bytes': None, 'quota_bytes': None,
        'coverage_checklist': {key: 'NOT_INDEPENDENTLY_VERIFIED' for key in (
            'repository_and_retained_research', 'original_annotation_ui', 'adjudication_ui',
            'adjudication_runtime', 'scientific_runtime', 'main_git_history', 'frozen_submodule_history')},
        'external_authentication_secret_recovery_claimed': False,
        'future_D1_output_backup_coverage': 'FUTURE_PENDING', 'optional_scoped_evidence': [],
        'scientific_execution_authorized': False, 'D2_policy_changed': False,
    }


def validate_backup_policy(policy, amendment, approval, confirmation):
    """Accept only the exact approved residual-risk decision, never legacy PASS."""
    same(policy, backup_policy_template(), 'Unapproved or inflated institutional backup evidence')
    require(amendment.get('schema') == 'mise.D1.operational-backup-amendment.draft.v2'
            and amendment.get('operation') == D1 and amendment.get('approved') is False
            and amendment.get('author_decision') == 'PENDING', 'Historical amendment bytes were activated or replaced')
    science = amendment['unchanged_registered_science']
    require(science['scope_sha256'] == SCOPE_SHA and science['matrix_sha256'] == MATRIX_SHA[D1]
            and science['prediction_records'] == 30000 and science['selected_models'] == 30
            and science['assigned_observations'] == 200 and science['D2_and_D3_in_scope'] is False,
            'Approved amendment scope or matrix changed')
    require(all(value is False for value in amendment['permissions'].values()),
            'Historical amendment cannot grant scientific execution')
    require(approval.get('schema') == 'mise.D1.explicit-operational-author-decisions.v1',
            'Actual separately bound operational author decision required')
    decision = approval['backup_amendment']
    require(decision['approved'] is True and decision['amendment_path'] == AMENDMENT['path']
            and decision['amendment_sha256'] == AMENDMENT['sha256']
            and decision['author_answer_verbatim'] == 'Approve D1 backup amendment and implementation'
            and decision['scientific_execution_authorized'] is False
            and decision['new_backup_or_administrator_contact_authorized'] is False,
            'Missing exact amendment and residual-risk acceptance')
    require(all(approval.get(key) is False for key in ('D1_scientific_execution_authorized',
            'D2_scientific_execution_authorized', 'D3_or_effect_analysis_authorized')),
            'Operational amendment decision is not a scientific approval')
    require(confirmation.get('schema') == 'mise.D1.institutional-backup-author-confirmation.v1'
            and confirmation.get('backup_existence_author_confirmed') is True
            and confirmation.get('off_host_location_author_confirmed') is True
            and confirmation.get('independent_destination_or_snapshot_verification_performed') is False
            and confirmation.get('independent_restoration_verification_performed') is False
            and confirmation.get('backup_snapshot_identity') is None
            and confirmation.get('backup_cutoff_and_exact_coverage') is None
            and confirmation.get('content_hash_or_restore_receipt') is None
            and confirmation.get('D1_inference_authorized') is False,
            'Author confirmation must retain its actual unverified evidence level')
    return deepcopy(policy)



def validate_authority(operation, document, preparation):
    validate_preparation(operation, preparation)
    keys = {'schema', 'status', 'operation', 'preparation', 'annotation_freeze', 'independent_verification',
            'readiness_binding', 'scope_sha256', 'matrix_sha256', 'output_root', 'source_sha256',
            'worker', 'worker_qualification', 'approval', 'readiness', 'permissions', 'backup_policy'}
    require(isinstance(document, dict) and set(document) == keys
            and document['schema'] == 'mise.D1.execution-authority.institutional-backup.v2'
            and document['status'] == 'APPROVED_OPERATION_ONLY' and document['operation'] == operation,
            'Separate operation-specific approval is absent')
    for key, expected in [('preparation', PREPARATIONS[operation]), ('annotation_freeze', FREEZE),
                          ('independent_verification', VERIFICATION), ('readiness_binding', BINDING)]:
        same(document[key], expected, 'Authority prerequisite binding changed')
    require(document['scope_sha256'] == digest(preparation['proposed_scope']) == SCOPE_SHA
            and document['matrix_sha256'] == MATRIX_SHA[operation]
            and document['output_root'] == OUTPUTS[operation], 'Authority scope/matrix/output changed')
    same(document['permissions'], {**{name: False for name in FALSE_PERMISSIONS},
                                   'D1': operation == D1, 'D2': operation == D2}, 'Cross-operation permission denied')
    for key in ('worker', 'worker_qualification', 'approval', 'readiness', 'backup_policy'):
        validate_descriptor(document[key])
    require(document['worker']['path'] == WORKERS[operation], 'Unreviewed worker entrypoint')
    sources = document['source_sha256']
    require(isinstance(sources, dict) and {OWN_SOURCE, OWN_WORKER, OWN_TEST, WORKERS[operation]} <= set(sources),
            'Guard, tests and worker source bindings required')
    frozen = {row['path']: row['sha256'] for key in ('frozen_source_bindings', 'frozen_asset_bindings')
              for row in preparation[key]}
    require(all(sources.get(name) == sha for name, sha in frozen.items()), 'Historical source/asset identity changed')
    require(all(sources.get(name) == sha for name, sha in LIFECYCLE_SOURCE_PINS.items()), 'Reused lifecycle source changed')
    require(all(sources.get(name) == sha for name, sha in REUSED_SOURCE_PINS.items()), 'Immutable v1 source changed')
    require(sources[WORKERS[operation]] == document['worker']['sha256'], 'Worker source binding differs')
    for path, sha in sources.items():
        checked_path(path)
        require(isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha), 'Invalid source hash')
    return deepcopy(document)


def validate_approval(approval, document):
    require_d1(document['operation'])
    require(isinstance(approval, dict) and set(approval) == {
        'schema', 'explicit_approval', 'operation', 'decision_payload_sha256', 'source_text_utf8_exact',
        'source_text_sha256', 'author_identity', 'approved_at_utc'}, 'Exact explicit author approval required')
    require(approval['schema'] == 'mise.D1.operation-approval.institutional-backup.v2'
            and approval['explicit_approval'] is True and approval['operation'] == document['operation']
            and approval['decision_payload_sha256'] == approval_payload_sha256(document), 'Approval scope binding changed')
    text = approval['source_text_utf8_exact']
    require(isinstance(text, str) and bool(text.strip())
            and hashlib.sha256(text.encode()).hexdigest() == approval['source_text_sha256']
            and isinstance(approval['author_identity'], str) and bool(approval['author_identity'].strip()),
            'Exact author decision text/identity required')
    utc(approval['approved_at_utc'])


def validate_readiness(readiness, document, *, now=None, admitted_at=None):
    keys = {'schema', 'status', 'operation', 'verified_at_utc', 'expires_at_utc', 'host',
            'runtime', 'resources', 'backup_policy', 'repository'}
    require(isinstance(readiness, dict) and set(readiness) == keys
            and readiness['schema'] == READINESS_SCHEMA
            and readiness['status'] == READINESS_STATUS and readiness['operation'] == document['operation'],
            'Exact current readiness evidence required')
    current = now or datetime.now(timezone.utc)
    checked, expires = utc(readiness['verified_at_utc']), utc(readiness['expires_at_utc'])
    start = current if admitted_at is None else utc(admitted_at)
    require(checked <= start <= current < expires and (start - checked).total_seconds() <= 48 * 3600,
            'Readiness is stale at admission, future-dated or beyond the approved reservation')
    same(readiness['runtime'], {'python': '3.12.3', 'packages': PACKAGES, 'cuda_runtime': '13.0',
                              'device': 'cuda', 'native_bf16': True, 'renderer': 'osmesa'},
         'Frozen runtime contract changed')
    require_d1(document['operation'])
    validate_descriptor(readiness['backup_policy'])
    same(readiness['backup_policy'], document['backup_policy'], 'Readiness backup policy binding changed')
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


def validate_worker_qualification(receipt, document):
    require_d1(document['operation'])
    require(receipt.get('schema') == 'mise.D1.worker-qualification.institutional-backup.v2'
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
              'unchanged_scientific_preprocessing_executor', 'approved_backup_amendment_binding',
              'honest_mixed_evidence', 'D2_alternative_denied', 'legacy_namespace_mutual_no_retry')
    same(receipt.get('checks'), {name: True for name in checks}, 'Worker lifecycle/integration review incomplete')
    require(receipt.get('real_model_or_episode_test_performed') is False
            and receipt.get('qualification_basis') == 'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS',
            'Qualification must accurately state its non-scientific test basis')


def revalidate_backup_policy(permit):
    """Cheap operational recheck at the frozen runtime's model-load boundary."""
    require_d1(permit['operation'])
    document = permit['document']
    require(permit.get('backup_policy_sha256') == document['backup_policy']['sha256']
            and permit.get('backup_evidence_class') == BACKUP_CLASS, 'Admitted backup policy changed')
    root = Path(permit['root'])
    return validate_backup_policy(parse(read_bound(document['backup_policy'], root)),
        parse(read_bound(AMENDMENT, root)), parse(read_bound(OPERATIONAL_APPROVAL, root)),
        parse(read_bound(AUTHOR_CONFIRMATION, root)))


def _admit(operation, root, *, prior=None, worker_index=None):
    require_d1(operation)
    root = Path(root).absolute()
    authority_path = checked_path(AUTHORITIES[operation], root)
    require(authority_path.is_file(), 'Separate approved D1 institutional-backup scientific authority is absent')
    raw = authority_path.read_bytes()
    preparation = validate_preparation(operation, yaml.safe_load(read_bound(PREPARATIONS[operation], root)))
    document = validate_authority(operation, parse(raw), preparation)
    validate_approval(parse(read_bound(document['approval'], root)), document)
    readiness = validate_readiness(parse(read_bound(document['readiness'], root)), document,
                                  admitted_at=None if prior is None else prior['admitted_at_utc'])
    validate_worker_qualification(parse(read_bound(document['worker_qualification'], root)), document)
    read_bound(document['worker'], root)
    policy = validate_backup_policy(parse(read_bound(document['backup_policy'], root)),
        parse(read_bound(AMENDMENT, root)), parse(read_bound(OPERATIONAL_APPROVAL, root)),
        parse(read_bound(AUTHOR_CONFIRMATION, root)))
    freeze = verify_annotation_freeze(root)
    if prior is not None:
        require(prior.get('backup_policy_sha256') == document['backup_policy']['sha256']
                and prior.get('retained_readiness_sha256') == document['readiness']['sha256']
                and prior.get('backup_evidence_class') == BACKUP_CLASS,
                'Initial approved policy/readiness changed')
    committed = {AUTHORITIES[operation], PREPARATIONS[operation]['path'], BINDING['path'],
                 document['approval']['path'], document['readiness']['path'], document['worker_qualification']['path'],
                 document['backup_policy']['path'], AMENDMENT['path'], OPERATIONAL_APPROVAL['path'],
                 AUTHOR_CONFIRMATION['path'], *document['source_sha256']}
    head = verify_repository(root, readiness, committed, document['source_sha256'])
    verify_live_resources(readiness, root)
    for name, expected in document['source_sha256'].items():
        path = checked_path(name, root)
        hash_bound({'path': name, 'sha256': expected, 'bytes': path.stat().st_size}, root)
    bindings = {name: read_bound(value, root) for name, value in preparation['bindings'].items()}
    registry = parse(bindings['complete_model_registry'])
    validate_registry(preparation, registry)
    bridge = validate_historical_bridge(preparation, parse(bindings['final_test_manifest']), parse(bindings['final_test_seal_audit']))
    models = preparation['models']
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
    return {'schema': 'mise.D1.worker-admission.institutional-backup.v2', 'operation': operation,
            'authority_sha256': hashlib.sha256(raw).hexdigest(), 'scope_sha256': document['scope_sha256'],
            'matrix_sha256': document['matrix_sha256'], 'head': head, 'root': str(root),
            'document': document, 'preparation': preparation, 'annotation_freeze': freeze,
            'historical_bridge': bridge, 'reservation_expires_at_utc': readiness['expires_at_utc'],
            'backup_policy_sha256': document['backup_policy']['sha256'],
            'backup_evidence_class': policy['backup_evidence_class'],
            'retained_readiness_sha256': document['readiness']['sha256'],
            'admitted_at_utc': datetime.now(timezone.utc).isoformat()}


def authorize_execution(operation, *, root=ROOT):
    """Production admission has no waiver flag or caller-supplied backup PASS."""
    return _admit(operation, root)


def worker_count(operation):
    require_d1(operation)
    return 30


def worker_model(permit, worker_index):
    require_d1(permit['operation'])
    return frozen.worker_model(permit, worker_index)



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
    require_d1(operation)
    preparation = validate_preparation(operation, yaml.safe_load(read_bound(PREPARATIONS[operation], root)))
    registry = parse(read_bound(preparation['bindings']['complete_model_registry'], root))
    validate_registry(preparation, registry)
    blockers = ['SEPARATE_EXPLICIT_OPERATION_APPROVAL_REQUIRED', 'APPROVED_D1_INSTITUTIONAL_POLICY_BINDING_REQUIRED',
                'LIVE_PRIVATE_RESEARCH_HEAD_VERIFICATION_REQUIRED', 'CURRENT_RESOURCE_RESERVATION_REQUIRED']
    if not checked_path(WORKERS[operation], root).is_file():
        blockers.append('PRODUCTION_WORKER_ADAPTER_AND_LIFECYCLE_QUALIFICATION_NOT_IMPLEMENTED')
    return {'schema': 'mise.D1.execution-readiness-check.institutional-backup.v2', 'operation': operation,
            'status': 'PREPARATION_VALID_EXECUTION_DENIED', 'scientific_execution_authorized': False,
            'preparation': PREPARATIONS[operation], 'scope_sha256': digest(preparation['proposed_scope']),
            'matrix_sha256': MATRIX_SHA[operation], 'assignment_count': len(queue(operation, preparation)),
            'selected_model_count': len(preparation['models']), 'annotation_freeze': FREEZE,
            'independent_verification': VERIFICATION, 'blockers': blockers,
            'historical_sources_modified': False, 'checkpoint_payloads_deserialized': False,
            'scientific_workers_launched': 0}
