"""Pure preflight contract tests; no resource probes, native code or science."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import yaml
import prepare_reviewer_round2_d_stage1_interface_v2 as p
from mise import reviewer_round2_d_stage1_authority as a
from mise import reviewer_round2_d_stage1_ledger as ledger
from test_reviewer_round2_d_stage1_authority import authority_fixture


class FixedPopulation(unittest.TestCase):
    def setUp(self):
        self.protocol = yaml.safe_load((a.ROOT / a.REVIEW).read_text())

    def test_actual_frozen_population(self):
        value = p.exact_population(self.protocol)
        self.assertEqual(value["D1_assigned"], 180)
        self.assertEqual(value["D2_environments"], 30)

    def test_split_reassignment_fails(self):
        self.protocol["population"]["d1"]["splits"]["train"][-1] = 14131
        with self.assertRaises(PermissionError): p.exact_population(self.protocol)

    def test_replacement_capacity_fails(self):
        self.protocol["population"]["d1"]["splits"]["final_test"][-1] = 14181
        with self.assertRaises(PermissionError): p.exact_population(self.protocol)

    def test_d1_capacity_changed_fails(self):
        self.protocol["population"]["d1"]["unassigned_capacity_not_replacements"] = []
        with self.assertRaises(PermissionError): p.exact_population(self.protocol)

    def test_d2_capacity_changed_fails(self):
        self.protocol["population"]["d2"]["unassigned_capacity_not_replacements"] = []
        with self.assertRaises(PermissionError): p.exact_population(self.protocol)

    def test_d2_overlaps_d1_fails(self):
        self.protocol["population"]["d2"]["environment_seeds"][0] = 14001
        with self.assertRaises(PermissionError): p.exact_population(self.protocol)

    def test_explicit_source_registry_excludes_unrelated_files(self):
        self.assertEqual(len(set(p.NEW_SOURCES)), len(p.NEW_SOURCES))
        self.assertFalse(set(p.NEW_SOURCES) & p.PROTECTED)

    def test_existing_protocol_all_flags_still_false(self):
        self.assertTrue(all(self.protocol[k] is False for k in a.HISTORICAL_FLAGS))
        self.assertEqual(a.sha256(a.ROOT / a.REVIEW), a.REVIEW_SHA256)


class RuntimeClaims(unittest.TestCase):
    def setUp(self):
        self.doc = authority_fixture()
        self.review = yaml.safe_load((a.ROOT / a.REVIEW).read_text())
        # Hash an existing immutable TEXT file only; no real runtime authority
        # exists yet. Every authorization/I/O dependency is explicitly mocked.
        self.path = a.ROOT / a.REVIEW
        self.state = ledger.initial_state()

    def call(self, op="D1_TRAIN_COLLECTION", **kw):
        with patch.object(a, "read_authority", return_value=(self.doc, self.review, self.path)), patch.object(ledger, "load_state", return_value=self.state):
            return a.authorize_operation(op, a.AUTHORITY, output=a.DATA + "/sources/source_14001", seed=14001, **kw)

    def test_runtime_refuses_missing_outer_claim(self):
        with self.assertRaisesRegex(PermissionError, "outer coordinator claim"): self.call()

    def test_preclaim_check_is_not_execution_permit(self):
        self.assertFalse(self.call(for_claim=True)["execution_permit"])

    def test_runtime_accepts_its_active_claim_only(self):
        claim = {"operation": "D1_TRAIN_COLLECTION", "assignment_id": "source_14001", "seed": 14001}
        self.state["active"] = claim; self.state["claims"]["source_14001"] = claim
        self.assertTrue(self.call()["execution_permit"])

    def test_runtime_refuses_other_active_claim(self):
        self.state["active"] = {"operation": "D1_TRAIN_COLLECTION", "assignment_id": "source_14002", "seed": 14002}
        with self.assertRaises(PermissionError): self.call()

    def test_disable_ordering_is_not_a_bypass(self):
        with self.assertRaisesRegex(PermissionError, "ordering cannot be disabled"): self.call(check_order=False)

    def test_denied_operation_stops_before_authority_or_state_read(self):
        with patch.object(a, "read_authority", side_effect=AssertionError("must not read")):
            with self.assertRaises(PermissionError):
                a.authorize_operation("D2_SCIENTIFIC_CLOSED_LOOP", a.AUTHORITY, output=a.RESULTS)

    def test_no_runtime_permit_for_unknown_operation(self):
        with self.assertRaises(PermissionError): self.call(op="UNREGISTERED")


if __name__ == "__main__": unittest.main()
