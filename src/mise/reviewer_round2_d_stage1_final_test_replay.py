"""Checkpoint-free replay of the accepted Stage 1 prefix and final-only suffix.

This adapter is accounting, not execution authority. Historical metadata must
equal the committed b5bc971 bytes. Checkpoint *descriptors* are authenticated by
that committed inventory; checkpoint payload presence/integrity is deliberately
NOT re-established here. The frozen lifecycle validator otherwise runs intact
in private globals, including its initial-outcome-acceptance receipt boundary.
No historical module globals, ledger events, or scientific bytes are changed.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import types

import yaml

from mise import reviewer_round2_d_stage1_ledger as v1
from mise import reviewer_round2_d_stage1_accounting_recovery as recovery
from mise import reviewer_round2_d_stage1_seals as seals

ROOT = v1.ROOT
BASELINE = "b5bc971bf0b215c5afb42f61fa320852b8327cd4"
REGISTRY_FREEZE = "513c946e8aabda016f99e4cb15409160dc79d2ac"
PREFIX_COUNT = 472
PREFIX_SHA = "25f5ed1adc11f1ed79adbdff9562bdde8bd4b8f9dd6b21c29776e0f1f5eaaf66"
REGISTRY = "artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json"
REGISTRY_SHA = "8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d"
REGISTRY_BYTES = 1751902
REPORT_PREFIX = "artifacts/research/reviewer_round2_experiment_d_stage1_"
INVENTORY = REPORT_PREFIX + "training_checkpoint_inventory_v1.json"
COMPLETION = REPORT_PREFIX + "training_completion_v1.json"
REMOTE_REPORT = REPORT_PREFIX + "training_remote_verification_v1.json"
AMENDMENT_SHA = "343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c"
ADOPTION_SHA = "950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe"
ALLOWED = frozenset(("D1_FINAL_TEST_COLLECTION", "D1_FINAL_TEST_SCHEDULE_CONTINUATION",
                     "DATA_SEAL", "BLIND_ANNOTATION_EXPORT", "PROVENANCE_VERIFY"))
APPEND_OPERATIONS = ALLOWED - {"D1_FINAL_TEST_SCHEDULE_CONTINUATION", "PROVENANCE_VERIFY"}
PAYLOAD_SUFFIXES = frozenset((".pt", ".pth", ".safetensors", ".onnx"))
METADATA_SUFFIXES = frozenset((".json", ".jsonl", ".yaml", ".yml", ".py", ".md", ".txt", ".log"))


def require(condition, message):
    if not condition:
        raise PermissionError("FINAL_TEST_REPLAY_FAIL_CLOSED: " + message)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _descriptor_fields(value):
    require(isinstance(value, dict) and isinstance(value.get("path"), str)
            and isinstance(value.get("sha256"), str) and len(value["sha256"]) == 64,
            "Malformed descriptor")
    return {k: value[k] for k in ("path", "sha256", "bytes") if k in value}


def _metadata_name(name):
    """Validate BEFORE any local read or Git-object request (including tests)."""
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and "\n" not in name
            and "\r" not in name and ":" not in name, "Noncanonical metadata path")
    require(path.suffix in METADATA_SUFFIXES, "Not an admitted metadata file: " + name)
    require(not name.startswith("artifacts/models/") or path.suffix == ".json",
            "Only JSON metadata may be read in model namespaces")
    return name


class CommittedMetadata:
    """Bounded Git batch reader; it cannot request a checkpoint Git object."""
    def __init__(self, root, commit=BASELINE):
        self.root, self.commit = Path(root).resolve(), commit
        self.cache = {}
        self.process = None

    def get(self, name):
        name = _metadata_name(name)
        if name not in self.cache:
            if self.process is None:
                self.process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=self.root,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.process.stdin.write((self.commit + ":" + name + "\n").encode())
            self.process.stdin.flush()
            header = self.process.stdout.readline().split()
            require(len(header) == 3 and header[1] == b"blob", "Missing committed metadata: " + name)
            size = int(header[2])
            raw = self.process.stdout.read(size)
            require(len(raw) == size and self.process.stdout.read(1) == b"\n", "Incomplete Git metadata object")
            self.cache[name] = raw
        return self.cache[name]

    def close(self):
        if self.process is not None:
            self.process.stdin.close()
            self.process.stdout.close()
            self.process.stderr.close()
            self.process.wait(timeout=10)


class MetadataReader:
    """Checkpoint descriptors are checked without stat/open/hash of payloads."""
    def __init__(self, root, committed):
        self.root = Path(root).resolve()
        self.committed = committed
        self.checkpoints = {}
        self.historical = True
        self.seen = {}
        self.historical_names = set()
        self.checkpoint_descriptor_checks = 0

    def raw(self, name):
        name = _metadata_name(name)
        path = v1.path_in_root(name, self.root)
        raw = path.read_bytes()
        if self.historical or name in self.historical_names or name.startswith("artifacts/models/"):
            require(raw == self.committed.get(name), "Historical metadata changed: " + name)
            self.historical_names.add(name)
        binding = {"path": name, "sha256": _digest(raw), "bytes": len(raw)}
        require(name not in self.seen or self.seen[name] == binding, "Metadata changed during replay")
        self.seen[name] = binding
        return raw

    def describe(self, name):
        raw = self.raw(name)
        return {"path": name, "sha256": _digest(raw), "bytes": len(raw)}

    def verify(self, item, *, root=None):
        item = _descriptor_fields(item)
        name = item["path"]
        # No path resolution, stat, open, hash stream, or deserialization here.
        if Path(name).suffix in PAYLOAD_SUFFIXES:
            expected = self.checkpoints.get(name)
            require(expected is not None and all(expected.get(k) == v for k, v in item.items()),
                    "Checkpoint descriptor is not in the committed inventory")
            self.checkpoint_descriptor_checks += 1
            return self.root / name
        actual = self.describe(name)
        require(all(actual.get(k) == v for k, v in item.items()), "Bound metadata changed: " + name)
        return self.root / name

    def read(self, item, *, root=None):
        _metadata_name(item["path"])
        self.verify(item)
        return json.loads(self.raw(item["path"]))

    def unchanged(self):
        for name, binding in tuple(self.seen.items()):
            require(_digest(v1.path_in_root(name, self.root).read_bytes()) == binding["sha256"],
                    "Metadata changed before replay completed: " + name)


def _validate_archive(registry, inventory, completion, remote):
    """Pure cross-document identity checks; no outcome or payload examination."""
    expected_order = list(v1.FIT_ORDER)
    require([(r.get("cell"), r.get("fit_seed")) for r in registry.get("models", [])] == expected_order,
            "All 25 ordered registry models required")
    require([(r.get("cell"), r.get("fit_seed")) for r in completion.get("fits", [])] == expected_order,
            "All 25 ordered completion witnesses required")
    require(remote.get("status") == "PASS" and remote.get("ledger_events") == PREFIX_COUNT
            and remote.get("ordinary_completed_fits") == 25 and remote.get("active_assignment") is None
            and remote.get("stopped_due_to_failure") is False, "Incomplete frozen remote report")
    require(remote.get("registry") == {"path": REGISTRY, "sha256": REGISTRY_SHA, "bytes": REGISTRY_BYTES}
            and remote.get("registry_freeze_commit") == REGISTRY_FREEZE
            and remote.get("remote_event_sequence") == PREFIX_COUNT
            and remote.get("remote_provenance_event", {}).get("sha256") == PREFIX_SHA,
            "Wrong registry or remote barrier identity")
    require(remote.get("remote_event_recovery_adoption_sha256") == ADOPTION_SHA
            and remote.get("recovery_disclosure_preserved") is True
            and remote.get("source14128_outer_exit") == recovery.UNKNOWN
            and remote.get("source14128_outer_reap") == recovery.UNKNOWN,
            "Recovery disclosure changed")
    scientific = inventory.get("scientific_checkpoint_payloads", [])
    references = inventory.get("frozen_original_references", [])
    require(inventory.get("status") == "PASS" and len(scientific) == 191 and len(references) == 5,
            "Incomplete committed checkpoint inventory")
    descriptors = {}
    for row in scientific + references:
        binding = _descriptor_fields(row)
        require(Path(binding["path"]).suffix in PAYLOAD_SUFFIXES and binding.get("bytes", 0) > 0
                and binding["path"] not in descriptors, "Invalid/duplicate payload descriptor")
        descriptors[binding["path"]] = binding
    selected = [row for row in scientific if row.get("canonical_selected") is True]
    remote_selected = remote.get("all_25_selected_checkpoint_descriptors", [])
    require(len(selected) == len(remote_selected) == 25, "Incomplete selected checkpoint panel")
    require([(r.get("cell"), r.get("fit_seed")) for r in remote_selected] == expected_order,
            "Remote selected model order changed")
    selected_paths = {r["path"] for r in selected}
    for row, fit, binding in zip(registry["models"], completion["fits"], remote_selected):
        expected = descriptors.get(row["checkpoint_path"])
        require(expected and row["checkpoint_path"] in selected_paths
                and row["checkpoint_sha256"] == expected["sha256"]
                and _descriptor_fields(binding) == expected and fit.get("checkpoint") == expected
                and binding.get("selected_epoch") == row["selected_epoch"] == fit.get("selected_epoch"),
                "Selected checkpoint/provenance chain differs")
        require(fit.get("selected_epoch_checkpoint") == descriptors.get(fit.get("selected_epoch_checkpoint", {}).get("path")),
                "Selected epoch payload descriptor differs")
    remote_refs = remote.get("five_frozen_original_reference_descriptors", [])
    require(len(registry.get("original_d2_references", [])) == len(remote_refs) == 5,
            "Exactly five frozen original references required")
    for row, reference in zip(registry["original_d2_references"], remote_refs):
        expected = descriptors.get(row["path"])
        require(expected and row["sha256"] == expected["sha256"]
                and _descriptor_fields(reference) == expected and row.get("purpose") == "FROZEN_ORIGINAL_REFERENCE",
                "Frozen original reference differs")
    return descriptors


def _private_ledger(reader):
    """One import is privately rerouted; original registry checks stay intact."""
    source = reader.raw(recovery.V1_SOURCE)
    require(_digest(source) == recovery.V1_SOURCE_SHA, "Frozen ledger source changed")
    # Ensure the copied registry function itself is the committed source.
    seals_source = "src/mise/reviewer_round2_d_stage1_seals.py"
    require(reader.raw(seals_source) == reader.committed.get(seals_source),
            "Frozen registry validator source changed")
    tree = ast.parse(source)
    changed = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "mise.reviewer_round2_d_stage1_seals":
            removed = [item for item in node.names if item.name == "verify_registry_files"]
            if removed:
                require(len(removed) == 1 and removed[0].asname is None, "Unexpected frozen import")
                node.names = [item for item in node.names if item.name != "verify_registry_files"]
                changed += 1
    require(changed == 1, "Registry routing must change exactly one import")
    namespace = {"__file__": str(reader.root / recovery.V1_SOURCE), "__name__": __name__ + "._private"}
    exec(compile(tree, str(reader.root / recovery.V1_SOURCE), "exec"), namespace)
    registry_globals = dict(seals.verify_registry_files.__globals__)
    registry_globals.update(verify_descriptor=lambda root, item: reader.verify(item),
                            read_bound=lambda root, item: reader.read(item))
    registry_check = types.FunctionType(seals.verify_registry_files.__code__, registry_globals,
                                        "verify_registry_files", seals.verify_registry_files.__defaults__)
    namespace.update(verify_descriptor=reader.verify, read_bound=reader.read,
                     terminal_population=recovery.terminal_population,
                     verify_registry_files=registry_check)
    return namespace


terminal_population = recovery.terminal_population


def validate_stage_order(op, state, seed=None, cell=None, fit_seed=None):
    require(op in ALLOWED and cell is None and fit_seed is None, "Operation outside final-only scope")
    require(not state.get("stopped"), "Prior failed terminal requires author review; no later assignment")
    require((state.get("registry_remote") or {}).get("sequence") == PREFIX_COUNT
            and (state.get("registry_remote") or {}).get("remote_verification_commit") == REGISTRY_FREEZE,
            "Accepted registry remote barrier required")
    require([(r.get("cell"), r.get("fit_seed")) for r in state.get("fits", [])] == list(v1.FIT_ORDER),
            "All original 25 complete fits required")
    require((state.get("registry") or {}).get("model_count") == 25
            and (state.get("registry") or {}).get("original_reference_count") == 5,
            "Complete registry required")
    if op == "PROVENANCE_VERIFY":
        require(state.get("active") is None and terminal_population(state, "final_test")
                and {"manifest", "audit", "stage1_validation", "outcome_seal"} <= set(state.get("final_seal") or {})
                and (state.get("export") or {}).get("export_provenance"),
                "Final sidecar requires completed seal/export")
        return
    v1.validate_stage_order(op, state, seed, cell, fit_seed)
    if op == "D1_FINAL_TEST_COLLECTION":
        remaining = sorted(set(v1.SPLITS["final_test"]) - set(state["final_test"]))
        require(remaining and seed == remaining[0], "Final-test sources must proceed in ascending seed order")


def _validate_future_event(event, state):
    require(event.get("kind") in ("CLAIM", "START", "TERMINAL")
            and event.get("operation") in APPEND_OPERATIONS, "Only normal final-only lifecycle suffix is permitted")
    require(not state.get("stopped"), "Failure STOP cannot be bypassed")
    require(event.get("sequence", 0) <= 628, "Final Stage 1 ends at export; provenance uses a sidecar")


def _git_barrier(root, verify_remote):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    for ancestor in (BASELINE, REGISTRY_FREEZE):
        require(subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, head], cwd=root,
                              capture_output=True).returncode == 0, "Accepted baseline/freeze is not an ancestor")
    remote = None
    if verify_remote:
        rows = subprocess.check_output(["git", "ls-remote", "--exit-code", "research", "refs/heads/main"],
                                       cwd=root, text=True).splitlines()
        require(len(rows) == 1 and rows[0].split()[0] == head, "Live research/main differs from local HEAD")
        remote = head
    return head, remote


def load_state(ledger_dir, authority_sha256, protocol_sha256, *, root=ROOT,
               review_protocol_sha256=None, verify_remote=True):
    root = Path(root).resolve()
    require(v1.path_in_root(ledger_dir, root) == root / recovery.LEDGER, "Only canonical Stage 1 ledger accepted")
    require(authority_sha256 == protocol_sha256 == recovery.AUTHORITY_SHA
            and review_protocol_sha256 in (None, recovery.REVIEW_SHA), "Frozen authority/review differs")
    head, remote_head = _git_barrier(root, verify_remote)
    committed = CommittedMetadata(root)
    reader = MetadataReader(root, committed)
    try:
        reader.verify({"path": recovery.AUTHORITY, "sha256": recovery.AUTHORITY_SHA})
        reader.verify({"path": recovery.REVIEW, "sha256": recovery.REVIEW_SHA})
        reader.verify({"path": recovery.AMENDMENT, "sha256": AMENDMENT_SHA})
        reader.verify({"path": recovery.ADOPTION, "sha256": ADOPTION_SHA})
        registry = reader.read({"path": REGISTRY, "sha256": REGISTRY_SHA, "bytes": REGISTRY_BYTES})
        inventory = json.loads(reader.raw(INVENTORY))
        completion = json.loads(reader.raw(COMPLETION))
        report = json.loads(reader.raw(REMOTE_REPORT))
        live_committed = CommittedMetadata(root, head)
        try:
            require(live_committed.get(REGISTRY) == reader.raw(REGISTRY),
                    "Registry bytes at current HEAD/live remote differ from accepted baseline")
            require(live_committed.get(recovery.LEDGER + "/000472.json") == reader.raw(recovery.LEDGER + "/000472.json"),
                    "Accepted remote barrier is not exact at current HEAD")
        finally:
            live_committed.close()
        reader.verify(report["completion_report"])
        reader.verify(report["checkpoint_retention_inventory"])
        reader.verify(report["remote_provenance_event"])
        reader.checkpoints = _validate_archive(registry, inventory, completion, report)
        protocol = yaml.safe_load(reader.raw(recovery.REVIEW))
        seals.validate_complete_registry(registry, protocol=protocol, authority_sha256=authority_sha256)
        amendment = yaml.safe_load(reader.raw(recovery.AMENDMENT))
        adoption = json.loads(reader.raw(recovery.ADOPTION))
        reader.verify(adoption["amendment"])
        envelope = reader.read(adoption["verification_report"])
        require(envelope.get("source_bytes_unchanged") is True and envelope.get("old_ledger_bytes_unchanged") is True
                and envelope.get("scientific_execution") is False, "Recovery verification envelope changed")
        reader.verify(envelope["before_audit"])
        # The local-only scientific trace is bound in both committed adoption
        # and verification metadata. It is not a new ordinary outer terminal
        # and is not opened here. Source-byte preservation is audited separately.
        for key in ("claim", "completion", "parent_exit", "records", "started"):
            reader.verify(adoption["verified_inner_collection_descriptors"][key])
        private = _private_ledger(reader)
        paths = sorted((root / recovery.LEDGER).glob("*.json"))
        require(PREFIX_COUNT <= len(paths) <= 628, "Accepted prefix incomplete or extra final events")
        state = v1.initial_state()
        for index, path in enumerate(paths, 1):
            require(path.name == f"{index:06d}.json", "Missing, renamed or duplicate ledger event")
            reader.historical = index <= PREFIX_COUNT
            raw = reader.raw(str(path.relative_to(root)))
            event = json.loads(raw)
            require(event.get("schema") == v1.SCHEMA and event.get("sequence") == index
                    and event.get("previous_sha256") == state["last_sha256"], "Invalid event hash chain")
            require(event.get("authority_sha256") == event.get("protocol_sha256") == recovery.AUTHORITY_SHA
                    and event.get("review_protocol_sha256") == recovery.REVIEW_SHA,
                    "Event authority/review changed")
            require(event.get("timestamp") and len(str(event.get("repository_head", ""))) == 40, "Missing timestamp/HEAD")
            if index > recovery.PREFIX_COUNT:
                require(event.get("accounting_recovery_sha256") == ADOPTION_SHA, "Recovery overlay binding omitted")
            if index > PREFIX_COUNT:
                _validate_future_event(event, state)
                private["validate_stage_order"] = validate_stage_order
            private["_apply"](state, event, root=root)
            state["events"], state["last_sha256"] = index, _digest(raw)
            if index == recovery.PREFIX_COUNT:
                state = recovery.apply_recovery(state, adoption, amendment, envelope["verification"])
                state["accounting_recovery"]["descriptor"] = reader.describe(recovery.ADOPTION)
            if index == PREFIX_COUNT:
                require(state["last_sha256"] == PREFIX_SHA and state["active"] is None and not state["stopped"]
                        and not state["final_test"] and not state["final_seal"] and not state["export"],
                        "Accepted historical terminal state changed")
                validate_stage_order("D1_FINAL_TEST_COLLECTION", state, seed=14131)
        reader.unchanged()
        require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == head,
                "Repository HEAD changed during replay")
        state = recovery._counts(state)
        state["final_test_replay"] = {"schema": "mise.D.stage1.final-test-metadata-replay.v1", "status": "PASS",
            "historical_prefix_events": PREFIX_COUNT, "historical_prefix_sha256": PREFIX_SHA,
            "baseline_repository_head": BASELINE, "repository_head": head, "remote_head": remote_head,
            "registry_sha256": REGISTRY_SHA, "committed_metadata_files_verified": len(reader.historical_names),
            "registry_current_head_exact_bytes_verified": True,
            "checkpoint_descriptor_checks": reader.checkpoint_descriptor_checks, "checkpoint_payload_opens": 0,
            "checkpoint_payload_integrity_rechecked": False, "scientific_authority_conferred": False}
        return state
    finally:
        committed.close()


def verify_terminal(claim, item, *, root=ROOT):
    """Prospective final-only normal terminal; no historical checkpoint path."""
    require(claim.get("operation") in APPEND_OPERATIONS, "Only final-only terminal validation allowed")
    reader = MetadataReader(root, CommittedMetadata(root))
    reader.historical = False
    try:
        private = _private_ledger(reader)
        result = private["verify_terminal"](claim, item, root=root)
        reader.unchanged()
        return result
    finally:
        reader.committed.close()


def append_event(ledger_dir, payload, *, authority_sha256, protocol_sha256,
                 review_protocol_sha256, repository_head, root=ROOT):
    """Future execution integration only; caller must separately authorize.

    No REMOTE event is introduced. This function is not invoked in the current
    implementation-only phase, whose runtime authorization denies all dispatch.
    """
    # The current interface is implementation-only. Deny direct calls before
    # even opening the append lock; later author approval must change runtime
    # authorization explicitly before this compatibility path can be used.
    from mise.reviewer_round2_d_stage1_final_test_runtime import authorize_operation
    authorize_operation(payload.get("operation"), recovery.AUTHORITY,
        output=payload.get("output"), seed=payload.get("seed"), cell=payload.get("cell"),
        fit_seed=payload.get("fit_seed"), for_claim=payload.get("kind") == "CLAIM", root=root)
    directory = v1.path_in_root(ledger_dir, root)
    require(directory == Path(root).resolve() / recovery.LEDGER, "Canonical ledger required")
    with (directory / ".append.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(directory, authority_sha256, protocol_sha256, root=root,
                           review_protocol_sha256=review_protocol_sha256)
        require(repository_head == state["final_test_replay"]["repository_head"], "Append HEAD differs from replay")
        protected = {"schema", "sequence", "previous_sha256", "timestamp", "repository_head",
                     "authority_sha256", "protocol_sha256", "review_protocol_sha256", "accounting_recovery_sha256"}
        require(not protected.intersection(payload), "Cannot override immutable event header")
        event = {**payload, "schema": v1.SCHEMA, "sequence": state["events"] + 1,
                 "previous_sha256": state["last_sha256"], "timestamp": datetime.now(timezone.utc).isoformat(),
                 "repository_head": repository_head, "authority_sha256": authority_sha256,
                 "protocol_sha256": protocol_sha256, "review_protocol_sha256": review_protocol_sha256,
                 "accounting_recovery_sha256": ADOPTION_SHA}
        _validate_future_event(event, state)
        committed = CommittedMetadata(root)
        reader = MetadataReader(root, committed)
        reader.historical = False
        try:
            private = _private_ledger(reader)
            private["validate_stage_order"] = validate_stage_order
            private["_apply"](state, event, root=root)
            reader.unchanged()
            return v1.write_new(directory / f"{event['sequence']:06d}.json", event, root=root)
        finally:
            committed.close()
