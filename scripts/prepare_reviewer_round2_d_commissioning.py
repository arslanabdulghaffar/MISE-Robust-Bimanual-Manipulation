"""Static commissioning-authority preparation; prints JSON, launches nothing.

Save emitted metadata as a NEW YAML/JSON authority, never overwrite an earlier
commissioning freeze. This helper grants no scientific authorization.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import subprocess
import yaml
from mise.reviewer_round2_d_authority import ROOT, BASE, FLAGS, sha256

COLLECTION = ["src/mise/reviewer_round2_d_authority.py", "scripts/reviewer_round2_d_collection.py",
              "scripts/collect_reviewer_round2_d1.py", "tests/test_reviewer_round2_d_collection.py"]
MODELS = ["src/mise/reviewer_round2_d_authority.py", "src/mise/learning/reviewer_round2_d_models.py",
          "scripts/train_reviewer_round2_d1.py", "scripts/train_reviewer_round2_d2_augmented.py",
          "scripts/infer_reviewer_round2_d_boundary.py", "scripts/commission_reviewer_round2_d_models.py",
          "tests/test_reviewer_round2_d_models.py"]
D2 = ["src/mise/reviewer_round2_d_authority.py", "scripts/run_reviewer_round2_d2_closed_loop.py",
      "scripts/run_vla_closed_loop_contrast.py", "scripts/vla_closed_loop_contrast_support.py",
      "scripts/run_vla_closed_loop_50.py", "scripts/vla_closed_loop_support.py", "scripts/vla_ood_common.py",
      "src/mise/learning/vla_runtime.py", "src/mise/learning/vla_planner.py"]


def prepare(stage, model_report=None):
    if subprocess.check_output(["git", "diff", "--name-only", BASE, "--"], cwd=ROOT).strip():
        raise RuntimeError("Historical tracked files changed before commissioning freeze")
    reservation_path = "eval/research/reviewer_round2_d_nonstudy_seed_reservation.json"
    reservation = json.loads((ROOT / reservation_path).read_text())
    old = yaml.safe_load((ROOT / "eval/research/useful_veto_protocol_final.yaml").read_text())
    paths = set(old["source_sha256"])
    paths.update({"eval/research/useful_veto_protocol_final.yaml", "src/mise/learning/vla_planner.py",
                  "eval/research/vla_ood_protocol.yaml", reservation_path,
                  "scripts/prepare_reviewer_round2_d_commissioning.py"})
    paths.update(COLLECTION if stage == "collection" else MODELS if stage == "models" else D2)
    source_sha = {p: sha256(ROOT / p) for p in sorted(paths)}
    # Verify scientific mechanics themselves against the design-approved base.
    for path in old["source_sha256"]:
        frozen = subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)
        import hashlib
        if hashlib.sha256(frozen).hexdigest() != source_sha[path]:
            raise RuntimeError(f"Historical source changed: {path}")
    seed_audit = "artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json"
    document = {"schema": "mise.D.nonstudy-commissioning-authority.v1", "purpose": "NON_STUDY_COMMISSIONING",
        "commissioning_authorized": True, "baseline_repository_head": BASE,
        **{flag: False for flag in set(FLAGS.values()) | {"execution_authorized"}},
        "allowed_operations": ["collection"] if stage == "collection" else ["training", "inference"] if stage == "models" else ["closed_loop"],
        "source_sha256": source_sha, "asset_sha256": old["asset_sha256"], "submodules": old["submodules"],
        "seed_audit": {"path": seed_audit, "sha256": sha256(ROOT / seed_audit)},
        "commissioning_seeds": {"collection": list(range(1000001, 1000013)),
            "d2": list(range(1000013, 1000019)), "synthetic": list(range(1000019, 1000023))},
        "worker_wall_deadline_seconds": 900,
        "wall_deadline_semantics": "technical missingness and global stop; not physical failure; no retry",
        "serial_workers_no_training_simulator_overlap": True,
        "scientific_results_or_claims": "PROHIBITED",
        "versions": {p: importlib.metadata.version(p) for p in ("numpy", "Pillow", "PyYAML", "mujoco", "torch", "torchvision")}}
    if stage == "collection":
        document["collection_cases"] = {str(seed): {"split": ("train", "validation", "final_test")[i % 3],
            "control_budget": 0 if i >= 10 else 7500,
            "compare_continuation": i == 2,
            "case": "NONSTUDY_SYNTHETIC_EARLY_BUDGET_UNREACHED_PATH" if i >= 10 else "NONSTUDY_FULL_COLLECTION_PATH"}
            for i, seed in enumerate(document["commissioning_seeds"]["collection"])}
    if stage == "d2":
        report_path = Path(model_report).resolve()
        report = json.loads(report_path.read_text())
        if report["status"] != "PASS_NON_STUDY_ONLY" or report["purpose"] != "NON_STUDY_COMMISSIONING":
            raise RuntimeError("Successful non-study model commissioning required")
        augmented = report["fits"]["D2_augmented"]
        original = old["model_registry"]["vla_42"]
        document["commissioning_models"] = {
            "original": {"path": original["checkpoint_path"], "sha256": original["checkpoint_sha256"], "purpose": "FROZEN_ORIGINAL_REFERENCE"},
            "augmented": {"path": augmented["checkpoint"], "sha256": augmented["sha256"], "purpose": "NON_STUDY_COMMISSIONING"}}
        document["d2_cases"] = {str(seed): {"panel": "original" if i < 3 else "augmented", "fit_seed": 42,
            "contrast": (1., .5, .25)[i % 3]} for i, seed in enumerate(document["commissioning_seeds"]["d2"])}
        document["model_commissioning_report"] = {"path": str(report_path.relative_to(ROOT)), "sha256": sha256(report_path)}
    return document


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", choices=("collection", "models", "d2"), required=True)
    p.add_argument("--model-report")
    a = p.parse_args()
    print(json.dumps(prepare(a.stage, a.model_report), indent=2, sort_keys=True))
