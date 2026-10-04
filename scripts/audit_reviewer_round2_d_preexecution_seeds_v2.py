#!/usr/bin/env python3
"""Static recovery seed audit at eb409ac; append-only and no scientific imports.

All reachable commit trees supply historical path/blob identities. Exact approved
reservation/specification blobs are distinguished from actual non-study source
artifacts. No D namespace is blanket-exempted, and scientific IDs never move.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "eb409ac1fd7b27116512f2ca32d2883b9d1cde5c"
DESIGN = "0fe3dedf446e3175a6bf484730be5427989383be"
DESIGN_PARENT = "000e0356926a20afac124aafaa574efbb5c46c91"
AUDIT_PATH = "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/seed_audit_v2.json"
OLD_AUDITOR = "scripts/audit_reviewer_round2_d_preexecution_seeds.py"
SCIENCE = frozenset(range(14001,14201)) | frozenset(range(15001,15051))
COLLECTION = frozenset(range(1000001,1000013))
D2 = frozenset(range(1000013,1000019))
SYNTHETIC = frozenset(range(1000019,1000023))
COMMISSION_ROOT = "artifacts/research/reviewer_round2_d_commissioning_v1"
PROTECTED = frozenset({"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py", "scripts/research_perception_ceiling.py",
    "src/mise/server.py.bak-final-gui", "update_final_gui.py", "web/src/App.tsx.bak-final-gui"})
SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".md", ".py", ".txt", ".log", ".toml", ".xml"}
SEED = re.compile(r"(?i)(?:seed|source|train|test|validation|synthetic)[_: /=-]*(\d{1,9})(?![\d.])")
RANGE = re.compile(r"(?<![\w.])(\d{3,9})\s*(?:–|—|\.\.|through|to|-)\s*(\d{3,9})(?![\w.])")
OWNER = re.compile(r"^artifacts/research/reviewer_round2_d_commissioning_v1/collection/source_(\d+)/")
# Explicit approved implementation/specification identities, not a prefix rule.
# The corresponding blob MUST be exactly the one committed at the approved base.
IMPLEMENTATION_SPECIFICATIONS = tuple("""
artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json
artifacts/research/reviewer_round2_experiment_d_preexecution_verification.json
docs/research/reviewer-round2-experiment-d-commissioning.md
docs/research/reviewer-round2-experiment-d-implementation-authority.txt
docs/research/reviewer-round2-experiment-d-implementation.md
docs/research/reviewer-round2-experiment-d-preexecution-review.md
eval/research/reviewer_round2_d_blocked_source_freeze_v1.json
eval/research/reviewer_round2_d_collection_commissioning_v1.yaml
eval/research/reviewer_round2_d_models_commissioning_v1.yaml
eval/research/reviewer_round2_d_nonstudy_seed_reservation.json
eval/research/reviewer_round2_d_static_audit_commissioning_v1.yaml
scripts/analyze_reviewer_round2_d.py
scripts/annotate_reviewer_round2_d.py
scripts/audit_reviewer_round2_d_boundaries.py
scripts/audit_reviewer_round2_d_preexecution_seeds.py
scripts/collect_reviewer_round2_d1.py
scripts/commission_reviewer_round2_d_models.py
scripts/commission_reviewer_round2_d_physics.py
scripts/infer_reviewer_round2_d_boundary.py
scripts/prepare_reviewer_round2_d_commissioning.py
scripts/prepare_reviewer_round2_d_protocol.py
scripts/prepare_reviewer_round2_d_provenance.py
scripts/reconcile_reviewer_round2_d.py
scripts/reviewer_round2_d_collection.py
scripts/run_reviewer_round2_d2_closed_loop.py
scripts/seal_reviewer_round2_d_data.py
scripts/seal_reviewer_round2_d_models.py
scripts/test_reviewer_round2_d_preexecution.py
scripts/train_reviewer_round2_d1.py
scripts/train_reviewer_round2_d2_augmented.py
scripts/verify_reviewer_round2_d_preexecution.py
src/mise/learning/reviewer_round2_d_models.py
src/mise/reviewer_round2_d_analysis.py
src/mise/reviewer_round2_d_annotations.py
src/mise/reviewer_round2_d_authority.py
tests/test_prepare_reviewer_round2_d_provenance.py
tests/test_reviewer_round2_d_analysis.py
tests/test_reviewer_round2_d_collection.py
tests/test_reviewer_round2_d_models.py
tests/test_reviewer_round2_d_preexecution_seeds.py
tests/test_reviewer_round2_d_registry.py
tests/test_seal_reviewer_round2_d_data.py
tests/test_verify_reviewer_round2_d_preexecution.py
""".split())
SUMMARY_METADATA = tuple(f"{COMMISSION_ROOT}/{name}" for name in (
    "artifact_inventory.json", "collection_commissioning.json", "model_commissioning_failure_v1.json",
    "pure_tests_final.json", "pure_tests_v1.json", "static_audit/clean_9001_boundary_audit.json"))
FIRST_PNG = f"{COMMISSION_ROOT}/training_smoke/synthetic_fixtures/synthetic-1000019-3-sham.png"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise RuntimeError("SEED_AUDIT_STOP: " + message)


def tree(commit):
    rows = {}
    for line in git("ls-tree", "-r", "--long", commit).decode().splitlines():
        info, path = line.split("\t", 1)
        mode, kind, oid, size = info.split()
        if kind == "blob" and path not in PROTECTED:
            rows[path] = {"path":path, "blob":oid, "bytes":int(size)}
    return rows


def load_extractor():
    path = ROOT / OLD_AUDITOR
    require(path.read_bytes() == git("show", f"{BASE}:{OLD_AUDITOR}"), "Historical seed auditor changed")
    spec = importlib.util.spec_from_file_location("d_v1_static_metadata_auditor", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_approved_extractor()


def reference_classification(path, oid, values, exemptions, accepted_files):
    """No path-prefix exception can turn scientific execution into a reservation."""
    scientific, new_ids = set(values) & SCIENCE, set(values) & (COLLECTION | D2 | SYNTHETIC)
    if (path,oid) in exemptions:
        return {"classification":exemptions[path,oid], "scientific_conflicts":[], "nonstudy_conflicts":[]}
    if (path,oid) in accepted_files:
        owner = accepted_files[path,oid]
        return {"classification":"ACCEPTED_NONSTUDY_COLLECTION_EXECUTION", "scientific_conflicts":sorted(scientific),
                "nonstudy_conflicts":sorted(new_ids - {owner})}
    return {"classification":"OTHER_HISTORICAL_REFERENCE", "scientific_conflicts":sorted(scientific),
            "nonstudy_conflicts":sorted(new_ids)}


def parse_seed_values(path, raw, extract):
    text = raw.decode("utf-8", errors="replace")
    values = {int(v) for v in SEED.findall(path)}
    for line in text.splitlines():
        if "seed" not in line.lower() and not SEED.search(line):
            continue
        values.update(int(v) for v in SEED.findall(line))
        for start, end in RANGE.findall(line):
            a, b = int(start), int(end)
            if 0 <= b-a <= 20000:
                values.update(range(a,b+1))
    suffix = Path(path).suffix
    if suffix in (".json", ".yaml", ".yml"):
        docs = [json.loads(text)] if suffix == ".json" else list(yaml.safe_load_all(text))
        for document in docs:
            values.update(extract(document))
    elif suffix == ".jsonl":
        for line in text.splitlines():
            if "seed" in line.lower():
                values.update(extract(json.loads(line)))
    return values


def bound_baseline(path, current):
    require(path not in PROTECTED and path in current, "Uncommitted/protected baseline evidence requested")
    raw = git("show", f"{BASE}:{path}")
    require((ROOT / path).read_bytes() == raw, f"Historical evidence changed: {path}")
    return raw, {"path":path, "blob":current[path]["blob"], "sha256":digest(raw), "bytes":len(raw)}


def accepted_lifecycle(current):
    raw, descriptor = bound_baseline(f"{COMMISSION_ROOT}/collection_commissioning.json", current)
    report = json.loads(raw)
    require(report.get("status") == "PASS" and report.get("purpose") == "NON_STUDY_COMMISSIONING" and
            report.get("scientific_conclusions") is False, "Accepted collection report changed")
    require([r.get("seed") for r in report["workers"]] == sorted(COLLECTION), "Accepted twelve-worker population changed")
    bindings, accepted = [descriptor], {}
    for row in report["workers"]:
        seed = row["seed"]
        directory = f"{COMMISSION_ROOT}/collection/source_{seed}"
        require(row["parent_exit"] == directory+"/parent_exit.json", "Parent/source path mismatch")
        parent_raw, bound = bound_baseline(row["parent_exit"], current)
        require(bound["sha256"] == row["sha256"], "Collection parent changed")
        parent = json.loads(parent_raw)
        require(parent.get("seed") == seed and parent.get("exit_code") == 0 and parent.get("worker_reaped") is True and
                parent.get("completion_verified") is True and parent.get("status") == "GENERATED", "Accepted worker lifecycle failed")
        bindings.append(bound)
        completion_raw, bound = bound_baseline(directory+"/completion.json", current)
        completion = json.loads(completion_raw)
        require(bound["sha256"] == parent["verified"]["completion_sha256"] and
                completion.get("environment_closed") is True and completion.get("seed") == seed and
                completion.get("purpose") == "NON_STUDY_COMMISSIONING" and completion.get("scientific") is False,
                "Accepted completion binding failed")
        bindings.append(bound)
        records_raw, bound = bound_baseline(directory+"/records.json", current)
        records = json.loads(records_raw)
        require(completion["records"]["sha256"] == bound["sha256"] and
                parent["verified"]["result"] == completion["records"] and records.get("source_seed") == seed and
                records.get("purpose") == "NON_STUDY_COMMISSIONING", "Accepted source-result provenance failed")
        bindings.append(bound)
        claim_raw, bound = bound_baseline(directory+"/claim.json", current)
        claim = json.loads(claim_raw)
        require(claim.get("seed") == seed and claim.get("purpose") == "NON_STUDY_COMMISSIONING" and
                claim.get("no_retry") is True and claim.get("protocol_sha256") == report["protocol_sha256"], "Source claim mismatch")
        bindings.append(bound)
        for path, entry in current.items():
            if path.startswith(directory+"/"):
                accepted[path,entry["blob"]] = seed
    raw, failure_binding = bound_baseline(f"{COMMISSION_ROOT}/model_commissioning_failure_v1.json", current)
    failure = json.loads(raw)
    require(failure.get("status") == "STOP_OPERATIONAL_BLOCKER" and
            failure["execution_accounting"]["initialization_status"] == "NOT_DURABLY_ATTESTED" and
            all(failure["execution_accounting"][key] == 0 for key in
                ("nonstudy_training_fits_started", "nonstudy_training_fits_completed", "nonstudy_inference_calls",
                 "scientific_collection_calls", "scientific_training_fits", "scientific_inference_calls", "scientific_outcome_analysis_calls")),
            "Historical failure was reinterpreted")
    png, png_binding = bound_baseline(FIRST_PNG, current)
    require(len(failure["attempt_inventory"]["files"]) == 1 and
            failure["attempt_inventory"]["files"][0]["path"] == FIRST_PNG and
            failure["attempt_inventory"]["files"][0]["sha256"] == digest(png), "First failed synthetic PNG changed")
    return accepted, {"collection_report":descriptor, "accepted_worker_bindings":bindings,
        "accepted_collection_seeds":sorted(COLLECTION), "collection_rerun_authorized":False,
        "failure_archive":failure_binding, "failure_status":"FAILED_BEFORE_FIT_OR_INFERENCE",
        "shared_initialization":"NOT_DURABLY_ATTESTED", "preserved_first_synthetic_png":png_binding,
        "synthetic_reuse_scope":"Same four identities for newly generated random RGB fixtures only; not environment seeds or replayed robot states"}


def verify_current_authorized_d2():
    """Later approved use is not a collision with the *prior* baseline audit.

    No outcomes are interpreted. A complete, exact six-worker V2 authority and
    lifecycle chain is required; an unrecognized/partial claim is a hard STOP.
    This check is deliberately additional to the reproducible baseline report.
    """
    root = ROOT / COMMISSION_ROOT / "d2"
    claims = sorted(root.glob("*/claim.json"))
    if not claims:
        require(not root.exists() or not any(root.iterdir()), "D2 files exist without an accountable parent claim")
        return {"status":"NOT_STARTED", "authorized_new_nonstudy_workers":0}
    require(len(claims) == 6, "Partial or extra live D2 claims; only the complete approved six may pass refresh")
    protocol_path = "eval/research/reviewer_round2_d2_commissioning_v2.yaml"
    report_path = f"{COMMISSION_ROOT}/d2_commissioning.json"
    def read(path, expected=None):
        path = Path(path)
        require(not path.is_absolute() and ".." not in path.parts and str(path) not in PROTECTED,
                "Escaped/protected D2 provenance path")
        full = (ROOT / path).resolve()
        require(full.is_relative_to(ROOT), "D2 provenance symlink escaped repository")
        raw = full.read_bytes()
        require(expected is None or digest(raw) == expected, "Live D2 provenance hash mismatch")
        return yaml.safe_load(raw), digest(raw)
    protocol, protocol_hash = read(protocol_path)
    flags = ("execution_authorized","training_authorized","study_collection_authorized",
             "model_inference_authorized","scientific_analysis_authorized")
    require(protocol.get("schema") == "mise.D.nonstudy-commissioning-authority.v2" and
            protocol.get("baseline_repository_head") == BASE and protocol.get("purpose") == "NON_STUDY_COMMISSIONING" and
            protocol.get("commissioning_authorized") is True and protocol.get("allowed_operations") == ["closed_loop"] and
            all(protocol.get(flag) is False for flag in flags), "Live D2 lacks the approved isolated V2 authority")
    require(protocol["commissioning_seeds"]["d2"] == sorted(D2), "Live D2 scientific/nonstudy identity changed")
    report, report_hash = read(report_path)
    require(report.get("status") == "PASS" and report.get("purpose") == "NON_STUDY_COMMISSIONING" and
            report.get("scientific_conclusions") is False and report.get("protocol") == protocol_path and
            report.get("protocol_sha256") == protocol_hash and [r.get("seed") for r in report["workers"]] == sorted(D2),
            "Live D2 report is incomplete or binds another population/authority")
    observed_claims = set()
    for index, row in enumerate(report["workers"]):
        seed, factor, panel = row["seed"], (1.,.5,.25)[index%3], "original" if index < 3 else "augmented"
        require(protocol["d2_cases"][str(seed)] == {"panel":panel,"fit_seed":42,"contrast":factor}, "Live D2 registered cell changed")
        directory = f"{COMMISSION_ROOT}/d2/seed_{seed}_{panel}_fit_42_contrast_{str(float(factor)).replace('.', 'p')}"
        require(row.get("parent_exit") == directory+"/parent_exit.json" and row.get("operational_status") == "PASS",
                "Live D2 worker path/status mismatch")
        parent, _ = read(row["parent_exit"],row["sha256"])
        identity = {"seed":seed,"mode":"commissioning","purpose":"NON_STUDY_COMMISSIONING",
                    "protocol_sha256":protocol_hash,"panel":panel,"fit_seed":42,"contrast":factor}
        claim, _ = read(directory+"/claim.json")
        require(all(claim.get(k) == value for k,value in identity.items()) and
                claim.get("no_retry") is True and claim.get("status") == "ASSIGNED", "Live D2 claim mismatch")
        observed_claims.add(ROOT / (directory+"/claim.json"))
        require(parent.get("seed") == seed and parent.get("exit_code") == 0 and parent.get("worker_reaped") is True and
                parent.get("status") == "GENERATED" and parent.get("completion_verified") is True and
                parent.get("no_retry") is True and parent.get("failure") is None, "Live D2 normal reaped exit not established")
        completion, _ = read(directory+"/completion.json",parent["verified"]["completion_sha256"])
        require(all(completion.get(k) == value for k,value in identity.items()) and completion.get("status") == "COMPLETE" and
                completion.get("environment_closed") is True and parent["verified"]["result"] == completion["episode"],
                "Live D2 completion identity/hash mismatch")
        require(completion["episode"]["path"] == directory+"/episode.json", "D2 result escaped its assigned worker")
        episode, _ = read(completion["episode"]["path"],completion["episode"]["sha256"])
        require(all(episode.get(k) == value for k,value in identity.items() if k != "mode") and
                episode.get("environment_closed_before_publication") is True, "Live D2 result identity/cleanup mismatch")
    require(set(claims) == observed_claims, "Unregistered live D2 claim")
    return {"status":"PASS_EXACT_AUTHOR_APPROVED_POST_BASELINE_D2_USE", "authorized_new_nonstudy_workers":6,
            "report":{"path":report_path,"sha256":report_hash},"authority":{"path":protocol_path,"sha256":protocol_hash},
            "outcomes_interpreted":False}


def scan():
    require(git("rev-parse","HEAD").decode().strip() == BASE, "Expected recovery baseline eb409ac")
    current, design = tree(BASE), tree(DESIGN)
    paths = git("diff","--name-only","--diff-filter=A",DESIGN_PARENT,DESIGN).decode().splitlines()
    require(len(paths) == 12, "Approved design package identity changed")
    exemptions = {(path,design[path]["blob"]):"EXACT_APPROVED_DESIGN_RESERVATION" for path in paths}
    for path in IMPLEMENTATION_SPECIFICATIONS:
        exemptions[path,current[path]["blob"]] = "EXACT_APPROVED_IMPLEMENTATION_OR_RESERVATION_SPECIFICATION"
    for path in SUMMARY_METADATA:
        exemptions[path,current[path]["blob"]] = "EXACT_NONSTUDY_SUMMARY_OR_BLOCKED_ARCHIVE_METADATA"
    exemptions[FIRST_PNG,current[FIRST_PNG]["blob"]] = "PRESERVED_RANDOM_RGB_FIXTURE_NOT_ENVIRONMENT_USE"
    accepted, lifecycle = accepted_lifecycle(current)
    extract = load_extractor()
    commits = git("rev-list",BASE).decode().splitlines()
    history = {}
    for commit in commits:
        for path, entry in tree(commit).items():
            history[path,entry["blob"]] = entry
    filename_conflicts, scientific_hits, nonstudy_hits, errors, mentions = [], [], [], [], []
    inventory, unique = [], {}
    structured = {"json":0,"yaml":0,"yml":0,"jsonl_seed_bearing":0}
    process = subprocess.Popen(["git","cat-file","--batch"],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for (path, oid), entry in sorted(history.items()):
            filename_values = {int(v) for v in SEED.findall(path)}
            classification = reference_classification(path,oid,filename_values,exemptions,accepted)
            if classification["scientific_conflicts"] or classification["nonstudy_conflicts"]:
                filename_conflicts.append({**entry,**classification})
            if Path(path).suffix not in SUFFIXES:
                continue
            key = (oid,Path(path).suffix)
            if key not in unique:
                process.stdin.write((oid+"\n").encode()); process.stdin.flush()
                header = process.stdout.readline().decode().split()
                raw = process.stdout.read(int(header[2])); process.stdout.read(1)
                try:
                    content_values = parse_seed_values("payload"+Path(path).suffix,raw,extract)
                    if Path(path).suffix[1:] in structured:
                        structured[Path(path).suffix[1:]] += 1
                    if Path(path).suffix == ".jsonl" and b"seed" in raw.lower():
                        structured["jsonl_seed_bearing"] += 1
                except (ValueError,TypeError,yaml.YAMLError) as error:
                    content_values = set()
                    errors.append({"path":path,"blob":oid,"error":str(error)})
                unique[key] = {"values":content_values,"sha256":digest(raw),"bytes":len(raw)}
            content = unique[key]
            values = filename_values | content["values"]
            classification = reference_classification(path,oid,values,exemptions,accepted)
            item = {**entry,"sha256":content["sha256"],"seed_values":sorted(values),**classification}
            inventory.append(item)
            if classification["scientific_conflicts"]:
                scientific_hits.append(item)
            if classification["nonstudy_conflicts"]:
                nonstudy_hits.append(item)
            if values & (SCIENCE|COLLECTION|D2|SYNTHETIC):
                mentions.append({"path":path,"blob":oid,"seed_values":sorted(values & (SCIENCE|COLLECTION|D2|SYNTHETIC)),
                                 "classification":classification["classification"]})
    finally:
        process.stdin.close(); process.wait()
    scientific_roots = ["data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1",
                        "artifacts/research/reviewer_round2_experiment_d_v1"]
    occupied_scientific = [path for path in scientific_roots if (ROOT / path).exists()]
    # At initial publication this proves absence. At later --check it permits
    # only the separately verified author-approved post-baseline six-worker use.
    verify_current_authorized_d2()
    local_d2_claims = []  # No UNAPPROVED preexisting claims passed the check.
    d2_executed_paths = [entry for (path,oid),entry in history.items()
        if path.startswith(COMMISSION_ROOT+"/d2/") or (set(int(v) for v in SEED.findall(path)) & D2 and (path,oid) not in exemptions)]
    passed = not (scientific_hits or nonstudy_hits or filename_conflicts or errors or occupied_scientific or d2_executed_paths or local_d2_claims)
    return {"schema_version":"mise.reviewer-round2.d-preexecution-seed-audit.v2", "base_commit":BASE,
        "status":"PASS_RECOVERY_RESERVATIONS_NO_SCIENTIFIC_USE" if passed else "STOP_COLLISION_OR_INCOMPLETE_COVERAGE",
        "scope":"All committed current filenames and every reachable historical commit-tree path/blob identity at recovery baseline eb409ac; text/configuration bytes from Git. Exact prior approved specification blobs are reservation evidence, never a blanket D-artifact exemption. Unavailable external/uncommitted history cannot be ruled out.",
        "reachable_commit_count":len(commits),"current_committed_file_count":len(current),
        "historical_path_blob_count":len(history),"history_text_path_blob_count":len(inventory),
        "history_unique_text_blob_count":len({oid for oid,suffix in unique}),
        "history_unique_text_bytes":sum({oid:entry["bytes"] for (oid,suffix),entry in unique.items()}.values()),
        "structured_counts":structured,"structured_parse_errors":errors,
        "exact_approved_reference_exemptions":[{"path":path,"blob":oid,"classification":kind} for (path,oid),kind in sorted(exemptions.items())],
        "protected_paths":sorted(PROTECTED),"protected_paths_opened_or_hashed":False,
        "scientific_capacity_seeds":sorted(SCIENCE),"scientific_prior_use_or_unresolved_reference_hits":scientific_hits,
        "historical_filename_conflicts":filename_conflicts,"nonstudy_unapproved_reference_hits":nonstudy_hits,
        "scientific_output_roots_present":occupied_scientific,
        "commissioning_collection_seeds":sorted(COLLECTION),"commissioning_d2_seeds":sorted(D2),
        "commissioning_synthetic_source_seeds":sorted(SYNTHETIC),"accepted_nonstudy_history":lifecycle,
        "d2_execution_paths_at_baseline":d2_executed_paths,"d2_ids_unused_at_committed_baseline":not d2_executed_paths,
        "preexisting_local_d2_claim_paths_at_audit":local_d2_claims,
        "scientific_execution_authorized":False,"models_or_simulators_imported":False,
        "prior_scientific_or_nonstudy_outcomes_analyzed":False,"reallocated_seeds":[],
        "reservation_and_execution_mentions":mentions,"inventory":inventory}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write-new",action="store_true")
    group.add_argument("--check",action="store_true")
    args = parser.parse_args()
    path = ROOT / AUDIT_PATH
    require(not args.write_new or not path.exists(), "Never overwrite previous seed audit")
    report = scan()
    if args.write_new:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as stream:
            stream.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode()); stream.flush(); os.fsync(stream.fileno())
    if args.check:
        require(json.loads(path.read_text()) == report, "Saved V2 audit differs from static reconstruction")
    print(json.dumps({key:report[key] for key in ("status","base_commit","reachable_commit_count",
        "history_unique_text_blob_count","history_unique_text_bytes","structured_counts","structured_parse_errors",
        "scientific_prior_use_or_unresolved_reference_hits","historical_filename_conflicts",
        "nonstudy_unapproved_reference_hits","d2_ids_unused_at_committed_baseline")},indent=2))
    print(json.dumps({"current_nonstudy_d2_check":verify_current_authorized_d2()},sort_keys=True))
    if report["status"].startswith("STOP"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
