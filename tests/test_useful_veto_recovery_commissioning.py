"""Pure commissioning-verifier fixtures; no real artifacts, simulation or ML."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_useful_veto_recovery_commissioning as verifier


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def fake_telemetry():
    before = {"current": 2*1024**3, "anon": 512*1024**2, "file": 1024**3, "max": 32*1024**3}
    return {"worker_pid": 12345, "worker_exit_code": 0, "elapsed_seconds": 3.5,
        "worker_starting_rss_bytes": 20*1024**2, "worker_peak_rss_bytes": 200*1024**2,
        "worker_ending_rss_bytes": 150*1024**2, "parent_rss_before": 20*1024**2,
        "parent_rss_after": 21*1024**2, "container_before": before,
        "container_after": {**before, "anon": before["anon"]+1024, "current": before["current"]+2*1024}}


def make_fixture(root, seed=99101):
    directory = root / verifier.NAMESPACE / f"source_{seed}"
    directory.mkdir(parents=True)
    frozen_science = root / "frozen_science.mock"; frozen_science.write_bytes(b"frozen synthetic scientific code")
    scientific_protocol = root / "scientific_protocol.yaml"
    scientific_protocol.write_text(yaml.safe_dump({"schema_version": "mise.research.useful-veto.v1",
        "status": "FROZEN_READY_FOR_EXECUTION", "source_sha256": {frozen_science.name: verifier.sha256(frozen_science)},
        "asset_sha256": {}}))
    authority = root / "commission_authority.yaml"
    authority.write_text(yaml.safe_dump({"schema_version": "mise.useful-veto.operational-recovery.v1",
        "status": "AUTHORIZED_OPERATIONAL_COMMISSIONING_ONLY", "mode": "commissioning",
        "source_seeds": list(verifier.SEEDS), "operational_only": True, "no_replay": True,
        "original_protocol": {"path": scientific_protocol.name, "sha256": verifier.sha256(scientific_protocol)},
        "implementation_sha256": {}, "preserved_evidence_sha256": {}, "memory_bounds": verifier.BOUNDS}))
    authority_pointer = {"path": authority.name, "sha256": verifier.sha256(authority)}
    guard = {"amendment": authority_pointer, "mode": "commissioning", "seed": seed,
             "protocol_sha256": verifier.sha256(scientific_protocol)}
    telemetry = fake_telemetry()
    started = {"seed": seed, "mode": "commissioning", "worker_pid": 12345,
        "started_utc": "2026-01-01T00:00:00+00:00", "starting_rss_bytes": telemetry["worker_starting_rss_bytes"],
        "guard_provenance": guard, "no_replay": True, "model_inference_calls": 0}
    own = {"seed": seed, "mode": "commissioning", "worker_pid": 12345,
        "status": "normal_worker_finalization", "starting_rss_bytes": telemetry["worker_starting_rss_bytes"],
        "peak_rss_bytes": telemetry["worker_peak_rss_bytes"], "ending_rss_bytes": telemetry["worker_ending_rss_bytes"],
        "elapsed_seconds": 3.0, "model_inference_calls": 0}
    write(directory / "claim.json", {"seed": seed, "mode": "commissioning", "parent_pid": 54321,
                                    "authority": authority_pointer, "no_replay": True})
    write(directory / "worker_started.json", started)
    write(directory / "worker_telemetry.json", own)
    image = Image.new("RGB", (256, 256), (9, 19, 29))
    buffer = io.BytesIO(); image.save(buffer, format="PNG")
    encoded = buffer.getvalue()
    def png(base, identity):
        path = base / "native_rgb" / (hashlib.sha256(identity.encode()).hexdigest()[:20] + ".png")
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(encoded)
        return {"path": path.relative_to(root).as_posix(), "sha256": verifier.sha256(path),
            "pixel_sha256": hashlib.sha256(image.tobytes()).hexdigest(), "dimensions": [256, 256]}
    records, blinded, source_boundaries = [], [], []
    for boundary in (3, 5):
        reference_directory = root / verifier.REFERENCE / ("kernel_01" if boundary == 3 else "retention_short_02")
        source_image = png(directory, f"new-source-{boundary}")
        old_source_image = png(reference_directory, f"old-source-{boundary}")
        blinded.append({"annotation_id": Path(source_image["path"]).stem, "boundary": boundary, "image": source_image})
        source_state = {"active_step": boundary, "time": float(boundary), "controller_sha256": "c"*64,
                        "synthetic_only": True}
        predicates = {"synthetic_only": True, "boundary": boundary}
        snapshot_path = directory / f"source_boundary_{boundary}.snapshot.pkl.gz"
        snapshot_path.write_bytes(b"synthetic diagnostic bytes; never a pickle")
        snapshot = {"path": snapshot_path.relative_to(root).as_posix(), "sha256": verifier.sha256(snapshot_path),
                    "bytes": snapshot_path.stat().st_size, "replay_authorized": False,
                    "durable_before_branches": True, "purpose": "diagnostic_provenance_only"}
        write(directory / f"source_boundary_{boundary}.snapshot.json", snapshot)
        source_boundaries.append({"boundary": boundary, "state": source_state, "predicates": predicates,
                                 "native_rgb": source_image, "snapshot_sha256": snapshot["sha256"],
                                 "diagnostic_snapshot": snapshot})
        for assignment in verifier.CONDITIONS:
            native = png(directory, f"new-{boundary}-{assignment}")
            old_native = png(reference_directory, f"old-{boundary}-{assignment}")
            state = {"seed": seed, "boundary": boundary, "assignment": assignment,
                "generation_status": "generated", "annotation_id": Path(native["path"]).stem,
                "source_state": source_state, "source_snapshot_sha256": snapshot["sha256"],
                "source_predicates": predicates, "source_native_rgb": source_image, "native_rgb": native,
                "generation": {"synthetic_only": True, "trace": [{"tick": 0, "integration_sha256": "d"*64}]},
                "state_at_authorization": source_state,
                "state_sha256": hashlib.sha256(verifier.json_bytes(source_state)).hexdigest(),
                "generation_wall_seconds": .1}
            continuation = {"status": "observed", "attempted": True, "run_status": "terminal",
                "outcome": {"synthetic_only": True}, "trace_sha256": "e"*64,
                "used_for_validity_label": False, "wall_seconds": .2}
            prefix = f"seed_{seed}_boundary_{boundary}_{assignment}"
            state_path = directory / (prefix + "_state.json")
            write(state_path, state); write(directory / (prefix + "_continuation.json"), continuation)
            records.append({**copy.deepcopy(state), "sealed_state": {"path": state_path.relative_to(root).as_posix(),
                "sha256": verifier.sha256(state_path)}, "schedule_only_continuation": continuation})
            blinded.append({"annotation_id": state["annotation_id"], "boundary": boundary, "image": native})
            old_state = {**copy.deepcopy(state), "source_native_rgb": old_source_image, "native_rgb": old_native,
                         "source_snapshot_sha256": "f"*64, "generation_wall_seconds": 999.0}
            old_continuation = {k: v for k, v in continuation.items() if k not in {"status", "attempted", "wall_seconds"}}
            signature = hashlib.sha256(verifier.json_bytes({"generation": state["generation"], "state": source_state})).hexdigest()
            replay = {"seed": seed, "boundary": boundary, "assignment": assignment, "passed": True,
                      "first_sha256": signature, "repeated_sha256": signature}
            for suffix, value in (("_state.json", old_state), ("_continuation.json", old_continuation), ("_replay.json", replay)):
                write(reference_directory / (prefix + suffix), value)
    source = {"seed": seed, "boundaries": source_boundaries, "outcome": {"synthetic_only": True},
        "final_run_status": "terminal", "trace_sha256": "1"*64, "trace_length": 10,
        "authorization_boundaries": [{"synthetic_only": True}], "wall_seconds": 5.0}
    source["boundaries_sha256"] = hashlib.sha256(verifier.json_bytes(source["authorization_boundaries"])).hexdigest()
    source_path = directory / f"source_{seed}.json"; write(source_path, source)
    reference = {"outcome": source["outcome"], "trace_sha256": source["trace_sha256"],
                 "trace_length": source["trace_length"], "boundaries": source["authorization_boundaries"]}
    write(root / verifier.REFERENCE / "harness_validation_03/reference.json", reference)
    candidate = {"schema_version": "mise.useful-veto.recovery-candidate.v1", "seed": seed,
        "mode": "commissioning", "status": "candidate_pending_parent_exit_validation", "records": records,
        "blinded_records": blinded, "source_file": {"path": source_path.relative_to(root).as_posix(), "sha256": verifier.sha256(source_path)},
        "assigned_state_slots": 4, "model_inference_calls": 0, "diagnostic_snapshots_replay_authorized": False,
        "guard_provenance": guard,
        "files": {p.relative_to(root).as_posix(): verifier.sha256(p) for p in directory.rglob("*") if p.is_file()}}
    candidate_path = directory / "candidate_manifest.json"; write(candidate_path, candidate)
    completion = {"seed": seed, "mode": "commissioning", "status": "complete", "worker_pid": 12345,
        "worker_exit_code": 0, "worker_absent_after_wait": True, "finalized_after_worker_exit": True,
        "model_inference_calls": 0, "telemetry": telemetry, "memory_validation": verifier.validate_memory(telemetry),
        "candidate_manifest": {"path": candidate_path.relative_to(root).as_posix(), "sha256": verifier.sha256(candidate_path)},
        "files": {**candidate["files"], candidate_path.relative_to(root).as_posix(): verifier.sha256(candidate_path)}}
    write(directory / "completion.json", completion)
    return directory


class CommissioningVerification(unittest.TestCase):
    def test_import_has_no_scientific_modules(self):
        spec = importlib.util.spec_from_file_location("safe_recovery_verifier", Path(verifier.__file__))
        with mock.patch.dict(sys.modules, {"torch": None, "torchvision": None, "mujoco": None}):
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_full_single_source_fixture_passes_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); make_fixture(root)
            before = {p.relative_to(root).as_posix(): verifier.sha256(p) for p in root.rglob("*") if p.is_file()}
            with mock.patch.dict(sys.modules, {"torch": None, "mujoco": None}):
                result = verifier.verify_source(99101, root=root)
            self.assertTrue(result["passed"])
            self.assertEqual(len(result["branches"]), 4)
            self.assertTrue(result["unperturbed_no_op"]["passed"])
            self.assertEqual(result["new_extra_replay_branches_requested"], 0)
            self.assertEqual(before, {p.relative_to(root).as_posix(): verifier.sha256(p) for p in root.rglob("*") if p.is_file()})

    def test_only_reserved_seeds_are_permitted(self):
        for seed in (11001, 11025, 99100, True):
            with self.subTest(seed=seed), self.assertRaises(ValueError): verifier.verify_source(seed)

    def test_branch_science_and_both_archived_replicas_are_exact(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); directory = make_fixture(root)
            prefix = "seed_99101_boundary_3_equal_duration_sham"
            reference = root / verifier.REFERENCE / "kernel_01"
            arguments = [verifier.read(reference / (prefix + "_state.json")), verifier.read(directory / (prefix + "_state.json")),
                verifier.read(reference / (prefix + "_continuation.json")), verifier.read(directory / (prefix + "_continuation.json")),
                verifier.read(reference / (prefix + "_replay.json"))]
            self.assertTrue(verifier.compare_branch(*arguments)["passed"])
            for change in ("controller", "tick", "pixels", "outcome", "repeat", "statehash"):
                modified = copy.deepcopy(arguments)
                if change == "controller": modified[1]["state_at_authorization"]["controller_sha256"] = "0"*64
                if change == "tick": modified[1]["generation"]["trace"][0]["tick"] = 1
                if change == "pixels": modified[1]["native_rgb"]["pixel_sha256"] = "0"*64
                if change == "outcome": modified[3]["outcome"]["synthetic_only"] = False
                if change == "repeat": modified[4]["repeated_sha256"] = "0"*64
                if change == "statehash": modified[1]["state_sha256"] = "0"*64
                with self.subTest(change=change), self.assertRaises(ValueError): verifier.compare_branch(*modified)
            # Volatile/path/pickle identity is explicitly not a cross-run target.
            arguments[1]["source_snapshot_sha256"] = "9"*64
            arguments[1]["generation_wall_seconds"] = 456.0
            self.assertTrue(verifier.compare_branch(*arguments)["passed"])

    def test_inventory_and_native_byte_corruption_refuse(self):
        for mutation in ("extra", "native", "snapshot", "candidate"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); directory = make_fixture(root)
                if mutation == "extra": (directory / ".pending-unfinished").write_bytes(b"unfinished")
                if mutation == "native": next((directory / "native_rgb").glob("*.png")).write_bytes(b"corrupt PNG")
                if mutation == "snapshot": (directory / "source_boundary_3.snapshot.pkl.gz").write_bytes(b"changed")
                if mutation == "candidate": (directory / "candidate_manifest.json").write_text("{}")
                with self.assertRaises(ValueError): verifier.verify_source(99101, root=root)

    def test_post_exit_markers_and_memory_bounds_are_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); directory = make_fixture(root)
            original = verifier.read(directory / "completion.json")
            for field in ("worker_absent_after_wait", "finalized_after_worker_exit", "worker_exit_code", "parent_rss", "anon", "current", "headroom", "peak"):
                completion = copy.deepcopy(original)
                if field in ("worker_absent_after_wait", "finalized_after_worker_exit"): completion[field] = False
                if field == "worker_exit_code": completion[field] = 143
                if field == "parent_rss": completion["telemetry"]["parent_rss_after"] += 64*1024**2
                if field == "anon": completion["telemetry"]["container_after"]["anon"] += 1024**3
                if field == "current": completion["telemetry"]["container_after"]["current"] += 2*1024**3
                if field == "headroom": completion["telemetry"]["container_after"]["current"] = 31*1024**3
                if field == "peak": completion["telemetry"]["worker_peak_rss_bytes"] = 1
                write(directory / "completion.json", completion)
                with self.subTest(field=field), self.assertRaises(ValueError): verifier.verify_source(99101, root=root)

    def test_noop_full_source_reference_cannot_be_changed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); make_fixture(root)
            path = root / verifier.REFERENCE / "harness_validation_03/reference.json"
            document = verifier.read(path); document["trace_sha256"] = "0"*64; write(path, document)
            with self.assertRaisesRegex(ValueError, "unperturbed_source.trace_sha256"):
                verifier.verify_source(99101, root=root)

    def test_post_exit_frozen_scientific_hash_drift_is_rejected(self):
        for name in ("frozen_science.mock", "scientific_protocol.yaml"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); make_fixture(root)
                (root / name).write_bytes(b"changed after worker authority validation")
                with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                    verifier.verify_source(99101, root=root)

    def test_cohort_memory_and_process_identity_are_not_optional(self):
        rows = [{"passed": True, "worker_pid": index+100, "worker_started_utc": str(index), "telemetry": fake_telemetry()}
                for index in range(10)]
        with mock.patch.object(verifier, "verify_source", side_effect=copy.deepcopy(rows)):
            self.assertTrue(verifier.verify_all()["passed"])
        rows[-1]["telemetry"]["container_after"]["anon"] += 1024**3
        with mock.patch.object(verifier, "verify_source", side_effect=copy.deepcopy(rows)), self.assertRaises(ValueError): verifier.verify_all()
        rows[-1] = copy.deepcopy(rows[0])
        with mock.patch.object(verifier, "verify_source", side_effect=rows), self.assertRaises(ValueError): verifier.verify_all()

    def test_cli_failure_is_json_nonzero_without_writes(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch("sys.stdout", new_callable=io.StringIO) as stdout:
            self.assertEqual(verifier.main(["--root", temporary, "--seed", "99101"]), 1)
            self.assertFalse(json.loads(stdout.getvalue())["passed"])
            self.assertEqual(list(Path(temporary).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
