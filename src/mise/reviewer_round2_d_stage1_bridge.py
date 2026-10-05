"""Audited import routing around unchanged frozen scientific source files.

No existing module is monkeypatched. A private module is compiled from exact
hash-bound source after ONLY enumerated authority/helper import rewrites and
the collection parent's worker-entrypoint routing. All other AST is identical.
Nothing native/model-related is imported merely by importing this bridge.
"""
from __future__ import annotations
import ast
import copy
import json
from pathlib import Path
import sys
import types

from mise.reviewer_round2_d_authority import (
    ROOT, COMMISSION_ROOT, repo_path, sha256, write_new, canonical_worker_output,
    verify_claim, verify_completion,
)
from mise.reviewer_round2_d_stage1_authority import (
    DATA, MODELS, authorize_operation, require, safe_path,
)

FROZEN_SOURCES = {
    "collect_reviewer_round2_d1": "scripts/collect_reviewer_round2_d1.py",
    "seal_reviewer_round2_d_data": "scripts/seal_reviewer_round2_d_data.py",
    "train_reviewer_round2_d1": "scripts/train_reviewer_round2_d1.py",
    "train_reviewer_round2_d2_augmented": "scripts/train_reviewer_round2_d2_augmented.py",
    "seal_reviewer_round2_d_models": "scripts/seal_reviewer_round2_d_models.py",
    "reviewer_round2_d_models": "src/mise/learning/reviewer_round2_d_models.py",
}
IMPORT_ROUTES = {
    "mise.reviewer_round2_d_authority": "mise.reviewer_round2_d_stage1_bridge",
    "mise.learning.reviewer_round2_d_models": "mise.reviewer_round2_d_stage1_frozen_models",
}
WORKER = "scripts/collect_reviewer_round2_d_stage1_source.py"
_CACHE = {}
_COLLECTION_GUARD_INSTALLED = False


def mapped_operation(operation, output, *, seed=None, population=None):
    """Closed compatibility mapping; no generic execution capability survives."""
    if operation in ("closed_loop", "inference", "analysis"):
        raise PermissionError("STAGE1_DENIED: Frozen generic operation is forbidden: " + operation)
    relative = str(safe_path(output).relative_to(ROOT))
    if operation == "collection":
        if type(seed) is int:
            name = ("D1_TRAIN_COLLECTION" if 14001 <= seed <= 14100 else
                    "D1_VALIDATION_COLLECTION" if 14101 <= seed <= 14130 else
                    "D1_FINAL_TEST_COLLECTION" if 14131 <= seed <= 14180 else None)
            require(name is not None, "Unassigned source seed")
            return name, {}
        if relative == DATA + "/manifests/train_validation":
            return "TRAIN_VALIDATION_SEAL", {}
        if relative == DATA + "/manifests/final_test":
            return "DATA_SEAL", {}
    elif operation == "training":
        if relative == MODELS + "/model_selection_registry.json":
            return "MODEL_SELECTION_REGISTRY", {}
        for cell in ("P0", "P1", "V0", "V1", "D2_augmented"):
            for fit in (42, 123, 2026, 3407, 7777):
                expected = (f"{MODELS}/d2_augmented/seed_{fit}" if cell == "D2_augmented" else
                            f"{MODELS}/d1/{cell}/seed_{fit}")
                if relative == expected:
                    require(population == ("d2" if cell == "D2_augmented" else "d1"), "Fit population mismatch")
                    return ("D2_AUGMENTED_TRAINING" if cell == "D2_augmented" else "D1_TRAINING"), {"cell": cell, "fit_seed": fit}
    raise PermissionError("STAGE1_DENIED: No compatibility route for this operation/output")


def collection_access_guard(event, args):
    """Process-local negative capability after collection authorization."""
    if event == "import" and args:
        name = str(args[0])
        require(not any(name == p or name.startswith(p + ".") for p in
                        ("torch", "torchvision", "mise.learning", "mise.reviewer_round2_d_stage1_frozen_models")),
                "Collection cannot import learned-model modules")
    if event == "open" and args and isinstance(args[0], (str, bytes, Path)):
        path = Path(args[0].decode() if isinstance(args[0], bytes) else args[0])
        require(path.suffix.lower() not in (".pt", ".pth", ".safetensors") and
                not path.resolve().is_relative_to((ROOT / "artifacts/models").resolve()),
                "Collection cannot open checkpoints")


