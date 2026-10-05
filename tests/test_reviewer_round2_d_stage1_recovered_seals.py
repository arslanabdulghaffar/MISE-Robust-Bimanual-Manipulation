"""Temporary synthetic metadata only; never read scientific states or images."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import yaml

from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from mise import reviewer_round2_d_stage1_ledger as ledger
from mise import reviewer_round2_d_stage1_recovered_seals as seals
from test_reviewer_round2_d_stage1_recovery_ordering import build_test_fixture
from test_reviewer_round2_d_stage1_seals import population


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def state_fixture(complete=True):
    fixture = build_test_fixture()
    state = recovery.apply_recovery(**fixture)
    state["accounting_recovery"]["descriptor"] = {"path": recovery.ADOPTION, "sha256": seals.ADOPTION_SHA}
    state["accounting_recovery"]["event"]["amendment"] = {"path": recovery.AMENDMENT, "sha256": seals.AMENDMENT_SHA}
    if complete:
        for seed in (14129, 14130):
            state["validation"][seed] = {"status": "GENERATED"}
            state["claims"][f"source_{seed}"] = {"seed": seed}
    for split in ("train", "validation"):
        for seed, value in state[split].items():
            if seed == 14128:
                continue
            value["parent_exit"] = {"path": f"{recovery.LEDGER}/assignments/source_{seed}/parent_exit.json", "sha256": digest(seed)}
    return state


def image_fixture(seed, token, name="source.png"):
    return {"source_seed": seed, "split": "train" if seed <= 14100 else "validation",
        "path": f"{seals.frozen.DATA_ROOT}/sources/source_{seed}/{name}",
        **{field: digest(field + token) for field in ("native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256")}}


class AccountingTests(unittest.TestCase):
    def test_counts_recovery_and_unknown_are_preserved(self):
        state = state_fixture()
        original = copy.deepcopy(state)
        result = seals.accounting_disclosure(state)
        self.assertEqual(state, original)
        self.assertEqual(result["train_normal_outer_terminal_count"], 100)
        self.assertEqual(result["validation_normal_outer_terminal_count"], 29)
        self.assertEqual(result["validation_recovered_accounting_count"], 1)
        self.assertEqual(result["validation_unknown_outer_lifecycle_count"], 1)
        row = [row for row in result["assignments"] if row["source_seed"] == 14128][0]
        self.assertEqual(row["outer_exit"], "UNKNOWN")
        self.assertEqual(row["outer_reap"], "UNKNOWN")
        self.assertNotIn("outer_terminal", row)
        self.assertEqual(len(result["assignments"]), 130)

    def test_seal_blocked_at_28_validation(self):
        with self.assertRaisesRegex(PermissionError, "100 train and 30 validation"):
            seals.accounting_disclosure(state_fixture(False))

    def test_seal_blocked_at_29_validation(self):
        state = state_fixture()
        del state["validation"][14130]
        with self.assertRaises(PermissionError):
            seals.accounting_disclosure(state)

    def test_eligible_only_after_two_remaining_normal_terminals(self):
        state = state_fixture()
        for seed in (14129, 14130):
            with self.subTest(seed=seed):
                changed = copy.deepcopy(state)
                changed["validation"][seed]["status"] = recovery.RECOVERED
                with self.assertRaises(PermissionError):
                    seals.accounting_disclosure(changed)
        seals.accounting_disclosure(state)

    def test_missing_outer_terminal_binding_rejected(self):
        state = state_fixture()
        del state["validation"][14129]["parent_exit"]
        with self.assertRaisesRegex(PermissionError, "exact outer terminal"):
            seals.accounting_disclosure(state)

    def test_no_other_seed_recovery(self):
        state = state_fixture()
        state["train"][14001] = copy.deepcopy(state["validation"][14128])
        with self.assertRaises(PermissionError):
            seals.accounting_disclosure(state)

    def test_14128_cannot_be_disguised_as_ordinary(self):
        state = state_fixture()
        state["validation"][14128] = {"status": "GENERATED"}
        with self.assertRaisesRegex(PermissionError, "classification"):
            seals.accounting_disclosure(state)

    def test_outer_lifecycle_cannot_be_invented(self):
        for key, value in (("original_outer_exit_code", 0), ("original_outer_reap_status", "REAPED"),
                           ("original_outer_terminal_record_present", True)):
            with self.subTest(key=key):
                state = state_fixture()
                state["validation"][14128][key] = value
                with self.assertRaisesRegex(PermissionError, "unknown"):
                    seals.accounting_disclosure(state)

    def test_no_rerun_regeneration_or_replacement(self):
        for key in ("source_rerun", "replacement_source_used", "scientific_output_regenerated"):
            with self.subTest(key=key):
                state = state_fixture()
                state["validation"][14128][key] = True
                with self.assertRaises(PermissionError):
                    seals.accounting_disclosure(state)

    def test_exact_adoption_and_amendment_hash_required(self):
        for key in ("descriptor", "amendment"):
            with self.subTest(key=key):
                state = state_fixture()
                value = state["accounting_recovery"] if key == "descriptor" else state["accounting_recovery"]["event"]
                value[key]["sha256"] = "0" * 64
                with self.assertRaises(PermissionError):
                    seals.accounting_disclosure(state)

    def test_active_source_or_later_stage_rejected(self):
        for key, value in (("active", {"assignment_id": "source_14130"}), ("stopped", True),
                           ("fits", [{}]), ("final_test", {14131: {}}), ("tv_seal", {"exists": True})):
            with self.subTest(key=key):
                state = state_fixture()
                state[key] = value
                with self.assertRaises(PermissionError):
                    seals.accounting_disclosure(state)

    def test_own_active_seal_claim_allowed(self):
        state = state_fixture()
        state["active"] = {"assignment_id": "train_validation_seal", "operation": "TRAIN_VALIDATION_SEAL"}
        seals.accounting_disclosure(state)

    def test_extra_or_missing_claim_rejected(self):
        for remove in (True, False):
            with self.subTest(remove=remove):
                state = state_fixture()
                if remove:
                    del state["claims"]["source_14001"]
                else:
                    state["claims"]["source_14131"] = {}
                with self.assertRaisesRegex(PermissionError, "source claim"):
                    seals.accounting_disclosure(state)

    def test_training_stays_blocked_without_remote_barrier(self):
        state = state_fixture()
        with self.assertRaisesRegex(PermissionError, "remotely frozen"):
            recovery.validate_stage_order("D1_TRAINING", state, cell="P0", fit_seed=42)
        state["tv_seal"] = {"manifest": {"synthetic": True}}
        with self.assertRaisesRegex(PermissionError, "remotely frozen"):
            recovery.validate_stage_order("D1_TRAINING", state, cell="P0", fit_seed=42)


class IdentityAndSupportTests(unittest.TestCase):
    def test_all_three_collision_scopes_rejected(self):
        for pair in ((14001, 14002), (14101, 14102), (14001, 14101)):
            for field in ("native_image_sha256", "decoded_rgb_sha256", "resized_rgb_sha256"):
                with self.subTest(pair=pair, field=field):
                    rows = [image_fixture(pair[0], "a"), image_fixture(pair[1], "b")]
                    rows[1][field] = rows[0][field]
                    with self.assertRaisesRegex(PermissionError, "Cross-source image collision"):
                        seals.audit_additional_image_identities(rows)

    def test_same_source_reuse_is_not_false_leakage(self):
        rows = [image_fixture(14001, "a", "source_B3.png"), image_fixture(14001, "a", "native_rgb/branch.png")]
        self.assertEqual(seals.audit_additional_image_identities(rows)["native_png_count"], 2)

    def test_all_scopes_reported_and_inputs_unchanged(self):
        rows = [image_fixture(14001, "a"), image_fixture(14101, "b")]
        original = copy.deepcopy(rows)
        result = seals.audit_additional_image_identities(rows)
        self.assertEqual(rows, original)
        for key in ("within_train", "within_validation", "train_validation"):
            self.assertEqual(result[key], "PASS_NO_CROSS_SOURCE_COLLISIONS")

    def test_missing_or_wrong_split_identity_rejected(self):
        for key, value in (("resized_rgb_sha256", None), ("split", "validation"), ("path", "elsewhere.png")):
            with self.subTest(key=key):
                row = image_fixture(14001, "a")
                row[key] = value
                with self.assertRaises(PermissionError):
                    seals.audit_additional_image_identities([row])

    def test_common_mask_counts_no_record_mutation(self):
        manifest = population()
        original = copy.deepcopy(manifest)
        validation = seals.frozen.validate_population_records(manifest, "train_validation")
        result = seals.support_metadata(manifest, validation)
        self.assertEqual(manifest, original)
        self.assertEqual(result["common_cells"], ["P0", "P1", "V0", "V1"])
        self.assertEqual(len(result["common_eligible_record_ids"]), 520)
        self.assertEqual(result["split_counts"]["train"]["eligible_phase_target_counts"], {"3": 200, "5": 200})
        self.assertEqual(result["split_counts"]["validation"]["physical_label_counts"], {"VALID": 60, "INVALID": 60, "INDETERMINATE": 0})

    def test_indeterminate_exclusion_identical_for_all_cells(self):
        manifest = population()
        manifest["records"][0]["physical_validity"] = "INDETERMINATE"
        manifest["common_excluded_record_ids"] = [manifest["records"][0]["record_id"]]
        validation = seals.frozen.validate_population_records(manifest, "train_validation")
        result = seals.support_metadata(manifest, validation)
        self.assertEqual(len(result["common_eligible_record_ids"]), 519)
        self.assertEqual(result["split_counts"]["train"]["physical_label_counts"]["INDETERMINATE"], 1)
        self.assertTrue(result["same_population_for_all_four_cells"])

    def test_different_mask_rejected(self):
        manifest = population()
        validation = seals.frozen.validate_population_records(manifest, "train_validation")
        validation["common_excluded_record_ids"] = ["fabricated"]
        with self.assertRaisesRegex(PermissionError, "masks disagree"):
            seals.support_metadata(manifest, validation)

    def test_missing_support_not_relaxed(self):
        for split in ("train", "validation"):
            with self.subTest(split=split):
                manifest = population()
                for row in manifest["records"]:
                    if row["split"] == split:
                        row["physical_validity"] = "VALID"
                with self.assertRaisesRegex(ValueError, "support"):
                    seals.frozen.validate_population_records(manifest, "train_validation")


class NamespaceAndPublicationTests(unittest.TestCase):
    def make_namespace(self, root):
        directory = Path(root) / seals.frozen.DATA_ROOT / "sources"
        for seed in seals.SEEDS:
            (directory / f"source_{seed}").mkdir(parents=True)
        return directory

    def test_exact_namespace(self):
        with tempfile.TemporaryDirectory() as root:
            self.make_namespace(root)
            self.assertTrue(seals.validate_source_namespace(root=root)["exact_source_namespace"])

    def test_extra_final_test_source_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.make_namespace(root)
            (directory / "source_14131").mkdir()
            with self.assertRaises(PermissionError):
                seals.validate_source_namespace(root=root)

    def test_missing_source_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.make_namespace(root)
            (directory / "source_14130").rmdir()
            with self.assertRaises(PermissionError):
                seals.validate_source_namespace(root=root)

    def test_duplicate_alias_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            directory = self.make_namespace(root)
            (directory / "source_14130").rmdir()
            (directory / "source_14130").symlink_to(directory / "source_14129", target_is_directory=True)
            with self.assertRaises(PermissionError):
                seals.validate_source_namespace(root=root)

    def test_import_has_no_scientific_libraries(self):
        code = "import sys; import mise.reviewer_round2_d_stage1_recovered_seals; assert not {'torch','torchvision','mujoco'} & set(sys.modules)"
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_rejects_final_test(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            seals.main(["--authority", "unused", "--stage", "final_test", "--output", "unused"])

    def test_only_new_seal_documents_receive_accounting(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            self.make_namespace(root)
            manifest = population()
            manifest["source_file_bindings"] = []
            original = copy.deepcopy(manifest)
            audit = {"schema": "mise.D.data-seal.audit.v1", "status": "PASS_FIXED_ASSIGNMENT_INTEGRITY"}
            authority = root / recovery.AUTHORITY
            permit = {"state": state_fixture(), "authority_sha256": recovery.AUTHORITY_SHA,
                "review_protocol_sha256": recovery.REVIEW_SHA}
            old = types.SimpleNamespace(assemble=lambda guard, stage: {"manifest": manifest, "audit": audit})
            runtime = types.SimpleNamespace(authorize_operation=lambda *args, **kwargs: permit,
                load_frozen_module=lambda name: old)
            with patch.dict(sys.modules, {"mise.reviewer_round2_d_stage1_recovered_runtime": runtime}), \
                    patch.object(seals, "preserve_recovery_inputs", return_value={"synthetic": True}):
                result = seals.run(authority, "train_validation", root / seals.DESTINATION, root=root)
            self.assertEqual(manifest, original)
            self.assertEqual(set(result), {"manifest", "audit", "stage1_validation"})
            outputs = {key: ledger.read_bound(value, root=root) for key, value in result.items()}
            for document in outputs.values():
                self.assertEqual(document["accounting_recovery"]["validation_normal_outer_terminal_count"], 29)
                self.assertEqual(document["accounting_recovery"]["validation_unknown_outer_lifecycle_count"], 1)
            self.assertEqual(outputs["manifest"]["records"], original["records"])
            self.assertEqual(outputs["stage1_validation"]["manifest"], result["manifest"])
            self.assertEqual(outputs["stage1_validation"]["observation_audit"], result["audit"])
            with patch.dict(sys.modules, {"mise.reviewer_round2_d_stage1_recovered_runtime": runtime}), \
                    self.assertRaisesRegex(PermissionError, "new seal"):
                seals.run(authority, "train_validation", root / seals.DESTINATION, root=root)


class PreservationTests(unittest.TestCase):
    def fixture(self, root):
        """Invented text in a temporary directory, never scientific payloads."""
        def publish(name, value):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
            return ledger.descriptor(path, root=root)
        source = [publish(f"{recovery.SCOPE['output']}/synthetic_{i}.txt", f"synthetic text {i}".encode()) for i in range(20)]
        events = [publish(f"{recovery.LEDGER}/{i:06d}.json", json.dumps({"synthetic": i}).encode()) for i in range(1, 384)]
        before = publish(recovery.BEFORE_AUDIT, json.dumps({"source_artifacts_before": source, "ledger_artifacts_before": events}).encode())
        amendment = publish(recovery.AMENDMENT, yaml.safe_dump({"before_audit": before}).encode())
        adoption = publish(recovery.ADOPTION, b'{"synthetic": true}')
        return amendment, adoption, source, events

    def test_exact_twenty_files_and_383_events_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            amendment, adoption, source, events = self.fixture(root)
            with patch.object(seals, "AMENDMENT_SHA", amendment["sha256"]), patch.object(seals, "ADOPTION_SHA", adoption["sha256"]):
                report = seals.preserve_recovery_inputs(root=root)
            self.assertEqual(report["source_14128_files"], 20)
            self.assertEqual(report["original_ledger_events"], 383)
            for item in source + events:
                ledger.verify_descriptor(item, root=root)

    def test_any_scientific_or_old_ledger_byte_change_rejected(self):
        for which in ("source", "ledger"):
            with self.subTest(which=which), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                amendment, adoption, source, events = self.fixture(root)
                item = source[0] if which == "source" else events[0]
                (root / item["path"]).write_bytes(b"mutated synthetic fixture only")
                with patch.object(seals, "AMENDMENT_SHA", amendment["sha256"]), patch.object(seals, "ADOPTION_SHA", adoption["sha256"]), self.assertRaises(PermissionError):
                    seals.preserve_recovery_inputs(root=root)

    def test_added_14128_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            amendment, adoption, _, _ = self.fixture(root)
            (root / recovery.SCOPE["output"] / "extra.txt").write_bytes(b"synthetic")
            with patch.object(seals, "AMENDMENT_SHA", amendment["sha256"]), patch.object(seals, "ADOPTION_SHA", adoption["sha256"]), self.assertRaisesRegex(PermissionError, "acquired or lost"):
                seals.preserve_recovery_inputs(root=root)


if __name__ == "__main__":
    unittest.main()
