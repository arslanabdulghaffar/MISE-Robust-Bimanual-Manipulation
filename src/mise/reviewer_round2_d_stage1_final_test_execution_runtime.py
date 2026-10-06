"""Author-resumed final-only execution through immutable reviewed interfaces.

Private modules change enumerated imports only, with whole-AST reversal proof.
The original coordinator retains its complete claim/START/reap/terminal logic;
the original collector retains its complete intervention and continuation code.
No historical module global is patched. Merely importing this module performs
no scientific work and confers no permission.
"""
from __future__ import annotations

import argparse
import ast
from contextvars import ContextVar
import copy
import json
import os
from pathlib import Path
import sys
import types

import yaml

from mise import reviewer_round2_d_stage1_authority as original_authority
from mise import reviewer_round2_d_stage1_bridge as original_bridge
from mise import reviewer_round2_d_stage1_final_test_replay as reviewed_replay

ROOT = original_authority.ROOT
MODULE = "mise.reviewer_round2_d_stage1_final_test_execution_runtime"
SCRIPT = "scripts/run_reviewer_round2_d_stage1_final_test.py"
ALLOWED = ("D1_FINAL_TEST_COLLECTION", "D1_FINAL_TEST_SCHEDULE_CONTINUATION",
           "DATA_SEAL", "BLIND_ANNOTATION_EXPORT", "PROVENANCE_VERIFY")
DISPATCH_OPERATIONS = tuple(op for op in ALLOWED if op != "D1_FINAL_TEST_SCHEDULE_CONTINUATION")
SEEDS = tuple(range(14131, 14181))
SOURCE_PATHS = {
    "authority": "src/mise/reviewer_round2_d_stage1_authority.py",
    "coordinator": "scripts/run_reviewer_round2_d_stage1.py",
    "collector": "scripts/collect_reviewer_round2_d1.py",
    "seal_frozen": "scripts/seal_reviewer_round2_d_data.py",
    "seal_dispatch": "scripts/validate_reviewer_round2_d_stage1_seal.py",
    "replay": "src/mise/reviewer_round2_d_stage1_final_test_replay.py",
    "annotations": "src/mise/reviewer_round2_d_stage1_annotations_v2.py",
    "provenance": "src/mise/reviewer_round2_d_stage1_final_provenance.py",
}
REVIEWED_HASHES = {
    "replay": "60a222e1ed2ae9111bf56d1813a6f5ecc47fd730e6f196c6d9ae0f0c7f36b53d",
    "annotations": "9ed3ff1c166e1e0a174d9bd65e2470ebb12c71c77026a90fd175bc39162c144a",
    "provenance": "27da0b970d6e0e40432560685d163a20da8cae1080c4be199dc17a0e88b3ecc1",
}
FORBIDDEN_IMPORTS = ("torch", "torchvision", "mise.learning", "onnxruntime", "openvino",
                     "mise.reviewer_round2_d_stage1_frozen_models")
CHECKPOINT_SUFFIXES = frozenset((".pt", ".pth", ".safetensors", ".onnx", ".ckpt"))
_CACHE = {}
_APPEND_CONTEXT = ContextVar("final_test_append_context", default=None)
_ISOLATION_INSTALLED = False
_EXPORT_ISOLATION_INSTALLED = False


def require(condition, message):
    if not condition:
        raise PermissionError("FINAL_TEST_EXECUTION_DENIED: " + message)


def validate_scope(operation, *, seed=None, cell=None, fit_seed=None, embedded_continuation=False):
    require(operation in ALLOWED, "Only the five final-test resumption operations are authorized")
    require(cell is None and fit_seed is None, "No training/model selection is authorized")
    require(embedded_continuation is (operation == "D1_FINAL_TEST_SCHEDULE_CONTINUATION"),
            "Continuation is embedded, never independently dispatched")
    if operation in ALLOWED[:2]:
        require(type(seed) is int and seed in SEEDS, "Only assigned final-test seeds 14131–14180")
    else:
        require(seed is None, "Metadata operation cannot select a source")


