"""Recovery-aware, training-only continuation of the frozen Stage 1 interfaces.

Private AST copies alter only enumerated imports. The scientific trainer and
original lifecycle supervisor remain unchanged; new hooks only observe training
and add mandatory metadata validation before a successful outer terminal.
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
MODULE = "mise.reviewer_round2_d_stage1_training_runtime"
RECOVERY_MODULE = "mise.reviewer_round2_d_stage1_accounting_recovery"
SCRIPT = "scripts/run_reviewer_round2_d_stage1_training.py"
CONTINUATION = "eval/research/reviewer_round2_experiment_d_stage1_training_continuation_v1.yaml"
APPROVAL = "docs/research/reviewer-round2-experiment-d-stage1-training-approval-v1.txt"
LIVE_PREFLIGHT = "artifacts/research/reviewer_round2_experiment_d_stage1_training_preflight_v1.json"
BASE = "552a74a1c8578c8c1fcd67883aa47c0cd8385c6b"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
SEAL_REMOTE = "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/000393.json"
SEAL_REMOTE_SHA = "f4fb8565385c4a8748db9f6736e77452d65ad59c806f5f9a46863998de28ea99"
ALLOWED = ("D1_TRAINING", "D2_AUGMENTED_TRAINING", "MODEL_SELECTION_REGISTRY", "PROVENANCE_VERIFY")
CELLS = ("P0", "P1", "V0", "V1")
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
FIT_ORDER = tuple((cell, seed) for seed in FIT_SEEDS for cell in CELLS) + tuple(("D2_augmented", seed) for seed in FIT_SEEDS)
ACCOUNTING = {"load_state", "append_event", "validate_stage_order", "terminal_population"}
MODEL_EXPORTS = {"model_authority", "load_boundary_manifest", "load_d2_rows", "train_records"}
SOURCE_PATHS = {
    "authority": "src/mise/reviewer_round2_d_stage1_authority.py",
    "coordinator": "scripts/run_reviewer_round2_d_stage1.py",
    "registry": "scripts/validate_reviewer_round2_d_stage1_registry.py",
}
REQUIRED_SOURCES = (
    "src/mise/reviewer_round2_d_stage1_training_runtime.py",
    SCRIPT,
    "tests/test_reviewer_round2_d_stage1_training_runtime.py",
    "src/mise/reviewer_round2_d_stage1_training_witness.py",
    "src/mise/reviewer_round2_d_stage1_training_audit.py",
    "scripts/preflight_reviewer_round2_d_stage1_training.py",
)
SEALS = {
    "manifest": {"path": "data/reviewer_round2_experiment_d_v1/manifests/train_validation/records.json", "sha256": "81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2", "bytes": 2042462},
    "audit": {"path": "data/reviewer_round2_experiment_d_v1/manifests/train_validation/seal_audit.json", "sha256": "ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2", "bytes": 976199},
    "stage1_validation": {"path": "data/reviewer_round2_experiment_d_v1/manifests/train_validation/stage1_audit.json", "sha256": "28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277", "bytes": 745813},
}
_CACHE = {}
_TRAINING_ISOLATION_INSTALLED = False


def require(condition, message):
    if not condition:
        raise PermissionError("TRAINING_CONTINUATION_DENIED: " + message)


def validate_scope(operation, *, seed=None, cell=None, fit_seed=None):
    require(operation in ALLOWED, "Only 25 fixed fits, registry and registry remote verification are authorized")
    require(seed is None, "No scientific source may be selected")
    if operation in ALLOWED[:2]:
        require(type(fit_seed) is int and fit_seed in FIT_SEEDS, "Unregistered fitting seed")
        require(cell in CELLS if operation == "D1_TRAINING" else cell == "D2_augmented", "Operation/family mismatch")
    else:
        require(cell is None and fit_seed is None, "Metadata operation cannot select a model fit")


def validate_continuation(document):
    require(document.get("schema") == "mise.D.stage1.training-continuation.v1", "Unknown continuation schema")
    require(document.get("baseline_repository_head") == BASE, "Wrong accepted baseline")
    require(document.get("allowed_operations") == list(ALLOWED), "Operation scope changed")
    require(document.get("fit_order") == [{"cell": cell, "fit_seed": seed} for cell, seed in FIT_ORDER], "Frozen fit order changed")
    require(document.get("training_authorized") is True, "Current explicit training approval missing")
    for key in ("model_inference_authorized", "scientific_analysis_authorized", "final_test_collection_authorized", "study_collection_authorized"):
        require(document.get(key) is False, "Forbidden continuation permission: " + key)
    for key, path, digest in (
        ("original_stage1_authority", recovery.AUTHORITY, recovery.AUTHORITY_SHA),
        ("recovery_amendment", recovery.AMENDMENT, AMENDMENT_SHA),
        ("recovery_adoption", recovery.ADOPTION, ADOPTION_SHA),
        ("accepted_seal_remote", SEAL_REMOTE, SEAL_REMOTE_SHA),
    ):
        require(document.get(key, {}).get("path") == path and document[key].get("sha256") == digest, "Frozen binding changed: " + key)
    require(document.get("accepted_training_seal") == SEALS, "Accepted input seal changed")
    require(document.get("approval", {}).get("path") == APPROVAL, "Wrong author approval archive")
    sources = document.get("continuation_source_sha256", {})
    require(isinstance(sources, dict) and set(REQUIRED_SOURCES) <= set(sources), "Incomplete continuation code registry")
    require(all(isinstance(name, str) and name.startswith(("src/mise/", "scripts/", "tests/"))
                and Path(name).suffix == ".py" and ".." not in Path(name).parts
                and isinstance(digest, str) and len(digest) == 64 for name, digest in sources.items()), "Malformed continuation source registry")
    require(document.get("live_preflight_path") == LIVE_PREFLIGHT, "Canonical live preflight required")
    return document


def validate_test_report(tests, document, *, source_hashes):
    require(tests.get("schema") == "mise.D.stage1.training-continuation-tests.v1" and tests.get("status") == "PASS", "Pure regressions did not pass")
    require(tests.get("continuation_source_sha256") == document["continuation_source_sha256"], "Tested continuation code differs")
    rows = tests.get("results", [])
    require(isinstance(rows, list) and rows and len({row.get("test") for row in rows}) == len(rows), "Missing/duplicate regression suites")
    required_tests = {name for name in document["continuation_source_sha256"] if name.startswith("tests/")}
    require(required_tests <= {row.get("test") for row in rows}, "New regression suite omitted")
    for row in rows:
        require(row.get("test") in source_hashes and row.get("source_sha256") == source_hashes[row["test"]], "Regression source changed")
        require(row.get("passed") is True and type(row.get("return_code")) is int and row["return_code"] == 0
                and type(row.get("count")) is int and row["count"] > 0, "Empty or failing regression suite")
    require(tests.get("test_count") == sum(row["count"] for row in rows), "Regression count differs")
    for key in ("scientific_collection_training_inference", "native_environments_constructed", "checkpoints_loaded"):
        require(tests.get(key) is False, "Regressions included scientific work")


def read_continuation(*, root=ROOT):
    """Verify exact committed code, approval and inputs against live private HEAD."""
    root = Path(root).resolve()
    path = original_authority.safe_path(CONTINUATION, root=root)
    document = validate_continuation(yaml.safe_load(path.read_text()))
    paths = [path]
    for key in ("original_stage1_authority", "recovery_amendment", "recovery_adoption", "accepted_seal_remote", "approval", "pure_tests"):
        paths.append(original_authority.verify_descriptor(document[key], root=root))
    for binding in document["accepted_training_seal"].values():
        paths.append(original_authority.verify_descriptor(binding, root=root))
    for name, digest in document["continuation_source_sha256"].items():
        source = original_authority.safe_path(name, root=root)
        require(original_authority.sha256(source) == digest, "Continuation source changed: " + name)
        paths.append(source)
    tests = json.loads(original_authority.verify_descriptor(document["pure_tests"], root=root).read_text())
    source_hashes = {row["test"]: original_authority.sha256(original_authority.safe_path(row["test"], root=root)) for row in tests.get("results", [])}
    validate_test_report(tests, document, source_hashes=source_hashes)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    for source in paths:
        relative = str(source.relative_to(root))
        require(subprocess.check_output(["git", "show", head + ":" + relative], cwd=root) == source.read_bytes(), "Continuation input is not exactly committed: " + relative)
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=root, capture_output=True).returncode == 0, "HEAD does not descend from accepted seal")
    original_authority.verify_remote_binding(path, original_authority.sha256(path), root=root)
    return document


def validate_live_preflight(report):
    require(report.get("schema") == "mise.D.stage1.training-preflight.v1" and report.get("status") == "PASS_BEFORE_FIT_1", "Live training preflight has not passed")
    require(report.get("repository_head") == report.get("remote_head") and isinstance(report.get("repository_head"), str)
            and len(report["repository_head"]) == 40, "Preflight local/remote HEAD mismatch")
    require(report.get("authority_sha256") == recovery.AUTHORITY_SHA and report.get("recovery_amendment_sha256") == AMENDMENT_SHA
            and report.get("recovery_adoption_sha256") == ADOPTION_SHA, "Preflight frozen bindings differ")
    require(report.get("training_seal") == SEALS and report.get("preservation_verified") is True, "Preflight preservation/seal verification missing")
    require(report.get("continuation", {}).get("path") == CONTINUATION, "Preflight bound another continuation")
    return report


def verify_live_preflight(*, root=ROOT):
    root = Path(root).resolve()
    report = validate_live_preflight(json.loads((root / LIVE_PREFLIGHT).read_text()))
    original_authority.verify_descriptor(report["continuation"], root=root)
    require(subprocess.run(["git", "merge-base", "--is-ancestor", report["repository_head"], "HEAD"], cwd=root, capture_output=True).returncode == 0,
            "Preflight commit is not an ancestor of current HEAD")
    return report


def transform_interface_source(kind, source):
    """Closed import-only routing, with whole-AST reverse-equivalence proof."""
    require(kind in (*SOURCE_PATHS, "train_reviewer_round2_d1", "train_reviewer_round2_d2_augmented", "reviewer_round2_d_models"), "Unregistered private interface")
    tree = ast.parse(source) if isinstance(source, str) else copy.deepcopy(source)
    original = ast.dump(tree, include_attributes=False)
    changes, originals = [], {}
    class Routes(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            selected, target = set(), None
            if node.module == "mise.reviewer_round2_d_stage1_ledger":
                selected, target = ACCOUNTING, RECOVERY_MODULE
            elif node.module == "mise.reviewer_round2_d_stage1_authority" and kind in ("coordinator", "registry"):
                selected, target = {"authorize_operation"}, MODULE
            elif node.module == "mise.reviewer_round2_d_stage1_bridge":
                selected, target = {"load_frozen_module", "authorize"}, MODULE
            elif node.module == "mise.reviewer_round2_d_stage1_frozen_models":
                selected, target = MODEL_EXPORTS | {"CELLS", "FIT_SEEDS"}, MODULE
            elif node.module == "validate_reviewer_round2_d_stage1_registry" and kind == "coordinator":
                selected, target = {"run"}, MODULE
            moved = [alias for alias in node.names if alias.name in selected]
            if not moved:
                return node
            originals[node.lineno] = copy.deepcopy(node)
            kept = [alias for alias in node.names if alias.name not in selected]
            replacement = []
            if kept:
                replacement.append(ast.copy_location(ast.ImportFrom(module=node.module, names=kept, level=node.level), node))
            replacement.append(ast.copy_location(ast.ImportFrom(module=target, names=moved, level=node.level), node))
            changes.append({"line": node.lineno, "old_module": node.module, "new_module": target, "names": [a.name for a in moved],
                            "expected": [ast.dump(n, include_attributes=False) for n in replacement]})
            return replacement
    tree = Routes().visit(tree)
    require(bool(changes), "Expected interface routes absent")
    seen = {}
    class Reverse(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            change = next((c for c in changes if c["line"] == node.lineno), None)
            if change is None:
                return node
            index = seen.get(node.lineno, 0)
            require(index < len(change["expected"]) and ast.dump(node, include_attributes=False) == change["expected"][index], "Unexpected transformed import")
            seen[node.lineno] = index + 1
            require(index < 2, "Unexpected import partition")
            return copy.deepcopy(originals[node.lineno]) if index == 0 else None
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
        module = types.ModuleType("mise._stage1_training_" + kind)
        module.__file__ = str(ROOT / SCRIPT) if kind == "coordinator" else str(path)
        module.__package__ = "mise"
        module.__training_interface_proof__ = proof
        exec(compile(tree, str(path), "exec"), module.__dict__)
        if kind == "coordinator":
            original_collect = module.collect_evidence
            def collect_with_witness(operation, output, assignment_dir):
                evidence = original_collect(operation, output, assignment_dir)
                if operation in ALLOWED[:2]:
                    state = recovery.load_state(ROOT / recovery.LEDGER, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA,
                                                review_protocol_sha256=recovery.REVIEW_SHA)
                    claim = state["active"]
                    require(claim and claim["operation"] == operation, "Missing exact active fit at terminal validation")
                    from mise.reviewer_round2_d_stage1_training_audit import verify_fit_before_terminal
                    evidence["training_witness"] = verify_fit_before_terminal(root=ROOT, cell=claim["cell"], fit_seed=claim["fit_seed"],
                        assignment_dir=assignment_dir, training_seal=claim["input_seals"])
                return evidence
            module.collect_evidence = collect_with_witness
            module.__additive_metadata_hook__ = "training_witness validation before original strict verify_terminal"
        _CACHE[kind] = module
    return _CACHE[kind]


def validate_continuation_state(operation, state, *, cell=None, fit_seed=None):
    require(not state.get("final_test") and not state.get("final_seal") and not state.get("export"), "Unauthorized later-stage state exists")
    require(state.get("tv_seal") == SEALS and state.get("tv_remote", {}).get("sequence") == 393, "Accepted train/validation barrier missing")
    require(state.get("accounting_recovery", {}).get("descriptor", {}).get("sha256") == ADOPTION_SHA, "Recovery overlay changed")
    entry = state.get("validation", {}).get(14128, {})
    require(entry.get("status") == recovery.RECOVERED and entry.get("original_outer_exit_code") is None
            and entry.get("original_outer_exit_status") == entry.get("original_outer_reap_status") == recovery.UNKNOWN, "14128 recovery/UNKNOWN lifecycle changed")
    require([(r.get("cell"), r.get("fit_seed")) for r in state.get("fits", [])] == list(FIT_ORDER[:len(state.get("fits", []))])
            and len(state.get("fits", [])) <= 25, "Complete fits do not match frozen order")
    if operation == "PROVENANCE_VERIFY":
        require(state.get("registry") and not state.get("registry_remote") and len(state.get("fits", [])) == 25, "Only completed registry remote barrier authorized")
    else:
        require(not state.get("registry_remote"), "Continuation ended at registry remote barrier")


def authorize_operation(operation, authority_path, *, output, seed=None, cell=None, fit_seed=None,
                        root=ROOT, check_order=True, embedded_continuation=False, for_claim=False):
    validate_scope(operation, seed=seed, cell=cell, fit_seed=fit_seed)
    require(Path(root).resolve() == ROOT.resolve(), "Runtime root overrides forbidden")
    require(not embedded_continuation, "No physical continuation is authorized")
    read_continuation(root=root)
    verify_live_preflight(root=root)
    guard = _load_private("authority").authorize_operation(operation, authority_path, output=output, seed=seed, cell=cell,
        fit_seed=fit_seed, root=root, check_order=check_order, embedded_continuation=False, for_claim=for_claim)
    validate_continuation_state(operation, guard["state"], cell=cell, fit_seed=fit_seed)
    for completed in guard["state"].get("fits", []):
        outer = json.loads(original_authority.verify_descriptor(completed["parent_exit"], root=root).read_text())
        witness = outer.get("evidence", {}).get("training_witness")
        require(isinstance(witness, dict), "Earlier fit lacks required live witness binding")
        original_authority.verify_descriptor(witness, root=root)
    return guard


def authorize(operation, *, mode, protocol, output, seed=None, population=None):
    require(mode == "scientific" and operation == "training", "No commissioning, collection, inference or analysis helper authorized")
    name, fit = original_bridge.mapped_operation(operation, output, seed=seed, population=population)
    guard = authorize_operation(name, protocol, output=output, seed=seed, **fit)
    return {**guard, "operation": operation, "stage1_operation": name, "population": population or "d1"}


def _observed_trainer_main(original_main, argv):
    """Install observers only inside the exact durable registered training child."""
    global _TRAINING_ISOLATION_INSTALLED
    import os
    state = recovery.load_state(ROOT / recovery.LEDGER, recovery.AUTHORITY_SHA, recovery.AUTHORITY_SHA, review_protocol_sha256=recovery.REVIEW_SHA)
    claim = state.get("active")
    require(claim and claim.get("operation") in ALLOWED[:2] and claim.get("started", {}).get("pid") == os.getpid(), "Observer requires exact durably started training child")
    from mise.reviewer_round2_d_stage1_training_witness import installed_observers, training_access_guard
    if not _TRAINING_ISOLATION_INSTALLED:
        sys.addaudithook(training_access_guard)
        _TRAINING_ISOLATION_INSTALLED = True
    models = load_frozen_module("reviewer_round2_d_models")
    assignment_dir = ROOT / recovery.LEDGER / "assignments" / claim["assignment_id"]
    with installed_observers(models, cell=claim["cell"], fit_seed=claim["fit_seed"], assignment_dir=assignment_dir,
                             training_seal=claim["input_seals"], root=ROOT):
        return original_main(argv)


def load_frozen_module(name):
    require(name in ("train_reviewer_round2_d1", "train_reviewer_round2_d2_augmented", "reviewer_round2_d_models"), "No collection, inference or other model entrypoint may load")
    path = ROOT / original_bridge.FROZEN_SOURCES[name]
    freeze = json.loads((ROOT / "eval/research/reviewer_round2_d_source_freeze_v3.json").read_text())
    require(original_authority.sha256(path) == freeze["source_sha256"][original_bridge.FROZEN_SOURCES[name]], "Frozen scientific source changed")
    if name not in _CACHE:
        old_tree, old_proof = original_bridge.transform_frozen_source(name, path.read_text())
        tree, proof = transform_interface_source(name, old_tree)
        module_name = "mise._stage1_training_" + name
        module = types.ModuleType(module_name)
        module.__file__ = str(path)
        module.__package__ = "mise"
        module.__stage1_interface_proof__ = old_proof
        module.__training_interface_proof__ = proof
        sys.modules[module_name] = module
        try:
            exec(compile(tree, str(path), "exec"), module.__dict__)
            if name.startswith("train_"):
                original_main = module.main
                module.main = lambda argv=None: _observed_trainer_main(original_main, argv)
        except BaseException:
            del sys.modules[module_name]
            raise
        _CACHE[name] = module
    return _CACHE[name]


def __getattr__(name):
    if name not in MODEL_EXPORTS:
        raise AttributeError(name)
    return getattr(load_frozen_module("reviewer_round2_d_models"), name)


def train_records(*args, **kwargs):
    """Late-bound observer route: trainer imports cannot capture an old hook."""
    return load_frozen_module("reviewer_round2_d_models").train_records(*args, **kwargs)


def run(authority_path, output, training_seal, fit_witnesses, *, root=ROOT):
    """Registry metadata hook; the original complete registry builder is intact."""
    authorize_operation("MODEL_SELECTION_REGISTRY", authority_path, output=output, root=root)
    from mise.reviewer_round2_d_stage1_training_audit import verify_registry_inputs
    verify_registry_inputs(root=root, training_seal=training_seal, fit_witnesses=fit_witnesses)
    return _load_private("registry").run(authority_path, output, training_seal, fit_witnesses, root=root)


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--operation", choices=ALLOWED, required=True)
    result.add_argument("--authority", required=True)
    result.add_argument("--cell", choices=(*CELLS, "D2_augmented"))
    result.add_argument("--fit-seed", type=int, choices=FIT_SEEDS)
    result.add_argument("--pretrained-weights")
    result.add_argument("--device", default="cuda")
    result.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    result.add_argument("--release-fd", type=int, help=argparse.SUPPRESS)
    return result


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parser().parse_args(argv)
    validate_scope(args.operation, cell=args.cell, fit_seed=args.fit_seed)
    if args.operation in ALLOWED[:2]:
        require(args.pretrained_weights is not None and args.device == "cuda", "Exact frozen CUDA training and pretrained file required")
    else:
        require(args.pretrained_weights is None, "Metadata operation cannot load initialization")
    return _load_private("coordinator").main(argv)
