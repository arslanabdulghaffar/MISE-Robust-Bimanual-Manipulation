"""Mocked I/O-runner tests; no real evidence files, Git, simulation or inference."""

from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import finish_useful_veto_recovery_analysis as runner


def digest(payload):
    return hashlib.sha256(payload.encode()).hexdigest()


def mocked_run(*, existing=None, bad_hash=None, remote_mismatch=False, bad_commit=False, analyze_error=False):
    """Patch every I/O boundary; the /synthetic tree does not exist on disk."""
    import yaml
    root = Path("/synthetic/repository")
    namespace = root / "artifacts/research/reviewer_useful_veto_recovery_v1"
    protocol = root / "eval/research/useful_veto_protocol_final.yaml"
    amendment = root / "eval/research/useful_veto_execution_recovery_amendment_v1.yaml"
    texts = {}
    def json_doc(path, document):
        texts[path] = json.dumps(document, sort_keys=True)
        return {"path": str(path.relative_to(root)), "sha256": digest(texts[path])}
    def ref(path):
        return {"path": str(path.relative_to(root)), "sha256": digest(texts[path])}
    registry = {"synthetic_registry": "no model payload"}
    texts[protocol] = yaml.safe_dump({"source_sha256": {"synthetic_source.py": "a"*64},
        "asset_sha256": {"synthetic_asset.stl": "b"*64}, "model_registry": registry})
    texts[amendment] = yaml.safe_dump({"original_protocol": ref(protocol), "operational_only": True,
        "status": "COMMISSIONED_READY_FOR_NO_RERUN_STUDY",
        "no_replay": True, "implementation_sha256": {"synthetic_wrapper.py": "c"*64}})
    annotation = json_doc(namespace / "observability.json", {"records": []})
    combined = json_doc(namespace / "combined_manifest.json", {"records": []})
    seal_path = namespace / "physical_collection_seal.json"
    seal_ref = json_doc(seal_path, {"status": "sealed_before_model_inference",
        "protocol_sha256": digest(texts[protocol]), "amendment": ref(amendment),
        "model_inference_calls": 0, "assigned_state_slots": 200, "source_clusters": 50,
        "study": combined, "files": {annotation["path"]: annotation["sha256"], combined["path"]: combined["sha256"]}})
    observation = json_doc(namespace / "observability_seal.json", {"status": "sealed_before_model_inference",
        "physical_collection_seal_sha256": seal_ref["sha256"], "protocol_sha256": digest(texts[protocol]),
        "annotations": annotation, "annotation_count": 0})
    study_ref = json_doc(root / "artifacts/research/useful_veto_study.json", {"records": [],
        "physical_collection_seal_sha256": seal_ref["sha256"], "observability_seal_sha256": observation["sha256"]})
    predictions_ref = json_doc(namespace / "inference/predictions.json", {"records": {},
        "physical_seal_sha256": seal_ref["sha256"], "observability_seal_sha256": observation["sha256"]})
    manifest = {"input_artifacts": {"study": study_ref, "observability": annotation, "predictions": predictions_ref},
                "protocol": ref(protocol), "models": registry}
    json_doc(namespace / "analysis_input_manifest.json", manifest)
    json_doc(namespace / "inference/plan.json", {"freeze_commit": "d"*40,
        "private_research_main_verified_before_inference": "d"*40,
        "physical_collection_seal_sha256": seal_ref["sha256"], "observability_seal_sha256": observation["sha256"]})
    def fake_sha(path):
        path = Path(path)
        if path == bad_hash:
            return "0"*64
        return digest(texts[path]) if path in texts else "e"*64
    def fake_git(*args):
        if args == ("rev-parse", "HEAD"):
            return "d"*40
        if args[0] == "ls-remote":
            return ("f" if remote_mismatch else "d")*40 + "\trefs/heads/main"
        raise AssertionError(f"Unexpected Git call {args}")
    def fake_blob(args, **kwargs):
        if bad_commit:
            return b"wrong committed artifact"
        relative = args[-1].split(":", 1)[1]
        return texts[root / relative].encode()
    stack = ExitStack()
    for name, value in (("ROOT", root), ("NAMESPACE", namespace), ("PROTOCOL", protocol), ("PROTOCOL_SHA", digest(texts[protocol]))):
        stack.enter_context(patch.object(runner, name, value))
    stack.enter_context(patch.object(runner, "sha256", side_effect=fake_sha))
    bindings = stack.enter_context(patch.object(runner, "verify_bindings"))
    stack.enter_context(patch.object(runner, "repository_path", side_effect=lambda value: root / value))
    stack.enter_context(patch.object(runner, "relative", side_effect=lambda value: str(Path(value).relative_to(root))))
    stack.enter_context(patch.object(Path, "read_text", autospec=True, side_effect=lambda path, *a, **k: texts[path]))
    stack.enter_context(patch.object(Path, "exists", autospec=True, side_effect=lambda path: path == existing))
    stack.enter_context(patch.object(runner, "git", side_effect=fake_git))
    stack.enter_context(patch.object(runner.subprocess, "check_output", side_effect=fake_blob))
    stack.enter_context(patch("builtins.print"))
    writes = stack.enter_context(patch.object(runner, "atomic_write"))
    result = [{"multimodal_primary": {"primary_paired_difference_vs_control": None}},
              {"status": "blocked_missing_state_records"}, {}]
    analyze = stack.enter_context(patch.object(runner, "analyze_recovered",
        side_effect=RuntimeError("synthetic analysis failure") if analyze_error else None, return_value=result))
    return stack, root, namespace, texts, manifest, analyze, writes, bindings


