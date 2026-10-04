"""Pure path/fixture regressions; initialization, fitting and inference are mocked.

Temporary random RGB fixtures exercise the actual exporter. No checkpoint,
scientific image or native simulator is opened. Historical V1 evidence is only
hashed against the immutable repair-baseline Git objects.
"""
from contextlib import chdir
from dataclasses import replace
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mise.learning import reviewer_round2_d_models as d
from mise import reviewer_round2_d_authority as authority


REAL_ROOT = Path(__file__).resolve().parents[1]
BASELINE = "eb409ac1fd7b27116512f2ca32d2883b9d1cde5c"
COMMISSION_REL = Path("artifacts/research/reviewer_round2_d_commissioning_v1")
OUTPUT_REL = COMMISSION_REL / "recovery_v2/training_smoke"
PROTOCOL_REL = Path("eval/research/reviewer_round2_d_models_commissioning_v1.yaml")
spec = importlib.util.spec_from_file_location(
    "d_commissioning_path_repair_target", REAL_ROOT / "scripts/commission_reviewer_round2_d_models.py"
)
commission = importlib.util.module_from_spec(spec)
spec.loader.exec_module(commission)


class BeforeTraining(Exception):
    """Stop the pure integration probe immediately after fixture export."""


class CommissioningPathRepair(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="mise-d-path-repair-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        self.other_cwd = Path(self.temporary.name) / "other-cwd"
        self.other_cwd.mkdir()
        self.commission_root = self.root / COMMISSION_REL
        self.commission_root.mkdir(parents=True)
        for module, attribute, value in (
            (authority, "ROOT", self.root), (authority, "COMMISSION_ROOT", self.commission_root),
            (d, "ROOT", self.root), (d, "COMMISSION_ROOT", self.commission_root),
        ):
            override = patch.object(module, attribute, value)
            override.start()
            self.addCleanup(override.stop)
        self.protocol = self.root / PROTOCOL_REL
        self.protocol.parent.mkdir(parents=True)
        source = self.root / "pure_source.txt"
        source.write_text("pure fixture source; not a model or simulator\n")
        audit = self.root / "pure_seed_audit.json"
        audit.write_text('{"purpose":"PURE_SYNTHETIC_VALIDATION"}\n')
        self.protocol.write_text(json.dumps({
            "purpose": "NON_STUDY_COMMISSIONING", "commissioning_authorized": True,
            "allowed_operations": ["training", "inference"],
            "commissioning_seeds": {"synthetic": [1000019, 1000020, 1000021, 1000022]},
            **{name: False for name in set(authority.FLAGS.values())},
            "source_sha256": {"pure_source.txt": d.file_sha256(source)},
            "seed_audit": {"path": "pure_seed_audit.json", "sha256": d.file_sha256(audit)},
        }))

    def args(self, output):
        return ["--protocol", str(self.protocol), "--output", str(output),
                "--pretrained-weights", "WEIGHTS_MUST_NOT_BE_OPENED", "--device", "cuda"]

    def export_only(self, args, *, cwd=None):
        # The real CLI, authority and exporter run. No actual initialized network
        # is constructed; training and inference cannot be reached by this probe.
        native_before = {name: name in sys.modules for name in ("torch", "mujoco")}
        with patch.object(d, "build_d1_panel", return_value=({}, {})) as initialization, \
                patch.object(d, "load_boundary_manifest", side_effect=BeforeTraining), \
                patch.object(d, "train_records") as training, \
                patch.object(d, "infer_boundary") as inference, \
                chdir(cwd or self.other_cwd):
            with self.assertRaises(BeforeTraining):
                commission.main(args)
            self.assertEqual(initialization.call_count, 5)
            training.assert_not_called()
            inference.assert_not_called()
            permitted = initialization.call_args_list[0].args[0].output
        self.assertEqual(native_before, {name: name in sys.modules for name in native_before})
        self.assertTrue(permitted.is_absolute())
        return permitted, json.loads((permitted / "synthetic_fixtures/boundary_manifest.json").read_text())

    def assert_rejected_before_initialization(self, output):
        with patch.object(d, "build_d1_panel") as initialization:
            with self.assertRaises(PermissionError):
                commission.main(self.args(output))
            initialization.assert_not_called()

    def test_A_relative_output_uses_repository_not_current_directory(self):
        output, manifest = self.export_only(self.args(OUTPUT_REL))
        self.assertEqual(output, self.root / OUTPUT_REL)
        self.assertEqual(len(manifest["records"]), 8)
        self.assertFalse((self.other_cwd / OUTPUT_REL).exists())

    def test_B_absolute_authorized_output_remains_unchanged(self):
        absolute = self.root / OUTPUT_REL
        output, _ = self.export_only(self.args(absolute))
        self.assertEqual(output, absolute)

    def test_C_nested_relative_output_remains_in_authorized_namespace(self):
        nested = OUTPUT_REL / "nested/attempt"
        output, _ = self.export_only(self.args(nested))
        self.assertEqual(output, self.root / nested)

    def test_D_parent_traversal_cannot_escape_authorized_root(self):
        self.assert_rejected_before_initialization(COMMISSION_REL / "../outside/attempt")
        self.assert_rejected_before_initialization(Path("../outside_repository/attempt"))

    def test_E_unrelated_absolute_output_is_rejected(self):
        self.assert_rejected_before_initialization(self.other_cwd / "attempt")
        self.assert_rejected_before_initialization(self.root / "unrelated/attempt")

    def test_F_provenance_relative_paths_follow_canonicalization(self):
        output, boundary = self.export_only(self.args(OUTPUT_REL))
        progress = json.loads((output / "synthetic_fixtures/progress_manifest.json").read_text())
        for row in boundary["records"] + progress["records"]:
            image = self.root / row["native_image"]
            self.assertFalse(Path(row["native_image"]).is_absolute())
            self.assertTrue(image.is_relative_to(output))
            self.assertTrue(image.is_file())
            self.assertEqual(d.file_sha256(image), row["native_image_sha256"])

    def test_G_exact_failed_invocation_reaches_fixture_export_without_ValueError(self):
        failure = json.loads((REAL_ROOT / COMMISSION_REL / "model_commissioning_failure_v1.json").read_text())
        command = shlex.split(failure["command"])
        args = command[command.index("scripts/commission_reviewer_round2_d_models.py") + 1:]
        # Same argv, mirrored temporary repository and authority; actual V1
        # artifacts are never written or overwritten by this regression.
        output, manifest = self.export_only(args, cwd=self.root)
        self.assertEqual(output, self.root / COMMISSION_REL / "training_smoke")
        self.assertEqual(len(manifest["records"]), 8)

    def test_H_every_committed_V1_evidence_blob_is_byte_unchanged(self):
        scopes = [str(COMMISSION_REL), str(PROTOCOL_REL),
                  "eval/research/reviewer_round2_d_collection_commissioning_v1.yaml"]
        entries = subprocess.check_output(
            ["git", "ls-tree", "-rz", BASELINE, "--", *scopes], cwd=REAL_ROOT
        ).split(b"\0")
        checked = 0
        for entry in entries:
            if not entry:
                continue
            header, name = entry.split(b"\t", 1)
            _, kind, expected = header.decode().split()
            self.assertEqual(kind, "blob")
            raw = (REAL_ROOT / name.decode()).read_bytes()
            actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
            self.assertEqual(actual, expected, name.decode())
            checked += 1
        self.assertGreater(checked, 200)
        failure = REAL_ROOT / COMMISSION_REL / "model_commissioning_failure_v1.json"
        self.assertEqual(d.file_sha256(failure), "075a903778a7e5166844285c224efc295c60af7c7491a8d8c5802d38dc04f2d1")
        self.assertEqual(json.loads(failure.read_text())["execution_accounting"]["initialization_status"], "NOT_DURABLY_ATTESTED")

    def test_symlink_outside_repository_is_rejected(self):
        alias = self.commission_root / "external_alias"
        alias.symlink_to(self.other_cwd, target_is_directory=True)
        self.assert_rejected_before_initialization(alias / "attempt")

    def test_symlink_to_scientific_namespace_is_rejected(self):
        scientific = self.root / "artifacts/models/reviewer_round2_experiment_d_v1"
        scientific.mkdir(parents=True)
        alias = self.commission_root / "scientific_alias"
        alias.symlink_to(scientific, target_is_directory=True)
        self.assert_rejected_before_initialization(alias / "attempt")

    def test_direct_scientific_output_is_rejected(self):
        self.assert_rejected_before_initialization(Path("artifacts/models/reviewer_round2_experiment_d_v1/attempt"))

    def test_permit_output_mismatch_is_rejected_before_fixture_or_model(self):
        permit = d.model_authority("training", mode="commissioning", protocol=self.protocol,
                                   output=self.root / OUTPUT_REL, population="d1")
        with patch.object(d, "model_authority", return_value=replace(permit, output=self.commission_root / "other")), \
                patch.object(d, "build_d1_panel") as initialization, \
                patch.object(commission, "fixture_images") as fixtures:
            with self.assertRaises(PermissionError):
                commission.main(self.args(OUTPUT_REL))
            initialization.assert_not_called()
            fixtures.assert_not_called()

    def test_existing_attempt_still_cannot_be_overwritten(self):
        destination = self.root / OUTPUT_REL
        destination.mkdir(parents=True)
        with patch.object(d, "build_d1_panel") as initialization:
            with self.assertRaises(FileExistsError):
                commission.main(self.args(OUTPUT_REL))
            initialization.assert_not_called()


if __name__ == "__main__":
    unittest.main()
