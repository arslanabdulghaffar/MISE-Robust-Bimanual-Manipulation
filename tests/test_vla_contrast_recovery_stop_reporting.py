"""Pure post-stop reporting checks; no actual study reads or native execution."""

import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile_vla_five_checkpoint_contrast_recovery_stop as stop
from test_vla_five_checkpoint_contrast_recovery_reconciliation import population_fixture, make_unstarted, terminal_for


def stopped_fixture():
    protocol, _, _, queue, cells = population_fixture()
    for cell in cells[2:]:
        make_unstarted(cell)
    cells[1]["result"]["matched_isolation"]["shared_ungated"].update(
        passed=False, initial_environment_mismatches=["randomization"])
    cells[1]["worker_exit"]["returncode"] = 2
    terminal = terminal_for(cells, stop="scientific_integrity_failure")
    accounting = stop.frozen.account_assigned_population(protocol, queue, cells, terminal)
    return protocol, queue, accounting


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.data = b"synthetic-only protocol bytes"
        self.sha = hashlib.sha256(self.data).hexdigest()
        patch = mock.patch.object(stop, "PROTOCOL_SHA", self.sha)
        patch.start()
        self.addCleanup(patch.stop)
        self.reference = {"path": stop.PROTOCOL_PATH, "sha256": self.sha}
        self.queue = {"original_protocol": {**self.reference, "bytes": len(self.data)}, "preserved_nested": {"values": [1, 2]}}

    def project(self):
        return stop.project_protocol_reference(self.queue, self.reference, self.data)

    def test_extra_verified_bytes_are_projected_only_on_deep_copy(self):
        before = copy.deepcopy(self.queue)
        projected, audit = self.project()
        self.assertEqual(self.queue, before)
        self.assertEqual(projected["original_protocol"], self.reference)
        self.assertEqual(audit["actual_protocol_bytes"], len(self.data))
        self.assertFalse(audit["raw_queue_modified"])
        projected["preserved_nested"]["values"].append(3)
        self.assertEqual(self.queue, before)

    def test_missing_optional_byte_field_is_identity_projection(self):
        del self.queue["original_protocol"]["bytes"]
        projected, _ = self.project()
        self.assertEqual(projected, self.queue)

    def test_wrong_or_noninteger_bytes_rejected(self):
        for value in (len(self.data) + 1, True, str(len(self.data)), None):
            self.queue["original_protocol"]["bytes"] = value
            with self.assertRaisesRegex(ValueError, "byte count"):
                self.project()

    def test_path_sha_unknown_metadata_or_actual_byte_drift_rejected(self):
        original = copy.deepcopy(self.queue)
        for key, value in (("path", "different.yaml"), ("sha256", "0" * 64), ("unverified_extra", 1)):
            self.queue = copy.deepcopy(original)
            self.queue["original_protocol"][key] = value
            with self.assertRaises(ValueError):
                self.project()
        self.queue = original
        with self.assertRaisesRegex(ValueError, "Actual frozen protocol"):
            stop.project_protocol_reference(self.queue, self.reference, self.data + b"changed")


class StoppedPopulationTests(unittest.TestCase):
    def setUp(self):
        self.protocol, self.queue, self.accounting = stopped_fixture()

    def test_physical_success_does_not_erase_independent_integrity_finding(self):
        findings = stop.validate_stopped_accounting(self.accounting)
        self.assertEqual(self.accounting["successes"], 2)
        self.assertEqual(self.accounting["other_scientific_or_integrity_findings"], 0)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["comparison"], "shared_ungated")
        self.assertFalse(findings[0]["recorded_comparison"]["passed"])

    def test_full_population_or_different_status_counts_forbidden(self):
        for mutation in ({"frozen_complete_analysis_eligible": True}, {"status_counts": {**stop.COUNTS, "COMPLETE": 480}},
                         {"resumed_cells_attempted": 2}, {"resumed_native_termination_events": 1}):
            altered = {**self.accounting, **mutation}
            with self.assertRaises(ValueError):
                stop.validate_stopped_accounting(altered)

    def test_stop_reason_execution_authority_and_recorded_findings_cannot_change(self):
        for field, value in (("status", "QUEUE_EXHAUSTED"), ("reason", "different"), ("no_further_execution_authorized", False)):
            terminal = {**self.accounting["terminal"], field: value}
            with self.assertRaises(ValueError):
                stop.validate_terminal(terminal)
        self.accounting["cells"][1]["result"]["matched_isolation"]["shared_ungated"]["passed"] = True
        with self.assertRaisesRegex(ValueError, "single recorded"):
            stop.validate_stopped_accounting(self.accounting)

    def test_different_cell_or_native_exit_refused(self):
        self.accounting["cells"][1]["variant"] = "model_42_strong"
        with self.assertRaisesRegex(ValueError, "identities"):
            stop.validate_stopped_accounting(self.accounting)
        self.accounting["cells"][1]["variant"] = "model_42_clean"
        self.accounting["cells"][1]["worker_exit"]["returncode"] = -11
        with self.assertRaisesRegex(ValueError, "integrity exit"):
            stop.validate_stopped_accounting(self.accounting)


class ReaderAndWriterTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.protocol, self.queue, self.accounting = stopped_fixture()
        protocol_bytes = b"synthetic-only frozen protocol"
        self.protocol_sha = hashlib.sha256(protocol_bytes).hexdigest()
        self.reference = {"path": stop.PROTOCOL_PATH, "sha256": self.protocol_sha}
        self.queue["original_protocol"] = {**self.reference, "bytes": len(protocol_bytes)}
        self.write(stop.PROTOCOL_PATH, protocol_bytes)
        self.write(stop.QUEUE_PATH, json.dumps(self.queue).encode())
        self.queue_sha = hashlib.sha256((self.root / stop.QUEUE_PATH).read_bytes()).hexdigest()
        self.amendment = {"queue": {"path": stop.QUEUE_PATH, "sha256": self.queue_sha}, "original_protocol": self.reference,
                          "outputs": {"visualization": "synthetic/never-used"}}
        self.write(stop.frozen.AMENDMENT, json.dumps(self.amendment).encode())
        self.amendment["_amendment_sha256"] = hashlib.sha256((self.root / stop.frozen.AMENDMENT).read_bytes()).hexdigest()
        self.terminal_relative = stop.frozen.NAMESPACE + "/terminal.json"
        self.write(self.terminal_relative, json.dumps(self.accounting["terminal"]).encode())
        for target, key, value in ((stop, "ROOT", self.root), (stop.frozen.recovery, "ROOT", self.root),
                                    (stop, "PROTOCOL_SHA", self.protocol_sha), (stop, "QUEUE_SHA", self.queue_sha),
                                    (stop, "_FROZEN_LOAD", self.frozen_load), (stop, "_source_provenance", lambda: {"synthetic_source": "a" * 64}),
                                    (stop.frozen.frozen.runner, "read_protocol", lambda **kw: self.protocol)):
            patch = mock.patch.object(target, key, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def frozen_load(self, amendment_path):
        inventory = {}
        projected, queue_ref = stop.frozen._bound_document(self.root, self.amendment["queue"], inventory)
        self.assertEqual(projected["original_protocol"], self.reference)
        self.assertIn("bytes", json.loads((self.root / stop.QUEUE_PATH).read_text())["original_protocol"])
        terminal_data = (self.root / self.terminal_relative).read_bytes()
        provenance = {"queue": queue_ref, "terminal": {"path": self.terminal_relative, "sha256": hashlib.sha256(terminal_data).hexdigest()},
                      "input_inventory": list(inventory.values())}
        return self.protocol, self.amendment, self.accounting, None, provenance

    def test_scoped_projection_preserves_raw_inventory_and_adds_transparent_provenance(self):
        raw = (self.root / stop.QUEUE_PATH).read_bytes()
        original_reader = stop.frozen._bound_document
        _, _, accounting, offline, provenance = stop.load_stopped_inputs()
        self.assertIs(stop.frozen._bound_document, original_reader)
        self.assertEqual((self.root / stop.QUEUE_PATH).read_bytes(), raw)
        self.assertEqual(provenance["queue"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(accounting["completed_cells_with_recorded_isolation_integrity_finding"], 1)
        self.assertEqual(accounting["other_scientific_or_integrity_findings"], 0)
        self.assertIn("does not mean no isolation", accounting["legacy_other_scientific_or_integrity_findings_interpretation"])
        self.assertFalse(provenance["post_stop_reporting_adapter"]["execution_authorized"])
        self.assertFalse(provenance["post_stop_reporting_adapter"]["full_population_analysis_authorized"])
        self.assertIsNone(offline)

    def test_raw_queue_drift_stops_before_projection(self):
        self.write(stop.QUEUE_PATH, (self.root / stop.QUEUE_PATH).read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            stop.load_stopped_inputs()

    def test_terminal_gate_runs_before_reader_and_other_amendment_forbidden(self):
        terminal = {**self.accounting["terminal"], "counts": {**stop.COUNTS, "COMPLETE": 480}}
        self.write(self.terminal_relative, json.dumps(terminal).encode())
        with mock.patch.object(stop, "_FROZEN_LOAD", side_effect=AssertionError("must not read full population")):
            with self.assertRaises(ValueError):
                stop.load_stopped_inputs()
        with self.assertRaisesRegex(ValueError, "Only the frozen"):
            stop.load_stopped_inputs(self.root / "other.yaml")

    def test_validate_only_writes_no_outputs(self):
        before = set(self.root.rglob("*"))
        with mock.patch.object(sys, "argv", ["report", "--validate-only"]), mock.patch("sys.stdout", new_callable=io.StringIO) as output:
            stop.main()
        self.assertEqual(set(self.root.rglob("*")), before)
        self.assertEqual(json.loads(output.getvalue())["status"], "VALIDATED_COUNTS_ONLY_NO_OUTPUTS_WRITTEN")

    def test_counts_only_exclusive_writer_never_calls_numerical_or_visual_analysis(self):
        with mock.patch.object(stop.frozen.frozen, "analyze_rows", side_effect=AssertionError("forbidden estimator")), \
             mock.patch.object(stop.frozen.frozen, "validate_visualization", side_effect=AssertionError("forbidden full-population visual audit")):
            audit = stop.reconcile_stopped()
        self.assertEqual(audit["scientific_analysis"], "WITHHELD_COUNTS_ONLY")
        result = json.loads((self.root / self.protocol["outputs"]["analysis"]).read_text())
        self.assertEqual(result["operational_recovery_accounting"]["completed_cells_with_recorded_isolation_integrity_finding"], 1)
        self.assertEqual(result["operational_recovery_accounting"]["other_scientific_or_integrity_findings"], 0)
        for comparison in result["primary_comparisons"]:
            self.assertIsNone(comparison["estimate"])
            self.assertIsNone(comparison["confidence_interval"])
            self.assertIsNone(comparison["holm_adjusted_p"])
        with self.assertRaises(FileExistsError):
            stop.reconcile_stopped()


if __name__ == "__main__":
    unittest.main()
