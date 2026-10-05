"""One accounting-only adoption; unknown original outer lifecycle stays unknown.

Original ledger bytes and their strict terminal validator are never modified.
An independently bound overlay follows event 383. Prospective normal events
retain the original hash chain and additionally bind this single overlay.
No simulator, scientific model, training, inference or analysis is imported.
"""
from __future__ import annotations

import ast
import copy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import types
import yaml

from mise import reviewer_round2_d_stage1_ledger as v1

ROOT = v1.ROOT
BASE = "3e522d1776f44d0db7b421742bc0c0a678b735e0"
AUTHORITY = "eval/research/reviewer_round2_experiment_d_execution_stage1_authority_v2.yaml"
AUTHORITY_SHA = "f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420"
REVIEW = "eval/research/reviewer_round2_experiment_d_protocol_v1.yaml"
REVIEW_SHA = "71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2"
LEDGER = "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger"
V1_SOURCE = "src/mise/reviewer_round2_d_stage1_ledger.py"
V1_SOURCE_SHA = "d5f529d5ac6db4f22be9328c887d9e2e7885293bad4ce7946b387304f5c1e3e7"
PREFIX_COUNT = 383
PREFIX_HEAD = "fb0bbcb65791f76275b7b74d2d6743e5fe376edd52ee9617d3bb8a7c5c6e7fd6"
CLAIM_SHA = "dac36f39e7565c35049494df20a5eaa3e5b98c956bb07a15d8f1a54eeea911d7"
AMENDMENT = "eval/research/reviewer_round2_experiment_d_stage1_accounting_recovery_v1.yaml"
ADOPTION = LEDGER + "/recovery_14128_v1/adoption.json"
VERIFICATION = "artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_verification_v1.json"
BEFORE_AUDIT = "artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_before_v1.json"
RECOVERED = "RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN"
SATISFIED = "SATISFIED_BY_AUTHORIZED_ACCOUNTING_RECOVERY"
UNKNOWN = "UNKNOWN_NOT_DURABLY_RECORDED"
SCOPE = {"operation": "D1_VALIDATION_COLLECTION", "source_seed": 14128,
         "assignment_id": "source_14128", "output": "data/reviewer_round2_experiment_d_v1/sources/source_14128"}
RECOVERY_SOURCES = (
    "src/mise/reviewer_round2_d_stage1_accounting_recovery.py",
    "src/mise/reviewer_round2_d_stage1_recovery_evidence.py",
    "scripts/recover_reviewer_round2_d_stage1_accounting_v1.py",
    "scripts/test_reviewer_round2_d_stage1_accounting_recovery_v1.py",
    "tests/test_reviewer_round2_d_stage1_recovery_ordering.py",
    "tests/test_reviewer_round2_d_stage1_recovery_evidence.py",
    "tests/test_reviewer_round2_d_stage1_accounting_recovery_v1.py",
    "tests/test_reviewer_round2_d_stage1_recovery_cli.py",
)
OUTER_UNKNOWN = {"original_outer_terminal_record_present": False, "original_outer_exit_code": None,
                 "original_outer_exit_status": UNKNOWN, "original_outer_reap_status": UNKNOWN,
                 "original_outer_wall_seconds": None}
NO_NEW_SCIENCE = {"scientific_output_reused": True, "scientific_output_regenerated": False,
                  "source_rerun": False, "replacement_source_used": False}
INNER_FIELDS = ("inner_collection_completion_verified", "inner_environment_closed",
                "inner_worker_exit_code", "inner_worker_reaped")
