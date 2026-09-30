"""Synthetic freeze-builder validation only; no models, training or simulator."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import freeze_useful_veto_protocol as builder


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def fixture():
    # The immutable protocol is a design document, not study/result data.
    base = yaml.safe_load((ROOT / builder.BASE).read_text())
    gate = {"binding": {"source_sha256": {}, "environment_sha256": digest("synthetic environment")},
        "document": {"authority": {"verified_research_head": "a"*40}, "resume_authority": {"synthetic": True}}}
    rows = {split: [{"unique_image": f"{split}/{index}.png", "source_trajectory": f"{split}-trajectory",
        "source_seed": 1 if split == "validation" else 2, "source_frame": index,
        "chosen_image_only_target": index+1, "image_file_sha256": digest(f"image-{split}-{index}"),
        "decoded_rgb_sha256": digest(f"pixels-{split}-{index}"),
        "model_input_rgb128_sha256": digest(f"input-{split}-{index}")} for index in range(6)]
        for split in ("validation", "test")}
    validation = builder.summarize_predictions(rows["validation"], [1, 2, 3, 4, 5, 6])["unique_image_metrics"]
    entries = [{"seed": seed,
        "path": f"artifacts/models/reviewer_useful_veto_v1/image_only/seed_{seed}/checkpoint.pt",
        "sha256": digest(f"image_only-{seed}"), "validation": validation,
        "training_provenance_path": f"artifacts/models/reviewer_useful_veto_v1/image_only/seed_{seed}/training_provenance.json"}
        for seed in builder.analysis.FIT_SEEDS]
    panel = {"schema_version": builder.common.PANEL_SCHEMA, "status": "complete", "binding": gate["binding"],
        "fit_seeds": list(builder.analysis.FIT_SEEDS), "checkpoints": entries, "sealed_before_held_out_inference": True}
    report = {"schema_version": "mise.useful-veto.image-only-heldout.v1", "status": "complete",
        "binding": gate["binding"], "panel_path": builder.PANEL, "panel_sha256": digest("panel"),
        "fit_seeds": list(builder.analysis.FIT_SEEDS), "study_states_used": 0, "simulator_runs": 0,
        "per_model": {}, "split_manifests": rows, "fixed_panel_descriptive_variation": {}}
    for entry in entries:
        result = {"checkpoint": entry}
        for split in rows:
            predictions = [1, 2, 3, 4, 5, 6] if split == "validation" else [1, 1, 3, 4, 5, 6]
            result[split] = {**builder.summarize_predictions(rows[split], predictions), "evaluation_wall_seconds": 0.5}
            if split == "validation":
                result[split]["selected_validation_reproduced_exactly"] = True
        report["per_model"][str(entry["seed"])] = result
    report["fixed_panel_descriptive_variation"] = {split: {metric: builder.common.describe([
        report["per_model"][str(seed)][split]["unique_image_metrics"][metric] for seed in builder.analysis.FIT_SEEDS])
        for metric in ("accuracy", "macro_recall", "macro_f1")} for split in rows}
    draft = {"comparators": {"frozen_multimodal": {"checkpoints": {seed: {
        "path": f"artifacts/models/synthetic-multimodal/seed_{seed}/checkpoint.pt", "sha256": digest(f"multimodal-{seed}")}
        for seed in builder.analysis.FIT_SEEDS}},
        "image_only": {"must_not_inherit": "superseded seven-class ambiguous objective"},
        "text_only": {"must_not_inherit": "superseded five new fits"}}}
    refs = {name: {"path": relative, "sha256": digest(relative)} for name, relative in (
        ("scientific_basis", builder.BASE), ("preflight", builder.PREFLIGHT),
        ("training_authorization", builder.TRAINING_AUTHORIZATION), ("panel", builder.PANEL), ("heldout", builder.HELDOUT))}
    refs["panel"]["sha256"] = digest("panel")
    gate["binding"].update(preflight_sha256=refs["preflight"]["sha256"],
        authorization_sha256=refs["training_authorization"]["sha256"])
    required = set(builder.REQUIRED_STUDY_FILES) | {builder.PREFLIGHT, builder.TRAINING_AUTHORIZATION,
        builder.PANEL, builder.HELDOUT, builder.PHYSICS_PLAN}
    sources = {path: digest(path) for path in required}
    sources[builder.PANEL] = digest("panel")
    return base, draft, gate, panel, report, refs, sources, rows


def assemble(data):
    return builder.assemble_protocol(*data[:7],
        asset_sha256={builder.SUBMODULE + "/Simulation/SO101/assets/synthetic.stl": digest("mesh")},
        submodules={builder.SUBMODULE: {"commit": "b"*40}})


class HeldoutValidationTests(unittest.TestCase):
    def test_complete_five_report_recomputes_from_saved_predictions(self):
        _, _, gate, panel, report, _, _, rows = fixture()
        self.assertTrue(builder.validate_heldout(report, panel, gate, panel_sha256=digest("panel"), split_rows=rows))

    def test_incomplete_wrong_panel_or_study_contamination_rejected(self):
        for field, value in (("status", "failed"), ("panel_sha256", "b"*64), ("study_states_used", 1), ("simulator_runs", 1)):
            _, _, gate, panel, report, _, _, rows = fixture()
            report[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                builder.validate_heldout(report, panel, gate, panel_sha256=digest("panel"), split_rows=rows)

    def test_one_missing_fit_or_split_is_not_complete(self):
        for mode in ("model", "split", "reproduction"):
            _, _, gate, panel, report, _, _, rows = fixture()
            if mode == "model":
                del report["per_model"]["42"]
            elif mode == "split":
                del report["per_model"]["42"]["test"]
            else:
                report["per_model"]["42"]["validation"]["selected_validation_reproduced_exactly"] = False
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                builder.validate_heldout(report, panel, gate, panel_sha256=digest("panel"), split_rows=rows)

    def test_tampered_counts_labels_or_predictions_rejected(self):
        for mode in ("prediction", "metric", "population", "panel_mean"):
            _, _, gate, panel, report, _, _, rows = fixture()
            if mode == "prediction":
                report["per_model"]["42"]["test"]["predicted_phases_ordered_like_split_manifest"][0] = 2
            elif mode == "metric":
                report["per_model"]["42"]["test"]["unique_image_metrics"]["accuracy"] = .123
            elif mode == "population":
                report["split_manifests"] = copy.deepcopy(report["split_manifests"])
                report["split_manifests"]["test"][0]["source_seed"] = 999
            else:
                report["fixed_panel_descriptive_variation"]["test"]["accuracy"]["mean"] = .123
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                builder.validate_heldout(report, panel, gate, panel_sha256=digest("panel"), split_rows=rows)


class PureBuilderTests(unittest.TestCase):
    def test_promotes_authority_without_changing_frozen_science(self):
        data = fixture()
        original = copy.deepcopy(data)
        result = assemble(data)
        self.assertEqual(data, original)
        self.assertEqual(result["status"], "FROZEN_READY_FOR_EXECUTION")
        self.assertTrue(result["execution_authorized"])
        self.assertTrue(result["model_inference_authorized"])
        self.assertFalse(result["training_authorized"])
        self.assertEqual(result["source_seeds"], list(range(11001, 11051)))
        for field in ("scientific_question", "primary_endpoint", "positive_class", "positive_prediction",
                      "not_primary", "not_claimed", "physical_validity", "selected_interventions", "downstream_branch"):
            self.assertEqual(result[field], data[0][field], field)
        for field in ("uncertainty", "undefined_policy", "degenerate_policy", "aggregation", "primary_population", "multiplicity", "practical_utility_limit"):
            self.assertEqual(result["population_and_analysis"][field], data[0]["population_and_analysis"][field])
        for field, value in data[0]["observability"].items():
            self.assertEqual(result["observability"][field], value)
        self.assertEqual(result["comparators"]["authorization"], data[0]["comparators"]["authorization"])
        self.assertEqual(yaml.safe_load(yaml.safe_dump(result)), result)

    def test_registry_imports_only_five_exact_draft_paths_hashes(self):
        data = fixture()
        result = assemble(data)
        self.assertEqual(set(result["model_registry"]), set(builder.analysis.MODELS))
        self.assertEqual(result["comparators"]["text_only"], data[0]["comparators"]["text_only"])
        self.assertNotIn("must_not_inherit", json.dumps(result))
        for seed, model in zip(builder.analysis.FIT_SEEDS, builder.analysis.MULTIMODAL):
            self.assertEqual(result["model_registry"][model]["checkpoint_path"], data[1]["comparators"]["frozen_multimodal"]["checkpoints"][seed]["path"])
        self.assertEqual(result["model_registry"][builder.analysis.TEXT_CONTROL], {"kind": builder.analysis.TEXT_CONTROL})

    def test_missing_or_reordered_checkpoint_panel_rejected(self):
        for field in ("draft", "image_only"):
            data = fixture()
            if field == "draft":
                del data[1]["comparators"]["frozen_multimodal"]["checkpoints"][42]
            else:
                data[3]["checkpoints"].reverse()
            with self.subTest(field=field), self.assertRaises(ValueError):
                assemble(data)

    def test_incomplete_evidence_or_source_ledger_rejected(self):
        for mode in ("commissioning", "panel", "heldout", "source", "self_hash"):
            data = fixture()
            if mode == "commissioning":
                data[0]["readiness_checks"]["pause_restore_equality"] = False
            elif mode == "panel":
                data[3]["sealed_before_held_out_inference"] = False
            elif mode == "heldout":
                data[4]["status"] = "failed"
            elif mode == "source":
                del data[6]["scripts/infer_useful_veto_study.py"]
            else:
                data[6][builder.FINAL] = "f"*64
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                assemble(data)

    def test_failure_accounting_seals_no_retuning_and_numerical_guards_explicit(self):
        result = assemble(fixture())
        contract = result["study_execution_contract"]
        self.assertEqual(contract["source_trajectories"], 50)
        self.assertEqual(contract["maximum_schedule_only_continuations"], 200)
        self.assertEqual(contract["assigned_accounting_slots"], 200)
        self.assertFalse(contract["source_success_conditioning"])
        self.assertTrue(contract["no_implicit_retries"])
        self.assertTrue(contract["no_threshold_tuning_calibration_or_model_selection"])
        flags = result["observability"]["required_document_visibility_flags"]
        self.assertEqual(len(flags), 4)
        self.assertTrue(all(value is False for value in flags.values()))
        self.assertIn("STOP", result["observability"]["history_only_clearly_visible_conflict"])
        self.assertTrue(result["numerical_preflight"]["must_reverify_live_environment_before_inference"])
        self.assertNotIn(builder.FINAL, result["source_sha256"])
        self.assertEqual(result["outputs"], builder.OUTPUTS)
        self.assertEqual(result["submodules"], {builder.SUBMODULE: {"commit": "b"*40}})
        self.assertEqual(len(result["asset_sha256"]), 1)

    def test_mesh_provenance_is_separate_and_mandatory(self):
        data = fixture()
        with self.assertRaisesRegex(ValueError, "empty"):
            builder.assemble_protocol(*data[:7], asset_sha256={}, submodules={builder.SUBMODULE: {"commit": "b"*40}})
        data[6][builder.SUBMODULE + "/mesh.stl"] = digest("mesh")
        with self.assertRaisesRegex(ValueError, "asset_sha256"):
            assemble(data)

    def test_reference_source_hash_race_or_changed_prerequisite_fails(self):
        for mode in ("source", "gate", "heldout_panel"):
            data = fixture()
            if mode == "source":
                data[6][builder.PREFLIGHT] = "e"*64
            elif mode == "gate":
                data[2]["binding"]["authorization_sha256"] = "e"*64
            else:
                data[4]["panel_sha256"] = "e"*64
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                assemble(data)


class IOAndImportGuards(unittest.TestCase):
    def test_builder_imports_without_torch_or_simulator(self):
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
            spec = importlib.util.spec_from_file_location("safe_freeze_builder", ROOT / "scripts/freeze_useful_veto_protocol.py")
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_excluded_and_escaping_paths_rejected_before_file_reads(self):
        for path in list(builder.EXCLUDED) + ["../outside.py", "/absolute.py", "", "scripts/../old.py"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                builder.repository_path(path)

    def test_static_import_closure_includes_local_dependencies_without_executing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "src/mise/learning").mkdir(parents=True)
            files = {"scripts/entry.py": "import torch\nimport helper\nfrom mise.learning import local\nraise RuntimeError('must not execute')\n",
                "scripts/helper.py": "import mujoco\n", "src/mise/__init__.py": "",
                "src/mise/learning/__init__.py": "", "src/mise/learning/local.py": "from ..types import Record\n",
                "src/mise/types.py": "class Record: pass\n"}
            for path, content in files.items():
                (root / path).write_text(content)
            self.assertEqual(builder.python_source_closure(["scripts/entry.py"], root=root), sorted(files))
            (root / "weights.pt").write_bytes(b"synthetic, not actual weights")
            with self.assertRaisesRegex(ValueError, "Binary payloads"):
                builder.python_source_closure(["weights.pt"], root=root)

    def test_no_acknowledgement_no_prerequisite_read_or_write(self):
        with mock.patch.object(builder.common, "verify_gate") as gate:
            with self.assertRaises(PermissionError):
                builder.freeze(SimpleNamespace(acknowledge_authorized_freeze=False))
            gate.assert_not_called()

    def test_existing_final_protocol_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / builder.FINAL
            path.parent.mkdir(parents=True)
            path.write_text("preserve exact prior evidence")
            with mock.patch.object(builder, "ROOT", root), mock.patch.object(builder.common, "verify_gate") as gate:
                with self.assertRaises(FileExistsError):
                    builder.freeze(SimpleNamespace(acknowledge_authorized_freeze=True))
                gate.assert_not_called()
            self.assertEqual(path.read_text(), "preserve exact prior evidence")

    def test_existing_study_outputs_block_freeze(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / builder.OUTPUTS["physical_states_directory"]
            path.mkdir(parents=True)
            with mock.patch.object(builder, "ROOT", root), mock.patch.object(builder.common, "verify_gate") as gate:
                with self.assertRaises(FileExistsError):
                    builder.freeze(SimpleNamespace(acknowledge_authorized_freeze=True))
                gate.assert_not_called()
            self.assertFalse((root / builder.FINAL).exists())

    def test_failed_numerical_gate_never_creates_protocol(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = SimpleNamespace(acknowledge_authorized_freeze=True, pretrained_weights="synthetic.pth", device="cuda")
            with mock.patch.object(builder, "ROOT", root), mock.patch.object(builder.common, "verify_gate", side_effect=PermissionError("failed V2")), \
                 mock.patch.object(builder.common, "verify_fit") as fitting:
                with self.assertRaisesRegex(PermissionError, "failed V2"):
                    builder.freeze(args)
                fitting.assert_not_called()
            self.assertFalse((root / builder.FINAL).exists())

    def test_mesh_bytes_bound_to_parent_gitlink_and_submodule_blob(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scene = root / "assets/generated/mise_full_task.xml"
            scene.parent.mkdir(parents=True)
            scene.write_text('<mujoco><compiler meshdir="../../vendor/SO-ARM100/assets"/><asset><mesh file="mesh.stl"/><mesh file="mesh.stl"/></asset></mujoco>')
            asset = root / builder.SUBMODULE / "assets/mesh.stl"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"synthetic mesh bytes")
            commit = "b"*40
            answers = [f"160000 commit {commit}\t{builder.SUBMODULE}\n".encode(), (commit+"\n").encode(), b"synthetic mesh bytes"]
            with mock.patch.object(builder, "_git", side_effect=answers) as git:
                hashes, submodules = builder.scene_asset_bindings(root=root)
            self.assertEqual(hashes, {builder.SUBMODULE + "/assets/mesh.stl": hashlib.sha256(b"synthetic mesh bytes").hexdigest()})
            self.assertEqual(submodules, {builder.SUBMODULE: {"commit": commit}})
            self.assertEqual(git.call_count, 3)
            with mock.patch.object(builder, "_git", side_effect=answers[:2] + [b"different committed mesh"]):
                with self.assertRaisesRegex(ValueError, "differs from committed"):
                    builder.scene_asset_bindings(root=root)
            with mock.patch.object(builder, "_git", side_effect=[answers[0], ("c"*40).encode()]):
                with self.assertRaisesRegex(ValueError, "working HEAD"):
                    builder.scene_asset_bindings(root=root)


if __name__ == "__main__":
    unittest.main()
