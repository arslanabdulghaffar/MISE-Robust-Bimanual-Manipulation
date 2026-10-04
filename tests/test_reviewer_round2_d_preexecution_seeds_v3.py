"""Pure/static V3 seed audit tests: no model, simulator, or outcome analysis."""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit_reviewer_round2_d_preexecution_seeds_v3.py"
SPEC = importlib.util.spec_from_file_location("d_seed_audit_v3_test", SCRIPT)
d = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(d)


class CurrentBaselineSeedTests(unittest.TestCase):
    def classify(self, path="a.json", oid="exact", values=(14001, 1000013), exemptions=None, accepted=None):
        return d.classify(path, oid, values, exemptions or {}, accepted or {}, set(range(14001, 14201)),
                          set(range(1000001, 1000023)))

    def test_exact_reservation_blob(self):
        result = self.classify(exemptions={("a.json", "exact"): "RESERVATION"})
        self.assertEqual(result["scientific_conflicts"], [])

    def test_changed_blob_not_exempt(self):
        result = self.classify(oid="changed", exemptions={("a.json", "exact"): "RESERVATION"})
        self.assertEqual(result["scientific_conflicts"], [14001])

    def test_same_blob_another_path_not_exempt(self):
        result = self.classify(path="other.json", exemptions={("a.json", "exact"): "RESERVATION"})
        self.assertEqual(result["nonstudy_conflicts"], [1000013])

    def test_d_namespace_not_exempt(self):
        result = self.classify(path=d.PREFIX + "/unapproved.json")
        self.assertEqual(result["scientific_conflicts"], [14001])

    def test_accepted_d2_use_not_unused(self):
        result = self.classify(values=(1000013,), accepted={("a.json", "exact"): ("D2_EXECUTION", {1000013})})
        self.assertEqual(result["classification"], "D2_EXECUTION")
        self.assertEqual(result["nonstudy_conflicts"], [])

    def test_d2_cannot_hide_scientific_use(self):
        result = self.classify(accepted={("a.json", "exact"): ("D2_EXECUTION", {1000013})})
        self.assertEqual(result["scientific_conflicts"], [14001])

    def test_d2_cannot_hide_other_owner(self):
        result = self.classify(values=(1000014,), accepted={("a.json", "exact"): ("D2_EXECUTION", {1000013})})
        self.assertEqual(result["nonstudy_conflicts"], [1000014])

    def test_synthetic_ids_cannot_hide_environment_use(self):
        result = self.classify(values=(1000013, 1000019), accepted={("a.json", "exact"): ("SYNTHETIC", {1000019, 1000020})})
        self.assertEqual(result["nonstudy_conflicts"], [1000013])

    def test_exact_d2_paths_six_owners_seven_files(self):
        self.assertEqual(len(d.d2_paths()), 42)
        self.assertEqual(set(d.d2_paths().values()), set(range(1000013, 1000019)))

    def test_exact_model_paths_no_checkpoints(self):
        self.assertEqual(len(d.model_paths()), 106)
        self.assertFalse(any(path.endswith((".pt", ".pkl.gz")) for path in d.model_paths()))

    def expected_changes(self):
        additions = (set(d.NEW_SPECIFICATIONS) - d.APPROVED_MODIFICATIONS) | set(d.NEW_SUMMARIES) | set(d.d2_paths()) | d.model_paths()
        return [("A", p) for p in sorted(additions)] + [("M", p) for p in sorted(d.APPROVED_MODIFICATIONS)]

    def test_exact_reviewed_commit_inventory(self):
        d.validate_change_set(self.expected_changes())

    def test_extra_runtime_file_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "additions differ"):
            d.validate_change_set(self.expected_changes() + [("A", d.PREFIX + "/unapproved/seed_14001.json")])

    def test_missing_expected_payload_rejected(self):
        with self.assertRaises(RuntimeError):
            d.validate_change_set(self.expected_changes()[1:])

    def test_other_existing_modification_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "modification scope"):
            d.validate_change_set(self.expected_changes() + [("M", "scripts/useful_veto_harness.py")])

    def fixture(self):
        return {"schema": "mise.D.boundary.records.v1", "purpose": "NON_STUDY_COMMISSIONING",
                "records": [{"record_id": str(i), "source_seed": 1000019 + i // 4, "synthetic_fixture": True} for i in range(8)]}

    def test_synthetic_manifest_exact_population(self):
        self.assertEqual(len(d.validate_synthetic_manifest(self.fixture(), "boundary")), 8)

    def test_synthetic_manifest_rejects_scientific_seed(self):
        fixture = self.fixture(); fixture["records"][0]["source_seed"] = 14001
        with self.assertRaisesRegex(RuntimeError, "population"):
            d.validate_synthetic_manifest(fixture, "boundary")

    def test_synthetic_manifest_requires_synthetic_marker(self):
        fixture = self.fixture(); fixture["records"][0]["synthetic_fixture"] = False
        with self.assertRaisesRegex(RuntimeError, "Non-synthetic"):
            d.validate_synthetic_manifest(fixture, "boundary")

    def test_actual_previous_auditor_immutable(self):
        previous = d.load_previous()
        self.assertEqual(previous.BASE, d.PREVIOUS)
        self.assertEqual(len(previous.PROTECTED), 6)

    def test_no_scientific_imports(self):
        syntax = ast.parse(SCRIPT.read_text())
        modules = {node.module.split(".")[0] for node in ast.walk(syntax) if isinstance(node, ast.ImportFrom)}
        modules |= {alias.name.split(".")[0] for node in ast.walk(syntax) if isinstance(node, ast.Import) for alias in node.names}
        self.assertLessEqual(modules, {"__future__", "argparse", "hashlib", "importlib", "json", "os", "pathlib", "subprocess", "yaml"})


if __name__ == "__main__":
    unittest.main()
