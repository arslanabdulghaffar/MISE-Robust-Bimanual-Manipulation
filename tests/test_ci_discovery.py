import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "scripts" / "run_ci_tests.py"


class IsolatedDiscoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tests = self.root / "tests"
        self.scripts = self.root / "scripts"
        self.tests.mkdir()
        self.scripts.mkdir()
        (self.scripts / "ci_fixture_helper.py").write_text("VALUE = 7\n")
        (self.tests / "test_ci_fixture_a.py").write_text(
            "import sys, unittest\n"
            f"sys.path.insert(0, {str(self.scripts)!r})\n"
            "from ci_fixture_helper import VALUE\n"
            "class First(unittest.TestCase):\n"
            "    def test_helper(self): self.assertEqual(VALUE, 7)\n"
        )
        self.last = self.tests / "test_ci_fixture_z.py"
        self.last.write_text(
            "import unittest\n"
            "class Last(unittest.TestCase):\n"
            "    def test_expected_module(self): self.assertTrue(True)\n"
        )
        (self.scripts / self.last.name).write_text(
            "import unittest\n"
            "class Wrong(unittest.TestCase):\n"
            "    def test_wrong_module(self): self.fail('script was selected')\n"
        )

    def run_driver(self, *options, env=None):
        return subprocess.run(
            [sys.executable, "-B", str(RUNNER), "discover", "-s", str(self.tests), *options],
            cwd=self.root, capture_output=True, text=True, timeout=30, env=env,
        )

    def assert_success(self, result, modules=2):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"Completed {modules} test modules; 0 failed.", result.stdout)

    def test_path_collision_reproduces_then_every_module_runs_once(self):
        baseline = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(self.tests)],
            cwd=self.root, capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(baseline.returncode, 0)
        self.assertIn("incorrectly imported", baseline.stderr)
        fixed = self.run_driver("-v")
        self.assert_success(fixed)
        self.assertEqual(fixed.stdout.count("[1/2] test_ci_fixture_a.py"), 1)
        self.assertEqual(fixed.stdout.count("[2/2] test_ci_fixture_z.py"), 1)
        self.assertEqual(fixed.stderr.count("Ran 1 test"), 2)
        self.assertNotIn("test_wrong_module", fixed.stderr)

    def test_native_state_and_wrong_cached_module_do_not_leak_between_workers(self):
        first = self.tests / "test_ci_fixture_a.py"
        first.write_text(first.read_text() +
            "import types\n"
            "sys.modules['ci_fixture_native'] = types.ModuleType('ci_fixture_native')\n"
            "wrong = types.ModuleType('test_ci_fixture_z')\n"
            f"wrong.__file__ = {str(self.scripts / self.last.name)!r}\n"
            "sys.modules[wrong.__name__] = wrong\n")
        self.last.write_text(
            "import sys, unittest\n"
            "class Last(unittest.TestCase):\n"
            "    def test_clean_process(self): self.assertNotIn('ci_fixture_native', sys.modules)\n"
        )
        self.assert_success(self.run_driver())

    def test_current_directory_namespace_imports_remain_available(self):
        package = self.root / "fixture_namespace"
        package.mkdir()
        (package / "helper.py").write_text("VALUE = 7\n")
        self.last.write_text(
            "import unittest\n"
            "from fixture_namespace.helper import VALUE\n"
            "class Last(unittest.TestCase):\n"
            "    def test_namespace(self): self.assertEqual(VALUE, 7)\n"
        )
        self.assert_success(self.run_driver())

    def test_bare_script_helpers_and_existing_pythonpath_remain_available(self):
        extra = self.root / "existing_pythonpath"
        extra.mkdir()
        (extra / "ci_existing_helper.py").write_text("VALUE = 11\n")
        self.last.write_text(
            "import unittest\n"
            "from ci_fixture_helper import VALUE\n"
            "from ci_existing_helper import VALUE as EXISTING\n"
            "class Last(unittest.TestCase):\n"
            "    def test_helpers(self): self.assertEqual((VALUE, EXISTING), (7, 11))\n"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(filter(None, (
            str(extra), env.get("PYTHONPATH", ""),
        )))
        self.assert_success(self.run_driver("-p", self.last.name, env=env), modules=1)

    def test_failures_and_import_errors_are_aggregated_without_skipping_later_modules(self):
        first = self.tests / "test_ci_fixture_a.py"
        first.write_text(first.read_text().replace("self.assertEqual(VALUE, 7)", "self.fail('synthetic failure')"))
        self.last.write_text("raise RuntimeError('synthetic import failure')\n")
        failed = self.run_driver()
        self.assertEqual(failed.returncode, 1)
        self.assertIn("Completed 2 test modules; 2 failed.", failed.stdout)
        self.assertIn("synthetic failure", failed.stderr)
        self.assertIn("synthetic import failure", failed.stderr)
        self.assertIn("FAILED test_ci_fixture_a.py: exit 1", failed.stderr)
        self.assertIn("FAILED test_ci_fixture_z.py: exit 1", failed.stderr)

    def test_wrong_origin_inside_a_worker_is_still_rejected(self):
        self.last.write_text(
            "import sys, types\n"
            "wrong = types.ModuleType(__name__)\n"
            f"wrong.__file__ = {str(self.scripts / self.last.name)!r}\n"
            "sys.modules[__name__] = wrong\n"
        )
        failed = self.run_driver()
        self.assertEqual(failed.returncode, 1)
        self.assertIn("incorrectly imported", failed.stderr)
        self.assertIn("Completed 2 test modules; 1 failed.", failed.stdout)

    def test_selected_pattern_is_honored_and_empty_selection_is_an_error(self):
        self.assert_success(self.run_driver("-p", self.last.name), modules=1)
        empty = self.run_driver("-p", "test_missing_*.py")
        self.assertEqual(empty.returncode, 2)
        self.assertIn("No test modules matched", empty.stderr)

    def test_unsupported_nested_package_is_not_silently_skipped(self):
        package = self.tests / "nested"
        package.mkdir()
        (package / "__init__.py").write_text("")
        (package / "test_nested.py").write_text("import unittest\n")
        failed = self.run_driver()
        self.assertEqual(failed.returncode, 2)
        self.assertIn("Nested test packages", failed.stderr)


if __name__ == "__main__":
    unittest.main()
