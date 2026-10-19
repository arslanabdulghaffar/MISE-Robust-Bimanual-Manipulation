"""Separately authorized CPU-only D2 analysis of preserved 900 episodes.

Preparation never grants effect-analysis permission. The three original execution
segments and failed strict shutdown-finalization records are preserved unchanged.
This additive adapter handles actual lifecycle schemas; it does not alter the
frozen estimator or claim that the old terminal guard passed.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib,importlib.metadata,json,math,os,shutil,signal,stat,subprocess,time
from pathlib import Path
SOURCE=Path('/root/project/.mise-d2-second-recovery-workspace-v1')
PUBLICATION=Path('/root/project/.mise-d2-analysis-workspace-v1')
SOURCE_COMMIT='b27d3ddc0620091d23be067fca9d02749f38b53c'
GUARD_REL='scripts/run_reviewer_round2_d2_registered_analysis_v1.py'
AUTHORITY_REL='eval/research/reviewer_round2_d2_effect_analysis_authority_v1.json'
APPROVAL_REL='eval/research/reviewer_round2_d2_effect_analysis_author_approval_v1.json'
REPOSITORY='arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation'
INPUT_ROOT=Path('/root/project/mise/artifacts/research/reviewer_round2_final_completion_d2_integrity_v1/d2_evidence_seal_v1')
OUTPUT=PUBLICATION/'artifacts/research/reviewer_round2_experiment_d_v1/d2_registered_analysis_v1'
GH=Path('/root/project/.mise-infra-tools-v1/gh')
GH_SHA='7469124f706944133d6a169691dd1c6c3511b12e85878d255e044e2948df4c9b'
FIXED_DEADLINE='2026-10-22T00:00:00Z'
FIT_SEEDS=(42,123,2026,3407,7777)
FACTORS=(1.0,.5,.25)
MATRIX_SHA='bd3ace3aee197e5fa0ca413bde2f543faab4d3785d25f4fd781f4e707a0663d5'
REVIEW_SHA='71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2'
SCOPE_SHA='49438af59b49e5e0d44e565fa8feaa4ab60d87226f869f940af709e0a074a8e7'
SEGMENTS=(
 (0,30,'40bb477a5fb5292cf7ab16d6348c2951046bc049bf4cd7a1eaea41e5ab602c6e','cd3ffd00023a07c95c6deca441c97ec5541356e5',Path('/root/project/.mise-d2-execution-workspace-v1/artifacts/research/reviewer_round2_experiment_d_v1/d2')),
 (30,641,'38df14c3f1e4a9d09b5669716e19b71381fca755044ab86ed220866ce647f352','7cb3b33cc58dfc5698fe1d8824f7793e73b22108',Path('/root/project/.mise-d2-recovery-workspace-v1/artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v1')),
 (641,900,'bff8b52fc966073e6ac743d1760f70de93640bddaed2f47c0b675d99b711f96b','b27d3ddc0620091d23be067fca9d02749f38b53c',Path('/root/project/.mise-d2-second-recovery-workspace-v1/artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v2')),
)
PERMISSIONS={'D2_effect_analysis':True,'execution_authorized':False,'scientific_analysis_authorized':False,'D1_effect_analysis':False,'D1_inference':False,'D2_execution':False,'D3_analysis':False,'training':False,'retries':False,'resume':False,'overwrite':False}
SCOPE={'environment_seeds':list(range(15001,15031)),'fit_seeds':list(FIT_SEEDS),'panels':['original','augmented'],'contrasts':list(FACTORS),'episodes':900,'original_retained':30,'first_recovery_retained':611,'second_recovery_retained':259,'models':10,'bootstrap_draws':10000,'bootstrap_seed':271828,'bootstrap_unit':'environment_seed','five_fits':'FIXED_EQUAL_WEIGHT_PANEL','statistical_role':'REGISTERED_SECONDARY_POINTWISE','B5_undetermined_preserved':3,'cpu_processes':1,'maximum_analysis_wall_seconds':900}
RUNTIME={'python':'3.12.3','PyYAML':'6.0.3','compute':'CPU_ONLY'}
BACKUP_EVIDENCE={'evidence_class':'AUTHOR_CONFIRMED_INSTITUTIONAL_BACKUP','existing_policy':{'path':str(SOURCE/'eval/research/reviewer_round2_d2_institutional_backup_policy_v2.json'),'bytes':2907,'sha256':'2b9d7bda9295a0642687ad9b0994b2f5445e682c798eefa424203a130eb7460d'},'author_confirmation':{'path':'/root/project/mise/artifacts/research/reviewer_round2_d1_final_readiness_v2/institutional_backup_author_confirmation.json','bytes':1648,'sha256':'fedc5922b02012fb5ef6df7da8f44c06309e7c66b1b3cb4e9f226a1acdb66bf9'},'historical_operation':'D2_SCIENTIFIC_CLOSED_LOOP_AFTER_ANNOTATION_FREEZE_ONLY','analysis_risk_acceptance_by_this_new_approval':True,'full_restore_PASS':False,'coverage':'NOT_INDEPENDENTLY_VERIFIED','freshness':'NOT_INDEPENDENTLY_VERIFIED','access_controls':'NOT_INDEPENDENTLY_VERIFIED','restoration':'NOT_INDEPENDENTLY_VERIFIED','analysis_output_coverage':'FUTURE_PENDING','historical_D1_D2_policy_changed':False}
FINALIZATION_ACCEPTANCE={'scope':'ANALYSIS_ELIGIBILITY_OF_900_FORENSICALLY_AND_SCHEMA_VERIFIED_EPISODES_ONLY','original_strict_terminal_status':'FAILED_PRESERVED_UNCHANGED','shutdown_finalization_exception':'PRESERVED_SEPARATELY_ACCEPTED_NOT_REPAIRED','independent_opaque_integrity_PASS_required':True,'independent_non_effect_schema_PASS_required':True,'readonly_exact_hash_evidence_seal_required':True,'historical_guard_pass_claimed':False,'original_failure_evidence_modified':False,'scientific_results_repaired_or_episodes_retried':False,'additional_execution_authorized':False,'D3_analysis_authorized':False}
FINALIZATION_ACCEPTANCE.update(proposal_record={'path':str(INPUT_ROOT.parent/'D2_finalization_exception_proposal_v1.json'),'bytes':5443,'sha256':'d84d23acc078d03d11f05c85f17389fe655edbb491a87e8ac32a685426bebc15'},proposed_exception_payload_sha256='8aa48dd053648936eda0008ab418528c42d63f56886465aae74f29a6bfe582ff')
PROVENANCE_KEYS={'frozen_protocol','model_registry','annotation_freeze','source_preflights','opaque_integrity_report','schema_integrity_report','original_supervisor_failure','old_automatic_verification_failure','old_observer_terminal_status','prefix_seal_manifests'}
IDENTITY_EXTRA={'purpose','protocol_sha256','scope_sha256','implementation_head'}
BASE_IDENTITY_KEYS={'operation','worker_index','authority_sha256','matrix_sha256','model_id','checkpoint_sha256','checkpoint_path','environment_seed','fit_seed','panel','contrast'}
MODELS={('original', 42): {'model_id': 'original_nonaugmented:seed_42', 'checkpoint': {'bytes': 45750680, 'path': 'artifacts/models/vla_planner_multiseed/seed_42/checkpoint.pt', 'sha256': '0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6'}}, ('augmented', 42): {'model_id': 'D2_augmented:seed_42', 'checkpoint': {'bytes': 45748785, 'path': 'artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented/seed_42/checkpoint.pt', 'sha256': 'a4a6e6b2048910ac1ee3f1b75a0bb132a6e322a7fe96c4a743656b6082066aab'}}, ('original', 123): {'model_id': 'original_nonaugmented:seed_123', 'checkpoint': {'bytes': 45750680, 'path': 'artifacts/models/vla_planner_multiseed/seed_123/checkpoint.pt', 'sha256': '8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347'}}, ('augmented', 123): {'model_id': 'D2_augmented:seed_123', 'checkpoint': {'bytes': 45748785, 'path': 'artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented/seed_123/checkpoint.pt', 'sha256': '22333d00b36d76ed6a0a14866ea73fb62b4313d2ee9458c66711b071f7a56b98'}}, ('original', 2026): {'model_id': 'original_nonaugmented:seed_2026', 'checkpoint': {'bytes': 45750680, 'path': 'artifacts/models/vla_planner_multiseed/seed_2026/checkpoint.pt', 'sha256': '6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98'}}, ('augmented', 2026): {'model_id': 'D2_augmented:seed_2026', 'checkpoint': {'bytes': 45748785, 'path': 'artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented/seed_2026/checkpoint.pt', 'sha256': '6c4dc062ec0be1e6c1004f537eafa6746ab5f518877c0929ee1b77b7ab328f6a'}}, ('original', 3407): {'model_id': 'original_nonaugmented:seed_3407', 'checkpoint': {'bytes': 45750680, 'path': 'artifacts/models/vla_planner_multiseed/seed_3407/checkpoint.pt', 'sha256': 'aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5'}}, ('augmented', 3407): {'model_id': 'D2_augmented:seed_3407', 'checkpoint': {'bytes': 45748785, 'path': 'artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented/seed_3407/checkpoint.pt', 'sha256': '40183b1794f7c0882d71c05a74de7c5a934822a928a964973472753a635d6f50'}}, ('original', 7777): {'model_id': 'original_nonaugmented:seed_7777', 'checkpoint': {'bytes': 45750680, 'path': 'artifacts/models/vla_planner_multiseed/seed_7777/checkpoint.pt', 'sha256': '1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22'}}, ('augmented', 7777): {'model_id': 'D2_augmented:seed_7777', 'checkpoint': {'bytes': 45748785, 'path': 'artifacts/models/reviewer_round2_experiment_d_v1/d2_augmented/seed_7777/checkpoint.pt', 'sha256': '62481e6bb3a2f3c546be65c15269bcdb491cfddc71d3da04d41def7f69ec3100'}}}
FROZEN_MODEL_REFERENCES_SHA='d86a1e82acd4777a1268bd862a77f16fcc7c9bd6d3d9690d351f65352dc16223'
PINNED_PROVENANCE={'frozen_protocol': (59149, '71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2'), 'model_registry': (1751902, '8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d'), 'annotation_freeze': (111624, '86b3cb5d5205b55b43f2e2b7d2c22527c9296d6298bcaf61c5a87ba661a4e9fe'), 'opaque_integrity_report': (7950, '4d77fa1dd2a166c495585543cb40bbfe4e3df0754436b31c8da7b31f216a7d7f'), 'schema_integrity_report': (96837, '72c94c449c3e3cf288c4616a539a720468df576af933394efa673115bc2dea78')}
FROZEN_SOURCES={'src/mise/__init__.py': '87fcfc7e4c5d060e04dc8d9aa19d7869030c5ecca23e9131ce9e5e2367d1031d', 'src/mise/planner.py': '30fe079b63faf76158f65d9771902da169189b915df269fa1912a725c718cc14', 'src/mise/scheduler.py': 'e91b003a30e5f2a300b0d783a3545a69eca1586587763421c1fb017f946dc038', 'src/mise/types.py': '1f33144eec9154999cf2b1bf39d4d5ec4d420e21f4e4c15d79873dcdb0b5c343', 'src/mise/reviewer_round2_d_analysis.py': '82c285f0ff28c6037ddf1e2652cb9798f82cea7896013321bb854f12d9d39340', 'src/mise/reviewer_round2_d_annotations.py': '32777a24eea4d34129bbf142d1c09588b0f919c559f8485634dcf76c4d165763', 'src/mise/reviewer_round2_d2_execution_runtime_v1.py': 'bdc8860498bfec65c99ce69b46bc0cbfc63b52c8e50d3b4a960a6a4d54405689', 'src/mise/reviewer_round2_d2_execution_authority_v1.py': 'c6e540db6385173fd154cdb0b3376eec64ae3f99efcd3a842b0e71f2a0bdd21e', 'scripts/run_vla_closed_loop_contrast.py': '264111c61e6ab4f99d9f5e550521e1000c654de1e688d55aa3361ae3a5f9c1bb'}

def decode_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result,'DUPLICATE_JSON_KEY');result[key]=value
        return result
    def nonfinite(value):raise ValueError('NONFINITE_JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)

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
    return decode_json(bound_bytes(entry, root=root, mode=mode))


def directory(path, mode):
    path = Path(path)
    require(path.resolve(strict=True) == path, 'SYMLINK_DIRECTORY_FORBIDDEN')
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == mode, 'DIRECTORY_MODE_CHANGED')


def validate_authorization(authority, approval, now):
    require(set(authority) == {'schema', 'status', 'payload', 'payload_sha256', 'approval', 'execution_authorized'},
            'AUTHORITY_FIELDS_CHANGED')
    require(authority['schema'] == 'mise.D2.registered-analysis-authority.v1'
            and authority['status'] == 'D2_ANALYSIS_ONLY_APPROVED'
            and authority['execution_authorized'] is False, 'D2_ONLY_AUTHORITY_REQUIRED')
    payload = authority['payload']
    require(set(payload) == {'schema', 'operation', 'source_workspace', 'source_commit', 'publication_workspace',
            'repository', 'remote', 'ref', 'sources', 'guard', 'input_seal', 'output_root',
            'deadline_utc', 'runtime', 'scope', 'permissions', 'backup_evidence', 'finalization_exception_acceptance', 'seal_verification'}, 'PAYLOAD_FIELDS_CHANGED')
    require(payload['schema'] == 'mise.D2.registered-analysis-payload.v1'
            and payload['operation'] == 'D2_EFFECT_ANALYSIS'
            and payload['source_workspace'] == str(SOURCE) and payload['source_commit'] == SOURCE_COMMIT
            and payload['publication_workspace'] == str(PUBLICATION)
            and payload['repository'] == REPOSITORY and payload['remote'] == 'research'
            and payload['ref'] == 'refs/heads/main' and payload['output_root'] == str(OUTPUT), 'SCOPED_OPERATION_CHANGED')
    same(payload['permissions'], PERMISSIONS, 'PERMISSIONS_CHANGED')
    same(payload['scope'], SCOPE, 'REGISTERED_SCOPE_CHANGED')
    same(payload['runtime'], RUNTIME, 'ANALYSIS_RUNTIME_POLICY_CHANGED')
    same(payload['backup_evidence'], BACKUP_EVIDENCE, 'SEPARATE_ANALYSIS_BACKUP_RISK_ACCEPTANCE_REQUIRED')
    same(payload['finalization_exception_acceptance'], FINALIZATION_ACCEPTANCE, 'EXPLICIT_NARROW_FINALIZATION_ACCEPTANCE_REQUIRED')
    require(payload['deadline_utc'] == FIXED_DEADLINE, 'FIXED_ANALYSIS_WINDOW_CHANGED')
    require(digest(payload) == authority['payload_sha256'], 'AUTHORITY_PAYLOAD_DIGEST_CHANGED')
    descriptor_shape(payload['guard'], absolute=False)
    require(payload['guard']['path'] == GUARD_REL, 'GUARD_PUBLICATION_PATH_CHANGED')
    descriptor_shape(payload['seal_verification'])
    require(payload['seal_verification']['path'] == str(INPUT_ROOT.parent / 'd2_evidence_seal_verification.json'), 'EXACT_SEAL_VERIFICATION_REQUIRED')
    descriptor_shape(payload['input_seal'])
    require(payload['input_seal']['path'] == str(INPUT_ROOT / 'MANIFEST.json'), 'INPUT_SEAL_PATH_CHANGED')
    descriptor_shape(authority['approval'], absolute=False)
    require(authority['approval']['path'] == APPROVAL_REL, 'APPROVAL_PUBLICATION_PATH_CHANGED')
    require(isinstance(payload['sources'], dict) and FROZEN_SOURCES.keys() == payload['sources'].keys(), 'FROZEN_SOURCE_BINDING_MISSING')
    for name, entry in payload['sources'].items():
        require(isinstance(entry, dict) and set(entry) == {'bytes', 'sha256'}, 'SOURCE_DESCRIPTOR_FIELDS_CHANGED')
        descriptor_shape({'path': name, **entry}, absolute=False)
        if name in FROZEN_SOURCES:
            require(entry['sha256'] == FROZEN_SOURCES[name], 'FROZEN_IMPLEMENTATION_CHANGED')
    require(set(approval) == {'schema', 'payload_sha256', 'explicit_author_approval', 'source_text_utf8_exact',
            'source_text_sha256', 'approved_at_utc', 'expires_at_utc', 'explicit_finalization_exception_acceptance', 'explicit_analysis_backup_risk_acceptance'}, 'APPROVAL_FIELDS_CHANGED')
    require(approval['schema'] == 'mise.D2.registered-analysis-author-approval.v1'
            and approval['explicit_author_approval'] is True
            and approval['explicit_finalization_exception_acceptance'] is True
            and approval['explicit_analysis_backup_risk_acceptance'] is True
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
    return decode_json(subprocess.run([str(GH), 'api', 'repos/' + REPOSITORY + suffix],
        env=clean_environment(), check=True, capture_output=True, timeout=30).stdout)


def verify_normal_CI(head):
    response = github_api('/actions/workflows/ci.yml/runs?head_sha=' + head + '&branch=main&event=push&per_page=100')
    matching = [run for run in response['workflow_runs'] if run.get('head_sha') == head
                and run.get('head_branch') == 'main' and run.get('event') == 'push'
                and run.get('path', '').split('@', 1)[0] == '.github/workflows/ci.yml']
    require(len(matching) == 1, 'ONE_EXACT_HEAD_NORMAL_CI_RUN_REQUIRED')
    run = matching[0]
    require(type(run['id']) is int and run['id'] > 0
            and run.get('run_attempt', 1) == 1 and run['status'] == 'completed' and run['conclusion'] == 'success', 'NORMAL_CI_NOT_SUCCESSFUL')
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


def registered_queue():
    return [dict(environment_seed=env, fit_seed=fit, panel=panel, contrast=factor)
            for env in range(15001, 15031) for fit in FIT_SEEDS
            for panel in ('original', 'augmented') for factor in FACTORS]


def validate_manifest(manifest):
    fields = {'schema', 'sealed_at_utc', 'status', 'entries', 'directories',
              'directory_mode', 'manifest_mode', 'payload_files', 'payload_bytes',
              'attempt_payload_files', 'scientific_episode_count', 'retained_original_count',
              'retained_first_recovery_count', 'second_recovery_count', 'inputs',
              'matrix_sha256', 'scope_sha256', 'original_strict_terminal_status',
              'analysis_eligibility', 'shutdown_metadata_change_cause',
              'backup_restoration_independently_verified', 'undetermined_B5_preserved',
              'checkpoint_binaries_copied', 'scientific_effects_computed',
              'new_local_copies_only', 'immutability_limit', 'descriptor_based_finalizer',
              'prior_local_staging_failure_preserved'}
    require(isinstance(manifest, dict) and set(manifest) == fields, 'EXACT_D2_SEAL_REQUIRED')
    require(manifest['schema'] == 'mise.D2.final-forensic-evidence-analysis-input-seal.v1'
            and manifest['status'] == 'SEALED_BYTES_VERIFIED_FINALIZATION_ACCEPTANCE_PENDING'
            and manifest['directory_mode'] == '0500' and manifest['manifest_mode'] == '0400',
            'D2_READONLY_SEAL_REQUIRED')
    same({key: manifest[key] for key in ('attempt_payload_files', 'scientific_episode_count',
         'retained_original_count', 'retained_first_recovery_count', 'second_recovery_count',
         'undetermined_B5_preserved')}, {'attempt_payload_files': 7211, 'scientific_episode_count': 900,
         'retained_original_count': 30, 'retained_first_recovery_count': 611,
         'second_recovery_count': 259, 'undetermined_B5_preserved': 3}, 'RETAINED_900_ACCOUNTING_CHANGED')
    require(manifest['matrix_sha256'] == MATRIX_SHA and manifest['scope_sha256'] == SCOPE_SHA
            and manifest['original_strict_terminal_status'] == 'FAILED_PRESERVED_UNCHANGED'
            and manifest['shutdown_metadata_change_cause'] == 'UNDETERMINED'
            and manifest['analysis_eligibility'] == 'PENDING_EXPLICIT_FINALIZATION_ACCEPTANCE_AND_SEPARATE_EFFECT_APPROVAL'
            and manifest['new_local_copies_only'] is True
            and all(manifest[k] is False for k in ('backup_restoration_independently_verified',
                'checkpoint_binaries_copied', 'scientific_effects_computed'))
            and isinstance(manifest['immutability_limit'], str) and manifest['immutability_limit'],
            'HONEST_FINALIZATION_AND_BACKUP_STATUS_REQUIRED')
    timestamp(manifest['sealed_at_utc'])
    entries = {}
    for row in manifest['entries']:
        require(set(row) == {'path', 'bytes', 'sha256', 'mode', 'source_path', 'role'}
                and row['mode'] == '0400' and isinstance(row['role'], str) and row['role'],
                'SEALED_ENTRY_FIELDS_CHANGED')
        source = Path(row['source_path'])
        require(source.is_absolute() and '..' not in source.parts
                and source.as_posix() == row['source_path'], 'INVALID_ORIGINAL_SOURCE_PATH')
        path = descriptor_shape({k: row[k] for k in ('path', 'bytes', 'sha256')}, absolute=False)
        require(path.parts and path.as_posix() not in ('MANIFEST.json', '.')
                and row['path'] not in entries, 'DUPLICATE_OR_SELF_REFERENTIAL_INPUT')
        entries[row['path']] = row
    require(type(manifest['payload_files']) is int and manifest['payload_files'] == len(entries)
            and type(manifest['payload_bytes']) is int
            and manifest['payload_bytes'] == sum(row['bytes'] for row in entries.values())
            and sum(row['role'] == 'original_attempt_evidence' for row in entries.values()) == 7211,
            'SEAL_PAYLOAD_ACCOUNTING_CHANGED')
    expected_dirs = {'.'}
    for name in entries:
        expected_dirs.update(parent.as_posix() for parent in Path(name).parents)
    require(len(manifest['directories']) == len(set(manifest['directories']))
            and set(manifest['directories']) == expected_dirs, 'INPUT_DIRECTORY_ACCOUNTING_CHANGED')
    inputs = manifest['inputs']
    require(set(inputs) == {'episodes', 'provenance', 'frozen_model_bindings_reference'},
            'D2_ONLY_INPUTS_REQUIRED')
    provenance = inputs['provenance']
    require(isinstance(provenance, dict) and PROVENANCE_KEYS <= provenance.keys(), 'PROVENANCE_MISSING')
    require(len(provenance['source_preflights']) == 3 and len(provenance['prefix_seal_manifests']) == 2,
            'ALL_THREE_ATTEMPT_PROVENANCE_REQUIRED')
    def check_descriptor(desc):
        path = descriptor_shape(desc)
        require(path.is_relative_to(INPUT_ROOT), 'INPUT_ESCAPES_SEALED_ROOT')
        name = path.relative_to(INPUT_ROOT).as_posix()
        require(name in entries, 'INPUT_NOT_IN_SEAL')
        same({k: desc[k] for k in ('bytes', 'sha256')},
             {k: entries[name][k] for k in ('bytes', 'sha256')}, 'INPUT_DESCRIPTOR_DIFFERS_FROM_SEAL')
        return entries[name]
    for value in provenance.values():
        for desc in value if isinstance(value, list) else [value]:
            check_descriptor(desc)
    for top_key, provenance_key in (('descriptor_based_finalizer', 'seal_finalizer'),
                                    ('prior_local_staging_failure_preserved', 'seal_staging_failure')):
        desc = manifest[top_key]
        descriptor_shape(desc)
        entry = check_descriptor(provenance[provenance_key])
        require(entry['source_path'] == desc['path'], 'FINALIZER_PROVENANCE_SOURCE_CHANGED')
        same({k: desc[k] for k in ('bytes', 'sha256')},
             {k: entry[k] for k in ('bytes', 'sha256')}, 'FINALIZER_PROVENANCE_BYTES_CHANGED')
    check_descriptor(provenance['seal_finalizer_review'])
    for name, (size, sha) in PINNED_PROVENANCE.items():
        desc = provenance[name]
        require(desc['bytes'] == size and desc['sha256'] == sha, 'FROZEN_PROVENANCE_CHANGED')
    require(digest(inputs['frozen_model_bindings_reference']) == FROZEN_MODEL_REFERENCES_SHA,
            'ALL_THIRTY_FROZEN_MODEL_REFERENCES_CHANGED')
    queue = registered_queue()
    require(digest(queue) == MATRIX_SHA, 'REGISTERED_MATRIX_CHANGED')
    episodes = inputs['episodes']
    require(isinstance(episodes, list) and len(episodes) == 900, 'EXACT_900_EPISODES_REQUIRED')
    paths = set()
    for index, item in enumerate(episodes):
        require(set(item) == {'worker_index', 'identity', 'result', 'completion', 'parent_exit'}
                and type(item['worker_index']) is int and item['worker_index'] == index,
                'ORDERED_EXACT_WORKER_ASSIGNMENT_REQUIRED')
        selected = item['identity']
        require(set(selected) == BASE_IDENTITY_KEYS | IDENTITY_EXTRA, 'EXACT_SELECTED_IDENTITY_REQUIRED')
        segment = next(value for value in SEGMENTS if value[0] <= index < value[1])
        assignment = queue[index]
        model = MODELS[(assignment['panel'], assignment['fit_seed'])]
        expected = dict(assignment, operation='D2_SCIENTIFIC_CLOSED_LOOP_AFTER_ANNOTATION_FREEZE_ONLY',
            worker_index=index, authority_sha256=segment[2], matrix_sha256=MATRIX_SHA,
            model_id=model['model_id'], checkpoint_sha256=model['checkpoint']['sha256'],
            checkpoint_path=model['checkpoint']['path'], purpose='SCIENTIFIC',
            protocol_sha256=REVIEW_SHA, scope_sha256=SCOPE_SHA, implementation_head=segment[3])
        same(selected, expected, 'ASSIGNED_MODEL_OR_SEGMENT_IDENTITY_CHANGED')
        for key in ('result', 'completion', 'parent_exit'):
            desc = item[key]; entry = check_descriptor(desc)
            require(desc['path'] not in paths and entry['role'] == 'original_attempt_evidence'
                    and entry['source_path'] == str(segment[4] / f'worker_{index:06d}' / (key + '.json')),
                    'CANONICAL_EPISODE_PROVENANCE_CHANGED')
            paths.add(desc['path'])
    return entries, expected_dirs


def verify_seal_receipt(payload, manifest):
    receipt = bound_json(payload['seal_verification'], mode=0o600)
    require(receipt['schema'] == 'mise.D2.final-forensic-seal-verification.v1'
            and receipt['status'] == 'PASS_EXACT_LOCAL_SEAL_BYTES_AND_MODES'
            and receipt['manifest'] == payload['input_seal']
            and receipt['payload_files'] == manifest['payload_files']
            and receipt['payload_bytes'] == manifest['payload_bytes']
            and receipt['all_files_mode'] == '0400' and receipt['all_directories_mode'] == '0500'
            and all(receipt[k] is True for k in ('source_files_unchanged_during_and_after_copy',
                'source_modes_not_modified', 'full_byte_readback_after_sealing'))
            and all(receipt[k] is False for k in ('scientific_effects_computed',
                'scientific_execution_or_retry', 'external_backup_transfer'))
            and receipt['original_strict_terminal_status'] == 'FAILED_PRESERVED_UNCHANGED',
            'GENUINE_SEAL_READBACK_PROOF_REQUIRED')
    return receipt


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
    raw = read_bytes(PUBLICATION / AUTHORITY_REL, mode=0o600)
    require(hashlib.sha256(raw).hexdigest() == authority_sha256, 'AUTHORITY_BYTES_CHANGED')
    authority = decode_json(raw)
    approval_raw = bound_bytes(authority['approval'], root=PUBLICATION, mode=0o600)
    approval = decode_json(approval_raw)
    payload = validate_authorization(authority, approval, time.time())
    head, ci = verify_publication(raw, approval_raw, payload)
    verify_runtime_and_sources(payload)
    # Existing D2 backup policy governs execution only. This new analysis approval
    # must separately accept the same honestly unverified backup limitations.
    bound_bytes(payload['backup_evidence']['existing_policy'])
    bound_bytes(payload['backup_evidence']['author_confirmation'], mode=0o400)
    # This admission reads seal metadata only; episode payloads are opened only
    # after the actual separate author approval and exclusive single-attempt claim.
    manifest = bound_json(payload['input_seal'], mode=0o400)
    validate_manifest(manifest)
    seal_receipt = verify_seal_receipt(payload, manifest)
    exception = bound_json(FINALIZATION_ACCEPTANCE['proposal_record'], mode=0o600)
    require(exception['schema'] == 'mise.D2.forensic-finalization-exception-proposal.v1'
            and exception['status'] == 'PROPOSED_NOT_APPROVED'
            and digest(exception['payload']) == exception['payload_sha256']
            == FINALIZATION_ACCEPTANCE['proposed_exception_payload_sha256']
            and exception['payload']['evidence_analysis_input_seal_manifest'] == payload['input_seal']
            and exception['payload']['seal_readback_verification'] == payload['seal_verification']
            and exception['payload']['strict_original_terminal_status_remains'] == 'FAILED_PRESERVED_UNCHANGED'
            and exception['payload']['this_proposal_itself_authorizes_execution_or_analysis'] is False,
            'CONCRETE_FINALIZATION_PROPOSAL_BINDING_REQUIRED')
    require(timestamp(seal_receipt['verified_at_utc']) <= timestamp(approval['approved_at_utc']), 'VERIFIED_SEAL_MUST_PRECEDE_APPROVAL')
    require(timestamp(manifest['sealed_at_utc']) <= timestamp(approval['approved_at_utc']),
            'INPUT_SNAPSHOT_MUST_PRECEDE_APPROVAL')
    require(not os.path.lexists(OUTPUT), 'OUTPUT_EXISTS_NO_RETRY_OR_RESUME')
    require(shutil.disk_usage(PUBLICATION).free >= 100_000_000, 'ANALYSIS_OUTPUT_STORAGE_UNAVAILABLE')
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


def normalize_actual_episode(item, episode, completion, parent_exit, validator):
    """Adapt only independently bound flat episode data; no scientific repair."""
    selected = item['identity']
    base = {key: selected[key] for key in BASE_IDENTITY_KEYS}
    same(completion.get('identity'), base, 'COMPLETION_IDENTITY_CHANGED')
    same(parent_exit.get('identity'), base, 'PARENT_EXIT_IDENTITY_CHANGED')
    require(completion.get('status') == 'COMPLETE'
            and type(completion.get('episode_count')) is int and completion['episode_count'] == 1
            and completion.get('cleanup') == 'CLOSED_ON_NORMAL_RETURN', 'COMPLETED_EPISODE_REQUIRED')
    same(completion.get('result'), {'filename': 'result.json',
         'bytes': item['result']['bytes'], 'sha256': item['result']['sha256']},
         'COMPLETION_RESULT_BINDING_CHANGED')
    require(parent_exit.get('status') == 'GENERATED'
            and type(parent_exit.get('exit_code')) is int and parent_exit['exit_code'] == 0
            and type(parent_exit.get('worker_pid')) is int and parent_exit['worker_pid'] > 0
            and parent_exit.get('worker_reaped') is True and parent_exit.get('timed_out') is False
            and parent_exit.get('completion_verified') is True and parent_exit.get('no_retry') is True
            and parent_exit.get('cleanup_errors') == [] and parent_exit.get('error_class') is None
            and type(parent_exit.get('wall_seconds')) in (int, float)
            and math.isfinite(parent_exit['wall_seconds']) and parent_exit['wall_seconds'] >= 0,
            'REAPED_COMPLETE_UNRETRIED_WORKER_REQUIRED')
    verified = parent_exit.get('verified')
    require(isinstance(verified, dict)
            and set(verified) == {'claim.json', 'started.json', 'completion.json', 'result.json'},
            'PARENT_VERIFIED_BINDINGS_REQUIRED')
    for sha in verified.values():
        require(isinstance(sha, str) and len(sha) == 64
                and all(c in '0123456789abcdef' for c in sha), 'INVALID_PARENT_VERIFIED_HASH')
    require(verified['result.json'] == item['result']['sha256']
            and verified['completion.json'] == item['completion']['sha256'],
            'PARENT_VERIFIED_RESULT_OR_COMPLETION_CHANGED')
    require(episode.get('environment_closed_before_publication') is True
            and episode.get('executor_source_sha256') == FROZEN_SOURCES['scripts/run_vla_closed_loop_contrast.py'],
            'FROZEN_EXECUTOR_OR_CLEANUP_CHANGED')
    require(validator(episode, selected) is True, 'FROZEN_EPISODE_SCHEMA_DID_NOT_PASS')
    # The frozen estimator expects COMPLETED, whereas the frozen worker writes
    # GENERATED. This explicit view retains the original lifecycle and identities.
    return {**selected, 'generation_status': 'COMPLETED',
            'raw_worker_generation_status': episode['generation_status'],
            'success': episode['success'], 'controller_done': episode['controller_done'],
            'independent_full_task_success': episode['independent_full_task_success'],
            'controller_failure': episode.get('controller_failure'),
            'control_steps': episode['control_steps'], 'decisions': episode['decisions'],
            'worker_wall_seconds': parent_exit['wall_seconds'], 'parent_exit_verified': True}


def validate_integrity_provenance(manifest):
    provenance = manifest['inputs']['provenance']
    opaque = bound_json(provenance['opaque_integrity_report'], mode=0o400)
    schema = bound_json(provenance['schema_integrity_report'], mode=0o400)
    require(opaque['schema'] == 'mise.D2.forensic-scientific-data-integrity.v1'
            and opaque['status'] == 'PASS_D2_DATA_INTEGRITY_SHUTDOWN_EXCEPTION_UNRESOLVED'
            and opaque['completed_workers'] == opaque['verified_scientific_results'] == 900
            and opaque['verified_combined_files'] == 7211
            and opaque['retained_original_workers'] == 30
            and opaque['retained_first_recovery_workers'] == 611
            and opaque['new_completed_workers'] == 259
            and opaque['annotation_freeze_payloads_verified'] == 491
            and opaque['undetermined_B5_preserved'] == 3
            and opaque['global_annotation_complete'] is False
            and opaque['model_checkpoint_identities_verified'] == 30
            and opaque['original_strict_terminal_verification'] == 'FAILED_PRESERVED_UNCHANGED'
            and opaque['scientific_effects_computed'] is False
            and opaque['backup_restoration_independently_verified'] is False,
            'FULL_FORENSIC_INTEGRITY_PASS_REQUIRED')
    require(schema['schema'] == 'mise.D2.non-effect-result-schema-integrity.v1'
            and schema['status'] == 'PASS_900_NON_EFFECT_SCHEMA_VALIDATED'
            and schema['assigned_count'] == schema['schema_pass_count'] == 900
            and schema['failure_count'] == 0 and schema['failures'] == []
            and schema['scientific_effects_computed'] is False
            and schema['endpoint_values_success_counts_gate_counts_rates_pair_effects_or_intervals_emitted'] is False
            and schema['scientific_execution_or_data_repair'] is False
            and schema['original_strict_terminal_status'] == 'FAILED_RETAINED',
            'FULL_SCHEMA_INTEGRITY_PASS_REQUIRED')
    freeze = bound_json(provenance['annotation_freeze'], mode=0o400)
    require(freeze['entry_count'] == 491 and freeze['unresolved_preserved'] == 3
            and freeze['global_annotation_complete'] is False, 'THREE_B5_UNDETERMINED_MUST_REMAIN')
    for index, desc in enumerate(provenance['source_preflights']):
        preflight = bound_json(desc, mode=0o400)
        require(preflight['head'] == SEGMENTS[index][3]
                and preflight['authority_sha256'] == SEGMENTS[index][2]
                and preflight['matrix_sha256'] == MATRIX_SHA and preflight['scope_sha256'] == SCOPE_SHA,
                'HISTORICAL_ATTEMPT_PROVENANCE_CHANGED')
        models = {(m['panel'], m['fit_seed']): {'model_id': m['model_id'], 'checkpoint': m['checkpoint']}
                  for m in preflight['preparation']['models']}
        same(sorted((str(k), v) for k, v in models.items()),
             sorted((str(k), v) for k, v in MODELS.items()), 'FROZEN_TEN_MODEL_SELECTION_CHANGED')


def load_analysis_records(manifest):
    # No call to this function occurs until separate approval, fresh admission,
    # successful private publication/normal CI and an exclusive one-attempt claim.
    validate_manifest(manifest)
    validate_integrity_provenance(manifest)
    sys.path.insert(0, str(SOURCE / 'src'))
    from mise import reviewer_round2_d_analysis as frozen
    from mise import reviewer_round2_d2_execution_runtime_v1 as lifecycle
    for module, relative in ((frozen, 'src/mise/reviewer_round2_d_analysis.py'),
            (lifecycle, 'src/mise/reviewer_round2_d2_execution_runtime_v1.py'),
            (lifecycle.authority, 'src/mise/reviewer_round2_d2_execution_authority_v1.py')):
        require(Path(module.__file__).resolve() == SOURCE / relative, 'FROZEN_IMPORT_ORIGIN_CHANGED')
    rows = []
    for item in manifest['inputs']['episodes']:
        rows.append(normalize_actual_episode(item,
            bound_json(item['result'], mode=0o400), bound_json(item['completion'], mode=0o400),
            bound_json(item['parent_exit'], mode=0o400), lifecycle.validate_episode))
    require(len(rows) == 900, 'ALL_ASSIGNED_EPISODES_REQUIRED')
    return frozen, rows


def describe_d2(rows):
    """Prespecified descriptive accounting only; no extra tests or intervals."""
    index = {(r['environment_seed'], r['fit_seed'], r['panel'], r['contrast']): r for r in rows}
    require(len(index) == len(rows) == 900, 'DESCRIPTIVE_EXACT_ACCOUNTING_REQUIRED')
    successes, pairs, per_environment_pairs, gates = [], [], [], []
    for factor in FACTORS:
        for fit in FIT_SEEDS:
            transitions = Counter()
            for env in SCOPE['environment_seeds']:
                original = index[env, fit, 'original', factor]['success']
                augmented = index[env, fit, 'augmented', factor]['success']
                transition = ('both_success' if original and augmented else 'augmented_only_success'
                              if augmented else 'original_only_success' if original else 'both_failure')
                transitions[transition] += 1
                per_environment_pairs.append({'environment_seed': env, 'fit_seed': fit,
                    'contrast': factor, 'transition': transition})
            counts = {k: transitions[k] for k in ('both_success', 'augmented_only_success',
                       'original_only_success', 'both_failure')}
            pairs.append({'fit_seed': fit, 'contrast': factor, 'assigned_pairs': 30,
                'known_pairs': sum(counts.values()), 'unknown_pairs': 0, **counts,
                'paired_difference_pp': 100 * (counts['augmented_only_success'] - counts['original_only_success']) / 30})
            for panel in ('original', 'augmented'):
                records = [index[env, fit, panel, factor] for env in SCOPE['environment_seeds']]
                count = sum(r['success'] for r in records)
                successes.append({'fit_seed': fit, 'panel': panel, 'contrast': factor,
                    'assigned_episodes': 30, 'known_episodes': 30, 'unknown_episodes': 0,
                    'successes': count, 'failures': 30 - count, 'success_rate': count / 30})
                reasons, boundaries, accepted = Counter(), Counter(), Counter()
                for record in records:
                    for decision in record['decisions']:
                        if decision['accepted']:
                            accepted[str(decision.get('acceptance_reason', 'UNCLASSIFIED_PRESERVED'))] += 1
                        else:
                            reason = decision.get('rejection_reason')
                            reasons[reason if reason in ('class_zero_wait', 'illegal_phase')
                                    else 'UNCLASSIFIED_PRESERVED'] += 1
                            boundaries[str(decision.get('expected_phase', 'UNCLASSIFIED_PRESERVED'))] += 1
                gates.append({'fit_seed': fit, 'panel': panel, 'contrast': factor,
                    'assigned_episodes': 30, 'observed_decisions': sum(len(r['decisions']) for r in records),
                    'rejection_causes': dict(sorted(reasons.items())),
                    'first_rejection_expected_phase_counts': dict(sorted(boundaries.items())),
                    'acceptance_routes': dict(sorted(accepted.items())),
                    'episodes_with_rejection': sum(any(not d['accepted'] for d in r['decisions']) for r in records)})
    return {'schema': 'mise.D2.registered-descriptive-accounting.v1',
        'status': 'COMPLETE_ALL_900_KNOWN_NO_EXCLUSIONS', 'success_rates_per_fit': successes,
        'paired_transitions_per_fit': pairs, 'paired_transitions_per_environment': per_environment_pairs,
        'observed_gate_causes': gates,
        'clean_behavior_tradeoff': {'success_rates': [r for r in successes if r['contrast'] == 1.0],
            'paired_transitions': [r for r in pairs if r['contrast'] == 1.0]},
        'uncertainty': 'No additional intervals or tests; registered paired estimator supplies pointwise uncertainty.',
        'interpretation': 'Observed gate rejection causes are descriptive; they do not establish internal mechanism or causal mediation.',
        'post_rejection_decisions_inferred': False, 'B5_undetermined_preserved': 3,
        'original_episodes_or_annotations_modified': False}


def execute_claimed(authority, manifest, head, authority_sha256, ci):
    payload = authority['payload']
    deadline = min(timestamp(payload['deadline_utc']), time.time() + 900)
    require(time.time() < deadline, 'APPROVED_DEADLINE_REACHED')
    require(OUTPUT.parent.is_dir(), 'PREPARED_OUTPUT_PARENT_REQUIRED')
    directory(OUTPUT.parent, 0o700)
    os.mkdir(OUTPUT, 0o700)  # An existing directory consumes or blocks the one permitted attempt.
    started = utc()
    write_new(OUTPUT / 'claim.json', {'schema': 'mise.D2.registered-analysis-claim.v1',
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
        result = frozen.analyze_d2(rows, assigned_sources=tuple(SCOPE['environment_seeds']),
            draws=10000, synthetic=False)
        require(result['schema'] == 'mise.D.d2.analysis.v1' and result['synthetic_fixture'] is False,
                'REGISTERED_RESULT_SCHEMA_CHANGED')
        result['registered_descriptive_outputs'] = describe_d2(rows)
        result['preserved_finalization_exception_acceptance'] = payload['finalization_exception_acceptance']
        result['input_seal'] = payload['input_seal']
        verify_runtime_and_sources(payload)
        require(time.time() < deadline, 'APPROVED_DEADLINE_REACHED')
        artifact = write_new(OUTPUT / 'result.json', result)
        write_new(OUTPUT / 'completion.json', {'schema': 'mise.D2.registered-analysis-completion.v1',
            'status': 'COMPLETE_REQUIRES_INDEPENDENT_VERIFICATION', 'finished_at_utc': utc(),
            'result': artifact, 'authority_sha256': authority_sha256,
            'payload_sha256': authority['payload_sha256'], 'publication_commit': head, 'normal_CI': ci,
            'input_seal': payload['input_seal'], 'frozen_estimator_unchanged': True,
            'new_inference_or_D1_D3_training_or_episodes_performed': False, 'no_retry_resume_overwrite': True})
    except BaseException as exc:
        signal.setitimer(signal.ITIMER_REAL, 0)
        write_new(OUTPUT / 'stopped.json', {'schema': 'mise.D2.registered-analysis-stop.v1',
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
