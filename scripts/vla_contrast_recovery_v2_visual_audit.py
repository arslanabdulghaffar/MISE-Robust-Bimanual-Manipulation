"""Mixed-root routing adapter for the unchanged frozen native-PNG validator.

Only evidence-directory lookup and inventory traversal are adapted. Every
frozen identity, pixel, hash, transform, reach and missing/extra-file check is
executed from its hash-bound original function body. No image is rewritten.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import inspect
from pathlib import Path

import vla_five_checkpoint_contrast_visual_audit as frozen


SOURCE = "scripts/vla_five_checkpoint_contrast_visual_audit.py"


def _mixed_files(root, namespaces):
    for relative in sorted(set(namespaces.values())):
        namespace = frozen.safe_path(root, relative)
        frozen.require(namespace.is_dir(), "Selected native evidence namespace missing")
        yield from namespace.rglob("*")


def _routed_function(namespace_map):
    """Two audited AST routing edits; no frozen scientific check is replaced."""
    source = inspect.getsource(frozen.validate_visualization)
    tree = ast.parse(source)
    function = tree.body[0]
    selected_loops = [node for node in function.body if isinstance(node, ast.For)
                      and isinstance(node.target, ast.Tuple) and ast.unparse(node.target) == "(variant, (model, severity))"]
    frozen.require(len(selected_loops) == 1, "Frozen selected-stream loop changed")
    loop = selected_loops[0]
    frozen.require(isinstance(loop.body[0], ast.If) and ast.unparse(loop.body[0].test) == "model is None"
                   and len(loop.body[0].body) == 1 and isinstance(loop.body[0].body[0], ast.Continue),
                   "Frozen ungated exclusion changed")
    routing = ast.parse("namespace_relative = _variant_namespaces[variant]\n"
                        "namespace = safe_path(root, namespace_relative)\n"
                        "require(namespace.is_dir(), 'Selected native evidence namespace missing')\n").body
    loop.body[1:1] = routing
    inventory_loops = [node for node in function.body if isinstance(node, ast.For)
                       and ast.unparse(node.iter) == "namespace.rglob('*')"]
    frozen.require(len(inventory_loops) == 1, "Frozen evidence inventory loop changed")
    inventory_loops[0].iter = ast.parse("_iter_mixed_files(root, _variant_namespaces)", mode="eval").body
    ast.fix_missing_locations(tree)
    globals_view = dict(vars(frozen))
    globals_view.update(_variant_namespaces=copy.deepcopy(namespace_map), _iter_mixed_files=_mixed_files)
    exec(compile(tree, "<hash-bound-frozen-native-audit-with-V2-root-routing>", "exec"), globals_view)
    return globals_view["validate_visualization"], hashlib.sha256(source.encode()).hexdigest()


def validate_mixed_visualization(protocol, rows, root, variant_namespaces):
    root = Path(root)
    expected_variants = {f"model_{model}_{condition}" for model in frozen.MODELS for condition in frozen.FACTORS}
    frozen.require(set(variant_namespaces) == expected_variants, "Mixed native evidence needs the exact fifteen selected streams")
    namespaces = {name: str(value) for name, value in variant_namespaces.items()}
    for value in namespaces.values():
        frozen.safe_path(root, value)
    source = frozen.safe_path(root, SOURCE)
    frozen.require(frozen.sha(source) == protocol["source_sha256"][SOURCE], "Frozen native visual validator source changed")
    routed, function_sha = _routed_function(namespaces)
    protocol_view = copy.deepcopy(protocol)
    # The original pre-loop existence check remains active on a declared root;
    # per-stream checks then validate every routed root, including V1 evidence.
    protocol_view["outputs"]["visualization"] = namespaces["model_42_clean"]
    result = routed(protocol_view, rows, root)
    result["v2_mixed_root_routing"] = {"variant_namespaces": namespaces,
                                       "original_validator": {"path": SOURCE, "sha256": frozen.sha(source), "function_source_sha256": function_sha},
                                       "routing_edits": ["per-selected-stream namespace lookup", "union inventory of declared namespaces"],
                                       "scientific_checks_modified": False, "pixels_or_manifests_modified": False}
    return result
