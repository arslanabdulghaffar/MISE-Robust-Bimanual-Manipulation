"""D2-only operational adapter; frozen worker/science bytecode is unchanged.

Only the guard binding differs inside a private function namespace. Importing
this adapter does not mutate the original module, import models, or run science.
"""
from __future__ import annotations
import types
from . import reviewer_round2_d2_institutional_backup_readiness_v2 as guard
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
_FROZEN_D2_SCIENCE = _NAMESPACE['run_d2_science']


def _deny_d1(*args, **kwargs):
    raise guard.AdmissionDenied('D1 inference is outside this D2-only adapter')


def run_d2_science(permit, index, directory):
    guard.require_d2(permit['operation'])
    guard.revalidate_backup_policy(permit)
    return _FROZEN_D2_SCIENCE(permit, index, directory)


_NAMESPACE['run_d1_science'] = _deny_d1
_NAMESPACE['run_d2_science'] = run_d2_science


def main(operation, argv=None):
    guard.require_d2(operation)
    return _NAMESPACE['main'](operation, argv)
