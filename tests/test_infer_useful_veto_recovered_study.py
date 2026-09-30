"""Pure/mocked recovery gates. Never import or execute the learned inference module."""

import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import infer_useful_veto_recovered_study as route
from test_analyze_useful_veto_recovery import recovered_fixture
from test_useful_veto_study_analysis import fixture


def synthetic_sealed_tree(root):
    """Tiny on-disk synthetic metadata only, not a historical/study data read."""
    import yaml
    def write(relative, value):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
        path.write_bytes(payload)
        return {"path": str(relative), "sha256": hashlib.sha256(payload).hexdigest()}
    old = route.ORIGINAL_RELATIVE
    new = route.RECOVERY_RELATIVE
    interruption = write(old / "physical_states/interruption.json", {"synthetic": True})
    resumed = write(new / "physical_states/empty_source_metadata.json", {"synthetic": True})
    rows = []
    for seed in route.accounting.SOURCES:
        for boundary in route.accounting.BOUNDARIES:
            for assignment in route.accounting.ASSIGNMENTS:
                row = {"seed": seed, "boundary": boundary, "assignment": assignment}
                if (seed, boundary, assignment) in route.accounting.REQUIRED_TECHNICAL_KEYS:
                    row.update(generation_status=route.accounting.TECHNICAL_MISSING, reason="synthetic interruption", interruption_artifact=interruption)
                else:
                    row.update(generation_status="boundary_unreached", reason="synthetic fixture, not an observed task outcome")
                rows.append(row)
    study = write(new / "combined_manifest.json", {"schema_version": "mise.useful-veto.recovery-population.v1",
        "source_seeds": list(route.accounting.SOURCES), "records": rows})
    blind = write(new / "blinded_observability_manifest.json", {"records": []})
    annotations = write(new / "observability.json", {**{flag: False for flag in route.accounting.VISIBILITY_FLAGS}, "records": []})
    registry = copy.deepcopy(fixture()[3]["models"])
    for model in route.analysis.MULTIMODAL + route.analysis.IMAGE_ONLY:
        entry = registry[model]
        checkpoint = write(Path(entry["checkpoint_path"]), b"synthetic bytes, not a model")
        entry["checkpoint_sha256"] = checkpoint["sha256"]
    preflight = write(Path("synthetic/preflight.json"), {"synthetic": True})
    authorization = write(Path("synthetic/authorization.yaml"), b"synthetic authorization")
    protocol_ref = write(route.PROTOCOL_RELATIVE, yaml.safe_dump({"model_registry": registry,
        "numerical_preflight": {**preflight, "authorization_path": authorization["path"],
                                "authorization_sha256": authorization["sha256"]}}).encode())
    for relative in set(route.IMPLEMENTATION_PATHS) | set(route.AMENDMENT_REQUIRED_IMPLEMENTATIONS):
        write(Path(relative), b"synthetic committed implementation bytes")
    amendment = write(route.AMENDMENT_RELATIVE, yaml.safe_dump({
        "schema_version": "mise.useful-veto.operational-recovery.v1", "mode": "study",
        "status": "COMMISSIONED_READY_FOR_NO_RERUN_STUDY", "operational_only": True, "no_replay": True,
        "source_seeds": list(route.accounting.RESUMED_SOURCES), "output_namespace": str(new),
        "original_protocol": protocol_ref,
        "implementation_sha256": {relative: route._sha(root / relative) for relative in route.AMENDMENT_REQUIRED_IMPLEMENTATIONS}}).encode())
    files = {ref["path"]: ref["sha256"] for ref in (interruption, resumed, study, blind, annotations)}
    seal = write(new / "physical_collection_seal.json", {"status": "sealed_before_model_inference",
        "protocol_sha256": protocol_ref["sha256"], "source_clusters": 50, "assigned_state_slots": 200,
        "model_inference_calls": 0, "files": files, "study": study, "blind_manifest": blind, "amendment": amendment})
    write(new / "observability_seal.json", {"status": "sealed_before_model_inference", "annotations": annotations,
        "physical_collection_seal_sha256": seal["sha256"], "protocol_sha256": protocol_ref["sha256"], "annotation_count": 0})
    return root / route.PROTOCOL_RELATIVE


def synthetic_gate(root, protocol):
    # Explicit fixture-only replacement; production accepts no hash override.
    with patch.object(route, "PROTOCOL_SHA", route._sha(protocol)):
        return route.verify_recovered_inputs(root, protocol)


