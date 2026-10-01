"""Pure V2 reconciliation/commissioning tests; no native execution."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile_vla_five_checkpoint_contrast_recovery_v2 as analysis
import run_vla_five_checkpoint_contrast_recovery_v2 as runner
import vla_contrast_recovery_canonical as canonical
import vla_contrast_recovery_v2_visual_audit as visual
from test_vla_five_checkpoint_contrast_recovery_reconciliation import population_fixture, event_for, make_missing, make_unstarted
from test_vla_five_checkpoint_contrast_visual_audit import fixture as visual_fixture, selected as visual_selected, write_json


def terminal(cells, settings, stop=None):
    retained = 2 if settings["_mode"] == "study" else 0
    return {"assigned_total": len(cells), "counts": {status: sum(c["status"] == status for c in cells) for status in analysis.STATUSES},
            "status": "PROSPECTIVE_STOP" if stop else "QUEUE_EXHAUSTED", "reason": stop, "at": "synthetic",
            "no_rerun_or_replacement": True, "no_further_execution_authorized": True,
            "native_termination_count": sum(runner.native_returncode(c["worker_exit"]["returncode"]) for c in cells[retained:] if c.get("worker_exit")),
            "recovery_authority": runner._authority(settings)}


def study_fixture():
    protocol, rows, offline, queue, cells = population_fixture()
    for cell in cells:
        cell["validation"] = {"passed": True, "derived_matched_isolation": copy.deepcopy(cell["result"]["matched_isolation"])}
    cells[1]["artifacts"]["result"]["sha256"] = analysis.PRESERVED_SHAS[1]
    rows[1]["matched_isolation"]["shared_ungated"].update(passed=False, initial_environment_mismatches=["randomization"])
    cells[1]["worker_exit"]["returncode"] = 2
    settings = {"_mode": "study", "_authority": {"execution_commit": "b" * 40}, "_amendment_sha256": "c" * 64,
                "systemic_stop": {"maximum_native_missing": 2}}
    queue.update(completed_count=2, remaining_count=478, remaining_cells=queue["assigned_cells"][2:], cells=queue["assigned_cells"][2:],
                 completed_cells=[{**queue["assigned_cells"][i], **copy.deepcopy(cells[i]["artifacts"])} for i in range(2)])
    return protocol, rows, offline, queue, cells, settings


class PurePopulationTests(unittest.TestCase):
    def setUp(self):
        self.protocol, self.rows, self.offline, self.queue, self.cells, self.settings = study_fixture()

    def account(self, stop=None):
        return analysis.account_population(self.protocol, self.settings, self.cells, terminal(self.cells, self.settings, stop))

    def test_exact478_queue_preserves_two_raw_observations(self):
        self.assertEqual(len(analysis.validate_queue(self.protocol, self.queue)), 480)
        self.queue["cells"] = self.queue["assigned_cells"][1:]
        with self.assertRaises(ValueError):
            analysis.validate_queue(self.protocol, self.queue)

    def test_full480_uses_unchanged_frozen_estimator_on_only_documented_comparison_view(self):
        before = copy.deepcopy(self.rows[1])
        accounting = self.account()
        result, publication, views, projections = analysis.scientific_analysis(self.protocol, accounting, self.offline, {})
        expected = analysis.legacy.frozen.analyze_rows(self.protocol, views, self.offline, {})
        self.assertEqual((result, publication), expected)
        self.assertEqual(self.rows[1], before)
        self.assertFalse(self.rows[1]["matched_isolation"]["shared_ungated"]["passed"])
        self.assertTrue(views[1]["matched_isolation"]["shared_ungated"]["passed"])
        self.assertEqual(len(projections), 1)
        self.assertEqual(projections[0]["projected_field"], "matched_isolation")
        self.assertEqual(result["completeness"]["actual_first_calls_after_worker_model_load"], 450)

    def test_one_missing_or_last_cell_integrity_failure_withholds_all_estimators(self):
        make_missing(self.cells[2])
        self.cells[2]["validation"] = None
        accounting = self.account()
        with mock.patch.object(analysis.legacy.frozen, "analyze_rows", side_effect=AssertionError("forbidden")):
            result, _, rows, _ = analysis.scientific_analysis(self.protocol, accounting, None, {})
        self.assertIsNone(rows)
        self.assertTrue(all(c["estimate"] is None and c["confidence_interval"] is None and c["holm_adjusted_p"] is None for c in result["primary_comparisons"]))
        self.protocol, self.rows, self.offline, self.queue, self.cells, self.settings = study_fixture()
        self.cells[-1]["validation"]["passed"] = False
        accounting = self.account("scientific_integrity_failure")
        self.assertEqual(accounting["status_counts"]["COMPLETE"], 480)
        self.assertFalse(accounting["frozen_complete_analysis_eligible"])
        with mock.patch.object(analysis.legacy.frozen, "analyze_rows", side_effect=AssertionError("forbidden")):
            self.assertIsNone(analysis.scientific_analysis(self.protocol, accounting, None, {})[2])

    def test_native_event_count_excludes_retained_integrity_exit_but_includes_new_teardown(self):
        self.cells[2]["worker_exit"].update(returncode=-11, native_termination=True, signal=11)
        accounting = self.account()
        self.assertEqual(accounting["new_native_termination_events"], 1)
        wrong = terminal(self.cells, self.settings)
        wrong["native_termination_count"] = 0
        with self.assertRaises(ValueError):
            analysis.account_population(self.protocol, self.settings, self.cells, wrong)

    def test_historical_hash_or_genuine_derived_failure_cannot_be_projected_away(self):
        self.cells[1]["artifacts"]["result"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.account()
        self.cells[1]["validation"]["passed"] = False
        with self.assertRaises(ValueError):
            analysis.analysis_view(self.cells)

    def test_commissioning_cannot_call480_scientific_estimator(self):
        with self.assertRaisesRegex(ValueError, "Commissioning"):
            analysis.scientific_analysis(self.protocol, {"mode": "commission"}, None, {})

    def test_duplicate_missing_or_reordered_cell_rejected(self):
        self.cells[2], self.cells[3] = self.cells[3], self.cells[2]
        with self.assertRaises(ValueError):
            self.account()

    def test_counts_only_preserves_observed_rejection_class_legal_set_and_all480_slots(self):
        make_missing(self.cells[-1])
        self.cells[-1]["validation"] = None
        accounting = self.account()
        _, publication, _, _ = analysis.scientific_analysis(self.protocol, accounting, None, {})
        self.assertEqual(len(publication["assigned_cell_observations"]), 480)
        rejected = next(row for row in publication["assigned_cell_observations"] if row["seed"] == 12001 and row["variant"] == "model_42_strong")
        self.assertEqual(rejected["first_rejection"], {"expected_phase": 3, "predicted_phase": 0, "legal_set": [2, 3]})
        self.assertIsNone(publication["assigned_cell_observations"][-1]["observed_success"])
        self.assertEqual(accounting["variants"]["model_42_strong"]["observed_first_rejected_boundary_counts"]["3"], 1)

    def test_retained_provenance_allowlist_never_decodes_checkpoint_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            row = self.cells[1]["result"]
            record = copy.deepcopy(self.queue["completed_cells"][1])
            record["historical_matched_isolation"] = copy.deepcopy(row["matched_isolation"])
            refs = {}
            for label in ("result", "claim", "completion", "launch", "worker_exit"):
                path = root / f"synthetic/{label}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"synthetic": True}))
                refs[label] = {"path": str(path.relative_to(root)), "sha256": runner.sha(path)}
            journal = root / "synthetic/predictions.jsonl"
            journal.write_text("".join(json.dumps({"cell_id": self.cells[1]["cell_id"], "recorded_at": "synthetic", "decision": decision}) + "\n" for decision in row["decisions"]))
            refs["prediction_journal"] = {"path": str(journal.relative_to(root)), "sha256": runner.sha(journal)}
            record.update(refs)
            checkpoint = root / record["checkpoint"]["path"]
            checkpoint.parent.mkdir(parents=True, exist_ok=True)
            checkpoint.write_bytes(b"\x80\xff\x00not-json-or-a-readable-model")
            with mock.patch.object(analysis, "ROOT", root), mock.patch.object(runner, "read_complete", return_value=row), \
                 mock.patch.object(analysis, "derive_validation", return_value=self.cells[1]["validation"]):
                observed = analysis._read_retained_cell(self.protocol, self.settings, record, {})
            self.assertNotIn("checkpoint", observed["artifacts"])
            self.assertEqual(observed["result"], row)

    def test_new_versioned_counts_writer_is_compact_exclusive_and_preserves_raw_flags(self):
        for cell in self.cells[2:]:
            make_unstarted(cell)
            cell["validation"] = None
        accounting = self.account("v2_parent_reconciliation_mismatch")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = copy.deepcopy(self.settings)
            settings["outputs"] = {"namespace": analysis.NAMESPACE, "visualization": analysis.NAMESPACE + "/visualization"}
            settings["outputs"].update({key: f"{analysis.NAMESPACE}/{key}.json" for key in (
                "study", "analysis", "publication_data", "reconciliation", "canonical_validation_records", "analysis_view")})
            with mock.patch.object(analysis, "ROOT", root), mock.patch.object(runner, "read_amendment", return_value=settings), \
                 mock.patch.object(analysis.legacy.frozen.runner, "read_protocol", return_value=self.protocol), \
                 mock.patch.object(analysis, "load_population", return_value=(settings, accounting, {})), \
                 mock.patch.object(analysis.legacy.frozen, "analyze_rows", side_effect=AssertionError("no estimator")):
                self.assertEqual(analysis.reconcile(validate_only=True)["status_counts"]["COMPLETE"], 2)
                self.assertEqual(list(root.rglob("*.json")), [])
                self.assertEqual(analysis.reconcile()["scientific_analysis"], "WITHHELD_COUNTS_ONLY")
                with self.assertRaises(FileExistsError):
                    analysis.reconcile()
            study = json.loads((root / settings["outputs"]["study"]).read_text())
            self.assertNotIn("result", study["cells"][1])
            self.assertNotIn("saved_parent_validation", study["cells"][1])
            records = json.loads((root / settings["outputs"]["canonical_validation_records"]).read_text())
            self.assertEqual(len(records["retained_derived_validations"]), 2)
            self.assertFalse(self.cells[1]["result"]["matched_isolation"]["shared_ungated"]["passed"])


class CommissionFilesystemTests(unittest.TestCase):
    """The same20-cell production reader/parent functions over synthetic files."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.protocol, rows, _, _, _ = population_fixture()
        self.protocol_path = self.root / "eval/research/synthetic_protocol.json"
        self.protocol_path.parent.mkdir(parents=True)
        self.protocol_path.write_text(json.dumps(self.protocol))
        self.protocol_sha = runner.sha(self.protocol_path)
        self.settings = {"_mode": "commission", "_manifest_path": "synthetic/manifest.json", "_manifest_sha256": "d" * 64,
                         "_authority": {"execution_commit": "b" * 40},
                         "outputs": {"namespace": "artifacts/research/synthetic_v2_commission", "visualization": "artifacts/research/synthetic_v2_commission/visualization"},
                         "original_protocol": {"path": str(self.protocol_path.relative_to(self.root)), "sha256": self.protocol_sha},
                         "implementation_sha256": {}, "systemic_stop": {"maximum_native_missing": 1},
                         "commission_cells": [{"seed": seed, "variant": variant} for seed, variant in analysis.commission_keys()]}
        for target, name, value in ((analysis, "ROOT", self.root), (runner, "ROOT", self.root), (runner.v1, "ROOT", self.root),
                                    (runner.original, "ROOT", self.root), (runner.original, "PROTOCOL", self.protocol_path),
                                    (runner, "ORIGINAL_SHA", self.protocol_sha), (runner.v1, "ORIGINAL_SHA", self.protocol_sha),
                                    (runner.original, "fingerprint", lambda protocol: {"synthetic": True})):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        indexed = {(row["seed"], row["variant"]): row for row in rows}
        self.cells = []
        for index, (seed, variant) in enumerate(analysis.commission_keys()):
            row = copy.deepcopy(indexed[(12002 if seed == 992001 else 12003, variant)])
            row.update(seed=seed, worker_process_id=300000 + index,
                       model_call_start_index_in_worker=0 if row["model_seed"] is not None else None,
                       randomization={"object_offsets_m": {"spoon": (.001, -.002)}, "mass_scale": 1.0, "friction_scale": 1.0})
            for decision in row["decisions"]:
                decision["model_call_index_in_worker"] = decision["decision_index"]
                decision["first_call_in_worker_for_model"] = decision["decision_index"] == 0
            row["matched_isolation"], row["matched_reference_unavailable"] = runner._matched_isolation(
                SimpleNamespace(isolation_pair=analysis.legacy.frozen._isolation_pair), self.protocol, self.settings, row)
            self.write_cell(row)
        t = terminal(self.cells, self.settings)
        self.write(self.root / self.settings["outputs"]["namespace"] / "terminal.json", t)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return {"path": str(path.relative_to(self.root)), "sha256": runner.sha(path), "bytes": path.stat().st_size}

    def write_cell(self, row):
        seed, variant = row["seed"], row["variant"]
        paths = runner.paths_for(self.settings, seed, variant)
        authority = runner._authority(self.settings)
        assignment = analysis.assignment_registry(self.protocol, [(seed, variant)])[0]
        launch = {"mode": "commission", "seed": seed, "variant": variant, "outputs": self.settings["outputs"],
                  "amendment_path": None, "manifest_path": self.settings["_manifest_path"], "parent_commit": authority["parent_commit"]}
        launch_ref = self.write(paths["launches"], launch)
        claim = {key: assignment[key] for key in ("cell_id", "seed", "variant", "model_seed", "condition", "checkpoint")}
        claim.update(worker_pid=row["worker_process_id"], parent_pid=123, parent_commit=authority["parent_commit"], start_timestamp="synthetic",
                     protocol_sha256=self.protocol_sha, amendment_sha256=None, recovery_authority=authority, launch_sha256=launch_ref["sha256"])
        claim_ref = self.write(paths["claims"], claim)
        self.write(paths["ready"], {"cell_id": assignment["cell_id"], "worker_pid": row["worker_process_id"], "launch_sha256": launch_ref["sha256"]})
        paths["predictions"].parent.mkdir(parents=True, exist_ok=True)
        paths["predictions"].write_text("".join(json.dumps({"cell_id": assignment["cell_id"], "recorded_at": "synthetic", "decision": decision}) + "\n" for decision in row["decisions"]))
        result_ref = self.write(paths["episodes"], {"schema_version": "mise.research.five-checkpoint-contrast-episode.v1",
                                "classification": "NON_STUDY_DIAGNOSTIC", "fingerprint": {"synthetic": True},
                                "recovery_authority": authority, "authority": {"execution_commit": authority["parent_commit"]}, "result": row})
        self.write(paths["completed"], {"cell_id": assignment["cell_id"], "seed": seed, "variant": variant, "worker_pid": row["worker_process_id"],
                                      "result_sha256": result_ref["sha256"], "claim_sha256": claim_ref["sha256"],
                                      "prediction_journal_sha256": runner.sha(paths["predictions"]), "environment_closed_before_result_publication": True})
        child_ref = self.write(paths["child_telemetry"], {"cell_id": assignment["cell_id"], "start": {"pid": row["worker_process_id"]},
                                                        "end": {"pid": row["worker_process_id"], "environment_closed": True, "exactly_one_evaluation_call": True}})
        paths["log"].parent.mkdir(parents=True, exist_ok=True)
        paths["log"].write_text("synthetic, no process launched")
        cell = {"cell_id": assignment["cell_id"], "seed": seed, "variant": variant, "status": "COMPLETE", "result": row}
        event = event_for(cell)
        event.update(log=str(paths["log"].relative_to(self.root)), log_sha256=runner.sha(paths["log"]),
                     child_telemetry=child_ref["path"], child_telemetry_sha256=child_ref["sha256"])
        self.write(paths["worker_exits"], event)
        self.write(paths["parent_validation"], analysis.validate_parent_cell(self.protocol, self.settings, seed, variant))
        cell["worker_exit"] = event
        self.cells.append(cell)

    def test_full20_same_parent_path_verifies30_roundtrips_and20_protocol_boundaries(self):
        with mock.patch.object(analysis.legacy.frozen, "analyze_rows", side_effect=AssertionError("commissioning must never estimate")):
            report = analysis.validate_commissioning(self.protocol, self.settings, analysis.commission_keys())
        self.assertTrue(report["passed"])
        self.assertEqual(report["clean_worker_exits"], 20)
        self.assertEqual(report["exact_json_list_vs_runtime_tuple_comparisons_verified"], 30)
        self.assertEqual(report["protocol_bytes_present_vs_absent_audits_verified"], 20)
        self.assertEqual(report["manifest_sha256"], self.settings["_manifest_sha256"])
        self.assertEqual(report["recovery_authority"], runner._authority(self.settings))

    def test_saved_parent_record_drift_blocks_full_path(self):
        path = runner.paths_for(self.settings, *analysis.commission_keys()[1])["parent_validation"]
        record = json.loads(path.read_text())
        record["validation"]["passed"] = False
        self.write(path, record)
        with self.assertRaisesRegex(ValueError, "parent validation differs"):
            analysis.validate_commissioning(self.protocol, self.settings, analysis.commission_keys())

    def test_worker_raw_typed_audit_cannot_change_values_even_with_same_pass_flag(self):
        key = analysis.commission_keys()[1]
        row = runner.read_complete(self.protocol, self.settings, *key)
        audit = row["v2_comparison_validation"]["matched_references"]["shared_ungated"]["comparison"]
        audit["canonical_right"] = ["string", "fabricated"]
        reference = runner.read_complete(self.protocol, self.settings, key[0], "ungated")
        with self.assertRaisesRegex(ValueError, "Canonical comparison audit"):
            analysis.validate_recorded_metadata_audit(audit, reference, row)

    def test_typed_raw_operand_value_change_without_canonical_update_is_detected(self):
        key = analysis.commission_keys()[1]
        row = runner.read_complete(self.protocol, self.settings, *key)
        audit = row["v2_comparison_validation"]["matched_references"]["shared_ungated"]["comparison"]
        mapping = dict(audit["raw_right"]["items"])
        randomization = dict(mapping["randomization"]["items"])
        offsets = dict(randomization["object_offsets_m"]["items"])
        offsets["spoon"]["items"][0]["value"] += .001
        reference = runner.read_complete(self.protocol, self.settings, key[0], "ungated")
        with self.assertRaisesRegex(ValueError, "raw typed operand"):
            analysis.validate_recorded_metadata_audit(audit, reference, row)

    def test_genuine_complete_execution_scalar_type_mismatch_is_retained_as_failed_validation(self):
        key = analysis.commission_keys()[1]
        row = runner.read_complete(self.protocol, self.settings, *key)
        row["control_steps"] = float(row["control_steps"])
        row["matched_isolation"], row["matched_reference_unavailable"] = runner._matched_isolation(
            SimpleNamespace(isolation_pair=analysis.legacy.frozen._isolation_pair), self.protocol, self.settings, row)
        self.assertFalse(row["matched_isolation"]["shared_ungated_complete_execution"]["passed"])
        derived = analysis.derive_validation(self.protocol, self.settings, row, {})
        self.assertFalse(derived["passed"])
        self.assertEqual(derived["derived_matched_isolation"]["shared_ungated_complete_execution"]["mismatched_fields"], ["control_steps"])

    def test_technical_missing_bookkeeping_does_not_invent_endpoint_or_force_parent_mismatch(self):
        key = analysis.commission_keys()[-1]
        paths = runner.paths_for(self.settings, *key)
        paths["completed"].unlink()  # Synthetic files only, simulating absent publication.
        event = json.loads(paths["worker_exits"].read_text())
        event.update(returncode=-11, native_termination=True, signal=11, valid_completion=False)
        exit_ref = self.write(paths["worker_exits"], event)
        self.write(paths["missing"], {"cell_id": runner.cell_id(*key), "status": "TECHNICAL_MISSING_NATIVE_RUNTIME",
                                     "claim_sha256": runner.sha(paths["claims"]), "worker_exit_sha256": exit_ref["sha256"],
                                     "scientific_success": None, "gate_rejection": None,
                                     "retained_partial_result": str(paths["episodes"].relative_to(self.root)),
                                     "prediction_journal": str(paths["predictions"].relative_to(self.root)),
                                     "prediction_journal_sha256": runner.sha(paths["predictions"])})
        report = analysis.validate_parent_cell(self.protocol, self.settings, *key)
        self.assertTrue(report["passed"])
        self.assertFalse(report["scientific_endpoint_available"])
        self.assertIsNone(report["validation"])

    def test_protocol_wrong_asserted_length_and_extra_assigned_artifact_are_rejected(self):
        self.settings["original_protocol"]["bytes"] = 0
        with self.assertRaisesRegex(ValueError, "byte-length"):
            analysis.validate_commissioning(self.protocol, self.settings, analysis.commission_keys())
        del self.settings["original_protocol"]["bytes"]
        path = runner.paths_for(self.settings, *analysis.commission_keys()[0])["claims"].parent / "seed_992099_ungated.json"
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Unassigned"):
            analysis.validate_commissioning(self.protocol, self.settings, analysis.commission_keys())


class MixedVisualTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.protocol, self.rows = visual_fixture(self.root)
        source = self.root / visual.SOURCE
        source.write_bytes((Path(__file__).resolve().parents[1] / visual.SOURCE).read_bytes())
        self.protocol["source_sha256"][visual.SOURCE] = visual.frozen.sha(source)
        self.original_namespace = self.protocol["outputs"]["visualization"]
        self.namespaces = {f"model_{model}_{condition}": self.original_namespace for model in visual.frozen.MODELS for condition in visual.frozen.FACTORS}

    def split_namespaces(self):
        new_namespace = "artifacts/research/synthetic_v2_images/seed_12001"
        for row in self.rows:
            if row["seed"] != 12001 or row["variant"] in ("ungated", "model_42_clean"):
                continue
            old_dir = self.root / self.original_namespace / row["variant"]
            new_dir = self.root / new_namespace / row["variant"]
            new_dir.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old_dir), new_dir)  # Only generated temporary fixtures.
            self.namespaces[row["variant"]] = new_namespace
            for frame in row["visualization_frames"]:
                for kind in ("raw", "gate"):
                    frame[f"{kind}_path"] = frame[f"{kind}_path"].replace(self.original_namespace, new_namespace, 1)
            write_json(new_dir / "manifest.json", {"schema_version": visual.frozen.MANIFEST_SCHEMA,
                                                   "episode_failure": row["failure"], "frames": row["visualization_frames"]})

    def test_one_root_equals_every_original_scientific_check(self):
        original = visual.frozen.validate_visualization(self.protocol, self.rows, self.root)
        mixed = visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)
        mixed.pop("v2_mixed_root_routing")
        self.assertEqual(mixed, original)

    def test_retained_v1_plus14_v2_streams_validate_without_pixel_mutation(self):
        self.split_namespaces()
        before = {str(path): visual.frozen.sha(path) for path in self.root.rglob("*.png")}
        result = visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)
        self.assertEqual(result["selected_streams"], 15)
        self.assertEqual(result["image_count"], 30)
        self.assertEqual(before, {str(path): visual.frozen.sha(path) for path in self.root.rglob("*.png")})
        self.assertFalse(result["v2_mixed_root_routing"]["scientific_checks_modified"])

    def test_missing_stream_or_extra_original_namespace_file_rejected(self):
        self.split_namespaces()
        path = self.root / self.original_namespace / "unexpected.png"
        path.write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "Missing/extra"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)
        del self.namespaces["model_42_clean"]
        with self.assertRaisesRegex(ValueError, "fifteen"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)

    def test_routed_hash_drift_or_frozen_validator_drift_rejected(self):
        self.split_namespaces()
        path = self.root / visual_selected(self.rows, "model_123_clean")["visualization_frames"][0]["raw_path"]
        path.write_bytes(path.read_bytes() + b"drift")
        with self.assertRaisesRegex(ValueError, "file hash"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)
        (self.root / visual.SOURCE).write_text("changed")
        with self.assertRaisesRegex(ValueError, "validator source"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)

    def test_genuine_common_raw_prefix_change_rejected_after_consistent_rehash(self):
        self.split_namespaces()
        row = visual_selected(self.rows, "model_123_clean")
        frame = row["visualization_frames"][0]
        pixels = visual.frozen.np.zeros((256, 256, 3), dtype=visual.frozen.np.uint8)
        rgb_sha = hashlib.sha256(pixels.tobytes()).hexdigest()
        for kind in ("raw", "gate"):
            path = self.root / frame[f"{kind}_path"]
            visual.frozen.Image.fromarray(pixels).save(path)
            frame[f"{kind}_file_sha256"] = visual.frozen.sha(path)
            frame[f"{kind}_rgb_sha256"] = rgb_sha
            frame["decision"]["image_transform"][f"{kind}_rgb_sha256"] = rgb_sha
        write_json(self.root / self.namespaces[row["variant"]] / row["variant"] / "manifest.json",
                   {"schema_version": visual.frozen.MANIFEST_SCHEMA, "episode_failure": None, "frames": [frame]})
        with self.assertRaisesRegex(ValueError, "Matched raw image mismatch"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)

    def test_routed_manifest_reached_decision_mismatch_rejected(self):
        self.split_namespaces()
        path = self.root / self.namespaces["model_42_moderate"] / "model_42_moderate" / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["frames"] = []
        write_json(path, manifest)
        with self.assertRaisesRegex(ValueError, "manifest/episode mismatch"):
            visual.validate_mixed_visualization(self.protocol, self.rows, self.root, self.namespaces)


if __name__ == "__main__":
    unittest.main()
