"""Read-only byte/type/mode audit against the exact pre-commissioning Git tree.

No git object writes, checkout/reset, staging, simulations, model loads, filters,
or worktree edits. The only write is exclusive creation of a NEW audit report.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

BASELINE = "ce3fbcfea988723bfd7df70b19559a5dddb0320e"
EXCLUDED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}


def git(repository_root: Path, arguments: list[str], input_bytes: bytes | None = None):
    return subprocess.run(["git", *arguments], cwd=repository_root, input=input_bytes,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output exists; never overwrite an integrity audit")
    repository_root = args.root.resolve()
    started = datetime.now(timezone.utc).isoformat()
    revision = git(repository_root, ["rev-parse", "--verify", BASELINE + "^{commit}"])
    if revision.returncode or revision.stdout.decode().strip() != BASELINE:
        raise RuntimeError("exact frozen baseline commit is unavailable")
    object_format = git(repository_root, ["rev-parse", "--show-object-format"])
    if object_format.returncode or object_format.stdout.strip() != b"sha1":
        raise RuntimeError("this frozen baseline requires SHA-1 Git object IDs")
    tree = git(repository_root, ["ls-tree", "-r", "-z", "--full-tree", BASELINE])
    if tree.returncode:
        raise RuntimeError(tree.stderr.decode(errors="replace"))
    entries = []
    for raw in tree.stdout.split(b"\0"):
        if not raw:
            continue
        header, path_bytes = raw.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        relative = os.fsdecode(path_bytes)
        if relative in EXCLUDED:
            raise RuntimeError("explicitly excluded unrelated file unexpectedly belongs to baseline; stopped without opening it")
        if b"\n" in path_bytes or b"\r" in path_bytes or path_bytes.startswith(b'"'):
            raise RuntimeError("unusual path needs explicit stdin-path quoting policy; stopped before hashing")
        entries.append({"path": relative, "path_bytes": path_bytes, "mode": mode, "kind": kind, "oid": oid})
    print(json.dumps({"phase": "baseline_tree_enumerated", "baseline": BASELINE,
                      "tracked_entries": len(entries)}, sort_keys=True), flush=True)
    mismatches, errors, regular = [], [], []
    actual = {}
    kinds = Counter(entry["mode"] for entry in entries)

    def inspect_type(entry):
        relative = entry["path"]
        path = repository_root / relative
        expected_mode = entry["mode"]
        try:
            current = path.lstat()
            if stat.S_ISLNK(current.st_mode):
                mode = "120000"
                target = os.readlink(os.fsencode(path))
                oid = hashlib.sha1(b"blob " + str(len(target)).encode() + b"\0" + target).hexdigest()
                return entry, (mode, oid), None
            elif stat.S_ISREG(current.st_mode):
                # Git's executable mode uses the owner-execute bit, not other
                # permission bits or core.fileMode's worktree-status setting.
                mode = "100755" if current.st_mode & stat.S_IXUSR else "100644"
                if expected_mode in {"100644", "100755"}:
                    return entry, (mode, None), None
                else:
                    return entry, None, {"path": relative, "field": "file_type", "expected": expected_mode, "actual": mode}
            elif stat.S_ISDIR(current.st_mode) and expected_mode == "160000":
                result = git(path, ["rev-parse", "--verify", "HEAD"])
                if result.returncode:
                    raise RuntimeError("gitlink has no resolvable checked-out HEAD")
                return entry, ("160000", result.stdout.decode().strip()), None
            else:
                return entry, None, {"path": relative, "field": "file_type", "expected": expected_mode,
                                     "actual_stat_type": stat.S_IFMT(current.st_mode)}
        except (OSError, RuntimeError) as exc:
            return entry, None, {"path": relative, "reason": f"{type(exc).__name__}: {exc}"}

    with ThreadPoolExecutor(max_workers=32) as pool:
        for index, (entry, value, issue) in enumerate(pool.map(inspect_type, entries), 1):
            if issue:
                (errors if "reason" in issue else mismatches).append(issue)
            elif value is not None:
                actual[entry["path"]] = value
                if value[1] is None:
                    regular.append(entry)
            if index % 1000 == 0:
                print(json.dumps({"phase": "type_and_mode_inspection", "entries_inspected": index}), flush=True)
    # Hash regular file bytes without clean filters and WITHOUT -w. Symlinks
    # were hashed as link-target bytes above, never by following their target.
    def hash_batch(batch):
        result = git(repository_root, ["hash-object", "--no-filters", "--stdin-paths"],
                     b"".join(entry["path_bytes"] + b"\n" for entry in batch))
        hashes = result.stdout.decode().splitlines()
        if result.returncode or len(hashes) != len(batch):
            return [], {"phase": "git_hash_object", "first_path": batch[0]["path"], "expected_hashes": len(batch),
                        "received_hashes": len(hashes), "stderr": result.stderr.decode(errors="replace")}
        return [(entry["path"], oid) for entry, oid in zip(batch, hashes)], None

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(hash_batch, regular[offset:offset + 256]) for offset in range(0, len(regular), 256)]
        hashed = 0
        for future in as_completed(futures):
            rows, issue = future.result()
            if issue:
                errors.append(issue)
            for relative, oid in rows:
                mode, _ = actual[relative]
                actual[relative] = (mode, oid)
            hashed += len(rows)
            print(json.dumps({"phase": "regular_blob_hashes", "files_hashed": hashed,
                              "regular_files": len(regular)}), flush=True)
    observed_manifest = bytearray()
    content_checked = 0
    for entry in entries:
        value = actual.get(entry["path"])
        if value is None:
            continue
        mode, oid = value
        if mode != entry["mode"]:
            mismatches.append({"path": entry["path"], "field": "mode", "expected": entry["mode"], "actual": mode})
        if oid is not None:
            content_checked += 1
            if oid != entry["oid"]:
                mismatches.append({"path": entry["path"], "field": "git_object_id", "expected": entry["oid"], "actual": oid})
            observed_manifest.extend(f"{mode} {entry['kind']} {oid}\t".encode() + entry["path_bytes"] + b"\0")
    passed = not mismatches and not errors and content_checked == len(entries)
    report = {"schema_version": "mise.useful-veto.frozen-integrity-audit.v1",
        "baseline_full_commit": BASELINE, "started_at_utc": started,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_object_format": "sha1", "tracked_entries": len(entries),
        "baseline_mode_counts": dict(kinds), "content_entries_compared": content_checked,
        "all_frozen_tracked_bytes_types_and_git_modes_match": passed,
        "mismatch_count": len(mismatches), "mismatches": mismatches,
        "coverage_error_count": len(errors), "coverage_errors": errors,
        "baseline_ls_tree_bytes_sha256": hashlib.sha256(tree.stdout).hexdigest(),
        "observed_equivalent_tree_listing_sha256": hashlib.sha256(observed_manifest).hexdigest(),
        "method": "git ls-tree -rz baseline; parallel lstat type/owner-executable checks; git hash-object --no-filters --stdin-paths in 256-file batches without -w; symlink Git blobs hash the link-target bytes, not the referent; gitlinks compare checked-out commit IDs",
        "metadata_workers": 32, "hash_batch_workers": 8,
        "explicit_unrelated_exclusions_not_opened": sorted(EXCLUDED),
        "excluded_paths_present_in_baseline": False, "new_or_untracked_files_hashed": False,
        "worktree_or_git_objects_modified": False, "old_artifacts_modified": False,
        "report_write_policy": "exclusive NEW output only; no overwrite",
        "simulation_inference_training_or_study_execution": False,
        "capture_limit": "Read-only filesystem audit, not an atomic filesystem snapshot. No baseline-file edits were authorized during this audit; any mismatch or unreadable entry prevents a passing report. The gitlink check covers its recorded commit identity, not independently untracked files within the submodule."}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), "tracked_entries": len(entries), "compared": content_checked,
                      "mismatches": len(mismatches), "errors": len(errors), "pass": passed}), flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
