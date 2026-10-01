"""Pure commissioning tests: no model, simulator, or study seed execution."""
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_vla_five_checkpoint_contrast as runner
from vla_closed_loop_support import gate_semantics
from vla_closed_loop_contrast_support import GateFrames


class RunnerTests(unittest.TestCase):
    def test_population(self):
        plan = runner.schedule()
        self.assertEqual(len(plan), 480)
        self.assertEqual(len(set(plan)), 480)
        self.assertEqual(plan[0], (12001, "ungated"))
        self.assertEqual(plan[-1], (12030, "model_7777_strong"))
        self.assertEqual([variant for seed, variant in plan[:4]],
                         ["ungated", "model_42_clean", "model_42_moderate", "model_42_strong"])

    def test_passive_semantics_exhaustive(self):
        module = types.SimpleNamespace(gate_semantics=gate_semantics, GateFrames=GateFrames)
        originals = (module.gate_semantics, module.GateFrames)
        for expected in range(1, 7):
            for predicted in range(7):
                for completed in ([], [7], list(range(1, expected)), [1, 7], [1, 2, 7]):
                    source = copy.deepcopy(completed)
                    original = gate_semantics(predicted, expected, completed)
                    with runner.passive_adapters(module, None):
                        annotated = module.gate_semantics(predicted, expected, completed)
                        self.assertEqual({key: annotated[key] for key in original}, original)
                        self.assertEqual(annotated["completed_IDs_before_decision"], completed)
                        self.assertNotIn(7, annotated["legal_set"])
                        self.assertFalse(module.GateFrames(None).enabled)
                    self.assertEqual(completed, source)
                    self.assertEqual((module.gate_semantics, module.GateFrames), originals)

    def test_factory_only_redirects_path_and_restores_on_error(self):
        module = types.SimpleNamespace(gate_semantics=gate_semantics, GateFrames=GateFrames)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "new-evidence"
            with self.assertRaisesRegex(RuntimeError, "synthetic"):
                with runner.passive_adapters(module, target):
                    frames = module.GateFrames(None)
                    self.assertIsInstance(frames, GateFrames)
                    self.assertEqual(frames.directory, target)
                    self.assertFalse(target.exists())
                    with self.assertRaises(ValueError):
                        module.GateFrames(Path("old"))
                    raise RuntimeError("synthetic")
            self.assertIs(module.gate_semantics, gate_semantics)
            self.assertIs(module.GateFrames, GateFrames)

    def test_actual_cold_call_metadata_and_resume_offset(self):
        module = types.SimpleNamespace(gate_semantics=gate_semantics, GateFrames=GateFrames)
        with runner.passive_adapters(module, None):
            self.assertTrue(module.gate_semantics(1, 1, [])["first_call_in_worker_for_model"])
            self.assertFalse(module.gate_semantics(2, 2, [1])["first_call_in_worker_for_model"])
        with runner.passive_adapters(module, None, call_offset=6):
            decision = module.gate_semantics(1, 1, [])
            self.assertEqual(decision["model_call_index_in_worker"], 6)
            self.assertFalse(decision["first_call_in_worker_for_model"])

    def test_direct_worker_authority_failure_before_native_import(self):
        with patch.object(runner, "require_pushed", side_effect=ValueError("not pushed")):
            with self.assertRaisesRegex(ValueError, "not pushed"):
                runner.run_block({}, 12001, {})

    def test_exclusive_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new.json"
            runner.dump_new(path, {"original": True})
            digest = runner.sha(path)
            with self.assertRaises(FileExistsError):
                runner.dump_new(path, {"replacement": True})
            self.assertEqual(runner.sha(path), digest)

    def test_incomplete_claim_is_not_rerun(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(runner, "ROOT", Path(directory)):
                protocol = {"outputs": {"episodes": "episodes", "operations": "operations"}}
                paths = runner.paths_for(protocol, 12001, "ungated")
                self.assertIsNone(runner.read_complete(protocol, 12001, "ungated"))
                runner.dump_new(paths[1], {"attempt": "incomplete"})
                with self.assertRaisesRegex(RuntimeError, "no retry"):
                    runner.read_complete(protocol, 12001, "ungated")

    def test_future_phases_not_imputed(self):
        row = {"decisions": [{"expected_phase": 1, "accepted": True},
                             {"expected_phase": 2, "accepted": False}], "completed_steps": [1, 7]}
        self.assertEqual(runner.execution_mask(row), {"1": "COMPLETED", "2": "REJECTED_BEFORE_EXECUTION",
                                                    "3": "UNOBSERVED", "4": "UNOBSERVED", "5": "UNOBSERVED", "6": "UNOBSERVED"})

    def test_import_does_not_load_native_stack(self):
        import subprocess
        result = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0,'scripts'); import run_vla_five_checkpoint_contrast; assert 'torch' not in sys.modules; assert 'mujoco' not in sys.modules"], cwd=ROOT)
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
