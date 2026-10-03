"""Pure synthetic structural tests: no repository episodes or native execution."""

import ast
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "scripts/reconcile_vla_five_checkpoint_contrast_recovery_v4.py"
SPEC = importlib.util.spec_from_file_location("contrast_recovery_v4_structural", SOURCE)
v4 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v4)


class StructuralRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.rows = v4.synthetic_complete_fixture()

    def row(self, cell_id):
        return next(row for row in self.rows if row["cell_id"] == cell_id)

    def report(self):
        return v4.reconcile_synthetic(self.rows)

    def test_A_full_gated_and_29_controls_with_orphan_is_structurally_eligible(self):
        result = self.report()
        self.assertTrue(result["primary_structural_eligibility"])
        self.assertEqual(result["gated_complete"], 450)
        self.assertEqual(result["complete"], 479)
        self.assertFalse(result["ungated_diagnostic"]["complete_population"])
        self.assertEqual(result["ungated_diagnostic"]["observed_denominator_label"], "29 observed / 30 assigned")
        self.assertFalse(result["repository_primary_analysis_eligible"])
        self.assertEqual(result["evidence_scope"], "SYNTHETIC_ONLY")

    def test_B_any_one_gated_incomplete_blocks(self):
        for cell_id in ("seed_12014_model_42_clean", "seed_12030_model_7777_strong"):
            with self.subTest(cell_id=cell_id):
                rows = deepcopy(self.rows)
                next(row for row in rows if row["cell_id"] == cell_id).update(
                    status="UNSTARTED", result_sha256=None, exit_present=False, completion_present=False)
                result = v4.reconcile_synthetic(rows)
                self.assertFalse(result["primary_structural_eligibility"])
                self.assertEqual(result["gated_complete"], 449)

    def test_C_orphan_under_any_other_ID_fails(self):
        self.row("seed_12015_ungated")["status"] = "CLAIMED_INCOMPLETE"
        with self.assertRaisesRegex(v4.StructuralError, "different cell ID"):
            self.report()

    def test_D_fabricated_orphan_exit_or_completion_fails(self):
        for key in ("exit_present", "completion_present"):
            with self.subTest(key=key):
                rows = deepcopy(self.rows)
                rows[208][key] = True
                with self.assertRaisesRegex(v4.StructuralError, "fabricated orphan"):
                    v4.reconcile_synthetic(rows)

    def test_E_duplicate_cell_fails(self):
        self.rows[-1] = deepcopy(self.rows[-2])
        with self.assertRaisesRegex(v4.StructuralError, "duplicate"):
            self.report()

    def test_F_replacement_seed_fails(self):
        self.rows[-1]["seed"] = 99999
        self.rows[-1]["cell_id"] = "seed_99999_model_7777_strong"
        with self.assertRaisesRegex(v4.StructuralError, "replacement"):
            self.report()

    def test_G_gated_denominator29_cannot_be_promoted(self):
        self.rows.pop()
        with self.assertRaisesRegex(v4.StructuralError, "retain all 480"):
            self.report()

    def test_H_every_primary_contrast_retains30_matched_seeds(self):
        result = self.report()
        for plan in result["primary_pairing_manifests"]:
            self.assertEqual(plan["assigned_pairs"], 30)
            self.assertEqual(plan["matched_seeds"], list(v4.SEEDS))
            self.assertEqual(len(plan["pairs"]), 30)
            self.assertIn(12014, plan["matched_seeds"])
            for pair in plan["pairs"]:
                self.assertNotIn("ungated", pair["reference_cell_id"])
                self.assertNotIn("ungated", pair["candidate_cell_id"])

    def test_I_Holm_family_exactly_ten(self):
        result = self.report()
        self.assertEqual(result["holm_family_size"], 10)
        self.assertEqual(len(result["primary_pairing_manifests"]), 10)
        self.assertEqual(len({plan["comparison_id"] for plan in result["primary_pairing_manifests"]}), 10)
        self.assertEqual(result["registered_methods"]["multiplicity"],
                         "Holm_adjustment_across_all10_primary_comparisons_report_raw_and_adjusted")

    def test_J_old_completed_hashes_immutable(self):
        expected = {row["cell_id"]: row["result_sha256"] for row in self.rows[:208]}
        v4.validate_retained_hashes(self.rows, expected)
        self.rows[1]["result_sha256"] = "0" * 64
        with self.assertRaisesRegex(v4.StructuralError, "immutable completed hash"):
            v4.validate_retained_hashes(self.rows, expected)

    def test_J_raw_result_hash_rejects_changed_bytes_without_decoding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = b"not a decoded scientific result"
            (root / "result.bin").write_bytes(payload)
            ref = {"path": "result.bin", "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}
            v4.verify_file(root, ref)
            (root / "result.bin").write_bytes(payload + b"changed")
            with self.assertRaisesRegex(v4.StructuralError, "immutable SHA256"):
                v4.verify_file(root, ref)

    def test_original_population_not_renamed479(self):
        result = self.report()
        self.assertEqual((result["assigned_total"], result["gated_assigned"], result["ungated_assigned"], result["orphan_count"]),
                         (480, 450, 30, 1))

    def test_wrong_condition_rejected(self):
        self.rows[-1]["condition"] = "clean"
        with self.assertRaisesRegex(v4.StructuralError, "condition"):
            self.report()

    def test_wrong_checkpoint_rejected(self):
        self.rows[-1]["checkpoint"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(v4.StructuralError, "checkpoint"):
            self.report()

    def test_wrong_seed_rejected_even_with_unchanged_ID(self):
        self.rows[-1]["seed"] = 12029
        with self.assertRaisesRegex(v4.StructuralError, "seed"):
            self.report()

    def test_missing_intrinsic_proof_rejected(self):
        del self.rows[-1]["integrity"]["intrinsic"]
        with self.assertRaisesRegex(v4.StructuralError, "required integrity proof"):
            self.report()

    def test_false_intrinsic_proof_blocks(self):
        self.rows[-1]["integrity"]["intrinsic"] = v4.check("FAIL", False)
        result = self.report()
        self.assertFalse(result["primary_structural_eligibility"])
        self.assertEqual(len(result["required_integrity_failures"]), 1)

    def test_missing_completion_proof_rejected(self):
        self.rows[-1]["completion_present"] = False
        with self.assertRaisesRegex(v4.StructuralError, "validated provenance"):
            self.report()

    def test_seed12014_fake_shared_control_PASS_rejected(self):
        self.row("seed_12014_model_42_clean")["integrity"]["shared_ungated"] = v4.check()
        with self.assertRaisesRegex(v4.StructuralError, "invalid unavailable"):
            self.report()

    def test_other_seed_shared_control_unavailable_rejected(self):
        self.rows[-1]["integrity"]["shared_ungated"] = v4.check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL")
        with self.assertRaisesRegex(v4.StructuralError, "unjustified waiver"):
            self.report()

    def test_seed12014_clean_comparison_not_waived(self):
        self.row("seed_12014_model_42_strong")["integrity"]["same_model_clean"] = v4.check("UNAVAILABLE", None, "BOUND_ORPHAN_CONTROL")
        with self.assertRaisesRegex(v4.StructuralError, "unjustified waiver"):
            self.report()

    def test_conditional_full_execution_unavailable_only_when_applicable(self):
        row = self.row("seed_12014_model_42_strong")
        row["integrity"]["full_execution"] = v4.check("NOT_APPLICABLE", None, "REJECTED_GATED_RUN")
        self.assertTrue(self.report()["primary_structural_eligibility"])
        row["integrity"]["full_execution"] = v4.check()
        with self.assertRaisesRegex(v4.StructuralError, "invalid unavailable"):
            self.report()

    def test_available_full_execution_failure_blocks(self):
        self.rows[-1]["integrity"]["full_execution"] = v4.check("FAIL", False)
        self.assertFalse(self.report()["primary_structural_eligibility"])

    def test_another_missing_control_does_not_receive_orphan_exception(self):
        self.row("seed_12030_ungated").update(status="TECHNICAL_MISSING", result_sha256=None, completion_present=False)
        result = self.report()
        self.assertFalse(result["primary_structural_eligibility"])
        self.assertEqual(len(result["required_integrity_failures"]), 15)

    def test_unstarted_cannot_carry_completed_proof(self):
        self.rows[-1]["status"] = "UNSTARTED"
        with self.assertRaisesRegex(v4.StructuralError, "incomplete cell carries"):
            self.report()

    def test_unstarted_cannot_carry_worker_exit(self):
        self.rows[-1].update(status="UNSTARTED", result_sha256=None, completion_present=False)
        with self.assertRaisesRegex(v4.StructuralError, "unstarted cell carries worker exit"):
            self.report()

    def test_orphan_reclassification_forbidden(self):
        self.rows[208]["status"] = "UNSTARTED"
        with self.assertRaisesRegex(v4.StructuralError, "reclassified"):
            self.report()

    def test_fabricated_orphan_result_forbidden(self):
        self.rows[208]["result_sha256"] = "0" * 64
        with self.assertRaisesRegex(v4.StructuralError, "fabricated orphan"):
            self.report()

    def test_orphan_unknown_cause_not_invented(self):
        self.rows[208]["termination_cause"] = "SIGSEGV"
        with self.assertRaisesRegex(v4.StructuralError, "cause"):
            self.report()

    def test_exact271_queue_preserved(self):
        queue = v4.assignments()[209:]
        self.assertTrue(v4.validate_queue(queue))
        self.assertEqual(queue[0]["cell_id"], "seed_12014_model_42_clean")
        self.assertEqual(queue[-1]["cell_id"], "seed_12030_model_7777_strong")
        self.assertNotIn(v4.ORPHAN_ID, {row["cell_id"] for row in queue})
        queue[0], queue[1] = queue[1], queue[0]
        with self.assertRaises(v4.StructuralError):
            v4.validate_queue(queue)

    def test_queue_excludes_orphan_and_rejects_replacement(self):
        queue = v4.assignments()[208:]
        with self.assertRaisesRegex(v4.StructuralError, "exactly 271"):
            v4.validate_queue(queue)
        queue = v4.assignments()[209:]
        queue[0] = v4.assignments()[208]
        with self.assertRaises(v4.StructuralError):
            v4.validate_queue(queue)

    def test_synthetic_scope_cannot_impersonate_historical_proof(self):
        self.rows[1]["evidence_kind"] = "PINNED_HISTORICAL_AUDIT"
        with self.assertRaisesRegex(v4.StructuralError, "scope mismatch"):
            self.report()

    def test_synthetic_conditional_audit_boolean_rejected(self):
        self.rows[1]["integrity"]["full_execution"] = v4.check("PASS", True, "PINNED_PRIOR_AUDIT_CONDITIONAL")
        with self.assertRaisesRegex(v4.StructuralError, "untrusted conditional"):
            self.report()

    def test_unknown_future_outputs_rejected_not_loaded_from_booleans(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            namespace = root / v4.V2_NAMESPACE
            namespace.mkdir(parents=True)
            (namespace / "forged.json").write_text('{"status":"COMPLETE","passed":true}')
            with self.assertRaisesRegex(v4.StructuralError, "unknown or removed"):
                v4._no_unknown_execution_files(root, {"v2_namespace_files": []})

    def test_future_namespace_adapter_not_implemented(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / v4.V2_NAMESPACE).mkdir(parents=True)
            future = root / (v4.PREFIX + "recovery_v4")
            future.mkdir()
            (future / "approved_looking.json").write_text('{"passed":true}')
            with self.assertRaisesRegex(v4.StructuralError, "unapproved future"):
                v4._no_unknown_execution_files(root, {"v2_namespace_files": []})

    def test_no_inference_authority_or_analysis_for_synthetic_eligible_case(self):
        result = self.report()
        for key in ("execution_authorized", "scientific_analysis_authorized", "scientific_analysis_performed",
                    "scientific_result_values_decoded", "repository_primary_analysis_eligible"):
            self.assertIs(result[key], False)
        self.assertEqual(result["future_production_adapter"], "NOT_IMPLEMENTED_NOT_APPROVED_FAIL_CLOSED")

    def test_prospective15_unavailable_assignments_not_executed_checks(self):
        result = self.report()
        gaps = result["seed12014_unavailable_shared_reference_requirements"]
        self.assertEqual(len(gaps), 15)
        for gap in gaps:
            self.assertIsNone(gap["shared_ungated"]["passed"])
            self.assertIn("NOT_AN_EXECUTED_CHECK", gap["scope"])

    def test_module_imports_standard_library_only(self):
        parsed = ast.parse(SOURCE.read_text())
        imported = set()
        for node in ast.walk(parsed):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module.split(".")[0])
        self.assertLessEqual(imported, {"__future__", "argparse", "collections", "copy", "hashlib", "json", "pathlib", "sys"})

    def test_evidence_symlink_escape_and_wrong_byte_count_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = b"fixture"
            (root / "raw.bin").write_bytes(payload)
            sha = hashlib.sha256(payload).hexdigest()
            (root / "alias.bin").symlink_to(root / "raw.bin")
            for ref in ({"path": "alias.bin", "sha256": sha},
                        {"path": "../raw.bin", "sha256": sha},
                        {"path": "raw.bin", "sha256": sha, "bytes": 999}):
                with self.assertRaises(v4.StructuralError):
                    v4.verify_file(root, ref)


if __name__ == "__main__":
    unittest.main()
