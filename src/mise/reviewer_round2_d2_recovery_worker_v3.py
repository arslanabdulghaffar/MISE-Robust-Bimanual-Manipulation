"""One-attempt suffix execution preserving original D2 result provenance.

Only operational scheduling and predecessor verification differ. The scientific
function, worker process, completion checks and subprocess lifecycle retain the
exact frozen function code objects in an isolated namespace.
"""
from __future__ import annotations
import fcntl
import os
from pathlib import Path
import types

from . import reviewer_round2_d2_recovery_readiness_v3 as guard
from . import reviewer_round2_d_worker_annotation_first_v1 as frozen_worker


def _namespace():
    namespace = dict(vars(frozen_worker))
    namespace['guard'] = guard
    for name, value in vars(frozen_worker).items():
        if isinstance(value, types.FunctionType) and value.__module__ == frozen_worker.__name__:
            copy = types.FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            copy.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = copy
    return namespace


_NAMESPACE = _namespace()
lifecycle = _NAMESPACE['lifecycle']
_sha = _NAMESPACE['_sha']
identity = _NAMESPACE['identity']
run_worker = _NAMESPACE['run_worker']
_FROZEN_D2_SCIENCE = _NAMESPACE['run_d2_science']


def run_d2_science(permit, index, directory):
    guard.worker_model(permit, index)
    guard.revalidate_backup_policy(permit)
    return _FROZEN_D2_SCIENCE(permit, index, directory)


def _deny_d1(*args, **kwargs):
    raise guard.AdmissionDenied('D1 and scientific effect analysis are outside D2 recovery')


def verify_predecessors(output, permit, count, *, parent_pid):
    guard.require(type(count) is int and guard.FIRST <= count <= guard.STOP,
                  'Recovery predecessor count outside the original suffix')
    guard.same(guard.verify_recovery_inputs(permit['document'], Path(permit['root'])),
               permit['recovery'], 'Historical retained prefix changed')
    guard.require(not (output / 'run-stopped.json').exists() and not (output / 'run-completed.json').exists(),
                  'Recovery attempt already stopped or completed')
    started = lifecycle.read_private(output / 'run-started.json')
    guard.require(started['parent_pid'] == parent_pid
                  and started['authority_sha256'] == permit['authority_sha256']
                  and started['matrix_sha256'] == permit['matrix_sha256']
                  and started['workers'] == guard.STOP and started['retained_workers'] == guard.FIRST
                  and started['new_workers'] == guard.STOP - guard.FIRST
                  and started['preflight_sha256'] == _sha(output / 'preflight.json')
                  and started['no_retry_or_resume_within_recovery_attempt'] is True,
                  'Recovery run identity changed')
    guard.same(lifecycle.read_private(output / 'preflight.json'), permit, 'Recovery preflight differs')
    events = output / 'events'
    expected = [f'{number:06d}.json' for number in range(guard.FIRST, count)]
    guard.require(sorted(path.name for path in events.iterdir()) == expected,
                  'Missing, skipped, completed-prefix or extra recovery event')
    allowed = {'events'} | {f'worker_{number:06d}' for number in range(guard.FIRST, min(count + 1, guard.STOP))}
    actual = {path.name for path in output.iterdir() if path.is_dir()}
    guard.require(actual <= allowed
                  and {'events'} | {f'worker_{number:06d}' for number in range(guard.FIRST, count)} <= actual,
                  'Unexpected, skipped or completed-prefix recovery directory')
    previous = permit['recovery']['prefix_last_event_sha256']
    for number in range(guard.FIRST, count):
        event = lifecycle.read_private(events / f'{number:06d}.json')
        guard.require(event['worker_index'] == number and event['previous_sha256'] == previous,
                      'Recovery event chain changed')
        directory = output / f'worker_{number:06d}'
        guard.require(not any((directory / name).exists() for name in
                              ('failure.json', 'technical_timeout.json', 'parent_interrupted.json')),
                      'Recovery predecessor failure prevents continuation')
        parent = lifecycle.verify_file(directory, event['parent_exit'])
        guard.same(parent['identity'], identity(permit, number), 'Recovery predecessor identity differs')
        guard.require(parent['status'] == 'GENERATED' and parent['worker_reaped'] is True
                      and parent['exit_code'] == 0 and parent['timed_out'] is False
                      and parent['completion_verified'] is True and not parent['cleanup_errors'],
                      'Recovery predecessor lacks successful cleanup/reaping')
        for name in ('claim.json', 'started.json', 'completion.json'):
            lifecycle.read_private(directory / name)
            guard.require(_sha(directory / name) == parent['verified'][name], 'Recovery artifact changed')
        # Validate privacy, ownership, single-link identity and stable bytes while
        # keeping scientific results opaque during predecessor revalidation.
        result_description = lifecycle.log_descriptor(directory / 'result.json')
        guard.require(result_description['sha256'] == parent['verified']['result.json'],
                      'Recovery scientific result changed')
        guard.require(set(parent['logs']) == {'stdout.log', 'stderr.log'}, 'Recovery raw logs absent')
        for name, description in parent['logs'].items():
            guard.same(lifecycle.log_descriptor(directory / name), description, 'Recovery raw log changed')
        previous = _sha(events / f'{number:06d}.json')
    return previous


