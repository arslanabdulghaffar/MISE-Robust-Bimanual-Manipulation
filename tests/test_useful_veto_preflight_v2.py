"""Identity-only regression tests; no Torch or CUDA driver call."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import preflight_useful_veto_v2 as p


class DeviceIdentityTests(unittest.TestCase):
    def setUp(self):
        self.document = {"expected_device_name_contains": "H100",
                         "expected_physical_gpu_uuid": "GPU-parent",
                         "expected_mig_uuid": "MIG-instance"}
        self.args = {"name": "NVIDIA H100 MIG", "device_uuid": "parent",
                     "listing": "GPU 0: H100 (UUID: GPU-parent)\n  MIG Device 0: (UUID: MIG-instance)\n",
                     "capability": (9, 0), "driver_identity": {"legacy_uuid": "parent", "mig_uuid": "instance"}}

    def test_parent_property_valid_only_with_independent_exact_mig(self):
        self.assertTrue(p.verify_device_identity(self.document, **self.args))
        self.args["device_uuid"] = "instance"
        self.assertTrue(p.verify_device_identity(self.document, **self.args))

    def test_wrong_mig_parent_property_or_parent_mapping_rejected(self):
        for change in ({"driver_identity": {"legacy_uuid": "parent", "mig_uuid": "other"}},
                       {"driver_identity": {"legacy_uuid": "other", "mig_uuid": "instance"}},
                       {"device_uuid": "other"}, {"listing": "GPU 0: H100 (UUID: GPU-other)\n  MIG Device 0: (UUID: MIG-instance)\n"},
                       {"name": "A100"}, {"capability": (8, 0)}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                p.verify_device_identity(self.document, **{**self.args, **change})

    def test_fixture_and_recipe_not_changed(self):
        import preflight_useful_veto as original
        self.assertEqual(p.FIXTURE_SPEC, original.FIXTURE_SPEC)
        self.assertIs(p.frozen, original.frozen)
        self.assertEqual(p.FIXTURE_SEED, original.FIXTURE_SEED)


if __name__ == "__main__":
    unittest.main()