def execution_access_guard(event, args):
    """Native physical execution is allowed; learned-model access never is."""
    if event == "import" and args:
        name = str(args[0])
        require(not any(name == prefix or name.startswith(prefix + ".") for prefix in FORBIDDEN_IMPORTS),
                "Scientific model/inference import is forbidden")
    if event == "open" and args and isinstance(args[0], (str, bytes, Path)):
        path = Path(args[0].decode() if isinstance(args[0], bytes) else args[0]).resolve()
        require(path.suffix.lower() not in CHECKPOINT_SUFFIXES and
                (not path.is_relative_to(ROOT / "artifacts/models") or path.suffix.lower() == ".json"),
                "Checkpoint payload access is forbidden; registry/provenance JSON only")


def export_access_guard(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes, Path)):
        path = Path(args[0].decode() if isinstance(args[0], bytes) else args[0]).resolve()
        require("sealed_outcomes" not in path.parts and path.name != "continuation_outcome_seal.json",
                "Annotation export cannot read or hash any continuation outcome payload")


def install_execution_isolation(*, export=False):
    global _ISOLATION_INSTALLED, _EXPORT_ISOLATION_INSTALLED
    require(not any(any(name == prefix or name.startswith(prefix + ".") for prefix in FORBIDDEN_IMPORTS)
                    for name in sys.modules), "Execution must start in a model-free process")
    if not _ISOLATION_INSTALLED:
        sys.addaudithook(execution_access_guard)
        _ISOLATION_INSTALLED = True
    if export and not _EXPORT_ISOLATION_INSTALLED:
        sys.addaudithook(export_access_guard)
        _EXPORT_ISOLATION_INSTALLED = True


def verify_execution_inputs(*, root=ROOT):
    """Metadata-only authority/preflight gate; does not authorize a source."""
    require(Path(root).resolve() == ROOT.resolve(), "Runtime root overrides are forbidden")
    from mise.reviewer_round2_d_stage1_final_test_execution_authority import (
        read_execution_authority, verify_live_preflight,
    )
    document = read_execution_authority(root=root, require_committed=True, require_remote=True)
    preflight = verify_live_preflight(document, root=root)
    return document, preflight


def load_state(ledger_dir, authority_sha256, protocol_sha256, *, root=ROOT, review_protocol_sha256=None):
    return reviewed_replay.load_state(ledger_dir, authority_sha256, protocol_sha256, root=root,
        review_protocol_sha256=review_protocol_sha256, verify_remote=True)


validate_stage_order = reviewed_replay.validate_stage_order
terminal_population = reviewed_replay.terminal_population
verify_terminal = reviewed_replay.verify_terminal


