#!/usr/bin/env python3
"""Run only isolated annotation-UI tests with negative-capability guards."""
from pathlib import Path
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
sys.dont_write_bytecode = True


class NoResearchImports:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch', 'mujoco', 'onnxruntime', 'openvino', 'transformers'} or fullname.startswith('mise.learning'):
            raise PermissionError('UI tests cannot import scientific execution modules: ' + fullname)


def no_scientific_files(event, args):
    if event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = Path(os.path.abspath(os.fsdecode(args[0])))
    for candidate in (path, path.resolve(strict=False)):
        if candidate.is_relative_to(ROOT / 'data') or candidate.is_relative_to(ROOT / 'artifacts'):
            raise PermissionError('Synthetic UI tests cannot open repository scientific payloads.')
        if candidate.is_relative_to(ROOT / 'paper'):
            raise PermissionError('UI tests cannot read or write manuscript files.')


def main():
    sys.meta_path.insert(0, NoResearchImports())
    sys.addaudithook(no_scientific_files)
    suite = unittest.defaultTestLoader.loadTestsFromNames(['test_annotation_ui_store', 'test_annotation_ui_http'])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print('SYNTHETIC_ONLY: no repository scientific payload access or research imports permitted.')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
