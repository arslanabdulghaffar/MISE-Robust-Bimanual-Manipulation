"""Pure/mock dispatch contract: NO numerical estimators or study records read.

All numerical functions, including marginals, transitions, Tango/McNemar,
Holm and fixed-panel describe, are mocked. Synthetic literal values exercise
control flow only and are not new experimental/statistical results.
"""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_vla_five_checkpoint_contrast_recovery_v4 as adapter


def fixture():
    structural = adapter.structural
    report = structural.reconcile_synthetic(structural.synthetic_complete_fixture())
    report.update(evidence_scope="SOURCE_BOUND_PRODUCTION_ADMISSION",
                  repository_primary_analysis_eligible=True, scientific_analysis_authorized=True,
                  unavailable_shared_control_cell_id=structural.ORPHAN_ID)
    methods = structural.METHODS
    protocol = {
        "status": "FROZEN_READY_FOR_EXECUTION",
        "population": {"seeds": list(adapter.SEEDS)},
        "models": {"training_seeds": list(adapter.MODELS), "checkpoints": {
            model: {"sha256": structural.CHECKPOINT_SHA256[model]} for model in adapter.MODELS}},
        "variants": {"ungated": {"model_seed": None, "severity": "clean"}, **{
            f"model_{model}_{condition}": {"model_seed": model, "severity": condition}
            for model in adapter.MODELS for condition in adapter.CONDITIONS}},
        "statistics": {key: value for key, value in methods.items()
                       if key not in ("primary_task_success", "primary_effect")},
        "endpoints": {key: methods[key] for key in ("primary_task_success", "primary_effect")},
        "source_sha256": {**adapter.METHOD_SOURCES,
            "scripts/run_vla_five_checkpoint_contrast.py": "a" * 64,
            "scripts/vla_five_checkpoint_contrast_visual_audit.py": "b" * 64},
    }
    protocol["statistics"].update(zero_discordance_p=1.0, paired_table_order=[
        "both_succeed", "clean_only_succeeds", "contrast_only_succeeds", "neither_succeeds"])
    rows = [{**assigned, "success": False, "decisions": []}
            for assigned in structural.assignments() if assigned["model_seed"] is not None]
    return {"protocol": protocol, "rows": rows, "admission": report,
            "provenance": {"test_only": "synthetic mock boundary, not production proof"}}


def fake_numerics():
    # No real paired table or estimate is ever constructed.
    return SimpleNamespace(
        transition_table=Mock(return_value=(SimpleNamespace(n_pairs=30), {"mock_only": list(adapter.SEEDS)})),
        paired_binary_summary=Mock(return_value={"n_pairs": 30, "exact_mcnemar_p": 0.25,
                                                "estimate_percentage_points": -10.0}),
        holm_adjust=Mock(return_value=[0.5] * 10),
        variant_summary=Mock(return_value={"episodes": 30, "success_rate": 0.5}),
        describe=Mock(return_value={"unit": "frozen_checkpoint", "mock_only": True}),
        sources=dict(adapter.METHOD_SOURCES))


