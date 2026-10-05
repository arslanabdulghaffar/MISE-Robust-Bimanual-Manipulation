"""Narrow, versioned recovery-aware continuation of frozen Stage 1 interfaces.

Only accounting imports and fixed worker/seal interface routes are changed in
private AST copies. Original modules, sources and scientific implementations
are never monkeypatched. Importing this module performs no scientific work.
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import types

import yaml

from mise import reviewer_round2_d_stage1_authority as original_authority
from mise import reviewer_round2_d_stage1_bridge as original_bridge
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery

ROOT = original_authority.ROOT
MODULE = "mise.reviewer_round2_d_stage1_recovered_runtime"
RECOVERY_MODULE = "mise.reviewer_round2_d_stage1_accounting_recovery"
SEAL_MODULE = "mise.reviewer_round2_d_stage1_recovered_seals"
SCRIPT = "scripts/run_reviewer_round2_d_stage1_recovered.py"
CONTINUATION = "eval/research/reviewer_round2_experiment_d_stage1_recovered_continuation_v1.yaml"
LIVE_PREFLIGHT = "artifacts/research/reviewer_round2_experiment_d_stage1_recovered_live_preflight_v1.json"
BASE = "ec9478ada15f004e5e317e49a37ccd59b3b60c02"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
ALLOWED = ("D1_VALIDATION_COLLECTION", "TRAIN_VALIDATION_SEAL", "PROVENANCE_VERIFY")
ACCOUNTING = {"load_state", "append_event", "validate_stage_order", "terminal_population"}
CONTINUATION_SOURCES = (
    "src/mise/reviewer_round2_d_stage1_recovered_runtime.py",
    "scripts/run_reviewer_round2_d_stage1_recovered.py",
    "tests/test_reviewer_round2_d_stage1_recovered_runtime.py",
    "src/mise/reviewer_round2_d_stage1_recovered_seals.py",
    "tests/test_reviewer_round2_d_stage1_recovered_seals.py",
    "scripts/test_reviewer_round2_d_stage1_recovered_continuation_v1.py",
    "scripts/preflight_reviewer_round2_d_stage1_recovered.py",
    "tests/test_reviewer_round2_d_stage1_recovered_preflight.py",
)
EXPECTED_TESTS = (*recovery.EXPECTED_TESTS,
    "tests/test_reviewer_round2_d_stage1_recovered_runtime.py",
    "tests/test_reviewer_round2_d_stage1_recovered_seals.py",
    "tests/test_reviewer_round2_d_stage1_recovered_preflight.py")
SOURCE_PATHS = {
    "authority": "src/mise/reviewer_round2_d_stage1_authority.py",
    "coordinator": "scripts/run_reviewer_round2_d_stage1.py",
}
_CACHE = {}


def require(condition, message):
    if not condition:
        raise PermissionError("RECOVERED_CONTINUATION_DENIED: " + message)


def validate_scope(operation, *, seed=None, cell=None, fit_seed=None):
    require(operation in ALLOWED, "Only two validation sources, TV seal and its remote barrier are authorized")
    require(cell is None and fit_seed is None, "No scientific fit is authorized")
    if operation == "D1_VALIDATION_COLLECTION":
        require(type(seed) is int and seed in (14129, 14130), "Only validation seeds 14129 and 14130 are authorized")
    else:
        require(seed is None, "Metadata operation cannot select a scientific source")


def validate_continuation(document):
    require(document.get("schema") == "mise.D.stage1.recovered-continuation.v1", "Unknown continuation schema")
    require(document.get("status") == "VALIDATION_14129_14130_AND_TRAIN_VALIDATION_SEAL_ONLY", "Wrong continuation status")
    require(document.get("baseline_repository_head") == BASE, "Wrong accepted recovery baseline")
    require(document.get("allowed_operations") == list(ALLOWED) and document.get("validation_seeds") == [14129, 14130], "Continuation scope changed")
    for key in ("training_authorized", "model_inference_authorized", "scientific_analysis_authorized", "final_test_collection_authorized"):
        require(document.get(key) is False, "Forbidden continuation permission: " + key)
    for key, path, digest in (
        ("original_stage1_authority", recovery.AUTHORITY, recovery.AUTHORITY_SHA),
        ("recovery_amendment", recovery.AMENDMENT, AMENDMENT_SHA),
        ("recovery_adoption", recovery.ADOPTION, ADOPTION_SHA),
    ):
        require(document.get(key, {}).get("path") == path and document[key].get("sha256") == digest, "Frozen binding changed: " + key)
    require(set(document.get("continuation_source_sha256", {})) == set(CONTINUATION_SOURCES), "Continuation source registry incomplete or expanded")
    require(document.get("live_preflight_path") == LIVE_PREFLIGHT, "Canonical live preflight path required")
    return document


def validate_test_report(tests, document, *, source_hashes):
    require(tests.get("schema") == "mise.D.stage1.recovered-continuation-tests.v1" and
            tests.get("status") == "PASS" and tests.get("purpose") == "PURE_SYNTHETIC_VALIDATION", "Pure continuation regressions did not pass")
    require(tests.get("continuation_source_sha256") == document["continuation_source_sha256"], "Tested continuation source differs")
    rows = tests.get("results", [])
    require([row.get("test") for row in rows] == list(EXPECTED_TESTS), "Complete prior and continuation regression registry required")
    for row in rows:
        require(row.get("passed") is True and type(row.get("return_code")) is int and row["return_code"] == 0
                and type(row.get("count")) is int and row["count"] > 0, "Regression failure or empty suite")
        require(row.get("source_sha256") == source_hashes[row["test"]], "Regression test source changed")
    require(tests.get("test_count") == sum(row["count"] for row in rows), "Regression count differs")
    require(tests.get("source14128_and_original_ledger_bytes_unchanged") is True, "Regression preservation evidence absent")
    for key in ("scientific_collection_training_inference", "native_environments_constructed", "checkpoints_loaded"):
        require(tests.get(key) is False, "Regressions included forbidden science")


def read_continuation(*, root=ROOT):
    """Exact committed code and approval plus a fresh live private barrier."""
    root = Path(root).resolve()
    path = original_authority.safe_path(CONTINUATION, root=root)
    document = validate_continuation(yaml.safe_load(path.read_text()))
    paths = [path]
    for key in ("original_stage1_authority", "recovery_amendment", "recovery_adoption", "approval", "pure_tests"):
        paths.append(original_authority.verify_descriptor(document[key], root=root))
    for name, digest in document["continuation_source_sha256"].items():
        source = original_authority.safe_path(name, root=root)
        require(original_authority.sha256(source) == digest, "Continuation source changed: " + name)
        paths.append(source)
    tests = json.loads(original_authority.verify_descriptor(document["pure_tests"], root=root).read_text())
    validate_test_report(tests, document, source_hashes={name: original_authority.sha256(root / name) for name in EXPECTED_TESTS})
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    for source in paths:
        relative = str(source.relative_to(root))
        committed = subprocess.check_output(["git", "show", head + ":" + relative], cwd=root)
        require(committed == source.read_bytes(), "Continuation input is not exactly committed: " + relative)
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=root, capture_output=True).returncode == 0,
            "Continuation does not descend from accepted recovery")
    original_authority.verify_remote_binding(path, original_authority.sha256(path), root=root)
    return document


def verify_live_preflight(*, root=ROOT):
    """Only the completed read-only pre-14129 attestation unlocks runtime."""
    root = Path(root).resolve()
    report = json.loads((root / LIVE_PREFLIGHT).read_text())
    require(report.get("schema") == "mise.D.stage1.recovered-live-preflight.v1" and
            report.get("status") == "PASS_BEFORE_SOURCE_14129", "Live preflight has not passed")
    require(report.get("repository_head") == report.get("remote_head") and isinstance(report.get("repository_head"), str), "Preflight local/remote mismatch")
    require(report.get("authority_sha256") == recovery.AUTHORITY_SHA and
            report.get("recovery_amendment_sha256") == AMENDMENT_SHA and report.get("recovery_adoption_sha256") == ADOPTION_SHA,
            "Preflight frozen bindings differ")
    require(report.get("preservation_verified") is True and report.get("no_new_science") is True, "Preflight preservation or no-science proof absent")
    require(report.get("continuation", {}).get("path") == CONTINUATION, "Preflight bound another continuation")
    original_authority.verify_descriptor(report["continuation"], root=root)
    require(subprocess.run(["git", "merge-base", "--is-ancestor", report["repository_head"], "HEAD"], cwd=root,
                          capture_output=True).returncode == 0, "Preflight commit is not an ancestor of current HEAD")
    return report


def transform_interface_source(kind, source):
    """Pure closed import-routing transformation with whole-AST reversal proof."""
    require(kind in ("authority", "coordinator", "collect_reviewer_round2_d1", "seal_reviewer_round2_d_data"), "Unregistered interface source")
    tree = ast.parse(source) if isinstance(source, str) else copy.deepcopy(source)
    original = ast.dump(tree, include_attributes=False)
    changes = []
    originals = {}
    old_worker = str(ROOT / original_bridge.WORKER)
    new_worker = str(ROOT / SCRIPT)

    class Routes(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            selected, target = set(), None
            if node.module == "mise.reviewer_round2_d_stage1_ledger":
                selected, target = ACCOUNTING, RECOVERY_MODULE
            elif node.module == "mise.reviewer_round2_d_stage1_authority" and kind == "coordinator":
                selected, target = {"authorize_operation"}, MODULE
            elif node.module == "mise.reviewer_round2_d_stage1_bridge":
                selected, target = ({"load_frozen_module"} if kind == "coordinator" else {"authorize"}), MODULE
            elif node.module == "validate_reviewer_round2_d_stage1_seal" and kind == "coordinator":
                selected, target = {"main"}, SEAL_MODULE
            moved = [a for a in node.names if a.name in selected]
            if not moved:
                return node
            kept = [a for a in node.names if a.name not in selected]
            originals[node.lineno] = copy.deepcopy(node)
            replacement = []
            if kept:
                replacement.append(ast.copy_location(ast.ImportFrom(module=node.module, names=kept, level=node.level), node))
            replacement.append(ast.copy_location(ast.ImportFrom(module=target, names=moved, level=node.level), node))
            changes.append({"kind": "import", "line": node.lineno, "old_module": node.module,
                            "new_module": target, "names": [a.name for a in moved],
                            "expected": [ast.dump(n, include_attributes=False) for n in replacement]})
            return replacement

        def visit_Constant(self, node):
            if kind == "collect_reviewer_round2_d1" and node.value == old_worker:
                originals[node.lineno] = copy.deepcopy(node)
                replacement = ast.copy_location(ast.Constant(new_worker), node)
                changes.append({"kind": "worker", "line": node.lineno, "old": old_worker, "new": new_worker})
                return replacement
            return node

    tree = Routes().visit(tree)
    require(bool(changes), "Expected interface routes are absent")
    require(sum(c["kind"] == "worker" for c in changes) == int(kind == "collect_reviewer_round2_d1"), "Unexpected worker route population")
    seen = {}
    class Reverse(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            change = next((c for c in changes if c["kind"] == "import" and c["line"] == node.lineno), None)
            if change is None:
                return node
            index = seen.get(node.lineno, 0)
            require(index < len(change["expected"]) and ast.dump(node, include_attributes=False) == change["expected"][index], "Unexpected transformed import")
            seen[node.lineno] = index + 1
            return copy.deepcopy(originals[node.lineno]) if index == 0 else None

        def visit_Constant(self, node):
            change = next((c for c in changes if c["kind"] == "worker" and c["line"] == node.lineno and node.value == new_worker), None)
            return copy.deepcopy(originals[node.lineno]) if change else node

    restored = Reverse().visit(copy.deepcopy(tree))
    require(ast.dump(restored, include_attributes=False) == original, "A non-interface scientific AST mutation occurred")
    return ast.fix_missing_locations(tree), {"kind": kind, "routes": changes, "full_AST_reverse_equality": True}


def _load_private(kind):
    relative = SOURCE_PATHS[kind]
    document = yaml.safe_load((ROOT / original_authority.AUTHORITY).read_text())
    path = ROOT / relative
    require(original_authority.sha256(path) == document["adapter_source_sha256"][relative], "Frozen Stage 1 interface changed")
    if kind not in _CACHE:
        tree, proof = transform_interface_source(kind, path.read_text())
        module = types.ModuleType("mise._stage1_recovered_" + kind)
        module.__file__ = str(ROOT / SCRIPT) if kind == "coordinator" else str(path)
        module.__package__ = "mise"
        module.__recovered_interface_proof__ = proof
        exec(compile(tree, str(path), "exec"), module.__dict__)
        _CACHE[kind] = module
    return _CACHE[kind]


def validate_continuation_state(operation, state, *, seed=None):
    require(not state.get("fits") and not state.get("final_test") and not state.get("registry"), "Continuation cannot enter a later scientific stage")
    entry = state.get("validation", {}).get(14128, {})
    require(entry.get("status") == recovery.RECOVERED, "Accepted source 14128 recovery is required")
    require(state.get("accounting_recovery", {}).get("descriptor", {}).get("sha256") == ADOPTION_SHA, "Recovery overlay differs")
    if operation == "D1_VALIDATION_COLLECTION" and seed == 14130:
        require(state["validation"].get(14129, {}).get("status") == "GENERATED", "14129 must have a valid ordinary terminal before 14130")
    if operation == "PROVENANCE_VERIFY":
        require(state.get("tv_seal") and not state.get("tv_remote"), "Only the train/validation remote barrier is authorized")


def authorize_operation(operation, authority_path, *, output, seed=None, cell=None, fit_seed=None,
                        root=ROOT, check_order=True, embedded_continuation=False, for_claim=False):
    """Add a narrower author scope; preserve the complete original authority gate."""
    validate_scope(operation, seed=seed, cell=cell, fit_seed=fit_seed)
    require(Path(root).resolve() == ROOT.resolve(), "Runtime root overrides are forbidden")
    read_continuation(root=root)
    verify_live_preflight(root=root)
    require(not (ROOT / original_authority.MODELS).exists(), "Model namespace must remain absent")
    guard = _load_private("authority").authorize_operation(operation, authority_path, output=output,
        seed=seed, cell=cell, fit_seed=fit_seed, root=root, check_order=check_order,
        embedded_continuation=embedded_continuation, for_claim=for_claim)
    validate_continuation_state(operation, guard["state"], seed=seed)
    return guard


def authorize(operation, *, mode, protocol, output, seed=None, population=None):
    """Frozen generic-helper API, narrowed before scientific imports or access."""
    require(mode == "scientific" and operation == "collection", "No commissioning/training/inference path is authorized")
    name, fit = original_bridge.mapped_operation(operation, output, seed=seed, population=population)
    guard = authorize_operation(name, protocol, output=output, seed=seed, **fit)
    if seed is not None:
        original_bridge.install_collection_isolation()
    return {**guard, "operation": operation, "stage1_operation": name, "population": population or "d1"}


def load_frozen_module(name):
    """Exact old science, with only its existing authority/worker interfaces routed."""
    require(name in ("collect_reviewer_round2_d1", "seal_reviewer_round2_d_data"), "No model or other scientific module may load")
    path = ROOT / original_bridge.FROZEN_SOURCES[name]
    freeze = json.loads((ROOT / "eval/research/reviewer_round2_d_source_freeze_v3.json").read_text())
    require(original_authority.sha256(path) == freeze["source_sha256"][original_bridge.FROZEN_SOURCES[name]], "Frozen scientific source changed")
    if name not in _CACHE:
        old_tree, old_proof = original_bridge.transform_frozen_source(name, path.read_text())
        tree, proof = transform_interface_source(name, old_tree)
        module = types.ModuleType("mise._stage1_recovered_" + name)
        module.__file__ = str(path)
        module.__package__ = "mise"
        module.__stage1_interface_proof__ = old_proof
        module.__recovered_interface_proof__ = proof
        exec(compile(tree, str(path), "exec"), module.__dict__)
        _CACHE[name] = module
    return _CACHE[name]


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--operation", choices=ALLOWED, required=True)
    result.add_argument("--authority", required=True)
    result.add_argument("--seed", type=int, choices=(14129, 14130))
    result.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    result.add_argument("--release-fd", type=int, help=argparse.SUPPRESS)
    return result


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--worker" in argv:
        worker = argparse.ArgumentParser(description="Fixed frozen inner-worker interface")
        worker.add_argument("--worker", action="store_true", required=True)
        worker.add_argument("--mode", choices=("scientific",), required=True)
        worker.add_argument("--protocol", required=True)
        worker.add_argument("--seed", type=int, choices=(14129, 14130), required=True)
        worker.add_argument("--output", required=True)
        args = worker.parse_args(argv)
        validate_scope("D1_VALIDATION_COLLECTION", seed=args.seed)
        # Frozen run's first action performs the full runtime authorization;
        # its exclusive inner claim is verified before scientific collection.
        return load_frozen_module("collect_reviewer_round2_d1").run(args)
    args = parser().parse_args(argv)
    validate_scope(args.operation, seed=args.seed)
    # Original main reparses the same accepted subset, retains release-FD
    # synchronization and supervision/terminal verification byte-for-byte.
    return _load_private("coordinator").main(argv)
