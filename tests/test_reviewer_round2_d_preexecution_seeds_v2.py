"""Pure V2 seed classification/parser fixtures, not experiment execution."""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit_reviewer_round2_d_preexecution_seeds_v2.py"
SPEC = importlib.util.spec_from_file_location("d_recovery_seed_audit", SCRIPT)
d = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(d)


class RecoverySeedAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extract = staticmethod(d.load_extractor())

    def test_scientific_population_never_reallocated(self):
        self.assertEqual(d.SCIENCE, frozenset(range(14001,14201)) | frozenset(range(15001,15051)))
        self.assertEqual(len(d.SCIENCE),250)

    def test_collection_d2_synthetic_roles_disjoint(self):
        self.assertEqual(d.COLLECTION,frozenset(range(1000001,1000013)))
        self.assertEqual(d.D2,frozenset(range(1000013,1000019)))
        self.assertEqual(d.SYNTHETIC,frozenset(range(1000019,1000023)))
        self.assertEqual(len(d.COLLECTION | d.D2 | d.SYNTHETIC),22)

    def test_exact_reservation_blob_not_execution(self):
        result = d.reference_classification("approved.yaml","exact",{14001,15001,1000013},
            {("approved.yaml","exact"):"EXACT_APPROVED_DESIGN_RESERVATION"},{})
        self.assertEqual(result["scientific_conflicts"],[])
        self.assertEqual(result["nonstudy_conflicts"],[])

    def test_changed_blob_loses_reservation_exemption(self):
        result = d.reference_classification("approved.yaml","changed",{14001,1000013},
            {("approved.yaml","exact"):"EXACT_APPROVED_DESIGN_RESERVATION"},{})
        self.assertEqual(result["scientific_conflicts"],[14001])
        self.assertEqual(result["nonstudy_conflicts"],[1000013])

    def test_same_blob_under_another_path_not_exempt(self):
        result = d.reference_classification("unapproved.yaml","exact",{14001},
            {("approved.yaml","exact"):"EXACT_APPROVED_DESIGN_RESERVATION"},{})
        self.assertEqual(result["scientific_conflicts"],[14001])

    def test_d_namespace_is_never_blanket_exempt(self):
        for path in ("artifacts/research/reviewer_round2_experiment_d_v1/source_14001/records.json",
                     "artifacts/research/reviewer_round2_d_commissioning_v1/d2/seed_1000013/claim.json"):
            result = d.reference_classification(path,"unapproved",{14001,1000013},{},{})
            self.assertEqual(result["scientific_conflicts"],[14001])
            self.assertEqual(result["nonstudy_conflicts"],[1000013])

    def test_accepted_collection_use_is_explicit_not_unused(self):
        path = "accepted/source_1000001/records.json"
        result = d.reference_classification(path,"exact",{1000001},{},{(path,"exact"):1000001})
        self.assertEqual(result["classification"],"ACCEPTED_NONSTUDY_COLLECTION_EXECUTION")
        self.assertEqual(result["nonstudy_conflicts"],[])

    def test_collection_cannot_hide_scientific_or_d2_use(self):
        result = d.reference_classification("accepted.json","exact",{1000001,14001,1000013},{},
                                            {("accepted.json","exact"):1000001})
        self.assertEqual(result["scientific_conflicts"],[14001])
        self.assertEqual(result["nonstudy_conflicts"],[1000013])

    def test_collection_cannot_hide_another_owner(self):
        result = d.reference_classification("accepted.json","exact",{1000001,1000002},{},
                                            {("accepted.json","exact"):1000001})
        self.assertEqual(result["nonstudy_conflicts"],[1000002])

    def test_yaml_multiline_and_nested_seed_ranges(self):
        raw = b"source_seeds:\n  - 14001\n  - 14002\nseed_registry:\n  train:\n    first: 15001\n    last: 15003\n"
        self.assertEqual(d.parse_seed_values("fixture.yaml",raw,self.extract),{14001,14002,15001,15002,15003})

    def test_json_numeric_seed_keys_not_unrelated_metrics(self):
        raw = b'{"seed_registry":{"15001":{"steps":15005}},"unrelated_steps":14001}'
        self.assertEqual(d.parse_seed_values("fixture.json",raw,self.extract),{15001})

    def test_source_filename_scanned_including_nonstudy_fixture_identity(self):
        self.assertEqual(d.parse_seed_values("synthetic-1000019-3-sham.txt",b"",self.extract),{1000019})
        self.assertEqual(d.parse_seed_values("source_14001/fixture.txt",b"",self.extract),{14001})

    def test_malformed_structured_metadata_fails(self):
        with self.assertRaises(ValueError):
            d.parse_seed_values("fixture.json",b'{"source_seed":',self.extract)

    def test_protected_paths_are_explicit(self):
        self.assertEqual(len(d.PROTECTED),6)
        self.assertIn("p3_llama_result.tar.gz",d.PROTECTED)
        self.assertFalse(set(d.IMPLEMENTATION_SPECIFICATIONS) & d.PROTECTED)

    def test_no_native_or_model_imports(self):
        syntax = ast.parse(SCRIPT.read_text())
        modules = {node.module.split(".")[0] for node in ast.walk(syntax) if isinstance(node,ast.ImportFrom)}
        modules |= {alias.name.split(".")[0] for node in ast.walk(syntax) if isinstance(node,ast.Import) for alias in node.names}
        self.assertLessEqual(modules,{"__future__","argparse","hashlib","importlib","json","os","pathlib","re","subprocess","yaml"})


if __name__ == "__main__":
    unittest.main()
