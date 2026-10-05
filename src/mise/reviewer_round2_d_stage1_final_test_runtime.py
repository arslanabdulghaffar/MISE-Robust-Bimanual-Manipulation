"""Implementation-review boundary for the additive, model-blind final-test APIs.

This version deliberately grants NO execution authority. A later explicit
author resumption is required before source 14131, sealing or export. Read-only
inspection and explicitly synthetic tests are the only current entry points.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = "b5bc971bf0b215c5afb42f61fa320852b8327cd4"
STATUS = "FINAL_TEST_INTERFACE_READY_FOR_EXECUTION_REVIEW"
MANIFEST = "eval/research/reviewer_round2_experiment_d_final_test_interface_v1.yaml"
ALLOWED = ("D1_FINAL_TEST_COLLECTION", "D1_FINAL_TEST_SCHEDULE_CONTINUATION",
           "DATA_SEAL", "BLIND_ANNOTATION_EXPORT", "PROVENANCE_VERIFY")
SEEDS = tuple(range(14131, 14181))
AUTHORITY = "eval/research/reviewer_round2_experiment_d_execution_stage1_authority_v2.yaml"
AUTHORITY_SHA = "f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420"
REVIEW_SHA = "71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2"
REGISTRY = "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json"
REGISTRY_SHA = "8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d"
FREEZE_COMMIT = "513c946e8aabda016f99e4cb15409160dc79d2ac"
FLAGS = ("execution_authorized", "training_authorized", "study_collection_authorized",
         "final_test_collection_authorized", "model_inference_authorized",
         "scientific_analysis_authorized", "annotation_export_authorized")
FORBIDDEN_IMPORTS = ("torch", "torchvision", "mujoco", "dm_control", "gymnasium", "mise.learning")
PAYLOAD_SUFFIXES = {".pt", ".pth", ".safetensors", ".onnx"}
_GUARD_INSTALLED = False


def require(value, message):
    if not value:
        raise PermissionError("FINAL_TEST_INTERFACE_REVIEW_ONLY: " + message)


def validate_scope(operation, *, seed=None, cell=None, fit_seed=None,
                   embedded_continuation=False):
    require(operation in ALLOWED, "Unknown or forbidden final-test operation")
    require(cell is None and fit_seed is None, "Training/model selection is outside scope")
    if operation in ALLOWED[:2]:
        require(type(seed) is int and seed in SEEDS, "Only the 50 assigned final-test seeds exist")
    else:
        require(seed is None, "Metadata operation cannot select a physical source")
    require(embedded_continuation is (operation == "D1_FINAL_TEST_SCHEDULE_CONTINUATION"),
            "Continuation may only be embedded in its one active source")


def authorize_operation(operation, authority_path, *, output, seed=None, cell=None,
                        fit_seed=None, root=ROOT, check_order=True,
                        embedded_continuation=False, for_claim=False):
    """Fail before files/processes/models; no flag or CLI can activate this turn."""
    validate_scope(operation, seed=seed, cell=cell, fit_seed=fit_seed,
                   embedded_continuation=embedded_continuation)
    require(False, "IMPLEMENTATION_ONLY_PENDING_AUTHOR_EXECUTION_APPROVAL; source 14131 must not start")


def validate_manifest(document):
    require(document.get("schema") == "mise.D.stage1.final-test-interface.v1", "Wrong interface schema")
    require(document.get("status") == STATUS and document.get("baseline_repository_head") == BASE,
            "Wrong baseline or execution-review status")
    require(document.get("future_operation_scope") == list(ALLOWED) and
            document.get("final_test_seeds") == list(SEEDS), "Operation/seed scope changed")
    require(all(document.get(flag) is False for flag in FLAGS), "Current-turn execution is forbidden")
    require(document.get("original_authority", {}).get("path") == AUTHORITY and
            document["original_authority"].get("sha256") == AUTHORITY_SHA, "Authority binding changed")
    require(document.get("review_protocol_sha256") == REVIEW_SHA, "Review protocol changed")
    require(document.get("registry", {}).get("path") == REGISTRY and
            document["registry"].get("sha256") == REGISTRY_SHA and
            document.get("registry_freeze_commit") == FREEZE_COMMIT and
            document.get("registry_remote_event") == 472, "Frozen registry barrier changed")
    sources = document.get("interface_source_sha256", {})
    required = {
        "src/mise/reviewer_round2_d_stage1_final_test_runtime.py",
        "src/mise/reviewer_round2_d_stage1_final_test_replay.py",
        "src/mise/reviewer_round2_d_stage1_annotations_v2.py",
        "src/mise/reviewer_round2_d_stage1_final_provenance.py",
    }
    require(required <= set(sources), "Incomplete implementation registry")
    require(all(isinstance(name, str) and name.startswith(("src/mise/", "scripts/", "tests/")) and
                ".." not in Path(name).parts and name.endswith(".py") and
                isinstance(digest, str) and len(digest) == 64 and
                set(digest) <= set("0123456789abcdef") for name, digest in sources.items()),
            "Invalid implementation descriptor")
    require(document.get("private_map_retention") == "LOCAL_RESTRICTED_CONTENT_HASH_SIZE_PROVENANCE_ONLY",
            "Private identity mapping must not become a public artifact")
    return document


def read_manifest(*, root=ROOT, require_committed=False):
    from mise.reviewer_round2_d_stage1_ledger import verify_descriptor, sha256
    root = Path(root).resolve()
    document = validate_manifest(yaml.safe_load((root / MANIFEST).read_text()))
    paths = [MANIFEST]
    for name, digest in document["interface_source_sha256"].items():
        verify_descriptor({"path": name, "sha256": digest}, root=root)
        paths.append(name)
    for key in ("original_authority", "approval", "approval_archive", "prior_no_change_finding", "pure_tests"):
        verify_descriptor(document[key], root=root)
        paths.append(document[key]["path"])
    tests = json.loads((root / document["pure_tests"]["path"]).read_text())
    require(tests.get("status") == "PASS" and tests.get("interface_source_sha256") ==
            document["interface_source_sha256"], "Tested and current implementation differ")
    require(tests.get("scientific_execution") is False and tests.get("scientific_checkpoint_payloads_opened") == 0,
            "Pure tests must be model/simulator-free")
    require(tests.get("test_count") == sum(row["count"] for row in tests["results"]) and
            all(row["passed"] and row["return_code"] == 0 and row["count"] > 0 and
                sha256(root / row["test"]) == row["source_sha256"] for row in tests["results"]),
            "Incomplete/changed test suite evidence")
    if require_committed:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        for path in paths:
            require(subprocess.check_output(["git", "show", head + ":" + path], cwd=root) ==
                    (root / path).read_bytes(), "Interface bytes are not exactly committed: " + path)
    return document


def _scientific_payload(path):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT / "artifacts/models"):
        return path.suffix.lower() != ".json"
    # Synthetic dummy bytes in external temporary directories are not models.
    return path.suffix.lower() in PAYLOAD_SUFFIXES and (
        path.is_relative_to(ROOT) or path.is_relative_to(Path("/root/.cache/torch")))


def review_access_guard(event, args):
    """Negative capability for this implementation/pure-test/preflight phase."""
    if event == "import" and args:
        name = str(args[0])
        require(not any(name == p or name.startswith(p + ".") for p in FORBIDDEN_IMPORTS),
                "Model/simulator imports are forbidden in implementation preflight")
    if event == "open" and args and isinstance(args[0], (str, bytes, Path)):
        raw = args[0].decode() if isinstance(args[0], bytes) else args[0]
        path = Path(raw).resolve()
        require(not _scientific_payload(path), "Scientific checkpoint payload access is forbidden")
        mode = args[1] if len(args) > 1 else None
        flags = args[2] if len(args) > 2 else 0
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)))
        protected = (ROOT / "data/reviewer_round2_experiment_d_v1", ROOT / "artifacts/models",
                     ROOT / "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger")
        require(not writing or not any(path.is_relative_to(p) for p in protected),
                "No scientific state or ledger write is authorized in this turn")


def install_review_isolation():
    global _GUARD_INSTALLED
    require(not any(n == p or n.startswith(p + ".") for n in sys.modules for p in FORBIDDEN_IMPORTS),
            "Review process must start without model/simulator imports")
    if not _GUARD_INSTALLED:
        sys.addaudithook(review_access_guard)
        _GUARD_INSTALLED = True