class AnalysisContract(unittest.TestCase):
    def invoke(self, population=None, functions=None):
        population = fixture() if population is None else population
        functions = fake_numerics() if functions is None else functions
        with patch.object(adapter, "_load_admitted_population", return_value=population) as loader, \
                patch.object(adapter, "_load_numerics", return_value=functions) as numerical_loader:
            result = adapter.analyze_authorized("synthetic-authority.yaml", acknowledged=True,
                                               execution_authority_path="synthetic-execution-authority.json")
        return result, loader, numerical_loader, functions

    def rejects_before_dispatch(self, population):
        with patch.object(adapter, "_load_admitted_population", return_value=population), \
                patch.object(adapter, "_load_numerics") as numerics:
            with self.assertRaises((ValueError, KeyError, TypeError)):
                adapter.analyze_authorized("synthetic-authority.yaml", acknowledged=True,
                                           execution_authority_path="synthetic-execution-authority.json")
            numerics.assert_not_called()

    def test_explicit_acknowledgement_required_before_admission(self):
        with patch.object(adapter, "_load_admitted_population") as loader:
            for value in (False, None, 1, "yes"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    adapter.analyze_authorized("authority.yaml", acknowledged=value)
            loader.assert_not_called()

    def test_bare_passed_report_is_not_an_authority_path(self):
        with patch.object(adapter, "_load_admitted_population") as loader:
            with self.assertRaises(ValueError):
                adapter.analyze_authorized({"passed": True}, acknowledged=True)
            loader.assert_not_called()

    def test_execution_sidecar_must_be_explicit_before_admission(self):
        with patch.object(adapter, "_load_admitted_population") as loader:
            for value in (None, True, {"passed": True}):
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "explicit bound execution-authority"):
                    adapter.analyze_authorized("authority.yaml", acknowledged=True, execution_authority_path=value)
            loader.assert_not_called()

    def test_production_loader_failure_never_imports_numerics(self):
        for reason in ("unapproved analysis", "commissioning forbidden", "mutated historical result",
                       "unsealed completion", "journal mismatch", "parent proof failure"):
            with self.subTest(reason=reason), \
                    patch.object(adapter, "_load_admitted_population", side_effect=ValueError(reason)), \
                    patch.object(adapter, "_load_numerics") as numerics:
                with self.assertRaisesRegex(ValueError, reason):
                    adapter.analyze_authorized("authority.yaml", acknowledged=True,
                                               execution_authority_path="execution-authority.json")
                numerics.assert_not_called()

    def test_exact_frozen_dispatch_order_and_all_ten_holm(self):
        (analysis, publication), loader, numerical_loader, functions = self.invoke()
        loader.assert_called_once_with(Path("synthetic-authority.yaml"),
                                       execution_authority_path=Path("synthetic-execution-authority.json"))
        numerical_loader.assert_called_once()
        self.assertEqual(functions.variant_summary.call_count, 15)
        self.assertEqual(functions.transition_table.call_count, 10)
        self.assertEqual(functions.paired_binary_summary.call_count, 10)
        functions.holm_adjust.assert_called_once_with([0.25] * 10)
        self.assertEqual(functions.describe.call_count, 5)
        self.assertEqual([row["comparison_id"] for row in analysis["primary_comparisons"]], [
            f"model_{model}_{condition}_minus_clean" for model in adapter.MODELS for condition in ("moderate", "strong")])
        self.assertEqual(publication["primary_comparisons"], analysis["primary_comparisons"])
        for call, (model, condition) in zip(functions.transition_table.call_args_list, [
                (m, c) for m in adapter.MODELS for c in ("moderate", "strong")]):
            reference, candidate = call.args
            self.assertEqual(list(reference), list(adapter.SEEDS))
            self.assertEqual(list(candidate), list(adapter.SEEDS))
            self.assertEqual(reference[12014]["variant"], f"model_{model}_clean")
            self.assertEqual(candidate[12014]["variant"], f"model_{model}_{condition}")
        self.assertTrue(all(len(call.args[0]) == 5 and call.args[1] == "frozen_checkpoint"
                            for call in functions.describe.call_args_list))

    def test_only_gated_thirty_row_marginals(self):
        _, _, _, functions = self.invoke()
        for call in functions.variant_summary.call_args_list:
            rows, decisions = call.args
            self.assertEqual([row["seed"] for row in rows], list(adapter.SEEDS))
            self.assertTrue(all(row["model_seed"] in adapter.MODELS for row in rows))
            self.assertEqual(decisions, [])

    def test_ungated_is_accounting_only_and_never_primary(self):
        (analysis, publication), _, _, _ = self.invoke()
        controls = analysis["ungated_accounting"]
        self.assertEqual((controls["assigned"], controls["observed_completed"], controls["maximum_observed"],
                          controls["permanent_missing"]), (30, 29, 29, 1))
        self.assertFalse(controls["outcome_statistics_computed"])
        self.assertNotIn("ungated", analysis["variants"])
        self.assertNotIn("shared_ungated_diagnostics", analysis)
        self.assertNotIn("offline_strong_to_closed_loop_join", publication)
        self.assertIsNone(analysis["completeness"]["all_original_shared_control_checks_passed"])

    def test_input_population_is_not_modified(self):
        population = fixture()
        before = deepcopy(population)
        self.invoke(population)
        self.assertEqual(population, before)

    def test_any_of_450_missing_blocks(self):
        for index in (0, 195, 449):
            population = fixture()
            del population["rows"][index]
            self.rejects_before_dispatch(population)

    def test_29_seed_primary_including_removed_12014_blocks(self):
        population = fixture()
        plan = population["admission"]["primary_pairing_manifests"][0]
        plan["assigned_pairs"] = 29
        plan["matched_seeds"].remove(12014)
        plan["pairs"] = [pair for pair in plan["pairs"] if pair["seed"] != 12014]
        self.rejects_before_dispatch(population)

    def test_eleventh_or_ninth_comparison_blocks(self):
        for count in (9, 11):
            population = fixture()
            plans = population["admission"]["primary_pairing_manifests"]
            if count == 9:
                plans.pop()
            else:
                plans.append(deepcopy(plans[-1]))
            self.rejects_before_dispatch(population)

    def test_reversed_or_reordered_pairing_blocks(self):
        for key, value in (("reference", "strong"), ("candidate", "clean"),
                           ("matched_seeds", list(reversed(adapter.SEEDS)))):
            population = fixture()
            population["admission"]["primary_pairing_manifests"][0][key] = value
            self.rejects_before_dispatch(population)

    def test_duplicate_replacement_wrong_checkpoint_condition_seed_blocks(self):
        mutations = [("seed", 12031), ("seed", True), ("model_seed", 999), ("variant", "ungated"),
                     ("severity", "strong"), ("checkpoint_sha256", "0" * 64), ("assignment_index", 0)]
        for key, value in mutations:
            with self.subTest(key=key, value=value):
                population = fixture()
                population["rows"][0][key] = value
                self.rejects_before_dispatch(population)
        population = fixture()
        population["rows"][1] = deepcopy(population["rows"][0])
        self.rejects_before_dispatch(population)

    def test_fabricated_orphan_row_or_control_injection_blocks(self):
        population = fixture()
        orphan = adapter.structural.assignments()[208]
        population["rows"][0] = {**orphan, "success": False, "decisions": []}
        self.rejects_before_dispatch(population)

    def test_missing_secondary_reference_cannot_be_replaced(self):
        population = fixture()
        population["admission"]["unavailable_shared_control_cell_id"] = "seed_12015_ungated"
        self.rejects_before_dispatch(population)

    def test_separate_authority_and_production_scope_required(self):
        for key, value in (("evidence_scope", "SYNTHETIC_ONLY"), ("scientific_analysis_authorized", False),
                           ("repository_primary_analysis_eligible", False), ("primary_structural_eligibility", False),
                           ("gated_complete", 449), ("gated_complete", 450.0), ("assigned_total", 479),
                           ("holm_family_size", 11), ("required_integrity_failures", ["false_shared_control_PASS"])):
            with self.subTest(key=key):
                population = fixture()
                population["admission"][key] = value
                self.rejects_before_dispatch(population)

    def test_control_count_cannot_become_thirty_or_fractional(self):
        for key, value in (("observed_completed", 30), ("observed_completed", 29.0),
                           ("assigned", 29), ("complete_population", True),
                           ("control_outcome_statistics_computed", True), ("permanent_missing", 0)):
            population = fixture()
            population["admission"]["ungated_diagnostic"][key] = value
            self.rejects_before_dispatch(population)

    def test_non_boolean_endpoint_blocks(self):
        population = fixture()
        population["rows"][0]["success"] = 0
        self.rejects_before_dispatch(population)

    def test_frozen_statistical_rules_cannot_change(self):
        for key in ("test", "paired_effect_interval", "multiplicity", "paired_effect_sign", "across_model_summary"):
            population = fixture()
            population["protocol"]["statistics"][key] = "changed"
            self.rejects_before_dispatch(population)

    def test_frozen_table_denominator_failure_precedes_paired_statistics(self):
        functions = fake_numerics()
        functions.transition_table.return_value = (SimpleNamespace(n_pairs=29), {})
        with self.assertRaisesRegex(ValueError, "thirty pairs"):
            self.invoke(functions=functions)
        functions.paired_binary_summary.assert_not_called()
        functions.holm_adjust.assert_not_called()

    def test_holm_return_cannot_be_truncated(self):
        functions = fake_numerics()
        functions.holm_adjust.return_value = [0.5] * 9
        with self.assertRaisesRegex(ValueError, "Holm output family size"):
            self.invoke(functions=functions)
        functions.describe.assert_not_called()

    def test_changed_source_fails_before_any_numerical_import(self):
        with patch.object(adapter.structural, "verify_file", side_effect=ValueError("source changed")), \
                patch.object(adapter.importlib, "import_module") as imports:
            with self.assertRaisesRegex(ValueError, "source changed"):
                adapter._load_numerics(fixture()["protocol"])
            imports.assert_not_called()

    def test_source_binding_change_fails_before_import(self):
        protocol = fixture()["protocol"]
        protocol["source_sha256"][next(iter(adapter.METHOD_SOURCES))] = "0" * 64
        with patch.object(adapter.importlib, "import_module") as imports:
            with self.assertRaisesRegex(ValueError, "binding changed"):
                adapter._load_numerics(protocol)
            imports.assert_not_called()

    def test_frozen_function_objects_are_returned_without_wrapper_reimplementation(self):
        protocol = fixture()["protocol"]
        paired = SimpleNamespace(__file__=str(adapter.ROOT / "scripts/paired_binary_uncertainty.py"),
                                 paired_binary_summary=Mock(), holm_adjust=Mock())
        marginal = SimpleNamespace(__file__=str(adapter.ROOT / "scripts/analyze_vla_closed_loop_50.py"),
                                   describe=Mock())
        frozen = SimpleNamespace(__file__=str(adapter.ROOT / "scripts/analyze_vla_five_checkpoint_contrast.py"),
                                 transition_table=Mock(), _variant_summary=Mock(),
                                 paired_binary_summary=paired.paired_binary_summary,
                                 holm_adjust=paired.holm_adjust, describe=marginal.describe)
        modules = {"analyze_vla_five_checkpoint_contrast": frozen, "paired_binary_uncertainty": paired,
                   "analyze_vla_closed_loop_50": marginal}
        with patch.object(adapter.structural, "verify_file") as verify, \
                patch.object(adapter.importlib, "import_module", side_effect=modules.__getitem__):
            returned = adapter._load_numerics(protocol)
        self.assertEqual(verify.call_count, 5)
        self.assertIs(returned.transition_table, frozen.transition_table)
        self.assertIs(returned.variant_summary, frozen._variant_summary)
        self.assertIs(returned.paired_binary_summary, paired.paired_binary_summary)
        self.assertIs(returned.holm_adjust, paired.holm_adjust)
        self.assertIs(returned.describe, marginal.describe)
        for function in (returned.transition_table, returned.variant_summary, returned.paired_binary_summary,
                         returned.holm_adjust, returned.describe):
            function.assert_not_called()

    def test_no_numerical_cli_is_exposed(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            adapter.main(["--analyze"])

    def test_cli_is_structure_only_with_mocked_identity_loader(self):
        report = {"assigned_total": 480, "complete": 208, "gated_complete": 195, "ungated_complete": 13,
                  "status_counts": {"COMPLETE": 208, "CLAIMED_INCOMPLETE": 1, "UNSTARTED": 271},
                  "primary_structural_eligibility": False, "scientific_analysis_performed": False,
                  "scientific_result_values_decoded": False}
        with patch.object(adapter, "_load_current_structure", return_value=report) as loader, \
                patch.object(adapter, "_load_admitted_population") as production, \
                patch.object(adapter, "_load_numerics") as numerics, redirect_stdout(io.StringIO()) as output:
            self.assertEqual(adapter.main(["--validate-current", "--settings", "readiness.yaml"]), 0)
        loader.assert_called_once_with(Path("readiness.yaml"))
        production.assert_not_called()
        numerics.assert_not_called()
        self.assertIn('"scientific_result_values_decoded": false', output.getvalue())


if __name__ == "__main__":
    unittest.main()
