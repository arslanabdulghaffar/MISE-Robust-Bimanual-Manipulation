"""Pure D2 model mapping tests: metadata only, no model or simulator load."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("d2_registry_runner", ROOT / "scripts/run_reviewer_round2_d2_closed_loop.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RegistryTests(unittest.TestCase):
    def test_original_exact_hash(self):
        from mise.learning.reviewer_round2_d_models import ORIGINAL_CHECKPOINTS
        for seed, digest in ORIGINAL_CHECKPOINTS.items():
            model = {"path": f"original/{seed}.pt", "sha256": digest}
            self.assertEqual(runner.selected_scientific_model({"original_model_registry": {str(seed): model}}, "original", seed), model)

    def test_original_substitution_refused(self):
        with self.assertRaises(PermissionError):
            runner.selected_scientific_model({"original_model_registry": {"42": {"path": "fake", "sha256": "0" * 64}}}, "original", 42)

    def test_unassigned_identity_refused(self):
        for panel, seed in (("original", 999), ("new", 42)):
            with self.assertRaises(PermissionError):
                runner.selected_scientific_model({}, panel, seed)

    def test_augmented_uses_canonical_selection_entry(self):
        entry = {"cell": "D2_augmented", "fit_seed": 42, "purpose": "SCIENTIFIC", "checkpoint_path": "sealed/42.pt", "checkpoint_sha256": "a" * 64}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "registry.json"
            path.write_text(json.dumps({"models": [entry]}))
            with patch.object(runner, "repo_path", return_value=path), patch("mise.learning.reviewer_round2_d_models.validate_model_registry") as validate:
                model = runner.selected_scientific_model({"model_selection_registry": {"path": "registered"}}, "augmented", 42)
                validate.assert_called_once()
                self.assertEqual(model, {"path": "sealed/42.pt", "sha256": "a" * 64, "purpose": "SCIENTIFIC"})

    def test_commissioning_entry_cannot_substitute(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "registry.json"
            path.write_text(json.dumps({"models": [{"cell": "D2_augmented", "fit_seed": 42, "purpose": "NON_STUDY_COMMISSIONING"}]}))
            with patch.object(runner, "repo_path", return_value=path), patch("mise.learning.reviewer_round2_d_models.validate_model_registry"):
                with self.assertRaises(PermissionError):
                    runner.selected_scientific_model({"model_selection_registry": {"path": "registered"}}, "augmented", 42)


if __name__ == "__main__":
    unittest.main()