def install_collection_isolation():
    global _COLLECTION_GUARD_INSTALLED
    if not _COLLECTION_GUARD_INSTALLED:
        require(not any(n == "torch" or n.startswith("torch.") or n.startswith("mise.learning.") for n in sys.modules),
                "Collection must start in a fresh model-free process")
        sys.addaudithook(collection_access_guard)
        _COLLECTION_GUARD_INSTALLED = True


def authorize(operation, *, mode, protocol, output, seed=None, population=None):
    require(mode == "scientific", "Stage 1 bridge cannot rerun commissioning")
    name, fit = mapped_operation(operation, output, seed=seed, population=population)
    guard = authorize_operation(name, protocol, output=output, seed=seed, **fit)
    if name == "D1_FINAL_TEST_COLLECTION":
        authorize_operation("D1_FINAL_TEST_SCHEDULE_CONTINUATION", protocol, output=output,
                            seed=seed, embedded_continuation=True)
    if seed is not None and operation == "collection":
        install_collection_isolation()
    # Frozen routines expect the generic operation spelling, but its permission
    # has already been resolved to one exact enumerated Stage 1 operation.
    return {**guard, "operation": operation, "stage1_operation": name,
            "population": population or "d1"}


def transform_frozen_source(name, source, *, root=ROOT):
    """Pure AST transformation and reverse-equivalence proof for tests/audit."""
    require(name in FROZEN_SOURCES, "Unregistered frozen entrypoint")
    tree = ast.parse(source)
    original = ast.dump(tree, include_attributes=False)
    changed = []
    worker_pattern = ast.dump(ast.parse("str(Path(__file__).resolve())", mode="eval").body, include_attributes=False)
    class Routes(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if node.module in IMPORT_ROUTES:
                changed.append(("import", node.lineno, node.module, IMPORT_ROUTES[node.module]))
                node.module = IMPORT_ROUTES[node.module]
            return node
        def visit_Call(self, node):
            if name == "collect_reviewer_round2_d1" and ast.dump(node, include_attributes=False) == worker_pattern:
                changed.append(("worker", node.lineno, "str(Path(__file__).resolve())", str(Path(root) / WORKER)))
                return ast.copy_location(ast.Constant(str(Path(root) / WORKER)), node)
            return self.generic_visit(node)
    transformed = Routes().visit(tree)
    require(bool(changed), "Frozen entrypoint has no expected adapter route")
    require(sum(row[0] == "worker" for row in changed) == int(name == "collect_reviewer_round2_d1"), "Unexpected worker-route count")
    # Reverse only the exact nodes we changed; require the entire scientific
    # syntax tree (not selected functions or substrings) to match the original.
    restored = copy.deepcopy(transformed)
    changes = {(kind, line): old for kind, line, old, new in changed}
    class Reverse(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if ("import", node.lineno) in changes:
                node.module = changes["import", node.lineno]
            return node
        def visit_Constant(self, node):
            if ("worker", node.lineno) in changes and node.value == str(Path(root) / WORKER):
                return ast.copy_location(ast.parse(worker_pattern_source, mode="eval").body, node)
            return node
    worker_pattern_source = "str(Path(__file__).resolve())"
    restored = Reverse().visit(restored)
    require(ast.dump(restored, include_attributes=False) == original, "Non-interface scientific AST mutation")
    return ast.fix_missing_locations(transformed), {"module": name, "routes": changed,
        "scientific_AST_reverse_equality": True, "original_source_sha256": __import__("hashlib").sha256(source.encode()).hexdigest()}


def load_frozen_module(name):
    """Only a registered, hash-bound module; never an arbitrary user script."""
    require(name in FROZEN_SOURCES, "Unregistered/forbidden frozen entrypoint")
    freeze = json.loads((ROOT / "eval/research/reviewer_round2_d_source_freeze_v3.json").read_text())
    path = ROOT / FROZEN_SOURCES[name]
    require(sha256(path) == freeze["source_sha256"][FROZEN_SOURCES[name]], "Immutable scientific source hash changed")
    if name in _CACHE:
        return _CACHE[name]
    tree, proof = transform_frozen_source(name, path.read_text())
    module_name = "mise._stage1_frozen_" + name
    module = types.ModuleType(module_name)
    module.__file__ = str(path)
    module.__package__ = "mise"
    module.__stage1_interface_proof__ = proof
    sys.modules[module_name] = module
    try:
        exec(compile(tree, str(path), "exec"), module.__dict__)
    except BaseException:
        del sys.modules[module_name]
        raise
    _CACHE[name] = module
    return module


frozen = load_frozen_module
