"""Opaque-view preparation tests with synthetic bytes, no actual study inputs."""
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_reconcile_useful_veto_recovery as fixtures
import prepare_useful_veto_recovery_blind_batch as helper
import reconcile_useful_veto_recovery as reconcile
import useful_veto_recovery_common as common


class BlindBatchTests(unittest.TestCase):
    # Reuse fixture methods without inheriting/rerunning the reconciliation suite.
    setUp = fixtures.ReconciliationTests.setUp
    write = fixtures.ReconciliationTests.write
    image = fixtures.ReconciliationTests.image
    state_row = fixtures.ReconciliationTests.state_row
    state_path = fixtures.ReconciliationTests.state_path
    continuation = fixtures.ReconciliationTests.continuation
    completed = fixtures.ReconciliationTests.completed
    interrupted = fixtures.ReconciliationTests.interrupted

    def authorize(self):
        protocol = self.write(self.protocol, b"synthetic: protocol\n")
        amendment = self.write(self.amendment, b"synthetic: amendment\n")
        guard = {"provenance": {"amendment": amendment, "protocol_sha256": protocol["sha256"]}}
        patch = mock.patch.object(common, "validate_authority", return_value=guard)
        patch.start()
        self.addCleanup(patch.stop)

    def run_batch(self, seeds=(11025,), batch=1):
        return helper.prepare(seeds, batch, self.amendment, self.protocol, acknowledged=True)

    def test_completed_source_views_are_opaque_and_byte_identical(self):
        self.authorize()
        source = self.completed(11025, generated=True)
        original = {common.relative(path): path.read_bytes() for path in source.rglob("*") if path.is_file()}
        result = self.run_batch()
        self.assertEqual(result["native_capture_count"], 6)
        manifest = reconcile.read(self.new / "observability_work/manifest_batch_001.json")
        mapping = reconcile.read(self.new / "operations/blind_mapping_batch_001.json")
        self.assertEqual(mapping["manifest"], result["blinded_manifest"])
        self.assertNotIn("source_seeds", manifest)
        for row in manifest["records"]:
            self.assertEqual(set(row), {"annotation_id", "boundary", "image"})
            self.assertNotIn("source_", row["image"]["path"])
            self.assertNotIn("11025", row["image"]["path"])
        for alias in mapping["records"]:
            self.assertEqual((self.root / alias["original_image"]["path"]).read_bytes(),
                (self.root / alias["presented_image"]["path"]).read_bytes())
        self.assertTrue(all((self.root / path).read_bytes() == data for path, data in original.items()))

    def test_duplicate_batch_or_source_is_exclusive(self):
        self.authorize()
        self.completed(11025, generated=True)
        self.run_batch()
        with self.assertRaises(FileExistsError):
            self.run_batch()
        with self.assertRaisesRegex(FileExistsError, "already assigned"):
            self.run_batch(batch=2)
        self.assertFalse((self.new / "observability_work/manifest_batch_002.json").exists())

    def test_existing_mirror_blocks_before_any_publication(self):
        self.authorize()
        self.completed(11025, generated=True)
        aid = reconcile.capture_identity(11025, 3, "source")
        existing = self.new / "observability_work/native_rgb" / f"{aid}.png"
        self.write(existing, b"retained synthetic bytes")
        with self.assertRaises(FileExistsError):
            self.run_batch()
        self.assertEqual(existing.read_bytes(), b"retained synthetic bytes")
        self.assertFalse((self.new / "observability_work/manifest_batch_001.json").exists())

    def test_resolved_technical_source_keeps_available_images(self):
        self.authorize()
        self.interrupted(11025)
        result = self.run_batch()
        self.assertEqual(result["native_capture_count"], 2)
        manifest = reconcile.read(self.new / "observability_work/manifest_batch_001.json")
        self.assertTrue(all("source_" not in row["image"]["path"] for row in manifest["records"]))
        self.assertTrue(all(set(row) == {"annotation_id", "boundary", "image"} for row in manifest["records"]))

    def test_unresolved_source_or_wrong_seed_fails(self):
        self.authorize()
        with self.assertRaisesRegex(ValueError, "post-exit"):
            self.run_batch()
        for seeds in ((11024,), (99101,), (11025, 11025)):
            with self.assertRaises(ValueError):
                self.run_batch(seeds)

    def test_candidate_hash_change_is_rejected(self):
        self.authorize()
        directory = self.completed(11025, generated=True)
        path = directory / "candidate_manifest.json"
        self.write(path, {**reconcile.read(path), "changed": True})
        with self.assertRaisesRegex(ValueError, "post-exit binding"):
            self.run_batch()

    def test_no_image_source_still_cannot_be_reassigned_to_another_batch(self):
        self.authorize()
        self.completed(11025, generated=False)
        self.assertEqual(self.run_batch()["native_capture_count"], 0)
        with self.assertRaisesRegex(FileExistsError, "already assigned"):
            self.run_batch(batch=2)

    def test_guard_precedes_any_source_read(self):
        with mock.patch.object(common, "validate_authority", side_effect=PermissionError("synthetic denied")), \
                mock.patch.object(helper, "resolved_captures") as read_source:
            with self.assertRaises(PermissionError):
                self.run_batch()
            read_source.assert_not_called()


if __name__ == "__main__":
    unittest.main()
