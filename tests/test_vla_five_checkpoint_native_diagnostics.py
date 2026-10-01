"""Pure diagnostic scope guards; no native library, model or environment calls."""
from pathlib import Path
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import diagnose_vla_five_checkpoint_native as diagnosis


class DiagnosticGuards(unittest.TestCase):
    def test_six_distinct_nonstudy_cases(self):
        self.assertEqual(list(diagnosis.CASES), list('ABCDEF'))
        self.assertEqual(list(diagnosis.CASES.values()), list(range(990101,990107)))
        self.assertFalse(set(diagnosis.CASES.values()) & set(range(12001,12031)))

    def test_explicit_clearance_required(self):
        good = {'approved_for_nonstudy_diagnostics':True,
                'reserved_diagnostic_seeds':list(range(990101,990121)),
                'confirmed_execution_collisions':[]}
        with patch.object(Path,'read_text',return_value=json.dumps(good)):
            self.assertEqual(diagnosis.require_seed_audit(),good)
        for key,bad in [('approved_for_nonstudy_diagnostics',False),
                        ('reserved_diagnostic_seeds',[12001]),
                        ('confirmed_execution_collisions',[990101])]:
            value={**good,key:bad}
            with patch.object(Path,'read_text',return_value=json.dumps(value)):
                with self.assertRaises(ValueError):diagnosis.require_seed_audit()

    def test_import_is_nonnative(self):
        result=subprocess.run([sys.executable,'-c',"import sys; sys.path.insert(0,'scripts'); import diagnose_vla_five_checkpoint_native; assert 'torch' not in sys.modules; assert 'mujoco' not in sys.modules"],cwd=ROOT)
        self.assertEqual(result.returncode,0)


if __name__=='__main__':unittest.main()