PRIOR_TESTS = (
    "test_reviewer_round2_experiment_d_design.py", "test_reviewer_round2_d_preexecution_seeds.py",
    "test_reviewer_round2_d_collection.py", "test_reviewer_round2_d_models.py",
    "test_reviewer_round2_d_analysis.py", "test_seal_reviewer_round2_d_data.py",
    "test_reviewer_round2_d_registry.py", "test_verify_reviewer_round2_d_preexecution.py",
    "test_prepare_reviewer_round2_d_provenance.py", "test_reviewer_round2_d_commissioning_path_repair.py",
    "test_reviewer_round2_d_preexecution_seeds_v2.py", "test_reviewer_round2_d_models_v2_witness.py",
    "test_verify_reviewer_round2_d_preexecution_v2.py", "test_prepare_reviewer_round2_d_provenance_v2.py",
    "test_reviewer_round2_d_preexecution_seeds_v3.py", "test_verify_reviewer_round2_d_preexecution_v3.py",
    "test_reviewer_round2_d_stage1_authority.py", "test_reviewer_round2_d_stage1_ordering.py",
    "test_reviewer_round2_d_stage1_seals.py", "test_reviewer_round2_d_stage1_annotation_export.py",
    "test_reviewer_round2_d_stage1_preflight.py",
)
EXPECTED_TESTS = tuple("tests/" + name for name in PRIOR_TESTS) + tuple(
    name for name in RECOVERY_SOURCES if name.startswith("tests/"))


def require(condition, message):
    if not condition:
        raise PermissionError("ACCOUNTING_RECOVERY_NOT_JUSTIFIED: " + message)


def _binding(binding, path=None, digest=None):
    require(isinstance(binding, dict) and isinstance(binding.get("path"), str), "Missing exact descriptor")
    sha = binding.get("sha256", "")
    require(isinstance(sha, str) and len(sha) == 64 and all(c in "0123456789abcdef" for c in sha), "Malformed SHA256 descriptor")
    require(path is None or binding["path"] == path, "Noncanonical descriptor path")
    require(digest is None or sha == digest, "Descriptor changed from exact approved bytes")
    return binding


def validate_amendment(document):
    """Pure closed-scope validation; does not confer any scientific permission."""
    require(document.get("schema") == "mise.D.stage1.accounting-recovery-authority.v1", "Unknown amendment schema")
    require(document.get("status") == "ACCOUNTING_RECOVERY_AUTHORIZED_FOR_SOURCE_14128_ONLY", "Wrong amendment status")
    require(document.get("baseline_repository_head") == BASE, "Wrong recovery baseline")
    require(document.get("scope") == SCOPE, "Only the existing validation source 14128 may be recovered")
    require(document.get("allows_accounting_adoption_only") is True and document.get("scientific_execution_authorized") is False,
            "Accounting amendment cannot authorize science")
    for key in ("execution_authorized", "training_authorized", "study_collection_authorized", "model_inference_authorized", "scientific_analysis_authorized"):
        require(document.get(key) is None or document.get(key) is False, "A scientific permission was added")
    _binding(document.get("original_stage1_authority"), AUTHORITY, AUTHORITY_SHA)
    _binding(document.get("review_protocol"), REVIEW, REVIEW_SHA)
    ledger = document.get("ledger", {})
    require(ledger.get("root") == LEDGER and ledger.get("prefix_event_count") == PREFIX_COUNT and ledger.get("head_sha256") == PREFIX_HEAD,
            "Ledger recovery anchor differs")
    _binding(ledger.get("claim"), LEDGER + "/000382.json", CLAIM_SHA)
    _binding(ledger.get("start"), LEDGER + "/000383.json", PREFIX_HEAD)
    require(set(document.get("recovery_source_sha256", {})) == set(RECOVERY_SOURCES), "Recovery code allowlist incomplete or expanded")
    return document


def validate_test_report(tests, amendment, expected_hashes):
    """Require the entire immutable prior registry and all four new suites."""
    require(tests.get("schema") == "mise.D.stage1.accounting-recovery-tests.v1" and
            tests.get("purpose") == "PURE_SYNTHETIC_VALIDATION" and tests.get("status") == "PASS",
            "Recovery regression suite did not pass")
    require(tests.get("recovery_source_sha256") == amendment["recovery_source_sha256"],
            "Tests were not run on this exact recovery implementation")
    rows = tests.get("results", [])
    require(tests.get("prior_suite_count") == 21 and len(rows) == 25 and
            [r.get("test") for r in rows] == list(EXPECTED_TESTS), "Incomplete or changed regression registry")
    for row in rows:
        require(row.get("passed") is True and type(row.get("return_code")) is int and row["return_code"] == 0
                and type(row.get("count")) is int and row["count"] > 0, "Regression failure/empty suite")
        require(row.get("source_sha256") == expected_hashes[row["test"]], "Regression source differs from tested bytes")
    require(tests.get("test_count") == sum(row["count"] for row in rows), "Test total differs")
    require(tests.get("source14128_and_original_ledger_bytes_unchanged") is True, "Regression preservation evidence missing")
    for key in ("scientific_collection_training_inference", "native_environments_constructed", "scientific_checkpoints_loaded", "commissioning_rerun"):
        require(tests.get(key) is False, "Regression report includes forbidden execution")