def _lock_existing_original():
    path = guard.OLD_OUTPUT.parent / 'annotation_first_readiness_v1.lock'
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        guard.require(info.st_uid == os.getuid() and info.st_nlink == 1
                      and info.st_mode & 0o777 == 0o600, 'Unsafe historical host lock')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except BaseException:
        os.close(fd)
        raise


def execute(operation, expected_authority_sha256):
    permit = guard.authorize_execution(operation)
    guard.require(permit['authority_sha256'] == expected_authority_sha256,
                  'Reviewed recovery launch authority hash differs')
    root = Path(permit['root'])
    output = guard.checked_path(guard.OUTPUTS[operation], root)
    historical_fd = _lock_existing_original()
    lock_fd = None
    prior_umask = os.umask(0o077)
    try:
        lock_fd = os.open(output.parent / 'annotation_first_readiness_v1.lock',
                          os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(lock_fd)
        guard.require(info.st_uid == os.getuid() and info.st_nlink == 1
                      and info.st_mode & 0o777 == 0o600, 'Unsafe recovery host lock')
        with lifecycle.parent_signal_handlers():
            lifecycle.private_directory(output, create=True)
            lifecycle.private_directory(output / 'events', create=True)
            lifecycle.write_new(output / 'preflight.json', permit)
            lifecycle.write_new(output / 'run-started.json', {
                'parent_pid': os.getpid(), 'authority_sha256': permit['authority_sha256'],
                'matrix_sha256': permit['matrix_sha256'], 'workers': guard.STOP,
                'retained_workers': guard.FIRST, 'new_workers': guard.STOP - guard.FIRST,
                'preflight_sha256': _sha(output / 'preflight.json'),
                'no_retry_or_resume_within_recovery_attempt': True,
                'historical_authority_sha256': permit['recovery']['prior_authority_sha256'],
                'retained_prefix_last_event_sha256': permit['recovery']['prefix_last_event_sha256'],
            })
            completed = guard.FIRST
            previous = permit['recovery']['prefix_last_event_sha256']
            try:
                for index in range(guard.FIRST, guard.STOP):
                    verify_predecessors(output, permit, index, parent_pid=os.getpid())
                    saved = run_worker(permit, index, output)
                    event = {'worker_index': index, 'previous_sha256': previous, 'parent_exit': saved}
                    description = lifecycle.write_new(output / 'events' / f'{index:06d}.json', event)
                    previous = description['sha256']
                    completed += 1
                    print(_NAMESPACE['json'].dumps({'operation': operation,
                        'retained_completed_workers': guard.FIRST,
                        'new_completed_workers': completed - guard.FIRST,
                        'completed_workers': completed, 'assigned_workers': guard.STOP,
                        'scientific_outcomes': 'SEALED'}), flush=True)
                guard.revalidate_completion(permit)
                verify_predecessors(output, permit, completed, parent_pid=os.getpid())
                lifecycle.write_new(output / 'run-completed.json', {
                    'status': 'COMPLETE_SEALED_MIXED_AUTHORITY_REQUIRES_INDEPENDENT_VERIFICATION',
                    'matrix_sha256': permit['matrix_sha256'], 'completed_workers': completed,
                    'retained_workers': guard.FIRST, 'new_completed_workers': completed - guard.FIRST,
                    'assigned_conditions': guard.STOP, 'last_event_sha256': previous,
                    'retained_prefix': permit['recovery'],
                    'all_workers_reaped_and_results_verified': True,
                    'scientific_analysis_performed': False,
                })
            except BaseException as exc:
                lifecycle.write_new(output / 'run-stopped.json', {
                    'status': 'STOPPED_REQUIRES_AUTHOR_REVIEW', 'completed_workers': completed,
                    'retained_workers': guard.FIRST, 'new_completed_workers': completed - guard.FIRST,
                    'last_event_sha256': previous, 'error_class': type(exc).__name__,
                    'no_retry_or_resume_within_recovery_attempt': True,
                })
                raise
    finally:
        os.umask(prior_umask)
        if lock_fd is not None:
            os.close(lock_fd)
        os.close(historical_fd)


_NAMESPACE.update(execute=execute, verify_predecessors=verify_predecessors,
                  run_d1_science=_deny_d1, run_d2_science=run_d2_science)


def main(operation, argv=None):
    guard.require_d2(operation)
    return _NAMESPACE['main'](operation, argv)
