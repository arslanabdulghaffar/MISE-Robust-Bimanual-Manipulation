"""Pure regression tests: no model or simulator execution."""
import copy
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vla_contrast_recovery_canonical as comparison


def test_runtime_tuple_vs_json_list_historical_failure_and_exact_fix():
    runtime = {"object_offsets_m": {"plate": (0.125, -0.03125)}}
    saved = {"object_offsets_m": {"plate": [0.125, -0.03125]}}
    before = copy.deepcopy((runtime, saved))
    assert runtime != saved  # Historical direct dict equality defect.
    audit = comparison.compare_metadata(runtime, saved)
    assert audit["passed"] and audit["no_numeric_tolerance"]
    assert audit["raw_left"] != audit["raw_right"]
    assert audit["canonical_left"] == audit["canonical_right"]
    assert (runtime, saved) == before
    assert isinstance(runtime["object_offsets_m"]["plate"], tuple)
    assert comparison.canonical_json(runtime) == saved


def test_real_numeric_order_and_missing_changes_fail():
    for changed in [[0.125, -0.03125000000000001], [-0.03125, 0.125], [0.125]]:
        assert not comparison.compare_metadata((0.125, -0.03125), changed)["passed"]


def test_exact_scalar_types_keys_and_numpy():
    assert not comparison.compare_metadata({"a": 1}, {"b": 1})["passed"]
    assert not comparison.compare_metadata([True], [1])["passed"]
    assert not comparison.compare_metadata([1], [1.0])["passed"]
    assert comparison.canonicalize({"b": 2, "a": 1}) == comparison.canonicalize({"a": 1, "b": 2})
    import numpy as np
    assert comparison.compare_metadata([np.float64(0.125), np.int64(4)], (0.125, 4))["passed"]
    with unittest.TestCase().assertRaises(ValueError):
        comparison.canonicalize(np.array([1, 2]))
    with unittest.TestCase().assertRaises(ValueError):
        comparison.canonicalize(np.array(0.125))


def test_non_json_representations_fail():
    for bad in [float("nan"), float("inf"), {1: "a"}, {1, 2}]:
        with unittest.TestCase().assertRaises(ValueError):
            comparison.canonicalize(bad)


def _protocol_dict_shape_historical_failure_and_validated_identity(tmp_path):
    source = tmp_path / "protocol.yaml"
    source.write_bytes(b"frozen: true\n")
    ref = {"path": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    sized = {**ref, "bytes": source.stat().st_size}
    assert ref != sized  # Historical full-dictionary identity defect.
    audit = comparison.compare_protocol_references(ref, sized, tmp_path)
    assert audit["passed"] and audit["right"]["bytes_assertion_verified"]
    assert comparison.protocol_identity(sized, tmp_path) == ref
    for bad in ({**sized, "bytes": sized["bytes"] + 1}, {**ref, "sha256": "0" * 64}, {**ref, "path": "missing.yaml"}, {**ref, "path": "../protocol.yaml"}):
        with unittest.TestCase().assertRaises(ValueError):
            comparison.compare_protocol_references(ref, bad, tmp_path)
    second = tmp_path / "different.yaml"
    second.write_bytes(source.read_bytes())
    assert not comparison.compare_protocol_references(ref, {**ref, "path": second.name}, tmp_path)["passed"]


def test_protocol_dict_shape_historical_failure_and_validated_identity():
    with tempfile.TemporaryDirectory(prefix="mise-canonical-test-") as directory:
        _protocol_dict_shape_historical_failure_and_validated_identity(Path(directory))


class CanonicalRegressionTests(unittest.TestCase):
    pass


for _name, _function in list(globals().items()):
    if _name.startswith("test_") and callable(_function):
        setattr(CanonicalRegressionTests, _name, lambda self, fn=_function: fn())
del _name, _function


if __name__ == "__main__":
    unittest.main()
