"""Pure/synthetic tests: no commissioning outcomes, simulator or model execution."""
from __future__ import annotations

import ast
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("d_provenance", ROOT / "scripts/prepare_reviewer_round2_d_provenance.py")
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)

HARNESS = '''
def state_record(session, action=None):
    return {"action_sha256":0,"integration_sha256":0,"qpos_sha256":0,"qvel_sha256":0,
            "evaluator_sha256":0,"time":0,"control_step":0,"physics_credit":0}
class Session:
    def run(self):
        action = self.controller.advance()
        self.env.step(action)
        self.evaluator.update()
        self.trace.append(state_record(self, action))
    def authorize(self, step):
        return int(step.id)
def compare_runs(reference, candidate):
    fields = ("trace", "boundaries")
    differences = []
    if a != b:
        differences.append("unequal")
    return {"passed":not differences, "first_differences":differences}
'''
ADAPTER = '''
class DSession(frozen.Session):
    def __init__(self):
        pass
def collect_source():
    clone.run()
    twin.run()
    return frozen.compare_runs(clone, twin)
'''


def fixture():
    rows = [{"record_id": f"synthetic-B{b}-{a}", "boundary": b, "assignment": a,
             "source_seed": p.SOURCE_SEED, "generation_status": "GENERATED"}
            for b in (3, 5) for a in ("sham", "disturbance")]
    records = {"schema":"mise.D.boundary.records.v1", "purpose":"NON_STUDY_COMMISSIONING",
               "source_seed":p.SOURCE_SEED, "model_inference_calls":0,
               "environment_close_completed_before_publication":True, "records":rows}
    comparisons = {row["record_id"]: {"passed":True, "first_differences":[], "trace_length":7,
                   "trace_sha256":"a"*64, "boundary_sha256":"b"*64,
                   "outcome":{"success":"MUST_NOT_BE_READ_OR_COPIED"}} for row in rows}
    return records, comparisons


class ProvenanceTests(unittest.TestCase):
    def proof(self, records, comparisons):
        return p.proof_document(records, comparisons, {"synthetic_source":"c"*64},
                                {"synthetic_fixture":True}, p.static_contract(HARNESS, ADAPTER))

    def test_no_scientific_imports(self):
        tree = ast.parse((ROOT / "scripts/prepare_reviewer_round2_d_provenance.py").read_text())
        modules = {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        modules |= {v.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for v in n.names}
        self.assertFalse(modules & {"torch", "torchvision", "mujoco", "numpy", "scipy", "pickle", "gzip"})

    def test_finite_proof_does_not_copy_outcomes(self):
        result = self.proof(*fixture())
        self.assertEqual(result["checks"], dict.fromkeys(p.CHECKS, True))
        self.assertEqual(result["branch_count"], 4)
        self.assertFalse(result["global_determinism_established"])
        self.assertFalse(result["task_outcomes_aggregated"])
        self.assertNotIn("MUST_NOT_BE_READ_OR_COPIED", json.dumps(result))
        self.assertFalse(any("outcome" in row for row in result["branch_comparisons"]))

    def test_missing_and_extra_comparisons_rejected(self):
        records, comparisons = fixture()
        comparisons.pop(next(iter(comparisons)))
        with self.assertRaises(ValueError): self.proof(records, comparisons)
        records, comparisons = fixture()
        comparisons["extra"] = next(iter(comparisons.values()))
        with self.assertRaises(ValueError): self.proof(records, comparisons)

    def test_failed_comparison_rejected(self):
        for mutation in ({"passed":False}, {"first_differences":["difference"]},
                         {"trace_length":0}, {"trace_sha256":"bad"}):
            records, comparisons = fixture()
            next(iter(comparisons.values())).update(mutation)
            with self.assertRaises(ValueError): self.proof(records, comparisons)

    def test_runtime_model_calls_and_missing_close_rejected(self):
        for mutation in ({"model_inference_calls":1}, {"model_inference_calls":False},
                         {"environment_close_completed_before_publication":False}):
            records, comparisons = fixture()
            records.update(mutation)
            with self.assertRaises(ValueError): self.proof(records, comparisons)

    def test_scientific_and_other_source_records_rejected(self):
        for mutation in ({"purpose":"SCIENTIFIC"}, {"source_seed":14131}):
            records, comparisons = fixture()
            records.update(mutation)
            with self.assertRaises(ValueError): self.proof(records, comparisons)

    def test_incomplete_or_unsafe_branches_rejected(self):
        records, comparisons = fixture()
        records["records"][0]["generation_status"] = "TECHNICAL_MISSING"
        with self.assertRaises(ValueError): self.proof(records, comparisons)
        records, comparisons = fixture()
        records["records"][0]["record_id"] = "../outside"
        with self.assertRaises(ValueError): self.proof(records, comparisons)

    def test_missing_trace_field_rejected(self):
        with self.assertRaises(ValueError):
            p.static_contract(HARNESS.replace('"evaluator_sha256"', '"unused"'), ADAPTER)

    def test_authorizer_new_call_rejected(self):
        with self.assertRaises(ValueError):
            p.static_contract(HARNESS.replace("return int(step.id)", "network.predict()\n        return int(step.id)"), ADAPTER)

    def test_authorizer_nonstructural_return_rejected(self):
        with self.assertRaises(ValueError):
            p.static_contract(HARNESS.replace("return int(step.id)", "return 0"), ADAPTER)

    def test_session_override_and_different_twin_rejected(self):
        with self.assertRaises(ValueError):
            p.static_contract(HARNESS, ADAPTER.replace("    def __init__(self):", "    def run(self):\n        pass\n    def __init__(self):"))
        with self.assertRaises(ValueError):
            p.static_contract(HARNESS, ADAPTER.replace("compare_runs(clone, twin)", "compare_runs(clone, clone)"))

    def test_inventory_binary_classification_and_output_exclusion(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            namespace = root / "commissioning"
            namespace.mkdir()
            for name, data in (("small.json", b"{}"), ("checkpoint.pt", b"NEVER_LOAD"),
                               ("snapshot.pkl.gz", b"NEVER_UNPICKLE"), ("native.png", b"IMAGE")):
                (namespace / name).write_bytes(data)
            output = namespace / "inventory.json"
            output.write_text("already existing synthetic fixture")
            report = p.inventory_document(root, namespace, output)
            self.assertEqual(report["artifact_count"], 4)
            self.assertEqual(report["binary_artifact_count"], 2)
            self.assertEqual(report["binary_bytes"], len(b"NEVER_LOADNEVER_UNPICKLE"))
            self.assertEqual(report["total_bytes"], len(b"{}NEVER_LOADNEVER_UNPICKLEIMAGE"))
            self.assertEqual(report["offhost_backup"], "NOT_VERIFIED")
            self.assertTrue(all(r["payload_scope"] == "NON_STUDY_COMMISSIONING" for r in report["artifacts"]))
            self.assertFalse(any(r["path"].endswith("inventory.json") for r in report["artifacts"]))

    def test_inventory_rejects_symlinks_and_broad_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            namespace = root / "commissioning"
            namespace.mkdir()
            (root / "outside").write_bytes(b"not in scope")
            (namespace / "link").symlink_to(root / "outside")
            with self.assertRaises(ValueError): p.inventory_document(root, namespace, namespace / "inventory.json")
            with self.assertRaises(ValueError): p.inventory_document(root, root, namespace / "inventory.json")


if __name__ == "__main__":
    unittest.main()
