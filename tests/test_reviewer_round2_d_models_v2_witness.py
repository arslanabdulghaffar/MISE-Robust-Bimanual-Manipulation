"""Pure observer-contract tests; no model construction or native execution."""
from __future__ import annotations

import ast
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("model_v2_witness", ROOT / "scripts/commission_reviewer_round2_d_models_v2.py")
w = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(w)


def initialization():
    hashes = {cell:{"backbone":"a"*64,"fusion.4.weight":("b" if cell.startswith("P") else "c")*64,
                    "fusion.4.bias":("d" if cell.startswith("P") else "e")*64} for cell in w.CELLS[:4]}
    return {"tensor_hashes":hashes,"parameter_counts":{"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338}}


def draw(apply=True):
    return {"apply":apply,"factors":{"brightness":1.,"contrast":1.,"saturation":1.},
            "order":["contrast","saturation","brightness"]}


def context(cell, epoch=1, image="a"*64, command="command"):
    return {"cell":cell,"training":True,"fit_seed":42,"epoch":epoch,"image_identity":image,"command_sha256":command}


RNG = {"python_global":"a","numpy_global":"b","torch_cpu":"c","torch_cuda":["d"],
       "isolated_dropout":{"cpu":"e","cuda":"f"},"loader_generators":{"train":"g","validation":"h"}}


class WitnessTests(unittest.TestCase):
    def witness(self):
        events=[]
        result=w.Witness(Path("synthetic"),"a"*64,sink=events.append)
        return result,events

    def test_module_import_has_no_heavy_execution(self):
        tree=ast.parse((ROOT / "scripts/commission_reviewer_round2_d_models_v2.py").read_text())
        modules=[]
        for node in tree.body:
            if isinstance(node,ast.Import): modules.extend(n.name for n in node.names)
            if isinstance(node,ast.ImportFrom): modules.append(node.module)
        self.assertFalse(any(name.split(".")[0] in {"torch","numpy","mujoco","PIL"} for name in modules))

    def test_initialization_hashes_preserved_before_fit(self):
        witness,events=self.witness()
        report=initialization()
        witness.initialization_report(42,report)
        self.assertIs(witness.initialization[42],report)
        self.assertEqual(events[0]["event"],"initialization_before_any_fit")
        self.assertIs(events[0]["report"],report)
        witness.initialization_report(42,copy.deepcopy(report))
        self.assertEqual(events[-1]["event"],"repeated_fit_initialization_matches")

    def test_changed_repeated_initialization_rejected(self):
        witness,_=self.witness()
        witness.initialization_report(42,initialization())
        changed=initialization()
        for cell in w.CELLS[:4]: changed["tensor_hashes"][cell]["backbone"]="changed"
        with self.assertRaises(RuntimeError): witness.initialization_report(42,changed)

    def test_undurable_initialization_not_attested(self):
        witness,_=self.witness()
        with patch.object(witness,"emit",side_effect=OSError("synthetic disk failure")):
            with self.assertRaises(OSError): witness.initialization_report(42,initialization())
        self.assertEqual(witness.initialization,{})

    def test_missing_head_or_shared_hash_mismatch_rejected(self):
        for head in (True,False):
            witness,_=self.witness(); report=initialization()
            if head: del report["tensor_hashes"]["V0"]["fusion.4.weight"]
            else: report["tensor_hashes"]["V0"]["backbone"]="bad"
            with self.assertRaises(RuntimeError): witness.initialization_report(42,report)

    def test_late_initialization_rejected(self):
        witness,_=self.witness(); witness.completed_fits=["P0"]
        with self.assertRaises(RuntimeError): witness.initialization_report(42,initialization())

    def test_p1_v1_actual_common_draw_recorded(self):
        witness,events=self.witness()
        for cell in ("P1","V1"):
            witness.context=context(cell)
            witness.observe_draw(42,1,"a"*64,draw(),RNG,RNG)
        self.assertEqual(len(witness.draws),1)
        self.assertEqual(witness.rng_checks,2)
        self.assertEqual(witness.generator_checks,2)
        self.assertEqual(witness.dropout_checks,2)
        self.assertEqual(events[-1]["rng_before"],events[-1]["rng_after"])

    def test_p1_v1_mismatched_draw_stops(self):
        witness,_=self.witness(); witness.context=context("P1")
        witness.observe_draw(42,1,"a"*64,draw(),RNG,RNG)
        witness.context=context("V1"); changed=draw(); changed["factors"]["contrast"]=.8
        with self.assertRaises(RuntimeError): witness.observe_draw(42,1,"a"*64,changed,RNG,RNG)

    def test_d2_command_variants_share_draw(self):
        witness,_=self.witness()
        for command in ("full","matching","blocked"):
            witness.context=context("D2_augmented",command=command)
            witness.observe_draw(42,1,"a"*64,draw(False),RNG,RNG)
        self.assertEqual(len(next(iter(witness.command_draws.values()))),3)
        self.assertEqual(witness.identity_calls,3)

    def test_d2_command_draw_mismatch_stops(self):
        witness,_=self.witness(); witness.context=context("D2_augmented",command="full")
        witness.observe_draw(42,1,"a"*64,draw(),RNG,RNG)
        witness.context=context("D2_augmented",command="blocked")
        with self.assertRaises(RuntimeError): witness.observe_draw(42,1,"a"*64,draw(False),RNG,RNG)

    def test_each_rng_change_stops(self):
        for key in RNG:
            witness,_=self.witness(); witness.context=context("P1")
            changed=copy.deepcopy(RNG); changed[key]="changed"
            with self.assertRaises(RuntimeError): witness.observe_draw(42,1,"a"*64,draw(),RNG,changed)

    def test_order_and_factors_checked(self):
        for mutation in ({"order":["brightness"]},{"apply":1},{"factors":{"brightness":1.3,"contrast":1.,"saturation":1.}}):
            value=draw(); value.update(mutation)
            with self.assertRaises(RuntimeError): w.check_draw(value)

    def test_draw_context_mismatch_stops(self):
        witness,_=self.witness(); witness.context=context("P1")
        with self.assertRaises(RuntimeError): witness.observe_draw(42,2,"a"*64,draw(),RNG,RNG)
        witness.context=context("P0")
        with self.assertRaises(RuntimeError): witness.observe_draw(42,1,"a"*64,draw(),RNG,RNG)

    def test_observers_forward_original_result_and_restore_on_failure(self):
        witness,_=self.witness(); report=initialization(); calls=[]
        panel={cell:SimpleNamespace(config=SimpleNamespace(classes=7 if cell.startswith("P") else 2),
              fusion=[None]*4+[SimpleNamespace(out_features=7 if cell.startswith("P") else 2)]) for cell in w.CELLS[:4]}
        result=(panel,report)
        def build(*args,**kwargs): calls.append((args,kwargs)); return result
        def train(*args,**kwargs): return None
        def other(*args,**kwargs): return None
        class Dataset:
            def __getitem__(self,index): return index
        d=SimpleNamespace(build_d1_panel=build,train_records=train,augmentation_draw=other,preprocess=other,
                          infer_boundary=other,RecordDataset=Dataset)
        original_item=Dataset.__getitem__
        with self.assertRaisesRegex(ValueError,"synthetic failure"):
            with w.installed_observers(d,witness):
                self.assertIs(d.build_d1_panel("permit",42,"weights",unchanged="value"),result)
                raise ValueError("synthetic failure")
        self.assertEqual(calls,[(("permit",42,"weights"),{"unchanged":"value"})])
        self.assertIs(d.build_d1_panel,build)
        self.assertIs(d.RecordDataset.__getitem__,original_item)

    def test_final_gate_rejects_incomplete_witness(self):
        witness,_=self.witness()
        with self.assertRaises(RuntimeError): witness.final_report()

    def test_complete_synthetic_accounting_and_missing_factor_gate(self):
        witness,_=self.witness()
        witness.initialization={seed:initialization() for seed in w.FITS}
        witness.completed_fits=list(w.CELLS); witness.completed_inference=list(w.CELLS)
        witness.draws={i:{"P1":draw(),"V1":draw()} for i in range(48)}
        witness.command_draws={i:{str(c):draw() for c in range(3)} for i in range(72)}
        witness.augmentation_calls=312; witness.identity_calls=60
        witness.rng_checks=1328; witness.generator_checks=1128; witness.dropout_checks=480
        witness.preprocess_calls=witness.normalization_checks=1016
        for cell in w.CELLS:
            for epoch in range(1,13):
                witness.dataset_counts[(cell,True,epoch)]=18 if cell=="D2_augmented" else 4
                witness.orders[(cell,True,epoch)]=[f"row{x}" for x in range(4)]
            witness.dataset_counts[(cell,False,1)]=216 if cell=="D2_augmented" else 48
            witness.inference_counts[cell]=40
            witness.inference_factors[cell]={factor:8 for factor in (1.,.8,.5,.375,.25)}
        result=witness.final_report()
        self.assertEqual(result["status"],"PASS_NON_STUDY_ONLY")
        self.assertEqual(result["inference_calls"],200)
        self.assertFalse(result["training_metrics_interpreted"])
        witness.inference_factors["P0"][.25]=7
        with self.assertRaises(RuntimeError): witness.final_report()


if __name__=="__main__":
    unittest.main()
