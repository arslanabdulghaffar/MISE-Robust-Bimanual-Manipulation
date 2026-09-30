"""Synthetic helper tests only; never import MuJoCo, harness or model code."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_useful_veto_snapshot as audit


class SnapshotAuditHelpers(unittest.TestCase):
    def test_array_fingerprint_exact_copy_and_change(self):
        value = np.arange(12, dtype=np.float64).reshape(3, 4)
        self.assertEqual(audit.array_record(value), audit.array_record(value.copy()))
        changed = value.copy()
        changed[0, 0] = np.nextafter(0.0, 1.0)
        self.assertNotEqual(audit.array_record(value), audit.array_record(changed))
        with self.assertRaises(TypeError):
            audit.array_record(np.array([object()], dtype=object))

    def test_public_arrays_requires_expected_fields(self):
        obj = SimpleNamespace(qpos=np.ones(3), ignored=4)
        self.assertEqual(set(audit.public_arrays(obj, ("qpos",))), {"qpos"})
        with self.assertRaises(ValueError):
            audit.public_arrays(obj, ("qvel",))

    def test_difference_reports_changed_and_missing_fields(self):
        rows = audit.first_differences({"contact": {"force": "a"}, "x": [1]},
                                      {"contact": {"force": "b"}, "x": [1, 2], "extra": True})
        self.assertEqual({row["path"] for row in rows}, {"contact.force", "extra", "x"})
        self.assertTrue(audit.first_differences({"a": 1}, {"a": True}))
        self.assertTrue(audit.first_differences({"a": 0.0}, {"a": -0.0}))

    def test_independent_copies_and_cross_named_shared_views(self):
        original = np.arange(10)
        left = {"a": original, "b": original.copy()}
        right = {"a": original.copy(), "b": original.copy()}
        self.assertTrue(audit.check_independent_arrays(left, right)["passed"])
        right["b"] = original[::-1]
        result = audit.check_independent_arrays(left, right)
        self.assertFalse(result["passed"])
        self.assertIn({"left": "a", "right": "b"}, result["shared_memory"])

    def test_disjoint_views_empty_arrays_and_missing_paths(self):
        array = np.arange(12)
        result = audit.check_independent_arrays({"a": array[::2], "empty": array[:0]},
                                               {"a": array[1::2], "empty": array[:0]})
        self.assertTrue(result["passed"])
        self.assertFalse(audit.check_independent_arrays({"a": array}, {})["passed"])

    def test_validation_requires_pass_full_panel_and_matching_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sources = {}
            for name in audit.REQUIRED_SOURCES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"synthetic fixture only")
                sources[name] = audit.sha(path.read_bytes())
            report = {"passed": True, "seed": 99101, "model_inference": False,
                      "source_sha256": sources,
                      "results": [{"boundary": boundary, "clone": clone, "passed": True}
                                  for boundary in (3, 5) for clone in range(3)]}
            path = root / "validation.json"
            path.write_text(json.dumps(report))
            self.assertTrue(audit.verify_validation(path, root)["base_validation_passed"])
            report["passed"] = False
            path.write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                audit.verify_validation(path, root)
            report["passed"] = True
            report["results"].pop()
            path.write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                audit.verify_validation(path, root)
            report["results"].append({"boundary": 5, "clone": 2, "passed": True})
            path.write_text(json.dumps(report))
            (root / "scripts/useful_veto_harness.py").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "source mismatch"):
                audit.verify_validation(path, root)


if __name__ == "__main__":
    unittest.main()
