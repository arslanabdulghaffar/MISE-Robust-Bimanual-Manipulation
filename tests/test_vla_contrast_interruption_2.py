"""Pure temporary-fixture regressions; no study, model, or analysis imports."""

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/archive_vla_contrast_interruption_2.py"
SPEC = importlib.util.spec_from_file_location("interruption_archiver", SCRIPT)
archive = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive)


def assignments():
    protocol = {"models": {"checkpoints": {seed: {"path": f"fixture/seed_{seed}.pt", "sha256": str(seed)}
                                               for seed in archive.MODELS}}}
    rows = archive.registry(protocol)
    queue = {"assigned_total": 480, "completed_count": 2, "remaining_count": 478,
             "assigned_cells": copy.deepcopy(rows), "remaining_cells": copy.deepcopy(rows[2:]), "cells": copy.deepcopy(rows[2:])}
    return protocol, rows, queue


class RegistryTests(unittest.TestCase):
    def test_exact_registry_and_partition(self):
        protocol, rows, queue = assignments()
        self.assertEqual(rows, archive.validate_registry(protocol, queue))
        ids = [row["cell_id"] for row in rows]
        archive.validate_partition(rows, ids[:208], ids[208:209], ids[209:])
        self.assertEqual(rows[208]["cell_id"], archive.ORPHAN)

    def test_wrong_queue_accounting(self):
        protocol, _, queue = assignments()
        queue["assigned_total"] = 479
        with self.assertRaises(ValueError):
            archive.validate_registry(protocol, queue)

    def test_duplicate_registry_rejected(self):
        protocol, _, queue = assignments()
        queue["assigned_cells"][7] = queue["assigned_cells"][6]
        with self.assertRaises(ValueError):
            archive.validate_registry(protocol, queue)

    def test_reordered_registry_rejected(self):
        protocol, _, queue = assignments()
        queue["assigned_cells"][5:7] = reversed(queue["assigned_cells"][5:7])
        with self.assertRaises(ValueError):
            archive.validate_registry(protocol, queue)

    def test_reordered_suffix_rejected(self):
        protocol, _, queue = assignments()
        queue["remaining_cells"][0:2] = reversed(queue["remaining_cells"][0:2])
        with self.assertRaises(ValueError):
            archive.validate_registry(protocol, queue)

    def test_wrong_partition_counts(self):
        _, rows, _ = assignments()
        ids = [row["cell_id"] for row in rows]
        with self.assertRaises(ValueError):
            archive.validate_partition(rows, ids[:207], ids[207:209], ids[209:])

    def test_orphan_not_promoted_to_complete(self):
        _, rows, _ = assignments()
        ids = [row["cell_id"] for row in rows]
        with self.assertRaises(ValueError):
            archive.validate_partition(rows, ids[:209], [], ids[209:])

    def test_orphan_not_replaced_with_an_unstarted_cell(self):
        _, rows, _ = assignments()
        ids = [row["cell_id"] for row in rows]
        with self.assertRaises(ValueError):
            archive.validate_partition(rows, ids[:208], ids[209:210], ids[208:209] + ids[210:])

    def test_unstarted_file_in_every_namespace_rejected(self):
        cell = "seed_12014_model_42_clean"
        for namespace in (archive.ORIGINAL, archive.ORIGINAL_EPISODES, archive.V1, archive.NAMESPACE):
            with self.subTest(namespace=namespace), self.assertRaises(ValueError):
                archive.assert_unstarted_absent([cell], [f"{namespace}/claims/{cell}.json"])

    def test_unstarted_prediction_or_result_rejected(self):
        cell = "seed_12030_model_7777_strong"
        for suffix in (".json", ".jsonl", ".log", "/raw.png"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                archive.assert_unstarted_absent([cell], [f"{archive.NAMESPACE}/unknown/{cell}{suffix}"])

    def test_completed_orphan_paths_not_unstarted(self):
        archive.assert_unstarted_absent(["seed_12014_model_42_clean"],
                                       [f"{archive.NAMESPACE}/claims/{archive.ORPHAN}.json"])


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.path = self.root / "record.json"
        self.path.write_bytes(b'{"provenance":true}\n')

    def tearDown(self):
        self.temp.cleanup()

    def test_hash_and_byte_reference(self):
        evidence = archive.Evidence(self.root)
        expected = archive.byte_ref("record.json", self.path.read_bytes())
        self.assertEqual(evidence.ref("record.json", expected), expected)
        evidence.recheck()

    def test_hash_mutation_rejected(self):
        evidence = archive.Evidence(self.root)
        evidence.ref("record.json")
        self.path.write_bytes(b'{"provenance":false}\n')
        with self.assertRaises(ValueError):
            evidence.recheck()

    def test_wrong_byte_count_rejected(self):
        expected = archive.byte_ref("record.json", self.path.read_bytes())
        expected["bytes"] += 1
        with self.assertRaises(ValueError):
            archive.Evidence(self.root).bound(expected)

    def test_nested_reference_checked(self):
        expected = archive.byte_ref("record.json", self.path.read_bytes())
        expected["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            archive.Evidence(self.root).nested_refs({"nested": [expected]})

    def test_protected_file_cannot_be_opened(self):
        with self.assertRaises(ValueError):
            archive.Evidence(self.root).ref(archive.PROTECTED[0])

    def test_symlink_rejected(self):
        (self.root / "alias.json").symlink_to(self.path)
        with self.assertRaises(ValueError):
            archive.Evidence(self.root).ref("alias.json")

    def test_no_overwrite_checks_all_outputs_before_writing(self):
        original = self.path.read_bytes()
        with self.assertRaises(ValueError):
            archive.exclusive_write_all(self.root, {"new.json": {"one": 1}, "record.json": {"replace": True}})
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse((self.root / "new.json").exists())

    def test_exclusive_new_output_roundtrip_and_repeat_forbidden(self):
        values = {"one.json": {"count": 208}, "two.json": {"cause": None}}
        archive.exclusive_write_all(self.root, values)
        self.assertEqual(json.loads((self.root / "one.json").read_text()), values["one.json"])
        with self.assertRaises(ValueError):
            archive.exclusive_write_all(self.root, values)


class OrphanTests(unittest.TestCase):
    def fixture(self):
        _, rows, _ = assignments()
        row = rows[208]
        refs = {key: {"path": archive.cell_paths(archive.ORPHAN)[key], "sha256": "f" * 64}
                for key in archive.ORPHAN_KINDS}
        claim = {key: row[key] for key in ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint")}
        claim.update(parent_commit=archive.HEAD, amendment_sha256=archive.AMENDMENT_SHA,
                     protocol_sha256=archive.PROTOCOL_SHA, launch_sha256=refs["launch"]["sha256"],
                     worker_pid=3, parent_pid=2, start_timestamp="2026-10-01T07:18:32+00:00",
                     recovery_authority={"parent_commit": archive.HEAD, "original_protocol_sha256": archive.PROTOCOL_SHA,
                                         "amendment_sha256": archive.AMENDMENT_SHA, "diagnostic_manifest_sha256": None, "mode": "study"})
        launch = {"seed": row["seed"], "variant": row["variant"], "parent_commit": archive.HEAD,
                  "mode": "study", "amendment_path": archive.AMENDMENT, "manifest_path": None}
        ready = {"cell_id": archive.ORPHAN, "worker_pid": 3, "launch_sha256": refs["launch"]["sha256"],
                 "child_start": {"pid": 3}}
        return row, refs, {"claim": claim, "launch": launch, "ready": ready}

    def test_orphan_preserved_with_unknown_cause(self):
        orphan = archive.validate_orphan(*self.fixture())
        self.assertEqual(orphan["status"], "CLAIMED_INCOMPLETE")
        self.assertEqual(orphan["termination_cause"], "unknown")
        self.assertIsNone(orphan["scientific_outcome"])
        self.assertFalse(orphan["worker_exit_record_present"])
        self.assertFalse(orphan["rerun_allowed"])

    def test_synthetic_exit_rejected(self):
        row, refs, docs = self.fixture()
        refs["worker_exit"] = {"path": "fake.json", "sha256": "f" * 64}
        with self.assertRaises(ValueError):
            archive.validate_orphan(row, refs, docs)

    def test_synthetic_completion_rejected(self):
        row, refs, docs = self.fixture()
        refs["completion"] = {"path": "fake.json", "sha256": "f" * 64}
        with self.assertRaises(ValueError):
            archive.validate_orphan(row, refs, docs)

    def test_removed_orphan_claim_rejected(self):
        row, refs, docs = self.fixture()
        del refs["claim"]
        with self.assertRaises(ValueError):
            archive.validate_orphan(row, refs, docs)

    def test_pid_substitution_rejected(self):
        row, refs, docs = self.fixture()
        docs["ready"]["worker_pid"] = 9
        with self.assertRaises(ValueError):
            archive.validate_orphan(row, refs, docs)


if __name__ == "__main__":
    unittest.main()
