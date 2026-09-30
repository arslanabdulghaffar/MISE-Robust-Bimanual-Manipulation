"""Pure operational-recovery tests; no study or commissioning simulator calls."""
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import useful_veto_recovery_common as common
import run_useful_veto_recovery_source as parent


class RecoveryCommonTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.change_root = patch.object(common, "ROOT", self.root)
        self.change_root.start()

    def tearDown(self):
        self.change_root.stop()
        self.temporary.cleanup()

    def test_exclusive_atomic_publication_and_no_pending_files(self):
        path = self.root / "child" / "record.json"
        record = common.atomic_write(path, {"x": 1})
        self.assertEqual(json.loads(path.read_text()), {"x": 1})
        self.assertEqual(record["sha256"], common.sha256(path))
        with self.assertRaises(RuntimeError):
            common.atomic_write(path, {"x": 2})
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_binary_payload_unchanged(self):
        raw = b"\0\xffsnapshot\0"
        path = self.root / "snapshot"
        common.atomic_write(path, raw)
        self.assertEqual(path.read_bytes(), raw)

    def test_failed_link_cannot_replace_existing_target(self):
        path = self.root / "record"
        with patch.object(common.os, "link", side_effect=FileExistsError):
            with self.assertRaises(FileExistsError):
                common.atomic_write(path, b"new")
        self.assertFalse(path.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_path_escape_rejected(self):
        for path in ("../outside", "/outside"):
            with self.assertRaises(RuntimeError):
                common.repository_path(path)

    def test_parent_imports_no_native_science(self):
        result = subprocess.check_output([sys.executable, "-c",
            "import sys;sys.path.insert(0,'scripts');import run_useful_veto_recovery_source;"
            "assert not any(k=='mujoco' or k=='torch' or k.startswith('mise.') for k in sys.modules)"], cwd=ROOT)
        self.assertEqual(result, b"")

    def test_source_claim_prevents_replay(self):
        directory = self.root / "source_11025"
        directory.mkdir()
        with self.assertRaises(RuntimeError):
            parent.validate_sequence(self.root, 11025, (11025, 11026))

    def test_next_source_requires_postexit_finalization(self):
        (self.root / "source_11025").mkdir()
        with self.assertRaises(RuntimeError):
            parent.validate_sequence(self.root, 11026, (11025, 11026))
        common.atomic_write(self.root / "source_11025/completion.json", {})
        parent.validate_sequence(self.root, 11026, (11025, 11026))

    def test_multiple_worker_interruptions_stop(self):
        for seed in (11025, 11026):
            common.atomic_write(self.root / f"source_{seed}/technical_interruption.json",
                {"failure_kind": "technical_worker_failure"})
        with self.assertRaises(RuntimeError):
            parent.validate_sequence(self.root, 11027, (11025, 11026, 11027))

    def test_single_integrity_failure_stops(self):
        common.atomic_write(self.root / "source_11025/technical_interruption.json",
            {"failure_kind": "harness_integrity_failure"})
        with self.assertRaises(RuntimeError):
            parent.validate_sequence(self.root, 11026, (11025, 11026))

    def test_memory_bounds_prospective(self):
        baseline = {"current": 2 * parent.GIB, "anon": parent.GIB, "file": parent.GIB, "max": 50 * parent.GIB}
        telemetry = {"container_before": baseline, "container_after": dict(baseline),
            "parent_rss_before": 50 * parent.MIB, "parent_rss_after": 55 * parent.MIB}
        self.assertTrue(parent.validate_memory(telemetry)["passed"])
        telemetry["container_after"]["anon"] += 513 * parent.MIB
        self.assertFalse(parent.validate_memory(telemetry)["passed"])

    def test_source_guard_excludes_11024_and_nonreserved_commissioning(self):
        for mode, seed in (("study", 11024), ("study", 11051), ("commissioning", 99111)):
            with self.assertRaises(RuntimeError):
                common.validate_authority("unused", common.PROTOCOL, mode=mode, seed=seed, acknowledged=True)

    def test_acknowledgment_required_before_reading_authority(self):
        with self.assertRaises(RuntimeError):
            common.validate_authority("unused", common.PROTOCOL, mode="study", seed=11025, acknowledged=False)

    def authority_fixture(self):
        protocol = self.root / "protocol.yaml"
        common.atomic_write(protocol, {"source_sha256": {}, "asset_sha256": {}})
        old = self.root / "old"
        common.atomic_write(old / "untouched.json", {"original": True})
        preservation = self.root / "preservation.json"
        common.atomic_write(preservation, {"files": {"old/untouched.json": common.sha256(old / "untouched.json")}})
        implementation = self.root / "worker.py"
        common.atomic_write(implementation, b"# synthetic worker placeholder, never executed\n")
        namespace = self.root / "new"
        authority = self.root / "commissioning.yaml"
        common.atomic_write(authority, {"schema_version": "mise.useful-veto.operational-recovery.v1",
            "operational_only": True, "no_replay": True, "mode": "commissioning",
            "source_seeds": list(common.COMMISSIONING_SEEDS), "original_protocol": {"sha256": common.sha256(protocol)},
            "output_namespace": "new", "implementation_sha256": {"worker.py": common.sha256(implementation)},
            "preserved_evidence_sha256": {}, "preservation_manifest": {"path": "preservation.json", "sha256": common.sha256(preservation)},
            "status": "AUTHORIZED_OPERATIONAL_COMMISSIONING_ONLY"})
        return protocol, old, namespace, authority

    def test_authority_validates_old_file_bytes_and_exact_population(self):
        protocol, old, namespace, authority = self.authority_fixture()
        with patch.multiple(common, PROTOCOL=protocol, PROTOCOL_SHA=common.sha256(protocol),
                            OLD_NAMESPACE=old, NAMESPACE=namespace), patch.object(common, "git", return_value="a" * 40):
            result = common.validate_authority(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)
            self.assertEqual(result["provenance"]["seed"], 99101)
            common.atomic_write(old / "unexpected.json", {})
            with self.assertRaisesRegex(RuntimeError, "file set changed"):
                common.validate_authority(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)

    def test_changed_bound_implementation_stops_before_construction(self):
        protocol, old, namespace, authority = self.authority_fixture()
        with patch.multiple(common, PROTOCOL=protocol, PROTOCOL_SHA=common.sha256(protocol),
                            OLD_NAMESPACE=old, NAMESPACE=namespace), patch.object(common, "git", return_value="a" * 40), \
             patch.object(common, "sha256", wraps=common.sha256) as hashed:
            original = hashed._mock_wraps
            hashed.side_effect = lambda path: "0" * 64 if Path(path).name == "worker.py" else original(path)
            with self.assertRaisesRegex(RuntimeError, "Frozen file changed"):
                common.validate_authority(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)

    def test_worker_parent_token_and_started_claim_are_enforced(self):
        protocol, old, namespace, authority = self.authority_fixture()
        directory = namespace / "commissioning/source_99101"
        token = "synthetic-test-token"
        common.atomic_write(directory / "claim.json", {"seed": 99101, "mode": "commissioning", "parent_pid": os.getppid(),
            "authority": {"path": "commissioning.yaml", "sha256": common.sha256(authority)},
            "worker_token_sha256": hashlib.sha256(token.encode()).hexdigest()})
        with patch.multiple(common, PROTOCOL=protocol, PROTOCOL_SHA=common.sha256(protocol), OLD_NAMESPACE=old, NAMESPACE=namespace), \
             patch.object(common, "git", return_value="a" * 40), patch.dict(os.environ, {"MISE_RECOVERY_WORKER_TOKEN": "wrong"}):
            with self.assertRaisesRegex(RuntimeError, "claim token"):
                common.authorize_worker(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)
            with patch.dict(os.environ, {"MISE_RECOVERY_WORKER_TOKEN": token}):
                common.authorize_worker(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)
                common.atomic_write(directory / "worker_started.json", {})
                with self.assertRaisesRegex(RuntimeError, "already started"):
                    common.authorize_worker(authority, protocol, mode="commissioning", seed=99101, acknowledged=True)


if __name__ == "__main__":
    unittest.main()
