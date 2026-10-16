"""Sequential, private annotation-first adapters around unchanged scientific code.

No scientific modules are imported until the independent child admission. D1
reuses frozen inference code objects in an isolated namespace; only authority,
historical seal identity and private publication are adapted. D2 calls the
unchanged frozen episode executor. No retry, subset, resume or analysis API.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import resource
import secrets
import subprocess
import sys
import time
import types

from . import reviewer_round2_d_execution_readiness_v1 as guard
from . import reviewer_round2_d2_execution_runtime_v1 as lifecycle

EVALUATOR = 'scripts/run_vla_closed_loop_contrast.py'
MODELS_SOURCE = 'src/mise/learning/reviewer_round2_d_models.py'


def identity(permit, index):
    model = guard.worker_model(permit, index)
    result = {'operation': permit['operation'], 'worker_index': index,
              'authority_sha256': permit['authority_sha256'], 'matrix_sha256': permit['matrix_sha256'],
              'model_id': model['model_id'], 'checkpoint_sha256': model['checkpoint']['sha256'],
              'checkpoint_path': model['checkpoint']['path']}
    if permit['operation'] == guard.D2:
        result.update(guard.queue(guard.D2, permit['preparation'])[index])
    return result


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cell_directory(output, index):
    return Path(output) / f'worker_{index:06d}'


def verify_predecessors(output, permit, count, *, parent_pid):
    total = guard.worker_count(permit['operation'])
    guard.require(type(count) is int and 0 <= count <= total, 'Invalid predecessor population')
    guard.require(not (output / 'run-stopped.json').exists() and not (output / 'run-completed.json').exists(),
                  'Run is already stopped or completed')
    started = lifecycle.read_private(output / 'run-started.json')
    guard.require(started['parent_pid'] == parent_pid and started['authority_sha256'] == permit['authority_sha256']
                  and started['matrix_sha256'] == permit['matrix_sha256'] and started['workers'] == total
                  and started['preflight_sha256'] == _sha(output / 'preflight.json'), 'Run identity changed')
    guard.same(lifecycle.read_private(output / 'preflight.json'), permit, 'Preflight differs')
    events = output / 'events'
    expected = [f'{number:06d}.json' for number in range(count)]
    guard.require(sorted(path.name for path in events.iterdir()) == expected, 'Missing, skipped or extra predecessor event')
    allowed_directories = {'events'} | {f'worker_{number:06d}' for number in range(min(count + 1, total))}
    actual = {path.name for path in output.iterdir() if path.is_dir()}
    guard.require(actual <= allowed_directories and {'events'} | {f'worker_{number:06d}' for number in range(count)} <= actual,
                  'Unexpected, reordered or missing worker directory')
    previous = None
    for number in range(count):
        event = lifecycle.read_private(events / f'{number:06d}.json')
        guard.require(event['worker_index'] == number and event['previous_sha256'] == previous, 'Event chain changed')
        directory = _cell_directory(output, number)
        guard.require(not any((directory / name).exists() for name in
                              ('failure.json', 'technical_timeout.json', 'parent_interrupted.json')),
                      'Predecessor failure evidence prevents completion')
        parent = lifecycle.verify_file(directory, event['parent_exit'])
        guard.same(parent['identity'], identity(permit, number), 'Predecessor identity changed')
        guard.require(parent['status'] == 'GENERATED' and parent['worker_reaped'] is True
                      and parent['exit_code'] == 0 and parent['timed_out'] is False
                      and parent['completion_verified'] is True and not parent['cleanup_errors'],
                      'Predecessor lacks successful cleanup and reaping')
        verified = parent['verified']
        for name in ('claim.json', 'started.json', 'completion.json', 'result.json'):
            lifecycle.read_private(directory / name)
            guard.require(_sha(directory / name) == verified[name], 'Predecessor artifact changed')
        guard.require(set(parent['logs']) == {'stdout.log', 'stderr.log'}, 'Raw predecessor logs absent')
        for name, description in parent['logs'].items():
            guard.same(lifecycle.log_descriptor(directory / name), description, 'Predecessor log changed')
        previous = _sha(events / f'{number:06d}.json')
    return previous


def validate_d1_result(result, permit, index):
    model = guard.worker_model(permit, index)
    guard.require(result.get('schema') == 'mise.D.boundary.predictions.v1' and result.get('purpose') == 'SCIENTIFIC',
                  'D1 output schema/purpose changed')
    guard.require(result['model']['cell'] == model['family'] and result['model']['fit_seed'] == model['fit_seed']
                  and result['model']['checkpoint_sha256'] == model['checkpoint']['sha256'], 'D1 model identity changed')
    rows = result['records']
    expected = guard.queue(guard.D1, permit['preparation'])[index * 1000:(index + 1) * 1000]
    guard.require(len(rows) == len(expected) == 1000, 'D1 shard must contain exactly 1000 predictions')
    for row, assignment in zip(rows, expected, strict=True):
        for key in ('record_id', 'source_seed', 'boundary', 'assignment', 'contrast', 'checkpoint_sha256'):
            guard.same(row.get(key), assignment[key], 'D1 prediction ordering/assignment changed')
        guard.require(row.get('cell') == model['family'] and row.get('fit_seed') == model['fit_seed']
                      and row.get('command') == 'Set the table.', 'D1 prediction family/command changed')
    return True


def _isolated_d1_namespace(frozen, revalidate, publisher):
    """Reuse exact function bytecode without changing the imported frozen module."""
    namespace = dict(vars(frozen))
    for name, value in vars(frozen).items():
        if isinstance(value, types.FunctionType) and value.__module__ == frozen.__name__:
            copy = types.FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            copy.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = copy
    methods = {}
    for name, value in vars(frozen.DRuntime).items():
        if isinstance(value, types.FunctionType):
            copy = types.FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            copy.__kwdefaults__ = value.__kwdefaults__
            methods[name] = copy
    namespace['DRuntime'] = type('AnnotationFirstDRuntime', (), methods)
    namespace['revalidate'] = revalidate
    namespace['write_new'] = publisher
    return namespace


def run_d1_science(permit, index, directory):
    # Admission and selected-registry binding precede this import and any load.
    from .learning import reviewer_round2_d_models as frozen
    model = guard.worker_model(permit, index)
    root = Path(permit['root'])
    guard.hash_bound({'path': MODELS_SOURCE, 'sha256': permit['document']['source_sha256'][MODELS_SOURCE],
                      'bytes': guard.checked_path(MODELS_SOURCE, root).stat().st_size}, root)
    legacy_permit = frozen.ModelPermit('inference', 'scientific',
        guard.checked_path(permit['preparation']['bindings']['historical_stage1_authority']['path'], root),
        directory / 'result.json', 'd1', guard.COLLECTION_SHA)
    def revalidate(candidate, operation=None):
        guard.require(candidate is legacy_permit and operation in (None, 'inference'), 'Unexpected inference permit')
        # Whole operational admission ran immediately before this function.
        # Repeat immutable authority identity on every model runtime boundary.
        guard.require(_sha(guard.checked_path(guard.AUTHORITIES[guard.D1], root)) == permit['authority_sha256'],
                      'Inference authority changed')
        guard.require(_sha(candidate.protocol) == guard.COLLECTION_SHA, 'Historical seal bridge changed')
    def publish(path, value):
        guard.require(Path(path) == directory / 'result.json', 'D1 publication escaped assigned worker')
        return lifecycle.write_new(path, value)
    namespace = _isolated_d1_namespace(frozen, revalidate, publish)
    result = namespace['infer_boundary'](legacy_permit,
        guard.checked_path(permit['preparation']['bindings']['final_test_manifest']['path'], root),
        guard.checked_path(model['checkpoint']['path'], root), model['checkpoint']['sha256'], device='cuda',
        original=model['family'] == 'original_nonaugmented')
    validate_d1_result(result, permit, index)
    guard.hash_bound(model['checkpoint'], root)
    return {'result': {'filename': 'result.json', **lifecycle.log_descriptor(directory / 'result.json')},
            'cleanup': 'PROCESS_EXIT_REQUIRED', 'prediction_count': 1000}


def run_d2_science(permit, index, directory):
    import torch
    from run_vla_closed_loop_contrast import evaluate_episode
    from .learning.vla_runtime import TorchVLAPlanner
    import yaml
    guard.require(torch.cuda.is_available() and torch.cuda.is_bf16_supported(including_emulation=False)
                  and torch.version.cuda == '13.0', 'Frozen CUDA/native BF16 unavailable')
    torch.set_num_threads(1)
    root = Path(permit['root'])
    model = guard.worker_model(permit, index)
    cell = guard.queue(guard.D2, permit['preparation'])[index]
    policy = TorchVLAPlanner(guard.checked_path(model['checkpoint']['path'], root), device='cuda')
    severity = {1.0: 'clean', 0.5: 'moderate', 0.25: 'strong'}[cell['contrast']]
    variant = f"D_{cell['panel']}_{cell['fit_seed']}_{severity}"
    adapter = {'variants': {variant: {'model_seed': cell['fit_seed'], 'severity': severity}},
               'population': {'control_step_budget': 7500},
               'outputs': {'visualization': str(directory.relative_to(root))}}
    original = yaml.safe_load(guard.checked_path('eval/research/vla_ood_protocol.yaml', root).read_text())
    result = evaluate_episode(cell['environment_seed'], variant, adapter, original,
        guard.checked_path('assets/generated/mise_full_task.xml', root), policy, 'cuda')
    guard.hash_bound(model['checkpoint'], root)
    selected_identity = {**identity(permit, index), 'purpose': 'SCIENTIFIC', 'protocol_sha256': guard.REVIEW_SHA,
                         'scope_sha256': permit['scope_sha256'], 'implementation_head': permit['head']}
    source_sha = permit['document']['source_sha256'][EVALUATOR]
    result.update(selected_identity)
    result.update(generation_status='GENERATED', environment_closed_before_publication=True,
        executor_source_sha256=source_sha,
        cleanup={'status': 'CLOSED_ON_NORMAL_RETURN',
                 'proof': 'FROZEN_EXECUTOR_RETURNED_AFTER_AUDIT_AND_ENV_CLOSE_FINALLY',
                 'executor_source_sha256': source_sha}, worker_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if result.get('evaluation') is None:
        result['evaluator_snapshot_status'] = 'NO_PHYSICS_STEPS_NO_EVALUATOR_UPDATE'
    lifecycle.validate_episode(result, selected_identity)
    saved = lifecycle.write_new(directory / 'result.json', result)
    return {'result': saved, 'cleanup': 'CLOSED_ON_NORMAL_RETURN', 'episode_count': 1}


def verify_completion(directory, permit, index, *, parent_pid, child_pid):
    guard.require(not any((directory / name).exists() for name in ('failure.json', 'technical_timeout.json', 'parent_interrupted.json')),
                  'Worker failure marker prevents completion')
    expected = identity(permit, index)
    claim = lifecycle.read_private(directory / 'claim.json')
    started = lifecycle.read_private(directory / 'started.json')
    completion = lifecycle.read_private(directory / 'completion.json')
    for value in (claim, started, completion):
        guard.same(value['identity'], expected, 'Worker result identity differs from claim')
    guard.require(claim['parent_pid'] == parent_pid and claim['no_retry'] is True
                  and started['parent_pid'] == parent_pid and started['pid'] == child_pid
                  and completion['status'] == 'COMPLETE', 'Worker parent/start/completion mismatch')
    result = lifecycle.verify_file(directory, completion['result'])
    if permit['operation'] == guard.D1:
        validate_d1_result(result, permit, index)
        guard.require(completion['prediction_count'] == 1000 and completion['cleanup'] == 'PROCESS_EXIT_REQUIRED',
                      'D1 accounting/cleanup mismatch')
    else:
        selected_identity = {**expected, 'purpose': 'SCIENTIFIC', 'protocol_sha256': guard.REVIEW_SHA,
                             'scope_sha256': permit['scope_sha256'], 'implementation_head': permit['head']}
        lifecycle.validate_episode(result, selected_identity)
        guard.require(completion['episode_count'] == 1 and completion['cleanup'] == 'CLOSED_ON_NORMAL_RETURN',
                      'D2 environment close evidence absent')
    return {name: _sha(directory / name) for name in ('claim.json', 'started.json', 'completion.json', 'result.json')}


def run_worker(permit, index, output):
    """Every spawn, timeout and interruption retains logs and a parent exit."""
    expires = guard.utc(permit['reservation_expires_at_utc'])
    remaining = (expires - datetime.now(timezone.utc)).total_seconds()
    guard.require(remaining >= 900, 'Full worker deadline does not fit the approved reservation')
    directory = _cell_directory(output, index)
    lifecycle.private_directory(directory, create=True)
    expected = identity(permit, index)
    lifecycle.write_new(directory / 'claim.json', {'identity': expected, 'parent_pid': os.getpid(), 'no_retry': True})
    read_fd = write_fd = None
    process = None
    error = None
    timed_out = False
    cleanup_errors = []
    verified = None
    began = time.monotonic()
    def cleanup():
        if process is not None:
            try:
                lifecycle.reap(process, terminate=process.poll() is None)
            except BaseException as exc:
                cleanup_errors.append(type(exc).__name__)
    try:
        read_fd, write_fd = os.pipe()
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        with os.fdopen(os.open(directory / 'stdout.log', flags, 0o600), 'wb') as out, \
                os.fdopen(os.open(directory / 'stderr.log', flags, 0o600), 'wb') as err:
            command = [sys.executable, str(guard.checked_path(guard.WORKERS[permit['operation']], Path(permit['root']))),
                       '--worker-index', str(index), '--parent-pipe-fd', str(read_fd)]
            process = subprocess.Popen(command, cwd=permit['root'], stdout=out, stderr=err,
                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONHASHSEED': '0', 'MUJOCO_GL': 'osmesa'},
                pass_fds=(read_fd,), start_new_session=True)
            os.close(read_fd); read_fd = None
            with os.fdopen(write_fd, 'w') as channel:
                write_fd = None
                json.dump({'parent_pid': os.getpid(), 'worker_pid': process.pid, 'token': secrets.token_hex(32),
                           'claim_sha256': _sha(directory / 'claim.json'),
                           'preflight_sha256': _sha(output / 'preflight.json'),
                           'authority_sha256': permit['authority_sha256']}, channel)
            # Admission may take time; no scientific child can outlive the
            # absolute approved reservation even when 900s has not elapsed.
            remaining = (expires - datetime.now(timezone.utc)).total_seconds()
            guard.require(remaining > 0, 'Approved reservation expired during spawn')
            process.wait(timeout=min(900, remaining))
    except subprocess.TimeoutExpired:
        timed_out = True
        error = 'WORKER_DEADLINE_EXCEEDED'
    except BaseException as exc:
        error = type(exc).__name__
    finally:
        for fd in (read_fd, write_fd):
            if fd is not None:
                os.close(fd)
        cleanup()
    code = None if process is None else process.returncode
    if code != 0 and error is None:
        error = 'WORKER_EXIT_NONZERO'
    if error is None and not cleanup_errors:
        try:
            verified = verify_completion(directory, permit, index, parent_pid=os.getpid(), child_pid=process.pid)
        except Exception as exc:
            error = type(exc).__name__
    logs = {}
    try:
        for name in ('stdout.log', 'stderr.log'):
            if (directory / name).exists():
                logs[name] = lifecycle.log_descriptor(directory / name, durable=True)
        guard.require(set(logs) == {'stdout.log', 'stderr.log'}, 'Missing raw logs')
    except Exception as exc:
        error = type(exc).__name__
        verified = None
    parent = {'identity': expected, 'status': 'GENERATED' if verified is not None and error is None and not cleanup_errors else 'STOPPED',
              'worker_pid': None if process is None else process.pid, 'exit_code': code,
              'worker_reaped': process is not None and code is not None, 'timed_out': timed_out,
              'cleanup_errors': cleanup_errors, 'completion_verified': verified is not None,
              'verified': verified, 'logs': logs, 'error_class': error, 'no_retry': True,
              'wall_seconds': time.monotonic() - began}
    saved = lifecycle.write_new(directory / 'parent_exit.json', parent)
    guard.require(parent['status'] == 'GENERATED' and parent['worker_reaped'], 'Worker stopped; preserve evidence, no retry')
    return saved


def execute(operation, expected_authority_sha256):
    permit = guard.authorize_execution(operation)
    guard.require(permit['authority_sha256'] == expected_authority_sha256, 'Reviewed launch authority hash differs')
    root = Path(permit['root'])
    output = guard.checked_path(guard.OUTPUTS[operation], root)
    # Both operations share a single host lock, while outputs remain isolated.
    import fcntl
    lock_path = output.parent / 'annotation_first_readiness_v1.lock'
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    prior_umask = os.umask(0o077)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(lock_fd)
        guard.require(info.st_uid == os.getuid() and info.st_nlink == 1 and info.st_mode & 0o777 == 0o600,
                      'Unsafe execution lock')
        with lifecycle.parent_signal_handlers():
            lifecycle.private_directory(output, create=True)
            lifecycle.private_directory(output / 'events', create=True)
            lifecycle.write_new(output / 'preflight.json', permit)
            lifecycle.write_new(output / 'run-started.json', {'parent_pid': os.getpid(),
                'authority_sha256': permit['authority_sha256'], 'matrix_sha256': permit['matrix_sha256'],
                'workers': guard.worker_count(operation), 'preflight_sha256': _sha(output / 'preflight.json'), 'no_retry_or_resume': True})
            completed = 0
            previous = None
            try:
                for index in range(guard.worker_count(operation)):
                    verify_predecessors(output, permit, index, parent_pid=os.getpid())
                    saved = run_worker(permit, index, output)
                    event = {'worker_index': index, 'previous_sha256': previous, 'parent_exit': saved}
                    descriptor = lifecycle.write_new(output / 'events' / f'{index:06d}.json', event)
                    previous = descriptor['sha256']
                    completed += 1
                    print(json.dumps({'operation': operation, 'completed_workers': completed,
                                      'assigned_workers': guard.worker_count(operation), 'scientific_outcomes': 'SEALED'}), flush=True)
                guard.revalidate_completion(permit)
                verify_predecessors(output, permit, completed, parent_pid=os.getpid())
                lifecycle.write_new(output / 'run-completed.json', {'status': 'COMPLETE_SEALED',
                    'matrix_sha256': permit['matrix_sha256'], 'completed_workers': completed,
                    'assigned_conditions': 30000 if operation == guard.D1 else 900,
                    'last_event_sha256': previous, 'all_workers_reaped_and_results_verified': True,
                    'scientific_analysis_performed': False})
            except BaseException as exc:
                lifecycle.write_new(output / 'run-stopped.json', {'status': 'STOPPED_REQUIRES_AUTHOR_REVIEW',
                    'completed_workers': completed, 'last_event_sha256': previous,
                    'error_class': type(exc).__name__, 'no_retry_or_resume': True})
                raise
    finally:
        os.umask(prior_umask)
        os.close(lock_fd)


def worker(operation, index, parent_pipe_fd):
    guard.require(type(index) is int and 0 <= index < guard.worker_count(operation)
                  and type(parent_pipe_fd) is int and parent_pipe_fd >= 3, 'Internal parent-assigned worker required')
    with os.fdopen(parent_pipe_fd, 'r') as stream:
        handshake = guard.parse(stream.read())
    guard.require(handshake.get('parent_pid') == os.getppid() and handshake.get('worker_pid') == os.getpid()
                  and isinstance(handshake.get('token'), str) and len(handshake['token']) == 64, 'Standalone workers denied')
    lifecycle.bind_parent_lifetime(handshake['parent_pid'])
    output = guard.checked_path(guard.OUTPUTS[operation])
    guard.require(_sha(output / 'preflight.json') == handshake['preflight_sha256'], 'Parent preflight hash changed')
    permit = lifecycle.read_private(output / 'preflight.json')
    guard.require(permit['operation'] == operation and Path(permit['root']) == guard.ROOT
                  and permit['authority_sha256'] == handshake['authority_sha256'], 'Worker permit root/operation differs')
    guard.revalidate_worker(permit, index)
    directory = _cell_directory(output, index)
    claim = lifecycle.read_private(directory / 'claim.json')
    guard.same(claim['identity'], identity(permit, index), 'Assigned claim changed')
    guard.require(claim['parent_pid'] == os.getppid() and _sha(directory / 'claim.json') == handshake['claim_sha256'],
                  'Claim does not belong to this live parent')
    verify_predecessors(output, permit, index, parent_pid=os.getppid())
    os.umask(0o077)
    lifecycle.write_new(directory / 'started.json', {'identity': identity(permit, index), 'pid': os.getpid(), 'parent_pid': os.getppid()})
    try:
        result = (run_d1_science if operation == guard.D1 else run_d2_science)(permit, index, directory)
        lifecycle.write_new(directory / 'completion.json', {'identity': identity(permit, index), 'status': 'COMPLETE', **result})
    except BaseException as exc:
        lifecycle.write_new(directory / 'failure.json', {'identity': identity(permit, index), 'status': 'INTEGRITY_FAILURE',
            'error_class': type(exc).__name__, 'cleanup_status': 'UNKNOWN', 'no_retry': True})
        raise


def main(operation, argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authority-sha256')
    parser.add_argument('--worker-index', type=int)
    parser.add_argument('--parent-pipe-fd', type=int)
    args = parser.parse_args(argv)
    if args.worker_index is not None or args.parent_pipe_fd is not None:
        guard.require(args.authority_sha256 is None, 'Worker cannot supply a launch authority override')
        worker(operation, args.worker_index, args.parent_pipe_fd)
    else:
        guard.require(isinstance(args.authority_sha256, str) and len(args.authority_sha256) == 64,
                      'An independently reviewed authority hash is required')
        execute(operation, args.authority_sha256)
