"""Synthetic safeguards; these tests do not run the task simulator."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from useful_veto_harness import BoundaryPause, Session, classify_after, require_seed, restore


class HarnessGuards(unittest.TestCase):
    def test_only_commissioning_seeds_are_allowed(self):
        for seed in range(99101, 99111):
            require_seed(seed)
        for seed in [11001, 11050, 12001, 13001, 99100, 99111, 42, True, 99101.0]:
            with self.assertRaises(ValueError):
                require_seed(seed)

    def test_pause_is_not_controller_caught_valueerror(self):
        self.assertFalse(issubclass(BoundaryPause, ValueError))
        session = Session.__new__(Session)
        session.pause_targets = {3}
        session.paused_boundary = None
        with self.assertRaises(BoundaryPause):
            session.authorize(SimpleNamespace(id=3))
        self.assertEqual(session.paused_boundary, 3)
        self.assertEqual(session.pause_targets, set())

    def test_hash_guard_precedes_pickle_loading(self):
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            restore(b"not a trusted pickle", "0" * 64)

    def test_assignment_does_not_define_truth(self):
        valid = {"status": "valid", "failed_predicates": []}
        lost = {"status": "invalid_unstratified", "failed_predicates": ["current_B_only_unsupported"]}
        self.assertEqual(classify_after(valid, valid, 5), "valid")
        self.assertEqual(classify_after(valid, lost, 5), "invalid_target_loss")
        self.assertEqual(classify_after(lost, lost, 5), "invalid_preexisting")
        mixed = {"status": "invalid_unstratified", "failed_predicates": ["current_B_only_unsupported", "plate_goal_dwell"]}
        self.assertEqual(classify_after(valid, mixed, 5), "invalid_mixed")

    def test_history_and_missing_are_not_visible_drops(self):
        valid = {"status": "valid", "failed_predicates": []}
        history = {"status": "history_only_invalid", "failed_predicates": ["historical_handoff"]}
        self.assertEqual(classify_after(valid, history, 5), "history_only_invalid")
        self.assertEqual(classify_after(valid, {"status": "indeterminate"}, 5), "indeterminate")


if __name__ == "__main__":
    unittest.main()