def read_amendment(path=AMENDMENT, *, root=ROOT, require_committed=False):
    root = Path(root).resolve()
    path = v1.path_in_root(path, root)
    require(path == root / AMENDMENT, "Only the canonical immutable amendment is accepted")
    document = validate_amendment(yaml.safe_load(path.read_text()))
    for key in ("original_stage1_authority", "review_protocol", "source_freeze", "approval", "before_audit", "pure_test_report"):
        v1.verify_descriptor(document[key], root=root)
    require(document["before_audit"]["path"] == BEFORE_AUDIT, "Wrong pre-recovery audit")
    for key in ("claim", "start"):
        v1.verify_descriptor(document["ledger"][key], root=root)
    for name, digest in document["recovery_source_sha256"].items():
        require(v1.sha256(v1.path_in_root(name, root)) == digest, "Recovery implementation changed: " + name)
    # Reuse the frozen authority's read-only preservation check; no runtime
    # operation is authorized and no scientific package is imported.
    require(v1.sha256(root / V1_SOURCE) == V1_SOURCE_SHA, "Historical strict ledger changed")
    from mise.reviewer_round2_d_stage1_authority import read_authority
    original, review, _ = read_authority(root / AUTHORITY, root=root, require_remote=False)
    require(original["source_freeze"] == document["source_freeze"], "Recovery changed source-freeze identity")
    before = v1.read_bound(document["before_audit"], root=root)
    require(before.get("source_artifacts_before"), "Exhaustive before-inventory is absent")
    tests = v1.read_bound(document["pure_test_report"], root=root)
    validate_test_report(tests, document, {name: v1.sha256(root / name) for name in EXPECTED_TESTS})
    require(subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=root, capture_output=True).returncode == 0,
            "Current repository is not descended from recovery baseline")
    if require_committed:
        raw = subprocess.check_output(["git", "show", "HEAD:" + AMENDMENT], cwd=root)
        require(raw == path.read_bytes(), "Amendment bytes are not committed")
    return document


def _unknown_fields(value):
    require(all(key in value and value[key] == expected for key, expected in OUTER_UNKNOWN.items()), "Original outer exit/reap/wall must remain UNKNOWN/null")
    require(all(value.get(key) is expected for key, expected in NO_NEW_SCIENCE.items()), "Recovery cannot rerun, regenerate or replace scientific data")


