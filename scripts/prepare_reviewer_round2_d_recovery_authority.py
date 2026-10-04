"""Print new recovery-only commissioning authorities; never launch an experiment."""
import argparse
import copy
import importlib.metadata
import json
from pathlib import Path
import subprocess

from mise.reviewer_round2_d_authority import ROOT, FLAGS, sha256
from prepare_reviewer_round2_d_commissioning import D2

BASE = "eb409ac1fd7b27116512f2ca32d2883b9d1cde5c"
PREFIX = "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/"
MODEL_ROOT = PREFIX + "training_smoke"
AUDIT = PREFIX + "seed_audit_v2.json"
PURE = PREFIX + "pure_tests_v2.json"
REPAIR = "scripts/commission_reviewer_round2_d_models.py"
ALLOWED_MODIFIED = {REPAIR, "scripts/test_reviewer_round2_d_preexecution.py"}
EXTRA_SOURCES = [
    "scripts/prepare_reviewer_round2_d_recovery_authority.py",
    "scripts/commission_reviewer_round2_d_models_v2.py",
    "scripts/run_reviewer_round2_d_model_commissioning_v2.py",
    "scripts/audit_reviewer_round2_d_preexecution_seeds_v2.py",
    "scripts/verify_reviewer_round2_d_preexecution.py",
    "scripts/verify_reviewer_round2_d_preexecution_v2.py",
    "scripts/test_reviewer_round2_d_preexecution.py",
    "tests/test_reviewer_round2_d_commissioning_path_repair.py",
    "tests/test_reviewer_round2_d_preexecution_seeds_v2.py",
    "tests/test_reviewer_round2_d_models_v2_witness.py",
    "tests/test_verify_reviewer_round2_d_preexecution_v2.py",
    "docs/research/reviewer-round2-experiment-d-recovery-authority-v2.txt",
]


def bound(name):
    return {"path": name, "sha256": sha256(ROOT / name)}


def load(name):
    return json.loads((ROOT / name).read_text())


def check_baseline():
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() != BASE:
        raise RuntimeError("Recovery must begin from approved eb409ac")
    changes = subprocess.check_output(["git", "diff", "--name-status", BASE, "--"], cwd=ROOT, text=True)
    for row in changes.splitlines():
        status, name = row.split("\t", 1)
        if status != "A" and not (status == "M" and name in ALLOWED_MODIFIED):
            raise RuntimeError("Unapproved tracked change: " + row)
    audit = load(AUDIT)
    if audit["status"] != "PASS_RECOVERY_RESERVATIONS_NO_SCIENTIFIC_USE":
        raise RuntimeError("Refreshed recovery seed audit must pass")
    tests = load(PURE)
    if tests["status"] != "PASS" or not all(row["passed"] and row["return_code"] == 0 for row in tests["results"]):
        raise RuntimeError("All pure/regression suites must pass")
    for row in tests["results"]:
        if sha256(ROOT / row["test"]) != row["source_sha256"]:
            raise RuntimeError("Test source changed after its passing report")


