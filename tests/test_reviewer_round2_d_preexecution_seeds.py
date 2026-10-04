"""Pure reservation-contract tests; no simulator/model construction or outcomes."""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit_reviewer_round2_d_preexecution_seeds.py"
spec = importlib.util.spec_from_file_location("d_preexecution_seed_checks", SCRIPT)
d = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(d)


class PreexecutionSeedTests(unittest.TestCase):
    def test_exact_reserved_counts_and_disjointness(self):
        d.validate_commission_ids(d.COLLECTION_IDS, d.D2_IDS, d.SYNTHETIC_IDS, set())
        self.assertEqual(d.COLLECTION_IDS, tuple(range(1000001, 1000013)))
        self.assertEqual(d.D2_IDS, tuple(range(1000013, 1000019)))
        self.assertEqual(d.SYNTHETIC_IDS, tuple(range(1000019, 1000023)))

    def test_scientific_capacity_is_forbidden_for_nonstudy(self):
        for seed in [14001, 14180, 14200, 15001, 15030, 15050]:
            changed = (seed,) + d.COLLECTION_IDS[1:]
            with self.assertRaises(ValueError):
                d.validate_commission_ids(changed, d.D2_IDS, d.SYNTHETIC_IDS, set())

    def test_prior_use_is_a_hard_failure(self):
        for seed in d.COLLECTION_IDS + d.D2_IDS + d.SYNTHETIC_IDS:
            with self.assertRaises(ValueError):
                d.validate_commission_ids(d.COLLECTION_IDS, d.D2_IDS, d.SYNTHETIC_IDS, {seed})

    def test_duplicate_or_missing_worker_ids_fail(self):
        with self.assertRaises(ValueError):
            d.validate_commission_ids(d.COLLECTION_IDS[:-1], d.D2_IDS, d.SYNTHETIC_IDS, set())
        with self.assertRaises(ValueError):
            d.validate_commission_ids(d.COLLECTION_IDS, (d.COLLECTION_IDS[0],) + d.D2_IDS[1:], d.SYNTHETIC_IDS, set())

    def test_boolean_and_noninteger_seeds_fail(self):
        for value in [True, "1000001", 1000001.0]:
            with self.assertRaises(ValueError):
                d.validate_commission_ids((value,) + d.COLLECTION_IDS[1:], d.D2_IDS, d.SYNTHETIC_IDS, set())

    def test_approved_reservation_is_not_prior_execution(self):
        self.assertEqual(d.scientific_collision({14001, 15001}, approved_design_blob=True), set())
        self.assertEqual(d.scientific_collision({14001, 15001, 123}), {14001, 15001})

    def test_no_automatic_scientific_reallocation(self):
        self.assertEqual(d.SCIENTIFIC, frozenset(range(14001, 14201)) | frozenset(range(15001, 15051)))
        self.assertEqual(len(d.SCIENTIFIC), 250)

    def test_only_safe_metadata_imports(self):
        syntax = ast.parse(SCRIPT.read_text())
        modules = {node.module.split(".")[0] for node in ast.walk(syntax) if isinstance(node, ast.ImportFrom)}
        modules |= {alias.name.split(".")[0] for node in ast.walk(syntax) if isinstance(node, ast.Import) for alias in node.names}
        self.assertLessEqual(modules, {"__future__", "argparse", "hashlib", "importlib", "json", "pathlib", "re", "subprocess", "yaml"})


if __name__ == "__main__":
    unittest.main()