def apply_recovery(state, event, amendment, verification):
    """Pure single-adoption state transition; runtime verifies all bound bytes."""
    validate_amendment(amendment)
    require(not state.get("accounting_recovery"), "Recovery already applied; cannot reuse adoption")
    require(state.get("events") == PREFIX_COUNT and state.get("last_sha256") == PREFIX_HEAD, "Recovery not at its exact frozen ledger prefix")
    require(not state.get("stopped") and not state.get("fits") and not state.get("final_test") and
            all(not state.get(key) for key in ("tv_seal", "tv_remote", "registry", "registry_remote", "final_seal", "export")),
            "Unexpected scientific stage at recovery anchor")
    require(set(state["train"]) == set(v1.SPLITS["train"]) and set(state["validation"]) == set(range(14101, 14128)) and
            all(row.get("status") == "GENERATED" for split in ("train", "validation") for row in state[split].values()),
            "Recovery anchor population changed")
    active = state.get("active")
    require(active and active.get("assignment_id") == SCOPE["assignment_id"] and active.get("operation") == SCOPE["operation"] and active.get("seed") == 14128 and active.get("output") == SCOPE["output"], "Exact active 14128 claim required")
    require(active.get("sequence") == 382 and active.get("authority_sha256") == AUTHORITY_SHA and active.get("protocol_sha256") == AUTHORITY_SHA and active.get("review_protocol_sha256") == REVIEW_SHA, "Active claim authority changed")
    started = active.get("started", {})
    require(started.get("kind") == "START" and started.get("sequence") == 383 and started.get("pid") == 993283 and started.get("assignment_id") == "source_14128", "Existing original START is required")
    require(event.get("schema") == "mise.D.stage1.accounting-recovery-adoption.v1" and event.get("kind") == "ACCOUNTING_RECOVERY_ADOPTION", "Unknown recovery event")
    require(event.get("assignment_id") == SCOPE["assignment_id"] and event.get("operation") == SCOPE["operation"] and event.get("seed") == 14128, "Recovery event targets another assignment")
    require(event.get("after_sequence") == PREFIX_COUNT and event.get("previous_sha256") == PREFIX_HEAD, "Recovery overlay is not hash-chained to event383")
    require(event.get("authority_sha256") == AUTHORITY_SHA and event.get("protocol_sha256") == AUTHORITY_SHA and event.get("review_protocol_sha256") == REVIEW_SHA, "Recovery event authority differs")
    require(event.get("original_active_claim") == amendment["ledger"]["claim"] and event.get("original_start") == amendment["ledger"]["start"], "Recovery event claim/START differs")
    _binding(event.get("amendment"), AMENDMENT)
    _binding(event.get("verification_report"), VERIFICATION)
    require(event.get("lifecycle_classification") == RECOVERED and event.get("terminal_accounting") == SATISFIED and event.get("scientific_evidence_status") == "GENERATED", "Recovery accounting concepts were conflated")
    _unknown_fields(event)
    require(event.get("outer_process_currently_running") is False and event.get("process_observation_meaning") == "CURRENTLY_NOT_RUNNING_NOT_HISTORICAL_EXIT_PROOF", "PID absence is not historical exit evidence")
    require(event.get("no_rerun") is True and event.get("no_replacement") is True and event.get("scientific_bytes_reused") is True, "Recovery permits a forbidden scientific action")
    require(verification.get("status") == "PASS" and verification.get("source_seed") == 14128 and verification.get("operation") == SCOPE["operation"] and verification.get("authority_sha256") == AUTHORITY_SHA, "Existing inner evidence verification did not pass")
    require(verification.get("inventory") and verification.get("original_outer_terminal_record_present") is False, "Existing evidence/inventory is absent or normal terminal already exists")
    for key in ("inner_collection_completion_verified", "inner_environment_closed", "inner_worker_reaped"):
        require(verification.get(key) is True, "Incomplete inner lifecycle: " + key)
    require(verification.get("inner_worker_exit_code") == 0 and verification.get("outer_process_currently_running") is False, "Inner failure or outer process still running")
    require(verification.get("original_outer_exit_code") is None and verification.get("original_outer_exit_status") == UNKNOWN and verification.get("original_outer_reap_status") == UNKNOWN, "Verification invented outer lifecycle")
    require(event.get("verified_inner_collection_descriptors") == verification.get("inner", {}).get("descriptors")
            and bool(event.get("verified_inner_collection_descriptors")), "Recovery event omitted or changed inner evidence bindings")
    require(all(key in event and event[key] == verification[key] for key in INNER_FIELDS), "Recovery event changed verified inner lifecycle")
    require(type(event.get("model_inference_calls")) is int and event["model_inference_calls"] ==
            verification.get("inner", {}).get("model_inference_calls") == 0, "Recovery event must bind zero model inference calls")
    result = copy.deepcopy(state)
    row = {"status": RECOVERED, "scientific_evidence_status": "GENERATED", "terminal_accounting": SATISFIED,
           "lifecycle_classification": RECOVERED, "outer_lifecycle": "UNKNOWN", **OUTER_UNKNOWN, **NO_NEW_SCIENCE,
           "original_active_claim": copy.deepcopy(event["original_active_claim"]), "original_start": copy.deepcopy(event["original_start"]),
           "amendment": copy.deepcopy(event["amendment"]), "verification_report": copy.deepcopy(event["verification_report"])}
    result["validation"][14128] = row
    result["active"] = None
    result["accounting_recovery"] = {"assignment_id": "source_14128", "status": RECOVERED,
                                     "event": copy.deepcopy(event), "count": 1}
    return result


