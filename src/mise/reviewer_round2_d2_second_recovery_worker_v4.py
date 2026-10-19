"""Single second-recovery suffix; frozen scientific/lifecycle checks unchanged.

Reuse v3 execution/predecessor bytecode with FIRST641 and a new authority. A
third host lock protects the initial workspace. The log wrapper performs the
exact frozen check once and re-raises any failure; diagnostics are metadata only.
"""
from __future__ import annotations
import fcntl
import os
from pathlib import Path
import stat
import time
import types

from . import reviewer_round2_d2_second_recovery_readiness_v4 as guard
from . import reviewer_round2_d2_recovery_worker_v3 as previous

_FROZEN_LIFECYCLE = previous.lifecycle
_FROZEN_LOG_DESCRIPTOR = previous.lifecycle.log_descriptor


def _metadata_sample(path):
    try:
        value = Path(path).lstat()
        return {key: getattr(value, key) for key in (
            'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_nlink', 'st_size',
            'st_mtime_ns', 'st_ctime_ns')}
    except OSError as exc:
        return {'metadata_sample_error_class': type(exc).__name__, 'errno': exc.errno}


class _LifecycleProxy:
    def __getattr__(self, name):
        return getattr(_FROZEN_LIFECYCLE, name)

    def log_descriptor(self, path, *, durable=False):
        before = _metadata_sample(path)
        try:
            # Exactly one call; do not add fsync, retry, ignoremtime, or rebaseline.
            return _FROZEN_LOG_DESCRIPTOR(path, durable=durable)
        except Exception as exc:
            after = _metadata_sample(path)
            try:
                absolute = Path(path).absolute()
                relative = str(absolute.relative_to(guard.ROOT))
                output = guard.checked_path(guard.OUTPUTS[guard.D2], guard.ROOT)
                _FROZEN_LIFECYCLE.write_new(output / f'verification-diagnostic-{os.getpid()}.json', {
                    'schema': 'mise.D2.second-recovery-log-verification-diagnostic.v1',
                    'status': 'FROZEN_VERIFICATION_FAILED_NO_RETRY',
                    'pid': os.getpid(), 'observed_at_ns': time.time_ns(),
                    'relative_artifact_path': relative, 'durable_argument_unchanged': durable,
                    'error_class': type(exc).__name__, 'errno': getattr(exc, 'errno', None),
                    'before_call_lstat': before, 'after_exception_lstat': after,
                    'metadata_samples_are_exact_internal_failed_fstat_values': False,
                    'frozen_descriptor_calls': 1, 'automatic_retry_performed': False,
                    'artifact_contents_read_by_diagnostic': False,
                    'original_exception_reraised': True,
                })
            except Exception:
                # Diagnostic persistence is best effort; never mask the original
                # integrity failure or turn a failed check into success.
                pass
            raise


lifecycle = _LifecycleProxy()


def _clone_operational_namespace():
    namespace = dict(vars(previous))
    namespace['guard'] = guard
    for name, value in vars(previous).items():
        if isinstance(value, types.FunctionType) and value.__module__ == previous.__name__:
            copy = types.FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            copy.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = copy
    # The previous factory clones the original v1 worker/science functions into
    # a wholly separate namespace bound to this new guard.
    frozen_namespace = namespace['_namespace']()
    frozen_namespace['lifecycle'] = lifecycle
    namespace.update(_NAMESPACE=frozen_namespace, lifecycle=lifecycle,
                     _sha=frozen_namespace['_sha'], identity=frozen_namespace['identity'],
                     run_worker=frozen_namespace['run_worker'],
                     _FROZEN_D2_SCIENCE=frozen_namespace['run_d2_science'])
    frozen_namespace.update(verify_predecessors=namespace['verify_predecessors'],
                            run_d1_science=namespace['_deny_d1'],
                            run_d2_science=namespace['run_d2_science'])
    return namespace, frozen_namespace


_REUSED_NAMESPACE, _NAMESPACE = _clone_operational_namespace()
_BASE_EXECUTE = _REUSED_NAMESPACE['execute']
_FROZEN_D2_SCIENCE = _REUSED_NAMESPACE['_FROZEN_D2_SCIENCE']
verify_predecessors = _REUSED_NAMESPACE['verify_predecessors']
identity = _REUSED_NAMESPACE['identity']
_sha = _REUSED_NAMESPACE['_sha']
run_worker = _REUSED_NAMESPACE['run_worker']


def execute(operation, expected_authority_sha256):
    guard.require_d2(operation)
    # Reused v3 execute owns N3+N4locks; this outer lock additionally protects N2.
    path = guard.prior_recovery.OLD_OUTPUT.parent / 'annotation_first_readiness_v1.lock'
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        guard.require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                      and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600,
                      'Unsafe initial-attempt host lock')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return _BASE_EXECUTE(operation, expected_authority_sha256)
    finally:
        os.close(fd)


_NAMESPACE['execute'] = execute


def main(operation, argv=None):
    guard.require_d2(operation)
    return _NAMESPACE['main'](operation, argv)
