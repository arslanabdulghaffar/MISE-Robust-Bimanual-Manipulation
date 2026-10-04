"""Pure synthetic event-stream tests for recovery gates; no native/model calls."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("d_verifier_v2",ROOT / "scripts/verify_reviewer_round2_d_preexecution_v2.py")
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)


def synthetic_witness():
    events = []
    def emit(kind, **values):
        events.append({"event":kind,"event_index":len(events),"purpose":"NON_STUDY_COMMISSIONING",**values})
    rng = {"python_global":"SYNTHETIC_ONLY","loader_generators":{},"isolated_dropout":{}}
    for seed in v.v1.FIT_SEEDS:
        emit("initialization_before_any_fit",fit_seed=seed)
    identity_count = 0
    for group in range(48):
        draw = {"apply":group%2 == 0,"factors":{"brightness":1.,"contrast":1.,"saturation":1.},
                "order":["brightness","contrast","saturation"]}
        for cell in ("P1","V1"):
            emit("augmentation_draw",cell=cell,fit_seed=42,epoch=group//4+1,image_identity=f"{group%4:064x}",
                 draw=copy.deepcopy(draw),rng_before=copy.deepcopy(rng),rng_after=copy.deepcopy(rng))
            identity_count += not draw["apply"]
    for group in range(72):
        draw = {"apply":group%2 == 0,"factors":{"brightness":1.,"contrast":1.,"saturation":1.},
                "order":["brightness","contrast","saturation"]}
        for command in range(3):
            emit("augmentation_draw",cell="D2_augmented",fit_seed=42,epoch=group//6+1,image_identity=f"{100+group%6:064x}",
                 command_sha256=str(command),draw=copy.deepcopy(draw),rng_before=copy.deepcopy(rng),rng_after=copy.deepcopy(rng))
            identity_count += not draw["apply"]
    for index in range(1016):
        emit("native_photometry_resize_normalization",native_size=[256,256],resize=[128,128],normalized_shape=[3,128,128],
             inference_cell=v.v1.CELLS[index//40] if index < 200 else None,
             contrast=(1.,.8,.5,.375,.25)[(index%40)//8] if index < 200 else 1.,
             rng_before=copy.deepcopy(rng),rng_after=copy.deepcopy(rng))
    for cell in v.v1.CELLS:
        emit("fit_completed_without_metric_interpretation",cell=cell)
        emit("checkpoint_reload_boundary_inference_completed",cell=cell)
    witness = {"schema":"mise.D.live-model-commissioning-witness.v2","purpose":"NON_STUDY_COMMISSIONING",
        "status":"PASS_NON_STUDY_ONLY","protocol_sha256":"a"*64,"scientific_result":False,
        "p1_v1_matched_image_epoch_groups":48,"d2_three_command_matched_image_epoch_groups":72,"augmentation_calls":312,
        "native_before_photometry_resize128_normalization_checks":1016,"inference_calls":200,
        "d1_dataloader_order_matched_epochs":12,"clean_validation_passes_per_cell":12,
        "initialization_fit_seeds":list(v.v1.FIT_SEEDS),"training_fit_seeds":[42],
        "completed_fits":list(v.v1.CELLS),"completed_inference":list(v.v1.CELLS),
        "policy_distribution_statistically_estimated":False,"training_metrics_interpreted":False,
        "live_events":{"event_count":len(events)},"identity_branch_calls":identity_count,
        "rng_unchanged_checks":1328,"loader_generator_checks":1328,"isolated_dropout_checks":1328}
    return witness,events


class RecoveryVerificationTests(unittest.TestCase):
    def test_complete_synthetic_live_stream_passes(self):
        witness,events = synthetic_witness()
        v.verify_witness(witness,events,"a"*64)

    def test_claimed_counts_need_live_events(self):
        witness,events = synthetic_witness()
        with self.assertRaisesRegex(RuntimeError,"event stream accounting"):
            v.verify_witness(witness,events[:-1],"a"*64)

    def test_paired_live_draw_difference_stops(self):
        witness,events = synthetic_witness()
        events[5]["draw"]["factors"]["brightness"] = 1.1
        with self.assertRaisesRegex(RuntimeError,"P1/V1 live"):
            v.verify_witness(witness,events,"a"*64)

    def test_d2_command_live_draw_difference_stops(self):
        witness,events = synthetic_witness()
        events[101]["draw"]["factors"]["contrast"] = 1.1
        with self.assertRaisesRegex(RuntimeError,"D2 command-variant"):
            v.verify_witness(witness,events,"a"*64)

    def test_rng_consumption_stops(self):
        witness,events = synthetic_witness()
        events[5]["rng_after"]["python_global"] = "CHANGED"
        with self.assertRaisesRegex(RuntimeError,"RNG stream changed"):
            v.verify_witness(witness,events,"a"*64)

    def test_missing_inference_factor_stops(self):
        witness,events = synthetic_witness()
        events[317]["contrast"] = .8
        with self.assertRaisesRegex(RuntimeError,"inference grid"):
            v.verify_witness(witness,events,"a"*64)

    def test_unobserved_loader_rng_stops(self):
        witness,events = synthetic_witness()
        witness["loader_generator_checks"] = 0
        with self.assertRaisesRegex(RuntimeError,"RNG checks"):
            v.verify_witness(witness,events,"a"*64)

    def test_scientific_root_blocks_before_reading_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data/reviewer_round2_experiment_d_v1").mkdir(parents=True)
            with patch.object(v,"ROOT",root), patch.object(v,"read_bound",side_effect=AssertionError("must not open")):
                with self.assertRaisesRegex(RuntimeError,"Scientific output roots"):
                    v.verify_model_gate({"path":v.ENVELOPE},{})

    def test_registered_tests_are_read_without_executing_supervisor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "scripts/test_reviewer_round2_d_preexecution.py").write_text(
                "TESTS = ('test_one.py', 'test_two.py')\nraise AssertionError('must not execute')\n")
            with patch.object(v,"ROOT",root):
                self.assertEqual(v.registered_tests(),{"tests/test_one.py","tests/test_two.py"})

    def test_duplicate_test_registry_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "scripts/test_reviewer_round2_d_preexecution.py").write_text("TESTS = ('test_one.py','test_one.py')\n")
            with patch.object(v,"ROOT",root),self.assertRaisesRegex(RuntimeError,"Invalid test registry"):
                v.registered_tests()


if __name__ == "__main__":
    unittest.main()