def prepare(stage):
    check_baseline()
    old = load("eval/research/reviewer_round2_d_models_commissioning_v1.yaml")
    document = copy.deepcopy(old)
    for name, digest in old["source_sha256"].items():
        if name != REPAIR and sha256(ROOT / name) != digest:
            raise RuntimeError("A non-repair model dependency changed: " + name)
    paths = set(old["source_sha256"]) | set(EXTRA_SOURCES)
    if stage == "d2":
        paths.update(D2)
        paths.add("scripts/commission_reviewer_round2_d_physics.py")
    document.update(schema="mise.D.nonstudy-commissioning-authority.v2", attempt="AUTHOR_APPROVED_RECOVERY_V2",
        baseline_repository_head=BASE, allowed_operations=["training", "inference"] if stage == "models" else ["closed_loop"],
        source_sha256={name: sha256(ROOT / name) for name in sorted(paths)},
        seed_audit=bound(AUDIT), pure_tests=bound(PURE), recovery_authority=bound(EXTRA_SOURCES[-1]),
        scientific_seed_exclusion=list(range(14001,14201)) + list(range(15001,15051)),
        collection_commissioning_reused_not_rerun=True,
        failed_v1_evidence=bound("artifacts/research/reviewer_round2_d_commissioning_v1/model_commissioning_failure_v1.json"))
    for flag in set(FLAGS.values()):
        document[flag] = False
    for name, digest in document["asset_sha256"].items():
        if sha256(ROOT / name) != digest:
            raise RuntimeError("Frozen asset changed: " + name)
    for package, version in document["versions"].items():
        if importlib.metadata.version(package) != version:
            raise RuntimeError("Frozen runtime package changed: " + package)
    if stage == "models":
        weights = Path.home() / ".cache/torch/hub/checkpoints/resnet18-f37072fd.pth"
        expected = "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"
        if sha256(weights) != expected:
            raise RuntimeError("Local ImageNet initialization changed")
        document.update(authorized_output_root=str(ROOT / MODEL_ROOT),
            parent_output_root=str(ROOT / PREFIX / "model_parent"),
            worker_wall_deadline_seconds=3600,
            model_deadline_scope="Operational parent cap for synthetic model commissioning only; no scientific/controller timeout changed.",
            pretrained_weights={"path": str(weights), "sha256": expected},
            fixtures="GENERATED_RANDOM_RGB_ONLY_NOT_SCIENTIFIC_IMAGES", live_witness_required=True,
            output_namespace_note="New V2 subdirectory within unchanged commissioning-only root; no authority broadening.")
    else:
        from verify_reviewer_round2_d_preexecution_v2 import verify_model_gate
        verify_model_gate(bound(MODEL_ROOT + "/commissioning_v2.json"),
                          bound("eval/research/reviewer_round2_d_models_commissioning_v2.yaml"))
        envelope = load(MODEL_ROOT + "/commissioning_v2.json")
        parent = load(PREFIX + "model_parent/exit.json")
        if (envelope.get("status") != "PASS_NON_STUDY_ONLY" or envelope.get("training_fits") != 5
                or envelope.get("inference_calls") != 200 or parent.get("status") != "PASS"
                or parent.get("exit_code") != 0 or parent.get("worker_reaped") is not True):
            raise RuntimeError("Full V2 model gate including normal reaped process must pass first")
        if parent["result"] != bound(MODEL_ROOT + "/commissioning_v2.json"):
            raise RuntimeError("Model parent result binding differs")
        model_descriptor = envelope["model_report"]
        if sha256(ROOT / model_descriptor["path"]) != model_descriptor["sha256"]:
            raise RuntimeError("Model report binding changed")
        report = load(model_descriptor["path"])
        if report["status"] != "PASS_NON_STUDY_ONLY":
            raise RuntimeError("Original model orchestrator did not complete")
        augmented = report["fits"]["D2_augmented"]
        import yaml
        original = yaml.safe_load((ROOT / "eval/research/useful_veto_protocol_final.yaml").read_text())["model_registry"]["vla_42"]
        document["commissioning_models"] = {
            "original": {"path": original["checkpoint_path"], "sha256": original["checkpoint_sha256"], "purpose": "FROZEN_ORIGINAL_REFERENCE"},
            "augmented": {"path": augmented["checkpoint"], "sha256": augmented["sha256"], "purpose": "NON_STUDY_COMMISSIONING"}}
        document["d2_cases"] = {str(seed): {"panel": "original" if index < 3 else "augmented", "fit_seed":42,
            "contrast": (1.,.5,.25)[index%3]} for index,seed in enumerate(range(1000013,1000019))}
        document["model_commissioning_report"] = bound(MODEL_ROOT + "/commissioning_v2.json")
        document["model_parent_exit"] = bound(PREFIX + "model_parent/exit.json")
    return document


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("models", "d2"), required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.stage), indent=2, sort_keys=True))
