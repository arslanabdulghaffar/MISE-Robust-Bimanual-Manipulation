#!/usr/bin/env python3
"""Explicit, terminal-only analysis export; never launches episodes or inference.

Preparation of this source does not authorize invoking it. At invocation the
committed execution authority, exact execution HEAD, clean QUEUE_EXHAUSTED
terminal and source-bound production admission must all pass. The frozen V4
analysis API revalidates that admission independently before using its frozen
estimators. No partial-population estimator or ungated outcome table exists here.

All destinations are new, fixed paths outside the physical execution namespace.
Existing destinations cause failure, including a partial earlier export. The
original analysis/publication objects are serialized unchanged; registered
secondary projections live in a separate artifact. Nothing is overwritten,
re-executed, repaired, imputed, retried, staged or committed by this program.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "scripts/export_vla_five_checkpoint_contrast_recovered_final.py"
EXECUTION_HEAD = "8571dc5e241c6ae781744df818b10427c0afde0b"
READINESS_HEAD = "df1ccf483868a351dc649c8f28a03cc71cb38d41"
SETTINGS = "eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml"
AUTHORITY = "eval/research/vla_five_checkpoint_contrast_recovery_v5_execution_authority.yaml"
NAMESPACE = "artifacts/research/vla_five_checkpoint_contrast_recovery_v4"
TERMINAL = NAMESPACE + "/terminal.json"
PREFIX = "artifacts/research/vla_five_checkpoint_contrast_recovered_final_"
LAUNCHER = PREFIX + "launcher_record.json"
COMMAND = ["python3", "-B", "-u", "scripts/run_vla_five_checkpoint_contrast_recovery_v4.py",
           "--study", "--amendment", SETTINGS, "--execution-authority", AUTHORITY]
OUTPUTS = {name: PREFIX + name + ".json" for name in
           ("study", "analysis", "publication_data", "secondary", "provenance", "audit")}
OUTPUTS["report"] = "docs/research/vla-five-checkpoint-contrast-recovered-final.md"
PINS = {
    SETTINGS: "47905af03631e73527df8670be81684343d5e5c326f83a5c7a6f33aa7bae09a2",
    "scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py":
        "47aa58f8a03d7a5c4f99d59bd3a59bceeec8725d4503884fa9fa131932569009",
    "scripts/vla_contrast_recovery_v4_admission.py":
        "6103b69cf38c79ba44a23fe141b4e4a9111d67eb6c9127394292f50608f593c1",
    "scripts/run_vla_five_checkpoint_contrast_recovery_v4.py":
        "60ada832f032c271e2b498fba2d51c1f5c2ec234a648051010b22bc0eb34424c",
    "scripts/analyze_vla_five_checkpoint_contrast.py":
        "430827bff79ce5508736d82fb27001d7c1b7b9a03b6e473256ee9353f29be4f6",
    "scripts/paired_binary_uncertainty.py":
        "0c11c33a03072ba0e2e7bce9e0b102a14551ceac8ba3498e6015e5812a6ee8b9",
    "scripts/analyze_vla_closed_loop_50.py":
        "c66746398aea637a83a088247fa97d9ad96ece7e82ac423835e74ca506993b9e",
}
PROTECTED = frozenset(("p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui"))
SCHEMAS = "mise.research.contrast-recovered-final."


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_path(relative):
    require(isinstance(relative, str) and relative not in PROTECTED, "forbidden evidence path")
    item = Path(relative)
    require(not item.is_absolute() and ".." not in item.parts, "nonlocal evidence path")
    path = ROOT / item
    require(path.resolve().is_relative_to(ROOT), "evidence escapes repository")
    for parent in (path, *path.parents):
        if parent == ROOT:
            break
        require(not parent.is_symlink(), "symlink evidence/output path")
    return path


def encoded(value):
    # Full precision, strict finite JSON. No rounding in machine-readable data.
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def ref(relative):
    path = safe_path(relative)
    require(path.is_file(), f"missing file: {relative}")
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            count += len(block)
            digest.update(block)
    return {"path": relative, "sha256": digest.hexdigest(), "bytes": count}


def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=ROOT)


def repository_guard():
    require(git("rev-parse", "HEAD").decode().strip() == EXECUTION_HEAD,
            "export requires the exact execution HEAD; no analysis after a different commit")
    remote = git("ls-remote", "research", "refs/heads/main").decode().splitlines()
    require(remote == [EXECUTION_HEAD + "\trefs/heads/main"], "private research/main differs from execution HEAD")
    require(git("ls-files", "--", *sorted(PROTECTED)) == b"",
            "protected unrelated path unexpectedly tracked; do not inspect it")
    require(subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=ROOT).returncode == 0,
            "pre-existing tracked content or submodule is modified")
    require(subprocess.run(["git", "diff", "--cached", "--quiet", "--"], cwd=ROOT).returncode == 0,
            "staged changes are not allowed during final export")
    for relative, expected in PINS.items():
        require(ref(relative)["sha256"] == expected, f"frozen source changed: {relative}")
        require(hashlib.sha256(git("show", f"{EXECUTION_HEAD}:{relative}")).hexdigest() == expected,
                f"source is not bound at execution HEAD: {relative}")
    authority_bytes = git("show", f"{EXECUTION_HEAD}:{AUTHORITY}")
    require(ref(AUTHORITY)["sha256"] == hashlib.sha256(authority_bytes).hexdigest(),
            "execution authority differs from committed bytes")
    authority = json.loads(authority_bytes)
    require(authority["readiness_commit"] == READINESS_HEAD
            and authority["execution_authorized"] is True
            and authority["conditional_final_analysis_authorized"] is True
            and authority["scientific_analysis_authorized"] is True,
            "missing exact separate conditional final-analysis authority")
    return authority


def outputs_absent():
    for relative in OUTPUTS.values():
        path = safe_path(relative)
        require(path.parent.is_dir() and not path.exists(), f"refusing existing/misrouted output: {relative}")


def terminal_guard(expected=None):
    observed = ref(TERMINAL)
    if expected is not None:
        require(observed == expected, "terminal changed during export")
    terminal = json.loads(safe_path(TERMINAL).read_bytes())
    require(terminal["status"] == "QUEUE_EXHAUSTED" and terminal["reason"] is None,
            "STOP, nonterminal, or non-null reason forbids final analysis")
    require(terminal["assigned_total"] == 480
            and terminal["counts"] == {"COMPLETE": 479, "CLAIMED_INCOMPLETE": 1}
            and terminal["preserved_previous_completions"] == 208,
            "terminal is not the complete gated/29-control assigned population")
    require(type(terminal["native_termination_count"]) is int
            and 0 <= terminal["native_termination_count"] < 2
            and terminal["native_event_counter_initial_value"] == 0,
            "native stop counter is not eligible")
    require(terminal["no_rerun_or_replacement"] is True
            and terminal["no_further_execution_authorized"] is True
            and terminal["recovery_authority"]["parent_commit"] == EXECUTION_HEAD,
            "terminal authority/no-rerun binding failed")
    return terminal, observed


def local_module(name):
    relative = "scripts/" + name + ".py"
    require(ref(relative)["sha256"] == hashlib.sha256(git("show", f"{EXECUTION_HEAD}:{relative}")).hexdigest(),
            f"module differs from execution-commit source: {name}")
    module = importlib.import_module(name)
    require(Path(module.__file__).resolve() == ROOT / "scripts" / (name + ".py"),
            f"module path substitution: {name}")
    return module


def launcher_guard(terminal, terminal_ref, expected=None):
    observed = ref(LAUNCHER)
    if expected is not None:
        require(observed == expected, "actual launcher record changed during export")
    record = json.loads(safe_path(LAUNCHER).read_bytes())
    require(record["schema_version"] == "mise.research.contrast-recovered-final-launcher-record.v1"
            and record["execution_head"] == EXECUTION_HEAD
            and type(record["parent_exit_code"]) is int and record["parent_exit_code"] == 0,
            "parent process did not have an observed clean exit under the execution HEAD")
    require(record["command_argv"] == COMMAND and record["session_id"] == 50880
            and record["no_restart"] is True and record["no_stop"] is True,
            "actual launch command/session/no-restart/no-STOP evidence differs")
    require(record["terminal"] == terminal_ref, "launcher did not bind this exact terminal")
    structure = local_module("reconcile_vla_five_checkpoint_contrast_recovery_v4")
    assigned = structure.assignments()[209:]
    events = record["operational_events"]
    require(isinstance(events, list) and len(events) == len(assigned) == 271,
            "launcher lacks exactly 271 original ordered operational events")
    previous_native = 0
    for event, cell in zip(events, assigned):
        require(event["cell_id"] == cell["cell_id"] and event["status"] == "COMPLETE"
                and event["stop_reason"] is None and event["scientific_values_not_reported"] is True,
                "operational launcher event is missing, reordered, noncomplete or STOP")
        require(type(event["returncode"]) is int and type(event["native_termination_count"]) is int,
                "operational event lacks literal exit/native accounting")
        counter = event["native_termination_count"]
        require(counter in (previous_native, previous_native + 1) and counter < 2,
                "operational native counter changed prospectively allowed ordering")
        previous_native = counter
    require(previous_native == terminal["native_termination_count"], "launcher/terminal native counters disagree")
    return observed


class Inventory:
    """Deduplicated byte inventory; observations are never scientific estimates."""
    def __init__(self):
        self.files = {}
        self.references_checked = 0

    def add(self, reference, use):
        observed = ref(reference["path"])
        for key in ("sha256", "bytes"):
            if key in reference:
                require(observed[key] == reference[key], f"input {key} mismatch: {reference['path']}")
        self.references_checked += 1
        old = self.files.get(observed["path"])
        if old is not None:
            require(all(old[key] == observed[key] for key in observed), "input mutated during export")
            if use not in old["uses"]:
                old["uses"].append(use)
        else:
            self.files[observed["path"]] = {**observed, "uses": [use]}
        return observed

    def declared(self, value, use):
        # References and path->SHA ledgers only; no arbitrary strings are paths.
        if isinstance(value, dict):
            if isinstance(value.get("path"), str) and isinstance(value.get("sha256"), str):
                self.add(value, use)
            for key, item in value.items():
                if key in ("source_sha256", "implementation_sha256", "assets_sha256") and isinstance(item, dict):
                    for path, digest in item.items():
                        self.add({"path": path, "sha256": digest}, use + "." + key)
                self.declared(item, use + "." + str(key))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                self.declared(item, use + f"[{index}]")

    def namespace(self):
        base = safe_path(NAMESPACE)
        paths = []
        for path in sorted(base.rglob("*")):
            require(not path.is_symlink(), "symlink in final physical namespace")
            if path.is_file():
                relative = str(path.relative_to(ROOT))
                self.add({"path": relative}, "complete final physical namespace, including raw journals/frames/logs")
                paths.append(relative)
        return paths

    def recheck(self, namespace_paths):
        for reference in self.files.values():
            observed = ref(reference["path"])
            require(all(reference[key] == observed[key] for key in observed), "source mutated during export")
        now = sorted(str(path.relative_to(ROOT)) for path in safe_path(NAMESPACE).rglob("*") if path.is_file())
        require(now == namespace_paths, "physical namespace membership changed during export")


def registered_secondary(population, analysis, frozen, offline):
    """Exact registered projections from frozen analyze_rows, not new estimators.

    Source selectors: analyze_rows episode_matrix/reached decisions and
    offline_join loops. Only their already-admitted gated subset is exported;
    the original all-480 entry point is never invoked or monkeypatched.
    """
    decisions, episodes = [], []
    for row in population["rows"]:
        for decision in row["decisions"]:
            decisions.append({**deepcopy(decision), "seed": row["seed"], "variant": row["variant"],
                              "model_seed": row["model_seed"], "condition": row["severity"],
                              "worker_process_id": row["worker_process_id"]})
        by_phase = {decision["expected_phase"]: decision for decision in row["decisions"]}
        episodes.append({
            "seed": row["seed"], "variant": row["variant"], "model_seed": row["model_seed"],
            "condition": row["severity"], "success": row["success"],
            "failure_category": row["failure_category"], "failure": row["failure"],
            "physical_failure_reason": row["physical_failure_reason"],
            "independent_full_task_success": row["independent_full_task_success"],
            "controller_done": row["controller_done"], "completed_steps": deepcopy(row["completed_steps"]),
            "recovery_attempts": row["recovery_attempts"], "control_steps": row["control_steps"],
            "wall_seconds": row["wall_seconds"], "simulation_seconds": row["simulation_seconds"],
            "independent_evaluator_at_actual_termination": deepcopy(row["evaluation"]),
            "first_rejected_boundary": row["gate_rejection"]["expected_phase"] if row["gate_rejection"] else None,
            "execution_reached_mask": deepcopy(row["execution_reached_mask"]),
            "predicted_phase_by_boundary": {str(phase): by_phase[phase]["predicted_phase"]
                                             if phase in by_phase else "UNOBSERVED" for phase in range(1, 7)},
            "prediction_applicable": row["model_seed"] is not None})
    by_model = frozen.validate_offline_strong(population["protocol"], offline)
    join = []
    for model in frozen.MODELS:
        clean = analysis["variants"][f"model_{model}_clean"]
        strong = analysis["variants"][f"model_{model}_strong"]
        join.append({**by_model[model], "clean_successes": clean["successes"],
                     "strong_successes": strong["successes"], "closed_loop_environment_pairs": 30,
                     "strong_minus_clean_percentage_points": 100 * (strong["success_rate"] - clean["success_rate"]),
                     "strong_episode_rejections": strong["episode_gate_rejections"],
                     "strong_first_rejected_boundary_counts": deepcopy(strong["first_rejected_boundary_counts"])})
    return {"schema_version": SCHEMAS + "secondary.v1", "gated_episode_matrix": episodes,
            "observed_gated_decisions": decisions,
            "variant_descriptive_summaries": deepcopy(analysis["variants"]),
            "offline_strong_to_closed_loop_join": join,
            "offline_join_scope": "Same five checkpoint hashes, different offline/closed-loop populations; descriptive only, no n=5 correlation significance or causal prediction.",
            "core_adapter_scope": "The unchanged core analysis/publication performs no offline join; this separately registered secondary export does.",
            "ungated_outcomes_exported_or_summarized": False,
            "new_estimator_or_test": False, "imputation_or_post_stop_prediction": False,
            "projection_source": {"path": "scripts/analyze_vla_five_checkpoint_contrast.py",
                                  "sha256": PINS["scripts/analyze_vla_five_checkpoint_contrast.py"],
                                  "selectors": ["analyze_rows:decision_rows", "analyze_rows:episode_matrix",
                                                "_variant_summary", "validate_offline_strong", "analyze_rows:offline_join"]}}


def render_report(analysis, secondary):
    lines = ["# Recovered five-checkpoint contrast study: final gated analysis", "",
        "The registered gated primary population is complete: 450/450 cells, with 30 matched environment seeds per comparison. "
        "The assigned population remains 480: 479 valid completions and the permanent, unknown-cause `seed_12014_ungated` orphan. "
        "Ungated evidence is accounting-only (29/30); no incomplete-control effect, test, or 30-control table is computed.", "",
        f"Execution HEAD: `{EXECUTION_HEAD}`. Readiness HEAD: `{READINESS_HEAD}`. "
        "The separate committed execution sidecar supplied conditional final-analysis permission. "
        "Export followed QUEUE_EXHAUSTED with a null reason and successful source-bound production admission.", "",
        f"Observed new-segment native termination events: {secondary['provenance']['native_termination_count']}; "
        "counter baseline: 0. No systemic STOP occurred. The actual parent exit code was 0, with 271 ordered "
        "operational completion events and no restart; its separately saved launcher record is hash-bound.", "",
        "## Registered primary results", "",
        "All five frozen fits are shown. Effects are contrast minus clean in percentage points. "
        "Intervals are nominal 95% Tango paired-score intervals, not exact and not multiplicity-adjusted; "
        "tests are exact two-sided McNemar with one Holm family of ten. No voting, best-fit selection, equivalence, "
        "noninferiority, bootstrap, or model-population inference is introduced.", "",
        "| Model seed | Contrast | Clean successes / 30 | Contrast successes / 30 | Effect (pp) | Tango 95% CI (pp) | Exact p | Holm p |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for item in analysis["primary_comparisons"]:
        model, condition = item["model_seed"], item["candidate"]
        clean = analysis["variants"][f"model_{model}_clean"]["successes"]
        candidate = analysis["variants"][f"model_{model}_{condition}"]["successes"]
        low, high = item["confidence_interval_percentage_points"]
        lines.append(f"| {model} | {condition} | {clean} | {candidate} | {item['estimate_percentage_points']:.6g} | "
                     f"[{low:.6g}, {high:.6g}] | {item['exact_mcnemar_p']:.6g} | {item['holm_adjusted_p']:.6g} |")
    lines += ["", "The full transition counts and seed membership are retained in the unchanged analysis JSON. "
        "The machine-readable files retain full precision; these display values are rounded only for reading.", "",
        "## Fixed-panel description and registered secondary evidence", "",
        "| Contrast | Equal-weight mean effect (pp) | Sample SD across five fixed fits (pp) | Range (pp) |",
        "| --- | --- | --- | --- |"]
    for condition, item in analysis["finite_panel_descriptive"]["effects_percentage_points"].items():
        lines.append(f"| {condition} | {item['mean']:.6g} | {item['sample_standard_deviation']:.6g} | "
                     f"[{item['minimum']:.6g}, {item['maximum']:.6g}] |")
    lines += ["", "These are descriptions of the fixed five-fit panel, not 150 independent environments or a test over a population of models.", "",
        "| Model seed | Saved offline strong accuracy | Offline records / trajectories | Closed-loop strong rejections / 30 | First rejected boundary counts |",
        "| --- | --- | --- | --- | --- |"]
    for item in secondary["offline_strong_to_closed_loop_join"]:
        boundaries = "; ".join(f"{key}: {value}" for key, value in item["strong_first_rejected_boundary_counts"].items())
        lines.append(f"| {item['training_seed']} | {item['offline_strong_accuracy']:.8g} | "
                     f"{item['offline_records']} / {item['offline_represented_trajectories']} | "
                     f"{item['strong_episode_rejections']} | {boundaries} |")
    lines += ["", "The secondary JSON also contains all 450 gated episode masks, observed predicted/expected classes, "
        "eligible-phase versus completed-progress acceptance, recorded physical failure reasons, and recoveries. "
        "Reached-boundary rates use their actual observed denominators. Later decisions after rejection remain UNOBSERVED; "
        "gate-stopped episodes are not converted into hidden physical failures. The offline join is descriptive across different "
        "populations with identical checkpoint hashes; no correlation significance or causal prediction is computed.", "",
        "## Preservation and interpretation limits", "",
        "V4/V5 was adopted after 208 completions and before the remaining 271 executions, using the frozen primary/secondary "
        "structure and identity/completeness evidence. It is not the original preregistration. The raw historical false isolation "
        "flag is retained, not rewritten. Exact representation-aware validation and the prior audit supply the later integrity interpretation.", "",
        "At seed 12014 the absent shared ungated reference remains unavailable with `passed: null`; "
        "it is never reported as passed. All 15 gated initializations and the same-model clean-versus-contrast checks are required. "
        "This preserves the registered gated estimand but does not restore the missing shared-control diagnostic.", "",
        "Every signed checkpoint effect and rejection pattern is reported, including any null, heterogeneous, or reversed result. "
        "No automatic majority-vote label resolves W9. Scientific interpretation must use the complete per-model evidence above; "
        "no robustness or clean-benefit claim follows merely from eligibility or completion.", "",
        "[Independent scientific interpretation](vla-five-checkpoint-contrast-recovered-final-interpretation.md) "
        "is a separately authored post-export review of W9. This is a forward link, not a claim that the companion "
        "already exists or has passed review; it is not included in this generated package's byte inventory.", "",
        "This export is analysis of saved records only: no model inference, simulator execution, training, Experiment C, "
        "or manuscript revision. The original canonical incomplete-study files remain unchanged.", "", "## Files", ""]
    for name, relative in OUTPUTS.items():
        if name != "report":
            lines.append(f"- [{name}](../../{relative})")
    return ("\n".join(lines) + "\n").encode()


def write_exclusive(relative, data):
    path = safe_path(relative)
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    result = ref(relative)
    require(result["sha256"] == hashlib.sha256(data).hexdigest() and result["bytes"] == len(data),
            "exclusive output verification failed; retain partial package without retry")
    return result


def export_final(*, acknowledged=False):
    require(acknowledged is True, "explicit terminal-only final-analysis acknowledgement is required")
    # Lock the existing exporter inode read-only: no raw namespace lock or file
    # is created/modified, and simultaneous copies of this entry point refuse.
    with safe_path(SOURCE).open("rb") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        outputs_absent()
        authority = repository_guard()
        terminal, terminal_ref = terminal_guard()
        launcher_ref = launcher_guard(terminal, terminal_ref)
        source_ref = ref(SOURCE)
        admission_module = local_module("vla_contrast_recovery_v4_admission")
        # This is the actual, non-substitutable production integrity boundary.
        # It validates all raw lifecycles and the entire final ordered queue.
        population = admission_module.load_analysis_population(
            ROOT / SETTINGS, execution_authority_path=ROOT / AUTHORITY)
        adapter = local_module("analyze_vla_five_checkpoint_contrast_recovery_v4")
        adapter._validate_admission(population)  # checks only; no estimator
        require(population["admission"]["ungated_diagnostic"]["observed_completed"] == 29,
                "final control accounting is not 29/30")
        require(population["provenance"]["final_terminal"] == terminal_ref
                and population["provenance"]["recovery_authority"] == terminal["recovery_authority"],
                "production admission did not bind this exact terminal/authority")
        # Guard immediately before numerical work, not only at program start.
        repository_guard()
        terminal_guard(terminal_ref)
        launcher_guard(terminal, terminal_ref, launcher_ref)
        analysis, publication = adapter.analyze_authorized(
            ROOT / SETTINGS, execution_authority_path=ROOT / AUTHORITY, acknowledged=True)
        analysis_bytes, publication_bytes = encoded(analysis), encoded(publication)
        for key, value in population["provenance"].items():
            require(analysis["provenance"][key] == value,
                    f"frozen analysis used different production evidence: {key}")
        protocol = population["protocol"]
        inventory = Inventory()
        inventory.add(source_ref, "new serialization/projection-only exporter")
        inventory.add(terminal_ref, "clean terminal and final eligibility")
        inventory.add(launcher_ref, "observed parent exit, exact command and 271 ordered operational events")
        inventory.add({"path": SETTINGS, "sha256": PINS[SETTINGS]}, "V5 readiness remains unmodified")
        inventory.add({"path": AUTHORITY}, "committed execution and conditional scientific-analysis authority")
        inventory.declared(authority, "execution authority")
        inventory.declared(protocol, "frozen original protocol/source/scene/checkpoint/offline bindings")
        inventory.declared(population["provenance"], "production admission")
        # Metadata-only historical documents bind raw bytes, including the
        # orphan and old canonical outputs. No ungated endpoint is decoded here.
        structure = local_module("reconcile_vla_five_checkpoint_contrast_recovery_v4")
        history = {}
        for label, (relative, digest) in structure.PINNED.items():
            inventory.add({"path": relative, "sha256": digest}, "pinned historical " + label)
            if label in ("manifest", "queue", "archive", "audit", "inventory", "registry"):
                history[label] = json.loads(safe_path(relative).read_bytes())
                inventory.declared(history[label], "historical " + label)
        namespace_paths = inventory.namespace()
        offline_ref = inventory.add(protocol["offline_strong_reference"], "registered same-checkpoint descriptive join")
        frozen = local_module("analyze_vla_five_checkpoint_contrast")
        secondary = registered_secondary(population, analysis, frozen,
                                         json.loads(safe_path(offline_ref["path"]).read_bytes()))
        common = {"execution_head": EXECUTION_HEAD, "readiness_head": READINESS_HEAD,
                  "exporter": source_ref, "terminal": terminal_ref,
                  "actual_launcher_record": launcher_ref,
                  "native_termination_count": terminal["native_termination_count"],
                  "native_event_counter_initial_value": 0, "systemic_stop_occurred": False,
                  "execution_authority": ref(AUTHORITY), "readiness_amendment": ref(SETTINGS),
                  "original_protocol": ref(structure.PINNED["protocol"][0]),
                  "post_interruption_amendment_not_original_preregistration": True}
        secondary["provenance"] = {**common, "offline_reference": offline_ref,
                                   "core_analysis_output": OUTPUTS["analysis"],
                                   "core_analysis_object_unchanged": True}
        historical = {row["cell_id"]: row for row in history["manifest"]["cells"]}
        assigned = []
        for row in structure.assignments():
            item = deepcopy(row)
            if row["cell_id"] == structure.ORPHAN_ID:
                item.update(status="CLAIMED_INCOMPLETE", scientific_outcome=None,
                            termination_cause="UNKNOWN", orphan=deepcopy(history["archive"]["orphan"]))
            elif row["cell_id"] in historical:
                item.update(status="COMPLETE", evidence_segment="preserved_pre_V4",
                            artifacts=deepcopy(historical[row["cell_id"]]["artifacts"]))
            else:
                prefix = NAMESPACE + "/"
                artifacts = {}
                for directory in ("episodes", "claims", "completed", "ready", "launches", "worker_exits",
                                  "child_telemetry", "parent_validation", "predictions", "logs"):
                    extension = ".jsonl" if directory == "predictions" else ".log" if directory == "logs" else ".json"
                    relative = prefix + directory + "/" + row["cell_id"] + extension
                    require(relative in inventory.files, "completed-cell provenance file absent")
                    artifacts[directory] = {key: inventory.files[relative][key] for key in ("path", "sha256", "bytes")}
                item.update(status="COMPLETE", evidence_segment="authorized_V4_future_segment", artifacts=artifacts)
            assigned.append(item)
        study = {"schema_version": SCHEMAS + "study.v1", "status": "COMPLETE_GATED_PRIMARY_UNGATED_INCOMPLETE",
                 "provenance": common, "assigned_population": assigned,
                 "assigned_total": 480, "complete": 479, "claimed_incomplete": 1, "unstarted": 0,
                 "gated_complete": 450, "gated_assigned": 450, "ungated_complete": 29, "ungated_assigned": 30,
                 "production_admission": deepcopy(population["admission"]),
                 "production_admission_provenance": deepcopy(population["provenance"]),
                 "gated_result_records": deepcopy(population["rows"]),
                 "gated_records_are_unchanged_admission_rows": True,
                 "ungated_outcome_values_exported": False,
                 "historical_raw_false_flag_not_repaired": True,
                 "completion_does_not_mean_task_success": True}
        payloads = {"study": encoded(study), "analysis": analysis_bytes,
                    "publication_data": publication_bytes, "secondary": encoded(secondary),
                    "report": render_report(analysis, secondary)}
        require(encoded(analysis) == analysis_bytes and encoded(publication) == publication_bytes,
                "export formatting mutated frozen analysis/publication objects")
        # No writes until every projection, strict JSON encoding and source
        # recheck succeeds. A later I/O failure leaves evidence; never retry it.
        inventory.recheck(namespace_paths)
        require(ref(SOURCE) == source_ref, "exporter source changed during analysis")
        repository_guard()
        terminal_guard(terminal_ref)
        launcher_guard(terminal, terminal_ref, launcher_ref)
        outputs_absent()
        written = {name: write_exclusive(OUTPUTS[name], data) for name, data in payloads.items()}
        provenance = {"schema_version": SCHEMAS + "provenance.v1", **common,
                      "input_references_checked": inventory.references_checked,
                      "unique_input_files": len(inventory.files),
                      "inputs": [inventory.files[key] for key in sorted(inventory.files)],
                      "physical_namespace_exact_files": namespace_paths,
                      "output_files": written,
                      "cycle_policy": "provenance excludes its own bytes and final audit; audit binds provenance and all other outputs but not itself",
                      "protected_unrelated_files_not_opened_or_hashed": sorted(PROTECTED),
                      "primary_methods": deepcopy(analysis["provenance"]["numerical_functions"]),
                      "secondary_projection": secondary["projection_source"],
                      "no_native_or_model_execution": True,
                      "core_analysis_and_publication_preserved_unchanged": True}
        written["provenance"] = write_exclusive(OUTPUTS["provenance"], encoded(provenance))
        audit = {"schema_version": SCHEMAS + "export-audit.v1", "status": "PASS_EXPORT_GUARDS_AND_PROVENANCE",
                 **common, "output_files": written, "assigned_total": 480, "completed": 479,
                 "gated_complete": 450, "ungated_complete": 29, "orphan_count": 1,
                 "primary_pairs_each": 30, "primary_comparisons": 10, "holm_family_size": 10,
                 "stop_reason": None, "terminal_status": "QUEUE_EXHAUSTED",
                 "required_gated_integrity_passed": True, "all_shared_ungated_checks_passed": None,
                 "seed12014_shared_control": "UNAVAILABLE_BOUND_SECONDARY_ORPHAN",
                 "source_bound_admission_independently_revalidated_by_frozen_adapter": True,
                 "all_existing_outputs_refused": True, "frozen_sources_and_old_outputs_not_written": True,
                 "input_bytes_rechecked_before_output": True,
                 "no_control_statistics_or_available_case_primary_estimator": True,
                 "no_new_test_estimator_imputation_or_correlation": True,
                 "primary_objects_unchanged": True,
                 "independent_audit": False,
                 "audit_scope": "Exporter self-check; independent source and result review is separate. No self-hash cycle."}
        written["audit"] = write_exclusive(OUTPUTS["audit"], encoded(audit))
        return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-after-terminal-eligibility", action="store_true",
                        help="Explicitly opt in to approved final analysis; never use during collection")
    args = parser.parse_args()
    if not args.export_after_terminal_eligibility:
        parser.error("no default operation: explicit terminal-only final-analysis opt-in is required")
    written = export_final(acknowledged=True)
    print(json.dumps({"status": "EXPORTED_COMPLETE_GATED_PRIMARY", "outputs": written}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
