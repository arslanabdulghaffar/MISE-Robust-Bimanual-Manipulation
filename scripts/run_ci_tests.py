"""Run this repository's flat unittest modules in separate Python processes.

Historical tests change import paths and assert clean scientific-module state.
Process isolation preserves those tests without rewriting their frozen bytes.
Each child uses normal unittest discovery and its module-origin checks.
"""

import argparse
import fnmatch
import os
from pathlib import Path
import subprocess
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["discover"], default="discover")
    parser.add_argument("-s", "--start-directory", default="tests")
    parser.add_argument("-p", "--pattern", default="test*.py")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    directory = Path(args.start_directory).resolve()
    if not directory.is_dir():
        parser.error(f"Test directory does not exist: {directory}")
    # Refuse unsupported layouts rather than silently omit package-level tests.
    if any(p.is_dir() and (p / "__init__.py").is_file() for p in directory.iterdir()):
        parser.error("Nested test packages require an explicit discovery review")
    files = sorted(p for p in directory.iterdir()
                   if p.is_file() and fnmatch.fnmatch(p.name, args.pattern))
    if not files:
        parser.error("No test modules matched the selected pattern")
    if any(p.suffix != ".py" or not p.stem.isidentifier() for p in files):
        parser.error("Selected test files must have importable Python module names")
    # Historical tests also import bare helpers from the sibling scripts/.
    # Keep existing import paths; normal discovery still places tests/ first.
    child_env = os.environ.copy()
    child_env["PYTHONPATH"] = os.pathsep.join(filter(None, (
        str(directory.parent / "scripts"), child_env.get("PYTHONPATH", ""),
    )))
    failures = []
    for index, path in enumerate(files, 1):
        print(f"[{index}/{len(files)}] {path.name}", flush=True)
        command = [sys.executable, "-B", "-m", "unittest", "discover",
                   "-s", str(directory), "-p", path.name]
        if args.verbose:
            command.append("-v")
        # `-m` keeps the caller's working directory importable, like the former
        # CI command, including the repository's bench/ and scripts/ namespaces.
        result = subprocess.run(command, check=False, env=child_env)
        if result.returncode:
            failures.append((path.name, result.returncode))
    print(f"Completed {len(files)} test modules; {len(failures)} failed.", flush=True)
    for name, code in failures:
        print(f"FAILED {name}: exit {code}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
