"""Additive, narrowly scoped final-test resumption authority and startup receipt.

Only metadata and implementation files are read. This module installs no audit
hook: scientific workers must use their model-only guard, not the reviewed
implementation-only guard that also prohibits simulation and corpus writes.
The reviewed manifest and every historical authority remain unchanged.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

import yaml

from . import reviewer_round2_d_stage1_authority as original
from . import reviewer_round2_d_stage1_final_test_runtime as reviewed
from . import reviewer_round2_d_stage1_ledger as ledger

ROOT = original.ROOT
BASE = "593dc67f4bfc9893e00d8365fd1bb06c6698f79f"
AUTHORITY = "eval/research/reviewer_round2_experiment_d_final_test_execution_authority_v1.yaml"
ORIGINAL_AUTHORITY = reviewed.AUTHORITY
PREFLIGHT = "artifacts/research/reviewer_round2_experiment_d_final_test_execution_preflight_v1.json"
SCHEMA = "mise.D.stage1.final-test-execution-authority.v1"
STATUS = "AUTHORIZED_FINAL_TEST_ONLY"
PREFLIGHT_SCHEMA = "mise.D.stage1.final-test-execution-preflight.v1"
PREFLIGHT_STATUS = "PASS_BEFORE_SOURCE14131"
APPROVAL_SHA = "6d6719862381bb269defab8fbb1f20cb66855dbf4c856ab64d44b2d88d7d6b0a"
INTERFACE_SHA = "07182d71e783f57b6a3e74f32ea02d62146aa3dfc36354c9abcb984183fde327"
EVENT472_SHA = "25f5ed1adc11f1ed79adbdff9562bdde8bd4b8f9dd6b21c29776e0f1f5eaaf66"
TRUE_PERMISSIONS = {
    "D1_FINAL_TEST_COLLECTION": "final_test_collection_authorized",
    "D1_FINAL_TEST_SCHEDULE_CONTINUATION": "final_test_schedule_continuation_authorized",
    "DATA_SEAL": "data_seal_authorized",
    "BLIND_ANNOTATION_EXPORT": "blind_annotation_export_authorized",
    "PROVENANCE_VERIFY": "final_provenance_verify_authorized",
}
FALSE_FLAGS = (
    "execution_authorized", "training_authorized", "study_collection_authorized",
    "model_inference_authorized", "scientific_analysis_authorized", "annotation_export_authorized",
    "final_test_model_inference_authorized", "contrast_grid_inference_authorized",
    "d2_scientific_closed_loop_authorized", "scientific_effect_analysis_authorized",
    "d3_projection_authorized", "manuscript_revision_authorized", "experiment_c_authorized",
    "second_task_authorized",
)
REVIEWED_SOURCES = {
    "src/mise/reviewer_round2_d_stage1_annotations_v2.py": "9ed3ff1c166e1e0a174d9bd65e2470ebb12c71c77026a90fd175bc39162c144a",
    "src/mise/reviewer_round2_d_stage1_final_test_replay.py": "60a222e1ed2ae9111bf56d1813a6f5ecc47fd730e6f196c6d9ae0f0c7f36b53d",
    "src/mise/reviewer_round2_d_stage1_final_provenance.py": "27da0b970d6e0e40432560685d163a20da8cae1080c4be199dc17a0e88b3ecc1",
}
BINDING_PATHS = {
    "approval": "docs/research/reviewer-round2-experiment-d-final-test-execution-author-approval-v1.txt",
    "approval_archive": "artifacts/research/reviewer_round2_experiment_d_final_test_execution_author_approval_v1.json",
    "reviewed_interface": reviewed.MANIFEST,
    "original_authority": ORIGINAL_AUTHORITY,
    "review_protocol": original.REVIEW,
    "registry": reviewed.REGISTRY,
    "registry_event472": original.LEDGER + "/000472.json",
    "prior_interface_preflight": "artifacts/research/reviewer_round2_experiment_d_final_test_interface_preflight_v1.json",
    "prior_interface_tests": "artifacts/research/reviewer_round2_experiment_d_final_test_interface_tests_v1.json",
    "execution_tests": "artifacts/research/reviewer_round2_experiment_d_final_test_execution_tests_v1.json",
}
FIXED_BINDING_SHA = {
    "reviewed_interface": INTERFACE_SHA, "original_authority": reviewed.AUTHORITY_SHA,
    "review_protocol": reviewed.REVIEW_SHA, "registry": reviewed.REGISTRY_SHA,
    "registry_event472": EVENT472_SHA,
    "prior_interface_preflight": "571111bbc17ac73f1a4542dcc4f527e84cef1640b2f89ed32b9b5805afae1ce4",
    "prior_interface_tests": "c6d3c37256206b056208ffaf9a65bb29bfa1dd47fd2b368c3bab96854a5a975d",
}
REQUIRED_EXECUTION_SOURCES = {
    "src/mise/reviewer_round2_d_stage1_final_test_execution_authority.py",
    "src/mise/reviewer_round2_d_stage1_final_test_execution_runtime.py",
    "scripts/run_reviewer_round2_d_stage1_final_test.py",
    "scripts/preflight_reviewer_round2_d_stage1_final_test_execution.py",
    "scripts/test_reviewer_round2_d_stage1_final_test_execution.py",
    "scripts/archive_reviewer_round2_d_stage1_final_test.py",
    "tests/test_reviewer_round2_d_stage1_final_test_execution_authority.py",
    "tests/test_reviewer_round2_d_stage1_final_test_execution_runtime.py",
    "tests/test_reviewer_round2_d_stage1_final_test_archival.py",
}
ZERO_COUNTERS = ("scientific_checkpoint_payloads_opened", "checkpoint_deserializations",
                 "model_initializations", "scientific_inference_calls", "mujoco_scientific_executions",
                 "scientific_effect_analyses", "final_test_states_created", "scientific_training_runs_in_this_preflight")
SENTINEL_NOTE = "RESERVED_FOR_LATER_AUTHORIZED_INFERENCE is an uncomputed placeholder, not a monitor decision; frozen bytes preserved"


def require(value, message):
    if not value:
        raise PermissionError("FINAL_TEST_EXECUTION_AUTHORITY_STOP: " + message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _hash(value):
    return isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef")


def _metadata_name(name):
    require(isinstance(name, str), "Metadata path missing")
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and ":" not in name
            and "\n" not in name and "\r" not in name
            and path.suffix in {".json", ".yaml", ".py", ".txt", ".md"}, "Nonmetadata or unsafe path")
    require(not name.startswith("artifacts/models/") or name == reviewed.REGISTRY,
            "Only the frozen registry JSON may be opened in model namespaces")
    return name


def validate_execution_authority(document):
    """Pure scope, exact baseline, descriptor and permission validation."""
    require(isinstance(document, dict) and document.get("schema") == SCHEMA
            and document.get("status") == STATUS, "Wrong execution authority schema/status")
    require(document.get("baseline_repository_head") == BASE, "Reviewed baseline changed")
    require(document.get("allowed_operations") == list(TRUE_PERMISSIONS)
            and document.get("final_test_seeds") == list(reviewed.SEEDS), "Execution scope/population changed")
    require(all(document.get(flag) is True for flag in TRUE_PERMISSIONS.values()), "Narrow operation permission missing")
    require(all(document.get(flag) is False for flag in FALSE_FLAGS), "Generic/forbidden authority must remain false")
    require({key for key in document if key.endswith("_authorized")} == set(TRUE_PERMISSIONS.values()) | set(FALSE_FLAGS),
            "Unrecognized or missing authority flag")
    require(document.get("registry_freeze_commit") == reviewed.FREEZE_COMMIT
            and document.get("registry_remote_event") == 472, "Registry barrier changed")
    require(document.get("reviewed_source_sha256") == REVIEWED_SOURCES, "Reviewed source hashes changed")
    require(document.get("live_preflight_report") == PREFLIGHT, "Unexpected live preflight destination")
    require(document.get("approval_source_sha256") == APPROVAL_SHA, "Exact resumption approval identity changed")
    require(document.get("monitor_decision_placeholder_note") == SENTINEL_NOTE, "Frozen sentinel must not become a computed decision")
    for key, expected_path in BINDING_PATHS.items():
        item = document.get(key)
        require(isinstance(item, dict) and item.get("path") == expected_path and _hash(item.get("sha256"))
                and type(item.get("bytes")) is int and item["bytes"] > 0, "Missing or malformed binding: " + key)
        if key in FIXED_BINDING_SHA:
            require(item["sha256"] == FIXED_BINDING_SHA[key], "Frozen metadata binding changed: " + key)
    sources = document.get("execution_source_sha256")
    require(isinstance(sources, dict) and REQUIRED_EXECUTION_SOURCES == set(sources), "Execution implementation registry incomplete or expanded")
    require(not set(sources).intersection(REVIEWED_SOURCES), "Reviewed sources cannot be reclassified as mutable execution adapters")
    for name, digest in sources.items():
        _metadata_name(name)
        require(name.startswith(("src/mise/", "scripts/", "tests/")) and name.endswith(".py") and _hash(digest),
                "Invalid execution source descriptor")
    return document


def _git(root, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=root)


def _live_head(root, *, require_remote):
    head = _git(root, "rev-parse", "HEAD").decode().strip()
    require(len(head) == 40, "Repository HEAD unavailable")
    for ancestor in (BASE, reviewed.FREEZE_COMMIT):
        require(subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, head], cwd=root,
                               capture_output=True).returncode == 0, "Reviewed baseline/registry freeze ancestry lost")
    if require_remote:
        require(_git(root, "ls-remote", "--exit-code", "research", "refs/heads/main").decode().split()
                == [head, "refs/heads/main"], "Local HEAD differs from live research/main")
    return head


def _read_bound(item, *, root):
    _metadata_name(item["path"])
    path = ledger.path_in_root(item["path"], root)
    raw = path.read_bytes()
    require(_sha(raw) == item["sha256"] and ("bytes" not in item or len(raw) == item["bytes"]),
            "Bound metadata/source bytes changed: " + item["path"])
    return raw


def read_execution_authority(authority_path=AUTHORITY, *, root=ROOT,
                             require_committed=True, require_remote=True):
    """Read exact committed additive authority; never inspect model payloads."""
    root = Path(root).resolve()
    path = ledger.path_in_root(authority_path, root)
    require(path == root / AUTHORITY, "Only the canonical execution authority is accepted")
    raw = path.read_bytes()
    document = validate_execution_authority(yaml.safe_load(raw))
    head = _live_head(root, require_remote=require_remote)
    bound = {AUTHORITY: raw}
    for key in BINDING_PATHS:
        item = document[key]
        bound[item["path"]] = _read_bound(item, root=root)
    for name, digest in {**REVIEWED_SOURCES, **document["execution_source_sha256"]}.items():
        bound[name] = _read_bound({"path": name, "sha256": digest}, root=root)
    archive = json.loads(bound[BINDING_PATHS["approval_archive"]])
    text = archive.get("source_text_utf8_exact")
    require(isinstance(text, str) and _sha(text.encode("utf-8")) == APPROVAL_SHA
            and archive.get("source_attachment_sha256") == APPROVAL_SHA
            and archive.get("baseline_repository_head") == BASE, "Exact author resumption was not preserved")
    require(bound[BINDING_PATHS["approval"]] == (text.replace("\r\n", "\n").rstrip("\n") + "\n").encode("utf-8"),
            "Readable approval differs from exact archived author text")
    tests = json.loads(bound[BINDING_PATHS["execution_tests"]])
    require(tests.get("schema") == "mise.D.stage1.final-test-execution-tests.v1"
            and tests.get("status") == "PASS" and tests.get("execution_source_sha256") == document["execution_source_sha256"]
            and tests.get("scientific_execution") is False and tests.get("scientific_checkpoint_payloads_opened") == 0,
            "Current execution sources lack matching pure-test evidence")
    rows = tests.get("results", [])
    require(rows and tests.get("test_count") == sum(row["count"] for row in rows), "Pure-test count missing or inconsistent")
    require(len({row["test"] for row in rows}) == len(rows)
            and {name for name in REQUIRED_EXECUTION_SOURCES if name.startswith("tests/")}
            <= {row["test"] for row in rows}, "Required execution tests missing or duplicated")
    for row in rows:
        require(row.get("passed") is True and row.get("return_code") == 0
                and type(row.get("count")) is int and row["count"] > 0, "Pure-test suite failed or empty")
        name = _metadata_name(row["test"])
        require(name.startswith("tests/") and name.endswith(".py"), "Unexpected test source path")
        bound[name] = _read_bound({"path": name, "sha256": row["source_sha256"]}, root=root)
    # The reviewed manifest validates all its original flags, source bindings and
    # pure-test references. This never installs the review-only process guard.
    reviewed.read_manifest(root=root, require_committed=require_committed)
    original.read_authority(root / ORIGINAL_AUTHORITY, root=root, require_remote=require_remote)
    if require_committed:
        for name, data in bound.items():
            require(_git(root, "show", head + ":" + name) == data, "Execution prerequisite is not exactly committed: " + name)
        require(not _git(root, "diff", "--name-only").strip()
                and not _git(root, "diff", "--cached", "--name-only").strip(), "Tracked worktree/index must be clean")
    require(_git(root, "rev-parse", "HEAD").decode().strip() == head, "HEAD changed during authority verification")
    return document


def validate_preflight_document(report, document, execution_binding):
    """Pure validation of the fresh pre-source-14131 receipt, not current order."""
    validate_execution_authority(document)
    require(report.get("schema") == PREFLIGHT_SCHEMA and report.get("status") == PREFLIGHT_STATUS,
            "Missing successful execution preflight")
    require(report.get("execution_authority") == execution_binding
            and report.get("execution_source_sha256") == document["execution_source_sha256"],
            "Preflight belongs to different authority or execution code")
    head = report.get("activation_repository_head")
    require(isinstance(head, str) and len(head) == 40 and head != BASE
            and report.get("repository_head") == report.get("remote_head") == head,
            "Preflight was not performed at the published activation commit")
    prior = report.get("reviewed_interface_preflight") or {}
    require(prior.get("status") == reviewed.STATUS and prior.get("repository_head") == prior.get("remote_head") == head
            and prior.get("interface_files_committed") is True and prior.get("interface_manifest_verified") is True,
            "Fresh reviewed read-only checks did not pass at activation HEAD")
    require(prior.get("authority_sha256") == reviewed.AUTHORITY_SHA
            and prior.get("review_protocol_sha256") == reviewed.REVIEW_SHA
            and prior.get("registry", {}).get("sha256") == reviewed.REGISTRY_SHA
            and prior.get("registry_remote_event_sequence") == 472
            and prior.get("registry_remote_event", {}).get("sha256") == EVENT472_SHA
            and prior.get("registry_freeze_commit") == reviewed.FREEZE_COMMIT,
            "Fresh preflight frozen bindings differ")
    account = prior.get("accounting") or {}
    require(account.get("final_test_sources_attempted") == 0
            and account.get("final_test_seeds_unattempted") == list(reviewed.SEEDS)
            and account.get("capacity_seeds_used") == [] and account.get("active_assignment") is None
            and account.get("final_test_namespaces_absent") is True
            and account.get("ordinary_completed_fit_count") == 25 and account.get("original_reference_count") == 5,
            "Fresh preflight was not before all 50 untouched sources")
    require(all(prior.get(key) == 0 and report.get(key) == 0 for key in ZERO_COUNTERS),
            "Execution preflight performed forbidden scientific work")
    require(prior.get("before_after_state_and_namespace_unchanged") is True
            and prior.get("backup_status") == report.get("backup_status") == "OFFHOST_BACKUP_NOT_VERIFIED"
            and report.get("scientific_collection_started") is False,
            "Preflight state/backup/start disclosure differs")
    return report


def verify_live_preflight(document=None, *, root=ROOT):
    """Verify immutable startup evidence; runtime separately replays live order."""
    root = Path(root).resolve()
    current = read_execution_authority(root=root)
    require(document is None or document == current, "Caller supplied a different execution authority")
    binding = ledger.descriptor(root / AUTHORITY, root=root)
    report = json.loads((root / PREFLIGHT).read_text())
    validate_preflight_document(report, current, binding)
    activation = report["activation_repository_head"]
    require(subprocess.run(["git", "merge-base", "--is-ancestor", activation, "HEAD"], cwd=root,
                           capture_output=True).returncode == 0, "Activation/preflight commit is not an ancestor")
    require(_git(root, "show", activation + ":" + AUTHORITY) == (root / AUTHORITY).read_bytes(),
            "Activation commit did not contain exact execution authority")
    return report
