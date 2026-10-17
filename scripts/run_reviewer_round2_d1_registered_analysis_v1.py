"""Separately authorized D1-only CPU analysis of immutable existing predictions."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import time

SOURCE = Path('/root/project/.mise-d1-execution-workspace-v1')
PUBLICATION = Path('/root/project/.mise-d1-analysis-workspace-v1')
SOURCE_COMMIT = '1e65b2e10416f4dea7275bb7a64a856ecf9ed8cc'
GUARD_REL = 'scripts/run_reviewer_round2_d1_registered_analysis_v1.py'
AUTHORITY_REL = 'eval/research/reviewer_round2_d1_effect_analysis_authority_v1.json'
APPROVAL_REL = 'eval/research/reviewer_round2_d1_effect_analysis_author_approval_v1.json'
REPOSITORY = 'arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation'
INPUT_ROOT = Path('/root/project/mise/artifacts/research/reviewer_round2_d1_analysis_and_d2_readiness_v1/analysis_inputs')
OUTPUT = PUBLICATION / 'artifacts/research/reviewer_round2_experiment_d_v1/d1_registered_analysis_v1'
GH = Path('/root/project/.mise-infra-tools-v1/gh')
GH_SHA = '7469124f706944133d6a169691dd1c6c3511b12e85878d255e044e2948df4c9b'
PERMISSIONS = {'D1_effect_analysis': True, 'execution_authorized': False,
    'scientific_analysis_authorized': False, 'D1_inference': False,
    'D2_execution': False, 'D2_effect_analysis': False, 'D3_analysis': False,
    'training': False, 'retries': False, 'resume': False, 'overwrite': False}
SCOPE = {'source_seeds': list(range(14131, 14181)), 'fit_seeds': [42, 123, 2026, 3407, 7777],
    'cells': ['P0', 'P1', 'V0', 'V1'], 'contrasts': [1.0, .8, .5, .375, .25],
    'observations': 200, 'predictions': 30000, 'models': 30, 'minimum_pairs': 30,
    'bootstrap_draws': 10000, 'bootstrap_seed': 271828, 'B5_undetermined': 3}
RUNTIME = {'python': '3.12.3', 'PyYAML': '6.0.3', 'compute': 'CPU_ONLY'}
BACKUP_EVIDENCE = {
    'evidence_class': 'AUTHOR_CONFIRMED_INSTITUTIONAL_BACKUP',
    'existing_policy': {'path': str(SOURCE / 'eval/research/reviewer_round2_d1_institutional_backup_policy_v2.json'),
        'bytes': 2481, 'sha256': 'd8356d7b593b63e4f5551dc00e24cda644103414128006eed9f45638d612e969'},
    'author_confirmation': {'path': '/root/project/mise/artifacts/research/reviewer_round2_d1_final_readiness_v2/institutional_backup_author_confirmation.json',
        'bytes': 1648, 'sha256': 'fedc5922b02012fb5ef6df7da8f44c06309e7c66b1b3cb4e9f226a1acdb66bf9'},
    'historical_operation': 'D1_FINAL_TEST_BOUNDARY_RESPONSE_GRID_ONLY',
    'analysis_risk_acceptance_by_this_new_approval': True,
    'full_restore_PASS': False, 'coverage': 'NOT_INDEPENDENTLY_VERIFIED',
    'freshness': 'NOT_INDEPENDENTLY_VERIFIED', 'access_controls': 'NOT_INDEPENDENTLY_VERIFIED',
    'restoration': 'NOT_INDEPENDENTLY_VERIFIED', 'analysis_output_coverage': 'FUTURE_PENDING',
    'D2_policy_changed': False,
}
FROZEN_SOURCES = {
    'src/mise/__init__.py': '87fcfc7e4c5d060e04dc8d9aa19d7869030c5ecca23e9131ce9e5e2367d1031d',
    'src/mise/planner.py': '30fe079b63faf76158f65d9771902da169189b915df269fa1912a725c718cc14',
    'src/mise/scheduler.py': 'e91b003a30e5f2a300b0d783a3545a69eca1586587763421c1fb017f946dc038',
    'src/mise/types.py': '1f33144eec9154999cf2b1bf39d4d5ec4d420e21f4e4c15d79873dcdb0b5c343',
    'src/mise/reviewer_round2_d_analysis.py': '82c285f0ff28c6037ddf1e2652cb9798f82cea7896013321bb854f12d9d39340',
    'src/mise/reviewer_round2_d_annotations.py': '32777a24eea4d34129bbf142d1c09588b0f919c559f8485634dcf76c4d165763',
}
PROVENANCE_KEYS = {'model_registry', 'annotation_freeze', 'staffing',
                   'registered_protocol', 'completion_integrity'}
FROZEN_INPUTS = {
    'boundary_manifest': (602373, '40cedffbb542043aadc4f19a6df69a386d4dca6e316794ce3f847abe0c6e1d08'),
    'validated_annotations': (343460, '9836a26b792a9994008ec08b2985b682eb87af288cc169c426ceef8a1dcc2bbe'),
    'private_annotation_map': (147786, '50af79e2b0757365824775eb73607067a5b4b42853e65eef83946c252639bd99'),
    'model_registry': (1751902, '8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d'),
    'annotation_freeze': (111624, '86b3cb5d5205b55b43f2e2b7d2c22527c9296d6298bcaf61c5a87ba661a4e9fe'),
    'staffing': (805, '8fd648772ad176e5972eebb5b702662a924ef78d696c4f9e18ddec95af0a9dcd'),
    'registered_protocol': (59149, '71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2'),
}


def require(condition, code):
    if not condition:
        raise ValueError(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def same(left, right, code):
    require(canonical(left) == canonical(right), code)


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def timestamp(text):
    value = datetime.fromisoformat(text)
    require(value.tzinfo is not None, 'TIMEZONE_REQUIRED')
    return value.timestamp()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_nlink)


def read_bytes(path, *, mode=None):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, 'PATH_OR_SYMLINK_CHANGED')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid()
                and before.st_nlink == 1, 'UNSAFE_FILE')
        require(mode is None or stat.S_IMODE(before.st_mode) == mode, 'FILE_MODE_CHANGED')
        raw = stream.read()
        after = os.fstat(stream.fileno())
    require(identity(before) == identity(after) == identity(path.lstat())
            and len(raw) == before.st_size, 'FILE_CHANGED_DURING_READ')
    return raw


def descriptor_shape(entry, *, absolute=True):
    require(isinstance(entry, dict) and set(entry) == {'path', 'bytes', 'sha256'}, 'EXACT_DESCRIPTOR_REQUIRED')
    path = Path(entry['path'])
    require(path.is_absolute() is absolute and '..' not in path.parts and path.as_posix() == entry['path'], 'UNSAFE_DESCRIPTOR_PATH')
    require(type(entry['bytes']) is int and entry['bytes'] >= 0
            and isinstance(entry['sha256'], str) and len(entry['sha256']) == 64
            and all(c in '0123456789abcdef' for c in entry['sha256']), 'INVALID_DESCRIPTOR')
    return path


def bound_bytes(entry, *, root=None, mode=None):
    path = descriptor_shape(entry, absolute=root is None)
    if root is not None:
        path = root / path
    raw = read_bytes(path, mode=mode)
    require(len(raw) == entry['bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'], 'BOUND_BYTES_CHANGED')
    return raw


def bound_json(entry, *, root=None, mode=None):
    return json.loads(bound_bytes(entry, root=root, mode=mode))


def directory(path, mode):
    path = Path(path)
    require(path.resolve(strict=True) == path, 'SYMLINK_DIRECTORY_FORBIDDEN')
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == mode, 'DIRECTORY_MODE_CHANGED')


def validate_authorization(authority, approval, now):
    require(set(authority) == {'schema', 'status', 'payload', 'payload_sha256', 'approval', 'execution_authorized'},
            'AUTHORITY_FIELDS_CHANGED')
    require(authority['schema'] == 'mise.D1.registered-analysis-authority.v1'
            and authority['status'] == 'D1_ANALYSIS_ONLY_APPROVED'
            and authority['execution_authorized'] is False, 'D1_ONLY_AUTHORITY_REQUIRED')
    payload = authority['payload']
    require(set(payload) == {'schema', 'operation', 'source_workspace', 'source_commit', 'publication_workspace',
            'repository', 'remote', 'ref', 'sources', 'guard', 'input_seal', 'output_root',
            'deadline_utc', 'runtime', 'scope', 'permissions', 'backup_evidence'}, 'PAYLOAD_FIELDS_CHANGED')
    require(payload['schema'] == 'mise.D1.registered-analysis-payload.v1'
            and payload['operation'] == 'D1_EFFECT_ANALYSIS'
            and payload['source_workspace'] == str(SOURCE) and payload['source_commit'] == SOURCE_COMMIT
            and payload['publication_workspace'] == str(PUBLICATION)
            and payload['repository'] == REPOSITORY and payload['remote'] == 'research'
            and payload['ref'] == 'refs/heads/main' and payload['output_root'] == str(OUTPUT), 'SCOPED_OPERATION_CHANGED')
    same(payload['permissions'], PERMISSIONS, 'PERMISSIONS_CHANGED')
    same(payload['scope'], SCOPE, 'REGISTERED_SCOPE_CHANGED')
    same(payload['runtime'], RUNTIME, 'ANALYSIS_RUNTIME_POLICY_CHANGED')
    same(payload['backup_evidence'], BACKUP_EVIDENCE, 'SEPARATE_ANALYSIS_BACKUP_RISK_ACCEPTANCE_REQUIRED')
    require(digest(payload) == authority['payload_sha256'], 'AUTHORITY_PAYLOAD_DIGEST_CHANGED')
    descriptor_shape(payload['guard'], absolute=False)
    require(payload['guard']['path'] == GUARD_REL, 'GUARD_PUBLICATION_PATH_CHANGED')
    descriptor_shape(payload['input_seal'])
    require(payload['input_seal']['path'] == str(INPUT_ROOT / 'MANIFEST.json'), 'INPUT_SEAL_PATH_CHANGED')
    descriptor_shape(authority['approval'], absolute=False)
    require(authority['approval']['path'] == APPROVAL_REL, 'APPROVAL_PUBLICATION_PATH_CHANGED')
    require(isinstance(payload['sources'], dict) and FROZEN_SOURCES.keys() <= payload['sources'].keys(), 'FROZEN_SOURCE_BINDING_MISSING')
    for name, entry in payload['sources'].items():
        require(isinstance(entry, dict) and set(entry) == {'bytes', 'sha256'}, 'SOURCE_DESCRIPTOR_FIELDS_CHANGED')
        descriptor_shape({'path': name, **entry}, absolute=False)
        if name in FROZEN_SOURCES:
            require(entry['sha256'] == FROZEN_SOURCES[name], 'FROZEN_IMPLEMENTATION_CHANGED')
    require(set(approval) == {'schema', 'payload_sha256', 'explicit_author_approval', 'source_text_utf8_exact',
            'source_text_sha256', 'approved_at_utc', 'expires_at_utc'}, 'APPROVAL_FIELDS_CHANGED')
    require(approval['schema'] == 'mise.D1.registered-analysis-author-approval.v1'
            and approval['explicit_author_approval'] is True
            and approval['payload_sha256'] == authority['payload_sha256'], 'ACTUAL_SEPARATE_APPROVAL_REQUIRED')
    text = approval['source_text_utf8_exact']
    require(isinstance(text, str) and text.strip()
            and hashlib.sha256(text.encode()).hexdigest() == approval['source_text_sha256'], 'ACTUAL_APPROVAL_TEXT_CHANGED')
    require(approval['expires_at_utc'] == payload['deadline_utc']
            and timestamp(approval['approved_at_utc']) <= now < timestamp(payload['deadline_utc']), 'APPROVED_WINDOW_INVALID')
    return payload


def clean_environment():
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith(('GIT_', 'GH_', 'PYTHON')) or 'TOKEN' in k
                   or k in ('SSH_ASKPASS', 'BASH_ENV', 'ENV', 'LD_PRELOAD'))}
    env.update(GH_CONFIG_DIR='/dev/shm/mise-github-auth-v1', GH_HOST='github.com', GH_PROMPT_DISABLED='1',
               GH_TELEMETRY='0', GIT_TERMINAL_PROMPT='0', GIT_CONFIG_GLOBAL='/dev/null',
               GIT_CONFIG_NOSYSTEM='1', GIT_OPTIONAL_LOCKS='0', CUDA_VISIBLE_DEVICES='')
    return env


def git(root, *args):
    return subprocess.run(['git', '--no-optional-locks', '-c', 'core.fsmonitor=false',
                           '-c', 'core.hooksPath=/dev/null', '-C', str(root), *args],
                          env=clean_environment(), check=True, capture_output=True, timeout=30).stdout


def github_api(suffix):
    return json.loads(subprocess.run([str(GH), 'api', 'repos/' + REPOSITORY + suffix],
        env=clean_environment(), check=True, capture_output=True, timeout=30).stdout)


def verify_normal_CI(head):
    response = github_api('/actions/workflows/ci.yml/runs?head_sha=' + head + '&branch=main&event=push&per_page=100')
    matching = [run for run in response['workflow_runs'] if run.get('head_sha') == head
                and run.get('head_branch') == 'main' and run.get('event') == 'push'
                and run.get('path', '').split('@', 1)[0] == '.github/workflows/ci.yml']
    require(len(matching) == 1, 'ONE_EXACT_HEAD_NORMAL_CI_RUN_REQUIRED')
    run = matching[0]
    require(type(run['id']) is int and run['id'] > 0
            and run['status'] == 'completed' and run['conclusion'] == 'success', 'NORMAL_CI_NOT_SUCCESSFUL')
    response = github_api('/actions/runs/' + str(run['id']) + '/jobs?per_page=100')
    jobs = response['jobs']
    require(response['total_count'] == len(jobs) == 3
            and {job['name'] for job in jobs} == {'frontend', 'test', 'docker'}
            and all(job['head_sha'] == head and job['status'] == 'completed'
                    and job['conclusion'] == 'success' for job in jobs), 'NORMAL_CI_JOBS_NOT_SUCCESSFUL')
    return {'head_sha': head, 'workflow': '.github/workflows/ci.yml', 'verified_at_utc': utc(),
            'run': {key: run[key] for key in ('id', 'head_sha', 'head_branch', 'event', 'status', 'conclusion')},
            'jobs': [{key: job[key] for key in ('id', 'name', 'head_sha', 'status', 'conclusion')} for job in jobs]}


def verify_publication(authority_raw, approval_raw, payload):
    directory(SOURCE, 0o700)
    directory(PUBLICATION, 0o700)
    require(Path(__file__).resolve() == PUBLICATION / GUARD_REL, 'PUBLISHED_GUARD_REQUIRED')
    guard_raw = bound_bytes(payload['guard'], root=PUBLICATION)
    require(git(SOURCE, 'rev-parse', 'HEAD').decode().strip() == SOURCE_COMMIT, 'FROZEN_WORKSPACE_HEAD_CHANGED')
    head = git(PUBLICATION, 'rev-parse', 'HEAD').decode().strip()
    require(git(PUBLICATION, 'rev-parse', 'HEAD^').decode().strip() == SOURCE_COMMIT, 'PUBLICATION_PARENT_CHANGED')
    changed = git(PUBLICATION, 'diff-tree', '--no-commit-id', '--name-status', '-r', head).decode().splitlines()
    require(set(changed) == {'A\t' + name for name in (GUARD_REL, AUTHORITY_REL, APPROVAL_REL)},
            'PUBLICATION_SCOPE_CHANGED')
    for relative, expected in ((GUARD_REL, guard_raw), (AUTHORITY_REL, authority_raw), (APPROVAL_REL, approval_raw)):
        require(git(PUBLICATION, 'show', head + ':' + relative) == expected
                and read_bytes(PUBLICATION / relative) == expected, 'PUBLICATION_BYTES_CHANGED')
    require(git(PUBLICATION, 'remote', 'get-url', 'research').decode().strip()
            == 'https://github.com/' + REPOSITORY + '.git', 'RESEARCH_REMOTE_CHANGED')
    require(hashlib.sha256(read_bytes(GH)).hexdigest() == GH_SHA, 'PRIVATE_GITHUB_TOOL_CHANGED')
    repository = github_api('')
    require(repository['full_name'] == REPOSITORY and repository['private'] is True, 'PRIVATE_REPOSITORY_REQUIRED')
    require(git(PUBLICATION, 'ls-remote', 'research', 'refs/heads/main').decode().split()
            == [head, 'refs/heads/main'], 'LIVE_PRIVATE_HEAD_CHANGED')
    return head, verify_normal_CI(head)


def validate_manifest(manifest):
    require(set(manifest) == {'schema', 'analysis', 'purpose', 'root', 'payload_files', 'payload_bytes',
            'entries', 'directories', 'inputs', 'provenance', 'created_at_utc',
            'B5_undetermined_preserved', 'global_annotation_complete', 'annotation_provenance_basis',
            'checkpoint_binaries_duplicated', 'model_identity_basis', 'original_data_or_permissions_changed',
            'scientific_effect_estimates_computed', 'immutability_semantics'}, 'INPUT_SEAL_FIELDS_CHANGED')
    require(type(manifest['B5_undetermined_preserved']) is int and manifest['B5_undetermined_preserved'] == 3
            and manifest['global_annotation_complete'] is False
            and all(manifest[name] is False for name in ('checkpoint_binaries_duplicated',
                'original_data_or_permissions_changed', 'scientific_effect_estimates_computed')),
            'INPUT_FREEZE_OR_PREPARATION_ACCOUNTING_CHANGED')
    require(all(isinstance(manifest[name], str) and manifest[name].strip() for name in
            ('annotation_provenance_basis', 'model_identity_basis', 'immutability_semantics')),
            'INPUT_PROVENANCE_BASIS_MISSING')
    timestamp(manifest['created_at_utc'])
    require(manifest['schema'] == 'mise.D1.registered-analysis-input-seal.v1'
            and manifest['analysis'] == 'd1' and manifest['purpose'] == 'SCIENTIFIC'
            and manifest['root'] == str(INPUT_ROOT), 'D1_INPUT_SEAL_REQUIRED')
    entries = {}
    for row in manifest['entries']:
        require(set(row) == {'path', 'bytes', 'sha256', 'mode', 'source_path', 'role'}
                and row['mode'] == '0400' and isinstance(row['role'], str) and row['role'], 'SEALED_ENTRY_FIELDS_CHANGED')
        require(Path(row['source_path']).is_absolute() and '..' not in Path(row['source_path']).parts,
                'SEALED_SOURCE_PROVENANCE_INVALID')
        path = descriptor_shape({k: row[k] for k in ('path', 'bytes', 'sha256')}, absolute=False)
        require(path.parts and path.as_posix() not in ('MANIFEST.json', '.') and row['path'] not in entries,
                'DUPLICATE_OR_SELF_REFERENTIAL_INPUT')
        entries[row['path']] = row
    require(type(manifest['payload_files']) is int and manifest['payload_files'] == len(entries)
            and type(manifest['payload_bytes']) is int
            and manifest['payload_bytes'] == sum(row['bytes'] for row in entries.values()), 'INPUT_SEAL_ACCOUNTING_CHANGED')
    expected_dirs = {'.'}
    for name in entries:
        expected_dirs.update(parent.as_posix() for parent in Path(name).parents)
    require(len(manifest['directories']) == len(set(manifest['directories']))
            and set(manifest['directories']) == expected_dirs, 'INPUT_DIRECTORY_ACCOUNTING_CHANGED')
    inputs = manifest['inputs']
    require(set(inputs) == {'boundary_manifest', 'validated_annotations', 'private_annotation_map', 'predictions'},
            'D1_ONLY_INPUTS_REQUIRED_NO_CONTINUATIONS')
    require(isinstance(inputs['predictions'], list) and len(inputs['predictions']) == 30
            and len({row['path'] for row in inputs['predictions']}) == 30, 'EXACT_THIRTY_SHARDS_REQUIRED')
    require(isinstance(manifest['provenance'], dict) and PROVENANCE_KEYS <= manifest['provenance'].keys(),
            'INPUT_PROVENANCE_MISSING')
    descriptors = [inputs[k] for k in ('boundary_manifest', 'validated_annotations', 'private_annotation_map')]
    descriptors += inputs['predictions'] + list(manifest['provenance'].values())
    for entry in descriptors:
        path = descriptor_shape(entry)
        require(path.is_relative_to(INPUT_ROOT), 'INPUT_ESCAPES_SEALED_ROOT')
        name = path.relative_to(INPUT_ROOT).as_posix()
        require(name in entries, 'INPUT_NOT_IN_SEAL')
        same({k: entry[k] for k in ('bytes', 'sha256')},
             {k: entries[name][k] for k in ('bytes', 'sha256')}, 'INPUT_DESCRIPTOR_DIFFERS_FROM_SEAL')
    for name, (size, sha256) in FROZEN_INPUTS.items():
        entry = inputs[name] if name in inputs else manifest['provenance'][name]
        require(entry['bytes'] == size and entry['sha256'] == sha256, 'FROZEN_INPUT_OR_PROTOCOL_CHANGED')
    return entries, expected_dirs


def sealed_inventory():
    directory(INPUT_ROOT, 0o500)
    files, directories = {}, set()
    for parent, dirs, names in os.walk(INPUT_ROOT, followlinks=False):
        parent = Path(parent)
        directory(parent, 0o500)
        directories.add(parent.relative_to(INPUT_ROOT).as_posix())
        for name in dirs:
            directory(parent / name, 0o500)
        for name in names:
            path = parent / name
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                    and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o400, 'UNSAFE_SEALED_INPUT_FILE')
            files[path.relative_to(INPUT_ROOT).as_posix()] = identity(info)
    return files, directories


def verify_input_tree(manifest, seal_descriptor):
    entries, expected_dirs = validate_manifest(manifest)
    before = sealed_inventory()
    require(set(before[0]) == set(entries) | {'MANIFEST.json'} and before[1] == expected_dirs,
            'SEALED_INPUT_INVENTORY_CHANGED')
    for name, row in entries.items():
        bound_bytes({'path': str(INPUT_ROOT / name), 'bytes': row['bytes'], 'sha256': row['sha256']}, mode=0o400)
    bound_bytes(seal_descriptor, mode=0o400)
    require(sealed_inventory() == before, 'INPUT_TREE_CHANGED_DURING_READ')


def verify_runtime_and_sources(payload):
    require(tuple(sys.version_info[:3]) == (3, 12, 3)
            and importlib.metadata.version('PyYAML') == '6.0.3', 'ANALYSIS_RUNTIME_CHANGED')
    require(not any(name.split('.')[0] in {'torch', 'mujoco', 'tensorflow', 'jax'} for name in sys.modules),
            'MODEL_OR_SIMULATOR_IMPORT_FORBIDDEN')
    for name, entry in payload['sources'].items():
        bound_bytes({'path': name, **entry}, root=SOURCE)


def admit(authority_sha256):
    require(isinstance(authority_sha256, str) and len(authority_sha256) == 64, 'EXPLICIT_AUTHORITY_HASH_REQUIRED')
    raw = read_bytes(PUBLICATION / AUTHORITY_REL)
    require(hashlib.sha256(raw).hexdigest() == authority_sha256, 'AUTHORITY_BYTES_CHANGED')
    authority = json.loads(raw)
    approval_raw = bound_bytes(authority['approval'], root=PUBLICATION)
    approval = json.loads(approval_raw)
    payload = validate_authorization(authority, approval, time.time())
    head, ci = verify_publication(raw, approval_raw, payload)
    verify_runtime_and_sources(payload)
    # The old policy governs inference only. This new payload separately accepts
    # its truthful backup limitations for analysis, without changing that policy.
    bound_bytes(payload['backup_evidence']['existing_policy'])
    bound_bytes(payload['backup_evidence']['author_confirmation'], mode=0o400)
    # Manifest metadata may be inspected before approval, but no payload is opened here.
    manifest = bound_json(payload['input_seal'], mode=0o400)
    validate_manifest(manifest)
    require(timestamp(manifest['created_at_utc']) <= timestamp(approval['approved_at_utc']),
            'INPUT_SNAPSHOT_MUST_PRECEDE_APPROVAL')
    require(not os.path.lexists(OUTPUT), 'OUTPUT_EXISTS_NO_RETRY_OR_RESUME')
    return authority, manifest, head, ci


def write_new(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(Path(path).parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def validate_human_provenance(staffing, annotations, private_map):
    require(staffing['schema'] == 'mise.D.confirmed-human-staffing.v1'
            and staffing['status'] == 'AUTHOR_CONFIRMED_ATTESTATION_BASED'
            and staffing['distinct_human_identities_verified_in_records'] is True
            and staffing['independent_blinded_human_attestations_present'] is True,
            'FROZEN_INDEPENDENT_HUMAN_STAFFING_REQUIRED')
    annotators = set(staffing['annotator_ids_by_role'].values())
    # The approved original map predates staffing and intentionally retains empty IDs.
    # Its pinned bytes bind opaque/image identities; confirmed human identity comes
    # from the separately pinned staffing record and unchanged validated answers.
    require(private_map['schema'] == 'mise.D.blind.annotation.private-map.v1'
            and private_map['annotator_ids'] == [], 'HISTORICAL_PRIVATE_MAP_CHANGED')
    require(len(staffing['annotator_ids_by_role']) == len(annotators) == 2
            and all(isinstance(name, str) and name.strip() for name in annotators)
            and isinstance(staffing['adjudicator_id'], str) and staffing['adjudicator_id'].strip()
            and staffing['adjudicator_id'] not in annotators
            and all(set(row['annotator_ids']) == annotators for row in annotations['records'])
            and all(row.get('adjudicator_id') in (None, staffing['adjudicator_id'])
                    for row in annotations['records']), 'HUMAN_PROVENANCE_CHANGED')


def load_analysis_records(manifest):
    # Only reached after actual approval, exact private publication and attempt claim.
    inputs, provenance = manifest['inputs'], manifest['provenance']
    completion = bound_json(provenance['completion_integrity'], mode=0o400)
    require(completion['status'] == 'PASS' and completion['head_commit'] == SOURCE_COMMIT
            and completion['workers_verified'] == 30 and completion['scheduled_prediction_records_verified'] == 30000,
            'VERIFIED_D1_COMPLETION_REQUIRED')
    freeze = bound_json(provenance['annotation_freeze'], mode=0o400)
    require(freeze['entry_count'] == 491 and freeze['unresolved_preserved'] == 3
            and freeze['global_annotation_complete'] is False, 'FROZEN_ANNOTATION_ACCOUNTING_CHANGED')
    observation_manifest = bound_json(inputs['boundary_manifest'], mode=0o400)
    annotations = bound_json(inputs['validated_annotations'], mode=0o400)
    private_map = bound_json(inputs['private_annotation_map'], mode=0o400)
    staffing = bound_json(provenance['staffing'], mode=0o400)
    validate_human_provenance(staffing, annotations, private_map)
    require(observation_manifest['purpose'] == 'SCIENTIFIC' and len(observation_manifest['records']) == 200,
            'EXACT_FINAL_TEST_MANIFEST_REQUIRED')
    require(annotations['staffing_confirmed'] is True and annotations['annotation_complete'] is False
            and len(annotations['records']) == 200
            and sum(row['annotation_complete'] is not True for row in annotations['records']) == 3,
            'THREE_UNDETERMINED_JUDGMENTS_MUST_REMAIN')
    predictions = []
    total = 0
    models = set()
    for index, entry in enumerate(inputs['predictions']):
        expected = completion['output_files'][f'worker_{index:06d}/result.json']
        same({k: entry[k] for k in ('bytes', 'sha256')}, expected, 'PREDICTION_DIFFERS_FROM_VERIFIED_COMPLETION')
        document = bound_json(entry, mode=0o400)
        require(len(document['records']) == 1000, 'SHARD_CONDITION_COUNT_CHANGED')
        model = document['model']
        key = (model['cell'], model['fit_seed'])
        require(key not in models, 'DUPLICATE_MODEL_SHARD')
        models.add(key)
        total += len(document['records'])
        predictions.append(document)
    require(total == 30000 and models == {(cell, seed)
        for cell in ('P0', 'P1', 'V0', 'V1', 'original_nonaugmented', 'D2_augmented')
        for seed in SCOPE['fit_seeds']}, 'EXACT_FROZEN_MODEL_PANEL_CHANGED')
    sys.path.insert(0, str(SOURCE / 'src'))
    from mise import reviewer_round2_d_analysis as frozen
    from mise import reviewer_round2_d_annotations as annotations_module
    for module in (frozen, annotations_module):
        require(Path(module.__file__).resolve().is_relative_to(SOURCE / 'src'), 'FROZEN_IMPORT_ORIGIN_CHANGED')
    rows = frozen.merge_analysis_inputs(observation_manifest, predictions,
        manifest_sha256=inputs['boundary_manifest']['sha256'], annotations=annotations,
        private_annotation_map=private_map, continuations=None)
    require(len(rows) == 200 and all(row['split'] == 'final_test' for row in rows), 'FINAL_TEST_ONLY_REQUIRED')
    require(sum(not row['annotation_complete'] for row in rows) == 3
            and all(row['boundary'] == 5 for row in rows if not row['annotation_complete']),
            'UNDETERMINED_B5_BINDING_CHANGED')
    return frozen, rows


def execute_claimed(authority, manifest, head, authority_sha256, ci):
    payload = authority['payload']
    deadline = timestamp(payload['deadline_utc'])
    require(time.time() < deadline, 'APPROVED_DEADLINE_REACHED')
    require(OUTPUT.parent.is_dir(), 'PREPARED_OUTPUT_PARENT_REQUIRED')
    directory(OUTPUT.parent, 0o700)
    os.mkdir(OUTPUT, 0o700)  # An existing directory consumes or blocks the one permitted attempt.
    started = utc()
    write_new(OUTPUT / 'claim.json', {'schema': 'mise.D1.registered-analysis-claim.v1',
        'status': 'SINGLE_ATTEMPT_CLAIMED', 'started_at_utc': started, 'pid': os.getpid(),
        'authority_sha256': authority_sha256, 'payload_sha256': authority['payload_sha256'],
        'publication_commit': head, 'normal_CI': ci, 'input_seal': payload['input_seal'],
        'deadline_utc': payload['deadline_utc'], 'no_retry_resume_overwrite': True})
    def deadline_reached(_signum, _frame):
        raise TimeoutError('APPROVED_ANALYSIS_DEADLINE_REACHED')
    previous = signal.signal(signal.SIGALRM, deadline_reached)
    signal.setitimer(signal.ITIMER_REAL, max(.001, deadline - time.time()))
    try:
        verify_input_tree(manifest, payload['input_seal'])
        frozen, rows = load_analysis_records(manifest)
        # Frozen defaults and fixed settings are explicit: no tuning or alternative estimator.
        result = frozen.analyze_d1(rows, assigned_sources=tuple(SCOPE['source_seeds']),
            draws=10000, minimum_pairs=30, synthetic=False)
        require(result['schema'] == 'mise.D.d1.analysis.v1' and result['synthetic_fixture'] is False,
                'REGISTERED_RESULT_SCHEMA_CHANGED')
        verify_runtime_and_sources(payload)
        require(time.time() < deadline, 'APPROVED_DEADLINE_REACHED')
        artifact = write_new(OUTPUT / 'result.json', result)
        write_new(OUTPUT / 'completion.json', {'schema': 'mise.D1.registered-analysis-completion.v1',
            'status': 'COMPLETE_REQUIRES_INDEPENDENT_VERIFICATION', 'finished_at_utc': utc(),
            'result': artifact, 'authority_sha256': authority_sha256,
            'payload_sha256': authority['payload_sha256'], 'publication_commit': head, 'normal_CI': ci,
            'input_seal': payload['input_seal'], 'frozen_estimator_unchanged': True,
            'new_inference_or_D2_D3_training_performed': False, 'no_retry_resume_overwrite': True})
    except BaseException as exc:
        signal.setitimer(signal.ITIMER_REAL, 0)
        write_new(OUTPUT / 'stopped.json', {'schema': 'mise.D1.registered-analysis-stop.v1',
            'status': 'STOPPED_PRESERVE_EVIDENCE_NO_RETRY', 'at_utc': utc(),
            'error_class': type(exc).__name__, 'no_retry_resume_overwrite': True})
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    return artifact


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authority-sha256', required=True)
    arguments = parser.parse_args(argv)
    os.umask(0o077)
    os.environ['CUDA_VISIBLE_DEVICES'] = ''
    authority, manifest, head, ci = admit(arguments.authority_sha256)
    artifact = execute_claimed(authority, manifest, head, arguments.authority_sha256, ci)
    print(json.dumps({'status': 'COMPLETE_REQUIRES_INDEPENDENT_VERIFICATION', 'result': artifact,
                      'effect_values_printed': False}, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        print(json.dumps({'status': 'STOP_PRESERVE_EVIDENCE_NO_RETRY', 'error_class': type(exc).__name__,
                          'effect_values_printed': False}), file=sys.stderr)
        raise SystemExit(1)