class PureProjectionAndRoutingTests(unittest.TestCase):
    def test_normalizer_preserves_assigned_sources_without_truth_recoding(self):
        data = recovered_fixture()
        design, records, audit = route.normalize_recovered_records(*data[:4], expected_sources=data[4])
        self.assertEqual(len(design.source_seeds), 4)
        self.assertEqual(len(records), 13)
        self.assertEqual(audit["technical_missing_slots_not_physically_normalized"], 3)
        self.assertEqual(audit["recovery_assigned_population"]["assigned_state_slots"], 16)
        self.assertTrue(all(row["ground_truth"] not in {"indeterminate", route.accounting.TECHNICAL_MISSING} for row in records))

    def test_gate_failure_precedes_any_original_module_import(self):
        with patch.object(route, "verify_recovered_inputs", side_effect=RuntimeError("synthetic seal failure")), \
             patch.object(route.importlib, "import_module") as imported:
            with self.assertRaisesRegex(RuntimeError, "seal failure"):
                route.infer_recovered(acknowledged=True)
            imported.assert_not_called()

    def test_missing_acknowledgment_precedes_input_reads(self):
        with patch.object(route, "verify_recovered_inputs") as gate:
            with self.assertRaises(PermissionError):
                route.infer_recovered()
            gate.assert_not_called()

    def test_only_three_operational_globals_change_and_restore(self):
        for fail in (False, True):
            inputs = SimpleNamespace(namespace=Path("synthetic/new"), protocol=Path("synthetic/protocol.yaml"))
            module = SimpleNamespace(NAMESPACE="old", verify_physical_seal=object(), normalize_records=object(),
                                     model_registry=object(), numerical_gate=object())
            original_values = vars(module).copy()
            def unchanged_loop(protocol, acknowledged):
                self.assertEqual(module.NAMESPACE, inputs.namespace)
                self.assertIs(module.normalize_records, route.normalize_recovered_records)
                self.assertIs(module.model_registry, original_values["model_registry"])
                self.assertIs(module.numerical_gate, original_values["numerical_gate"])
                self.assertEqual(protocol, inputs.protocol)
                self.assertTrue(acknowledged)
                if fail:
                    raise RuntimeError("synthetic loop interruption")
                return "called unchanged loop once"
            module.infer = unchanged_loop
            with self.subTest(fail=fail), patch.object(route, "verify_recovered_inputs", return_value=inputs), \
                 patch.object(route.importlib, "import_module", return_value=module) as imported:
                if fail:
                    with self.assertRaisesRegex(RuntimeError, "loop interruption"):
                        route.infer_recovered(acknowledged=True)
                else:
                    self.assertEqual(route.infer_recovered(acknowledged=True), "called unchanged loop once")
                imported.assert_called_once_with("infer_useful_veto_study")
            self.assertEqual({key: vars(module)[key] for key in original_values}, original_values)


