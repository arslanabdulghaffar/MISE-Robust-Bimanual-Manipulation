"""Synthetic scalar-metadata parser tests; no research payloads or execution."""

import io
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import useful_veto_seed_metadata_supplement as supplement


def npy_seed(value=11001, dtype="<i8", shape=(), payload=None):
    header = repr({"descr": dtype, "fortran_order": False, "shape": shape}).encode() + b"\n"
    if payload is None:
        payload = value.to_bytes(8, "little", signed=True)
    return io.BytesIO(b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header)) + header + payload)


class SeedMetadataTests(unittest.TestCase):
    def test_scalar_integer_and_singleton(self):
        self.assertEqual(supplement.scalar_seed(npy_seed()), 11001)
        self.assertEqual(supplement.scalar_seed(npy_seed(99102, shape=(1,))), 99102)

    def test_big_endian_integer(self):
        stream = npy_seed(dtype=">i8", payload=(11050).to_bytes(8, "big", signed=True))
        self.assertEqual(supplement.scalar_seed(stream), 11050)

    def test_object_pickle_member_is_never_decoded(self):
        with self.assertRaisesRegex(ValueError, "object/pickle"):
            supplement.scalar_seed(npy_seed(dtype="|O", payload=b"untrusted pickle bytes"))

    def test_dense_seed_array_is_not_read(self):
        with self.assertRaisesRegex(ValueError, "not a scalar"):
            supplement.scalar_seed(npy_seed(shape=(1000,)))

    def test_malformed_non_tuple_shape_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not a scalar"):
            supplement.scalar_seed(npy_seed(shape=[1]))

    def test_float_and_boolean_are_not_seed_identities(self):
        for dtype in ("<f8", "|b1"):
            with self.subTest(dtype=dtype), self.assertRaises(ValueError):
                supplement.scalar_seed(npy_seed(dtype=dtype))

    def test_size_and_truncation_guards(self):
        with self.assertRaises(ValueError):
            supplement.scalar_seed(io.BytesIO(b"\x93NUMPY\x01\x00" + struct.pack("<H", 5000)))
        with self.assertRaises(ValueError):
            supplement.scalar_seed(npy_seed(payload=b"tiny"))
        with self.assertRaises(ValueError):
            supplement.scalar_seed(npy_seed(payload=b"0" * 9))

    def test_member_name_selection_excludes_dense_observations(self):
        for name in ("seed.npy", "source_seed.npy", "observation.seed.npy", "episode_seed.npy"):
            self.assertTrue(supplement.is_seed_member(name))
        for name in ("action.npy", "observation.images.top.npy", "seedling.npy"):
            self.assertFalse(supplement.is_seed_member(name))

    def test_sqlite_identifier_quoting_is_literal(self):
        self.assertEqual(supplement.quote_identifier('a"b'), '"a""b"')


if __name__ == "__main__":
    unittest.main()
