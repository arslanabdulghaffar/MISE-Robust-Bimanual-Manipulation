"""Pure fake-environment intervention checks; no environment is constructed."""
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mise.reviewer_round2_d_authority import (authorize, SCIENTIFIC_RANGES, COMMISSION_ROOT,
    write_new, verify_claim, verify_completion, canonical_worker_output)
from run_reviewer_round2_d2_closed_loop import scientific_queue
import reviewer_round2_d_collection as collection


class FakeEnv:
    def __init__(self):
        self._arm_ctrl = np.arange(12).reshape(2, 6)
        self.data = SimpleNamespace(ctrl=np.arange(12, dtype=float)/100-.1,
            qfrc_applied=np.zeros(1), xfrc_applied=np.zeros(1), time=1.)
        self.model = SimpleNamespace(joint=lambda name: SimpleNamespace(dofadr=[0]))
        self.calls = []
    def step(self, action, **kwargs):
        self.calls.append((action.copy(), self.data.qfrc_applied.copy()))
        self.data.time += 1/30


def fake_session(boundary):
    env = FakeEnv()
    return SimpleNamespace(env=env, paused_boundary=boundary, control_steps=17,
        controller=SimpleNamespace(_segments=[], _motion=SimpleNamespace(action=env.data.ctrl.copy())),
        evaluator=SimpleNamespace(update=lambda data: None, snapshot=SimpleNamespace(
            evidence={"drawer_open_fraction": .9, "objects": {"spoon": {"held_by": ["B"]}}}, handoff_complete=True)))


class CollectionTests(unittest.TestCase):
    def intervention(self, boundary, assignment):
        s = fake_session(boundary)
        with patch.object(collection.frozen, "prerequisite_state", return_value={"status": "valid", "failed_predicates": []}), \
             patch.object(collection.frozen, "integration", return_value=np.zeros(2)), \
             patch.object(collection.frozen, "camera_drawer_monitor", return_value={"available": False}):
            result = collection.intervene_checked(s, boundary, assignment)
        self.assertNotIn("step", s.env.__dict__)
        return s, result

    def test_b5_absolute_all15(self):
        s, g = self.intervention(5, "disturbance")
        self.assertEqual(len(s.env.calls), 15)
        self.assertTrue(all(a[11] == .22 for a, _ in s.env.calls))
        self.assertNotEqual(g["action"][11], g["original_action"][11] + .22)
        self.assertEqual(g["action"][:11], g["original_action"][:11])
        self.assertEqual(s.control_steps, 32)

    def test_b5_sham_saved_action(self):
        s, g = self.intervention(5, "sham")
        self.assertEqual(len(s.env.calls), 15)
        self.assertEqual(g["action"], g["original_action"])

    def test_b3_force_and_settling(self):
        s, g = self.intervention(3, "disturbance")
        self.assertEqual(len(s.env.calls), 45)
        self.assertEqual([f[0] for _, f in s.env.calls], [-1.]*30 + [0.]*15)
        self.assertEqual(g["action"], g["original_action"])
        self.assertTrue(g["external_force_reset"])
        self.assertEqual(s.control_steps, 62)

    def test_sham_timing_matches(self):
        for b in (3, 5):
            _, sham = self.intervention(b, "sham")
            _, disturbed = self.intervention(b, "disturbance")
            self.assertEqual((sham["start_time"], sham["end_time"]), (disturbed["start_time"], disturbed["end_time"]))
            self.assertEqual(sham["force_N"], 0.)

    def test_scientific_draft_guard_before_loading(self):
        for operation in ("collection", "training", "inference", "closed_loop", "analysis"):
            with self.assertRaises(PermissionError):
                authorize(operation, mode="scientific",
                    protocol="eval/research/reviewer_round2_experiment_d_protocol_draft.yaml",
                    output="artifacts/research/reviewer_round2_experiment_d_v1/test", seed=14001)

    def test_scientific_queue_size_order(self):
        rows = scientific_queue()
        self.assertEqual(len(rows), 900)
        self.assertEqual(len({tuple(r.values()) for r in rows}), 900)
        self.assertEqual([r["contrast"] for r in rows[:3]], [1., .5, .25])
        self.assertEqual([r["panel"] for r in rows[:6]], ["original"]*3+["augmented"]*3)
        self.assertEqual(rows[6]["fit_seed"], 123)
        self.assertEqual(rows[30]["environment_seed"], 15002)

    def test_capacity_not_assignment(self):
        self.assertNotIn(15031, {r["environment_seed"] for r in scientific_queue()})
        self.assertTrue({14001, 14200, 15001, 15050} <= SCIENTIFIC_RANGES)

    def test_no_A_allowlist_mutation(self):
        self.assertEqual(collection.frozen.COMMISSIONING_SEEDS, tuple(range(99101, 99111)))
        self.assertEqual(collection.frozen.BOUNDARIES, (3, 5))

    def test_claim_identity_and_publication_no_overwrite(self):
        COMMISSION_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pure_claim_", dir=COMMISSION_ROOT) as directory:
            p = Path(directory)
            write_new(p / "claim.json", {"seed": 1, "purpose": "SYNTHETIC_FIXTURE"})
            verify_claim(p, {"seed": 1, "purpose": "SYNTHETIC_FIXTURE"})
            with self.assertRaises(PermissionError):
                verify_claim(p, {"seed": 2})
            with self.assertRaises(FileExistsError):
                write_new(p / "claim.json", {})

    def test_completion_requires_closed_identity_and_hash(self):
        COMMISSION_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pure_complete_", dir=COMMISSION_ROOT) as directory:
            p = Path(directory)
            identity = {"seed": 1, "mode": "commissioning", "purpose": "SYNTHETIC_FIXTURE", "protocol_sha256": "fixture"}
            write_new(p / "claim.json", identity)
            artifact = write_new(p / "records.json", {"source_seed": 1, "purpose": identity["purpose"],
                "protocol_sha256": "fixture", "environment_close_completed_before_publication": True,
                "records": [{"source_seed": 1, "boundary": b, "assignment": a} for b in (3,5) for a in ("sham","disturbance")]})
            write_new(p / "completion.json", {**identity, "status": "COMPLETE", "environment_closed": True, "records": artifact})
            self.assertEqual(verify_completion(p, identity, "collection")["result"], artifact)
            with patch("mise.reviewer_round2_d_authority.sha256", return_value="wrong"):
                with self.assertRaises(RuntimeError):
                    verify_completion(p, identity, "collection")

    def test_canonical_unique_source_and_D2_cell(self):
        self.assertEqual(canonical_worker_output("commissioning", "collection", 1000001), COMMISSION_ROOT / "collection/source_1000001")
        a = canonical_worker_output("commissioning", "d2", 1000013, panel="original", fit_seed=42, contrast=1.)
        b = canonical_worker_output("commissioning", "d2", 1000013, panel="original", fit_seed=42, contrast=.5)
        self.assertNotEqual(a, b)

    def test_partial_constructor_cleanup(self):
        env = SimpleNamespace(close=lambda: None)
        with patch.object(collection.frozen, "create_full_env", return_value=env), \
             patch.object(collection.frozen, "FullTaskEvaluator", side_effect=ValueError("fixture failure")), \
             patch.object(env, "close") as close:
            with self.assertRaises(ValueError):
                collection.DSession(1000001, guard={"seed":1000001, "operation":"collection", "mode":"commissioning"})
            close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
