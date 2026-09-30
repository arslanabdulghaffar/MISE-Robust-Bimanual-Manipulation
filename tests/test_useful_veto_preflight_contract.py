"""Pure/mocked preflight tests: never import Torch or execute a subprocess."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import preflight_useful_veto as preflight


class PreflightContracts(unittest.TestCase):
    def test_safe_import_has_no_torch_or_simulator(self):
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
            spec = importlib.util.spec_from_file_location("safe_preflight_contract_import", ROOT / "scripts/preflight_useful_veto.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertEqual(module.FIXTURE_LENGTH, 234)

    def test_authorization_false_and_missing_ack_stop_before_inputs(self):
        args = SimpleNamespace(protocol=ROOT / "eval/research/useful_veto_protocol_v1.yaml",
                               acknowledge_authorized_preflight=True)
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None}):
            with self.assertRaises(PermissionError):
                preflight.authorize_preflight(args)
            args.acknowledge_authorized_preflight = False
            with self.assertRaises(PermissionError):
                preflight.authorize_preflight(args)

    def test_exact_device_binding_and_hopper(self):
        document = {"expected_device_name_contains": "H100", "expected_physical_gpu_uuid": "GPU-abcd",
                    "expected_mig_uuid": "MIG-1234"}
        listing = "GPU 0: NVIDIA H100 (UUID: GPU-abcd)\n  MIG 3g.40gb Device 0: (UUID: MIG-1234)\n"
        self.assertTrue(preflight.verify_device_identity(document, name="NVIDIA H100", device_uuid="1234", listing=listing, capability=(9, 0)))
        for change in ({"device_uuid": "5678"}, {"name": "A100"}, {"capability": (8, 0)},
                       {"listing": listing.replace("GPU-abcd", "GPU-other")}, {"listing": listing.replace("MIG-1234", "MIG-other")}):
            values = {"name": "NVIDIA H100", "device_uuid": "1234", "listing": listing, "capability": (9, 0), **change}
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                preflight.verify_device_identity(document, **values)

    def test_fresh_replica_comparison_excludes_wall_time_not_state(self):
        left = {"passed": True, "checks": {"fixture": True}, "deterministic_payload": {"tensor": "same"},
                "environment": {"uuid": "same"}, "source_sha256": {"code": "same"}, "authorization_sha256": "same", "wall_seconds": 1}
        right = {**copy.deepcopy(left), "wall_seconds": 100,
                 "temporary_checkpoint_sha256_not_required_identical_across_serializations": "different_zip"}
        self.assertEqual(len(preflight.require_identical_replicas(left, right)), 4)
        for field in ("deterministic_payload", "environment", "source_sha256", "authorization_sha256"):
            broken = copy.deepcopy(right)
            broken[field] = "different"
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                preflight.require_identical_replicas(left, broken)
        for value in (False, 1):
            broken = {**right, "checks": {"fixture": value}}
            with self.assertRaises(RuntimeError):
                preflight.require_identical_replicas(left, broken)

    def test_failure_saved_exclusively_without_launching_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "preflight.json"
            args = SimpleNamespace(output=output)
            with mock.patch.object(preflight, "authorize_preflight", side_effect=PermissionError("denied")), \
                 mock.patch.object(preflight.subprocess, "run") as launch:
                self.assertEqual(preflight.coordinate(args), 1)
                launch.assert_not_called()
            record = json.loads(output.read_text())
            self.assertFalse(record["passed"])
            self.assertEqual(record["failure"]["type"], "PermissionError")
            before = output.read_bytes()
            with self.assertRaises(FileExistsError):
                preflight.coordinate(args)
            self.assertEqual(before, output.read_bytes())

    def test_failed_worker_blocks_second_replica_and_records_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(output=Path(directory) / "preflight.json", protocol=Path("authorization.yaml"),
                                   pretrained_weights=Path("weights.pth"), device="cuda")
            authorization = SimpleNamespace(protocol_sha256="fixture")
            document = {"authority": {"attachment_sha256": "fixture", "verified_research_head": "fixture"}}
            with mock.patch.object(preflight, "authorize_preflight", return_value=(authorization, authorization, document, {})), \
                 mock.patch.object(preflight.subprocess, "run", return_value=SimpleNamespace(returncode=1, stdout="", stderr="synthetic Torch import error")) as launch:
                self.assertEqual(preflight.coordinate(args), 1)
                self.assertEqual(launch.call_count, 1)
            result = json.loads(args.output.read_text())
            self.assertFalse(result["passed"])
            self.assertIn("synthetic Torch import error", result["worker_processes"][0]["stderr_tail"])

    def test_fixture_matches_full_and_final_batch_contract(self):
        self.assertEqual(preflight.FIXTURE_SPEC["batch_sizes"], [128, 106])
        self.assertEqual(sum(preflight.FIXTURE_SPEC["batch_sizes"]), preflight.FIXTURE_LENGTH)
        self.assertEqual(2794 % 128, preflight.FIXTURE_SPEC["batch_sizes"][-1])
        self.assertTrue(preflight.FIXTURE_SPEC["not_a_scientific_fit"])


if __name__ == "__main__":
    unittest.main()