def terminal_population(state, split):
    """Only the authenticated 14128 recovery supplements normal V1 statuses."""
    if set(state[split]) != set(v1.SPLITS[split]):
        return False
    for seed, row in state[split].items():
        if row.get("status") in ("GENERATED", "TECHNICAL_MISSING"):
            continue
        recovery = state.get("accounting_recovery", {})
        if not (split == "validation" and seed == 14128 and row.get("status") == RECOVERED and
                row.get("terminal_accounting") == SATISFIED and row.get("scientific_evidence_status") == "GENERATED" and
                recovery.get("assignment_id") == "source_14128" and recovery.get("status") == RECOVERED and recovery.get("count") == 1):
            return False
    return True


def transform_ledger_source(source):
    """Only four terminal_population calls change, with reverse-AST equality."""
    tree = ast.parse(source)
    original = ast.dump(tree, include_attributes=False)
    changes = []
    class Route(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == "terminal_population":
                changes.append(node.lineno)
                node.func.id = "_recovery_terminal_population"
            return node
    tree = Route().visit(tree)
    require(len(changes) == 4, "Unexpected historical ordering predicate call population")
    reversed_tree = copy.deepcopy(tree)
    class Reverse(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id == "_recovery_terminal_population":
                require(node.lineno in changes, "Unexpected routed predicate")
                node.func.id = "terminal_population"
            return node
    reversed_tree = Reverse().visit(reversed_tree)
    require(ast.dump(reversed_tree, include_attributes=False) == original, "Historical lifecycle syntax changed")
    return ast.fix_missing_locations(tree), {"routed_call_count": len(changes), "routed_call_lines": changes,
        "original_ledger_sha256": hashlib.sha256(source.encode()).hexdigest(), "reverse_AST_equality": True,
        "normal_verify_terminal_unchanged": True}


_PRIVATE = None


def _private_ledger():
    global _PRIVATE
    source = ROOT / V1_SOURCE
    require(v1.sha256(source) == V1_SOURCE_SHA, "Frozen V1 ledger bytes changed")
    if _PRIVATE is None:
        tree, proof = transform_ledger_source(source.read_text())
        module = types.ModuleType("mise._stage1_accounting_recovery_ledger")
        module.__file__ = str(source)
        module.__dict__["_recovery_terminal_population"] = terminal_population
        exec(compile(tree, str(source), "exec"), module.__dict__)
        module.__recovery_interface_proof__ = proof
        _PRIVATE = module
    return _PRIVATE


def validate_stage_order(op, state, seed=None, cell=None, fit_seed=None):
    # The original claim persists: even after adoption, retry14128 is rejected.
    return _private_ledger().validate_stage_order(op, state, seed=seed, cell=cell, fit_seed=fit_seed)


def _read_event(path, index, state, authority_sha256, protocol_sha256, review_protocol_sha256):
    event = json.loads(path.read_text())
    require(path.name == f"{index:06d}.json" and event.get("schema") == v1.SCHEMA and event.get("sequence") == index, "Ledger event sequence/schema changed")
    require(event.get("previous_sha256") == state["last_sha256"], "Original ledger hash chain changed")
    require(event.get("authority_sha256") == authority_sha256 and event.get("protocol_sha256") == protocol_sha256, "Ledger authority changed")
    require(review_protocol_sha256 is None or event.get("review_protocol_sha256") == review_protocol_sha256, "Review authority changed")
    require(event.get("timestamp") and len(str(event.get("repository_head", ""))) == 40, "Missing original timestamp/HEAD")
    return event


def _verification_envelope(event, amendment, *, root):
    envelope = v1.read_bound(event["verification_report"], root=root)
    require(envelope.get("schema") == "mise.D.stage1.accounting-recovery-verification.v1" and envelope.get("status") == "PASS_EXISTING_INNER_EVIDENCE_NO_NEW_SCIENCE", "Recovery verification envelope did not pass")
    require(envelope.get("amendment") == event["amendment"] and envelope.get("before_audit") == amendment["before_audit"], "Verification envelope binds another amendment/baseline")
    require(envelope.get("old_ledger_bytes_unchanged") is True and envelope.get("source_bytes_unchanged") is True and envelope.get("scientific_execution") is False, "Recovery verification lacks preservation/no-execution evidence")
    return envelope["verification"]


def _verify_current_source(active, verification, amendment, *, root, check_processes):
    from mise.reviewer_round2_d_stage1_recovery_evidence import verify_existing
    before = v1.read_bound(amendment["before_audit"], root=root)
    expected = before["source_artifacts_before"]
    require(verification.get("inventory") == expected, "Verification inventory differs from pre-recovery bytes")
    current = verify_existing(root, active, AUTHORITY_SHA, expected_inventory=expected, check_processes=check_processes)
    require(current.get("status") == "PASS" and current.get("inventory") == expected, "Existing source no longer verifies")
    require(current.get("inner") == verification.get("inner"), "Existing scientific/lifecycle evidence changed")
    return current


def _counts(state):
    state["normal_validation_terminal_count"] = sum(row.get("status") in ("GENERATED", "TECHNICAL_MISSING") for row in state["validation"].values())
    state["recovered_validation_terminal_count"] = sum(row.get("status") == RECOVERED for row in state["validation"].values())
    state["validation_outer_lifecycle_unknown_count"] = state["recovered_validation_terminal_count"]
    return state


def load_state(ledger_dir, authority_sha256, protocol_sha256, *, root=ROOT, review_protocol_sha256=None):
    root = Path(root).resolve()
    directory = v1.path_in_root(ledger_dir, root)
    require(directory == root / LEDGER, "Recovery loader requires the one canonical ledger")
    adoption_path = root / ADOPTION
    if not adoption_path.exists():
        return _counts(v1.load_state(directory, authority_sha256, protocol_sha256, root=root, review_protocol_sha256=review_protocol_sha256))
    require(authority_sha256 == protocol_sha256 == AUTHORITY_SHA and review_protocol_sha256 in (None, REVIEW_SHA), "Recovery is bound to one original authority")
    amendment = read_amendment(root / AMENDMENT, root=root)
    event = json.loads(adoption_path.read_text())
    require(event.get("amendment") == v1.descriptor(root / AMENDMENT, root=root), "Adoption amendment bytes changed")
    overlay_descriptor = v1.descriptor(adoption_path, root=root)
    verification = _verification_envelope(event, amendment, root=root)
    paths = sorted(directory.glob("*.json"))
    require(len(paths) >= PREFIX_COUNT, "Approved ledger prefix is incomplete")
    state = v1.initial_state()
    for index, path in enumerate(paths, 1):
        normal = _read_event(path, index, state, authority_sha256, protocol_sha256, review_protocol_sha256)
        if index <= PREFIX_COUNT:
            v1._apply(state, normal, root=root)
        else:
            require(normal.get("accounting_recovery_sha256") == overlay_descriptor["sha256"], "Future normal event omits the recovery overlay binding")
            require(normal.get("kind") in ("CLAIM", "START", "TERMINAL", "REMOTE"), "Future gaps cannot reuse this recovery")
            _private_ledger()._apply(state, normal, root=root)
        state["events"], state["last_sha256"] = index, v1.sha256(path)
        if index == PREFIX_COUNT:
            require(state["last_sha256"] == PREFIX_HEAD, "Original prefix head changed")
            _verify_current_source(state["active"], verification, amendment, root=root, check_processes=False)
            state = apply_recovery(state, event, amendment, verification)
            state["accounting_recovery"]["descriptor"] = overlay_descriptor
    require(v1.sha256(adoption_path) == overlay_descriptor["sha256"], "Adoption changed during replay")
    return _counts(state)


def append_event(ledger_dir, payload, *, authority_sha256, protocol_sha256, review_protocol_sha256, repository_head, root=ROOT):
    """Future compatibility only; never used to launch science in recovery."""
    root = Path(root).resolve()
    directory = v1.path_in_root(ledger_dir, root)
    require(directory == root / LEDGER and (root / ADOPTION).is_file(), "Verified adoption is required for future recovery-aware appends")
    with (directory / ".append.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(directory, authority_sha256, protocol_sha256, root=root, review_protocol_sha256=review_protocol_sha256)
        protected = {"schema", "sequence", "previous_sha256", "timestamp", "repository_head", "authority_sha256", "protocol_sha256", "review_protocol_sha256", "accounting_recovery_sha256"}
        require(not protected.intersection(payload), "Cannot override recovery-bound ledger header")
        require(payload.get("kind") in ("CLAIM", "START", "TERMINAL", "REMOTE"), "This amendment cannot adopt another gap")
        event = {**payload, "schema": v1.SCHEMA, "sequence": state["events"] + 1, "previous_sha256": state["last_sha256"],
                 "timestamp": datetime.now(timezone.utc).isoformat(), "repository_head": repository_head,
                 "authority_sha256": authority_sha256, "protocol_sha256": protocol_sha256,
                 "review_protocol_sha256": review_protocol_sha256,
                 "accounting_recovery_sha256": state["accounting_recovery"]["descriptor"]["sha256"]}
        _private_ledger()._apply(state, event, root=root)
        return v1.write_new(directory / f"{event['sequence']:06d}.json", event, root=root)


def publish_adoption(amendment_path, verification_path, *, root=ROOT):
    """Exclusive real metadata publication; caller must first run pure tests."""
    root = Path(root).resolve()
    require(v1.path_in_root(verification_path, root) == root / VERIFICATION, "Wrong verification-report namespace")
    amendment = read_amendment(amendment_path, root=root)
    require(not (root / ADOPTION).exists(), "Recovery event already exists; single use only")
    with (root / LEDGER / ".append.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = v1.load_state(root / LEDGER, AUTHORITY_SHA, AUTHORITY_SHA, root=root, review_protocol_sha256=REVIEW_SHA)
        active = state.get("active")
        require(active and state["events"] == PREFIX_COUNT and state["last_sha256"] == PREFIX_HEAD, "Current claim/prefix no longer matches the approval")
        require(not any((root / "data/reviewer_round2_experiment_d_v1/sources" / f"source_{seed}").exists() for seed in range(14129, 14181)), "Future scientific sources exist before accounting adoption")
        require(not (root / "data/reviewer_round2_experiment_d_v1/manifests").exists() and not (root / "artifacts/models/reviewer_round2_experiment_d_v1").exists(), "Seal or training has already begun")
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        require(head == BASE, "Initial adoption must occur at the exact audited baseline")
        event = {"schema": "mise.D.stage1.accounting-recovery-adoption.v1", "kind": "ACCOUNTING_RECOVERY_ADOPTION",
                 "assignment_id": "source_14128", "operation": SCOPE["operation"], "seed": 14128,
                 "after_sequence": PREFIX_COUNT, "previous_sha256": PREFIX_HEAD,
                 "authority_sha256": AUTHORITY_SHA, "protocol_sha256": AUTHORITY_SHA, "review_protocol_sha256": REVIEW_SHA,
                 "amendment": v1.descriptor(root / AMENDMENT, root=root), "verification_report": v1.descriptor(root / VERIFICATION, root=root),
                 "original_active_claim": amendment["ledger"]["claim"], "original_start": amendment["ledger"]["start"],
                 "lifecycle_classification": RECOVERED, "terminal_accounting": SATISFIED, "scientific_evidence_status": "GENERATED",
                 **OUTER_UNKNOWN, **NO_NEW_SCIENCE, "outer_process_currently_running": False,
                 "process_observation_meaning": "CURRENTLY_NOT_RUNNING_NOT_HISTORICAL_EXIT_PROOF",
                 "no_rerun": True, "no_replacement": True, "scientific_bytes_reused": True,
                 "repository_head": head, "timestamp": datetime.now(timezone.utc).isoformat()}
        verification = _verification_envelope(event, amendment, root=root)
        event.update({key: verification[key] for key in INNER_FIELDS})
        event["verified_inner_collection_descriptors"] = copy.deepcopy(verification["inner"]["descriptors"])
        event["model_inference_calls"] = verification["inner"]["model_inference_calls"]
        _verify_current_source(active, verification, amendment, root=root, check_processes=True)
        apply_recovery(state, event, amendment, verification)
        descriptor = v1.write_new(root / ADOPTION, event, root=root)
        # Rehash after metadata publication. Any mismatch is a hard failure; no
        # rollback, regeneration, or silent repair of scientific bytes occurs.
        _verify_current_source(active, verification, amendment, root=root, check_processes=False)
        before = v1.read_bound(amendment["before_audit"], root=root)
        for binding in before.get("ledger_artifacts_before", []):
            v1.verify_descriptor(binding, root=root)
    return descriptor