class FinishRunnerTests(unittest.TestCase):
    def test_acknowledgment_false_never_reads_hashes_or_analyzes(self):
        with patch.object(runner, "sha256") as hashed, patch.object(runner, "analyze_recovered") as analyzed:
            with self.assertRaisesRegex(RuntimeError, "acknowledgment"):
                runner.finish(False)
            hashed.assert_not_called()
            analyzed.assert_not_called()

    def test_delegates_unchanged_inputs_and_only_new_output_paths(self):
        context = mocked_run()
        with context[0]:
            runner.finish(True)
            context[5].assert_called_once()
            self.assertEqual(context[5].call_args.args[3], context[4])
            paths = [call.args[0] for call in context[6].call_args_list]
            self.assertEqual(paths, [context[2] / "analysis_plan.json",
                context[1] / "artifacts/research/useful_veto_analysis.json",
                context[1] / "artifacts/research/useful_veto_uncertainty.json",
                context[2] / "publication_data.json"])
            self.assertEqual(context[6].call_args_list[2].args[1]["status"], "blocked_missing_state_records")
            self.assertGreaterEqual(context[7].call_count, 4)

    def test_existing_output_prevents_any_analysis_or_write(self):
        context = mocked_run(existing=Path("/synthetic/repository/artifacts/research/useful_veto_analysis.json"))
        with context[0], self.assertRaisesRegex(RuntimeError, "no overwrite"):
            runner.finish(True)
        context[5].assert_not_called()
        context[6].assert_not_called()

    def test_changed_prediction_input_prevents_analysis(self):
        context = mocked_run(bad_hash=Path("/synthetic/repository/artifacts/research/reviewer_useful_veto_recovery_v1/inference/predictions.json"))
        with context[0], self.assertRaisesRegex(RuntimeError, "input changed"):
            runner.finish(True)
        context[5].assert_not_called()
        context[6].assert_not_called()

    def test_unpushed_head_or_uncommitted_seal_prevents_analysis(self):
        for option in ("remote_mismatch", "bad_commit"):
            context = mocked_run(**{option: True})
            with self.subTest(option=option), context[0], self.assertRaises(RuntimeError):
                runner.finish(True)
            context[5].assert_not_called()
            context[6].assert_not_called()

    def test_partial_inference_prevents_analysis(self):
        context = mocked_run(existing=Path("/synthetic/repository/artifacts/research/reviewer_useful_veto_recovery_v1/inference/inference_failure.json"))
        with context[0], self.assertRaisesRegex(RuntimeError, "Partial inference"):
            runner.finish(True)
        context[5].assert_not_called()
        context[6].assert_not_called()

    def test_analysis_failure_keeps_only_prospective_plan_no_fake_results(self):
        context = mocked_run(analyze_error=True)
        with context[0], self.assertRaisesRegex(RuntimeError, "synthetic analysis failure"):
            runner.finish(True)
        self.assertEqual(context[6].call_count, 1)
        self.assertEqual(context[6].call_args.args[0], context[2] / "analysis_plan.json")

    def test_new_manifest_cannot_authorize_changed_physical_study_rows(self):
        context = mocked_run()
        study_path = context[1] / "artifacts/research/useful_veto_study.json"
        study = json.loads(context[3][study_path])
        study["records"] = [{"synthetic": "changed after physical seal"}]
        context[3][study_path] = json.dumps(study, sort_keys=True)
        context[4]["input_artifacts"]["study"]["sha256"] = digest(context[3][study_path])
        context[3][context[2] / "analysis_input_manifest.json"] = json.dumps(context[4], sort_keys=True)
        with context[0], self.assertRaisesRegex(RuntimeError, "physical|enriched|study|sealed"):
            runner.finish(True)
        context[5].assert_not_called()
        context[6].assert_not_called()


if __name__ == "__main__":
    unittest.main()
