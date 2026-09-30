"""Pure/mocked authorization and adapter checks; no native engine is imported."""
import dataclasses
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load_adapter():
    fake = types.ModuleType("useful_veto_harness")
    class Session:
        def __init__(self, *args, **kwargs):
            raise AssertionError("Commissioning constructor must not run")
        def authorize(self, step):
            return step.id
        def run(self, budget=7500):
            raise AssertionError("No episode execution in contract tests")
        def outcome(self):
            raise AssertionError("No physical outcome in contract tests")
        def close(self):
            self.env.close()
    fake.Session, fake.BOUNDARIES = Session, (3, 5)
    fake.COMMISSIONING_SEEDS = tuple(range(99101, 99111))
    fake.SCENE = ROOT / "assets/generated/mise_full_task.xml"
    fake.digest = lambda raw: hashlib.sha256(raw).hexdigest()
    fake.mujoco = types.SimpleNamespace(__version__="fixture-engine", mj_forward=mock.Mock())
    fake.random = types.SimpleNamespace(setstate=mock.Mock())
    fake.np = types.SimpleNamespace(random=types.SimpleNamespace(set_state=mock.Mock()))
    fake._StateUnpickler = mock.Mock()
    spec = importlib.util.spec_from_file_location("study_harness_contract_fixture", ROOT / "scripts/useful_veto_study_harness.py")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"useful_veto_harness": fake, spec.name: module,
                                      "mujoco": None, "torch": None, "torchvision": None}):
        spec.loader.exec_module(module)
    return module, fake


study, frozen = load_adapter()


