"""Append-only Stage 1 lifecycle and ordering; no model or simulator imports.

The authority is immutable permission, not progress.  Every progress assertion
below is reconstructed from exclusive, hash-chained events and bound terminal
files.  Pure tests may use a temporary root; production callers use ROOT.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "mise.D.stage1.ledger-event.v1"
TERMINAL_SCHEMA = "mise.D.stage1.assignment-terminal.v1"
FIT_SEEDS = (42, 123, 2026, 3407, 7777)
FIT_ORDER = tuple((cell, seed) for seed in FIT_SEEDS for cell in ("P0", "P1", "V0", "V1")) + tuple(("D2_augmented", seed) for seed in FIT_SEEDS)
SPLITS = {"train": tuple(range(14001, 14101)), "validation": tuple(range(14101, 14131)), "final_test": tuple(range(14131, 14181))}
COLLECTION = {"D1_TRAIN_COLLECTION": "train", "D1_VALIDATION_COLLECTION": "validation", "D1_FINAL_TEST_COLLECTION": "final_test"}
TRAINING = {"D1_TRAINING", "D2_AUGMENTED_TRAINING"}
OPERATIONS = frozenset((*COLLECTION, *TRAINING, "TRAIN_VALIDATION_SEAL", "MODEL_SELECTION_REGISTRY", "D1_FINAL_TEST_SCHEDULE_CONTINUATION", "BLIND_ANNOTATION_EXPORT", "DATA_SEAL", "PROVENANCE_VERIFY"))


def require(condition, message):
    if not condition:
        raise PermissionError("STAGE1_FAIL_CLOSED: " + message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def path_in_root(value, root=ROOT):
    root = Path(root).resolve()
    path = Path(value)
    require(".." not in path.parts, "Traversal is forbidden")
    path = path if path.is_absolute() else root / path
    require(path.resolve().is_relative_to(root), "Path escaped root")
    require(path.is_relative_to(root), "Lexical path escaped root")
    current = root
    for component in path.relative_to(root).parts:
        current /= component
        require(not current.is_symlink(), "Symlink artifact component is forbidden")
    return path.resolve()


def descriptor(path, *, root=ROOT):
    path = path_in_root(path, root)
    return {"path": str(path.relative_to(Path(root).resolve())), "sha256": sha256(path), "bytes": path.stat().st_size}


def verify_descriptor(item, *, root=ROOT):
    require(isinstance(item, dict) and set(("path", "sha256")) <= item.keys(), "Missing artifact descriptor")
    path = path_in_root(item["path"], root)
    require(path.is_file() and sha256(path) == item["sha256"], "Bound artifact changed or absent: " + str(path))
    require("bytes" not in item or item["bytes"] == path.stat().st_size, "Bound byte count differs")
    return path


def read_bound(item, *, root=ROOT):
    path = verify_descriptor(item, root=root)
    value = json.loads(path.read_text())
    verify_descriptor(item, root=root)
    return value


def write_new(path, value, *, root=ROOT):
    path = path_in_root(path, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return descriptor(path, root=root)


def initial_state():
    return {"train": {}, "validation": {}, "final_test": {}, "claims": {}, "fits": [], "active": None,
            "tv_seal": None, "tv_remote": None, "registry": None, "registry_remote": None,
            "final_seal": None, "export": None, "stopped": False, "events": 0, "last_sha256": None}


def assignment_id(op, *, seed=None, cell=None, fit_seed=None):
    require(op in OPERATIONS, "Unknown or forbidden operation")
    if op in COLLECTION:
        return f"source_{seed}"
    if op in TRAINING:
        return f"fit_{cell}_{fit_seed}"
    return op.lower()


def terminal_population(state, split):
    return set(state[split]) == set(SPLITS[split]) and all(row["status"] in ("GENERATED", "TECHNICAL_MISSING") for row in state[split].values())


def validate_stage_order(op, state, seed=None, cell=None, fit_seed=None):
    """Pure barrier check. Same active assignment may revalidate, never reclaim.

    This function does not grant permission or verify a remote; those are the
    authority's responsibility. Persisted remote assertions enter state only via
    verified event replay, and the live dispatcher checks Git again before use.
    """
    require(op in OPERATIONS, "Unknown or forbidden operation")
    require(not state.get("stopped"), "Prior failed assignment requires author review")
    require(not state.get("export"), "Stage 1 ended after blind export")
    active = state.get("active")
    if op == "D1_FINAL_TEST_SCHEDULE_CONTINUATION":
        require(active and active["operation"] == "D1_FINAL_TEST_COLLECTION" and active.get("seed") == seed,
                "Continuation is embedded once in its active final-test source; no standalone replay")
        return
    identity = assignment_id(op, seed=seed, cell=cell, fit_seed=fit_seed)
    require(active is None or active["assignment_id"] == identity, "Another assignment is unfinished")
    if identity in state["claims"]:
        require(active is not None and active["assignment_id"] == identity, "Assignment already attempted; no retry")
    if op in COLLECTION:
        split = COLLECTION[op]
        require(type(seed) is int and seed in SPLITS[split], "Seed is outside its fixed split")
        require(seed not in state[split], "Source already terminally accounted")
        if split == "train":
            require(not state["validation"] and not state["tv_seal"], "Train stage has closed")
        elif split == "validation":
            require(terminal_population(state, "train"), "All 100 train assignments must be terminal")
            require(not state["tv_seal"], "Validation stage has closed")
        else:
            require(state["registry"] and state["registry_remote"], "Registry must be frozen on the live remote first")
            require(len(state["fits"]) == 25 and [(r["cell"], r["fit_seed"]) for r in state["fits"]] == list(FIT_ORDER), "All 25 ordered fits are required")
            require(state["registry"].get("model_count") == 25 and state["registry"].get("original_reference_count") == 5, "Registry is incomplete")
            require(not state["final_seal"], "Final-test collection has closed")
    elif op == "TRAIN_VALIDATION_SEAL":
        require(terminal_population(state, "train") and terminal_population(state, "validation"), "All 130 train/validation sources must be terminal")
        require(not state["tv_seal"] and not state["final_test"], "No reseal or premature final-test records")
    elif op in TRAINING:
        require(state["tv_seal"] and state["tv_remote"], "Training requires remotely frozen validated seal")
        require(not state["registry"] and not state["final_test"], "Training stage has closed")
        require(len(state["fits"]) < len(FIT_ORDER) and (cell, fit_seed) == FIT_ORDER[len(state["fits"])], "Fit differs from frozen 25-assignment order")
        require((op == "D2_AUGMENTED_TRAINING") == (cell == "D2_augmented"), "Training operation/cell mismatch")
    elif op == "MODEL_SELECTION_REGISTRY":
        require(len(state["fits"]) == 25 and [(r["cell"], r["fit_seed"]) for r in state["fits"]] == list(FIT_ORDER), "All 25 complete ordered fits required")
        require(not state["registry"], "Registry already exists")
    elif op == "DATA_SEAL":
        require(terminal_population(state, "final_test") and state["registry_remote"], "All 50 final-test assignments must be terminal")
        require(not state["final_seal"], "Final-test seal already exists")
    elif op == "BLIND_ANNOTATION_EXPORT":
        require(state["final_seal"] and state["final_seal"].get("manifest") and state["final_seal"].get("outcome_seal"), "Separate final observation/outcome seals required")
    elif op == "PROVENANCE_VERIFY":
        require((state["tv_seal"] and not state["tv_remote"]) or (state["registry"] and not state["registry_remote"]), "No unverified remote barrier is pending")


def _verify_evidence_tree(value, *, root):
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            verify_descriptor(value, root=root)
        else:
            for key, child in value.items():
                # A successful DATA_SEAL terminal binds this descriptor inside
                # verified result bytes. Observation-only authorization replay
                # must never open outcome bytes, including for hashing.
                if key == "outcome_seal":
                    require(isinstance(child, dict) and isinstance(child.get("path"), str) and len(child.get("sha256", "")) == 64,
                            "Malformed separate outcome-seal binding")
                    continue
                _verify_evidence_tree(child, root=root)
    elif isinstance(value, list):
        for child in value:
            _verify_evidence_tree(child, root=root)


def verify_terminal(claim, item, *, root=ROOT):
    """Validate actual lifecycle/result bytes, not a completion Boolean."""
    parent = read_bound(item, root=root)
    for key in ("operation", "assignment_id", "authority_sha256", "protocol_sha256", "review_protocol_sha256", "output"):
        require(parent.get(key) == claim.get(key), "Parent terminal differs from claimed " + key)
    require(parent.get("schema") == TERMINAL_SCHEMA and parent.get("no_retry") is True,
            "A terminal must attest no retry")
    never_started = parent.get("process_not_started") is True
    if never_started:
        require(parent.get("worker_reaped") is False and parent.get("child_pid") is None and parent.get("exit_code") is None,
                "An unstarted process cannot claim a PID, exit or reap")
        require(not claim.get("started"), "Process start already durably recorded")
    else:
        require(parent.get("worker_reaped") is True and type(parent.get("exit_code")) is int,
                "A started process must be reaped with its actual exit status")
        require(claim.get("started", {}).get("pid") == parent.get("child_pid"), "Terminal PID differs from durable process start")
    _verify_evidence_tree(parent.get("evidence", {}), root=root)
    if parent.get("status") not in ("COMPLETE", "GENERATED"):
        require(parent.get("status") in ("FAILED", "TECHNICAL_MISSING", "INTEGRITY_FAILURE") and
                (never_started or parent["exit_code"] != 0 or parent["status"] == "INTEGRITY_FAILURE"),
                "Contradictory failed lifecycle")
        if parent["status"] == "TECHNICAL_MISSING":
            require(claim["operation"] in COLLECTION and not never_started, "Unattempted cannot become technical missing")
            worker = read_bound(parent["evidence"]["parent_exit"], root=root)
            require(worker.get("status") == "TECHNICAL_MISSING" and worker.get("worker_reaped") is True and worker.get("completion_verified") is False and worker.get("exit_code") != 0,
                    "Technical missing requires frozen worker's terminal accounting")
        return parent
    require(not never_started and parent["exit_code"] == 0, "Completed child did not exit normally")
    evidence, operation = parent["evidence"], claim["operation"]
    if operation in COLLECTION:
        expected = {"seed": claim["seed"], "mode": "scientific", "purpose": "SCIENTIFIC", "protocol_sha256": claim["authority_sha256"]}
        inner_claim = read_bound(evidence["claim"], root=root)
        completion = read_bound(evidence["completion"], root=root)
        records = read_bound(evidence["records"], root=root)
        require(all(inner_claim.get(k) == v and completion.get(k) == v for k, v in expected.items()), "Frozen worker identity differs")
        require(completion.get("status") == "COMPLETE" and completion.get("environment_closed") is True, "Environment was not closed before completion")
        require(completion.get("records") == evidence["records"], "Completion does not bind exact records")
        require(records.get("purpose") == "SCIENTIFIC" and records.get("protocol_sha256") == claim["authority_sha256"] and records.get("source_seed") == claim["seed"], "Source record authority mismatch")
        require(records.get("split") == COLLECTION[operation] and records.get("source_budget") == 7500 and records.get("model_inference_calls") == 0 and records.get("environment_close_completed_before_publication") is True, "Source budget, split, cleanup or inference contract differs")
        rows = records.get("records", [])
        require(len(rows) == 4 and {(r.get("boundary"), r.get("assignment")) for r in rows} == {(b, a) for b in (3, 5) for a in ("sham", "disturbance")}, "Source omitted an assigned slot")
        require(all(r.get("source_seed") == claim["seed"] for r in rows), "Source contains another seed")
        require(all(r.get("generation_status") in ("GENERATED", "BOUNDARY_UNREACHED") for r in rows), "Source slot is missing or contains an integrity failure")
        worker = read_bound(evidence["worker_parent_exit"], root=root)
        require(worker.get("seed") == claim["seed"] and worker.get("status") == "GENERATED" and worker.get("exit_code") == 0 and worker.get("worker_reaped") is True and worker.get("completion_verified") is True,
                "Frozen worker parent lifecycle did not complete normally")
        require(worker.get("verified") == {"completion_sha256": evidence["completion"]["sha256"], "result": evidence["records"]}, "Worker parent did not bind exact completion")
    elif operation in TRAINING:
        provenance = read_bound(evidence["training_provenance"], root=root)
        plan = read_bound(evidence["training_plan"], root=root)
        require(provenance.get("status") == "complete" and provenance.get("purpose") == "SCIENTIFIC" and provenance.get("protocol_sha256") == claim["authority_sha256"], "Incomplete or wrong-authority fit")
        require(provenance.get("cell") == claim["cell"] and provenance.get("fit_seed") == claim["fit_seed"], "Fit identity differs")
        require(plan.get("cell") == claim["cell"] and plan.get("fit_seed") == claim["fit_seed"] and plan.get("protocol_sha256") == claim["authority_sha256"], "Trainer plan differs from claim")
        require(provenance.get("checkpoint_sha256") == evidence["checkpoint"]["sha256"], "Selected checkpoint mismatch")
        epochs = [read_bound(v, root=root) for v in evidence["epochs"]]
        require(len(epochs) == 12 and [r.get("epoch") for r in epochs] == list(range(1, 13)) and provenance.get("epochs_recorded") == epochs, "Complete twelve-epoch evidence required")
        require(parent.get("input_seals") == claim.get("input_seals") and bool(parent.get("input_seals")), "Fit does not bind exact precommitted corpus seal")
    else:
        require(isinstance(evidence.get("result"), dict), "Metadata stage needs a bound result manifest")
        result = read_bound(evidence["result"], root=root)
        require(result.get("authority_sha256") == claim["authority_sha256"] and result.get("operation") == operation and result.get("status") == "PASS", "Metadata result is not this authorized stage")
        _verify_evidence_tree(result.get("outputs", {}), root=root)
        outputs = result["outputs"]
        if operation in ("TRAIN_VALIDATION_SEAL", "DATA_SEAL"):
            from mise.reviewer_round2_d_stage1_seals import validate_population_records
            stage = "train_validation" if operation == "TRAIN_VALIDATION_SEAL" else "final_test"
            manifest = read_bound(outputs["manifest"], root=root)
            audit = read_bound(outputs["audit"], root=root)
            validation = read_bound(outputs["stage1_validation"], root=root)
            require(manifest.get("protocol_sha256") == claim["authority_sha256"] and audit.get("manifest") == outputs["manifest"] and
                    audit.get("status") == "PASS_FIXED_ASSIGNMENT_INTEGRITY" and validation.get("manifest") == outputs["manifest"] and
                    validation.get("observation_audit") == outputs["audit"] and validation.get("authority_sha256") == claim["authority_sha256"], "Observation seal does not bind authority and exact validated inputs")
            prior = read_bound(claim["input_seals"]["manifest"], root=root) if stage == "final_test" else None
            prior_audit = read_bound(claim["input_seals"]["stage1_validation"], root=root) if stage == "final_test" else None
            expected = validate_population_records(manifest, stage, prior_manifest=prior,
                additional_image_identities=validation.get("source_image_identities"),
                prior_image_identities=prior_audit.get("source_image_identities") if prior_audit else None)
            require(all(validation.get(k) == v for k, v in expected.items()), "Stage 1 seal validation report differs from pure reconstruction")
            if operation == "DATA_SEAL":
                # This receipt is made by the coordinator only after initial
                # DATA_SEAL reconstruction. Replay follows the receipt, not B.
                acceptance = read_bound(evidence["outcome_acceptance"], root=root)
                require(acceptance.get("schema") == "mise.D.stage1.outcome-initial-acceptance.v1" and acceptance.get("status") == "PASS" and
                        acceptance.get("verification_scope") == "DATA_SEAL_INITIAL_ACCEPTANCE_ONLY" and
                        acceptance.get("authority_sha256") == claim["authority_sha256"] and
                        acceptance.get("outcome_seal") == outputs["outcome_seal"] and acceptance.get("observation_manifest") == outputs["manifest"],
                        "Initial outcome seal lacks its exact bound acceptance receipt")
        elif operation == "MODEL_SELECTION_REGISTRY":
            import yaml
            from mise.reviewer_round2_d_stage1_seals import validate_complete_registry, verify_registry_files
            protocol = yaml.safe_load(path_in_root("eval/research/reviewer_round2_experiment_d_protocol_v1.yaml", root).read_text())
            registry = read_bound(outputs["registry"], root=root)
            validate_complete_registry(registry, protocol=protocol, authority_sha256=claim["authority_sha256"])
            verify_registry_files(registry, root)
        elif operation == "BLIND_ANNOTATION_EXPORT":
            exported = read_bound(outputs["export_provenance"], root=root)
            require(exported.get("schema") == "mise.D.stage1.blind-export.provenance.v1" and exported.get("status") == "PASS_BLINDED_OBSERVATION_EXPORT" and
                    exported.get("inputs", {}).get("authority_sha256") == claim["authority_sha256"], "Blinded export terminal lacks its actual package provenance")
    return parent


def _apply(state, event, *, root):
    kind, operation = event["kind"], event["operation"]
    require(operation in OPERATIONS, "Unknown event operation")
    if kind == "CLAIM":
        require(state["active"] is None, "An unfinished durable claim blocks another launch")
        validate_stage_order(operation, state, event.get("seed"), event.get("cell"), event.get("fit_seed"))
        identity = assignment_id(operation, seed=event.get("seed"), cell=event.get("cell"), fit_seed=event.get("fit_seed"))
        require(operation not in ("PROVENANCE_VERIFY", "D1_FINAL_TEST_SCHEDULE_CONTINUATION") and identity == event.get("assignment_id") and identity not in state["claims"], "Claim cannot retry or stand alone for this operation")
        require(event.get("no_retry") is True and event.get("command"), "Claim must bind exact child command")
        _verify_evidence_tree(event.get("input_seals", {}), root=root)
        state["claims"][identity] = event
        state["active"] = event
    elif kind == "START":
        require(state["active"] and event.get("assignment_id") == state["active"]["assignment_id"] and operation == state["active"]["operation"], "Start lacks its exact exclusive claim")
        require(not state["active"].get("started") and type(event.get("pid")) is int and event["pid"] > 0, "Duplicate/invalid process start")
        state["active"] = {**state["active"], "started": event}
    elif kind == "TERMINAL":
        claim = state["active"]
        require(claim and event.get("assignment_id") == claim["assignment_id"] and operation == claim["operation"], "Terminal lacks its exact active claim")
        parent = verify_terminal(claim, event["parent_exit"], root=root)
        state["active"] = None
        if parent["status"] not in ("COMPLETE", "GENERATED"):
            state["stopped"] = True
            if operation in COLLECTION and parent["status"] == "TECHNICAL_MISSING":
                state[COLLECTION[operation]][claim["seed"]] = {"status": parent["status"], "parent_exit": event["parent_exit"]}
            return
        if operation in COLLECTION:
            state[COLLECTION[operation]][claim["seed"]] = {"status": "GENERATED", "parent_exit": event["parent_exit"]}
        elif operation in TRAINING:
            state["fits"].append({"cell": claim["cell"], "fit_seed": claim["fit_seed"], "parent_exit": event["parent_exit"]})
        else:
            result = read_bound(parent["evidence"]["result"], root=root)
            outputs = result["outputs"]
            if operation == "TRAIN_VALIDATION_SEAL":
                require(set(("manifest", "audit", "stage1_validation")) <= outputs.keys(), "TV seal is incomplete")
                state["tv_seal"] = outputs
            elif operation == "MODEL_SELECTION_REGISTRY":
                registry = read_bound(outputs["registry"], root=root)
                require(len(registry.get("models", [])) == 25 and len(registry.get("original_d2_references", [])) == 5, "Registry needs 25 fits and five original references")
                state["registry"] = {**outputs, "model_count": 25, "original_reference_count": 5}
            elif operation == "DATA_SEAL":
                require(set(("manifest", "audit", "stage1_validation", "outcome_seal")) <= outputs.keys(), "Separate observation and outcome seals required")
                state["final_seal"] = outputs
            elif operation == "BLIND_ANNOTATION_EXPORT":
                state["export"] = outputs
    elif kind == "REMOTE":
        require(operation == "PROVENANCE_VERIFY" and not state["active"], "Remote barrier cannot run during an assignment")
        validate_stage_order(operation, state)
        target = "tv_seal" if not state["tv_remote"] else "registry"
        require(event.get("target") == target, "Remote barrier out of order")
        bindings = event.get("bindings", [])
        expected = {k: v for k, v in state[target].items() if isinstance(v, dict) and "path" in v and "sha256" in v}
        require({row["name"] for row in bindings} == set(expected) and len(bindings) == len(expected), "Remote barrier omits sealed files")
        for row in bindings:
            require(row.get("descriptor") == expected[row["name"]], "Remote bytes differ from stage seal")
            verify_descriptor(row["descriptor"], root=root)
            proof = row["verification"]
            require(isinstance(proof, dict) and proof.get("status") == "PASS" and proof.get("exact_bytes_verified") is True and
                    proof.get("commit") == event.get("remote_verification_commit") == proof.get("repository_head") == proof.get("remote_head") and
                    proof.get("path") == row["descriptor"]["path"] and proof.get("sha256") == row["descriptor"]["sha256"] and len(str(proof.get("commit", ""))) == 40, "Missing exact remote commit/bytes")
        state["tv_remote" if target == "tv_seal" else "registry_remote"] = event
    else:
        raise PermissionError("Unknown ledger transition")


def load_state(ledger_dir, authority_sha256, protocol_sha256, *, root=ROOT, review_protocol_sha256=None):
    directory = path_in_root(ledger_dir, root)
    state = initial_state()
    if not directory.exists():
        return state
    require(directory.is_dir(), "Ledger is not a directory")
    event_paths = sorted(directory.glob("*.json"))
    for index, path in enumerate(event_paths, 1):
        require(path.name == f"{index:06d}.json", "Ledger event missing, renamed, or duplicated")
        event = json.loads(path.read_text())
        require(event.get("schema") == SCHEMA and event.get("sequence") == index and event.get("previous_sha256") == state["last_sha256"], "Ledger chain is invalid")
        require(event.get("authority_sha256") == authority_sha256 and event.get("protocol_sha256") == protocol_sha256, "Authority changed across stages")
        if review_protocol_sha256 is not None:
            require(event.get("review_protocol_sha256") == review_protocol_sha256, "Frozen review protocol changed")
        require(bool(event.get("timestamp")) and len(str(event.get("repository_head", ""))) == 40, "Missing timestamp/HEAD")
        _apply(state, event, root=root)
        state["events"], state["last_sha256"] = index, sha256(path)
    return state


def append_event(ledger_dir, payload, *, authority_sha256, protocol_sha256, review_protocol_sha256, repository_head, root=ROOT):
    directory = path_in_root(ledger_dir, root)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".append.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(directory, authority_sha256, protocol_sha256, root=root, review_protocol_sha256=review_protocol_sha256)
        protected = {"schema", "sequence", "previous_sha256", "timestamp", "repository_head", "authority_sha256", "protocol_sha256", "review_protocol_sha256"}
        require(not protected.intersection(payload), "Caller cannot override immutable ledger fields")
        event = {**payload, "schema": SCHEMA, "sequence": state["events"] + 1,
                 "previous_sha256": state["last_sha256"], "timestamp": datetime.now(timezone.utc).isoformat(),
                 "repository_head": repository_head, "authority_sha256": authority_sha256,
                 "protocol_sha256": protocol_sha256, "review_protocol_sha256": review_protocol_sha256}
        _apply(state, event, root=root)
        return write_new(directory / f"{event['sequence']:06d}.json", event, root=root)
