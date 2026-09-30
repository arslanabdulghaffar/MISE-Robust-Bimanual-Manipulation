"""Synthetic seed-parser tests; no filesystem history or research execution."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_useful_veto_seed_reservation as audit


class SeedReservationTests(unittest.TestCase):
    def test_environment_and_model_seeds_are_distinct(self):
        fields = list(audit.seed_fields({"source_seed": 11001, "training_seed": 11002,
            "model_seed": 11003, "bootstrap_seed": 11004}, "artifacts/results.json"))
        self.assertEqual([field["kind"] for field in fields], ["environment", "model_training", "model_training", "analysis_rng"])

    def test_range_interiors_are_not_missed(self):
        fields = list(audit.seed_fields({"environment_seed_range_inclusive": [11000, 11051]}, "artifacts/results.json"))
        self.assertEqual({field["value"] for field in fields} & audit.STUDY, audit.STUDY)

    def test_text_ranges_are_recognized(self):
        fields = list(audit.seed_fields({"source_seeds": "99101–99110"}, "artifacts/results.json"))
        self.assertEqual({field["value"] for field in fields}, audit.COMMISSIONING)

    def test_seed_counts_and_booleans_are_not_identities(self):
        fields = list(audit.seed_fields({"seed_count": 11001, "seed": True}, "artifacts/results.json"))
        self.assertEqual(fields, [])

    def test_protocol_and_current_commissioning_are_not_historical_execution(self):
        self.assertEqual(audit.context("eval/research/useful_veto_protocol_draft.yaml"), "current_useful_veto_design_or_metadata")
        self.assertEqual(audit.context("artifacts/research/useful_veto_commissioning_v1/run.json"), "authorized_current_commissioning")
        self.assertEqual(audit.context("artifacts/research/useful_veto_snapshot_audit_v1/plan.json"), "authorized_current_commissioning")
        self.assertEqual(audit.context("artifacts/legacy/run.json"), "historical_local_metadata")

    def test_numeric_seed_map_keys_and_model_context(self):
        fields = list(audit.seed_fields({"per_seed": {"11001": {"success": False}}}, "artifacts/history.json"))
        self.assertEqual(fields[0]["value"], 11001)
        fields = list(audit.seed_fields({"seed": 11001}, "artifacts/models/net/training.json"))
        self.assertEqual(fields[0]["kind"], "model_training")

    def test_nested_confusion_counts_are_not_additional_seed_ids(self):
        fields = list(audit.seed_fields({"per_seed": {"8001": {"confusion": {"11001": 4}}}}, "artifacts/history.json"))
        self.assertEqual([field["value"] for field in fields], [8001])

    def test_nested_seed_split_lists_are_retained(self):
        fields = list(audit.seed_fields({"source_seeds": {"train": [11001], "test": [11002]}}, "data/manifest.json"))
        self.assertEqual([field["value"] for field in fields], [11001, 11002])

    def test_source_metrics_below_training_panel_are_not_training_seeds(self):
        node = {"per_training_seed": {"42": {"per_seed": {"8001": {"accuracy": .5}}}}}
        fields = list(audit.seed_fields(node, "artifacts/research/metrics.json"))
        self.assertEqual([(field["value"], field["kind"]) for field in fields],
                         [(42, "model_training"), (8001, "environment_or_source_reference")])

    def test_accepted_policy_evaluation_seeds_are_environment_not_training(self):
        fields = list(audit.seed_fields({"seeds": [50000, 50001]}, "artifacts/models/contact_act_context/accepted_policy.json"))
        self.assertEqual([field["kind"] for field in fields], ["environment", "environment"])

    def test_jsonl_csv_and_yaml_preserve_seed_numbers(self):
        examples = ((".jsonl", '{"seed":11001}\n{"seed":99101}\n'),
                    (".csv", "seed,success\n11001,False\n99101,True\n"),
                    (".yaml", "seeds: [11001, 99101]"))
        for suffix, text in examples:
            fields = [field for location, doc in audit.documents(text, suffix)
                      for field in audit.seed_fields(doc, "artifacts/history" + suffix, location)]
            self.assertEqual({field["value"] for field in fields}, {11001, 99101})

    def test_target_pattern_has_numeric_boundaries(self):
        text = "11001 11050 99101 99110 11000 11051 99100 99111 2110010 0.11001001 0.11001 abc11001def"
        self.assertEqual(audit.TARGET_PATTERN.findall(text), ["11001", "11050", "99101", "99110"])


if __name__ == "__main__":
    unittest.main()