class StudyHarnessContracts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch = mock.patch.object(study, "ROOT", self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.source = self.root / "source.py"
        self.source.write_bytes(b"frozen fixture source\n")
        self.module = "vendor/SO-ARM100"
        self.module_commit = "c" * 40
        self.asset_relative = self.module + "/meshes/fixture.stl"
        self.asset = self.root / self.asset_relative
        self.asset.parent.mkdir(parents=True)
        self.asset.write_bytes(b"frozen fixture mesh, not a physical asset\n")
        self.path = self.root / "protocol.yaml"
        self.document = {"schema_version": "mise.research.useful-veto.v1",
                         "status": "FROZEN_READY_FOR_EXECUTION", "execution_authorized": True,
                         "source_seeds": list(range(11001, 11051)),
                         "source_sha256": {"source.py": hashlib.sha256(self.source.read_bytes()).hexdigest()},
                         "asset_sha256": {self.asset_relative: hashlib.sha256(self.asset.read_bytes()).hexdigest()},
                         "submodules": {self.module: {"commit": self.module_commit}}}
        self.head = "a" * 40
        self.save_protocol()
        frozen._StateUnpickler.reset_mock()
        frozen.random.setstate.reset_mock()
        frozen.np.random.set_state.reset_mock()
        frozen.mujoco.mj_forward.reset_mock()

    def save_protocol(self):
        self.raw = json.dumps(self.document, sort_keys=True).encode()
        self.path.write_bytes(self.raw)

    def git(self, *args):
        if args == ("rev-parse", "HEAD"):
            return (self.head + "\n").encode()
        if args == ("show", self.head + ":protocol.yaml"):
            return self.raw
        if args == ("show", self.head + ":source.py"):
            return b"frozen fixture source\n"
        if args == ("ls-tree", "-z", self.head, "--", self.module):
            return f"160000 commit {self.module_commit}\t{self.module}\0".encode()
        if args == ("-C", str(self.root / self.module), "rev-parse", "HEAD"):
            return (self.module_commit + "\n").encode()
        if args == ("-C", str(self.root / self.module), "show", self.module_commit + ":meshes/fixture.stl"):
            return b"frozen fixture mesh, not a physical asset\n"
        if args == ("ls-remote", "--exit-code", "research", "refs/heads/main"):
            return (self.head + "\trefs/heads/main\n").encode()
        raise AssertionError(args)

    def authorization(self):
        with mock.patch.object(study, "_git", side_effect=self.git):
            return study.authorize_study(self.path, acknowledged=True)

    def test_ack_and_nonexecution_protocol_fail_before_git(self):
        with mock.patch.object(study, "_git") as git:
            with self.assertRaises(PermissionError):
                study.authorize_study(self.path)
            self.document["execution_authorized"] = False
            self.save_protocol()
            with self.assertRaises(PermissionError):
                study.authorize_study(self.path, acknowledged=True)
            git.assert_not_called()

    def test_exact_protocol_seed_source_and_schema_contract(self):
        changes = [{"source_seeds": list(range(99101, 99111))},
                   {"source_seeds": list(reversed(range(11001, 11051)))},
                   {"source_seeds": list(range(11001, 11050))},
                   {"source_sha256": {}}, {"source_sha256": {"../escape": "0" * 64}},
                   {"source_sha256": {"source.py": "not-a-sha"}},
                   {"asset_sha256": {}}, {"asset_sha256": {"../escape.stl": "0" * 64}},
                   {"asset_sha256": {self.asset_relative: "not-a-sha"}},
                   {"asset_sha256": {"unregistered/mesh.stl": "0" * 64}},
                   {"submodules": {}}, {"submodules": {self.module: {"commit": "HEAD"}}},
                   {"submodules": {self.module: {"commit": self.module_commit, "extra": True}}},
                   {"schema_version": "other"}]
        original = dict(self.document)
        for change in changes:
            with self.subTest(change=change), mock.patch.object(study, "_git") as git:
                self.document = {**original, **change}
                self.save_protocol()
                with self.assertRaises((ValueError, PermissionError)):
                    study.authorize_study(self.path, acknowledged=True)
                git.assert_not_called()

    def test_local_remote_and_source_commit_checks(self):
        for mode in ("protocol_not_committed", "source_not_committed", "remote_differs", "head_changes"):
            calls = []
            def altered(*args):
                calls.append(args)
                if mode == "protocol_not_committed" and args == ("show", self.head + ":protocol.yaml"):
                    return b"other"
                if mode == "source_not_committed" and args == ("show", self.head + ":source.py"):
                    return b"other"
                if mode == "remote_differs" and args[0] == "ls-remote":
                    return ("b" * 40 + "\trefs/heads/main\n").encode()
                if mode == "head_changes" and args == ("rev-parse", "HEAD") and calls.count(args) > 1:
                    return ("b" * 40 + "\n").encode()
                return self.git(*args)
            with self.subTest(mode=mode), mock.patch.object(study, "_git", side_effect=altered):
                with self.assertRaises(PermissionError):
                    study.authorize_study(self.path, acknowledged=True)
        self.source.write_bytes(b"changed local source")
        with mock.patch.object(study, "_git", side_effect=self.git):
            with self.assertRaises(ValueError):
                study.authorize_study(self.path, acknowledged=True)

    def test_submodule_gitlink_head_and_asset_bytes_are_bound(self):
        for mode in ("gitlink_differs", "not_a_gitlink", "submodule_head_differs", "asset_not_committed"):
            def altered(*args):
                if args == ("ls-tree", "-z", self.head, "--", self.module):
                    if mode == "gitlink_differs":
                        return f"160000 commit {'d' * 40}\t{self.module}\0".encode()
                    if mode == "not_a_gitlink":
                        return f"040000 tree {self.module_commit}\t{self.module}\0".encode()
                if mode == "submodule_head_differs" and args == ("-C", str(self.root / self.module), "rev-parse", "HEAD"):
                    return ("d" * 40 + "\n").encode()
                if mode == "asset_not_committed" and args == ("-C", str(self.root / self.module), "show", self.module_commit + ":meshes/fixture.stl"):
                    return b"different historical mesh"
                return self.git(*args)
            with self.subTest(mode=mode), mock.patch.object(study, "_git", side_effect=altered):
                with self.assertRaises(PermissionError):
                    study.authorize_study(self.path, acknowledged=True)
        self.asset.write_bytes(b"changed working mesh")
        with mock.patch.object(study, "_git", side_effect=self.git):
            with self.assertRaisesRegex(ValueError, "working-tree asset"):
                study.authorize_study(self.path, acknowledged=True)

    def test_authorization_metadata_and_no_remote_recheck(self):
        with mock.patch.object(study, "_git", side_effect=self.git) as git:
            auth = study.authorize_study(self.path, acknowledged=True)
            self.assertEqual(sum(call.args[0] == "ls-remote" for call in git.call_args_list), 1)
        self.assertEqual(auth.freeze_commit, self.head)
        self.assertEqual(auth.research_main_at_authorization, self.head)
        self.assertEqual(auth.protocol_sha256, hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(auth.asset_sha256, tuple(sorted(self.document["asset_sha256"].items())))
        self.assertEqual(auth.submodules, ((self.module, self.module_commit),))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            auth.freeze_commit = "b" * 40
        with mock.patch.object(study, "_git", side_effect=AssertionError("No remote/local Git requery")):
            study.revalidate_study(auth, seed=11001)
            study.revalidate_study(auth, seed=11050)
            for seed in (99101, 11000, 11051, True, 11001.0, "11001"):
                with self.subTest(seed=seed), self.assertRaises(ValueError):
                    study.revalidate_study(auth, seed=seed)
        self.path.write_bytes(self.raw + b"\n")
        with self.assertRaises(PermissionError):
            study.revalidate_study(auth, seed=11001)

    def test_revalidation_checks_immutable_asset_and_submodule_bindings_without_mesh_reads(self):
        auth = self.authorization()
        with mock.patch.object(study, "_git", side_effect=AssertionError("No Git on revalidation")):
            with self.assertRaisesRegex(PermissionError, "asset fingerprint"):
                study.revalidate_study(dataclasses.replace(auth, asset_sha256=()))
            with self.assertRaisesRegex(PermissionError, "submodule commit"):
                study.revalidate_study(dataclasses.replace(auth, submodules=()))
            original_read = Path.read_bytes
            def read_only_protocol(path):
                if path != self.path:
                    raise AssertionError("No mesh/source rehash during construction or restore")
                return original_read(path)
            with mock.patch.object(Path, "read_bytes", read_only_protocol):
                study.revalidate_study(auth, seed=11001)

    def test_constructor_exact_science_and_inherited_methods(self):
        auth = self.authorization()
        addresses = {name + "_free": i * 7 for i, name in enumerate(("plate", "mug", "fork", "spoon"))}
        env = types.SimpleNamespace(model=types.SimpleNamespace(joint=lambda name: types.SimpleNamespace(qposadr=[addresses[name]])))
        planner = mock.Mock()
        planner.plan.return_value = "canonical plan"
        with mock.patch.object(frozen, "create_full_env", return_value=env, create=True) as create, \
             mock.patch.object(frozen, "FullTaskEvaluator", create=True) as evaluator, \
             mock.patch.object(frozen, "FullTaskController", create=True) as controller, \
             mock.patch.object(frozen, "RuleBasedPlanner", return_value=planner, create=True), \
             mock.patch.object(study, "_git", side_effect=AssertionError("No Git on construction")):
            session = study.StudySession(11001, authorization=auth, pause_targets=(3, 5))
            create.assert_called_once_with(11001, scene_path=frozen.SCENE)
            evaluator.assert_called_once_with(env)
            planner.plan.assert_called_once_with("Set the table.")
            controller.assert_called_once_with(env, "canonical plan", recovery_mode="adaptive", memory_write=False,
                                               episode_id="useful-veto-study-11001", step_authorizer=session.authorize)
            self.assertEqual(session.object_addresses, list(range(28)))
            self.assertEqual(session.pause_targets, {3, 5})
            self.assertEqual(session.control_steps, 0)
            for bad in (99101, 11051, None):
                with self.assertRaises(ValueError):
                    study.StudySession(bad, authorization=auth)
            with self.assertRaises(ValueError):
                study.StudySession(11001, authorization=auth, pause_targets=(4,))
            self.assertEqual(create.call_count, 1)
        for name in ("authorize", "run", "outcome", "close"):
            self.assertIs(getattr(study.StudySession, name), getattr(frozen.Session, name))
        self.assertEqual(frozen.COMMISSIONING_SEEDS, tuple(range(99101, 99111)))

    def snapshot(self):
        session = object.__new__(study.StudySession)
        session.seed = 11002
        model = object()
        env = types.SimpleNamespace(model=model, randomizer=types.SimpleNamespace(model=model))
        motion = types.SimpleNamespace(env=env, ik={"A": types.SimpleNamespace(model=model), "B": types.SimpleNamespace(model=model)})
        session.env = env
        session.controller = types.SimpleNamespace(env=env, _motion=motion, _step_authorizer=session.authorize)
        session.evaluator = types.SimpleNamespace(evaluator=types.SimpleNamespace(model=model))
        saved = {"schema": "mise.useful-veto.complete-state.v1", "mujoco": "fixture-engine",
                 "session": session, "python_rng": "python state", "numpy_rng": "numpy state"}
        payload = gzip.compress(b"trusted mocked pickle")
        frozen._StateUnpickler.return_value.load.return_value = saved
        return session, saved, payload

    def test_restore_preserves_rng_aliases_and_never_steps_or_constructs(self):
        auth = self.authorization()
        session, saved, payload = self.snapshot()
        with mock.patch.object(frozen, "create_full_env", create=True) as create:
            result = study.restore_study(payload, frozen.digest(payload), authorization=auth)
            self.assertIs(result, session)
            create.assert_not_called()
        frozen.random.setstate.assert_called_once_with(saved["python_rng"])
        frozen.np.random.set_state.assert_called_once_with(saved["numpy_rng"])
        frozen.mujoco.mj_forward.assert_not_called()
        self.assertEqual(frozen._StateUnpickler.call_count, 1)

    def test_restore_hash_rejection_precedes_unpickling(self):
        auth = self.authorization()
        _, _, payload = self.snapshot()
        with self.assertRaises(ValueError):
            study.restore_study(payload, "wrong", authorization=auth)
        frozen._StateUnpickler.assert_not_called()

    def test_restore_version_seed_type_and_every_frozen_alias_check(self):
        auth = self.authorization()
        corruptions = {
            "schema": lambda s, d: d.update(schema="other"),
            "engine": lambda s, d: d.update(mujoco="other"),
            "seed": lambda s, d: setattr(s, "seed", 99101),
            "wrong_session_type": lambda s, d: d.update(session=types.SimpleNamespace(seed=11002)),
            "controller_env": lambda s, d: setattr(s.controller, "env", object()),
            "evaluator_model": lambda s, d: setattr(s.evaluator.evaluator, "model", object()),
            "motion_env": lambda s, d: setattr(s.controller._motion, "env", object()),
            "randomizer_model": lambda s, d: setattr(s.env.randomizer, "model", object()),
            "ik_model": lambda s, d: setattr(s.controller._motion.ik["A"], "model", object()),
            "authorizer": lambda s, d: setattr(s.controller, "_step_authorizer", types.SimpleNamespace(__self__=object())),
        }
        for name, corrupt in corruptions.items():
            session, saved, payload = self.snapshot()
            corrupt(session, saved)
            with self.subTest(name=name), self.assertRaises((ValueError, RuntimeError)):
                study.restore_study(payload, frozen.digest(payload), authorization=auth)
        frozen.mujoco.mj_forward.assert_not_called()

    def test_restore_rechecks_authorization_before_unpickling(self):
        auth = self.authorization()
        _, _, payload = self.snapshot()
        self.document["execution_authorized"] = False
        self.save_protocol()
        with self.assertRaises(PermissionError):
            study.restore_study(payload, frozen.digest(payload), authorization=auth)
        frozen._StateUnpickler.assert_not_called()


if __name__ == "__main__":
    unittest.main()