class SyntheticSealTests(unittest.TestCase):
    def test_fixed_original_protocol_hash_cannot_follow_changed_protocol(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protocol = synthetic_sealed_tree(root)
            with self.assertRaisesRegex(RuntimeError, "Original frozen scientific protocol"):
                route.verify_recovered_inputs(root, protocol)

    def test_amendment_code_binding_cannot_be_replaced_by_current_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protocol = synthetic_sealed_tree(root)
            (root / "scripts/infer_useful_veto_recovered_study.py").write_text("changed after operational freeze")
            with self.assertRaisesRegex(RuntimeError, "Sealed artifact changed"):
                synthetic_gate(root, protocol)

    def test_physical_seal_must_bind_exact_final_amendment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protocol = synthetic_sealed_tree(root)
            seal_path = root / route.RECOVERY_RELATIVE / "physical_collection_seal.json"
            seal = json.loads(seal_path.read_text())
            seal["amendment"]["sha256"] = "0"*64
            seal_path.write_text(json.dumps(seal))
            with self.assertRaisesRegex(RuntimeError, "seal/amendment"):
                synthetic_gate(root, protocol)

    def test_local_diagnostic_exception_requires_exact_independent_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            relative = str(route.RECOVERY_RELATIVE / "physical_states/source_11025/source_boundary_3.snapshot.pkl.gz")
            path = root / relative
            path.parent.mkdir(parents=True)
            payload = b"synthetic opaque bytes, never deserialized"
            path.write_bytes(payload)
            entry = {"path": relative, "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}
            metadata_path = root / (relative.removesuffix(".pkl.gz") + ".json")
            metadata = {**entry, "purpose": "diagnostic_provenance_only", "replay_authorized": False,
                        "payload_git_archival": False, "durable_before_branches": True}
            metadata_path.write_text(json.dumps(metadata))
            seal = {"files": {relative: entry["sha256"], str(metadata_path.relative_to(root)): route._sha(metadata_path)},
                    "local_only_diagnostic_payloads": [entry]}
            self.assertEqual(route._local_diagnostic_payloads(root, seal), {relative})
            for key, value in (("replay_authorized", True), ("durable_before_branches", False),
                               ("payload_git_archival", True), ("bytes", 999)):
                changed = copy.deepcopy(metadata)
                changed[key] = value
                metadata_path.write_text(json.dumps(changed))
                seal["files"][str(metadata_path.relative_to(root))] = route._sha(metadata_path)
                with self.subTest(key=key), self.assertRaisesRegex(RuntimeError, "Diagnostic metadata"):
                    route._local_diagnostic_payloads(root, seal)

    def test_local_diagnostic_cannot_cover_commissioning_or_arbitrary_files(self):
        for relative in (str(route.RECOVERY_RELATIVE / "physical_states/source_99101/source_boundary_3.snapshot.pkl.gz"),
                         str(route.RECOVERY_RELATIVE / "physical_states/source_11025/state.json"),
                         str(route.ORIGINAL_RELATIVE / "physical_states/source_11024/source_boundary_3.snapshot.pkl.gz")):
            entry = {"path": relative, "sha256": "1"*64, "bytes": 1}
            with self.subTest(relative=relative), self.assertRaises(RuntimeError):
                route._local_diagnostic_payloads(Path("/synthetic"), {"files": {relative: entry["sha256"]},
                    "local_only_diagnostic_payloads": [entry]})
        with self.assertRaisesRegex(RuntimeError, "exact prospective"):
            route._local_diagnostic_payloads(Path("/synthetic"), {"files": {
                "untracked.snapshot.pkl.gz": "1"*64}})

    def test_complete_synthetic_gate_without_git_or_model_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protocol = synthetic_sealed_tree(root)
            with patch.object(route, "_verify_committed_and_pushed", return_value="a"*40) as committed:
                inputs = synthetic_gate(root, protocol)
            self.assertEqual(inputs.verified_commit, "a"*40)
            self.assertEqual(len(inputs.study["records"]), 200)
            committed.assert_called_once()
            refs = committed.call_args.args[1]
            self.assertIn(str(route.RECOVERY_RELATIVE / "physical_collection_seal.json"), refs)
            self.assertIn("scripts/infer_useful_veto_recovered_study.py", refs)
            self.assertIn(str(route.AMENDMENT_RELATIVE), refs)

    def test_existing_inference_or_canonical_output_blocks_before_module_import(self):
        for relative in (route.RECOVERY_RELATIVE / "inference/plan.json", route.ORIGINAL_RELATIVE / "inference/plan.json",
                         Path("artifacts/research/useful_veto_study.json")):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                protocol = synthetic_sealed_tree(root)
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("synthetic existing evidence")
                with self.assertRaises(FileExistsError):
                    synthetic_gate(root, protocol)

    def test_tampered_or_extra_physical_artifact_blocks(self):
        for extra in (False, True):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                protocol = synthetic_sealed_tree(root)
                path = root / route.ORIGINAL_RELATIVE / "physical_states" / ("unexpected.json" if extra else "interruption.json")
                path.write_text("changed bytes")
                with self.assertRaisesRegex(RuntimeError, "file set|artifact changed"):
                    synthetic_gate(root, protocol)

    def test_checkpoint_bytes_checked_before_original_inference_import(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protocol = synthetic_sealed_tree(root)
            (root / "synthetic/vla_42.pt").write_text("changed")
            with self.assertRaisesRegex(RuntimeError, "artifact changed"):
                synthetic_gate(root, protocol)

    def test_uncommitted_files_or_remote_mismatch_block(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "synthetic.json"
            path.write_bytes(b"synthetic")
            refs = {"synthetic.json": hashlib.sha256(b"synthetic").hexdigest()}
            git_oid = hashlib.sha1(b"blob 9\0synthetic").hexdigest()
            def fake_git(_root, *args):
                if args[:2] == ("rev-parse", "HEAD"):
                    return ("a"*40 + "\n").encode()
                if args[0] == "ls-tree":
                    return f"100644 blob {git_oid}\tsynthetic.json\0".encode()
                return ("b"*40 + "\trefs/heads/main\n").encode()
            with patch.object(route, "_git", side_effect=fake_git):
                with self.assertRaisesRegex(RuntimeError, "live private"):
                    route._verify_committed_and_pushed(root, refs)
            with patch.object(route, "_git", side_effect=[("a"*40).encode(), b""]):
                with self.assertRaisesRegex(RuntimeError, "must be committed"):
                    route._verify_committed_and_pushed(root, refs)


if __name__ == "__main__":
    unittest.main()
