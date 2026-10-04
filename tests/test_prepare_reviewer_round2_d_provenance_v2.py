"""Pure AST/hash regressions A–K on immutable source; no native/model imports."""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("d_provenance_v2",ROOT / "scripts/prepare_reviewer_round2_d_provenance_v2.py")
p=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)
EXPRESSION='digest(self.env.render("top").tobytes())'


class ExactStructuralRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness_bytes=(ROOT / p.HARNESS).read_bytes()
        cls.adapter_bytes=(ROOT / p.ADAPTER).read_bytes()
        cls.old_bytes=(ROOT / p.OLD).read_bytes()
        if hashlib.sha256(cls.harness_bytes).hexdigest() != p.HARNESS_SHA256:
            raise AssertionError("Immutable authorizer differs from bound SHA256")
        if hashlib.sha256(cls.adapter_bytes).hexdigest() != p.ADAPTER_SHA256:
            raise AssertionError("Immutable adapter differs from bound SHA256")
        if hashlib.sha256(cls.old_bytes).hexdigest() != p.OLD_SHA256:
            raise AssertionError("Historical checker differs from bound SHA256")
        cls.harness=cls.harness_bytes.decode()
        cls.adapter=cls.adapter_bytes.decode()

    def tearDown(self):
        self.assertEqual((ROOT / p.HARNESS).read_bytes(),self.harness_bytes)
        self.assertEqual((ROOT / p.ADAPTER).read_bytes(),self.adapter_bytes)
        self.assertEqual((ROOT / p.OLD).read_bytes(),self.old_bytes)

    def reject_expression(self,expression):
        self.assertIn(EXPRESSION,self.harness)
        changed=self.harness.replace(EXPRESSION,expression,1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def reject_statement(self,statement):
        changed=self.harness.replace("    def authorize(self, step):\n", "    def authorize(self, step):\n        " + statement + "\n",1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_A_exact_top_camera_serialization_in_expected_context_passes(self):
        tree=ast.parse(self.harness)
        session=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name == "Session")
        authorizer=next(n for n in session.body if isinstance(n,ast.FunctionDef) and n.name == "authorize")
        report=p.validate_authorizer(authorizer)
        self.assertTrue(report["structurally_verified"])
        self.assertFalse(report["arbitrary_tobytes_allowed"])

    def test_B_actual_full_immutable_hash_bound_source_passes(self):
        report=p.static_contract(self.harness,self.adapter)
        self.assertTrue(report["original_nonserialization_checks_preserved"])
        self.assertTrue(report["serialization_repair"]["structurally_verified"])
        self.assertEqual(hashlib.sha256((ROOT / p.HARNESS).read_bytes()).hexdigest(),
                         "766fd390bc81c6bad7c48473a87a9bd3a0552d649f5177d5cb5e5a4bec89172e")

    def test_C_different_camera_fails(self):
        self.reject_expression('digest(self.env.render("other").tobytes())')

    def test_D_model_wrapped_render_fails(self):
        self.reject_expression('digest(model(self.env.render("top")).tobytes())')

    def test_E_self_model_render_fails(self):
        self.reject_expression('digest(self.model(self.env.render("top")))')

    def test_F_intermediate_transform_fails(self):
        self.reject_expression('digest(self.env.render("top").some_transform().tobytes())')

    def test_G_arbitrary_tensor_tobytes_fails(self):
        self.reject_expression('digest(arbitrary_tensor.tobytes())')
        self.reject_statement('arbitrary_tensor.tobytes()')

    def test_H_future_state_render_fails(self):
        self.reject_expression('digest(future_state.render("top").tobytes())')

    def test_I_learned_model_direct_and_nested_authorizer_fails(self):
        self.reject_statement('learned_model(row)')
        self.reject_statement('if False:\n            learned_model(row)')
        self.reject_statement('callback = lambda: learned_model(row)')

    def test_I_learned_model_in_run_fails(self):
        changed=self.harness.replace('    def run(self, budget=7500):\n',
                                     '    def run(self, budget=7500):\n        learned_model(self)\n',1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_I_learned_model_in_helper_fails(self):
        changed=self.harness.replace('def state_record(session, action=None):\n',
                                     'def state_record(session, action=None):\n    learned_model(session)\n',1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_I_DSession_override_fails(self):
        changed=self.adapter.replace('class DSession(frozen.Session):\n',
            'class DSession(frozen.Session):\n    def authorize(self, step):\n        return learned_model(step)\n',1)
        with self.assertRaises(ValueError): p.static_contract(self.harness,changed)

    def test_I_DSession_constructor_learned_call_fails(self):
        changed=self.adapter.replace('    def __init__(self, seed, *, guard):\n',
            '    def __init__(self, seed, *, guard):\n        learned_model(seed)\n',1)
        with self.assertRaises(ValueError): p.static_contract(self.harness,changed)

    def test_I_collection_learned_call_fails(self):
        needle='def collect_source(guard, directory, *, split, budget=7500, compare_continuation=False):\n'
        self.assertIn(needle,self.adapter)
        changed=self.adapter.replace(needle,needle+'    learned_model(guard)\n',1)
        with self.assertRaises(ValueError): p.static_contract(self.harness,changed)

    def test_J_receiver_structure_change_fails(self):
        self.reject_expression('digest(self.render.env("top").tobytes())')
        self.reject_expression('digest(self.env.render.top("top").tobytes())')
        self.reject_expression('digest(other.env.render("top").tobytes())')

    def test_K_unknown_between_render_and_digest_fails(self):
        self.reject_expression('digest(unknown(self.env.render("top").tobytes()))')

    def test_serialization_outside_native_digest_target_fails(self):
        changed=self.harness.replace('row["native_rgb_sha256"] = '+EXPRESSION,'row["wrong_target"] = '+EXPRESSION,1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)
        changed=self.harness.replace('row["native_rgb_sha256"] = '+EXPRESSION,'other["native_rgb_sha256"] = '+EXPRESSION,1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_extra_digest_argument_or_keyword_fails(self):
        self.reject_expression('digest(self.env.render("top").tobytes(), row)')
        self.reject_expression('digest(self.env.render("top").tobytes(), key=row)')

    def test_exact_assignment_hidden_in_nested_function_fails(self):
        original='        row["native_rgb_sha256"] = '+EXPRESSION
        changed=self.harness.replace(original,'        def hidden():\n    '+original,1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_exact_assignment_hidden_in_conditional_fails(self):
        original='        row["native_rgb_sha256"] = '+EXPRESSION
        changed=self.harness.replace(original,'        if False:\n    '+original,1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_extra_render_or_bytes_argument_fails(self):
        self.reject_expression('digest(self.env.render("top", row).tobytes())')
        self.reject_expression('digest(self.env.render(camera="top").tobytes())')
        self.reject_expression('digest(self.env.render("top").tobytes("C"))')
        self.reject_expression('digest(self.env.render("top").tobytes(order="C"))')

    def test_bare_render_outside_provenance_context_fails(self):
        self.reject_statement('self.env.render("top")')

    def test_duplicate_serialization_and_duplicate_authorizer_fail(self):
        self.reject_statement('row["native_rgb_sha256"] = '+EXPRESSION)
        changed=self.harness.replace('    def authorize(self, step):\n',
            '    def authorize(self, step):\n        return int(step.id)\n\n    def authorize(self, step):\n',1)
        with self.assertRaises(ValueError): p.static_contract(changed,self.adapter)

    def test_original_checker_remains_failing_unchanged_and_unpatched(self):
        require_function=p.legacy.require
        with self.assertRaises(ValueError): p.legacy.static_contract(self.harness,self.adapter)
        p.static_contract(self.harness,self.adapter)
        self.assertIs(p.legacy.require,require_function)
        with self.assertRaises(ValueError): p.legacy.static_contract(self.harness,self.adapter)
        self.assertEqual(hashlib.sha256((ROOT / p.OLD).read_bytes()).hexdigest(),p.OLD_SHA256)

    def test_metadata_only_imports_no_model_simulator_or_checkpoint_library(self):
        tree=ast.parse((ROOT / p.SELF).read_text())
        modules={n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        modules|={name.name.split(".")[0] for n in ast.walk(tree) if isinstance(n,ast.Import) for name in n.names}
        self.assertFalse(modules & {"torch","torchvision","mujoco","numpy","pickle","gzip"})

    def test_pure_test_report_binding_and_count(self):
        hashes={p.TEST:"a"*64}
        report={"purpose":"PURE_SYNTHETIC_VALIDATION","status":"PASS","test_count":1,
                "scientific_data_loaded":False,"scientific_execution":False,"native_environment_construction":False,
                "model_training_or_inference":False,
                "results":[{"test":p.TEST,"source_sha256":"a"*64,"count":1,"return_code":0,"passed":True}]}
        p.validate_tests(report,hashes)
        for key,value in (("test_count",2),("scientific_execution",True),("status","FAIL")):
            changed=copy.deepcopy(report); changed[key]=value
            with self.assertRaises(ValueError): p.validate_tests(changed,hashes)
        with self.assertRaises(ValueError): p.validate_tests(report,{p.TEST:"b"*64})


if __name__ == "__main__":
    unittest.main()