def transform_interface_source(kind, source):
    """Pure closed import-only routing and full reverse-AST equivalence."""
    require(kind in SOURCE_PATHS, "Unregistered private interface")
    tree = ast.parse(source) if isinstance(source, str) else copy.deepcopy(source)
    original = ast.dump(tree, include_attributes=False)
    changes, originals = [], {}
    class Routes(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            route = {}
            if node.module == "mise.reviewer_round2_d_stage1_ledger" and kind in ("authority", "coordinator"):
                selected = {"load_state", "validate_stage_order"} if kind == "authority" else {"load_state", "append_event", "verify_terminal"}
                route = {name: name for name in selected}
            elif node.module == "mise.reviewer_round2_d_stage1_authority" and kind in ("coordinator", "seal_dispatch"):
                route = {"authorize_operation": "authorize_operation"}
            elif node.module == "mise.reviewer_round2_d_stage1_bridge" and kind in ("coordinator", "seal_dispatch"):
                route = {"load_frozen_module": "load_frozen_module"}
            elif node.module == "mise.reviewer_round2_d_authority" and kind in ("collector", "seal_frozen"):
                route = {"authorize": "authorize"}
            elif node.module == "validate_reviewer_round2_d_stage1_seal" and kind == "coordinator":
                route = {"main": "seal_main"}
            elif node.module == "export_reviewer_round2_d_stage1_annotations" and kind == "coordinator":
                route = {"main": "annotation_main"}
            elif node.module in ("mise.reviewer_round2_d_stage1_final_test_runtime", "reviewer_round2_d_stage1_final_test_runtime"):
                if kind == "replay":
                    route = {"authorize_operation": "authorize_append_operation"}
                elif kind in ("annotations", "provenance"):
                    route = {"authorize_operation": "authorize_operation"}
            moved = [alias for alias in node.names if alias.name in route]
            if not moved:
                return node
            originals[node.lineno] = copy.deepcopy(node)
            kept = [alias for alias in node.names if alias.name not in route]
            replacement = []
            if kept:
                replacement.append(ast.copy_location(ast.ImportFrom(module=node.module, names=kept, level=node.level), node))
            routed = [ast.alias(name=route[alias.name], asname=alias.asname or (alias.name if route[alias.name] != alias.name else None)) for alias in moved]
            replacement.append(ast.copy_location(ast.ImportFrom(module=MODULE, names=routed, level=0), node))
            changes.append({"line": node.lineno, "old_module": node.module, "new_module": MODULE,
                            "names": [alias.name for alias in moved],
                            "expected": [ast.dump(item, include_attributes=False) for item in replacement]})
            return replacement
    transformed = Routes().visit(tree)
    require(changes, "Required import route is absent")
    seen = {}
    class Reverse(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            change = next((row for row in changes if row["line"] == node.lineno), None)
            if change is None: return node
            index = seen.get(node.lineno, 0)
            require(index < len(change["expected"]) and ast.dump(node, include_attributes=False) == change["expected"][index],
                    "Unexpected transformed import")
            seen[node.lineno] = index + 1
            return copy.deepcopy(originals[node.lineno]) if index == 0 else None
    restored = Reverse().visit(copy.deepcopy(transformed))
    require(ast.dump(restored, include_attributes=False) == original, "Non-interface AST mutation")
    return ast.fix_missing_locations(transformed), {"kind": kind, "routes": changes, "full_AST_reverse_equality": True}


def _verified_source(kind):
    require(kind in SOURCE_PATHS, "Unregistered private source")
    relative = SOURCE_PATHS[kind]
    path = ROOT / relative
    if kind in REVIEWED_HASHES:
        expected = REVIEWED_HASHES[kind]
    elif kind in ("collector", "seal_frozen"):
        freeze = json.loads((ROOT / "eval/research/reviewer_round2_d_source_freeze_v3.json").read_text())
        expected = freeze["source_sha256"][relative]
    else:
        authority = yaml.safe_load((ROOT / original_authority.AUTHORITY).read_text())
        expected = authority["adapter_source_sha256"][relative]
    require(original_authority.sha256(path) == expected, "Frozen/reviewed source changed: " + relative)
    return path, path.read_text()


def _load_private(kind):
    path, source = _verified_source(kind)
    if kind not in _CACHE:
        tree, proof = transform_interface_source(kind, source)
        module = types.ModuleType("mise._stage1_final_execution_" + kind)
        # Unchanged worker-command expressions resolve to the additive shim;
        # no scientific AST constant or process-supervision body is rewritten.
        module.__file__ = str(ROOT / SCRIPT) if kind in ("coordinator", "collector") else str(path)
        module.__package__ = "mise"
        module.__final_execution_interface_proof__ = proof
        exec(compile(tree, str(path), "exec"), module.__dict__)
        _CACHE[kind] = module
    return _CACHE[kind]


def _own_ancestors():
    found, pid = set(), os.getpid()
    while pid > 0 and pid not in found:
        found.add(pid)
        try:
            status = (Path("/proc") / str(pid) / "status").read_text()
            pid = int(next(row.split()[1] for row in status.splitlines() if row.startswith("PPid:")))
        except (OSError, StopIteration, ValueError):
            break
    return found


def assert_no_stale_task_workers():
    """Before a new CLAIM, inspect only argv names; never kill a process."""
    excluded = _own_ancestors()
    names = {SCRIPT, "scripts/run_reviewer_round2_d_stage1.py", "scripts/collect_reviewer_round2_d_stage1_source.py",
             "scripts/collect_reviewer_round2_d1.py", "scripts/run_reviewer_round2_d_stage1_training.py",
             "scripts/run_reviewer_round2_d_stage1_recovered.py"}
    targets = {str(ROOT / name) for name in names} | names
    for directory in Path("/proc").iterdir():
        if not directory.name.isdigit() or int(directory.name) in excluded: continue
        try:
            command = (directory / "cmdline").read_bytes().decode(errors="replace").split("\x00")
        except (FileNotFoundError, ProcessLookupError):
            continue
        require(not any(token in targets for token in command), "Stale task-owned worker blocks a new assignment")


def authorize_operation(operation, authority_path=original_authority.AUTHORITY, *, output, seed=None, cell=None,
                        fit_seed=None, root=ROOT, check_order=True, embedded_continuation=False, for_claim=False):
    validate_scope(operation, seed=seed, cell=cell, fit_seed=fit_seed, embedded_continuation=embedded_continuation)
    require(check_order, "Ordering cannot be disabled")
    document, preflight = verify_execution_inputs(root=root)
    guard = _load_private("authority").authorize_operation(operation, authority_path, output=output,
        seed=seed, cell=cell, fit_seed=fit_seed, root=root, check_order=True,
        embedded_continuation=embedded_continuation, for_claim=for_claim)
    require(guard["authority_sha256"] == guard["protocol_sha256"] == reviewed_replay.recovery.AUTHORITY_SHA,
            "Scientific evidence must retain its original immutable authority")
    if for_claim:
        require(guard["state"]["active"] is None, "An existing claim cannot be relaunched")
        assert_no_stale_task_workers()
    return {**guard, "execution_resumption": document, "execution_preflight": preflight}


def authorize_append_operation(operation, authority_path, *, output, seed=None, cell=None, fit_seed=None,
                               for_claim=False, root=ROOT):
    """CLAIM gates full order; START/TERMINAL bind the existing active claim."""
    payload = _APPEND_CONTEXT.get()
    require(isinstance(payload, dict) and payload.get("operation") == operation, "Append lacks its private lifecycle context")
    require(payload.get("kind") in ("CLAIM", "START", "TERMINAL"), "No new REMOTE/recovery event")
    if for_claim:
        require(payload["kind"] == "CLAIM", "Claim-gate mismatch")
        return authorize_operation(operation, authority_path, output=output, seed=seed, cell=cell,
                                   fit_seed=fit_seed, root=root, for_claim=True)
    require(payload["kind"] in ("START", "TERMINAL"), "Existing lifecycle event required")
    verify_execution_inputs(root=root)
    document, _, path = original_authority.read_authority(authority_path, root=root, require_remote=True)
    require(original_authority.sha256(path) == reviewed_replay.recovery.AUTHORITY_SHA, "Original authority changed")
    state = load_state(ROOT / original_authority.LEDGER, reviewed_replay.recovery.AUTHORITY_SHA,
                       reviewed_replay.recovery.AUTHORITY_SHA, root=root,
                       review_protocol_sha256=reviewed_replay.recovery.REVIEW_SHA)
    active = state.get("active")
    require(not state.get("stopped") and active and active.get("assignment_id") == payload.get("assignment_id")
            and active.get("operation") == operation, "Lifecycle event does not belong to its one active claim")
    validate_scope(operation, seed=active.get("seed"), cell=active.get("cell"), fit_seed=active.get("fit_seed"))
    original_authority.validate_permission(document, operation)
    original_authority.validate_assignment(operation, active["output"], seed=active.get("seed"),
        cell=active.get("cell"), fit_seed=active.get("fit_seed"), root=root)
    require(active.get("no_retry") is True and active.get("authority_sha256") == reviewed_replay.recovery.AUTHORITY_SHA,
            "Active claim changed authority/no-retry contract")
    return {"state": state, "active": active}


def append_event(ledger_dir, payload, **kwargs):
    require(payload.get("kind") in ("CLAIM", "START", "TERMINAL")
            and payload.get("operation") in reviewed_replay.APPEND_OPERATIONS,
            "Only normal final-only lifecycle appends; no REMOTE or recovery")
    token = _APPEND_CONTEXT.set(copy.deepcopy(payload))
    try:
        return _load_private("replay").append_event(ledger_dir, payload, **kwargs)
    finally:
        _APPEND_CONTEXT.reset(token)


def authorize(operation, *, mode, protocol, output, seed=None, population=None):
    require(mode == "scientific" and operation == "collection" and population in (None, "d1"),
            "Only frozen final-test collection/sealing compatibility is exposed")
    name, fit = original_bridge.mapped_operation(operation, output, seed=seed, population=population)
    guard = authorize_operation(name, protocol, output=output, seed=seed, **fit)
    if name == "D1_FINAL_TEST_COLLECTION":
        authorize_operation("D1_FINAL_TEST_SCHEDULE_CONTINUATION", protocol, output=output,
                            seed=seed, embedded_continuation=True)
    install_execution_isolation()
    return {**guard, "operation": operation, "stage1_operation": name, "population": population or "d1"}


def load_frozen_module(name):
    require(name in ("collect_reviewer_round2_d1", "seal_reviewer_round2_d_data"), "No model/scientific module expansion")
    return _load_private("collector" if name == "collect_reviewer_round2_d1" else "seal_frozen")


def seal_main(argv=None):
    return _load_private("seal_dispatch").main(argv)


def annotation_main(argv=None):
    parser = argparse.ArgumentParser(description="Reviewed observation-only v2 annotation export")
    for name in ("authority", "observation-seal", "public-output", "private-output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    install_execution_isolation(export=True)
    return _load_private("annotations").export_annotations(authority_path=args.authority,
        observation_seal=args.observation_seal, public_output=args.public_output, private_output=args.private_output)


def verify_final_state(*, root=ROOT, publish=False):
    verify_execution_inputs(root=root)
    install_execution_isolation()
    return _load_private("provenance").verify_final_state(root=root, publish=publish)


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--operation", choices=DISPATCH_OPERATIONS, required=True)
    result.add_argument("--authority", required=True)
    result.add_argument("--seed", type=int, choices=SEEDS)
    result.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    result.add_argument("--release-fd", type=int, help=argparse.SUPPRESS)
    return result


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--worker" in argv:
        worker = argparse.ArgumentParser(description="Fixed frozen final-test inner-worker interface")
        worker.add_argument("--worker", action="store_true", required=True)
        worker.add_argument("--mode", choices=("scientific",), required=True)
        worker.add_argument("--protocol", required=True)
        worker.add_argument("--seed", type=int, choices=SEEDS, required=True)
        worker.add_argument("--output", required=True)
        args = worker.parse_args(argv)
        install_execution_isolation()
        guard = authorize("collection", mode=args.mode, protocol=args.protocol, output=args.output,
                          seed=args.seed, population="d1")
        require(guard["state"]["active"].get("started", {}).get("pid") == os.getppid(),
                "Inner worker is not the child of the durably registered outer process")
        return load_frozen_module("collect_reviewer_round2_d1").run(args)
    args = parser().parse_args(argv)
    validate_scope(args.operation, seed=args.seed)
    install_execution_isolation(export=args.operation == "BLIND_ANNOTATION_EXPORT")
    if args.operation == "PROVENANCE_VERIFY":
        require(not args.child and args.release_fd is None, "Provenance sidecar has no worker or REMOTE event")
        authorize_operation(args.operation, args.authority, output=ROOT / original_authority.LEDGER)
        result = verify_final_state(publish=True)
        print(json.dumps(result, indent=2))
        return result
    # The original coordinator reparses only this accepted subset, including
    # release-FD synchronization before the child's full authority check.
    return _load_private("coordinator").main(argv)
