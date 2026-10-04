"""Only synthetic fixtures and static draft metadata; no study-data evaluation."""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts/reviewer_round2_experiment_d_design_checks.py"
spec = importlib.util.spec_from_file_location("d_design_pure", PATH)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def rows():
    return [{"synthetic_fixture": True, "source": source, "boundary": boundary,
             "assignment": assignment, "generation": "GENERATED",
             "truth": "VALID" if assignment == "sham" else "INVALID",
             "decisions": {(cell, seed): assignment == "sham"
                           for cell in d.CELLS for seed in d.FIT_SEEDS}}
            for source in (1, 2, 3) for boundary in (3, 5)
            for assignment in ("sham", "disturbance")]


class DesignTests(unittest.TestCase):
    def test_no_scientific_imports(self):
        tree = ast.parse(PATH.read_text())
        modules = {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        modules |= {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        self.assertTrue(modules <= {"__future__", "hashlib", "math", "random", "collections"})
        self.assertFalse({"torch", "mujoco", "torchvision", "mise"}.intersection(sys.modules))

    def test_authority_flags(self):
        p = {"status": "DRAFT_NOT_EXECUTION_READY", **{k: False for k in d.FLAGS}}
        d.validate_draft(p)
        for flag in d.FLAGS:
            with self.assertRaises(ValueError):
                d.validate_draft({**p, flag: True})
            with self.assertRaises(ValueError):
                d.validate_draft({k: v for k, v in p.items() if k != flag})

    def test_static_actual_draft(self):
        import yaml
        protocol = yaml.safe_load((ROOT / "eval/research/reviewer_round2_experiment_d_protocol_draft.yaml").read_text())
        d.validate_draft(protocol)
        p = protocol["population"]["d1"]["splits"]
        d.validate_splits(p)
        self.assertEqual([len(p[k]) for k in ("train", "validation", "final_test")], [100, 30, 50])
        self.assertFalse(set(sum(p.values(), [])).intersection(protocol["population"]["d2"]["environment_seeds"]))
        self.assertEqual(protocol["augmentation"]["application_probability"], .8)
        self.assertEqual(protocol["d2"]["contrast_factors"], [1.0, .5, .25])

    def test_split_collisions(self):
        p = {"train": [1, 2], "validation": [3], "final_test": [4]}
        d.validate_splits(p)
        for bad in ({**p, "train": [1, 1]}, {**p, "final_test": [2]}, {**p, "train": [True]}):
            with self.assertRaises(ValueError):
                d.validate_splits(bad)
        with self.assertRaises(ValueError):
            d.validate_splits(p, forbidden=[3])

    def test_assigned_slots_not_states(self):
        p = {"train": [1, 2], "validation": [3], "final_test": [4]}
        manifest = d.assigned_slots(p)
        self.assertEqual(len(manifest), 16)
        self.assertTrue(all(x["status"] == "ASSIGNED" and "truth" not in x for x in manifest))

    def test_factorial_manifest(self):
        m = d.factorial_manifest()
        self.assertEqual(len(m), 20)
        self.assertEqual(len({(x["cell"], x["fit_seed"]) for x in m}), 20)
        self.assertTrue(all(not x["execution_authorized"] for x in m))

    def test_leakage_all_identity_types(self):
        for field in ("environment_seed", "source_trajectory", "snapshot_identity", "descendant_identity",
                      "native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256", "augmentation_parent_sha256"):
            with self.assertRaises(ValueError):
                d.audit_leakage([{"split": "train", field: "same"}, {"split": "final_test", field: "same"}])
            self.assertTrue(d.audit_leakage([{"split": "train", field: "same"}, {"split": "train", field: "same"}]))

    def test_authorization_synthetic_six_calls(self):
        predictions = [1, 1, 2, 3, 5, 5]
        completed = [[], [1, 7], [1, 7, 2], [1, 7, 2, 3], [1, 7, 2, 3, 4], [1, 7, 2, 3, 4, 5]]
        routes = [d.authorization(p, e, c)["route"] for p, e, c in zip(predictions, range(1, 7), completed)]
        self.assertEqual(routes, ["eligible_phase", "completed_phase_progress", "completed_phase_progress",
                                  "completed_phase_progress", "eligible_phase", "completed_phase_progress"])
        self.assertEqual(d.authorization(0, 3, [1, 7, 2])["route"], "rejected")
        self.assertEqual(d.authorization(2, 3, [1, 7, 2])["legal_set"], [2, 3])
        with self.assertRaises(ValueError):
            d.authorization(7, 3, [1, 7, 2])

    def test_augmentation_parameters_only(self):
        samples = [d.augmentation_draw(42, e, "synthetic-image") for e in range(100)]
        self.assertEqual(samples[4], d.augmentation_draw(42, 4, "synthetic-image"))
        self.assertNotEqual(samples[4], d.augmentation_draw(123, 4, "synthetic-image"))
        self.assertTrue(any(x["apply"] for x in samples) and any(not x["apply"] for x in samples))
        for x in samples:
            self.assertTrue(.8 <= x["factors"]["brightness"] <= 1.2)
            self.assertTrue(.7 <= x["factors"]["contrast"] <= 1.3)
            self.assertTrue(.8 <= x["factors"]["saturation"] <= 1.2)
            self.assertEqual(set(x["order"]), {"brightness", "contrast", "saturation"})

    def test_denominators(self):
        r = [{"synthetic_fixture": True, "truth": "VALID", "accepted": True},
             {"synthetic_fixture": True, "truth": "INVALID", "accepted": False},
             {"synthetic_fixture": True, "truth": "TECHNICAL_MISSING"}]
        score = d.metric_denominators(r)
        self.assertEqual((score["valid_complete_prediction_denominator"], score["invalid_complete_prediction_denominator"], score["non_evaluable"]), (1, 1, 1))
        self.assertEqual(score["balanced_monitoring_accuracy"], 1)
        self.assertIsNone(d.metric_denominators(r[:1])["balanced_monitoring_accuracy"])
        r.append({"synthetic_fixture": True, "truth": "INVALID", "accepted": None})
        self.assertIsNone(d.metric_denominators(r)["balanced_monitoring_accuracy"])
        self.assertEqual(d.metric_denominators(r)["known_invalid_truth"], 2)
        self.assertEqual(d.metric_denominators(r)["missing_invalid_prediction"], 1)
        self.assertEqual(d.metric_denominators(r)["invalid_complete_prediction_denominator"], 1)

    def test_missingness_gate(self):
        r = rows()
        self.assertEqual(d.primary_gate(r, [1, 2, 3]), "ELIGIBILITY_AND_SUPPORT_CHECK_STILL_REQUIRED")
        self.assertEqual(d.primary_gate(r[1:], [1, 2, 3]), "WITHHELD_INCOMPLETE_B3_ASSIGNMENT")
        for status in ("ASSIGNED", "BOUNDARY_UNREACHED", "TECHNICAL_MISSING"):
            bad = copy.deepcopy(r); bad[0]["generation"] = status
            self.assertEqual(d.primary_gate(bad, [1, 2, 3]), "WITHHELD_MISSING_OR_UNKNOWN_B3")
        bad = copy.deepcopy(r); bad[0]["truth"] = "INDETERMINATE"
        self.assertEqual(d.primary_gate(bad, [1, 2, 3]), "WITHHELD_MISSING_OR_UNKNOWN_B3")
        bad = copy.deepcopy(r); bad[0]["decisions"].pop(("V0", 42))
        self.assertEqual(d.primary_gate(bad, [1, 2, 3]), "WITHHELD_INCOMPLETE_PANEL")

    def test_b5_missing_does_not_redefine_b3_endpoint(self):
        r = rows(); r[2]["generation"] = "BOUNDARY_UNREACHED"
        self.assertEqual(d.primary_gate(r, [1, 2, 3]), "ELIGIBILITY_AND_SUPPORT_CHECK_STILL_REQUIRED")
        r[2]["generation"] = "INTEGRITY_FAILURE"
        self.assertEqual(d.primary_gate(r, [1, 2, 3]), "WITHHELD_INTEGRITY_FAILURE")
        self.assertEqual(d.primary_gate(r[1:], [1, 2, 3]), "WITHHELD_INTEGRITY_FAILURE")
        r = rows(); r[0]["generation"] = "INTEGRITY_FAILURE"
        self.assertEqual(d.primary_gate(r, [1, 2, 3]), "WITHHELD_INTEGRITY_FAILURE")

    def test_joint_cluster_bootstrap_on_synthetic_records(self):
        r = rows()
        draws = d.cluster_draws(r, [1, 2, 3])
        self.assertEqual(draws, d.cluster_draws(r, [1, 2, 3]))
        for source_draw, sampled in draws:
            self.assertEqual(len(source_draw), 3)
            self.assertEqual(len(sampled), 12)
            for source in set(source_draw):
                group = [x for x in sampled if x["source"] == source]
                self.assertEqual(len(group), 4*source_draw.count(source))
                self.assertTrue(all(len(x["decisions"]) == 20 for x in group))

    def test_factorial_arithmetic_and_interval_policies(self):
        e = d.factorial_effects({"P0": .5, "P1": .6, "V0": .8, "V1": .95}, synthetic_fixture=True)
        self.assertAlmostEqual(e["supervision_no_aug"], .3)
        self.assertAlmostEqual(e["interaction"], .05)
        self.assertIsNone(d.synthetic_interval([0]*100, synthetic_fixture=True)["interval"])
        self.assertIsNone(d.synthetic_interval([None, 0, 1], synthetic_fixture=True)["interval"])
        self.assertEqual(d.synthetic_interval([0, 1, 2, 3, 4], synthetic_fixture=True)["interval"], [.1, 3.9])

    def test_reject_non_synthetic_records(self):
        with self.assertRaises(ValueError):
            d.metric_denominators([{"truth": "VALID", "accepted": True}])
        with self.assertRaises(ValueError):
            d.cluster_draws([{"source": 1}], [1])
        with self.assertRaises(ValueError):
            d.factorial_effects({"P0": 0, "P1": 0, "V0": 0, "V1": 0})
        with self.assertRaises(ValueError):
            d.synthetic_interval([0, 1])


if __name__ == "__main__":
    unittest.main()
