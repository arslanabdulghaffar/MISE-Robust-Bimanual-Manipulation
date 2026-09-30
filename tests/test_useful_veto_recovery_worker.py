"""Pure synthetic worker tests: no simulator, model, dataset or study evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import useful_veto_recovery_common as common
import useful_veto_recovery_worker as worker


class SyntheticSession:
    def __init__(self, seed, *, boundary=None, source=True, unreached=None, fail_continuation=False):
        self.seed, self.paused_boundary, self.is_source = seed, boundary, source
        self.unreached, self.fail_continuation = unreached, fail_continuation
        self.pause_targets = {3, 5}
        self.controller = SimpleNamespace(done=False, failed_reason=None)
        self.trace, self.boundaries = [], []
        self.calls, self.control_steps, self.closed = 0, (10 if boundary == 3 else 20 if boundary == 5 else 0), False

    def run(self):
        self.calls += 1
        if not self.is_source:
            if self.fail_continuation:
                raise OSError("synthetic operational continuation failure")
            self.controller.done = True
            self.trace.append({"synthetic": "continuation"})
            return "terminal"
        boundary = (3, 5)[self.calls - 1] if self.calls <= 2 else None
        if boundary is None or boundary == self.unreached:
            self.controller.done = True
            self.trace.append({"synthetic": "source terminal"})
            return "terminal"
        self.paused_boundary = boundary
        self.control_steps = 10 if boundary == 3 else 20
        self.trace.append({"synthetic": "source pause", "boundary": boundary})
        return "paused"

    def outcome(self):
        return {"done": self.controller.done, "failure": None, "independent_success": True,
                "success": self.controller.done, "completed_steps": [1, 2], "recovery_attempts": 0,
                "time": 1.0, "control_steps": self.control_steps, "evaluation": {"synthetic": True}}

    def close(self):
        self.closed = True


class RecoveryWorkerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.namespace = self.root / "artifacts/research/reviewer_useful_veto_recovery_v1"
        for target, key, value in ((worker, "ROOT", self.root), (worker, "NAMESPACE", self.namespace),
                                   (common, "ROOT", self.root), (common, "NAMESPACE", self.namespace)):
            patch = mock.patch.object(target, key, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.seed, self.mode = 99101, "commissioning"
        self.directory = worker.source_directory(self.mode, self.seed)
        self.directory.mkdir(parents=True)
        common.atomic_write(self.directory / "claim.json", {"seed": self.seed, "mode": self.mode})
        self.guard = {"provenance": {"synthetic": True}, "study_authorization": "mock-authority"}
        self.args = SimpleNamespace(mode=self.mode, seed=self.seed, amendment=self.root / "amendment.yaml",
            protocol=self.root / "protocol.yaml", acknowledge_authorized_recovery=True)
        self.sessions, self.restores, self.interventions, self.events = [], [], [], []
        self.unreached = None
        self.fail_continuation = False
        self.mismatch_restore = False
        self.close_failure = False
        self.science = self.make_science()
        self.guard_patch = mock.patch.object(common, "authorize_worker", return_value=self.guard)
        self.authorize = self.guard_patch.start()
        self.addCleanup(self.guard_patch.stop)
        self.native_patch = mock.patch.object(common, "native_verify", side_effect=self.verify_fake_image)
        self.native_patch.start()
        self.addCleanup(self.native_patch.stop)

    def verify_fake_image(self, image):
        self.assertEqual(image["dimensions"], [256, 256])
        self.assertEqual(common.sha256(self.root / image["path"]), image["sha256"])

    def make_science(self):
        def state(session):
            boundary = session.paused_boundary
            return {"active_step": boundary, "completed_steps": list(range(1, boundary)),
                    "control_step": session.control_steps, "recovery_attempts": 0}
        def create(seed):
            self.assertTrue((self.directory / "worker_started.json").is_file())
            session = SyntheticSession(seed, unreached=self.unreached)
            self.sessions.append(session)
            return session
        def serialize(session):
            return common.json_bytes({"seed": session.seed, "boundary": session.paused_boundary})
        def restore(payload, expected):
            self.assertEqual(hashlib.sha256(payload).hexdigest(), expected)
            saved = json.loads(payload)
            boundary = saved["boundary"]
            snapshot = self.directory / f"source_boundary_{boundary}.snapshot.pkl.gz"
            self.assertEqual(snapshot.read_bytes(), payload)  # Durable before first branch restore.
            metadata = json.loads((self.directory / f"source_boundary_{boundary}.snapshot.json").read_text())
            self.assertFalse(metadata["replay_authorized"])
            session = SyntheticSession(saved["seed"], boundary=boundary, source=False,
                                       fail_continuation=self.fail_continuation)
            if self.mismatch_restore:
                session.control_steps += 1
            self.sessions.append(session)
            self.restores.append((boundary, expected))
            return session
        def intervene(session, boundary, **kwargs):
            self.assertFalse(session.pause_targets)
            self.interventions.append((boundary, kwargs))
            session.control_steps += kwargs["force_ticks"] + kwargs["settle_ticks"]
            return {"synthetic": True, "boundary": boundary, "before": {"status": "valid"},
                "after": {"status": "valid"}, **kwargs}
        def check(generation, boundary, assignment):
            self.assertEqual(generation["boundary"], boundary)
            self.assertEqual(generation["disturbed"], assignment == "physical_disturbance")
        def save_image(path, session):
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = f"synthetic, not a PNG: {session.seed}/{session.paused_boundary}/{session.control_steps}".encode()
            with path.open("xb") as handle:
                handle.write(raw)
            return {"path": common.relative(path), "sha256": hashlib.sha256(raw).hexdigest(),
                "pixel_sha256": hashlib.sha256(b"synthetic pixels").hexdigest(), "dimensions": [256, 256]}
        def close(session, label, original_error=None):
            if session is not None:
                session.close()
                if self.close_failure and label == "clone":
                    raise RuntimeError("synthetic cleanup integrity error")
        def missing(seed, boundary, assignment, status, reason, **extra):
            return {"seed": seed, "boundary": boundary, "assignment": assignment,
                    "generation_status": status, "reason": reason,
                    "generation": {"after": {"status": status, "reason": reason}}, **extra}
        return SimpleNamespace(create=mock.Mock(side_effect=create), restore=mock.Mock(side_effect=restore),
            environment={"synthetic": True}, serialize=mock.Mock(side_effect=serialize),
            digest=lambda value: hashlib.sha256(value).hexdigest(), json_bytes=common.json_bytes,
            state_record=state, prerequisite_state=lambda session, boundary: {"synthetic": True, "status": "valid"},
            intervene=mock.Mock(side_effect=intervene), save_native_rgb=mock.Mock(side_effect=save_image),
            check_intervention=check, close_session=close,
            legal_state=lambda value, boundary: {"eligible_phase": boundary, "latest_completed_phase": boundary-1, "legal_set": [boundary-1, boundary]},
            missing_row=missing,
            opaque_id=lambda seed, boundary, assignment: hashlib.sha256(f"synthetic/{seed}/{boundary}/{assignment}".encode()).hexdigest()[:20])

    def run_worker(self):
        return worker.run_worker(self.args, common=common, science_loader=lambda mode, guard: self.science)

    def test_import_has_no_native_dependencies(self):
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None, "useful_veto_harness": None}):
            spec = importlib.util.spec_from_file_location("pure_recovery_worker", ROOT / "scripts/useful_veto_recovery_worker.py")
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_native_loader_dispatches_only_frozen_constructors_and_checks_environment(self):
        frozen = SimpleNamespace(mujoco=SimpleNamespace(__version__="synthetic-engine"),
            np=SimpleNamespace(__version__="synthetic-array"), Session=mock.Mock(), restore=mock.Mock())
        for name in ("serialize", "digest", "json_bytes", "state_record", "prerequisite_state", "intervene", "save_native_rgb"):
            setattr(frozen, name, mock.Mock())
        study = SimpleNamespace(StudySession=mock.Mock(), restore_study=mock.Mock())
        collector = SimpleNamespace(**{name: mock.Mock() for name in
            ("check_intervention", "close_session", "legal_state", "missing_row", "opaque_id")})
        environment = {"python": worker.platform.python_version(), "mujoco": "synthetic-engine",
            "numpy": "synthetic-array", "render_backend": worker.os.environ.get("MUJOCO_GL")}
        modules = {"useful_veto_harness": frozen, "useful_veto_study_harness": study,
                   "collect_useful_veto_study": collector, "mujoco": None, "torch": None}
        with mock.patch.dict(sys.modules, modules), mock.patch.object(Path, "read_text", return_value=json.dumps({"environment": environment})):
            reserved = worker.load_science("commissioning", self.guard)
            reserved.create(99101)
            frozen.Session.assert_called_once_with(99101, pause_targets=(3, 5))
            self.assertIs(reserved.restore, frozen.restore)
            resumed = worker.load_science("study", self.guard)
            resumed.create(11025)
            resumed.restore(b"synthetic", "hash")
            study.StudySession.assert_called_once_with(11025, authorization="mock-authority", pause_targets=(3, 5))
            study.restore_study.assert_called_once_with(b"synthetic", "hash", authorization="mock-authority")
        with mock.patch.dict(sys.modules, modules), mock.patch.object(Path, "read_text", return_value='{"environment": {}}'):
            with self.assertRaisesRegex(ValueError, "software/render backend"):
                worker.load_science("commissioning", self.guard)

    def test_forbidden_or_previously_started_study_seeds_rejected_before_guard(self):
        for mode, seed in (("study", 11024), ("study", 11001), ("study", 11051), ("commissioning", 11025), ("study", True)):
            self.args.mode, self.args.seed = mode, seed
            with self.subTest(mode=mode, seed=seed), self.assertRaises(PermissionError):
                self.run_worker()
        self.authorize.assert_not_called()

    def test_guard_failure_precedes_native_import_and_artifact_write(self):
        self.authorize.side_effect = PermissionError("synthetic guard denied")
        loader = mock.Mock()
        with self.assertRaisesRegex(PermissionError, "guard denied"):
            worker.run_worker(self.args, common=common, science_loader=loader)
        loader.assert_not_called()
        self.assertEqual({p.name for p in self.directory.iterdir()}, {"claim.json"})

    def test_parent_claim_and_start_are_exclusive(self):
        self.args.seed = 99102
        with self.assertRaises(PermissionError):
            self.run_worker()
        self.args.seed = self.seed
        common.atomic_write(self.directory / "worker_started.json", {"preserve": True})
        original = (self.directory / "worker_started.json").read_bytes()
        with self.assertRaises(RuntimeError):
            self.run_worker()
        self.science.create.assert_not_called()
        self.assertEqual((self.directory / "worker_started.json").read_bytes(), original)

    def test_one_source_four_branches_durable_diagnostics_and_parent_only_completion(self):
        self.assertEqual(self.run_worker(), 0)
        self.assertEqual(self.science.create.call_count, 1)
        self.assertEqual(self.science.serialize.call_count, 2)
        self.assertEqual(self.science.restore.call_count, 4)
        self.assertEqual(len(self.sessions), 5)
        self.assertTrue(all(session.closed for session in self.sessions))
        self.assertEqual(self.sessions[0].calls, 3)
        self.assertEqual([session.calls for session in self.sessions[1:]], [1, 1, 1, 1])
        self.assertEqual(self.interventions, [(boundary, {"disturbed": disturbed, "drawer_force": -1.0,
            "force_ticks": 30 if boundary == 3 else 6, "settle_ticks": 15 if boundary == 3 else 9})
            for boundary in (3, 5) for disturbed in (False, True)])
        candidate = common.candidate_verify(self.directory, self.seed)
        self.assertEqual(candidate["assigned_state_slots"], 4)
        self.assertEqual(len(candidate["records"]), 4)
        self.assertEqual(len(candidate["blinded_records"]), 6)
        self.assertEqual(candidate["model_inference_calls"], 0)
        self.assertIn(common.relative(self.directory / "claim.json"), candidate["files"])
        self.assertNotIn(common.relative(self.directory / "candidate_manifest.json"), candidate["files"])
        self.assertFalse((self.directory / "completion.json").exists())
        self.assertFalse(any(p.name.startswith(".") for p in self.directory.rglob("*")))
        source = json.loads((self.directory / f"source_{self.seed}.json").read_text())
        self.assertEqual(source["trace_length"], 3)
        self.assertEqual(source["boundaries_sha256"], hashlib.sha256(common.json_bytes(source["authorization_boundaries"])).hexdigest())
        for boundary in (3, 5):
            metadata = json.loads((self.directory / f"source_boundary_{boundary}.snapshot.json").read_text())
            self.assertFalse(metadata["payload_git_archival"])
            self.assertFalse(metadata["replay_authorized"])
            self.assertEqual(common.sha256(self.root / metadata["path"]), metadata["sha256"])
        telemetry = json.loads((self.directory / "worker_telemetry.json").read_text())
        self.assertEqual(telemetry["status"], "normal_worker_finalization")
        self.assertGreater(telemetry["worker_pid"], 0)
        self.assertGreater(telemetry["peak_rss_bytes"], 0)

    def test_state_published_before_continuation_and_existing_outputs_never_overwritten(self):
        original = self.science.restore.side_effect
        def observed_restore(payload, digest):
            session = original(payload, digest)
            normal_run = session.run
            def check_before_run():
                count = len(list(self.directory.glob("*_state.json")))
                completed = len(list(self.directory.glob("*_continuation.json")))
                self.assertEqual(count, completed + 1)
                return normal_run()
            session.run = check_before_run
            return session
        self.science.restore.side_effect = observed_restore
        self.run_worker()
        hashes = {p: common.sha256(p) for p in self.directory.rglob("*") if p.is_file()}
        with self.assertRaises(RuntimeError):
            self.run_worker()
        self.assertEqual(hashes, {p: common.sha256(p) for p in self.directory.rglob("*") if p.is_file()})
        self.assertEqual(self.science.create.call_count, 1)

    def test_first_boundary_unreached_still_accounts_four_slots_without_branching(self):
        self.unreached = 3
        self.run_worker()
        candidate = common.candidate_verify(self.directory, self.seed)
        self.assertEqual(len(candidate["records"]), 4)
        self.assertTrue(all(row["generation_status"] == "boundary_unreached" for row in candidate["records"]))
        self.assertEqual(candidate["blinded_records"], [])
        self.science.serialize.assert_not_called()
        self.science.restore.assert_not_called()

    def test_second_boundary_unreached_retains_two_generated_two_unreached(self):
        self.unreached = 5
        self.run_worker()
        candidate = common.candidate_verify(self.directory, self.seed)
        self.assertEqual([r["generation_status"] for r in candidate["records"]], ["generated", "generated", "boundary_unreached", "boundary_unreached"])
        self.assertEqual(len(candidate["blinded_records"]), 3)
        self.assertEqual(self.science.restore.call_count, 2)

    def test_continuation_exception_preserves_state_no_imputation_no_candidate_or_retry(self):
        self.fail_continuation = True
        with self.assertRaises(OSError):
            self.run_worker()
        self.assertEqual(len(list(self.directory.glob("*_state.json"))), 1)
        self.assertEqual(len(list(self.directory.glob("*_continuation.json"))), 0)
        self.assertFalse((self.directory / "candidate_manifest.json").exists())
        failure = json.loads((self.directory / "worker_failure.json").read_text())
        self.assertEqual(failure["failure_kind"], "technical_worker_failure")
        self.assertEqual(self.science.restore.call_count, 1)
        self.assertTrue(all(session.closed for session in self.sessions))
        state = json.loads(next(self.directory.glob("*_state.json")).read_text())
        self.assertEqual(state["generation_status"], "generated")
        self.assertNotIn("schedule_only_continuation", state)

    def test_restore_or_cleanup_integrity_failure_is_global_stop_kind(self):
        self.mismatch_restore = True
        with self.assertRaisesRegex(RuntimeError, "Immediate restored state"):
            self.run_worker()
        self.assertEqual(json.loads((self.directory / "worker_failure.json").read_text())["failure_kind"], "harness_integrity_failure")
        self.assertFalse((self.directory / "candidate_manifest.json").exists())
        self.assertTrue(all(session.closed for session in self.sessions))

    def test_configuration_failure_after_guard_is_recorded_before_any_constructor(self):
        with self.assertRaisesRegex(ValueError, "backend"):
            worker.run_worker(self.args, common=common, science_loader=mock.Mock(side_effect=ValueError("wrong backend")))
        self.science.create.assert_not_called()
        self.assertEqual(json.loads((self.directory / "worker_failure.json").read_text())["failure_kind"], "harness_integrity_failure")

    def test_cleanup_failure_closes_source_and_prevents_complete_candidate(self):
        self.close_failure = True
        with self.assertRaisesRegex(RuntimeError, "cleanup integrity"):
            self.run_worker()
        self.assertTrue(all(session.closed for session in self.sessions))
        self.assertEqual(len(list(self.directory.glob("*_state.json"))), 1)
        self.assertEqual(len(list(self.directory.glob("*_continuation.json"))), 1)
        self.assertFalse((self.directory / "candidate_manifest.json").exists())
        self.assertEqual(json.loads((self.directory / "worker_failure.json").read_text())["failure_kind"], "harness_integrity_failure")


if __name__ == "__main__":
    unittest.main()
