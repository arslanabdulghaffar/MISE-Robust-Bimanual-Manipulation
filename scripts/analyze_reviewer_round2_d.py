"""Guarded future D analysis. Current commissioning accepts synthetic fixtures only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import authorize, write_new, sha256, repo_path, verify_hashes, COMMISSION_ROOT
from mise.reviewer_round2_d_analysis import (analyze_d1, analyze_d2, project_d3, merge_analysis_inputs,
    normalize_d2_worker, require, D1_TEST, D2_TEST)


def read_bound(entry, authority):
    require(isinstance(entry, dict) and set(entry) == {"path", "sha256"}, "Bound input descriptor required")
    path = repo_path(entry["path"])
    if authority["mode"] == "commissioning" and not path.is_relative_to(COMMISSION_ROOT):
        raise PermissionError("Commissioning cannot read scientific/historical outcome inputs")
    require(sha256(path) == entry["sha256"], f"Input bytes changed: {entry['path']}")
    return json.loads(path.read_text())


def load_bundle(path, authority):
    path = repo_path(path)
    if authority["mode"] == "commissioning" and not path.is_relative_to(COMMISSION_ROOT):
        raise PermissionError("Only isolated synthetic commissioning bundles are allowed")
    if authority["mode"] == "scientific":
        seals = authority["document"].get("analysis_input_seals", [])
        matching = [entry for entry in seals if repo_path(entry["path"]) == path]
        require(len(matching) == 1 and sha256(path) == matching[0]["sha256"],
                "Analysis bundle must be bound to a committed scientific analysis-input seal")
    bundle = json.loads(path.read_text())
    require(bundle.get("schema") == "mise.D.analysis.bundle.v1", "Unknown analysis bundle")
    require(bundle.get("purpose") == authority["purpose"], "Analysis purpose mismatch")
    synthetic = authority["mode"] == "commissioning"
    if synthetic:
        require(bundle.get("synthetic_fixture") is True, "Real commissioning/scientific outcomes must not be analyzed in this phase")
        require("records" in bundle and "boundary_manifest" not in bundle, "Synthetic bundle must contain explicit fixture rows")
        records = bundle["records"]
        require(records and all(row.get("synthetic_fixture") is True for row in records), "Every input must be explicitly synthetic")
        require(all(row.get("source_seed", row.get("environment_seed")) not in set(range(14001,14201)) | set(range(15001,15051)) for row in records), "Scientific identity in synthetic fixture")
        return bundle, records
    require(bundle.get("synthetic_fixture") is not True, "Synthetic bundle cannot become scientific evidence")
    if bundle.get("analysis") == "d2":
        records = []
        require("episode_shards" not in bundle, "Use hash-bound episode/completion/parent worker_entries, not unverified aggregate outcomes")
        for entry in bundle.get("worker_entries", []):
            episode = read_bound(entry["episode"], authority)
            completion = read_bound(entry["completion"], authority)
            parent = read_bound(entry["parent_exit"], authority)
            require(episode.get("purpose") == "SCIENTIFIC", "Non-scientific episode")
            records.append(normalize_d2_worker(episode, completion, parent,
                episode_sha256=entry["episode"]["sha256"], completion_sha256=entry["completion"]["sha256"]))
        return bundle, records
    descriptor = bundle["boundary_manifest"]
    manifest = read_bound(descriptor, authority)
    require(manifest.get("purpose") == "SCIENTIFIC", "Non-scientific manifest")
    predictions = [read_bound(entry, authority) for entry in bundle.get("predictions", [])]
    annotations = read_bound(bundle["validated_annotations"], authority) if bundle.get("validated_annotations") else None
    mapping = read_bound(bundle["private_annotation_map"], authority) if bundle.get("private_annotation_map") else None
    if annotations is not None:
        staffing = authority["document"].get("observability", {}).get("staffing", {})
        require(staffing.get("confirmed") is True, "OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED")
        declared = set(staffing.get("annotator_ids", []))
        require(len(declared) == 2 and all(set(a.get("annotator_ids", [])) == declared for a in annotations.get("records", [])), "Human provenance differs from frozen staffing")
    continuations = []
    for entry in bundle.get("continuations", []):
        document = read_bound(entry, authority)
        require(document.get("purpose") == "SCIENTIFIC", "Non-scientific continuation")
        continuations.extend(document["records"] if "records" in document else [document])
    joined = merge_analysis_inputs(manifest, predictions, manifest_sha256=descriptor["sha256"],
        annotations=annotations, private_annotation_map=mapping, continuations=continuations)
    require(all(r.get("split") == "final_test" for r in joined), "Scientific analysis requires sealed final-test-only manifest")
    return bundle, joined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--mode", required=True, choices=("commissioning", "scientific"))
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    # Check authority before opening any potential scientific data.
    authority = authorize("analysis", mode=args.mode, protocol=args.protocol, output=args.output)
    bundle, records = load_bundle(args.input, authority)
    synthetic = args.mode == "commissioning"
    analysis = bundle.get("analysis")
    if analysis == "d1":
        result = analyze_d1(records, assigned_sources=bundle.get("assigned_sources", D1_TEST), synthetic=synthetic)
    elif analysis == "d2":
        result = analyze_d2(records, assigned_sources=bundle.get("assigned_sources", D2_TEST), synthetic=synthetic)
    elif analysis == "d3":
        population = bundle.get("assigned_sources", D1_TEST)
        if not synthetic:
            require(tuple(population) == D1_TEST, "D3 population changed")
        validation = authority["document"].get("d3", {}).get("trajectory_equivalence_validation")
        if validation:
            proof = read_bound({k: validation[k] for k in ("path", "sha256")}, authority)
            require(proof.get("schema") == "mise.D.trajectory-equivalence.v1", "Unknown trajectory proof schema")
            require(proof.get("source_sha256") == authority["document"].get("source_sha256"), "Trajectory proof binds different implementation")
            verify_hashes(proof["source_sha256"])
            checks = ("identical_actions", "identical_physics", "identical_clock", "identical_evaluator", "no_later_model_calls")
            validation = {"passed": proof.get("passed") is True and all(proof.get("checks", {}).get(k) is True for k in checks),
                          "sha256": validation["sha256"]}
        result = project_d3(records, assigned_sources=population, trajectory_validation=validation)
    else:
        raise ValueError("Analysis must be d1, d2 or d3")
    result.update(purpose=authority["purpose"], protocol_sha256=authority["protocol_sha256"],
                  input_sha256=sha256(repo_path(args.input)), scientific_result=not synthetic)
    write_new(args.output, result)


if __name__ == "__main__":
    main()
